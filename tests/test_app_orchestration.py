"""Tests de l'orchestration E5 (src/app/orchestration.py), sur données synthétiques uniquement.

Les méthodes des autres équipes ne sont jamais modifiées : elles sont appelées telles
quelles (référence E2) ou remplacées le temps d'un test par ``unittest.mock.patch``.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.app import orchestration
from src.models.schemas import FORECAST_COLUMNS, Case, ForecastResult, target_timestamps

ORIGIN = pd.Timestamp("2026-08-10T00:00:00+00:00")
COUNTER = "SENS-A"


def make_case(scenario: str = "known_site") -> Case:
    return Case(
        case_id=f"case-{scenario}",
        counter_id=COUNTER,
        site_group_id="SITE-A",
        origin=ORIGIN,
        scenario=scenario,
        protocol_id="proto-test",
        snapshot_id="hist-test",
        local_budget_hours=168 if scenario == "new_site" else None,
    )


def make_history() -> pd.DataFrame:
    """3 semaines de passé + 24 h de futur ; valeur = indice de l'heure (traçable)."""
    hours = pd.date_range(
        ORIGIN - pd.Timedelta(days=21), ORIGIN + pd.Timedelta(hours=23), freq="h", tz="UTC"
    )
    values = np.arange(len(hours), dtype=float)
    history = pd.DataFrame(
        {
            "counter_id": COUNTER,
            "timestamp": hours,
            "interval_end": hours + pd.Timedelta(hours=1),
            "count_raw": values,
            "count": values,
            "is_observed": True,
            "is_scoreable": True,
        }
    )
    # Futur volontairement aberrant : il ne doit jamais influencer la prévision.
    history.loc[history["timestamp"] >= ORIGIN, ["count_raw", "count"]] = 1e9
    return history


def archived_frame(case: Case, method_run_id: str, y_pred: float = 5.0) -> pd.DataFrame:
    """Prévision E3 archivée SIMULÉE, au format complet de forecasts.csv."""
    return (
        target_timestamps(case.origin)
        .assign(
            case_id=case.case_id,
            method_run_id=method_run_id,
            model_run_id="amazon-chronos-2",
            counter_id=case.counter_id,
            origin=case.origin,
            scenario=case.scenario,
            y_pred=y_pred,
            variant="frozen",
            method_used="chronos-2",
            prediction_status="ok",
            status_reason=None,
            support_id="support-test",
            snapshot_id=case.snapshot_id,
            protocol_id=case.protocol_id,
        )
        .reindex(columns=FORECAST_COLUMNS)
    )


class CatalogueTests(unittest.TestCase):
    def test_catalogue_lists_both_teams_and_methods_available_on_dev(self):
        methods = orchestration.list_methods().set_index("name")
        self.assertEqual(set(methods["team"]), {"E2", "E3"})
        for name in ("e2-hgb", "e2-mlp-a", "e2-mlp-b", "e2-weekly-naive"):
            self.assertTrue(methods.loc[name, "available"], name)
        known = orchestration.list_methods("known_site")
        self.assertTrue(known["scenario"].eq("known_site").all())
        # Plus aucune méthode déclarée « non implémentée en amont » sur dev.
        self.assertFalse(
            methods["reason"].fillna("").str.startswith(orchestration.REASON_NOT_IMPLEMENTED).any()
        )

    def test_mlp_keys_are_those_of_the_interface(self):
        from src.app import service

        for name in ("e2-mlp-a", "e2-mlp-b"):
            key = orchestration.get_method_info(name).run_key
            self.assertIn(key, service.MLP_MODEL_IDS)

    def test_archived_methods_name_existing_e3_run_ids(self):
        from src.app import service

        for name in (
            "e3-chronos2-frozen-precomputed",
            "e3-chronos2-adapted-precomputed",
            "e3-timesfm-precomputed",
        ):
            run_id = orchestration.get_method_info(name).run_key
            self.assertIn(run_id, service.E3_METHOD_LABELS)


class RequestForecastTests(unittest.TestCase):
    def assert_24_horizons(self, forecast: pd.DataFrame):
        self.assertEqual(forecast["horizon"].tolist(), list(range(1, 25)))
        expected = [ORIGIN + pd.Timedelta(hours=h) for h in range(24)]
        self.assertEqual(list(forecast["target_timestamp"]), expected)

    def assert_no_fake_zero(self, forecast: pd.DataFrame):
        self.assertTrue(forecast["y_pred"].isna().all())
        self.assertFalse((forecast["y_pred"] == 0).any())

    # 1. Référence E2 réelle -------------------------------------------------------------
    def test_e2_reference_forecast_works_and_ignores_future(self):
        history = make_history()
        result = orchestration.request_forecast(make_case(), "e2-weekly-naive", history)

        self.assertEqual(result.status, "ok")
        self.assertIsNone(result.reason)
        self.assertEqual(result.requested_method, "e2-weekly-naive")
        self.assertEqual(result.actual_method, "e2-weekly-naive")
        self.assertEqual(result.team, "E2")
        self.assertEqual(result.scenario, "known_site")
        self.assertEqual(result.methods_used, ("weekly_naive",))
        self.assertTrue(result.is_complete)
        self.assert_24_horizons(result.forecast)

        by_hour = history.set_index("timestamp")["count_raw"]
        week = pd.Timedelta(hours=168)
        expected = [by_hour[t - week] for t in result.forecast["target_timestamp"]]
        self.assertEqual(result.forecast["y_pred"].tolist(), expected)
        self.assertGreaterEqual(result.cost.wait_seconds, 0.0)

    # 2. Méthodes indisponibles ----------------------------------------------------------
    def test_trained_e2_without_context_is_unavailable_with_reason(self):
        with patch(
            "src.models.known.predict.predict_24h", side_effect=AssertionError("non")
        ) as called:
            result = orchestration.request_forecast(make_case(), "e2-hgb", make_history())
        called.assert_not_called()
        self.assertEqual(result.status, "unavailable")
        self.assertEqual(
            result.reason, f"{orchestration.REASON_INPUT_MISSING}:context.csv:hist-test"
        )
        self.assertIsNone(result.actual_method)
        self.assertFalse(result.is_complete)
        self.assert_24_horizons(result.forecast)
        self.assert_no_fake_zero(result.forecast)

    def test_unknown_method_is_unavailable(self):
        result = orchestration.request_forecast(make_case(), "does-not-exist", make_history())
        self.assertEqual(result.status, "unavailable")
        self.assertTrue(result.reason.startswith(orchestration.REASON_UNKNOWN_METHOD))
        self.assertIsNone(result.team)

    def test_missing_optional_dependency_is_unavailable(self):
        with patch.object(orchestration, "_module_available", return_value=False):
            result = orchestration.request_forecast(
                make_case("new_site"), "e3-chronos2-frozen", make_history()
            )
        self.assertEqual(result.status, "unavailable")
        self.assertEqual(result.reason, f"{orchestration.REASON_DEPENDENCY_MISSING}:chronos")
        self.assert_no_fake_zero(result.forecast)

    def test_missing_precomputed_result_is_unavailable(self):
        with patch.object(orchestration, "saved_forecast", side_effect=FileNotFoundError("absent")):
            result = orchestration.request_forecast(
                make_case("new_site"), "e3-chronos2-frozen-precomputed", make_history()
            )
        self.assertEqual(result.status, "unavailable")
        self.assertTrue(result.reason.startswith(orchestration.REASON_NO_PRECOMPUTED))
        self.assert_no_fake_zero(result.forecast)

    # 3. Scénario incompatible -----------------------------------------------------------
    def test_scenario_mismatch_does_not_call_the_model(self):
        with patch(
            "src.models.known.predict.predict_24h",
            side_effect=AssertionError("ne doit pas être appelé"),
        ) as called:
            result = orchestration.request_forecast(
                make_case("new_site"), "e2-weekly-naive", make_history()
            )
        called.assert_not_called()
        self.assertEqual(result.status, "unavailable")
        self.assertTrue(result.reason.startswith(orchestration.REASON_SCENARIO_MISMATCH))
        self.assertIsNone(result.actual_method)
        self.assert_no_fake_zero(result.forecast)

    # 4. Exception convertie en erreur ---------------------------------------------------
    def test_model_exception_becomes_error_result(self):
        with patch("src.models.known.predict.predict_24h", side_effect=RuntimeError("boom")):
            result = orchestration.request_forecast(make_case(), "e2-weekly-naive", make_history())
        self.assertEqual(result.status, "error")
        self.assertIn("RuntimeError: boom", result.reason)
        self.assertEqual(result.actual_method, "e2-weekly-naive")
        self.assert_24_horizons(result.forecast)
        self.assert_no_fake_zero(result.forecast)

    # 5. Validation des 24 horizons ------------------------------------------------------
    def test_output_with_23_horizons_is_rejected(self):
        case = make_case()
        predictions = (
            target_timestamps(ORIGIN)
            .iloc[:23]
            .assign(
                y_pred=10.0, method_used="weekly_naive", prediction_status="ok", status_reason=None
            )
        )
        short = ForecastResult(
            case=case,
            method_run_id="fake",
            model_run_id=None,
            variant="reference",
            predictions=predictions,
            status="ok",
        )
        with patch("src.models.known.predict.predict_24h", return_value=short):
            result = orchestration.request_forecast(case, "e2-weekly-naive", make_history())
        self.assertEqual(result.status, "error")
        self.assertIn(orchestration.REASON_INVALID_OUTPUT, result.reason)
        self.assert_24_horizons(result.forecast)
        self.assert_no_fake_zero(result.forecast)

    def test_precomputed_output_with_wrong_hours_is_rejected(self):
        case = make_case("new_site")
        frame = archived_frame(case, "e3-chronos-2-frozen-v1")
        frame["target_timestamp"] += pd.Timedelta(hours=1)  # décalage d'une heure
        with patch.object(orchestration, "saved_forecast", return_value=frame):
            result = orchestration.request_forecast(
                case, "e3-chronos2-frozen-precomputed", make_history()
            )
        self.assertEqual(result.status, "error")
        self.assertIn(orchestration.REASON_INVALID_OUTPUT, result.reason)
        self.assert_24_horizons(result.forecast)


class SavedForecastTests(unittest.TestCase):
    """G3 : plusieurs méthodes E3 archivées pour un même cas, lecture réelle des fichiers."""

    def test_selects_by_method_run_id_not_by_file_order(self):
        import tempfile
        from pathlib import Path

        case = make_case("new_site")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "data" / "prediction_results" / "EXP-E3"
            folder.mkdir(parents=True)
            # « adapted » est trié avant « frozen » : l'ancien lecteur aurait pris celui-ci.
            for run_id, value in (
                ("e3-chronos-2-adapted-v2", 1.0),
                ("e3-chronos-2-frozen-v1", 2.0),
            ):
                archived_frame(case, run_id, value).to_csv(
                    folder / f"{run_id}-validation.pred.csv", index=False
                )
            frozen = orchestration.saved_forecast(case, "e3-chronos-2-frozen-v1", Path(tmp))
            adapted = orchestration.saved_forecast(case, "e3-chronos-2-adapted-v2", Path(tmp))
            with self.assertRaises(FileNotFoundError):
                orchestration.saved_forecast(case, "e3-google-TimesFM_2.5-frozen-v1", Path(tmp))
        self.assertEqual(set(frozen["method_run_id"]), {"e3-chronos-2-frozen-v1"})
        self.assertEqual(set(pd.to_numeric(frozen["y_pred"])), {2.0})
        self.assertEqual(set(adapted["method_run_id"]), {"e3-chronos-2-adapted-v2"})
        self.assertEqual(len(frozen), 24)


class InterfaceEquivalenceTests(unittest.TestCase):
    """G5/G6 : mêmes entrées et même validation que l'interface (service.py)."""

    def test_reference_equals_interface_calculation(self):
        from src.app import service

        case, history = make_case(), make_history()
        ours = orchestration.request_forecast(case, "e2-weekly-profile-median", history)
        lag = orchestration.publication_lag()
        theirs = service.calculate_reference(case, history, "reference_profile", lag)
        self.assertEqual(ours.status, "ok")
        pd.testing.assert_series_equal(
            pd.to_numeric(ours.forecast["y_pred"]).reset_index(drop=True),
            pd.to_numeric(theirs.forecast["y_pred"]).reset_index(drop=True),
        )

    def test_history_after_publication_cutoff_is_never_used(self):
        case = make_case()
        history = make_history()
        cutoff = ORIGIN - pd.Timedelta(hours=orchestration.publication_lag())
        seen = {}

        def spy(case, history, *args, **kwargs):
            seen["max_end"] = history["interval_end"].max()
            raise RuntimeError("stop")

        with patch("src.models.known.predict.predict_24h", side_effect=spy):
            orchestration.request_forecast(case, "e2-weekly-naive", history)
        self.assertLessEqual(seen["max_end"], cutoff)


if __name__ == "__main__":
    unittest.main()
