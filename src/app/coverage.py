"""Couverture du réseau E5 : quels compteurs l'application peut-elle réellement prévoir ?

Responsabilité « Application et passage à l'échelle » (couverture visible). Ce module ne
contient aucune règle de routage : il appelle ``routing.history_profile``,
``routing.plan_route`` et, sur demande, ``routing.route_forecast``.

Pour une origine donnée, chaque compteur inventorié est classé dans des niveaux
successifs, sans jamais confondre éligibilité et prévision réussie :

1. ``inventoried``        : le compteur figure dans l'inventaire.
2. ``in_history``         : le compteur a au moins une ligne dans l'historique fourni.
3. ``measured_history``   : au moins une heure mesurée et publiée avant la coupure
                            (dans le support local pour un nouveau site).
4. ``sufficient_history`` : assez d'heures mesurées pour au moins une méthode du
                            scénario (seuils déclarés par les équipes, via le routage).
4b. ``fresh_history``     : historique suffisant **et** dernière mesure publiée assez
                            récente (``routing.MAX_HISTORY_AGE_HOURS``, seuil E5
                            provisoire, non validé scientifiquement).
5. ``method_eligible``    : au moins une méthode est éligible selon ``plan_route``.
                            ``method_eligible_on_demand`` exclut les méthodes
                            pré-calculées, dont le résultat n'est vérifié qu'à l'appel.
6. ``forecast_complete``  : une prévision de 24 horizons a **réellement été calculée**.
                            Seulement si ``compute_forecasts=True`` ; sinon indicateur
                            ``None`` (non mesuré), jamais déduit de l'éligibilité.

Statut par compteur (vocabulaire de doc/CONTRATS.md §8, complété) :
``out_of_scope`` (rôle de site sans scénario, ex. exclu par E1), ``inventory_only``,
``data_unavailable``, ``insufficient_history``, ``stale_history`` (ajout E5 : assez de
mesures mais la dernière est trop ancienne, aucune méthode utilisable),
``no_available_method`` (ajout E5 :
données suffisantes mais aucune méthode utilisable), ``supported`` (éligible, non
calculé), puis après calcul ``complete``, ``fallback_complete``, ``partial``,
``unavailable`` (ajout E5 : calcul lancé sans aucun horizon) ou ``error``.

Taux : numérateur = nombre de compteurs au niveau ; dénominateur = compteurs inventoriés
(sauf mention contraire) ; ``None`` si le dénominateur est nul ou si l'indicateur n'a pas
été mesuré.

Hypothèses : scénario déduit du ``site_role`` de l'inventaire E1 (``S_train`` -> site
connu, ``S_dev_new``/``S_test_new`` -> nouveau site), recopié dans ``Case.spatial_role``
car E3 refuse un cas nouveau site sans ce rôle ; origine choisie par l'appelant
(cas technique, pas un cas officiel E4) ; budget local unique pour les nouveaux sites.
Le champ ``data_label`` indique si le rapport porte sur des données réelles ou
synthétiques et doit être affiché avec tout résultat.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from src.app import orchestration, routing
from src.models.schemas import Case

SCENARIO_BY_ROLE = {
    "S_train": "known_site",
    "S_dev_new": "new_site",
    "S_test_new": "new_site",
}

STATUS_OUT_OF_SCOPE = "out_of_scope"
STATUS_INVENTORY_ONLY = "inventory_only"
STATUS_DATA_UNAVAILABLE = "data_unavailable"
STATUS_INSUFFICIENT = "insufficient_history"
STATUS_STALE = "stale_history"
STATUS_NO_METHOD = "no_available_method"
STATUS_SUPPORTED = "supported"
STATUS_COMPLETE = "complete"
STATUS_FALLBACK_COMPLETE = "fallback_complete"
STATUS_PARTIAL = "partial"
STATUS_UNAVAILABLE = "unavailable"
STATUS_ERROR = "error"

COUNTER_COLUMNS = [
    "case_id",
    "counter_id",
    "origin",
    "local_budget_hours",
    "site_role",
    "scenario",
    "in_history",
    "n_measured_hours",
    "required_hours",
    "history_sufficient",
    "history_age_hours",
    "history_fresh",
    "eligible_methods",
    "n_eligible_methods",
    "n_eligible_on_demand",
    "forecast_computed",
    "selected_method",
    "method_run_id",
    "n_predicted",
    "forecast_complete",
    "coverage_status",
    "reason",
]

# En-tête exact de doc/templates/coverage.csv (contrat partagé, non modifié ici).
CONTRACT_COLUMNS = [
    "case_id",
    "counter_id",
    "origin",
    "scenario",
    "method_run_id",
    "local_budget_hours",
    "coverage_status",
    "n_predicted_hours",
    "is_complete_24h",
    "status_reason",
    "protocol_id",
    "snapshot_id",
]
# Statuts du contrat (doc/CONTRATS.md §8) ; les autres sont des ajouts E5 documentés.
CONTRACT_STATUSES = (
    "inventory_only",
    "data_unavailable",
    "insufficient_history",
    "supported",
    "complete",
    "partial",
    "error",
    "fallback_complete",
)
# Statuts ajoutés par E5 : relation avec la liste du contrat (doc/CONTRATS.md §8, non
# modifié). La correspondance « la plus proche » est une PROPOSITION à faire valider par
# E4 ; elle n'est pas appliquée dans coverage.csv, qui garde le statut E5 explicite.
STATUS_CONTRACT_NOTES: dict[str, tuple[str | None, str]] = {
    "out_of_scope": (
        "inventory_only",
        "compteur inventorié sans scénario (rôle de site autre que S_train, S_dev_new ou "
        "S_test_new, par ex. exclu par E1) ; reste visible avec sa raison",
    ),
    "stale_history": (
        "insufficient_history",
        "historique assez long mais dernière mesure plus ancienne que le seuil de "
        "fraîcheur provisoire ; aucune méthode à la demande n'est appelée",
    ),
    "no_available_method": (
        None,
        "données suffisantes et récentes mais aucune méthode utilisable (non implémentée "
        "en amont ou dépendance absente) ; rien n'est calculé, ce n'est pas une erreur",
    ),
    "unavailable": (
        None,
        "au moins une méthode éligible a été appelée sans produire aucun horizon ni "
        "exception ; reprend le statut `unavailable` de prediction_status (CONTRATS §7)",
    ),
}
TECHNICAL_PROTOCOL_ID = "coverage-technical"
SCOPES = {
    "inventory": "compteurs inventoriés",
    "in_scope": "compteurs avec scénario (rôle de site connu ou nouveau)",
}

INDICATORS: list[tuple[str, str, str]] = [
    # (nom, colonne booléenne, définition du numérateur)
    ("inventoried", "_inventoried", "compteurs de l'inventaire"),
    ("in_history", "in_history", "compteurs présents dans l'historique fourni"),
    (
        "measured_history",
        "_measured",
        "compteurs avec au moins une heure mesurée et publiée avant la coupure",
    ),
    (
        "sufficient_history",
        "history_sufficient",
        "compteurs avec assez d'heures mesurées pour au moins une méthode",
    ),
    (
        "fresh_history",
        "_fresh",
        "compteurs avec historique suffisant et dernière mesure récente (seuil provisoire)",
    ),
    ("method_eligible", "_eligible", "compteurs avec au moins une méthode éligible"),
    (
        "method_eligible_on_demand",
        "_eligible_on_demand",
        "compteurs avec une méthode éligible calculée à la demande (hors pré-calcul)",
    ),
]


@dataclass
class CoverageReport:
    """Couverture du réseau à une origine donnée."""

    data_label: str  # ex. "synthetic" ou "real:hist-20261117"
    origin: pd.Timestamp
    publication_lag_hours: int
    local_budget_hours: int | None
    max_history_age_hours: int | None
    routing_version: str
    forecasts_computed: bool
    counters: pd.DataFrame
    summary: pd.DataFrame
    reasons: pd.DataFrame

    def _row(self, indicator: str, scope: str) -> pd.Series:
        mask = (self.summary["indicator"] == indicator) & (self.summary["scope"] == scope)
        row = self.summary.loc[mask]
        if row.empty:
            raise KeyError((indicator, scope))
        return row.iloc[0]

    def rate(self, indicator: str, scope: str = "inventory") -> float | None:
        value = self._row(indicator, scope)["rate"]
        return None if pd.isna(value) else float(value)

    def count(self, indicator: str, scope: str = "inventory") -> int | None:
        value = self._row(indicator, scope)["numerator"]
        return None if pd.isna(value) else int(value)

    def denominator(self, indicator: str, scope: str = "inventory") -> int:
        return int(self._row(indicator, scope)["denominator"])


def _text(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA:
        return None
    value = str(value).strip()
    return value or None


def _reason_code(reason: str | None) -> str | None:
    """Code stable d'une raison détaillée (partie avant ``:``)."""
    if reason is None:
        return None
    return ";".join(sorted({part.split(":")[0] for part in reason.split(";") if part}))


def _required_hours(scenario: str) -> int | None:
    """Plus petit seuil d'historique déclaré parmi les méthodes du scénario."""
    required = []
    for name in routing.ROUTES[scenario]:
        info = orchestration.get_method_info(name)
        if info is not None:
            hours = routing.required_history_hours(info)
            if hours is not None:
                required.append(hours)
    return min(required) if required else None


def outcome_status(decision: routing.RoutingDecision) -> str:
    """Statut de couverture d'une prévision réellement calculée par le routage."""
    n_predicted = decision.result.n_predicted
    if n_predicted == 24:
        return STATUS_FALLBACK_COMPLETE if decision.is_fallback else STATUS_COMPLETE
    if n_predicted > 0:
        return STATUS_PARTIAL
    if decision.status == "error":
        return STATUS_ERROR
    return STATUS_UNAVAILABLE


def technical_case_id(counter_id: str, origin: pd.Timestamp, budget: int | None) -> str:
    """Identifiant de cas technique ; le budget local distingue les cas nouveaux sites."""
    suffix = f"_b{budget}" if budget is not None else ""
    return f"coverage-{counter_id}-{origin:%Y%m%dT%H%M}{suffix}"


def technical_case(
    counter_id: str,
    inv_row: pd.Series | dict[str, Any],
    origin: pd.Timestamp,
    *,
    budget: int | None,
    snapshot_id: str,
) -> Case | None:
    """Cas technique de couverture (pas un cas officiel E4) ; ``None`` hors périmètre.

    ``spatial_role`` reprend le rôle de l'inventaire E1 : E3 refuse un nouveau site dont
    le rôle n'est pas ``S_dev_new`` ou ``S_test_new``.
    """
    role = _text(inv_row.get("site_role"))
    scenario = SCENARIO_BY_ROLE.get(role or "")
    if scenario is None:
        return None
    return Case(
        case_id=technical_case_id(counter_id, origin, budget if scenario == "new_site" else None),
        counter_id=counter_id,
        site_group_id=_text(inv_row.get("site_group_id")),
        origin=origin,
        scenario=scenario,
        protocol_id=TECHNICAL_PROTOCOL_ID,
        snapshot_id=snapshot_id,
        spatial_role=role,
        local_budget_hours=budget if scenario == "new_site" else None,
    )


@dataclass
class CaseAssessment:
    """Évaluation de couverture d'un cas : ligne de couverture et objets intermédiaires.

    ``profile``, ``plan`` et ``decision`` restent ``None`` lorsque l'étape correspondante
    n'a pas été atteinte (hors périmètre, absent de l'historique, refus, non calculé).
    """

    row: dict[str, Any]
    profile: routing.HistoryProfile | None = None
    plan: pd.DataFrame | None = None
    decision: routing.RoutingDecision | None = None


def assess_case(
    inv_row: pd.Series | dict[str, Any],
    rows: pd.DataFrame,
    *,
    case: Case | None,
    counter_id: str,
    origin: pd.Timestamp,
    case_id: str,
    local_budget_hours: int | None,
    lag: int,
    compute_forecasts: bool,
    max_age: int | None,
) -> CaseAssessment:
    """Classer un cas (niveaux de couverture, méthodes éligibles, prévision éventuelle).

    Logique unique partagée par ``compute_coverage`` (cas techniques) et le parcours
    E5 (``workflow``), qui peut fournir un cas E4. Le scénario vient du rôle de site de
    l'inventaire ; ``case`` doit être fourni dès que ce rôle a un scénario.
    """
    role = _text(inv_row.get("site_role"))
    scenario = SCENARIO_BY_ROLE.get(role or "")
    out: dict[str, Any] = dict.fromkeys(COUNTER_COLUMNS)
    out.update(
        case_id=case_id,
        counter_id=counter_id,
        origin=origin.isoformat(),
        local_budget_hours=local_budget_hours,
        site_role=role,
        scenario=scenario,
        in_history=not rows.empty,
        forecast_computed=False,
        n_eligible_methods=0,
        n_eligible_on_demand=0,
    )
    if scenario is None:
        status = _text(inv_row.get("selection_status"))
        out.update(
            coverage_status=STATUS_OUT_OF_SCOPE,
            reason=f"site_role={role};selection_status={status}",
        )
        return CaseAssessment(out)

    if case is None:
        raise ValueError(f"{counter_id} : un cas est requis pour le scénario {scenario}")
    if rows.empty:
        out.update(coverage_status=STATUS_INVENTORY_ONLY, reason="missing_from_history")
        return CaseAssessment(out)

    profile = routing.history_profile(case, rows, lag)
    required = _required_hours(scenario)
    n_measured = profile.n_measured_hours
    out.update(n_measured_hours=n_measured, required_hours=required)
    if n_measured == 0:
        where = "local_support" if scenario == "new_site" else "cutoff"
        out.update(
            history_sufficient=False,
            coverage_status=STATUS_DATA_UNAVAILABLE,
            reason=f"no_measured_history_before_{where}",
        )
        return CaseAssessment(out, profile)
    sufficient = n_measured >= (required or 1)
    out["history_sufficient"] = sufficient
    if not sufficient:
        out.update(
            coverage_status=STATUS_INSUFFICIENT,
            reason=f"{routing.REASON_INSUFFICIENT_HISTORY}:measured={n_measured}h,"
            f"required={required}h",
        )
        return CaseAssessment(out, profile)

    out["history_age_hours"] = profile.age_hours
    out["history_fresh"] = not profile.is_stale(max_age)

    plan = routing.plan_route(case, rows, lag, max_age)
    eligible = plan.loc[plan["eligible"], "method"].tolist()
    on_demand = [
        m for m in eligible if orchestration.get_method_info(m).mode != orchestration.PRECOMPUTED
    ]
    out.update(
        eligible_methods=";".join(eligible) or None,
        n_eligible_methods=len(eligible),
        n_eligible_on_demand=len(on_demand),
    )
    if not eligible:
        reasons = [r for r in plan["reason"].tolist() if r]
        stale = [r for r in reasons if r.startswith(routing.REASON_STALE_HISTORY)]
        if stale:
            # Données suffisantes mais trop anciennes : statut distinct, raison détaillée.
            out.update(coverage_status=STATUS_STALE, reason=stale[0])
        else:
            out.update(
                coverage_status=STATUS_NO_METHOD,
                reason=_reason_code(";".join(reasons)) or STATUS_NO_METHOD,
            )
        return CaseAssessment(out, profile, plan)
    if not compute_forecasts:
        out.update(coverage_status=STATUS_SUPPORTED, reason=None)
        return CaseAssessment(out, profile, plan)

    decision = routing.route_forecast(case, rows, lag, max_age)
    n_predicted = decision.result.n_predicted
    run_id = decision.result.method_run_id
    out.update(
        forecast_computed=True,
        selected_method=decision.selected_method,
        method_run_id=None if run_id.endswith(":not-run") else run_id,
        n_predicted=n_predicted,
        forecast_complete=n_predicted == 24,
        coverage_status=outcome_status(decision),
        reason=decision.reason,
    )
    return CaseAssessment(out, profile, plan, decision)


def _counter_row(
    counter_id: str,
    inv_row: pd.Series,
    rows: pd.DataFrame,
    *,
    origin: pd.Timestamp,
    lag: int,
    budget: int | None,
    snapshot_id: str,
    compute_forecasts: bool,
    max_age: int | None,
) -> dict[str, Any]:
    """Ligne de couverture d'un compteur pour un cas technique (via ``assess_case``)."""
    scenario = SCENARIO_BY_ROLE.get(_text(inv_row.get("site_role")) or "")
    case_budget = budget if scenario == "new_site" else None
    case = technical_case(counter_id, inv_row, origin, budget=budget, snapshot_id=snapshot_id)
    return assess_case(
        inv_row,
        rows,
        case=case,
        counter_id=counter_id,
        origin=origin,
        case_id=technical_case_id(counter_id, origin, case_budget),
        local_budget_hours=case_budget,
        lag=lag,
        compute_forecasts=compute_forecasts,
        max_age=max_age,
    ).row


def compute_coverage(
    inventory: pd.DataFrame,
    history: pd.DataFrame,
    origin: pd.Timestamp,
    *,
    data_label: str,
    local_budget_hours: int | None = 168,
    publication_lag_hours: int | None = None,
    snapshot_id: str = "unknown",
    compute_forecasts: bool = False,
    max_history_age_hours: int | None = routing.MAX_HISTORY_AGE_HOURS,
) -> CoverageReport:
    """Classer chaque compteur inventorié et résumer la couverture du réseau.

    ``inventory`` : une ligne par compteur (``counter_id`` obligatoire ; ``site_role``,
    ``selection_status`` et ``site_group_id`` utilisés s'ils existent).
    ``history`` : lignes au format counts.csv, tous compteurs confondus.
    ``compute_forecasts`` : si vrai, la prévision est réellement calculée par le routage
    pour chaque compteur éligible (coûteux sur tout le réseau).
    ``max_history_age_hours`` : seuil de fraîcheur provisoire transmis au routage ;
    ``None`` désactive le contrôle (utile pour comparer avant/après la règle).
    """
    if not data_label:
        raise ValueError("data_label obligatoire : préciser données réelles ou synthétiques")
    if origin.tzinfo is None:
        raise ValueError("origin doit porter un fuseau (UTC)")
    origin = origin.tz_convert("UTC")
    lag = routing._publication_lag() if publication_lag_hours is None else publication_lag_hours

    if "counter_id" not in inventory.columns:
        raise ValueError("inventaire : colonne counter_id absente")
    ids = inventory["counter_id"].astype(str)
    if ids.duplicated().any():
        raise ValueError(f"inventaire : counter_id dupliqué {ids[ids.duplicated()].iloc[0]}")

    groups: dict[str, pd.DataFrame] = {}
    if history is not None and not history.empty:
        keys = history["counter_id"].astype(str)
        groups = {cid: frame for cid, frame in history.groupby(keys, sort=False)}
    empty = pd.DataFrame(columns=history.columns if history is not None else [])

    rows = [
        _counter_row(
            cid,
            inv_row,
            groups.get(cid, empty),
            origin=origin,
            lag=lag,
            budget=local_budget_hours,
            snapshot_id=snapshot_id,
            compute_forecasts=compute_forecasts,
            max_age=max_history_age_hours,
        )
        for cid, (_, inv_row) in zip(ids, inventory.iterrows(), strict=True)
    ]
    counters = pd.DataFrame(rows, columns=COUNTER_COLUMNS)
    return CoverageReport(
        data_label=data_label,
        origin=origin,
        publication_lag_hours=lag,
        local_budget_hours=local_budget_hours,
        max_history_age_hours=max_history_age_hours,
        routing_version=routing.ROUTING_VERSION,
        forecasts_computed=compute_forecasts,
        counters=counters,
        summary=summarize(counters, compute_forecasts),
        reasons=reasons_table(counters),
    )


def summarize(counters: pd.DataFrame, computed: bool) -> pd.DataFrame:
    """Indicateurs sur deux dénominateurs explicites, sans exclure aucun compteur.

    ``scope = inventory`` : tous les compteurs inventoriés ;
    ``scope = in_scope`` : compteurs dotés d'un scénario (les ``out_of_scope`` restent
    comptés dans l'inventaire et listés dans les raisons).
    """
    in_scope = counters["scenario"].notna()
    parts = [
        _summary(counters, computed).assign(scope="inventory"),
        _summary(counters.loc[in_scope], computed).assign(scope="in_scope"),
    ]
    summary = pd.concat(parts, ignore_index=True)
    summary["denominator_def"] = summary.apply(
        lambda r: (
            r["denominator_def"]
            if r["indicator"] == "forecast_complete_among_eligible"
            else SCOPES[r["scope"]]
        ),
        axis=1,
    )
    return summary[["scope", *[c for c in summary.columns if c != "scope"]]]


def to_contract_frame(
    counters: pd.DataFrame, snapshot_id: str, protocol_id: str = TECHNICAL_PROTOCOL_ID
) -> pd.DataFrame:
    """Lignes au format exact de doc/templates/coverage.csv (une ligne par cas technique).

    ``n_predicted_hours`` / ``is_complete_24h`` : valeurs mesurées si la prévision a été
    calculée ; 0 / faux si aucun calcul n'était possible (refus) ; vide si le compteur
    est seulement éligible et non calculé (rien n'est déduit de l'éligibilité).
    """
    computed = counters["forecast_computed"].eq(True)
    refused = ~computed & ~counters["coverage_status"].eq(STATUS_SUPPORTED)
    n_pred = pd.Series(pd.NA, index=counters.index, dtype="Int64")
    n_pred[computed] = pd.to_numeric(counters.loc[computed, "n_predicted"]).astype("Int64")
    n_pred[refused] = 0
    complete = pd.Series(pd.NA, index=counters.index, dtype="boolean")
    complete[computed] = counters.loc[computed, "forecast_complete"].eq(True)
    complete[refused] = False
    frame = pd.DataFrame(
        {
            "case_id": counters["case_id"],
            "counter_id": counters["counter_id"],
            "origin": counters["origin"],
            "scenario": counters["scenario"],
            "method_run_id": counters["method_run_id"],
            "local_budget_hours": pd.to_numeric(counters["local_budget_hours"]).astype("Int64"),
            "coverage_status": counters["coverage_status"],
            "n_predicted_hours": n_pred,
            "is_complete_24h": complete,
            "status_reason": counters["reason"],
            "protocol_id": protocol_id,
            "snapshot_id": snapshot_id,
        }
    )
    return frame[CONTRACT_COLUMNS].reset_index(drop=True)


def _summary(counters: pd.DataFrame, computed: bool) -> pd.DataFrame:
    n = len(counters)
    flags = pd.DataFrame(
        {
            "_inventoried": pd.Series(True, index=counters.index, dtype=bool),
            "in_history": counters["in_history"].eq(True),
            "_measured": pd.to_numeric(counters["n_measured_hours"]).fillna(0) > 0,
            "history_sufficient": counters["history_sufficient"].eq(True),
            "_fresh": counters["history_sufficient"].eq(True) & counters["history_fresh"].eq(True),
            "_eligible": counters["n_eligible_methods"].fillna(0) > 0,
            "_eligible_on_demand": counters["n_eligible_on_demand"].fillna(0) > 0,
        }
    )

    def rate(num: int | None, den: int) -> float | None:
        return None if num is None or den == 0 else num / den

    records = []
    for name, column, definition in INDICATORS:
        num = int(flags[column].sum())
        records.append((name, num, n, rate(num, n), definition, "compteurs inventoriés"))

    n_eligible = int(flags["_eligible"].sum())
    if computed:
        complete = int(counters["forecast_complete"].eq(True).sum())
    else:
        complete = None
    records.append(
        (
            "forecast_complete",
            complete,
            n,
            rate(complete, n),
            "compteurs dont une prévision de 24 h a été réellement calculée",
            "compteurs inventoriés",
        )
    )
    records.append(
        (
            "forecast_complete_among_eligible",
            complete,
            n_eligible,
            rate(complete, n_eligible),
            "compteurs dont une prévision de 24 h a été réellement calculée",
            "compteurs avec au moins une méthode éligible",
        )
    )
    summary = pd.DataFrame(
        records,
        columns=[
            "indicator",
            "numerator",
            "denominator",
            "rate",
            "numerator_def",
            "denominator_def",
        ],
    )
    # Entier nullable : un indicateur non mesuré reste <NA>, jamais 0 ni 113.0.
    summary["numerator"] = summary["numerator"].astype("Int64")
    return summary


def reasons_table(counters: pd.DataFrame) -> pd.DataFrame:
    """Compteurs non couverts, regroupés par statut, scénario et code de raison."""
    columns = ["coverage_status", "scenario", "reason_code", "n_counters"]
    covered = {STATUS_SUPPORTED, STATUS_COMPLETE, STATUS_FALLBACK_COMPLETE}
    rejected = counters.loc[~counters["coverage_status"].isin(covered)].copy()
    if rejected.empty:
        return pd.DataFrame(columns=columns)
    rejected["reason_code"] = rejected["reason"].map(_reason_code)
    rejected["scenario"] = rejected["scenario"].fillna("none")
    grouped = (
        rejected.groupby(["coverage_status", "scenario", "reason_code"], dropna=False)
        .size()
        .reset_index(name="n_counters")
        .sort_values(["n_counters", "coverage_status"], ascending=[False, True])
    )
    return grouped[columns].reset_index(drop=True)
