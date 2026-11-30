"""Orchestration E5 : point d'entrée commun vers les méthodes de prévision E2 et E3.

Responsabilité « Application et passage à l'échelle » (orchestration des calculs, couche
réseau et lots). Ce module n'implémente aucun modèle et ne recopie aucun calcul : il
appelle les fonctions existantes des équipes, sans modifier leurs fichiers.

Place dans l'application intégrée (branche ``dev``) :
- ``src/app/service.py`` (interface Streamlit, Sandra et Emmanuelle) traite **un cas à la
  fois** pour l'utilisateur : ``run_studies`` -> ``Study`` ;
- ce module donne la même chaîne de calcul sous une forme adaptée au **réseau entier et
  aux lots** : un catalogue de méthodes, ``request_forecast(case, method_name, history)``
  qui ne lève jamais d'exception et renvoie un statut et une raison, utilisés par
  ``routing``, ``coverage``, ``batch`` et ``workflow``.

Réutilisation de ``service.py`` (sans le modifier) :
- historique autorisé : ``service.published_history`` (coupure par délai de publication,
  budget local E3) et ``service.measured_history`` (mesures réelles seules pour E2) ;
- validation des 24 horizons : ``service.validate_forecast`` (contrat, origine, scénario,
  aucune valeur sur une heure en échec) ;
- prévisions E3 archivées : ``service.archived_forecasts`` puis sélection par
  ``method_run_id`` (plusieurs méthodes E3 sont archivées pour un même cas) ;
- identifiants des MLP E2 : ``service.MLP_MODEL_IDS``.

Statuts (doc/CONTRATS.md §7) : ``ok``, ``fallback``, ``unavailable``, ``error``.
Une méthode indisponible ou en échec renvoie 24 horizons avec ``y_pred`` vide (jamais 0)
et une raison explicite.

``service.py`` importe les modèles d'E3, donc PyTorch : il n'est importé qu'au premier
calcul (imports différés), ce qui garde le catalogue et le routage légers.
"""

from __future__ import annotations

import functools
import importlib.util
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.app import v1_service
from src.models.schemas import Case, ForecastResult, RunCost, Scenario, target_timestamps

LIVE = "live"
PRECOMPUTED = "precomputed"
STATUSES = ("ok", "fallback", "unavailable", "error")

# Raisons stables, lisibles par l'interface et par la future couverture.
REASON_UNKNOWN_METHOD = "unknown_method"
REASON_SCENARIO_MISMATCH = "scenario_mismatch"
REASON_DEPENDENCY_MISSING = "dependency_missing"
REASON_NOT_IMPLEMENTED = "not_implemented_upstream"
REASON_NO_PRECOMPUTED = "no_precomputed_result"
REASON_INVALID_OUTPUT = "invalid_output"
REASON_INPUT_MISSING = "input_missing"


@dataclass(frozen=True)
class MethodInfo:
    """Fiche d'une méthode exposée par l'application (catalogue local provisoire)."""

    name: str
    team: str  # "E2" ou "E3"
    scenario: Scenario
    variant: str
    mode: str  # LIVE ou PRECOMPUTED
    description: str
    requires: tuple[str, ...] = ()  # paquets Python optionnels
    not_implemented: str | None = None  # détail si la méthode n'existe pas encore en amont
    # E2 entraîné : clé de ``service.MLP_MODEL_IDS`` ; E3 archivé : ``method_run_id`` lu.
    run_key: str | None = None


@dataclass
class ServiceForecast:
    """Résultat structuré renvoyé par ``request_forecast``.

    ``actual_method`` vaut le nom de la méthode réellement appelée (même si elle a échoué),
    et ``None`` lorsqu'aucun calcul n'a été lancé (méthode inconnue, indisponible ou
    scénario incompatible). ``methods_used`` liste les valeurs ``method_used`` par horizon
    (par ex. le repli horaire interne d'E2).
    """

    requested_method: str
    actual_method: str | None
    team: str | None
    scenario: str
    mode: str | None
    status: str
    reason: str | None
    method_run_id: str
    forecast: pd.DataFrame
    cost: RunCost
    methods_used: tuple[str, ...] = ()
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def n_predicted(self) -> int:
        """Nombre d'horizons avec une prévision finie."""
        values = pd.to_numeric(self.forecast["y_pred"], errors="coerce")
        return int(np.isfinite(values.to_numpy(dtype=float)).sum())

    @property
    def is_complete(self) -> bool:
        """Vrai si les 24 horizons ont une prévision (contrat : cas complet)."""
        return self.n_predicted == len(self.forecast) == 24

    def summary(self) -> dict[str, Any]:
        """Résumé sans les prévisions, pour l'affichage ou un journal."""
        return {
            "requested_method": self.requested_method,
            "actual_method": self.actual_method,
            "team": self.team,
            "scenario": self.scenario,
            "mode": self.mode,
            "status": self.status,
            "reason": self.reason,
            "method_run_id": self.method_run_id,
            "methods_used": list(self.methods_used),
            "n_predicted": self.n_predicted,
            "is_complete": self.is_complete,
            "wait_seconds": self.cost.wait_seconds,
            "preparation_seconds": self.cost.preparation_seconds,
            "inference_seconds": self.cost.inference_seconds,
        }


# --------------------------------------------------------------------------- catalogue

_CATALOGUE: dict[str, MethodInfo] = {
    info.name: info
    for info in (
        MethodInfo(
            name="e2-weekly-naive",
            team="E2",
            scenario="known_site",
            variant="reference",
            mode=LIVE,
            description="Référence E2 : même heure une semaine avant, repli horaire déclaré.",
        ),
        MethodInfo(
            name="e2-weekly-profile-median",
            team="E2",
            scenario="known_site",
            variant="reference_profile",
            mode=LIVE,
            description="Référence E2 : médiane des 4 semaines précédentes, repli déclaré.",
        ),
        MethodInfo(
            name="e2-hgb",
            team="E2",
            scenario="known_site",
            variant="hgb",
            mode=LIVE,
            description=(
                "HGB E2 entraîné avec contexte (méthode par défaut d'E2 et de l'application) ; "
                "s'il refuse le cas, E2 sert lui-même la référence et le déclare."
            ),
        ),
        MethodInfo(
            name="e2-mlp-a",
            team="E2",
            scenario="known_site",
            variant="mlp",
            mode=LIVE,
            description="MLP A d'E2 (modèle entraîné), même modèle que l'interface.",
            run_key="mlp_a",
        ),
        MethodInfo(
            name="e2-mlp-b",
            team="E2",
            scenario="known_site",
            variant="mlp",
            mode=LIVE,
            description="MLP B d'E2 (masqué, expérimental selon E2).",
            run_key="mlp_b",
        ),
        MethodInfo(
            name="e3-chronos2-frozen",
            team="E3",
            scenario="new_site",
            variant="frozen",
            mode=LIVE,
            description="E3 : Chronos-2 gelé, calculé à la demande sur le support local.",
            requires=("chronos",),
        ),
        MethodInfo(
            name="e3-chronos2-adapted",
            team="E3",
            scenario="new_site",
            variant="adapted",
            mode=LIVE,
            description="E3 : Chronos-2 adapté v2 (version retenue par E3), à la demande.",
            requires=("chronos",),
        ),
        MethodInfo(
            name="e3-chronos2-adapted-precomputed",
            team="E3",
            scenario="new_site",
            variant="adapted",
            mode=PRECOMPUTED,
            description="E3 : prévisions Chronos-2 adapté v2 déjà enregistrées par l'équipe.",
            run_key="e3-chronos-2-adapted-v2",
        ),
        MethodInfo(
            name="e3-chronos2-frozen-precomputed",
            team="E3",
            scenario="new_site",
            variant="frozen",
            mode=PRECOMPUTED,
            description="E3 : prévisions Chronos-2 gelé déjà enregistrées par l'équipe.",
            run_key="e3-chronos-2-frozen-v1",
        ),
        MethodInfo(
            name="e3-timesfm-precomputed",
            team="E3",
            scenario="new_site",
            variant="frozen",
            mode=PRECOMPUTED,
            description="E3 : prévisions TimesFM 2.5 gelé déjà enregistrées (lecture seule).",
            run_key="e3-google-TimesFM_2.5-frozen-v1",
        ),
    )
}


def _module_available(module: str) -> bool:
    """Vérifier qu'un paquet est installé sans l'importer."""
    return importlib.util.find_spec(module) is not None


def get_method_info(name: str) -> MethodInfo | None:
    """Fiche d'une méthode du catalogue, ou ``None`` si elle est inconnue."""
    return _CATALOGUE.get(name)


def method_availability(info: MethodInfo) -> tuple[bool, str | None]:
    """Dire si une méthode peut être lancée sur cette machine, et pourquoi sinon.

    Pour une méthode pré-calculée, la présence d'un résultat dépend du cas : elle n'est
    connue qu'au moment de ``request_forecast``.
    """
    if info.not_implemented:
        return False, f"{REASON_NOT_IMPLEMENTED}:{info.not_implemented}"
    for module in info.requires:
        if not _module_available(module):
            return False, f"{REASON_DEPENDENCY_MISSING}:{module}"
    return True, None


def case_inputs_available(info: MethodInfo, case: Case) -> tuple[bool, str | None]:
    """Vérifier, sans rien calculer, les fichiers d'entrée propres au cas.

    Les modèles entraînés d'E2 (HGB, MLP) exigent le contexte E1 de l'instantané du cas
    (``context.csv``) : sans lui, la méthode est écartée avec une raison explicite au lieu
    d'échouer pendant le calcul.
    """
    if info.team == "E2" and info.variant in ("hgb", "mlp"):
        from src.common.config import data_path

        path = data_path("processed") / case.snapshot_id / "context.csv"
        if not path.is_file():
            return False, f"{REASON_INPUT_MISSING}:context.csv:{case.snapshot_id}"
    return True, None


def list_methods(scenario: Scenario | None = None) -> pd.DataFrame:
    """Catalogue des méthodes, éventuellement filtré par scénario, avec disponibilité."""
    rows = []
    for info in _CATALOGUE.values():
        if scenario is not None and info.scenario != scenario:
            continue
        available, reason = method_availability(info)
        rows.append(
            {
                "name": info.name,
                "team": info.team,
                "scenario": info.scenario,
                "variant": info.variant,
                "mode": info.mode,
                "available": available,
                "reason": reason,
                "description": info.description,
            }
        )
    columns = ["name", "team", "scenario", "variant", "mode", "available", "reason"]
    return pd.DataFrame(rows, columns=columns + ["description"])


# -------------------------------------------------------------------------- adaptateurs


def _measured_history(history: pd.DataFrame) -> pd.DataFrame:
    """Donner à E2 les seules mesures publiées, comme son chargeur ``values="measured"``.

    Règle d'E2 (MOD-005) : ``count`` = ``count_raw`` si ``is_observed``, sinon manquant ;
    la valeur livrée par E1 reste dans ``count_e1``. Un historique déjà préparé par
    ``counts_history_loader`` (colonne ``count_e1`` présente) est laissé tel quel.
    Même règle que ``service.measured_history`` de l'interface.
    """
    if "count_e1" in history.columns:
        return history
    if not {"count_raw", "is_observed", "count"} <= set(history.columns):
        return history
    out = history.copy()
    out["count_e1"] = out["count"]
    observed = v1_service.bool_series(out["is_observed"])
    out["count"] = pd.to_numeric(out["count_raw"], errors="coerce").where(observed)
    return out


def publication_lag() -> int:
    """Délai de publication simulé commun (configuration du projet, lu par E2)."""
    from src.models.known.predict import default_publication_lag

    return default_publication_lag()


@functools.lru_cache(maxsize=4)
def _context(snapshot_id: str) -> pd.DataFrame:
    """Contexte E1 (calendrier, météo prévue) lu une fois par instantané pour un lot.

    Même fonction que l'interface (``load_context`` d'E2) ; sans ce cache, un lot sur le
    réseau relirait ``context.csv`` pour chaque cas.
    """
    from src.models.known.predict import load_context

    return load_context(snapshot_id)


def _app_service():
    """Service de l'interface (``src/app/service.py``), importé au premier calcul."""
    from src.app import service

    return service


def _allowed_history(case: Case, history: pd.DataFrame) -> pd.DataFrame:
    """Historique autorisé par l'interface : délai de publication et budget local E3."""
    if not {"interval_end", "timestamp", "counter_id"} <= set(history.columns):
        return history
    return _app_service().published_history(case, history, publication_lag())


def _run_e2_live(info: MethodInfo, case: Case, history: pd.DataFrame) -> ForecastResult:
    from src.models.known.predict import predict_24h

    lag = publication_lag()
    past = _measured_history(_allowed_history(case, history))
    if info.variant in ("hgb", "mlp"):
        model_run_id = _app_service().MLP_MODEL_IDS[info.run_key] if info.variant == "mlp" else None
        return predict_24h(
            case,
            past,
            variant=info.variant,
            model_run_id=model_run_id,
            context=_context(case.snapshot_id),
            publication_lag_hours=lag,
        )
    return predict_24h(case, past, variant=info.variant, publication_lag_hours=lag)


def _run_e3_live(info: MethodInfo, case: Case, history: pd.DataFrame) -> ForecastResult:
    from src.models.new.predict import CHRONOS_MODEL_NAME, predict_24h

    return predict_24h(
        case,
        _allowed_history(case, history),
        info.variant,
        model_name=CHRONOS_MODEL_NAME,
        publication_lag_hours=publication_lag(),
    )


def _archive_paths(root: Path | None = None) -> tuple[Path, ...]:
    """Fichiers de prévisions archivées, mêmes chemins que l'interface."""
    if root is None:
        from src.common.config import data_path

        base = data_path("predictions")
    else:
        base = root / "data" / "prediction_results"
    return tuple(sorted(base.glob("*/*.pred.csv")))


@functools.lru_cache(maxsize=4)
def _archive_catalog(versions: tuple[tuple[str, int, int], ...], snapshot_id: str):
    """Index des archives E3 (lu une fois par version des fichiers et par instantané)."""
    paths = tuple(Path(path) for path, _, _ in versions)
    return _app_service().archived_forecasts(paths, snapshot_id)


def saved_forecast(case: Case, method_run_id: str, root: Path | None = None) -> pd.DataFrame:
    """Prévisions E3 archivées pour ce cas **et cette méthode** ; ``FileNotFoundError`` sinon.

    Plusieurs méthodes E3 sont archivées pour un même cas (gelé, adapté v1/v2, TimesFM,
    MLP) : la sélection se fait par ``method_run_id``, jamais par l'ordre des fichiers.
    """
    versions = tuple(
        (str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in _archive_paths(root)
    )
    catalog = _archive_catalog(versions, case.snapshot_id)
    rows = catalog.loc[
        catalog["case_id"].eq(case.case_id) & catalog["method_run_id"].eq(method_run_id)
    ]
    if rows.empty:
        raise FileNotFoundError(f"Aucune prévision {method_run_id} archivée pour {case.case_id}.")
    if rows["archive"].nunique() != 1:
        raise ValueError(f"Prévisions {method_run_id} en double pour {case.case_id}.")
    return rows.drop(columns="archive").reset_index(drop=True)


def _run_e3_precomputed(info: MethodInfo, case: Case, history: pd.DataFrame) -> pd.DataFrame:
    # L'historique n'est pas utilisé : la prévision a été calculée et enregistrée par E3.
    return saved_forecast(case, info.run_key or "")


_Adapter = Callable[[MethodInfo, Case, pd.DataFrame], "ForecastResult | pd.DataFrame"]
_ADAPTERS: dict[tuple[str, str], _Adapter] = {
    ("E2", LIVE): _run_e2_live,
    ("E3", LIVE): _run_e3_live,
    ("E3", PRECOMPUTED): _run_e3_precomputed,
}


# --------------------------------------------------------------------- point d'entrée


def _validate(forecast: pd.DataFrame, case: Case) -> pd.DataFrame:
    """Unique point de validation des 24 horizons : celui de l'interface (``service.py``)."""
    return _app_service().validate_forecast(forecast, case)


def _error_result(case: Case, method_run_id: str, variant: str, exc: BaseException):
    """Résultat d'échec explicite, construit par la fonction existante d'E2."""
    from src.models.known.predict import error_result

    return error_result(case, method_run_id, variant, exc)


def _empty_result(case: Case, method_run_id: str, variant: str, reason: str) -> ForecastResult:
    """24 horizons sans prévision, statut ``unavailable`` : rien n'a été calculé."""
    predictions = target_timestamps(case.origin).assign(
        y_pred=np.nan,
        method_used=None,
        prediction_status="unavailable",
        status_reason=reason,
    )
    return ForecastResult(
        case=case,
        method_run_id=method_run_id,
        model_run_id=None,
        variant=variant,
        predictions=predictions,
        status="unavailable",
        status_reason=reason,
    )


def _case_status(forecast: pd.DataFrame) -> tuple[str, str | None]:
    """Statut global à partir des statuts par horizon (le plus défavorable l'emporte)."""
    statuses = forecast["prediction_status"].astype(str).str.lower()
    reasons = forecast.get("status_reason")
    for status in ("error", "unavailable", "fallback"):
        mask = statuses.eq(status)
        if mask.any():
            reason = None
            if reasons is not None:
                found = reasons[mask].dropna().astype(str)
                found = found[found.ne("")]
                reason = found.iloc[0] if len(found) else None
            return status, reason
    return "ok", None


def _as_case(case: Case | pd.Series | dict[str, Any]) -> Case:
    return case if isinstance(case, Case) else Case.from_row(case)


def unavailable_forecast(
    case: Case | pd.Series | dict[str, Any],
    reason: str,
    method_name: str = "none",
) -> ServiceForecast:
    """Résultat ``unavailable`` sans aucun calcul : 24 horizons vides (jamais 0) et raison.

    Utilisé par le routage lorsqu'aucune méthode n'est éligible pour un cas.
    """
    started = time.perf_counter()
    case = _as_case(case)
    info = get_method_info(method_name)
    variant = info.variant if info else "unknown"
    result = _empty_result(case, f"{method_name}:not-run", variant, reason)
    return _finish(case, method_name, info, None, result.to_forecast_frame(), result.cost, started)


def request_forecast(
    case: Case | pd.Series | dict[str, Any],
    method_name: str,
    history: pd.DataFrame,
) -> ServiceForecast:
    """Point d'entrée commun : prévoir 24 heures pour un cas avec une méthode du catalogue.

    ``history`` peut contenir l'historique complet du compteur (format counts.csv) : les
    méthodes E2/E3 refiltrent elles-mêmes le passé admissible. Ne lève pas d'exception
    pour une méthode inconnue, indisponible, incompatible ou en échec : le résultat porte
    alors un statut ``unavailable`` ou ``error`` et une raison explicite.
    """
    started = time.perf_counter()
    case = _as_case(case)
    info = get_method_info(method_name)

    def unavailable(reason: str) -> ServiceForecast:
        return unavailable_forecast(case, reason, method_name)

    if info is None:
        return unavailable(f"{REASON_UNKNOWN_METHOD}:{method_name}")
    if case.scenario != info.scenario:
        return unavailable(
            f"{REASON_SCENARIO_MISMATCH}:method={info.scenario},case={case.scenario}"
        )
    available, reason = method_availability(info)
    if not available:
        return unavailable(reason or REASON_NOT_IMPLEMENTED)
    available, reason = case_inputs_available(info, case)
    if not available:
        return unavailable(reason or REASON_INPUT_MISSING)

    adapter = _ADAPTERS[(info.team, info.mode)]
    try:
        output = adapter(info, case, history)
    except FileNotFoundError as exc:
        if info.mode == PRECOMPUTED:
            return unavailable(f"{REASON_NO_PRECOMPUTED}:{case.case_id}")
        output = _error_result(case, info.name, info.variant, exc)
    except Exception as exc:  # noqa: BLE001 - l'échec est tracé, jamais silencieux
        output = _error_result(case, info.name, info.variant, exc)

    if isinstance(output, ForecastResult):
        frame, cost = output.to_forecast_frame(), output.cost
    else:
        frame, cost = output, RunCost()

    try:
        validated = _validate(frame, case)
    except Exception as exc:  # noqa: BLE001 - sortie non conforme : échec explicite
        failed = _error_result(
            case, info.name, info.variant, ValueError(f"{REASON_INVALID_OUTPUT}: {exc}")
        )
        validated = _validate(failed.to_forecast_frame(), case)
    return _finish(case, method_name, info, info.name, validated, cost, started)


def _finish(
    case: Case,
    requested: str,
    info: MethodInfo | None,
    actual: str | None,
    forecast: pd.DataFrame,
    cost: RunCost,
    started: float,
) -> ServiceForecast:
    if actual is None:
        forecast = _validate(forecast, case)
    status, reason = _case_status(forecast)
    cost.wait_seconds = time.perf_counter() - started
    used = forecast["method_used"].dropna().astype(str) if "method_used" in forecast else []
    return ServiceForecast(
        requested_method=requested,
        actual_method=actual,
        team=info.team if info else None,
        scenario=case.scenario,
        mode=info.mode if info else None,
        status=status,
        reason=reason,
        method_run_id=str(forecast["method_run_id"].iloc[0]),
        forecast=forecast,
        cost=cost,
        methods_used=tuple(sorted(set(used))),
    )
