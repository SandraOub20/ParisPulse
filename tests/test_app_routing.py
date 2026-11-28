"""Tests du routage E5 (src/app/routing.py), sur données synthétiques uniquement.

Les scénarios marqués « SIMULÉ » remplacent temporairement une fonction d'une autre
équipe avec ``unittest.mock.patch`` (aucun fichier modifié) pour reproduire une situation
qui n'existe pas encore ou pas sur cette machine : Chronos installé, échec d'un modèle,
résultat partiel, prévision E3 enregistrée.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.app import orchestration, routing
from src.models.known import predict as e2_predict
from src.models.schemas import FORECAST_COLUMNS, Case, ForecastResult, target_timestamps

ORIGIN = pd.Timestamp("2026-08-10T00:00:00+00:00")
COUNTER = "SENS-A"
REAL_E2_PREDICT = e2_predict.predict_24h


def make_case(scenario: str = "known_site", budget: int | None = 168) -> Case:
    return Case(
        case_id=f"case-{scenario}",
        counter_id=COUNTER,
        site_group_id="SITE-A",
        origin=ORIGIN,
        scenario=scenario,
        protocol_id="proto-test",
        snapshot_id="hist-test",
        local_budget_hours=budget if scenario == "new_site" else None,
    )


def make_history(days: float = 21) -> pd.DataFrame:
    """``days`` jours de passé + 24 h de futur aberrant ; valeur = indice de l'heure."""
    hours = pd.date_range(
        ORIGIN - pd.Timedelta(days=days), ORIGIN + pd.Timedelta(hours=23), freq="h", tz="UTC"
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
    history.loc[history["timestamp"] >= ORIGIN, ["count_raw", "count"]] = 1e9
    return history


def fake_result(case: Case, n_predicted: int = 24, method: str = "fake") -> ForecastResult:
    """Résultat SIMULÉ : ``n_predicted`` horizons prévus, les autres sans prévision."""
    predictions = target_timestamps(case.origin)
    ok = predictions["horizon"] <= n_predicted
    predictions = predictions.assign(
        y_pred=np.where(ok, 7.0, np.nan),
        method_used=np.where(ok, method, None),
        prediction_status=np.where(ok, "ok", "unavailable"),
        status_reason=np.where(ok, None, "simulated_gap"),
    )
    status = "ok" if n_predicted == 24 else "unavailable"
    return ForecastResult(
        case=case,
        method_run_id=method,
        model_run_id=None,
        variant="x",
        predictions=predictions,
        status=status,
    )


def precomputed_frame(case: Case, method_run_id: str = "e3-chronos-2-frozen-v1") -> pd.DataFrame:
    """Prévision E3 enregistrée SIMULÉE, au format forecasts.csv."""
    return (
        target_timestamps(case.origin)
        .assign(
            case_id=case.case_id,
            method_run_id=method_run_id,
            model_run_id="amazon-chronos-2",
            counter_id=COUNTER,
            origin=case.origin,
            scenario=case.scenario,
            y_pred=5.0,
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


def saved_only(*run_ids: str):
    """SIMULÉ : archives E3 contenant seulement les ``method_run_id`` donnés."""

    def fake(case, method_run_id, root=None):
        if method_run_id in run_ids:
            return precomputed_frame(case, method_run_id)
        raise FileNotFoundError(method_run_id)

    return patch.object(orchestration, "saved_forecast", side_effect=fake)


HGB = "e2-hgb"


class HistoryProfileTests(unittest.TestCase):
    def test_counts_only_published_measures_before_cutoff(self):
        history = make_history(days=10)
        history.loc[history.index[:5], "is_observed"] = False  # estimations E1
        profile = routing.history_profile(make_case(), history, publication_lag_hours=24)
        self.assertEqual(profile.information_cutoff, ORIGIN - pd.Timedelta(hours=24))
        # 10 jours avant l'origine, moins 24 h de latence, moins 5 heures estimées.
        self.assertEqual(profile.n_measured_hours, 9 * 24 - 5)
        self.assertLess(profile.last_measured, ORIGIN)

    def test_new_site_counts_only_the_local_support(self):
        case = make_case("new_site", budget=72)
        profile = routing.history_profile(case, make_history(days=21), publication_lag_hours=24)
        self.assertEqual(profile.n_measured_hours, 72)
        self.assertEqual(profile.window_start, ORIGIN - pd.Timedelta(hours=24 + 72))


PROFILE, NAIVE = "e2-weekly-profile-median", "e2-weekly-naive"


def availability_without(*names: str):
    """SIMULÉ : rend indisponibles les méthodes nommées (fonction E5 de l’orchestration)."""
    real = orchestration.method_availability

    def fake(info):
        if info.name in names:
            return False, "dependency_missing:simulated"
        return real(info)

    return patch.object(orchestration, "method_availability", side_effect=fake)


class RoutingV04Tests(unittest.TestCase):
    """v0.4 : HGB d'E2 d'abord, puis médiane 4 semaines avant valeur à J-7 (provisoire)."""

    def test_version_order_and_provisional_status(self):
        self.assertEqual(routing.ROUTING_VERSION, "e5-routing-v0.4")
        self.assertEqual(routing.ROUTING_STATUS, "provisional_not_validated_by_E4")
        self.assertEqual(routing.ROUTES["known_site"], (HGB, PROFILE, NAIVE))
        self.assertIn("HGB", routing.ROUTING_EVIDENCE["known_site_default"])
        evidence = routing.ROUTING_EVIDENCE["known_site_reference_order"]
        self.assertIn("E5-SELECT-001", evidence)
        self.assertIn("provisoire", evidence)
        self.assertIn("provisoire", routing.JUSTIFICATIONS[PROFILE])

    def test_new_site_routing_prefers_live_then_archived_adaptation(self):
        self.assertEqual(
            routing.ROUTES["new_site"],
            (
                "e3-chronos2-adapted",
                "e3-chronos2-frozen",
                "e3-chronos2-adapted-precomputed",
                "e3-chronos2-frozen-precomputed",
            ),
        )
        for name in routing.ROUTES["new_site"] + routing.ROUTES["known_site"]:
            self.assertIn(name, routing.JUSTIFICATIONS)
            self.assertIsNotNone(orchestration.get_method_info(name))

    def test_preferred_profile_median_runs_for_real(self):
        decision = routing.route_forecast(make_case(), make_history())
        self.assertEqual(decision.selected_method, PROFILE)
        self.assertEqual(decision.result.methods_used, ("weekly_profile_median",))
        self.assertEqual(decision.status, "ok")
        self.assertTrue(decision.result.is_complete)
        # Aucune méthode suivante n'est appelée quand la préférée réussit.
        self.assertEqual([s.method for s in decision.steps], [HGB, PROFILE])

    def test_falls_back_to_naive_when_profile_is_unavailable(self):
        with availability_without(PROFILE):
            decision = routing.route_forecast(make_case(), make_history())
        self.assertEqual(decision.selected_method, NAIVE)
        self.assertTrue(decision.result.is_complete)
        reasons = {s.method: (s.outcome, s.reason) for s in decision.steps}
        self.assertEqual(
            reasons[PROFILE], (routing.OUTCOME_SKIPPED, "dependency_missing:simulated")
        )
        self.assertIn(f"{PROFILE} écartée", decision.explanation)

    def test_both_references_unavailable(self):
        with (
            availability_without(PROFILE, NAIVE),
            patch.object(e2_predict, "predict_24h", side_effect=AssertionError("non")) as e2,
        ):
            decision = routing.route_forecast(make_case(), make_history())
        e2.assert_not_called()
        self.assertIsNone(decision.selected_method)
        self.assertEqual(decision.status, "unavailable")
        self.assertTrue(decision.reason.startswith(routing.REASON_NO_ELIGIBLE))
        self.assertTrue(decision.result.forecast["y_pred"].isna().all())

    def test_both_references_fail_gives_explicit_error(self):
        # SIMULÉ : les deux variantes E2 lèvent une exception.
        with patch.object(e2_predict, "predict_24h", side_effect=RuntimeError("simulated")):
            decision = routing.route_forecast(make_case(), make_history())
        self.assertEqual(decision.status, "error")
        self.assertTrue(decision.reason.startswith(routing.REASON_NO_COMPLETE))
        outcomes = [(s.method, s.outcome) for s in decision.steps]
        self.assertEqual(
            outcomes[1:], [(PROFILE, routing.OUTCOME_FAILED), (NAIVE, routing.OUTCOME_FAILED)]
        )
        self.assertTrue(decision.result.forecast["y_pred"].isna().all())


class KnownSiteRoutingTests(unittest.TestCase):
    def test_selects_e2_reference_and_explains_why_hgb_is_skipped(self):
        # Données synthétiques : pas de context.csv pour l'instantané, le HGB est écarté.
        decision = routing.route_forecast(make_case(), make_history())

        self.assertEqual(decision.selected_method, PROFILE)
        self.assertEqual(decision.preferred_method, HGB)
        self.assertTrue(decision.is_fallback)
        self.assertEqual(decision.status, "ok")
        self.assertTrue(decision.result.is_complete)
        self.assertEqual(decision.routing_version, routing.ROUTING_VERSION)
        outcomes = [(s.method, s.outcome) for s in decision.steps]
        self.assertEqual(
            outcomes,
            [(HGB, routing.OUTCOME_SKIPPED), (PROFILE, routing.OUTCOME_SELECTED)],
        )
        self.assertEqual(
            decision.steps[0].reason, f"{orchestration.REASON_INPUT_MISSING}:context.csv:hist-test"
        )
        self.assertIn(f"{HGB} écartée", decision.explanation)
        self.assertIn(f"{PROFILE} retenue", decision.explanation)

    def test_insufficient_history_skips_every_method_without_calling_them(self):
        with patch.object(e2_predict, "predict_24h", side_effect=AssertionError("non")) as e2:
            decision = routing.route_forecast(make_case(), make_history(days=3))
        e2.assert_not_called()
        self.assertIsNone(decision.selected_method)
        self.assertEqual(decision.status, "unavailable")
        self.assertTrue(decision.reason.startswith(routing.REASON_NO_ELIGIBLE))
        self.assertIn(routing.REASON_INSUFFICIENT_HISTORY, decision.reason)
        self.assertTrue(decision.result.forecast["y_pred"].isna().all())
        self.assertFalse((decision.result.forecast["y_pred"] == 0).any())

    def test_falls_back_to_naive_when_profile_median_fails(self):
        # SIMULÉ : la variante "reference_profile" d'E2 échoue, "reference" reste réelle.
        def flaky(case, history, variant, **kwargs):
            if variant == "reference_profile":
                raise RuntimeError("simulated failure")
            return REAL_E2_PREDICT(case, history, variant, **kwargs)

        with patch.object(e2_predict, "predict_24h", side_effect=flaky):
            decision = routing.route_forecast(make_case(), make_history())

        self.assertEqual(decision.selected_method, NAIVE)
        self.assertTrue(decision.result.is_complete)
        failed = decision.steps[1]
        self.assertEqual((failed.method, failed.outcome), (PROFILE, "failed"))
        self.assertIn("RuntimeError: simulated failure", failed.reason)

    def test_partial_result_is_returned_without_filling_missing_hours(self):
        # SIMULÉ : la méthode préférée ne couvre que 20 horizons, la suivante échoue.
        def partial(case, history, variant, **kwargs):
            if variant == "reference_profile":
                return fake_result(case, n_predicted=20)
            raise RuntimeError("simulated failure")

        with patch.object(e2_predict, "predict_24h", side_effect=partial):
            decision = routing.route_forecast(make_case(), make_history())

        self.assertEqual(decision.selected_method, PROFILE)
        self.assertEqual(decision.status, "unavailable")
        self.assertTrue(decision.reason.startswith(routing.REASON_NO_COMPLETE))
        self.assertEqual(decision.result.n_predicted, 20)
        missing = decision.result.forecast["y_pred"].iloc[20:]
        self.assertTrue(missing.isna().all())

    def test_plan_route_reports_eligibility_without_computing(self):
        with patch.object(e2_predict, "predict_24h", side_effect=AssertionError("non")) as e2:
            plan = routing.plan_route(make_case(), make_history())
        e2.assert_not_called()
        self.assertEqual(plan["method"].tolist(), list(routing.ROUTES["known_site"]))
        self.assertEqual(plan["eligible"].tolist(), [False, True, True])


class NewSiteRoutingTests(unittest.TestCase):
    def test_no_chronos_and_no_saved_result_is_unavailable(self):
        with (
            patch.object(orchestration, "_module_available", return_value=False),
            saved_only(),
        ):
            decision = routing.route_forecast(make_case("new_site"), make_history())

        self.assertEqual(decision.status, "unavailable")
        reasons = {s.method: s.reason for s in decision.steps}
        self.assertEqual(reasons["e3-chronos2-adapted"], "dependency_missing:chronos")
        self.assertEqual(reasons["e3-chronos2-frozen"], "dependency_missing:chronos")
        for saved in ("e3-chronos2-adapted-precomputed", "e3-chronos2-frozen-precomputed"):
            self.assertIn(orchestration.REASON_NO_PRECOMPUTED, reasons[saved])
        self.assertTrue(decision.result.forecast["y_pred"].isna().all())

    def test_uses_saved_e3_result_when_chronos_is_not_installed(self):
        case = make_case("new_site")
        # SIMULÉ : une prévision E3 enregistrée existe pour ce cas.
        with (
            patch.object(orchestration, "_module_available", return_value=False),
            saved_only("e3-chronos-2-frozen-v1"),
        ):
            decision = routing.route_forecast(case, make_history())

        self.assertEqual(decision.selected_method, "e3-chronos2-frozen-precomputed")
        self.assertEqual(decision.result.method_run_id, "e3-chronos-2-frozen-v1")
        self.assertTrue(decision.is_fallback)
        self.assertEqual(decision.status, "ok")
        self.assertIn("e3-chronos2-frozen écartée", decision.explanation)

    def test_live_chronos_is_preferred_when_available_and_support_exists(self):
        # SIMULÉ : Chronos installé ; la fonction E3 est remplacée par un résultat valide.
        with (
            patch.object(orchestration, "_module_available", return_value=True),
            patch(
                "src.models.new.predict.predict_24h", side_effect=lambda c, *a, **k: fake_result(c)
            ),
        ):
            decision = routing.route_forecast(make_case("new_site"), make_history())

        # Chronos-2 adapté (retenu par E3) passe avant la version gelée.
        self.assertEqual(decision.selected_method, "e3-chronos2-adapted")
        self.assertEqual(decision.status, "ok")

    def test_saved_adaptation_is_read_by_method_not_by_file_order(self):
        # SIMULÉ : les deux méthodes E3 sont archivées pour le même cas.
        case = make_case("new_site")
        with (
            patch.object(orchestration, "_module_available", return_value=False),
            saved_only("e3-chronos-2-frozen-v1", "e3-chronos-2-adapted-v2"),
        ):
            decision = routing.route_forecast(case, make_history())
        self.assertEqual(decision.selected_method, "e3-chronos2-adapted-precomputed")
        self.assertEqual(decision.result.method_run_id, "e3-chronos-2-adapted-v2")

    def test_empty_local_support_skips_live_method_without_calling_it(self):
        history = make_history()
        history.loc[history["timestamp"] >= ORIGIN - pd.Timedelta(days=8), "is_observed"] = False
        with (
            patch.object(orchestration, "_module_available", return_value=True),
            patch("src.models.new.predict.predict_24h", side_effect=AssertionError("non")) as e3,
            saved_only(),
        ):
            decision = routing.route_forecast(make_case("new_site"), history)

        e3.assert_not_called()
        reasons = {s.method: s.reason for s in decision.steps}
        self.assertTrue(
            reasons["e3-chronos2-frozen"].startswith(routing.REASON_INSUFFICIENT_HISTORY)
        )
        self.assertEqual(decision.status, "unavailable")

    def test_missing_local_budget_is_explicit(self):
        with (
            patch.object(orchestration, "_module_available", return_value=True),
            saved_only(),
        ):
            decision = routing.route_forecast(make_case("new_site", budget=None), make_history())

        reasons = {s.method: s.reason for s in decision.steps}
        self.assertEqual(reasons["e3-chronos2-frozen"], routing.REASON_LOCAL_BUDGET_MISSING)
        self.assertEqual(decision.status, "unavailable")


def history_ending(age_hours: float) -> pd.DataFrame:
    """21 jours mesurés dont la dernière mesure se termine ``age_hours`` avant la coupure."""
    history = make_history(21 + age_hours / 24 + 1)
    cutoff = ORIGIN - pd.Timedelta(hours=24)
    last_end = cutoff - pd.Timedelta(hours=age_hours)
    return history.loc[history["interval_end"] <= last_end].reset_index(drop=True)


class FreshnessTests(unittest.TestCase):
    """Contrôle de fraîcheur : seuil E5 provisoire (routing.MAX_HISTORY_AGE_HOURS)."""

    def test_threshold_is_declared_provisional(self):
        self.assertEqual(routing.MAX_HISTORY_AGE_HOURS, 168)
        self.assertEqual(routing.FRESHNESS_STATUS, "provisional_not_validated")

    def test_age_is_measured_from_cutoff(self):
        profile = routing.history_profile(make_case(), make_history(), 24)
        self.assertEqual(profile.age_hours, 0.0)
        self.assertFalse(profile.is_stale())
        profile = routing.history_profile(make_case(), history_ending(200), 24)
        self.assertEqual(profile.age_hours, 200.0)
        self.assertTrue(profile.is_stale())

    def test_fresh_history_is_eligible(self):
        decision = routing.route_forecast(make_case(), history_ending(10), 24)
        self.assertEqual(decision.selected_method, PROFILE)
        self.assertIn("Dernière mesure publiée 10 h", decision.explanation)

    def test_stale_history_skips_live_methods_without_calling_them(self):
        with patch.object(e2_predict, "predict_24h", side_effect=AssertionError("non")) as e2:
            decision = routing.route_forecast(make_case(), history_ending(24 * 30), 24)
        e2.assert_not_called()
        self.assertIsNone(decision.selected_method)
        self.assertEqual(decision.status, "unavailable")
        reasons = {s.method: s.reason for s in decision.steps}
        for method in (PROFILE, NAIVE):
            self.assertEqual(reasons[method], "stale_history:age=720h,max=168h")
        self.assertTrue(decision.result.forecast["y_pred"].isna().all())

    def test_boundary_is_inclusive(self):
        at_limit = routing.plan_route(make_case(), history_ending(168), 24).set_index("method")
        over = routing.plan_route(make_case(), history_ending(169), 24).set_index("method")
        for method in (PROFILE, NAIVE):
            self.assertTrue(at_limit.loc[method, "eligible"])
            self.assertFalse(over.loc[method, "eligible"])

    def test_threshold_is_configurable_and_can_be_disabled(self):
        stale = history_ending(24 * 30)
        disabled = routing.route_forecast(make_case(), stale, 24, max_history_age_hours=None)
        self.assertEqual(disabled.selected_method, PROFILE)  # contrôle désactivé
        loose = routing.plan_route(make_case(), stale, 24, max_history_age_hours=1000)
        self.assertTrue(loose.set_index("method").loc[PROFILE, "eligible"])

    def test_missing_history_is_insufficient_not_stale(self):
        empty = make_history().iloc[0:0]
        profile = routing.history_profile(make_case(), empty, 24)
        self.assertIsNone(profile.age_hours)
        self.assertFalse(profile.is_stale())
        plan = routing.plan_route(make_case(), empty, 24).set_index("method")
        for method in (PROFILE, NAIVE):
            self.assertTrue(plan.loc[method, "reason"].startswith("insufficient_history"))

    def test_short_history_blocks_both_references(self):
        plan = routing.plan_route(make_case(), make_history(days=3), 24).set_index("method")
        for method in (PROFILE, NAIVE):
            self.assertFalse(plan.loc[method, "eligible"])
            self.assertIn("required=168h", plan.loc[method, "reason"])


if __name__ == "__main__":
    unittest.main()
