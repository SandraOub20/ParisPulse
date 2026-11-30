"""E5-SELECT-001 : comparer les deux références E2 sur le bloc de validation.

**PREUVE E5 PROVISOIRE** : protocole d'évaluation non validé par le professeur ; ce n'est
pas le score officiel d'E4. Plan pré-enregistré : reports/experiments/E5-SELECT-001.md.

Commande ::

    python -m src.app.method_selection --snapshot-zip livraison/hist-20261117.zip \
        --snapshot-id hist-20261117 \
        --cases-ref origin/Team4:data/evaluation/proto-v1/cases.csv \
        --manifest-ref origin/Team4:data/evaluation/proto-v1/cases_manifest.json \
        --out-dir reports/experiments/E5-selection

Garde-fous :
- seuls les cas ``known_site`` du bloc ``validation`` sont gardés ; toute heure cible
  postérieure à la fin de validation déclarée par le manifeste E4 est refusée ;
- empreintes des cas et de ``counts.csv`` contrôlées contre le manifeste E4 ;
- chaque méthode est appelée seule (``orchestration.request_forecast``) ; erreurs par
  ``v1_service.evaluate_local`` ; comparaison sur l'intersection des cas complets avec le
  même masque d'heures évaluables (vérifié) ; MAE par compteur puis moyenne non pondérée.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import platform
import subprocess
import sys
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.app import orchestration, routing, v1_service
from src.models.schemas import Case

EXPERIMENT_ID = "E5-SELECT-001"
EVIDENCE_STATUS = "provisional_E5_evidence_protocol_not_validated_not_official_E4_score"
METHODS = ("e2-weekly-naive", "e2-weekly-profile-median")
CURRENT_PREFERRED = "e2-weekly-naive"
CHALLENGER = "e2-weekly-profile-median"
N_BOOT = 2000
SEED = 20261124
LOCAL_TZ = "Europe/Paris"
SCORES_COLUMNS = [
    "experiment_id",
    "scenario",
    "temporal_split",
    "method_run_id",
    "comparison_population_id",
    "n_expected_cases",
    "n_complete_cases",
    "n_compared_cases",
    "n_compared_hours",
    "n_evaluable_counters",
    "mae_macro",
    "rmse",
    "bias",
    "coverage_24h",
    "n_fallback_cases",
    "protocol_id",
    "snapshot_id",
]
ERROR_COLUMNS = [
    "case_id",
    "counter_id",
    "method",
    "horizon",
    "y_true",
    "y_pred",
    "evaluable",
]


# ------------------------------------------------------------------------- garde-fous


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validation_target_limit(manifest: dict[str, Any]) -> pd.Timestamp:
    """Première heure **après** la validation : lendemain de la date de fin, minuit local."""
    end_day = manifest["periods"]["validation"][1]
    return (pd.Timestamp(end_day) + pd.Timedelta(days=1)).tz_localize(LOCAL_TZ).tz_convert("UTC")


def select_validation_cases(cases: pd.DataFrame, manifest: dict[str, Any]) -> pd.DataFrame:
    """Garder les cas sites connus de validation ; refuser toute cible hors validation."""
    keep = cases["scenario"].eq("known_site") & cases["temporal_split"].eq("validation")
    selected = cases.loc[keep].copy()
    origins = pd.to_datetime(selected["origin"], utc=True, format="ISO8601")
    last_target = origins + pd.Timedelta(hours=23)
    limit = validation_target_limit(manifest)
    if (last_target >= limit).any():
        bad = selected.loc[last_target >= limit, "case_id"].iloc[0]
        raise ValueError(f"cas {bad} : heure cible au-delà de la validation ({limit})")
    if selected["temporal_split"].ne("validation").any():  # garde-fou redondant
        raise ValueError("cas hors validation détecté")
    return selected.sort_values("case_id").reset_index(drop=True)


def check_hashes(
    cases_bytes: bytes, manifest: dict[str, Any], counts_sha256: str | None
) -> dict[str, bool]:
    """Empreintes des cas et de counts.csv égales à celles déclarées par E4."""
    checks = {"cases_sha256": sha256_bytes(cases_bytes) == manifest.get("cases_sha256")}
    if counts_sha256 is not None:
        expected = (manifest.get("inputs_sha256") or {}).get("counts.csv")
        checks["counts_sha256"] = counts_sha256 == expected
    failed = [k for k, ok in checks.items() if not ok]
    if failed:
        raise ValueError(f"empreinte différente du manifeste E4 : {failed}")
    return checks


def excluded_cases_summary(cases: pd.DataFrame, selected: pd.DataFrame) -> dict[str, int]:
    """Cas du fichier écartés, par bloc temporel et scénario (aucun n'est calculé)."""
    excluded = cases.loc[~cases["case_id"].isin(selected["case_id"])]
    counts = excluded.groupby(["temporal_split", "scenario"]).size()
    return {f"{split}/{scenario}": int(n) for (split, scenario), n in counts.items()}


def trim_history_to_validation(
    history: pd.DataFrame, manifest: dict[str, Any]
) -> tuple[pd.DataFrame, int]:
    """Retirer toute mesure postérieure à la validation : la période de test n'entre jamais."""
    limit = validation_target_limit(manifest)
    stamps = pd.to_datetime(history["timestamp"], utc=True, format="ISO8601")
    keep = stamps < limit
    return history.loc[keep].reset_index(drop=True), int((~keep).sum())


def method_inputs(case: Case, history: pd.DataFrame, method: str) -> dict[str, Any]:
    """Entrées qu'une méthode E2 recevrait, préparées **sans prévoir**.

    Même chemin que l'adaptateur de l'orchestration (mesures publiées seules), puis
    ``build_inputs`` d'E2 (filtrage causal, sans calcul de prévision). Le masque des heures
    évaluables vient des observations cibles (``count_raw`` présent et ``is_scoreable``).
    """
    from src.models.known.predict import build_inputs
    from src.models.schemas import target_timestamps

    info = orchestration.get_method_info(method)
    if info is None or info.team != "E2" or info.mode != orchestration.LIVE:
        raise ValueError(f"{method} : seules les méthodes E2 calculées à la demande sont prévues")
    inputs = build_inputs(case, orchestration._measured_history(history))
    used = inputs.history[["timestamp", "interval_end", "count"]]
    fingerprint = hashlib.sha256(
        pd.util.hash_pandas_object(used, index=False).to_numpy().tobytes()
    ).hexdigest()
    targets = target_timestamps(case.origin)
    obs = history.loc[history["counter_id"].astype(str) == case.counter_id]
    obs = obs.assign(ts=pd.to_datetime(obs["timestamp"], utc=True, format="ISO8601"))
    obs = obs.set_index("ts")
    aligned = obs.reindex(targets["target_timestamp"])
    evaluable = (
        aligned["count_raw"].notna()
        & v1_service.bool_series(aligned["is_scoreable"].fillna(False)).to_numpy()
    )
    return {
        "information_cutoff": inputs.information_cutoff,
        "input_fingerprint": fingerprint,
        "n_input_rows": len(used),
        "evaluable_horizons": tuple(targets["horizon"][evaluable.to_numpy()].tolist()),
    }


def dry_run_checks(
    cases: pd.DataFrame,
    load_history: Callable[[str], pd.DataFrame],
    methods: Iterable[str] = METHODS,
    publication_lag_hours: int | None = None,
) -> dict[str, Any]:
    """Vérifier, sans aucune prévision, que les méthodes reçoivent exactement la même chose."""
    methods = tuple(methods)
    lag = routing._publication_lag() if publication_lag_hours is None else publication_lag_hours
    per_method_ids = {m: [] for m in methods}
    n_hours = n_without = 0
    for _, row in cases.iterrows():
        case = Case.from_row(row)
        history = load_history(case.counter_id)
        seen = []
        for method in methods:
            per_method_ids[method].append(case.case_id)
            seen.append(method_inputs(case, history, method))
        first = seen[0]
        for other in seen[1:]:
            for key in ("information_cutoff", "input_fingerprint", "evaluable_horizons"):
                if other[key] != first[key]:
                    raise ValueError(f"{case.case_id} : {key} différent entre méthodes")
        if first["information_cutoff"] != case.origin - pd.Timedelta(hours=lag):
            raise ValueError(f"{case.case_id} : coupure différente de origine - {lag} h")
        n_hours += len(first["evaluable_horizons"])
        n_without += int(not first["evaluable_horizons"])
    ids = list(per_method_ids.values())
    if any(i != ids[0] for i in ids[1:]):
        raise ValueError("identifiants de cas différents entre méthodes")
    return {
        "methods": list(methods),
        "n_cases_checked": len(cases),
        "identical_case_ids": True,
        "identical_inputs": True,
        "identical_cutoffs": True,
        "cutoff_rule": f"origin - {lag} h",
        "identical_evaluable_masks": True,
        "n_evaluable_target_hours": n_hours,
        "n_cases_without_evaluable_hour": n_without,
        "forecasts_computed": 0,
        "scores_computed": 0,
    }


# ------------------------------------------------------------------------------ calcul


def evaluate_case(
    case: Case,
    history: pd.DataFrame,
    methods: Iterable[str] = METHODS,
    max_history_age_hours: int | None = routing.MAX_HISTORY_AGE_HOURS,
) -> tuple[list[dict[str, Any]], pd.DataFrame]:
    """Prévoir avec chaque méthode puis calculer les erreurs horaires (sans routage)."""
    profile = routing.history_profile(case, history)
    stale = profile.is_stale(max_history_age_hours)
    meta, frames = [], []
    for method in methods:
        result = orchestration.request_forecast(case, method, history)
        statuses = result.forecast["prediction_status"].astype(str)
        meta.append(
            {
                "case_id": case.case_id,
                "counter_id": case.counter_id,
                "method": method,
                "method_run_id": result.method_run_id,
                "status": result.status,
                "complete": result.is_complete,
                "fallback": bool(statuses.eq("fallback").any()),
                "stale": stale,
            }
        )
        if not result.is_complete:
            continue
        errors = v1_service.evaluate_local(case, result.forecast, history)["errors"]
        frames.append(
            pd.DataFrame(
                {
                    "case_id": case.case_id,
                    "counter_id": case.counter_id,
                    "method": method,
                    "horizon": errors["horizon"].astype(int),
                    "y_true": errors["y_true"],
                    "y_pred": errors["y_pred"],
                    "evaluable": errors["is_scoreable"].astype(bool),
                }
            )
        )
    errors = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=ERROR_COLUMNS)
    return meta, errors


def run_cases(
    cases: pd.DataFrame,
    load_history: Callable[[str], pd.DataFrame],
    methods: Iterable[str] = METHODS,
    progress_every: int = 500,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    methods = tuple(methods)
    metas, errors = [], []
    started = time.perf_counter()
    for i, (_, row) in enumerate(cases.iterrows(), start=1):
        case = Case.from_row(row)
        meta, err = evaluate_case(case, load_history(case.counter_id), methods)
        metas.extend(meta)
        errors.append(err)
        if progress_every and i % progress_every == 0:
            print(f"{i}/{len(cases)} cas, {time.perf_counter() - started:.0f} s", file=sys.stderr)
    meta_df = pd.DataFrame(metas)
    err_df = pd.concat(errors, ignore_index=True) if errors else pd.DataFrame(columns=ERROR_COLUMNS)
    return meta_df, err_df


# ------------------------------------------------------------------------- agrégation


def comparison_population(meta: pd.DataFrame, methods: Iterable[str], fresh_only: bool) -> set:
    """Intersection des cas complets de toutes les méthodes (et non périmés si demandé)."""
    methods = tuple(methods)
    sets = []
    for method in methods:
        rows = meta.loc[(meta["method"] == method) & meta["complete"]]
        if fresh_only:
            rows = rows.loc[~rows["stale"]]
        sets.append(set(rows["case_id"]))
    return set.intersection(*sets) if sets else set()


def check_same_mask(errors: pd.DataFrame, methods: Iterable[str]) -> None:
    """Même ensemble (cas, horizon) évaluable pour toutes les méthodes."""
    masks = []
    for method in methods:
        sub = errors.loc[(errors["method"] == method) & errors["evaluable"]]
        masks.append(set(zip(sub["case_id"], sub["horizon"], strict=True)))
    if any(m != masks[0] for m in masks[1:]):
        raise ValueError("masques d'heures évaluables différents entre méthodes")


def per_counter(errors: pd.DataFrame, counters: Iterable[str]) -> pd.DataFrame:
    """MAE, RMSE, biais et WAPE par compteur ; ``NaN`` si aucune heure évaluable."""
    ev = errors.loc[errors["evaluable"]].copy()
    ev["err"] = ev["y_pred"] - ev["y_true"]
    grouped = ev.groupby("counter_id")
    table = pd.DataFrame(
        {
            "n_hours": grouped.size(),
            "mae": grouped["err"].apply(lambda e: e.abs().mean()),
            "rmse": grouped["err"].apply(lambda e: float(np.sqrt((e**2).mean()))),
            "bias": grouped["err"].mean(),
            "sum_abs_err": grouped["err"].apply(lambda e: e.abs().sum()),
            "sum_true": grouped["y_true"].sum(),
        }
    )
    table = table.reindex(sorted(set(counters)))
    table["n_hours"] = table["n_hours"].fillna(0).astype(int)
    table["wape"] = table["sum_abs_err"] / table["sum_true"].where(table["sum_true"] > 0)
    return table


def score_method(
    meta: pd.DataFrame,
    errors: pd.DataFrame,
    method: str,
    population: set,
    population_id: str,
    protocol_id: str,
    snapshot_id: str,
) -> tuple[dict[str, Any], pd.DataFrame]:
    rows = meta.loc[meta["method"] == method]
    counters = rows["counter_id"].unique()
    errs = errors.loc[(errors["method"] == method) & errors["case_id"].isin(population)]
    table = per_counter(errs, counters)
    evaluable = table.loc[table["n_hours"] > 0]
    score = {
        "experiment_id": EXPERIMENT_ID,
        "scenario": "known_site",
        "temporal_split": "validation",
        "method_run_id": rows["method_run_id"].iloc[0] if len(rows) else method,
        "comparison_population_id": population_id,
        "n_expected_cases": len(rows),
        "n_complete_cases": int(rows["complete"].sum()),
        "n_compared_cases": len(population),
        "n_compared_hours": int(table["n_hours"].sum()),
        "n_evaluable_counters": len(evaluable),
        "mae_macro": float(evaluable["mae"].mean()) if len(evaluable) else None,
        "rmse": float(evaluable["rmse"].mean()) if len(evaluable) else None,
        "bias": float(evaluable["bias"].mean()) if len(evaluable) else None,
        "coverage_24h": float(rows["complete"].mean()) if len(rows) else None,
        "n_fallback_cases": int(rows["fallback"].sum()),
        "protocol_id": protocol_id,
        "snapshot_id": snapshot_id,
    }
    return score, table


def paired_bootstrap(
    diffs: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED
) -> tuple[float, float, float]:
    """Moyenne des différences par compteur et IC à 95 % (percentiles), tirages appariés."""
    diffs = np.asarray(diffs, dtype=float)
    if diffs.size == 0:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    samples = rng.choice(diffs, size=(n_boot, diffs.size), replace=True).mean(axis=1)
    low, high = np.percentile(samples, [2.5, 97.5])
    return float(diffs.mean()), float(low), float(high)


def decide(mean_diff: float, ci_high: float) -> dict[str, Any]:
    """Règle pré-enregistrée : le profil n'est préféré que s'il est nettement meilleur."""
    better = bool(np.isfinite(mean_diff) and mean_diff < 0 and ci_high < 0)
    return {
        "preferred_method": CHALLENGER if better else CURRENT_PREFERRED,
        "change_of_order_supported": better,
        "rule": "challenger only if mean(d_c) < 0 and upper 95% bound < 0; else keep current",
        "status": EVIDENCE_STATUS,
    }


def analyse(
    meta: pd.DataFrame,
    errors: pd.DataFrame,
    protocol_id: str,
    snapshot_id: str,
    methods: Iterable[str] = METHODS,
    n_boot: int = N_BOOT,
    seed: int = SEED,
) -> dict[str, Any]:
    """Scores principaux et secondaires, comparaison appariée, décision et diagnostics."""
    methods = tuple(methods)
    scores, per_counter_tables, comparisons = [], {}, {}
    for population_id, fresh in (
        ("intersection_complete", False),
        ("intersection_complete_fresh", True),
    ):
        population = comparison_population(meta, methods, fresh_only=fresh)
        pop_errors = errors.loc[errors["case_id"].isin(population)]
        check_same_mask(pop_errors, methods)
        tables = {}
        for method in methods:
            score, table = score_method(
                meta, errors, method, population, population_id, protocol_id, snapshot_id
            )
            scores.append(score)
            tables[method] = table
        per_counter_tables[population_id] = tables
        a, b = tables[CURRENT_PREFERRED]["mae"], tables[CHALLENGER]["mae"]
        both = a.notna() & b.notna()
        diffs = (b - a)[both].to_numpy()
        mean_diff, low, high = paired_bootstrap(diffs, n_boot, seed)
        comparisons[population_id] = {
            "n_counters": int(both.sum()),
            "mean_diff_challenger_minus_current": mean_diff,
            "ci95": [low, high],
            "challenger_better_counters": int((diffs < 0).sum()),
            "current_better_counters": int((diffs > 0).sum()),
            "ties": int((diffs == 0).sum()),
        }
    main = comparisons["intersection_complete"]
    decision = decide(main["mean_diff_challenger_minus_current"], main["ci95"][1])

    population = comparison_population(meta, methods, fresh_only=False)
    ev = errors.loc[errors["case_id"].isin(population) & errors["evaluable"]].copy()
    ev["abs_err"] = (ev["y_pred"] - ev["y_true"]).abs()
    by_horizon = ev.pivot_table(index="horizon", columns="method", values="abs_err", aggfunc="mean")
    wape = {
        m: float(
            ev.loc[ev["method"] == m, "abs_err"].sum() / ev.loc[ev["method"] == m, "y_true"].sum()
        )
        for m in methods
    }
    return {
        "scores": pd.DataFrame(scores, columns=SCORES_COLUMNS),
        "per_counter": per_counter_tables,
        "comparisons": comparisons,
        "decision": decision,
        "by_horizon": by_horizon,
        "wape_global_diagnostic": wape,
    }


# ------------------------------------------------------------------------ commande


def dry_run_report(
    cases: pd.DataFrame,
    selected: pd.DataFrame,
    manifest: dict[str, Any],
    hashes: dict[str, bool],
    history: pd.DataFrame,
    n_history_rows_dropped: int,
    cases_bytes: bytes,
    loader: Callable[[str], pd.DataFrame],
) -> dict[str, Any]:
    """Résumé des contrôles réels, sans aucune prévision ni score."""
    origins = pd.to_datetime(selected["origin"], utc=True, format="ISO8601")
    limit = validation_target_limit(manifest)
    last_history = pd.to_datetime(history["timestamp"], utc=True, format="ISO8601").max()
    return {
        "evidence_status": EVIDENCE_STATUS,
        "fingerprints": {
            "cases_sha256": sha256_bytes(cases_bytes),
            "cases_sha256_expected": manifest.get("cases_sha256"),
            "counts_sha256_expected": (manifest.get("inputs_sha256") or {}).get("counts.csv"),
            "checks": hashes,
        },
        "n_cases_in_file": len(cases),
        "splits_in_file": cases["temporal_split"].value_counts().to_dict(),
        "excluded_cases": excluded_cases_summary(cases, selected),
        "n_selected": len(selected),
        "selected_splits": selected["temporal_split"].value_counts().to_dict(),
        "selected_scenarios": selected["scenario"].value_counts().to_dict(),
        "n_counters": int(selected["counter_id"].nunique()),
        "n_origins": int(selected["origin"].nunique()),
        "first_origin": origins.min().isoformat(),
        "last_target": (origins.max() + pd.Timedelta(hours=23)).isoformat(),
        "validation_target_limit": limit.isoformat(),
        "all_targets_before_limit": bool(((origins + pd.Timedelta(hours=23)) < limit).all()),
        "history_rows_dropped_after_limit": n_history_rows_dropped,
        "last_history_timestamp_kept": last_history.isoformat(),
        "method_checks": dry_run_checks(selected, loader),
    }


def _git_show(ref: str) -> bytes:
    return subprocess.run(["git", "show", ref], capture_output=True, check=True).stdout


def main(argv: list[str] | None = None) -> int:
    from src.app import batch, coverage_report

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot-zip", type=Path, required=True)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument(
        "--cases-ref", required=True, help="référence git rev:chemin (lecture seule)"
    )
    parser.add_argument("--manifest-ref", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--errors-out", type=Path, help="erreurs horaires (hors dépôt)")
    parser.add_argument("--limit-cases", type=int, help="essai technique uniquement")
    parser.add_argument("--n-boot", type=int, default=N_BOOT)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument(
        "--dry-run", action="store_true", help="contrôles seulement : aucune prévision ni erreur"
    )
    args = parser.parse_args(argv)

    started = time.perf_counter()
    cases_bytes = _git_show(args.cases_ref)
    manifest = json.loads(_git_show(args.manifest_ref))
    with coverage_report.snapshot_directory(None, args.snapshot_zip, args.snapshot_id) as snap:
        counts_sha = coverage_report._sha256(snap / "counts.csv")
        hashes = check_hashes(cases_bytes, manifest, counts_sha)
        _, history = coverage_report.load_snapshot(snap)
    history, n_dropped = trim_history_to_validation(history, manifest)
    cases = pd.read_csv(io.BytesIO(cases_bytes), dtype=str, keep_default_na=False)
    selected = select_validation_cases(cases, manifest)
    if args.limit_cases:
        selected = selected.head(args.limit_cases)
    loader = batch.preloaded_loader(history)
    if args.dry_run:
        print(
            json.dumps(
                dry_run_report(
                    cases, selected, manifest, hashes, history, n_dropped, cases_bytes, loader
                ),
                indent=2,
                default=str,
            )
        )
        return 0
    meta, errors = run_cases(selected, loader)
    protocol_id = str(selected["protocol_id"].iloc[0])
    result = analyse(
        meta, errors, protocol_id, args.snapshot_id, n_boot=args.n_boot, seed=args.seed
    )

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    result["scores"].to_csv(out / "scores.csv", index=False)
    rows = []
    for population_id, tables in result["per_counter"].items():
        for method, table in tables.items():
            rows.append(table.assign(method=method, comparison_population_id=population_id))
    pd.concat(rows).rename_axis("counter_id").reset_index().to_csv(
        out / "per_counter.csv", index=False
    )
    result["by_horizon"].to_csv(out / "mae_by_horizon_diagnostic.csv")
    if args.errors_out:
        errors.to_csv(args.errors_out, index=False)
    record = {
        "experiment_id": EXPERIMENT_ID,
        "evidence_status": EVIDENCE_STATUS,
        "label": "real:" + args.snapshot_id,
        "cases_ref": args.cases_ref,
        "cases_sha256": sha256_bytes(cases_bytes),
        "hash_checks": hashes,
        "validation_target_limit": validation_target_limit(manifest).isoformat(),
        "n_cases_in_file": len(cases),
        "n_validation_cases": len(selected),
        "limit_cases": args.limit_cases,
        "test_cases_used": int(selected["temporal_split"].ne("validation").sum()),
        "methods": list(METHODS),
        "n_boot": args.n_boot,
        "seed": args.seed,
        "comparisons": result["comparisons"],
        "decision": result["decision"],
        "wape_global_diagnostic": result["wape_global_diagnostic"],
        "routing_version_unchanged": routing.ROUTING_VERSION,
        "freshness_threshold_hours": routing.MAX_HISTORY_AGE_HOURS,
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "elapsed_seconds": round(time.perf_counter() - started, 1),
        "command": "python -m src.app.method_selection " + " ".join(argv or sys.argv[1:]),
    }
    (out / "manifest.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )
    print(json.dumps({"decision": record["decision"], "comparisons": record["comparisons"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
