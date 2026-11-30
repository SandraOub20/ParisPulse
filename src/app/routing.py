"""Routage E5 : choisir la méthode de prévision effective pour un cas.

Responsabilité « Application et passage à l'échelle » (choix justifiés). Ce module ne
calcule aucune prévision lui-même : il décide quelle méthode du catalogue de
``src/app/orchestration.py`` appeler, dans quel ordre, et explique pourquoi.

Règle (version ``ROUTING_VERSION``, **routage E5 provisoire** : ni le professeur ni E4
ne l'ont validé) :

1. La chaîne de préférence dépend du scénario du cas (``ROUTES``). Sites connus, depuis
   la v0.4 (intégration à dev) : ``e2-hgb`` (méthode par défaut d'E2 et de l'interface)
   → ``e2-weekly-profile-median`` → ``e2-weekly-naive``. Nouveaux sites : Chronos-2
   adapté v2 (retenu par E3) → gelé, calculés à la demande, puis les mêmes méthodes lues
   dans les archives d'E3. Les MLP A/B d'E2 et TimesFM archivé restent au catalogue mais
   hors chaîne par défaut (E2 garde le HGB par défaut ; TimesFM n'est pas retenu par E3). L'ordre des deux références suit la preuve E5 provisoire
   E5-SELECT-001 (validation juillet–août 2026 : MAE macro 27,01 contre 29,75, écart
   −2,73 [IC 95 % −3,22 ; −2,29]), obtenue avec un protocole non encore validé ;
   ce n'est pas un score officiel E4.
2. Une méthode est **écartée sans être appelée** si elle n'est pas disponible
   (non implémentée en amont, dépendance absente) ou si l'historique mesuré admissible
   est insuffisant (``required_history_hours``).
3. La première méthode éligible est appelée via ``orchestration.request_forecast``. Elle est
   retenue si son résultat est **complet** (24 horizons avec prévision, statut ``ok`` ou
   ``fallback`` interne déclaré par la méthode).
4. Sinon, la méthode suivante de la chaîne est essayée : un repli n'a lieu que si une
   autre méthode éligible existe réellement.
5. Si aucune méthode ne donne de résultat complet, le résultat réel le plus complet est
   renvoyé tel quel (horizons manquants laissés vides) ; si aucune méthode n'était
   éligible, un résultat ``unavailable`` sans calcul est renvoyé. Jamais de zéro inventé.

Seuils d'historique : ceux déclarés par les équipes, jamais inventés ici.
- E2 : ``E2_MIN_HISTORY_HOURS`` = décalage saisonnier de la référence E2
  (``src.models.known.baseline.SEASONAL_LAG``, 168 h de mesures publiées admissibles avant
  la coupure d'information). E2 exportait auparavant ``MIN_HISTORY_HOURS`` (168 h) ; la
  constante a été retirée de ``baseline.py`` (commit 857ef58), la valeur est donc dérivée
  ici de ``SEASONAL_LAG`` sans modifier le code d'E2.
- E3 : aucun minimum déclaré ; le routage exige au moins une mesure publiée dans le
  support local (``E3_MIN_SUPPORT_HOURS``) et un budget local positif, comme l'exige
  ``src.models.new.predict``.
- Méthode pré-calculée : l'historique fourni n'est pas utilisé (le support a été choisi
  par E3 lors du calcul) ; le contrôle d'historique ne s'applique pas.

Fraîcheur (seuil E5 **provisoire, non validé scientifiquement**, ``MAX_HISTORY_AGE_HOURS``) :
une méthode calculée à la demande est écartée (``stale_history``) si la dernière mesure
publiée se termine plus de ``MAX_HISTORY_AGE_HOURS`` avant la coupure d'information.
Sans ce contrôle, un compteur arrêté depuis des mois resterait « éligible » et la
référence E2 produirait 24 valeurs à partir de son repli sur des semaines anciennes.
Valeur choisie : 168 h, car au-delà la référence hebdomadaire ne trouve plus aucune
valeur de la semaine précédant la cible et repose entièrement sur ce repli. Le seuil est
un paramètre ; ``None`` désactive le contrôle. Pour un nouveau site, le support local
(budget avant la coupure) borne déjà l'ancienneté des mesures.

La coupure d'information reprend la latence simulée commune
(``src.models.known.predict.default_publication_lag``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from src.app import orchestration, v1_service
from src.models.schemas import Case

# v0.1 : mesures E5-SCALE-001. v0.2 : contrôle de fraîcheur (comparaison E5-SELECT-001).
# v0.3 : sites connus, médiane 4 semaines avant valeur à J-7 (preuve E5 provisoire).
ROUTING_VERSION = "e5-routing-v0.4"
ROUTING_STATUS = "provisional_not_validated_by_E4"
ROUTING_EVIDENCE = {
    "known_site_reference_order": "E5-SELECT-001 (preuve E5 provisoire, non score E4)",
    "known_site_default": "HGB par défaut d'E2 (reports/teams/E2_RAPPORT.md, usage par E5)",
    "new_site_default": "Chronos-2 adapté v2 retenu par E3 (reports/teams/E3-RAPPORT.md)",
}

# Seuil provisoire de fraîcheur, non validé scientifiquement (voir docstring du module).
MAX_HISTORY_AGE_HOURS: int | None = 168
FRESHNESS_STATUS = "provisional_not_validated"

ROUTES: dict[str, tuple[str, ...]] = {
    "known_site": ("e2-hgb", "e2-weekly-profile-median", "e2-weekly-naive"),
    "new_site": (
        "e3-chronos2-adapted",
        "e3-chronos2-frozen",
        "e3-chronos2-adapted-precomputed",
        "e3-chronos2-frozen-precomputed",
    ),
}

# Pourquoi chaque méthode occupe sa place dans la chaîne (à confirmer par les scores E4).
JUSTIFICATIONS: dict[str, str] = {
    "e2-hgb": (
        "modèle appris E2 retenu par E2 comme méthode par défaut et proposé par défaut dans "
        "l'interface ; refuse lui-même les cas hors domaine (repli déclaré sur la référence)"
    ),
    "e2-weekly-profile-median": (
        "référence E2 médiane sur 4 semaines, meilleure MAE macro sur la validation "
        "(E5-SELECT-001, preuve E5 provisoire, non validée par E4)"
    ),
    "e2-weekly-naive": (
        "référence officielle E2 (même heure à J-7), repli si la médiane ne peut pas servir"
    ),
    "e3-chronos2-adapted": (
        "Chronos-2 adapté v2, version retenue par E3 (gain mesuré sur les cas ayant servi au "
        "choix des poids : à confirmer sur S_test_new)"
    ),
    "e3-chronos2-frozen": "méthode E3 gelée, recalculée à la demande sur le support local",
    "e3-chronos2-adapted-precomputed": (
        "même méthode adaptée v2, lue dans les résultats enregistrés par E3 (non recalculée)"
    ),
    "e3-chronos2-frozen-precomputed": (
        "même méthode E3 gelée, lue dans les résultats enregistrés (non recalculée)"
    ),
}

E3_MIN_SUPPORT_HOURS = 1

OUTCOME_SKIPPED = "skipped"
OUTCOME_FAILED = "failed"
OUTCOME_SELECTED = "selected"

REASON_INSUFFICIENT_HISTORY = "insufficient_history"
REASON_LOCAL_BUDGET_MISSING = "local_budget_missing"
REASON_NO_ELIGIBLE = "no_eligible_method"
REASON_NO_COMPLETE = "no_complete_result"
REASON_STALE_HISTORY = "stale_history"


@dataclass(frozen=True)
class HistoryProfile:
    """Données mesurées réellement utilisables par le cas, calculées sans le futur."""

    information_cutoff: pd.Timestamp
    window_start: pd.Timestamp | None  # début du support local (nouveau site)
    n_measured_hours: int
    first_measured: pd.Timestamp | None
    last_measured: pd.Timestamp | None  # début de la dernière heure mesurée

    @property
    def age_hours(self) -> float | None:
        """Heures entre la fin de la dernière mesure publiée et la coupure ; ``None`` sans mesure."""
        if self.last_measured is None:
            return None
        last_end = self.last_measured + pd.Timedelta(hours=1)
        return (self.information_cutoff - last_end) / pd.Timedelta(hours=1)

    def is_stale(self, max_age_hours: int | None = MAX_HISTORY_AGE_HOURS) -> bool:
        """Vrai si la dernière mesure est trop ancienne (faux sans mesure ou sans seuil)."""
        age = self.age_hours
        return max_age_hours is not None and age is not None and age > max_age_hours


@dataclass(frozen=True)
class RouteStep:
    method: str
    outcome: str  # skipped, failed ou selected
    reason: str | None


@dataclass
class RoutingDecision:
    """Décision de routage : méthode retenue, étapes, explication et résultat."""

    case_id: str
    scenario: str
    routing_version: str
    preferred_method: str
    selected_method: str | None
    is_fallback: bool
    status: str
    reason: str | None
    explanation: str
    steps: tuple[RouteStep, ...]
    history: HistoryProfile
    result: orchestration.ServiceForecast

    def summary(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "scenario": self.scenario,
            "routing_version": self.routing_version,
            "preferred_method": self.preferred_method,
            "selected_method": self.selected_method,
            "is_fallback": self.is_fallback,
            "status": self.status,
            "reason": self.reason,
            "n_predicted": self.result.n_predicted,
            "is_complete": self.result.is_complete,
            "n_measured_hours": self.history.n_measured_hours,
            "steps": [(s.method, s.outcome, s.reason) for s in self.steps],
            "explanation": self.explanation,
        }


# ------------------------------------------------------------------ historique utilisable


def _as_case(case: Case | pd.Series | dict[str, Any]) -> Case:
    return case if isinstance(case, Case) else Case.from_row(case)


def _publication_lag() -> int:
    from src.models.known.predict import default_publication_lag

    return default_publication_lag()


def history_profile(
    case: Case | pd.Series | dict[str, Any],
    history: pd.DataFrame,
    publication_lag_hours: int | None = None,
) -> HistoryProfile:
    """Compter les heures mesurées et publiées avant la coupure d'information.

    Pour un nouveau site, seules les heures du support local sont comptées
    (``support_start``/``support_end`` du cas, sinon budget local avant la coupure).
    Les valeurs estimées par E1 (``is_observed`` faux) ne comptent pas.
    """
    case = _as_case(case)
    lag = _publication_lag() if publication_lag_hours is None else publication_lag_hours
    cutoff = case.origin - pd.Timedelta(hours=lag)

    window_start = None
    window_end = cutoff
    if case.scenario == "new_site":
        if case.local_budget_hours and case.local_budget_hours > 0:
            window_start = cutoff - pd.Timedelta(hours=case.local_budget_hours)
        if case.support_start is not None:
            window_start = max(case.support_start, window_start or case.support_start)
        if case.support_end is not None:
            window_end = min(case.support_end, cutoff)

    empty = HistoryProfile(cutoff, window_start, 0, None, None)
    if history is None or history.empty or "timestamp" not in history.columns:
        return empty
    if case.scenario == "new_site" and window_start is None:
        return empty  # pas de budget local : aucun support autorisé

    rows = history
    if "counter_id" in rows.columns:
        rows = rows.loc[rows["counter_id"].astype(str).eq(case.counter_id)]
    starts = pd.to_datetime(rows["timestamp"], utc=True, format="ISO8601")
    if "interval_end" in rows.columns:
        ends = pd.to_datetime(rows["interval_end"], utc=True, format="ISO8601")
    else:
        ends = starts + pd.Timedelta(hours=1)
    value_column = "count_raw" if "count_raw" in rows.columns else "count"
    measured = pd.to_numeric(rows[value_column], errors="coerce").notna()
    if "is_observed" in rows.columns:
        measured &= v1_service.bool_series(rows["is_observed"]).to_numpy()
    usable = measured & (ends <= window_end)
    if window_start is not None:
        usable &= starts >= window_start
    usable_starts = starts[usable]
    if usable_starts.empty:
        return empty
    return HistoryProfile(
        information_cutoff=cutoff,
        window_start=window_start,
        n_measured_hours=int(usable_starts.nunique()),
        first_measured=usable_starts.min(),
        last_measured=usable_starts.max(),
    )


def e2_min_history_hours() -> int:
    """Historique minimal E2 : le décalage saisonnier de sa référence (168 h).

    Dérivé de ``baseline.SEASONAL_LAG`` car E2 n'exporte plus ``MIN_HISTORY_HOURS``.
    """
    from src.models.known.baseline import SEASONAL_LAG

    return int(SEASONAL_LAG / pd.Timedelta(hours=1))


def required_history_hours(info: orchestration.MethodInfo) -> int | None:
    """Historique mesuré minimal déclaré par l'équipe ; ``None`` si sans objet."""
    if info.mode == orchestration.PRECOMPUTED:
        return None
    if info.team == "E2":
        return e2_min_history_hours()
    return E3_MIN_SUPPORT_HOURS


# --------------------------------------------------------------------------- éligibilité


def check_eligibility(
    method_name: str,
    case: Case,
    profile: HistoryProfile,
    max_history_age_hours: int | None = MAX_HISTORY_AGE_HOURS,
) -> tuple[bool, str | None]:
    """Dire si une méthode peut être appelée pour ce cas, sans rien calculer."""
    info = orchestration.get_method_info(method_name)
    if info is None:
        return False, f"{orchestration.REASON_UNKNOWN_METHOD}:{method_name}"
    if info.scenario != case.scenario:
        return False, f"{orchestration.REASON_SCENARIO_MISMATCH}:method={info.scenario}"
    available, reason = orchestration.method_availability(info)
    if not available:
        return False, reason
    available, reason = orchestration.case_inputs_available(info, case)
    if not available:
        return False, reason
    required = required_history_hours(info)
    if required is None:
        return True, None
    if case.scenario == "new_site" and not (case.local_budget_hours or 0) > 0:
        return False, REASON_LOCAL_BUDGET_MISSING
    if profile.n_measured_hours < required:
        return False, (
            f"{REASON_INSUFFICIENT_HISTORY}:measured={profile.n_measured_hours}h,"
            f"required={required}h"
        )
    if profile.is_stale(max_history_age_hours):
        return False, (
            f"{REASON_STALE_HISTORY}:age={profile.age_hours:.0f}h,max={max_history_age_hours}h"
        )
    return True, None


def plan_route(
    case: Case | pd.Series | dict[str, Any],
    history: pd.DataFrame,
    publication_lag_hours: int | None = None,
    max_history_age_hours: int | None = MAX_HISTORY_AGE_HOURS,
) -> pd.DataFrame:
    """Éligibilité de chaque méthode de la chaîne pour ce cas, sans aucun calcul."""
    case = _as_case(case)
    profile = history_profile(case, history, publication_lag_hours)
    rows = []
    for rank, name in enumerate(ROUTES[case.scenario], start=1):
        eligible, reason = check_eligibility(name, case, profile, max_history_age_hours)
        rows.append({"rank": rank, "method": name, "eligible": eligible, "reason": reason})
    return pd.DataFrame(rows, columns=["rank", "method", "eligible", "reason"])


# ------------------------------------------------------------------------------ routage


def route_forecast(
    case: Case | pd.Series | dict[str, Any],
    history: pd.DataFrame,
    publication_lag_hours: int | None = None,
    max_history_age_hours: int | None = MAX_HISTORY_AGE_HOURS,
) -> RoutingDecision:
    """Choisir et exécuter la méthode effective pour un cas, avec repli déclaré."""
    case = _as_case(case)
    chain = ROUTES[case.scenario]
    profile = history_profile(case, history, publication_lag_hours)
    steps: list[RouteStep] = []
    attempts: list[orchestration.ServiceForecast] = []
    selected: orchestration.ServiceForecast | None = None

    for name in chain:
        eligible, reason = check_eligibility(name, case, profile, max_history_age_hours)
        if not eligible:
            steps.append(RouteStep(name, OUTCOME_SKIPPED, reason))
            continue
        result = orchestration.request_forecast(case, name, history)
        if result.is_complete and result.status in ("ok", "fallback"):
            steps.append(RouteStep(name, OUTCOME_SELECTED, result.reason))
            selected = result
            break
        why = result.reason or f"{result.n_predicted}/24 horizons"
        steps.append(RouteStep(name, OUTCOME_FAILED, f"{result.status}:{why}"))
        attempts.append(result)

    if selected is not None:
        final, status, reason = selected, selected.status, selected.reason
        chosen = selected.actual_method
    elif attempts:
        # Résultat réel le plus complet, renvoyé sans compléter les horizons manquants.
        final = max(attempts, key=lambda r: r.n_predicted)  # égalité : premier essayé
        chosen = final.actual_method
        status, reason = final.status, f"{REASON_NO_COMPLETE}:{final.reason}"
    else:
        skipped = ";".join(f"{s.method}={s.reason}" for s in steps)
        reason = f"{REASON_NO_ELIGIBLE}:{skipped}"
        final = orchestration.unavailable_forecast(case, reason)
        chosen, status = None, "unavailable"

    return RoutingDecision(
        case_id=case.case_id,
        scenario=case.scenario,
        routing_version=ROUTING_VERSION,
        preferred_method=chain[0],
        selected_method=chosen,
        is_fallback=chosen is not None and chosen != chain[0],
        status=status,
        reason=reason,
        explanation=_explain(
            chosen, selected is not None, steps, profile, final, max_history_age_hours
        ),
        steps=tuple(steps),
        history=profile,
        result=final,
    )


def _explain(
    chosen: str | None,
    complete: bool,
    steps: list[RouteStep],
    profile: HistoryProfile,
    result: orchestration.ServiceForecast,
    max_history_age_hours: int | None = MAX_HISTORY_AGE_HOURS,
) -> str:
    """Explication lisible du choix, en français, pour l'interface et les rapports."""
    lines = [
        f"Routage {ROUTING_VERSION} ({ROUTING_STATUS}).",
        f"Historique mesuré utilisable : {profile.n_measured_hours} h "
        f"avant la coupure {profile.information_cutoff.isoformat()}.",
    ]
    if profile.age_hours is not None:
        limit = (
            "contrôle désactivé"
            if max_history_age_hours is None
            else (f"seuil {max_history_age_hours} h, {FRESHNESS_STATUS}")
        )
        lines.append(
            f"Dernière mesure publiée {profile.age_hours:.0f} h avant la coupure ({limit})."
        )
    for step in steps:
        if step.outcome == OUTCOME_SKIPPED:
            lines.append(f"- {step.method} écartée sans calcul : {step.reason}.")
        elif step.outcome == OUTCOME_FAILED:
            lines.append(f"- {step.method} essayée, résultat incomplet : {step.reason}.")
        else:
            lines.append(f"- {step.method} retenue : {JUSTIFICATIONS.get(step.method, '')}.")
    if complete:
        n_fallback = int(result.forecast["prediction_status"].eq("fallback").sum())
        if n_fallback:
            lines.append(
                f"{n_fallback} horizon(s) calculé(s) par le repli interne déclaré de la "
                f"méthode ({', '.join(result.methods_used)})."
            )
    elif chosen is not None:
        lines.append(
            f"Aucune méthode n'a produit 24 horizons ; résultat le plus complet renvoyé "
            f"({result.n_predicted}/24, horizons manquants laissés vides)."
        )
    else:
        lines.append("Aucune méthode éligible : aucune prévision n'est produite.")
    return "\n".join(lines)
