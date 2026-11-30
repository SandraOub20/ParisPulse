"""Traitement par lots E5 : prévoir de nombreux cas avec mesure du coût.

Responsabilité « Application et passage à l'échelle ». Ce module ne contient aucune
règle de routage ni de prévision : chaque cas passe par ``routing.route_forecast`` et
son statut par ``coverage.outcome_status``.

Le chargement de l'historique est injecté (``HistoryLoader``) pour comparer des
stratégies existantes sans les réécrire :
- ``scan_loader`` : ``v1_service.load_counter_history``, relit counts.csv à chaque cas
  (traitement séquentiel naïf, faible mémoire) ;
- ``preloaded_loader`` : un historique déjà en mémoire, découpé une seule fois par
  compteur ; pour un instantané réel, ``src.models.known.predict.counts_history_loader``
  (E2) joue le même rôle.

Garanties : un cas en échec n'interrompt pas le lot (statut ``error`` et message) ;
chaque cas conserve statut, raison et prévision ; aucune prévision n'est complétée.
"""

from __future__ import annotations

import statistics
import time
import tracemalloc
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

from src.app import coverage, routing, v1_service
from src.models.schemas import Case

HistoryLoader = Callable[[str], pd.DataFrame]

SUCCESS_STATUSES = (coverage.STATUS_COMPLETE, coverage.STATUS_FALLBACK_COMPLETE)
OUTCOME_GROUPS = {
    "success": SUCCESS_STATUSES,
    "partial": (coverage.STATUS_PARTIAL,),
    "unavailable": (coverage.STATUS_UNAVAILABLE,),
    "failed": (coverage.STATUS_ERROR,),
}
RUN_COLUMNS = [
    "case_id",
    "counter_id",
    "scenario",
    "status",
    "route_status",
    "reason",
    "selected_method",
    "is_fallback",
    "n_predicted",
    "n_history_rows",
    "load_seconds",
    "route_seconds",
    "total_seconds",
    "error",
]


def _rss_mb() -> float | None:
    try:
        import psutil

        return psutil.Process().memory_info().rss / 2**20
    except Exception:  # noqa: BLE001 - mesure facultative
        return None


def peak_rss_mb() -> float | None:
    """Pic de mémoire résidente du processus depuis son démarrage (si disponible)."""
    try:
        import psutil

        info = psutil.Process().memory_info()
        peak = getattr(info, "peak_wset", None)  # Windows
        if peak is None:
            import resource  # Unix : ru_maxrss en Ko (Linux)

            return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
        return peak / 2**20
    except Exception:  # noqa: BLE001 - mesure facultative
        return None


@dataclass
class CaseRun:
    """Résultat d'un cas du lot (la prévision reste attachée)."""

    case_id: str
    counter_id: str
    scenario: str
    status: str
    route_status: str | None
    reason: str | None
    selected_method: str | None
    is_fallback: bool | None
    n_predicted: int
    n_history_rows: int
    load_seconds: float
    route_seconds: float
    total_seconds: float
    error: str | None = None
    forecast: pd.DataFrame | None = field(default=None, repr=False)
    history_bytes: int = 0

    def row(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in RUN_COLUMNS}


@dataclass
class BatchResult:
    """Lot complet : un ``CaseRun`` par cas, dans l'ordre d'entrée, et coûts globaux."""

    loader_name: str
    runs: list[CaseRun]
    total_seconds: float
    rss_start_mb: float | None
    rss_end_mb: float | None
    traced_peak_mb: float | None

    def table(self) -> pd.DataFrame:
        return pd.DataFrame([r.row() for r in self.runs], columns=RUN_COLUMNS)

    def forecasts(self) -> pd.DataFrame:
        frames = [r.forecast for r in self.runs if r.forecast is not None]
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

    def outcome_counts(self) -> dict[str, int]:
        counts = {name: 0 for name in OUTCOME_GROUPS}
        for run in self.runs:
            for name, statuses in OUTCOME_GROUPS.items():
                if run.status in statuses:
                    counts[name] += 1
        return counts

    def metrics(self) -> dict[str, Any]:
        """Indicateurs mesurés du lot ; ``None`` si sans objet (lot vide)."""
        per_case = [r.total_seconds for r in self.runs]
        forecasts = self.forecasts()
        n = len(self.runs)
        quantiles = statistics.quantiles(per_case, n=20) if n >= 2 else per_case
        return {
            "loader": self.loader_name,
            "n_cases": n,
            "n_counters": len({r.counter_id for r in self.runs}),
            "total_seconds": self.total_seconds,
            "mean_seconds_per_case": statistics.fmean(per_case) if n else None,
            "median_seconds_per_case": statistics.median(per_case) if n else None,
            "p95_seconds_per_case": quantiles[-1] if n else None,
            "load_seconds": sum(r.load_seconds for r in self.runs),
            "route_seconds": sum(r.route_seconds for r in self.runs),
            "input_rows": sum(r.n_history_rows for r in self.runs),
            "input_mb": sum(r.history_bytes for r in self.runs) / 2**20,
            "output_rows": len(forecasts),
            "output_mb": (float(forecasts.memory_usage(deep=True).sum()) / 2**20 if n else 0.0),
            **self.outcome_counts(),
            "rss_start_mb": self.rss_start_mb,
            "rss_end_mb": self.rss_end_mb,
            "traced_peak_mb": self.traced_peak_mb,
        }


# ----------------------------------------------------------------------------- chargeurs


def preloaded_loader(history: pd.DataFrame) -> HistoryLoader:
    """Découper une fois un historique multi-compteurs ; compteur absent -> vide."""
    if history is None or history.empty:
        groups: dict[str, pd.DataFrame] = {}
        columns = [] if history is None else list(history.columns)
    else:
        keys = history["counter_id"].astype(str)
        groups = {cid: frame for cid, frame in history.groupby(keys, sort=False)}
        columns = list(history.columns)
    empty = pd.DataFrame(columns=columns)

    def load(counter_id: str) -> pd.DataFrame:
        return groups.get(str(counter_id), empty)

    return load


def scan_loader(snapshot_dir: Path) -> HistoryLoader:
    """Relire counts.csv pour chaque compteur (chargeur V1 existant, sans cache)."""
    snapshot_dir = Path(snapshot_dir)

    def load(counter_id: str) -> pd.DataFrame:
        return v1_service.load_counter_history(snapshot_dir, counter_id)

    return load


# ----------------------------------------------------------------------------------- lot


def _as_case(case: Case | pd.Series | dict[str, Any]) -> Case:
    return case if isinstance(case, Case) else Case.from_row(case)


def _failed_run(case_id: str, counter_id: str, scenario: str, exc: BaseException, **kw):
    message = f"{type(exc).__name__}: {exc}"[:300]
    return CaseRun(
        case_id=case_id,
        counter_id=counter_id,
        scenario=scenario,
        status=coverage.STATUS_ERROR,
        route_status=None,
        reason=message,
        selected_method=None,
        is_fallback=None,
        n_predicted=0,
        error=message,
        **kw,
    )


def run_case(
    case: Case | pd.Series | dict[str, Any],
    load_history: HistoryLoader,
    publication_lag_hours: int | None = None,
) -> CaseRun:
    """Charger l'historique d'un cas puis le router ; ne lève jamais d'exception."""
    started = time.perf_counter()
    try:
        case = _as_case(case)
    except Exception as exc:  # noqa: BLE001 - ligne de cas invalide : échec tracé
        get = case.get if hasattr(case, "get") else (lambda _k, _d=None: None)
        elapsed = time.perf_counter() - started
        return _failed_run(
            str(get("case_id", "?")),
            str(get("counter_id", "?")),
            str(get("scenario", "?")),
            exc,
            n_history_rows=0,
            load_seconds=0.0,
            route_seconds=0.0,
            total_seconds=elapsed,
        )
    ids = (case.case_id, case.counter_id, case.scenario)

    try:
        history = load_history(case.counter_id)
    except Exception as exc:  # noqa: BLE001 - échec de lecture : cas suivant
        elapsed = time.perf_counter() - started
        return _failed_run(
            *ids,
            exc,
            n_history_rows=0,
            load_seconds=elapsed,
            route_seconds=0.0,
            total_seconds=elapsed,
        )
    loaded = time.perf_counter()

    try:
        decision = routing.route_forecast(case, history, publication_lag_hours)
    except Exception as exc:  # noqa: BLE001 - échec de routage : cas suivant
        ended = time.perf_counter()
        return _failed_run(
            *ids,
            exc,
            n_history_rows=len(history),
            load_seconds=loaded - started,
            route_seconds=ended - loaded,
            total_seconds=ended - started,
        )
    ended = time.perf_counter()

    return CaseRun(
        case_id=case.case_id,
        counter_id=case.counter_id,
        scenario=case.scenario,
        status=coverage.outcome_status(decision),
        route_status=decision.status,
        reason=decision.reason,
        selected_method=decision.selected_method,
        is_fallback=decision.is_fallback,
        n_predicted=decision.result.n_predicted,
        n_history_rows=len(history),
        load_seconds=loaded - started,
        route_seconds=ended - loaded,
        total_seconds=ended - started,
        forecast=decision.result.forecast,
        # Mesuré hors chronométrage.
        history_bytes=int(history.memory_usage(deep=False).sum()),
    )


def run_batch(
    cases: Iterable[Case | pd.Series | dict[str, Any]],
    load_history: HistoryLoader,
    *,
    loader_name: str = "custom",
    publication_lag_hours: int | None = None,
    track_memory: bool = False,
) -> BatchResult:
    """Traiter tous les cas dans l'ordre ; un échec n'arrête jamais le lot.

    ``track_memory`` active ``tracemalloc`` (pic des allocations Python/NumPy) : plus
    précis mais plus lent ; ne pas l'utiliser pour mesurer les temps.
    """
    if isinstance(cases, pd.DataFrame):
        cases = [row for _, row in cases.iterrows()]
    if track_memory:
        tracemalloc.start()
    rss_start = _rss_mb()
    started = time.perf_counter()
    try:
        runs = [run_case(case, load_history, publication_lag_hours) for case in cases]
        total = time.perf_counter() - started
        traced = tracemalloc.get_traced_memory()[1] / 2**20 if track_memory else None
    finally:
        if track_memory:
            tracemalloc.stop()
    return BatchResult(
        loader_name=loader_name,
        runs=runs,
        total_seconds=total,
        rss_start_mb=rss_start,
        rss_end_mb=_rss_mb(),
        traced_peak_mb=traced,
    )
