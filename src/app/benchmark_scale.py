"""Mesures de passage à l'échelle E5 : traitement séquentiel contre traitement par lot.

Commande (après extraction de l'instantané hors du dépôt si nécessaire) ::

    python -m src.app.benchmark_scale --snapshot-dir <dossier hist-20261117> \
        --cases-csv <cases.csv E4> --origin 2026-06-30T22:00:00+00:00 \
        --sizes 10 25 50 112 --repeats 3 --sequential-sizes 10 25 --out mesures.json

Chaque mesure tourne dans un **processus Python neuf** (pic mémoire propre, aucun état
partagé entre essais). Deux stratégies, toutes deux déjà présentes dans le dépôt :

- ``sequential`` : chaque cas relit counts.csv pour son compteur
  (``v1_service.load_counter_history``, via ``batch.scan_loader``) ;
- ``batch`` : counts.csv est lu une seule fois puis découpé par compteur
  (``src.models.known.predict.counts_history_loader`` d'E2), coût de lecture inclus.

Le routage, les prévisions et les statuts sont identiques dans les deux cas
(``batch.run_batch``) ; seul le chargement de l'historique change.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def select_cases(cases: pd.DataFrame, origin: str, size: int) -> pd.DataFrame:
    """Sous-ensemble déterministe et réparti (indices régulièrement espacés)."""
    pool = cases.loc[cases["origin"].eq(origin)].sort_values("case_id").reset_index(drop=True)
    if size >= len(pool):
        return pool
    index = np.unique(np.linspace(0, len(pool) - 1, size).round().astype(int))
    return pool.iloc[index].reset_index(drop=True)


def _worker(args: argparse.Namespace) -> dict[str, Any]:
    from src.app import batch
    from src.models.known.predict import counts_history_loader

    rss_after_import = batch._rss_mb()
    cases = pd.read_csv(args.cases_csv, dtype=str, keep_default_na=False)
    selected = select_cases(cases, args.origin, args.size)
    snapshot_dir = Path(args.snapshot_dir)
    counts_path = snapshot_dir / "counts.csv"

    load_seconds = 0.0
    if args.mode == "batch":
        started = time.perf_counter()
        loader = counts_history_loader(snapshot_dir.name, path=counts_path)
        load_seconds = time.perf_counter() - started
        result = batch.run_batch(selected, loader, loader_name="e2_counts_history_loader")
    else:
        result = batch.run_batch(selected, batch.scan_loader(snapshot_dir), loader_name="v1_scan")

    metrics = result.metrics()
    metrics.update(
        run_id=uuid.uuid4().hex,
        finished_at=pd.Timestamp.now(tz="UTC").isoformat(),
        purpose=args.purpose or ("consistency" if args.forecasts_out else "benchmark"),
        mode=args.mode,
        size_requested=args.size,
        preload_seconds=load_seconds,
        end_to_end_seconds=load_seconds + result.total_seconds,
        counts_csv_mb=counts_path.stat().st_size / 2**20,
        csv_mb_read=(counts_path.stat().st_size / 2**20)
        * (1 if args.mode == "batch" else len(selected)),
        rss_after_import_mb=rss_after_import,
        peak_rss_mb=batch.peak_rss_mb(),
    )
    if args.forecasts_out:
        result.forecasts()[["case_id", "horizon", "y_pred", "prediction_status"]].to_csv(
            args.forecasts_out, index=False
        )
    return metrics


def journal_path(args: argparse.Namespace) -> Path:
    """Journal JSONL des mesures, à côté du fichier de cas (hors dépôt)."""
    return Path(args.cases_csv).parent / "benchmark_runs.jsonl"


def _environment() -> dict[str, Any]:
    info: dict[str, Any] = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "pandas": pd.__version__,
        "numpy": np.__version__,
    }
    try:
        import psutil

        info["ram_gb"] = round(psutil.virtual_memory().total / 2**30, 1)
    except Exception:  # noqa: BLE001
        pass
    return info


def read_journal(args: argparse.Namespace) -> list[dict]:
    return read_journal_file(journal_path(args))


def read_journal_file(path: Path) -> list[dict]:
    """Lire le journal en supprimant les doublons (même ``run_id``, ou ligne identique)."""
    path = Path(path)
    if not path.exists():
        return []
    seen: set[str] = set()
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        key = record.get("run_id") or json.dumps(record, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        records.append(record)
    return records


def _same_run(log_row: dict, record: dict) -> bool:
    """Une ligne texte décrit-elle une mesure déjà présente dans le journal ?"""
    return (
        log_row["mode"] == record["mode"]
        and log_row["n_cases"] == record["n_cases"]
        and abs(log_row["end_to_end_seconds"] - record["end_to_end_seconds"]) < 0.006
        and round(log_row["peak_rss_mb"]) == round(record["peak_rss_mb"])
    )


def unique_runs(
    journal: list[dict], log_rows: list[dict], contended: set[tuple[str, int, int]]
) -> list[dict]:
    """Mesures uniques : le journal (détail complet) l'emporte sur la ligne texte.

    ``contended`` : (mode, n_cases, repeat) des lignes texte mesurées pendant une
    autre charge CPU ; elles sont conservées mais exclues des médianes.
    """
    runs = [{**r, "source": "journal", "contended": False} for r in journal]
    for row in log_rows:
        if any(_same_run(row, r) for r in journal):
            continue
        key = (row["mode"], row["n_cases"], row["repeat"])
        runs.append({**row, "source": "log_only", "contended": key in contended})
    return runs


LOG_LINE = re.compile(
    r"^(?P<mode>batch|sequential)\s+n=\s*(?P<n>\d+) rep=(?P<rep>\d+) "
    r"end_to_end=(?P<t>[\d.]+)s peak_rss=(?P<rss>[\d.]+)MB$"
)


def read_partial_log(path: Path) -> list[dict]:
    """Mesures dont seule la ligne de journal texte a été conservée (temps et mémoire)."""
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        match = LOG_LINE.match(line.strip())
        if match:
            rows.append(
                {
                    "mode": match["mode"],
                    "n_cases": int(match["n"]),
                    "repeat": int(match["rep"]),
                    "end_to_end_seconds": float(match["t"]),
                    "peak_rss_mb": float(match["rss"]),
                    "detail": "log_only",
                }
            )
    return rows


def _run_worker(
    args: argparse.Namespace,
    mode: str,
    size: int,
    forecasts_out=None,
    purpose: str | None = None,
) -> dict:
    command = [
        sys.executable,
        "-m",
        "src.app.benchmark_scale",
        "--worker",
        "--mode",
        mode,
        "--size",
        str(size),
        "--snapshot-dir",
        str(args.snapshot_dir),
        "--cases-csv",
        str(args.cases_csv),
        "--origin",
        args.origin,
    ]
    if forecasts_out:
        command += ["--forecasts-out", str(forecasts_out)]
    if purpose:
        command += ["--purpose", purpose]
    started = time.perf_counter()
    done = subprocess.run(command, capture_output=True, text=True, check=True)
    metrics = json.loads(done.stdout.strip().splitlines()[-1])
    metrics["process_wall_seconds"] = time.perf_counter() - started
    return metrics


def missing_repeats(runs: list[dict], mode: str, n_cases: int, repeats: int) -> int:
    """Répétitions propres encore à mesurer (mesures uniques, perturbées exclues)."""
    clean = [
        r for r in runs if r["mode"] == mode and r["n_cases"] == n_cases and not r.get("contended")
    ]
    return max(0, repeats - len(clean))


def _aggregate(all_runs: list[dict]) -> dict[str, Any]:
    """Médianes sur les seules mesures propres ; détail tiré d'une mesure du journal.

    Les mesures perturbées (``contended``) ne participent jamais aux médianes : sans
    mesure propre, les médianes valent ``None`` et les valeurs perturbées restent
    listées à part.
    """
    clean = [r for r in all_runs if not r.get("contended")]
    contended = [r for r in all_runs if r.get("contended")]
    detailed = [r for r in clean if r.get("source", "journal") == "journal"]
    first = detailed[0] if detailed else {}
    out: dict[str, Any] = {"mode": all_runs[0]["mode"], "n_cases": all_runs[0]["n_cases"]}
    out["n_counters"] = first.get("n_counters")
    out["loader"] = first.get("loader")
    out["repeats_clean"] = len(clean)
    out["repeats_contended"] = len(contended)
    out["repeats_detailed"] = len(detailed)
    keys = ("end_to_end_seconds", "preload_seconds", "total_seconds", "peak_rss_mb")
    for key in keys:
        values = [r[key] for r in clean if r.get(key) is not None]
        out[f"{key}_median"] = statistics.median(values) if values else None
        out[f"{key}_min"] = min(values) if values else None
        out[f"{key}_max"] = max(values) if values else None
    median = out["end_to_end_seconds_median"]
    out["per_case_seconds_median"] = None if median is None else median / max(out["n_cases"], 1)
    out["contended_end_to_end_seconds"] = [r["end_to_end_seconds"] for r in contended]
    out["contended_peak_rss_mb"] = [r.get("peak_rss_mb") for r in contended]
    for key in (
        "success",
        "partial",
        "unavailable",
        "failed",
        "input_rows",
        "input_mb",
        "output_rows",
        "output_mb",
        "csv_mb_read",
        "rss_after_import_mb",
        "mean_seconds_per_case",
        "p95_seconds_per_case",
    ):
        out[key] = first.get(key)  # None : non enregistré (mesure texte seulement)
    outcome = ("success", "partial", "unavailable", "failed")
    out["outcomes_identical_across_repeats"] = (
        all(tuple(r[k] for k in outcome) == tuple(first[k] for k in outcome) for r in detailed)
        if detailed
        else None
    )
    return out


def _orchestrate(args: argparse.Namespace) -> dict[str, Any]:
    out_dir = Path(args.out).parent
    raw: list[dict] = []
    summary: list[dict] = []
    plan = [("batch", s, args.repeats) for s in args.sizes]
    plan += [("sequential", s, args.sequential_repeats) for s in args.sequential_sizes]
    for mode, size, repeats in plan:
        runs = []
        for i in range(repeats):
            metrics = _run_worker(args, mode, size)
            metrics["repeat"] = i + 1
            print(
                f"{mode:10s} n={metrics['n_cases']:3d} rep={i + 1} "
                f"end_to_end={metrics['end_to_end_seconds']:.2f}s "
                f"peak_rss={metrics['peak_rss_mb']:.0f}MB",
                file=sys.stderr,
                flush=True,
            )
            runs.append(metrics)
        raw.extend(runs)
        summary.append(_aggregate(runs))

    consistency = None
    if args.consistency_size:
        paths = {m: out_dir / f"_forecasts_{m}.csv" for m in ("batch", "sequential")}
        for mode, path in paths.items():
            _run_worker(args, mode, args.consistency_size, forecasts_out=path)
        a, b = (pd.read_csv(p) for p in paths.values())
        same = a.equals(b)
        consistency = {"size": args.consistency_size, "rows": len(a), "identical": same}
        for path in paths.values():
            path.unlink()

    return _report(args, summary, consistency, raw)


def _resume(args: argparse.Namespace) -> dict[str, Any]:
    """Compléter les mesures manquantes du journal, sans refaire celles déjà conservées.

    Les mesures séquentielles enregistrent leurs prévisions ; la vérification de
    cohérence relance alors seulement le lot (rapide) sur la même taille et compare.
    """
    out_dir = Path(args.out).parent
    # Les premières mesures du journal ne portent pas encore ``purpose`` : ce sont des
    # mesures de benchmark (les contrôles de cohérence l'ont toujours renseigné).
    journal = [r for r in read_journal(args) if r.get("purpose", "benchmark") == "benchmark"]
    log_rows = read_partial_log(args.partial_log) if args.partial_log else []
    contended = set()
    for item in args.contended:
        mode, n, rep = item.split(":")
        contended.add((mode, int(n), int(rep)))
    pool = pd.read_csv(args.cases_csv, dtype=str, keep_default_na=False)

    def n_cases(size: int) -> int:
        return len(select_cases(pool, args.origin, size))

    plan = [("batch", s, args.repeats) for s in args.sizes]
    plan += [("sequential", s, args.sequential_repeats) for s in args.sequential_sizes]
    for mode, size, repeats in plan:
        runs = unique_runs(journal, log_rows, contended)
        for _ in range(missing_repeats(runs, mode, n_cases(size), repeats)):
            forecasts = out_dir / f"forecasts_{mode}_{size}.csv" if mode == "sequential" else None
            if forecasts is not None and forecasts.exists():
                forecasts = None  # une seule copie des prévisions suffit
            metrics = _run_worker(args, mode, size, forecasts, purpose="benchmark")
            print(
                f"{mode:10s} n={metrics['n_cases']:3d} (reprise) "
                f"end_to_end={metrics['end_to_end_seconds']:.2f}s "
                f"peak_rss={metrics['peak_rss_mb']:.0f}MB",
                file=sys.stderr,
                flush=True,
            )
            journal.append(metrics)

    consistency = []
    for size in args.consistency_sizes:
        sequential = out_dir / f"forecasts_sequential_{size}.csv"
        if not sequential.exists():
            consistency.append({"size": size, "identical": None, "note": "pas de prévisions"})
            continue
        batch_path = out_dir / f"forecasts_batch_{size}.csv"
        _run_worker(args, "batch", size, batch_path, purpose="consistency")
        a, b = pd.read_csv(sequential), pd.read_csv(batch_path)
        consistency.append({"size": size, "rows": len(a), "identical": a.equals(b)})

    runs = unique_runs(journal, log_rows, contended)
    summary = []
    for mode in ("batch", "sequential"):
        for n in sorted({r["n_cases"] for r in runs if r["mode"] == mode}):
            group = [r for r in runs if r["mode"] == mode and r["n_cases"] == n]
            summary.append(_aggregate(group))
    return _report(args, summary, consistency, runs)


def _report(args, summary, consistency, raw) -> dict[str, Any]:
    return {
        "label": "REAL MEASUREMENTS on snapshot " + Path(args.snapshot_dir).name,
        "origin": args.origin,
        "cases_source": args.cases_label,
        "environment": _environment(),
        "summary": summary,
        "consistency_batch_vs_sequential": consistency,
        "raw": raw,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot-dir", required=True)
    parser.add_argument("--cases-csv", required=True)
    parser.add_argument("--cases-label", default="cases.csv")
    parser.add_argument("--origin", required=True)
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--mode", choices=("batch", "sequential"))
    parser.add_argument("--size", type=int)
    parser.add_argument("--forecasts-out")
    parser.add_argument("--sizes", type=int, nargs="*", default=[10, 25, 50, 112])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--sequential-sizes", type=int, nargs="*", default=[10, 25])
    parser.add_argument("--sequential-repeats", type=int, default=1)
    parser.add_argument("--consistency-size", type=int, default=10)
    parser.add_argument("--consistency-sizes", type=int, nargs="*", default=[])
    parser.add_argument("--purpose", choices=("benchmark", "consistency"))
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--partial-log")
    parser.add_argument(
        "--contended",
        nargs="*",
        default=[],
        help="mesures texte perturbées par une autre charge CPU, au format mode:n:repeat",
    )
    parser.add_argument("--out")
    args = parser.parse_args(argv)

    if args.worker:
        metrics = _worker(args)
        line = json.dumps(metrics, default=str)
        # Journal persistant : chaque mesure est conservée dès qu'elle est terminée
        # (écrit après la mesure, sans effet sur les temps).
        with journal_path(args).open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        print(line)
        return 0
    if not args.out:
        parser.error("--out est obligatoire hors mode --worker")
    report = _resume(args) if args.resume else _orchestrate(args)
    Path(args.out).write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
