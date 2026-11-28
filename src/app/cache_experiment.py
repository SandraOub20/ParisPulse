"""E5-CACHE-001 : prototypes de cache isolés et mesures froid / chaud.

**MESURES INTERMÉDIAIRES** de l'implémentation actuelle. Ce module n'est importé ni par
``orchestration``, ni par ``workflow``, ni par ``batch``, ni par l'interface : aucun cache n'est
intégré à l'application. Plan pré-enregistré : reports/experiments/E5-CACHE-001.md.

Couches :
- C1 ``HistoryStore`` : historique analysé, un fichier pickle par compteur ;
- C2 ``ForecastCache`` : prévision routée, clé complète (contrat §9) ;
- C3 ``SavedResultIndex`` : index ``case_id`` → prévisions E3 enregistrées.

Sécurité et intégrité : chaque fichier a une empreinte SHA-256 vérifiée **avant**
``pickle.loads`` ; toute incohérence (fichier absent, corrompu, clé ou instantané
différent) est un échec de lecture qui déclenche le calcul normal.

Commande ::

    python -m src.app.cache_experiment --snapshot-zip livraison/hist-20261117.zip \
        --snapshot-id hist-20261117 \
        --cases-ref origin/Team4:data/evaluation/proto-v1/cases.csv \
        --manifest-ref origin/Team4:data/evaluation/proto-v1/cases_manifest.json \
        --work-dir <dossier temporaire hors dépôt> --out-dir reports/experiments/E5-cache
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import platform
import statistics
import subprocess
import sys
import time
import zipfile
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from src.app import orchestration, routing, v1_service
from src.models.schemas import Case

EXPERIMENT_ID = "E5-CACHE-001"
STATUS = "interim_measurements_isolated_prototypes_not_integrated_application"
CACHE_FORMAT_VERSION = "c1"
ORIGIN = "2026-06-30T22:00:00+00:00"
SNAPSHOT_FILES = ("counters.csv", "inventory_quality.csv", "counts.csv")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _dir_size(path: Path) -> int:
    return sum(p.stat().st_size for p in Path(path).rglob("*") if p.is_file())


def _read_verified(path: Path, expected_sha: str) -> Any | None:
    """Lire un pickle seulement si son empreinte est celle attendue ; sinon ``None``."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    if sha256_bytes(data) != expected_sha:
        return None
    try:
        return pickle.loads(data)  # noqa: S301 - fichier écrit par ce module, empreinte vérifiée
    except Exception:  # noqa: BLE001 - entrée illisible : recalcul
        return None


def _write(path: Path, obj: Any) -> str:
    data = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)
    Path(path).write_bytes(data)
    return sha256_bytes(data)


# ------------------------------------------------------------------- C1 : historique


class HistoryStore:
    """Historique analysé d'un instantané, un fichier par compteur."""

    def __init__(self, root: Path, snapshot_sha: str):
        self.root, self.snapshot_sha = Path(root), snapshot_sha
        self.manifest_path = self.root / "manifest.json"
        self.misses = 0

    def build(self, history: pd.DataFrame) -> dict[str, Any]:
        self.root.mkdir(parents=True, exist_ok=True)
        counters = {}
        for i, (cid, frame) in enumerate(history.groupby(history["counter_id"].astype(str))):
            name = f"h{i:04d}.pkl"
            sha = _write(self.root / name, frame.reset_index(drop=True))
            counters[cid] = {"file": name, "sha256": sha, "rows": len(frame)}
        manifest = {
            "snapshot_sha": self.snapshot_sha,
            "format": CACHE_FORMAT_VERSION,
            "counters": counters,
        }
        self.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return manifest

    def _manifest(self) -> dict[str, Any] | None:
        try:
            manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        valid = (
            manifest.get("snapshot_sha") == self.snapshot_sha
            and manifest.get("format") == CACHE_FORMAT_VERSION
        )
        return manifest if valid else None

    def load(self, counter_id: str) -> pd.DataFrame | None:
        """Historique du compteur, ou ``None`` (absent, corrompu, autre instantané)."""
        manifest = self._manifest()
        entry = (manifest or {}).get("counters", {}).get(str(counter_id))
        frame = _read_verified(self.root / entry["file"], entry["sha256"]) if entry else None
        if frame is None:
            self.misses += 1
        return frame

    def loader(self, fallback: Callable[[str], pd.DataFrame]) -> Callable[[str], pd.DataFrame]:
        """Chargeur qui retombe sur le calcul normal en cas d'échec de lecture."""

        def load(counter_id: str) -> pd.DataFrame:
            frame = self.load(counter_id)
            return fallback(counter_id) if frame is None else frame

        return load


# ------------------------------------------------------------- C2 : prévision routée


def methods_fingerprint() -> str:
    """Empreinte du catalogue (noms, variantes, modes, disponibilité sur cette machine)."""
    table = orchestration.list_methods()[["name", "variant", "mode", "available", "reason"]]
    return sha256_bytes(table.to_csv(index=False).encode())[:16]


def artifacts_fingerprint(root: Path = v1_service.ROOT) -> str:
    """Empreinte du contenu des prévisions E3 enregistrées et des modèles (contrat §9).

    Le routage peut servir ces fichiers : leur ajout, modification ou suppression doit
    invalider C2. Recalculée à chaque clé ; son coût est inclus dans les temps à chaud.
    """
    root = Path(root)
    files = list((root / "data" / "prediction_results").glob("*/*.pred.csv"))
    files += [p for p in (root / "artifacts" / "models").rglob("*") if p.is_file()]
    parts = sorted((p.relative_to(root).as_posix(), sha256_bytes(p.read_bytes())) for p in files)
    return sha256_bytes(json.dumps(parts).encode())


@dataclass(frozen=True)
class ForecastKey:
    snapshot_sha: str
    context_version: str | None
    protocol_id: str
    case_id: str
    scenario: str
    local_budget_hours: int | None
    support_start: str | None
    support_end: str | None
    routing_version: str
    publication_lag_hours: int
    max_history_age_hours: int | None
    methods_fingerprint: str
    artifacts_fingerprint: str
    cache_format: str = CACHE_FORMAT_VERSION

    def digest(self) -> str:
        return sha256_bytes(json.dumps(asdict(self), sort_keys=True).encode())


def forecast_key(
    case: Case,
    *,
    snapshot_sha: str,
    publication_lag_hours: int,
    max_history_age_hours: int | None = routing.MAX_HISTORY_AGE_HOURS,
    context_version: str | None = None,
    catalogue: str | None = None,
    artifacts: str | None = None,
) -> ForecastKey:
    def iso(value: pd.Timestamp | None) -> str | None:
        return None if value is None else value.isoformat()

    return ForecastKey(
        snapshot_sha=snapshot_sha,
        context_version=context_version,
        protocol_id=case.protocol_id,
        case_id=case.case_id,
        scenario=case.scenario,
        local_budget_hours=case.local_budget_hours,
        support_start=iso(case.support_start),
        support_end=iso(case.support_end),
        routing_version=routing.ROUTING_VERSION,
        publication_lag_hours=publication_lag_hours,
        max_history_age_hours=max_history_age_hours,
        methods_fingerprint=catalogue or methods_fingerprint(),
        artifacts_fingerprint=artifacts or artifacts_fingerprint(),
    )


class ForecastCache:
    """Prévisions routées, une entrée par clé complète, intégrité vérifiée."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.reads = self.writes = self.hits = self.misses = 0

    def _paths(self, key: ForecastKey) -> tuple[Path, Path]:
        digest = key.digest()
        return self.root / f"{digest}.pkl", self.root / f"{digest}.sha256"

    def get(self, key: ForecastKey) -> dict[str, Any] | None:
        self.reads += 1
        data_path, sha_path = self._paths(key)
        try:
            expected = sha_path.read_text(encoding="utf-8").strip()
        except OSError:
            self.misses += 1
            return None
        entry = _read_verified(data_path, expected)
        if entry is None or entry.get("key") != asdict(key):
            self.misses += 1
            return None
        self.hits += 1
        return entry

    def put(self, key: ForecastKey, forecast: pd.DataFrame, meta: dict[str, Any]) -> None:
        self.writes += 1
        data_path, sha_path = self._paths(key)
        sha = _write(data_path, {"key": asdict(key), "forecast": forecast, "meta": meta})
        sha_path.write_text(sha, encoding="utf-8")


def forecast_with_cache(
    case: Case,
    load_history: Callable[[str], pd.DataFrame],
    cache: ForecastCache | None,
    key: ForecastKey | None,
    *,
    use_cache: bool = True,
    publication_lag_hours: int | None = None,
    max_history_age_hours: int | None = routing.MAX_HISTORY_AGE_HOURS,
) -> tuple[pd.DataFrame, dict[str, Any], bool]:
    """Prévision routée ; lit puis écrit le cache seulement si ``use_cache`` est vrai.

    Sur un échec de lecture (absent, corrompu, autre clé), la prévision est recalculée
    normalement par ``routing.route_forecast``. L'historique n'est chargé qu'en cas de calcul.
    """
    if use_cache and cache is not None and key is not None:
        entry = cache.get(key)
        if entry is not None:
            return entry["forecast"], entry["meta"], True
    decision = routing.route_forecast(
        case, load_history(case.counter_id), publication_lag_hours, max_history_age_hours
    )
    meta = {
        "status": decision.status,
        "reason": decision.reason,
        "selected_method": decision.selected_method,
        "method_run_id": decision.result.method_run_id,
        "routing_version": decision.routing_version,
    }
    if use_cache and cache is not None and key is not None:
        cache.put(key, decision.result.forecast, meta)
    return decision.result.forecast, meta, False


# --------------------------------------------------------- C3 : index des résultats E3


class SavedResultIndex:
    """Index ``case_id`` → lignes des prévisions E3 enregistrées (fichiers .pred.csv)."""

    def __init__(self, root: Path, sources_dir: Path):
        self.root, self.sources_dir = Path(root), Path(sources_dir)
        self.meta_path, self.data_path = self.root / "index.json", self.root / "index.pkl"

    def _sources(self) -> dict[str, str]:
        files = sorted(self.sources_dir.glob("*/*.pred.csv"))
        return {
            p.relative_to(self.sources_dir).as_posix(): sha256_bytes(p.read_bytes()) for p in files
        }

    def build(self) -> dict[str, Any]:
        self.root.mkdir(parents=True, exist_ok=True)
        frames = [
            pd.read_csv(
                self.sources_dir / name, dtype={"case_id": "string", "counter_id": "string"}
            )
            for name in self._sources()
        ]
        rows = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        index = {cid: g.reset_index(drop=True) for cid, g in rows.groupby("case_id", sort=False)}
        sha = _write(self.data_path, index)
        meta = {"sources": self._sources(), "sha256": sha, "n_cases": len(index)}
        self.meta_path.write_text(json.dumps(meta), encoding="utf-8")
        return meta

    def load(self) -> dict[str, pd.DataFrame] | None:
        """Index, ou ``None`` si absent, corrompu ou si un fichier source a changé."""
        try:
            meta = json.loads(self.meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if meta.get("sources") != self._sources():
            return None
        return _read_verified(self.data_path, meta.get("sha256", ""))


def saved_lookup(index: dict[str, pd.DataFrame], case: Case) -> pd.DataFrame:
    """Mêmes règles que ``v1_service.precomputed_new_forecast`` (vérifié par un test)."""
    if case.case_id not in index:
        raise FileNotFoundError(f"aucune prévision E3 enregistrée pour {case.case_id}")
    result = index[case.case_id]
    if result["method_run_id"].dropna().nunique() != 1:
        raise ValueError("E3 : plusieurs méthodes pour un cas, sélection manuelle requise")
    if "snapshot_id" in result and not result["snapshot_id"].astype(str).eq(case.snapshot_id).all():
        raise ValueError("E3 : snapshot différent de celui du cas")
    return result


# ------------------------------------------------------------------- mesures (workers)


def _cases(work: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    from src.app.benchmark_scale import select_cases

    cases = pd.read_csv(work / "cases.csv", dtype=str, keep_default_na=False)
    pool = cases.loc[cases["temporal_split"].eq("validation") & cases["origin"].eq(ORIGIN)]
    s3 = select_cases(pool, ORIGIN, 25)
    s4 = pool.loc[pool["scenario"].eq("new_site")].sort_values("case_id")
    return s3, s4


def _ctx(work: Path) -> dict[str, Any]:
    return json.loads((work / "context.json").read_text(encoding="utf-8"))


def _store(work: Path) -> HistoryStore:
    return HistoryStore(work / "c1", _ctx(work)["snapshot_sha"])


def _key(case: Case, work: Path) -> ForecastKey:
    ctx = _ctx(work)
    return forecast_key(case, snapshot_sha=ctx["snapshot_sha"], publication_lag_hours=ctx["lag"])


def _e2_loader(work: Path) -> Callable[[str], pd.DataFrame]:
    from src.models.known.predict import counts_history_loader

    return counts_history_loader("snapshot", path=work / "snapshot" / "counts.csv")


def worker(task: str, work: Path) -> dict[str, Any]:
    """Une mesure dans un processus neuf ; renvoie les durées et le pic mémoire."""
    from src.app import batch, coverage_report

    snap = work / "snapshot"
    s3, s4 = _cases(work)
    s1_counter = Case.from_row(s3.iloc[0]).counter_id
    out: dict[str, Any] = {"task": task}
    t0 = time.perf_counter()

    if task == "build_c1":
        _, history = coverage_report.load_snapshot(snap)
        manifest = _store(work).build(history)
        out.update(seconds=time.perf_counter() - t0, n_counters=len(manifest["counters"]))
        out["disk_bytes"] = _dir_size(work / "c1")
    elif task == "build_c3":
        meta = SavedResultIndex(
            work / "c3", v1_service.ROOT / "data" / "prediction_results"
        ).build()
        out.update(seconds=time.perf_counter() - t0, n_cases=meta["n_cases"])
        out["disk_bytes"] = _dir_size(work / "c3")
    elif task == "build_c2":
        cache, loader = ForecastCache(work / "c2"), _store(work).loader(lambda c: None)
        timings = []
        for _, row in s3.iterrows():
            case = Case.from_row(row)
            started = time.perf_counter()
            forecast_with_cache(case, loader, cache, _key(case, work))
            timings.append(time.perf_counter() - started)
        out.update(seconds=time.perf_counter() - t0, n_entries=cache.writes)
        out["per_entry_seconds"] = statistics.median(timings)
        out["disk_bytes"] = _dir_size(work / "c2")
    elif task in ("s1_cold", "s1_warm"):
        if task == "s1_cold":
            rows = v1_service.load_counter_history(snap, s1_counter)
        else:
            rows = _store(work).load(s1_counter)
        out.update(seconds=time.perf_counter() - t0, rows=len(rows))
    elif task in ("s2_cold", "s2_warm"):
        case = Case.from_row(s3.iloc[0])
        rows = _store(work).load(case.counter_id)
        started = time.perf_counter()
        if task == "s2_cold":
            forecast, _, hit = forecast_with_cache(
                case, lambda c: rows, None, None, use_cache=False
            )
        else:
            forecast, _, hit = forecast_with_cache(
                case, lambda c: rows, ForecastCache(work / "c2"), _key(case, work)
            )
        out.update(seconds=time.perf_counter() - started, cache_hit=hit)
    elif task in ("s3_cold", "s3_warm_c1", "s3_warm_c2"):
        hits = 0
        if task == "s3_cold":
            loader = _e2_loader(work)
        else:
            loader = _store(work).loader(lambda c: None)
        cache = ForecastCache(work / "c2") if task == "s3_warm_c2" else None
        for _, row in s3.iterrows():
            case = Case.from_row(row)
            key = _key(case, work) if cache is not None else None
            _, _, hit = forecast_with_cache(case, loader, cache, key, use_cache=cache is not None)
            hits += int(hit)
        out.update(seconds=time.perf_counter() - t0, n_cases=len(s3), cache_hits=hits)
    elif task in ("s4_cold", "s4_warm"):
        if task == "s4_cold":
            for _, row in s4.iterrows():
                v1_service.precomputed_new_forecast(Case.from_row(row))
        else:
            index = SavedResultIndex(
                work / "c3", v1_service.ROOT / "data" / "prediction_results"
            ).load()
            for _, row in s4.iterrows():
                saved_lookup(index, Case.from_row(row))
        out.update(seconds=time.perf_counter() - t0, n_cases=len(s4))
    elif task == "verify":
        out.update(verify_outputs(work, s3, s4, s1_counter))
    else:
        raise ValueError(task)
    out["peak_rss_mb"] = batch.peak_rss_mb()
    return out


def verify_outputs(work: Path, s3: pd.DataFrame, s4: pd.DataFrame, s1_counter: str) -> dict:
    """Sorties identiques avec et sans cache, sur données réelles."""
    store, cache, e2 = _store(work), ForecastCache(work / "c2"), _e2_loader(work)
    snap = work / "snapshot"
    cols = ["horizon", "target_timestamp", "y_pred", "method_used", "prediction_status"]

    def same(a: pd.DataFrame, b: pd.DataFrame) -> bool:
        return a[cols].reset_index(drop=True).equals(b[cols].reset_index(drop=True))

    s1_case = Case.from_row(s3.iloc[0])
    scan = v1_service.load_counter_history(snap, s1_counter)
    f_scan, _, _ = forecast_with_cache(s1_case, lambda c: scan, None, None, use_cache=False)
    f_store, _, _ = forecast_with_cache(
        s1_case, store.loader(lambda c: None), None, None, use_cache=False
    )

    s3_ok, s3_hits = True, 0
    for _, row in s3.iterrows():
        case = Case.from_row(row)
        cold, _, _ = forecast_with_cache(case, e2, None, None, use_cache=False)
        warm_c1, _, _ = forecast_with_cache(
            case, store.loader(lambda c: None), None, None, use_cache=False
        )
        warm_c2, _, hit = forecast_with_cache(
            case, store.loader(lambda c: None), cache, _key(case, work)
        )
        s3_hits += int(hit)
        s3_ok &= same(cold, warm_c1) and same(cold, warm_c2)

    index = SavedResultIndex(work / "c3", v1_service.ROOT / "data" / "prediction_results").load()
    s4_ok = all(
        v1_service.precomputed_new_forecast(Case.from_row(r))
        .reset_index(drop=True)
        .equals(saved_lookup(index, Case.from_row(r)).reset_index(drop=True))
        for _, r in s4.iterrows()
    )
    return {
        "s1_forecast_scan_vs_c1_identical": same(f_scan, f_store),
        "s3_forecasts_cold_vs_c1_vs_c2_identical": bool(s3_ok),
        "s3_cache_hits": s3_hits,
        "s3_cases": len(s3),
        "s4_saved_results_scan_vs_c3_identical": bool(s4_ok),
        "s4_cases": len(s4),
    }


# ----------------------------------------------------------------------- orchestrateur

PLAN = [
    ("build_c1", 1),
    ("build_c3", 1),
    ("build_c2", 1),
    ("verify", 1),
    ("s1_cold", 5),
    ("s1_warm", 5),
    ("s2_cold", 5),
    ("s2_warm", 5),
    ("s3_cold", 3),
    ("s3_warm_c1", 3),
    ("s3_warm_c2", 3),
    ("s4_cold", 5),
    ("s4_warm", 5),
]


def masked_command(argv: list[str], work: Path) -> str:
    """Commande à publier, sans le chemin personnel du dossier de travail."""
    work = Path(work)
    parts = []
    for arg in argv:
        flag, sep, _ = arg.partition("=")
        if Path(arg) == work:
            arg = "<work-dir>"
        elif sep and flag == "--work-dir":
            arg = "--work-dir=<work-dir>"
        parts.append(arg)
    return "python -m src.app.cache_experiment " + " ".join(parts)


def _run_worker(task: str, work: Path, timeout_seconds: float) -> dict[str, Any]:
    command = [
        sys.executable,
        "-m",
        "src.app.cache_experiment",
        "--worker",
        task,
        "--work-dir",
        str(work),
    ]
    started = time.perf_counter()
    done = subprocess.run(
        command, capture_output=True, text=True, check=True, timeout=timeout_seconds
    )
    record = json.loads(done.stdout.strip().splitlines()[-1])
    record["process_wall_seconds"] = time.perf_counter() - started
    return record


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    def med(task: str) -> float | None:
        values = [r["seconds"] for r in records if r["task"] == task]
        return statistics.median(values) if values else None

    def one(task: str) -> dict[str, Any]:
        return next((r for r in records if r["task"] == task), {})

    layers = {}
    for name, cold, warm, build, per_request in (
        ("C1_history_s1", "s1_cold", "s1_warm", "build_c1", 1),
        ("C2_forecast_s2", "s2_cold", "s2_warm", "build_c2", 1),
        ("C1_history_s3_batch", "s3_cold", "s3_warm_c1", "build_c1", 25),
        ("C2_forecast_s3_batch", "s3_cold", "s3_warm_c2", "build_c2", 25),
        ("C3_saved_index_s4", "s4_cold", "s4_warm", "build_c3", 15),
    ):
        c, w = med(cold), med(warm)
        b = one(build)
        build_s = b.get("seconds")
        if name.startswith("C2"):
            # Surcoût d'écriture par entrée : calcul + écriture, moins le calcul seul (S2).
            per_entry, compute = b.get("per_entry_seconds"), med("s2_cold")
            build_s = (
                None if per_entry is None or compute is None else max(per_entry - compute, 0.0)
            )
        saving = None if c is None or w is None else (c - w) / per_request
        layers[name] = {
            "cold_median_s": c,
            "warm_median_s": w,
            "warm_over_cold": None if not c or w is None else w / c,
            "build_seconds": build_s,
            "build_scope": "write overhead per entry" if name.startswith("C2") else "whole layer",
            "disk_bytes": b.get("disk_bytes"),
            "saving_per_request_s": saving,
            "break_even_requests": (
                None if not saving or saving <= 0 or build_s is None else build_s / saving
            ),
            "peak_rss_mb_cold": max(
                (r["peak_rss_mb"] for r in records if r["task"] == cold), default=None
            ),
            "peak_rss_mb_warm": max(
                (r["peak_rss_mb"] for r in records if r["task"] == warm), default=None
            ),
        }
    return layers


def main(argv: list[str] | None = None) -> int:
    from src.app import coverage_report, method_selection

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--worker")
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--snapshot-zip", type=Path)
    parser.add_argument("--snapshot-id")
    parser.add_argument("--cases-ref")
    parser.add_argument("--manifest-ref")
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--max-minutes", type=float, default=25.0)
    args = parser.parse_args(argv)

    if args.worker:
        print(json.dumps(worker(args.worker, args.work_dir), default=str))
        return 0

    started = time.perf_counter()
    work, out = args.work_dir, args.out_dir
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    cases_bytes = method_selection._git_show(args.cases_ref)
    manifest_e4 = json.loads(method_selection._git_show(args.manifest_ref))
    with zipfile.ZipFile(args.snapshot_zip) as archive:
        prefix = f"data/processed/{args.snapshot_id}/"
        for name in SNAPSHOT_FILES:
            target = work / "snapshot" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(prefix + name))
    counts_sha = coverage_report._sha256(work / "snapshot" / "counts.csv")
    hashes = method_selection.check_hashes(cases_bytes, manifest_e4, counts_sha)
    (work / "cases.csv").write_bytes(cases_bytes)
    from src.app.routing import _publication_lag

    ctx = {"snapshot_sha": counts_sha, "lag": _publication_lag()}
    (work / "context.json").write_text(json.dumps(ctx), encoding="utf-8")

    journal = out / "journal.jsonl"
    records, stopped = [], None
    for task, repeats in PLAN:
        for i in range(repeats):
            elapsed = (time.perf_counter() - started) / 60
            if elapsed > args.max_minutes:
                stopped = f"budget de {args.max_minutes} min dépassé avant {task} #{i + 1}"
                break
            remaining = max(args.max_minutes * 60 - (time.perf_counter() - started), 1.0)
            try:
                record = _run_worker(task, work, remaining)
            except subprocess.TimeoutExpired:
                stopped = f"budget de {args.max_minutes} min dépassé pendant {task} #{i + 1}"
                break
            record.update(repeat=i + 1, finished_at=pd.Timestamp.now(tz="UTC").isoformat())
            with journal.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, default=str) + "\n")
            print(f"{task} #{i + 1}: {record.get('seconds')}", file=sys.stderr, flush=True)
            records.append(record)
        if stopped:
            break

    verify = next((r for r in records if r["task"] == "verify"), {})
    summary = {
        "experiment_id": EXPERIMENT_ID,
        "status": STATUS,
        "complete": stopped is None,
        "stopped_reason": stopped,
        "layers": summarize(records),
        "output_checks": {k: v for k, v in verify.items() if k not in ("task", "peak_rss_mb")},
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    manifest = {
        "experiment_id": EXPERIMENT_ID,
        "status": STATUS,
        "data_label": f"real:{args.snapshot_id}",
        "hash_checks": hashes,
        "snapshot_counts_sha256": counts_sha,
        "routing_version": routing.ROUTING_VERSION,
        "freshness_threshold_hours": routing.MAX_HISTORY_AGE_HOURS,
        "methods_fingerprint": methods_fingerprint(),
        "cache_format": CACHE_FORMAT_VERSION,
        "plan": PLAN,
        "max_minutes": args.max_minutes,
        "elapsed_seconds": round(time.perf_counter() - started, 1),
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "work_dir_outside_repository": True,
        "command": masked_command(argv or sys.argv[1:], work),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, default=str), encoding="utf-8"
    )
    print(json.dumps({"complete": summary["complete"], "stopped": stopped}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
