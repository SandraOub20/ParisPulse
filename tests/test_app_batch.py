"""Tests du traitement par lots E5 (src/app/batch.py).

DONNÉES SYNTHÉTIQUES uniquement. Les situations « SIMULÉ » remplacent temporairement
une fonction avec ``unittest.mock.patch`` (aucun fichier d'une autre équipe modifié).
Les mesures réelles de passage à l'échelle sont dans reports/experiments/E5-scalabilite.md.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.app import batch, coverage, routing
from src.models.schemas import Case

ORIGIN = pd.Timestamp("2026-08-10T00:00:00+00:00")


def counter_history(counter_id: str, days: float) -> pd.DataFrame:
    hours = pd.date_range(
        ORIGIN - pd.Timedelta(days=days), ORIGIN + pd.Timedelta(hours=23), freq="h", tz="UTC"
    )
    values = (np.arange(len(hours)) % 37).astype(float)
    return pd.DataFrame(
        {
            "counter_id": counter_id,
            "timestamp": hours,
            "interval_end": hours + pd.Timedelta(hours=1),
            "count_raw": values,
            "count": values,
            "is_observed": True,
            "is_scoreable": True,
        }
    )


def case(counter_id: str, scenario: str = "known_site") -> Case:
    return Case(
        case_id=f"{counter_id}-{scenario}",
        counter_id=counter_id,
        site_group_id=counter_id,
        origin=ORIGIN,
        scenario=scenario,
        protocol_id="proto-test",
        snapshot_id="hist-test",
        local_budget_hours=168 if scenario == "new_site" else None,
    )


HISTORY = pd.concat(
    [counter_history("A", 21), counter_history("B", 21), counter_history("SHORT", 3)],
    ignore_index=True,
)
LOADER = batch.preloaded_loader(HISTORY)


class MixedResultTests(unittest.TestCase):
    def test_mixed_statuses_are_preserved_in_input_order(self):
        cases = [case("A"), case("SHORT"), case("GHOST"), case("B")]
        result = batch.run_batch(cases, LOADER)
        table = result.table()
        self.assertEqual(table["case_id"].tolist(), [c.case_id for c in cases])
        status = dict(zip(table["counter_id"], table["status"], strict=True))
        self.assertEqual(status["A"], coverage.STATUS_FALLBACK_COMPLETE)  # E2 réel
        self.assertEqual(status["B"], coverage.STATUS_FALLBACK_COMPLETE)
        self.assertEqual(status["SHORT"], coverage.STATUS_UNAVAILABLE)
        self.assertEqual(status["GHOST"], coverage.STATUS_UNAVAILABLE)  # absent : pas d'erreur
        reasons = dict(zip(table["counter_id"], table["reason"], strict=True))
        self.assertIn(routing.REASON_INSUFFICIENT_HISTORY, reasons["SHORT"])
        self.assertEqual(
            result.outcome_counts(), {"success": 2, "partial": 0, "unavailable": 2, "failed": 0}
        )

    def test_each_case_keeps_its_own_forecast(self):
        result = batch.run_batch([case("A"), case("SHORT")], LOADER)
        a, short = result.runs
        self.assertEqual(len(a.forecast), 24)
        self.assertTrue(a.forecast["y_pred"].notna().all())
        self.assertTrue(short.forecast["y_pred"].isna().all())  # jamais de zéro inventé
        self.assertEqual(len(result.forecasts()), 48)


class FailureIsolationTests(unittest.TestCase):
    def test_history_load_failure_does_not_stop_the_batch(self):
        def flaky(counter_id: str) -> pd.DataFrame:
            if counter_id == "B":
                raise OSError("simulated read failure")  # SIMULÉ
            return LOADER(counter_id)

        result = batch.run_batch([case("A"), case("B"), case("A2")], flaky)
        table = result.table().set_index("counter_id")
        self.assertEqual(table.loc["B", "status"], coverage.STATUS_ERROR)
        self.assertIn("OSError: simulated read failure", table.loc["B", "error"])
        self.assertEqual(table.loc["A", "status"], coverage.STATUS_FALLBACK_COMPLETE)
        self.assertEqual(len(result.runs), 3)

    def test_routing_exception_is_isolated(self):
        real = routing.route_forecast

        def explode_for_b(c, history, lag=None):
            if c.counter_id == "B":
                raise RuntimeError("simulated routing bug")  # SIMULÉ
            return real(c, history, lag)

        with patch.object(routing, "route_forecast", side_effect=explode_for_b):
            result = batch.run_batch([case("A"), case("B")], LOADER)
        statuses = [r.status for r in result.runs]
        self.assertEqual(statuses, [coverage.STATUS_FALLBACK_COMPLETE, coverage.STATUS_ERROR])
        self.assertEqual(result.outcome_counts()["failed"], 1)

    def test_invalid_case_row_is_reported_not_raised(self):
        bad = {"case_id": "bad", "counter_id": "A", "scenario": "known_site"}  # sans origine
        result = batch.run_batch([bad, case("A")], LOADER)
        self.assertEqual(result.runs[0].status, coverage.STATUS_ERROR)
        self.assertEqual(result.runs[0].case_id, "bad")
        self.assertEqual(result.runs[1].status, coverage.STATUS_FALLBACK_COMPLETE)

    def test_partial_forecast_is_classified_as_partial(self):
        real = routing.route_forecast

        def partial(c, history, lag=None):  # SIMULÉ : 4 horizons retirés
            decision = real(c, history, lag)
            decision.result.forecast.loc[20:, "y_pred"] = np.nan
            return decision

        with patch.object(routing, "route_forecast", side_effect=partial):
            result = batch.run_batch([case("A")], LOADER)
        self.assertEqual(result.runs[0].status, coverage.STATUS_PARTIAL)
        self.assertEqual(result.runs[0].n_predicted, 20)


class EmptyInputTests(unittest.TestCase):
    def test_empty_case_list(self):
        result = batch.run_batch([], LOADER)
        metrics = result.metrics()
        self.assertEqual(metrics["n_cases"], 0)
        self.assertIsNone(metrics["mean_seconds_per_case"])
        self.assertEqual(metrics["output_rows"], 0)
        self.assertTrue(result.forecasts().empty)
        self.assertTrue(result.table().empty)

    def test_empty_history(self):
        loader = batch.preloaded_loader(pd.DataFrame(columns=HISTORY.columns))
        result = batch.run_batch([case("A")], loader)
        self.assertEqual(result.runs[0].status, coverage.STATUS_UNAVAILABLE)
        self.assertEqual(result.runs[0].n_history_rows, 0)


class ConsistencyTests(unittest.TestCase):
    def test_scan_and_preloaded_loaders_give_identical_results(self):
        """Les deux stratégies comparées dans le benchmark produisent les mêmes sorties."""
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = Path(tmp)
            HISTORY.to_csv(snapshot / "counts.csv", index=False)
            cases = [case("A"), case("SHORT"), case("B")]
            scanned = batch.run_batch(cases, batch.scan_loader(snapshot))
            preloaded = batch.run_batch(cases, LOADER)
        cols = ["case_id", "horizon", "y_pred", "prediction_status"]
        pd.testing.assert_frame_equal(
            scanned.forecasts()[cols], preloaded.forecasts()[cols], check_dtype=False
        )
        self.assertEqual(scanned.table()["status"].tolist(), preloaded.table()["status"].tolist())

    def test_dataframe_of_cases_is_accepted(self):
        rows = pd.DataFrame(
            [
                {
                    "case_id": "A-1",
                    "counter_id": "A",
                    "origin": ORIGIN.isoformat(),
                    "scenario": "known_site",
                    "protocol_id": "p",
                    "snapshot_id": "s",
                }
            ]
        )
        result = batch.run_batch(rows, LOADER)
        self.assertEqual(result.runs[0].status, coverage.STATUS_FALLBACK_COMPLETE)


class MetricsTests(unittest.TestCase):
    def test_metrics_are_consistent(self):
        cases = [case("A"), case("B"), case("SHORT")]
        result = batch.run_batch(cases, LOADER, loader_name="preloaded")
        m = result.metrics()
        self.assertEqual(m["loader"], "preloaded")
        self.assertEqual(m["n_cases"], 3)
        self.assertEqual(m["n_counters"], 3)
        self.assertEqual(m["output_rows"], 72)
        self.assertEqual(m["input_rows"], sum(len(LOADER(c.counter_id)) for c in cases))
        self.assertGreater(m["input_mb"], 0)
        self.assertEqual(m["success"] + m["partial"] + m["unavailable"] + m["failed"], 3)
        per_case = result.table()["total_seconds"]
        self.assertTrue((per_case >= 0).all())
        self.assertGreaterEqual(m["total_seconds"], per_case.sum() * 0.99)
        for run in result.runs:
            self.assertAlmostEqual(
                run.total_seconds, run.load_seconds + run.route_seconds, places=6
            )

    def test_memory_tracking(self):
        result = batch.run_batch([case("A")], LOADER, track_memory=True)
        self.assertGreater(result.traced_peak_mb, 0)
        self.assertIsNone(batch.run_batch([case("A")], LOADER).traced_peak_mb)


class SelectionTests(unittest.TestCase):
    def test_benchmark_case_selection_is_deterministic_and_spread(self):
        from src.app.benchmark_scale import select_cases

        pool = pd.DataFrame({"case_id": [f"c{i:03d}" for i in range(100)], "origin": "o"})
        first = select_cases(pool, "o", 10)
        self.assertEqual(first["case_id"].tolist(), select_cases(pool, "o", 10)["case_id"].tolist())
        self.assertEqual(first["case_id"].iloc[0], "c000")
        self.assertEqual(first["case_id"].iloc[-1], "c099")
        self.assertEqual(len(select_cases(pool, "o", 500)), 100)


if __name__ == "__main__":
    unittest.main()
