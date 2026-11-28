"""Parcours complet E5 : du compteur choisi à la prévision vérifiée et expliquée.

Responsabilité « Application et passage à l'échelle » (parcours complet). Ce module
n'implémente ni prévision, ni couverture, ni validation : il enchaîne les fonctions
existantes et rend chaque étape visible.

1. Compteur inventorié (rôle de site E1, scénario).
2. Historique du compteur (lignes, mesures publiées, période).
3. Disponibilité, suffisance et fraîcheur (``routing.history_profile`` via
   ``coverage.assess_case``).
4. Statut de couverture et méthodes éligibles (``coverage.assess_case``).
5. Routage ``routing.ROUTING_VERSION`` (plan ``routing.plan_route``).
6. Exécution de la méthode retenue (``routing.route_forecast`` → ``orchestration``).
   Source indiquée : prévision **calculée à la demande** ou résultat E3 **enregistré**,
   lu sans recalcul.
7. Vérification : validateur V1 existant (``v1_service.validate_forecast``) et contrôles
   affichés (24 horizons, heures, valeurs non négatives, statuts).
8. Explication : méthode retenue, méthodes écartées, repli, erreurs, indisponibilités.

Contre-vérification « routage seul » : quand la couverture refuse un cas sur ses données
(``data_unavailable``, ``insufficient_history``, ``stale_history``), le parcours indique
ce que ``routing.route_forecast`` renverrait seul (c'est ce que fait ``batch``). Une
différence est **signalée, pas corrigée** (incohérence documentée, option (a)).

Le parcours s'arrête à la prévision vérifiée : pas de révélation des observations ni de
score (responsabilités d'un autre membre E5 et d'E4).

Commande de démonstration sur données réelles ::

    python -m src.app.workflow --snapshot-zip livraison/hist-20261117.zip \
        --snapshot-id hist-20261117 \
        --cases-ref origin/Team4:data/evaluation/proto-v1/cases.csv \
        --manifest-ref origin/Team4:data/evaluation/proto-v1/cases_manifest.json \
        --out-dir reports/experiments/E5-workflow-demo \
        --report-md reports/experiments/E5-workflow-demo.md
"""

from __future__ import annotations

import argparse
import io
import json
import math
import platform
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.app import coverage, orchestration, routing, v1_service
from src.models.schemas import Case

SOURCE_LIVE = "computed_live"
SOURCE_SAVED = "saved_result_read_not_recalculated"
SOURCE_NONE = "no_method_executed"
DATA_REFUSALS = (
    coverage.STATUS_DATA_UNAVAILABLE,
    coverage.STATUS_INSUFFICIENT,
    coverage.STATUS_STALE,
)
ALLOWED_STATUSES = ("ok", "fallback", "unavailable", "error")

# Scénarios de démonstration réels (origines de validation uniquement).
DEFAULT_SCENARIOS: list[dict[str, Any]] = [
    {
        "id": "R1-site-connu-recent",
        "title": "Site connu à historique récent : méthode préférée calculée à la demande",
        "counter_id": "100003096-353242251",
        "origin": "2026-06-30T22:00:00+00:00",
    },
    {
        "id": "R2-site-connu-perime",
        "title": "Site connu dont la dernière mesure est trop ancienne",
        "counter_id": "100047545-103047545",
        "origin": "2026-06-30T22:00:00+00:00",
    },
    {
        "id": "R3-nouveau-site-resultat-enregistre",
        "title": "Nouveau site, cas E4 : résultat E3 enregistré, lu sans recalcul",
        "counter_id": "100042374-109042374",
        "e4_case_id": "100042374-109042374_20260630T22_new_site_b24",
    },
    {
        "id": "R4-nouveau-site-erreur-enregistree",
        "title": "Nouveau site, cas E4 sans mesure dans le support : erreur E3 enregistrée",
        "counter_id": "100042374-109042374",
        "e4_case_id": "100042374-109042374_20260823T22_new_site_b24",
    },
    {
        "id": "R5-nouveau-site-sans-donnees",
        "title": "Nouveau site sans aucune mesure dans le support local",
        "counter_id": "100049407-353255859",
        "origin": "2026-06-30T22:00:00+00:00",
        "local_budget_hours": 168,
    },
    {
        "id": "R6-nouveau-site-methode-indisponible",
        "title": "Nouveau site, cas technique : aucune méthode exécutable ici",
        "counter_id": "100042374-109042374",
        "origin": "2026-06-30T22:00:00+00:00",
        "local_budget_hours": 168,
    },
    {
        "id": "R7-compteur-hors-perimetre",
        "title": "Compteur inventorié mais exclu par E1",
        "counter_id": "100003098-101003098",
        "origin": "2026-06-30T22:00:00+00:00",
    },
]


@dataclass
class WorkflowResult:
    """Résultat d'un parcours : une section par étape, puis le statut final."""

    scenario_id: str
    title: str
    data_label: str
    case_id: str
    counter_id: str
    origin: str
    case_source: str
    steps: dict[str, dict[str, Any]]
    final_status: str
    final_reason: str | None
    forecast: pd.DataFrame | None = field(default=None, repr=False)

    def to_dict(self) -> dict[str, Any]:
        """Version JSON stable : aucune durée ni valeur dépendant de la machine."""
        forecast = None
        if self.forecast is not None:
            cols = ["horizon", "target_timestamp", "y_pred", "method_used", "prediction_status"]
            forecast = [_clean(r) for r in self.forecast[cols].to_dict("records")]
        return _clean(
            {
                "scenario_id": self.scenario_id,
                "title": self.title,
                "data_label": self.data_label,
                "routing_version": routing.ROUTING_VERSION,
                "routing_status": routing.ROUTING_STATUS,
                "case_id": self.case_id,
                "counter_id": self.counter_id,
                "origin": self.origin,
                "case_source": self.case_source,
                "final_status": self.final_status,
                "final_reason": self.final_reason,
                "steps": self.steps,
                "forecast": forecast,
            }
        )


def _clean(value: Any) -> Any:
    """Rendre une valeur sérialisable en JSON (NaN -> null, dates en ISO)."""
    if isinstance(value, dict):
        return {str(k): _clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean(v) for v in value]
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if math.isnan(float(value)) else float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if value is pd.NA or value is pd.NaT:
        return None
    return value


# --------------------------------------------------------------------------- étapes


def _history_summary(rows: pd.DataFrame, cutoff: pd.Timestamp | None) -> dict[str, Any]:
    if rows.empty:
        return {"n_rows": 0, "present_in_history": False}
    stamps = pd.to_datetime(rows["timestamp"], utc=True, format="ISO8601")
    observed = v1_service.bool_series(rows["is_observed"]) & rows["count_raw"].notna()
    summary = {
        "present_in_history": True,
        "n_rows": len(rows),
        "n_published_measurements": int(observed.sum()),
        "n_estimated_or_missing": int((~observed).sum()),
        "first_timestamp": stamps.min(),
        "last_timestamp": stamps.max(),
    }
    if cutoff is not None:
        summary["n_rows_after_information_cutoff"] = int((stamps >= cutoff).sum())
    return summary


def _validation_checks(forecast: pd.DataFrame | None, case: Case | None) -> dict[str, Any]:
    """Contrôles affichés ; la validation elle-même est celle du V1 (déjà faite par l’orchestration)."""
    if forecast is None or case is None:
        return {"performed": False, "reason": "aucune prévision produite"}
    horizons = pd.to_numeric(forecast["horizon"]).astype(int).tolist()
    stamps = pd.to_datetime(forecast["target_timestamp"], utc=True)
    expected = [case.origin + pd.Timedelta(hours=h) for h in range(24)]
    y = pd.to_numeric(forecast["y_pred"], errors="coerce")
    statuses = forecast["prediction_status"].astype(str)
    try:
        v1_service.validate_forecast(forecast, case)
        validator, message = True, None
    except Exception as exc:  # noqa: BLE001 - résultat de contrôle affiché
        validator, message = False, f"{type(exc).__name__}: {exc}"
    return {
        "performed": True,
        "validator": "v1_service.validate_forecast",
        "validator_passed": validator,
        "validator_message": message,
        "n_rows": len(forecast),
        "horizons_1_to_24_unique": sorted(horizons) == list(range(1, 25)),
        "timestamps_consecutive_from_origin": list(stamps) == expected,
        "predictions_non_negative": bool((y.dropna() >= 0).all()),
        "n_predicted_hours": int(y.notna().sum()),
        "n_missing_hours_left_empty": int(y.isna().sum()),
        "no_zero_imputed_for_missing": bool((y.isna() | statuses.isin(["ok", "fallback"])).all()),
        "statuses_allowed": bool(statuses.isin(ALLOWED_STATUSES).all()),
        "status_counts": statuses.value_counts().to_dict(),
        "case_and_counter_match": bool(
            forecast["case_id"].astype(str).eq(case.case_id).all()
            and forecast["counter_id"].astype(str).eq(case.counter_id).all()
        ),
    }


def _forecast_source(decision: routing.RoutingDecision | None) -> str:
    if decision is None or decision.selected_method is None:
        return SOURCE_NONE
    info = orchestration.get_method_info(decision.selected_method)
    return (
        SOURCE_SAVED if info is not None and info.mode == orchestration.PRECOMPUTED else SOURCE_LIVE
    )


def _explanation(assessment: coverage.CaseAssessment) -> str:
    row, decision = assessment.row, assessment.decision
    if decision is not None:
        return decision.explanation
    status, reason = row["coverage_status"], row["reason"]
    if status == coverage.STATUS_OUT_OF_SCOPE:
        return f"Compteur inventorié sans scénario de prévision ({reason}) : aucun calcul."
    if status == coverage.STATUS_INVENTORY_ONLY:
        return "Compteur inventorié absent de l'historique fourni : aucun calcul."
    if status in DATA_REFUSALS:
        return f"Données insuffisantes pour toute méthode ({reason}) : aucune méthode appelée."
    if status == coverage.STATUS_NO_METHOD:
        return f"Aucune méthode utilisable ({reason}) : aucune méthode appelée."
    return f"Statut {status} ({reason})."


def run_workflow(
    inv_row: pd.Series | dict[str, Any],
    history: pd.DataFrame,
    *,
    snapshot_id: str,
    data_label: str,
    case: Case | None = None,
    origin: pd.Timestamp | None = None,
    local_budget_hours: int | None = 168,
    publication_lag_hours: int | None = None,
    max_history_age_hours: int | None = routing.MAX_HISTORY_AGE_HOURS,
    scenario_id: str = "",
    title: str = "",
) -> WorkflowResult:
    """Exécuter les étapes 1 à 8 pour un compteur, avec un cas E4 ou un cas technique."""
    if not data_label:
        raise ValueError("data_label obligatoire : données réelles ou synthétiques")
    counter_id = str(inv_row.get("counter_id"))
    role = coverage._text(inv_row.get("site_role"))
    scenario = coverage.SCENARIO_BY_ROLE.get(role or "")
    lag = routing._publication_lag() if publication_lag_hours is None else publication_lag_hours

    if case is not None:
        if case.counter_id != counter_id:
            raise ValueError(f"cas {case.case_id} : compteur {case.counter_id} ≠ {counter_id}")
        if scenario is not None and case.scenario != scenario:
            raise ValueError(f"cas {case.case_id} : scénario {case.scenario} ≠ rôle {role}")
        origin, case_source = case.origin, "e4_case"
        case_id, budget = case.case_id, case.local_budget_hours
    else:
        if origin is None:
            raise ValueError("origine ou cas E4 obligatoire")
        origin = pd.Timestamp(origin).tz_convert("UTC")
        case = coverage.technical_case(
            counter_id, inv_row, origin, budget=local_budget_hours, snapshot_id=snapshot_id
        )
        budget = local_budget_hours if scenario == "new_site" else None
        case_id, case_source = coverage.technical_case_id(counter_id, origin, budget), "technical"

    rows = history
    if not rows.empty:
        rows = rows.loc[rows["counter_id"].astype(str) == counter_id]
    assessment = coverage.assess_case(
        inv_row,
        rows,
        case=case,
        counter_id=counter_id,
        origin=origin,
        case_id=case_id,
        local_budget_hours=budget,
        lag=lag,
        compute_forecasts=True,
        max_age=max_history_age_hours,
    )
    row, profile, plan, decision = (
        assessment.row,
        assessment.profile,
        assessment.plan,
        assessment.decision,
    )
    cutoff = origin - pd.Timedelta(hours=lag)

    steps: dict[str, dict[str, Any]] = {}
    steps["1_counter"] = {
        "counter_id": counter_id,
        "site_role": role,
        "selection_status": coverage._text(inv_row.get("selection_status")),
        "scenario": scenario,
        "case_source": case_source,
        "case_id": case_id,
        "local_budget_hours": budget,
    }
    steps["2_history"] = _history_summary(rows, cutoff)
    steps["3_data_checks"] = {
        "information_cutoff": cutoff,
        "publication_lag_hours": lag,
        "local_window_start": profile.window_start if profile else None,
        "n_measured_hours_usable": row["n_measured_hours"],
        "required_hours": row["required_hours"],
        "history_sufficient": row["history_sufficient"],
        "history_age_hours": row["history_age_hours"],
        "freshness_threshold_hours": max_history_age_hours,
        "freshness_status": routing.FRESHNESS_STATUS,
        "history_fresh": row["history_fresh"],
    }
    eligible = row["eligible_methods"].split(";") if row["eligible_methods"] else []
    steps["4_coverage"] = {
        "pre_forecast_status": (coverage.STATUS_SUPPORTED if eligible else row["coverage_status"]),
        "eligible_methods": eligible,
        "n_eligible_on_demand": row["n_eligible_on_demand"],
        "refusal_reason": None if eligible else row["reason"],
    }
    steps["5_routing"] = {
        "routing_version": routing.ROUTING_VERSION,
        "routing_status": routing.ROUTING_STATUS,
        "chain": list(routing.ROUTES[scenario]) if scenario else [],
        "plan": plan.to_dict("records") if plan is not None else None,
    }
    result = decision.result if decision is not None else None
    steps["6_forecast"] = {
        "executed": decision is not None,
        "forecast_source": _forecast_source(decision),
        "selected_method": decision.selected_method if decision else None,
        "team": result.team if result else None,
        "method_run_id": row["method_run_id"],
        "route_status": decision.status if decision else None,
        "n_predicted_hours": result.n_predicted if result else None,
        "methods_used_per_hour": list(result.methods_used) if result else [],
        "attempts": (
            [{"method": s.method, "outcome": s.outcome, "reason": s.reason} for s in decision.steps]
            if decision
            else []
        ),
    }
    steps["7_validation"] = _validation_checks(result.forecast if result else None, case)
    steps["8_explanation"] = {
        "final_status": row["coverage_status"],
        "is_fallback": decision.is_fallback if decision else None,
        "text": _explanation(assessment),
    }
    steps["9_routing_only_cross_check"] = _cross_check(
        row["coverage_status"], case, rows, lag, max_history_age_hours
    )

    return WorkflowResult(
        scenario_id=scenario_id,
        title=title,
        data_label=data_label,
        case_id=case_id,
        counter_id=counter_id,
        origin=origin.isoformat(),
        case_source=case_source,
        steps=steps,
        final_status=row["coverage_status"],
        final_reason=row["reason"],
        forecast=result.forecast if result else None,
    )


def _cross_check(
    status: str, case: Case | None, rows: pd.DataFrame, lag: int, max_age: int | None
) -> dict[str, Any]:
    """Ce que le routage seul renverrait quand la couverture refuse sur les données."""
    if case is None or status not in DATA_REFUSALS or rows.empty:
        return {"applicable": False}
    plan = routing.plan_route(case, rows, lag, max_age)
    eligible = plan.loc[plan["eligible"], "method"].tolist()
    if not eligible:
        return {"applicable": True, "routing_alone_eligible": [], "consistent": True}
    decision = routing.route_forecast(case, rows, lag, max_age)
    alone = coverage.outcome_status(decision)
    return {
        "applicable": True,
        "routing_alone_eligible": eligible,
        "routing_alone_status": alone,
        "routing_alone_method": decision.selected_method,
        "routing_alone_source": _forecast_source(decision),
        "routing_alone_reason": decision.reason,
        "consistent": False,
        "note": (
            "option a, non corrigée : la couverture refuse ce cas "
            f"({status}), mais le routage seul, utilisé par batch, juge encore éligible "
            f"{', '.join(eligible)} et l'appelle, faute de contrôle d'historique pour les "
            "résultats enregistrés."
        ),
    }


# ------------------------------------------------------------------------- rapport


def render_markdown(results: list[WorkflowResult], manifest: dict[str, Any]) -> str:
    real = manifest["data_label"].startswith("real:")
    kind = "Données réelles" if real else "DONNÉES SYNTHÉTIQUES (test, aucune valeur réelle)"
    lines = [
        "# E5-PARCOURS-001 - Parcours complet de démonstration",
        "",
        f"> **{kind}** (`{manifest['data_label']}`). Routage `{routing.ROUTING_VERSION}` "
        f"(**provisoire**, non validé par le professeur ni par E4). Origines de validation "
        "uniquement. Aucune observation cible n'est révélée et aucun score n'est calculé.",
        "> Rapport généré par `python -m src.app.workflow` ; ne pas l'éditer à la main.",
        "",
        "## Synthèse",
        "",
        "| Scénario | Cas | Statut final | Méthode | Source de la prévision | Vérification | "
        "Routage seul |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        s6, s7, s9 = (
            r.steps["6_forecast"],
            r.steps["7_validation"],
            r.steps["9_routing_only_cross_check"],
        )
        check = (
            "non applicable"
            if not s7["performed"]
            else ("validateur OK" if s7["validator_passed"] else "validateur KO")
            + f", {s7['n_predicted_hours']}/24 h"
        )
        cross = (
            "—"
            if not s9["applicable"]
            else (
                "cohérent"
                if s9["consistent"]
                else f"**incohérent** → `{s9['routing_alone_status']}`"
            )
        )
        lines.append(
            f"| {r.scenario_id} | `{r.case_id}` ({r.case_source}) | `{r.final_status}` | "
            f"{s6['selected_method'] or '—'} | `{s6['forecast_source']}` | {check} | {cross} |"
        )
    lines += [
        "",
        "Sources : `computed_live` = prévision calculée à la demande ; "
        "`saved_result_read_not_recalculated` = résultat E3 enregistré, lu sans recalcul ; "
        "`no_method_executed` = aucune méthode appelée.",
        "",
    ]
    for r in results:
        s = r.steps
        lines += [f"## {r.scenario_id} — {r.title}", ""]
        lines += [
            f"1. **Compteur** `{r.counter_id}` : rôle `{s['1_counter']['site_role']}`, "
            f"scénario `{s['1_counter']['scenario']}`, cas `{r.case_id}` ({r.case_source}).",
            f"2. **Historique** : {s['2_history'].get('n_rows', 0)} lignes, "
            f"{s['2_history'].get('n_published_measurements', 0)} mesures publiées.",
            f"3. **Données** : coupure `{_clean(s['3_data_checks']['information_cutoff'])}`, "
            f"{_clean(s['3_data_checks']['n_measured_hours_usable'])} h utilisables "
            f"(minimum {_clean(s['3_data_checks']['required_hours'])} h), "
            f"âge de la dernière mesure {_clean(s['3_data_checks']['history_age_hours'])} h "
            f"(seuil provisoire {s['3_data_checks']['freshness_threshold_hours']} h).",
            f"4. **Couverture** : `{s['4_coverage']['pre_forecast_status']}`, méthodes "
            f"éligibles : {', '.join(s['4_coverage']['eligible_methods']) or 'aucune'}.",
            f"5. **Routage** `{s['5_routing']['routing_version']}` : chaîne "
            f"{' → '.join(s['5_routing']['chain']) or '—'}.",
            f"6. **Prévision** : {s['6_forecast']['selected_method'] or 'aucune méthode'} "
            f"(`{s['6_forecast']['forecast_source']}`).",
        ]
        v = s["7_validation"]
        if v["performed"]:
            lines.append(
                f"7. **Vérification** : validateur {'OK' if v['validator_passed'] else 'KO'} ; "
                f"24 horizons {v['horizons_1_to_24_unique']}, heures consécutives "
                f"{v['timestamps_consecutive_from_origin']}, valeurs ≥ 0 "
                f"{v['predictions_non_negative']}, {v['n_predicted_hours']}/24 h prévues, "
                f"{v['n_missing_hours_left_empty']} laissées vides."
            )
        else:
            lines.append("7. **Vérification** : non applicable (aucune prévision).")
        lines += [
            f"8. **Statut final** `{r.final_status}` — raison : `{r.final_reason}`.",
            "",
            "```text",
            s["8_explanation"]["text"],
            "```",
        ]
        cross = s["9_routing_only_cross_check"]
        if cross.get("applicable") and not cross.get("consistent"):
            lines += [
                "",
                f"> **Incohérence documentée** : {cross['note']} Résultat du routage "
                f"seul : `{cross['routing_alone_status']}` "
                f"(`{cross['routing_alone_reason']}`).",
            ]
        lines.append("")
    lines += [
        "## Limites",
        "",
        "- Routage provisoire ; ordre des références appuyé sur une preuve E5 provisoire "
        "(E5-SELECT-001), pas sur un score officiel E4.",
        "- Chronos n'est pas installé : les nouveaux sites ne sont servis que par des résultats "
        "E3 enregistrés, indexés par cas E4.",
        "- L'incohérence couverture / routage seul est documentée, non corrigée.",
        "",
    ]
    return "\n".join(lines)


# ------------------------------------------------------------------------ commande


def main(argv: list[str] | None = None) -> int:
    from src.app import coverage_report, method_selection

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--snapshot-zip", type=Path, required=True)
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--cases-ref", required=True)
    parser.add_argument("--manifest-ref", required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--report-md", type=Path)
    args = parser.parse_args(argv)

    started = time.perf_counter()
    cases_bytes = method_selection._git_show(args.cases_ref)
    manifest_e4 = json.loads(method_selection._git_show(args.manifest_ref))
    with coverage_report.snapshot_directory(None, args.snapshot_zip, args.snapshot_id) as snap:
        counts_sha = coverage_report._sha256(snap / "counts.csv")
        hashes = method_selection.check_hashes(cases_bytes, manifest_e4, counts_sha)
        inventory, history = coverage_report.load_snapshot(snap)
    history, dropped = method_selection.trim_history_to_validation(history, manifest_e4)
    limit = method_selection.validation_target_limit(manifest_e4)
    e4_cases = pd.read_csv(io.BytesIO(cases_bytes), dtype=str, keep_default_na=False)
    inventory = inventory.set_index("counter_id", drop=False)

    label = f"real:{args.snapshot_id}"
    results = []
    for spec in DEFAULT_SCENARIOS:
        case = None
        if "e4_case_id" in spec:
            match = e4_cases.loc[e4_cases["case_id"] == spec["e4_case_id"]]
            if len(match) != 1 or match["temporal_split"].iloc[0] != "validation":
                raise ValueError(f"{spec['id']} : cas E4 absent ou hors validation")
            case = Case.from_row(match.iloc[0])
            origin = case.origin
        else:
            origin = pd.Timestamp(spec["origin"])
        if origin + pd.Timedelta(hours=23) >= limit:
            raise ValueError(f"{spec['id']} : origine hors de la période de validation")
        results.append(
            run_workflow(
                inventory.loc[spec["counter_id"]],
                history,
                snapshot_id=args.snapshot_id,
                data_label=label,
                case=case,
                origin=None if case is not None else origin,
                local_budget_hours=spec.get("local_budget_hours", 168),
                scenario_id=spec["id"],
                title=spec["title"],
            )
        )

    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    for result in results:
        (out / f"{result.scenario_id}.json").write_text(
            json.dumps(result.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8"
        )
    manifest = {
        "experiment_id": "E5-PARCOURS-001",
        "data_label": label,
        "snapshot_id": args.snapshot_id,
        "cases_ref": args.cases_ref,
        "hash_checks": hashes,
        "history_rows_dropped_after_validation": dropped,
        "validation_target_limit": limit.isoformat(),
        "routing_version": routing.ROUTING_VERSION,
        "routing_status": routing.ROUTING_STATUS,
        "freshness_threshold_hours": routing.MAX_HISTORY_AGE_HOURS,
        "scenarios": [
            {"id": r.scenario_id, "final_status": r.final_status, "case_id": r.case_id}
            for r in results
        ],
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "elapsed_seconds": round(time.perf_counter() - started, 1),
        "command": "python -m src.app.workflow " + " ".join(argv or sys.argv[1:]),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if args.report_md:
        args.report_md.write_text(render_markdown(results, manifest), encoding="utf-8")
    print(json.dumps(manifest["scenarios"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
