"""Tests du parcours complet E5 (src/app/workflow.py).

DONNÉES SYNTHÉTIQUES uniquement. Les situations « SIMULÉ » remplacent temporairement une
fonction avec ``unittest.mock.patch`` ; aucun fichier d'une autre équipe n'est modifié.
La démonstration sur données réelles est dans reports/experiments/E5-workflow-demo.md.
"""

from __future__ import annotations

import json
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.app import coverage, orchestration, routing, workflow
from src.models.known import predict as e2_predict
from src.models.schemas import FORECAST_COLUMNS, Case, target_timestamps

ORIGIN = pd.Timestamp("2026-08-10T00:00:00+00:00")
LAG = 24
LABEL = "synthetic:test"
PROFILE, NAIVE = "e2-weekly-profile-median", "e2-weekly-naive"
REAL_E2 = e2_predict.predict_24h


def history(counter_id: str = "K", days: float = 21, stale_days: float = 0) -> pd.DataFrame:
    end = ORIGIN - pd.Timedelta(hours=LAG) - pd.Timedelta(days=stale_days)
    hours = pd.date_range(end - pd.Timedelta(days=days), end, freq="h", tz="UTC", inclusive="left")
    values = (np.arange(len(hours)) % 40).astype(float)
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


def inv(counter_id: str = "K", role: str = "S_train", status: str = "retained") -> dict:
    return {"counter_id": counter_id, "site_role": role, "selection_status": status}


def run(inv_row=None, hist=None, **kwargs) -> workflow.WorkflowResult:
    return workflow.run_workflow(
        inv_row if inv_row is not None else inv(),
        hist if hist is not None else history(),
        snapshot_id="syn",
        data_label=LABEL,
        origin=kwargs.pop("origin", ORIGIN),
        publication_lag_hours=LAG,
        **kwargs,
    )


def saved_frame(
    case: Case, status: str = "ok", method_run_id: str = "e3-chronos-2-frozen-v1"
) -> pd.DataFrame:
    """Prévision E3 enregistrée SIMULÉE (format complet de forecasts.csv)."""
    ok = status == "ok"
    return (
        target_timestamps(case.origin)
        .assign(
            case_id=case.case_id,
            method_run_id=method_run_id,
            model_run_id="amazon-chronos-2",
            counter_id=case.counter_id,
            origin=case.origin,
            scenario=case.scenario,
            y_pred=5.0 if ok else np.nan,
            variant="frozen",
            method_used="chronos-2" if ok else None,
            prediction_status=status,
            status_reason=None if ok else "ValueError: aucune mesure",
            support_id="support-test",
            snapshot_id=case.snapshot_id,
            protocol_id=case.protocol_id,
        )
        .reindex(columns=FORECAST_COLUMNS)
    )


def saved_archive(status: str = "ok", *run_ids: str):
    """SIMULÉ : archives E3 contenant ``run_ids`` (toutes les méthodes si vide)."""

    def fake(case, method_run_id, root=None):
        if run_ids and method_run_id not in run_ids:
            raise FileNotFoundError(method_run_id)
        return saved_frame(case, status, method_run_id)

    return patch.object(orchestration, "saved_forecast", side_effect=fake)


class SuccessTests(unittest.TestCase):
    def test_known_site_complete_workflow_with_live_forecast(self):
        result = run()
        s = result.steps
        self.assertEqual(
            list(s),
            [
                "1_counter",
                "2_history",
                "3_data_checks",
                "4_coverage",
                "5_routing",
                "6_forecast",
                "7_validation",
                "8_explanation",
                "9_routing_only_cross_check",
            ],
        )
        self.assertEqual(s["1_counter"]["scenario"], "known_site")
        self.assertEqual(s["1_counter"]["case_source"], "technical")
        self.assertTrue(s["3_data_checks"]["history_sufficient"])
        self.assertTrue(s["3_data_checks"]["history_fresh"])
        self.assertEqual(s["4_coverage"]["pre_forecast_status"], coverage.STATUS_SUPPORTED)
        self.assertEqual(s["4_coverage"]["eligible_methods"], [PROFILE, NAIVE])
        self.assertEqual(s["5_routing"]["routing_version"], routing.ROUTING_VERSION)
        self.assertEqual(s["6_forecast"]["selected_method"], PROFILE)
        self.assertEqual(s["6_forecast"]["forecast_source"], workflow.SOURCE_LIVE)
        v = s["7_validation"]
        self.assertTrue(v["validator_passed"])
        self.assertTrue(v["horizons_1_to_24_unique"] and v["timestamps_consecutive_from_origin"])
        self.assertTrue(v["predictions_non_negative"] and v["statuses_allowed"])
        self.assertEqual(v["n_predicted_hours"], 24)
        self.assertEqual(result.final_status, coverage.STATUS_FALLBACK_COMPLETE)
        self.assertIn(f"{PROFILE} retenue", s["8_explanation"]["text"])
        self.assertFalse(s["9_routing_only_cross_check"]["applicable"])
        self.assertEqual(len(result.forecast), 24)

    def test_saved_result_is_labelled_not_recalculated(self):
        new_inv = inv("N", "S_dev_new", "reserved_dev_new")
        with (
            patch.object(orchestration, "_module_available", return_value=False),
            saved_archive("ok", "e3-chronos-2-frozen-v1"),
        ):
            result = run(new_inv, history("N"), local_budget_hours=168)
        s6 = result.steps["6_forecast"]
        self.assertEqual(s6["selected_method"], "e3-chronos2-frozen-precomputed")
        self.assertEqual(s6["forecast_source"], workflow.SOURCE_SAVED)
        self.assertTrue(result.steps["7_validation"]["validator_passed"])
        reasons = {a["method"]: a["reason"] for a in s6["attempts"]}
        self.assertEqual(reasons["e3-chronos2-frozen"], "dependency_missing:chronos")


class RefusalTests(unittest.TestCase):
    def test_counter_missing_from_history(self):
        result = run(hist=history("OTHER"))
        self.assertEqual(result.final_status, coverage.STATUS_INVENTORY_ONLY)
        self.assertFalse(result.steps["2_history"]["present_in_history"])
        self.assertFalse(result.steps["6_forecast"]["executed"])
        self.assertFalse(result.steps["7_validation"]["performed"])
        self.assertIsNone(result.forecast)

    def test_insufficient_history_calls_no_model(self):
        with patch.object(e2_predict, "predict_24h", side_effect=AssertionError("non")) as e2:
            result = run(hist=history(days=3))
        e2.assert_not_called()
        self.assertEqual(result.final_status, coverage.STATUS_INSUFFICIENT)
        self.assertEqual(result.steps["6_forecast"]["forecast_source"], workflow.SOURCE_NONE)
        cross = result.steps["9_routing_only_cross_check"]
        self.assertTrue(cross["applicable"] and cross["consistent"])

    def test_stale_history_calls_no_model(self):
        with patch.object(e2_predict, "predict_24h", side_effect=AssertionError("non")) as e2:
            result = run(hist=history(stale_days=30))
        e2.assert_not_called()
        self.assertEqual(result.final_status, coverage.STATUS_STALE)
        self.assertFalse(result.steps["3_data_checks"]["history_fresh"])
        self.assertIn("stale_history", result.final_reason)

    def test_out_of_scope_counter(self):
        result = run(inv("X", "none", "excluded"), history("X"))
        self.assertEqual(result.final_status, coverage.STATUS_OUT_OF_SCOPE)
        self.assertIn("excluded", result.steps["8_explanation"]["text"])
        self.assertEqual(result.steps["5_routing"]["chain"], [])


class FailureTests(unittest.TestCase):
    def test_fallback_to_naive_when_profile_fails(self):
        # SIMULÉ : la variante médiane d'E2 échoue, la valeur à J-7 reste réelle.
        def flaky(case, hist, variant, **kw):
            if variant == "reference_profile":
                raise RuntimeError("simulated")
            return REAL_E2(case, hist, variant, **kw)

        with patch.object(e2_predict, "predict_24h", side_effect=flaky):
            result = run()
        s6 = result.steps["6_forecast"]
        self.assertEqual(s6["selected_method"], NAIVE)
        self.assertEqual([a["outcome"] for a in s6["attempts"]], ["skipped", "failed", "selected"])
        self.assertIn("RuntimeError: simulated", s6["attempts"][1]["reason"])
        self.assertIn(f"{PROFILE} essayée", result.steps["8_explanation"]["text"])

    def test_both_references_fail_gives_explicit_error(self):
        with patch.object(e2_predict, "predict_24h", side_effect=RuntimeError("simulated")):
            result = run()
        self.assertEqual(result.final_status, coverage.STATUS_ERROR)
        v = result.steps["7_validation"]
        self.assertTrue(v["validator_passed"])  # un résultat d'erreur explicite reste valide
        self.assertEqual(v["n_predicted_hours"], 0)
        self.assertEqual(v["n_missing_hours_left_empty"], 24)
        self.assertTrue(v["no_zero_imputed_for_missing"])

    def test_partial_result_keeps_missing_hours_empty(self):
        # SIMULÉ : 4 horizons de la méthode préférée retirés, la suivante échoue.
        real = routing.route_forecast

        def partial(case, hist, lag=None, max_age=None):
            decision = real(case, hist, lag, max_age)
            decision.result.forecast.loc[20:, "y_pred"] = np.nan
            decision.result.forecast.loc[20:, "prediction_status"] = "unavailable"
            return decision

        with patch.object(routing, "route_forecast", side_effect=partial):
            result = run()
        self.assertEqual(result.final_status, coverage.STATUS_PARTIAL)
        v = result.steps["7_validation"]
        self.assertEqual((v["n_predicted_hours"], v["n_missing_hours_left_empty"]), (20, 4))
        self.assertFalse(result.forecast["y_pred"].iloc[20:].eq(0).any())

    def test_invalid_forecast_is_rejected_by_existing_validator(self):
        # SIMULÉ : E2 renvoie des heures décalées d'une heure -> erreur explicite de l’orchestration.
        def shifted(case, hist, variant, **kw):
            result = REAL_E2(case, hist, variant, **kw)
            result.predictions["target_timestamp"] += pd.Timedelta(hours=1)
            return result

        with patch.object(e2_predict, "predict_24h", side_effect=shifted):
            result = run()
        self.assertEqual(result.final_status, coverage.STATUS_ERROR)
        self.assertIn("invalid_output", result.final_reason)

    def test_documented_inconsistency_coverage_vs_routing_alone(self):
        # SIMULÉ : nouveau site sans mesure dans le support, résultat E3 enregistré en erreur.
        new_inv = inv("N", "S_dev_new", "reserved_dev_new")
        empty_support = history("N", stale_days=30)
        with (
            patch.object(orchestration, "_module_available", return_value=False),
            saved_archive("error"),
        ):
            result = run(new_inv, empty_support, local_budget_hours=24)
        self.assertEqual(result.final_status, coverage.STATUS_DATA_UNAVAILABLE)
        cross = result.steps["9_routing_only_cross_check"]
        self.assertFalse(cross["consistent"])
        self.assertEqual(cross["routing_alone_status"], coverage.STATUS_ERROR)
        self.assertEqual(cross["routing_alone_source"], workflow.SOURCE_SAVED)
        self.assertIn("non corrigée", cross["note"])


class InputTests(unittest.TestCase):
    def test_e4_case_must_match_counter_and_scenario(self):
        case = Case(
            case_id="c", counter_id="OTHER", site_group_id=None, origin=ORIGIN,
            scenario="known_site", protocol_id="p", snapshot_id="s",
        )  # fmt: skip
        with self.assertRaisesRegex(ValueError, "compteur"):
            workflow.run_workflow(inv(), history(), snapshot_id="s", data_label=LABEL, case=case)
        new_case = Case(
            case_id="c", counter_id="K", site_group_id=None, origin=ORIGIN,
            scenario="new_site", protocol_id="p", snapshot_id="s", local_budget_hours=24,
        )  # fmt: skip
        with self.assertRaisesRegex(ValueError, "scénario"):
            workflow.run_workflow(
                inv(), history(), snapshot_id="s", data_label=LABEL, case=new_case
            )

    def test_e4_case_is_used_as_is(self):
        case = Case(
            case_id="E4-case-1", counter_id="K", site_group_id="K", origin=ORIGIN,
            scenario="known_site", protocol_id="proto", snapshot_id="s",
        )  # fmt: skip
        result = workflow.run_workflow(
            inv(), history(), snapshot_id="s", data_label=LABEL, case=case,
            publication_lag_hours=LAG,
        )  # fmt: skip
        self.assertEqual(result.case_id, "E4-case-1")
        self.assertEqual(result.case_source, "e4_case")
        self.assertTrue(result.forecast["case_id"].eq("E4-case-1").all())

    def test_data_label_is_mandatory(self):
        with self.assertRaises(ValueError):
            workflow.run_workflow(inv(), history(), snapshot_id="s", data_label="", origin=ORIGIN)


class ReproducibilityTests(unittest.TestCase):
    def test_same_inputs_give_identical_json(self):
        a = json.dumps(run().to_dict(), sort_keys=True)
        b = json.dumps(run().to_dict(), sort_keys=True)
        self.assertEqual(a, b)
        self.assertNotIn("NaN", a)

    def test_report_labels_synthetic_data(self):
        text = workflow.render_markdown([run()], {"data_label": LABEL})
        self.assertIn("DONNÉES SYNTHÉTIQUES", text)
        self.assertNotIn("Données réelles", text)
        self.assertIn("provisoire", text)


if __name__ == "__main__":
    unittest.main()
