"""Tests de la couverture du réseau E5 (src/app/coverage.py).

DONNÉES SYNTHÉTIQUES uniquement : ces compteurs et ces taux ne décrivent pas le réseau
parisien réel. Les situations marquées « SIMULÉ » remplacent temporairement une fonction
avec ``unittest.mock.patch`` (aucun fichier d'une autre équipe n'est modifié).
"""

from __future__ import annotations

import importlib.util
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.app import coverage, orchestration

ORIGIN = pd.Timestamp("2026-08-10T00:00:00+00:00")
LAG = 24
LABEL = "synthetic:test"


def counter_history(counter_id: str, days: float, observed: bool = True) -> pd.DataFrame:
    hours = pd.date_range(
        ORIGIN - pd.Timedelta(days=days), ORIGIN + pd.Timedelta(hours=23), freq="h", tz="UTC"
    )
    values = np.arange(len(hours), dtype=float) % 50
    return pd.DataFrame(
        {
            "counter_id": counter_id,
            "timestamp": hours,
            "interval_end": hours + pd.Timedelta(hours=1),
            "count_raw": values if observed else np.nan,
            "count": values,
            "is_observed": observed,
            "is_scoreable": observed,
        }
    )


def inventory(*rows: tuple[str, str, str]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["counter_id", "site_role", "selection_status"])


# Réseau synthétique de 5 compteurs :
# GOOD  site connu, 21 jours mesurés              -> éligible
# GHOST site connu, absent de l'historique         -> inventory_only
# EMPTY site connu, lignes sans aucune mesure      -> data_unavailable
# SHORT site connu, 3 jours mesurés (< 168 h)      -> insufficient_history
# OUT   rôle "none" (exclu par E1)                 -> out_of_scope
NETWORK = inventory(
    ("GOOD", "S_train", "retained"),
    ("GHOST", "S_train", "retained"),
    ("EMPTY", "S_train", "retained"),
    ("SHORT", "S_train", "retained"),
    ("OUT", "none", "excluded"),
)
HISTORY = pd.concat(
    [
        counter_history("GOOD", 21),
        counter_history("EMPTY", 21, observed=False),
        counter_history("SHORT", 3),
    ],
    ignore_index=True,
)


def run(inv=NETWORK, hist=HISTORY, **kwargs) -> coverage.CoverageReport:
    return coverage.compute_coverage(
        inv, hist, ORIGIN, data_label=LABEL, publication_lag_hours=LAG, **kwargs
    )


def status_of(report: coverage.CoverageReport, counter_id: str) -> pd.Series:
    return report.counters.set_index("counter_id").loc[counter_id]


class CounterClassificationTests(unittest.TestCase):
    def setUp(self):
        self.report = run()

    def test_sufficient_history_and_available_method_is_supported(self):
        row = status_of(self.report, "GOOD")
        self.assertEqual(row["coverage_status"], coverage.STATUS_SUPPORTED)
        self.assertTrue(row["history_sufficient"])
        # Ordre v0.4 : HGB (écarté ici, pas de context.csv), médiane 4 semaines, J-7.
        self.assertEqual(row["eligible_methods"], "e2-weekly-profile-median;e2-weekly-naive")
        self.assertFalse(row["forecast_computed"])  # éligible ne veut pas dire calculé

    def test_counter_without_measured_history(self):
        row = status_of(self.report, "EMPTY")
        self.assertTrue(row["in_history"])
        self.assertEqual(row["n_measured_hours"], 0)
        self.assertEqual(row["coverage_status"], coverage.STATUS_DATA_UNAVAILABLE)

    def test_counter_with_insufficient_history(self):
        row = status_of(self.report, "SHORT")
        self.assertEqual(row["coverage_status"], coverage.STATUS_INSUFFICIENT)
        self.assertEqual(row["n_measured_hours"], 2 * 24)  # 3 jours - 24 h de latence
        self.assertEqual(row["required_hours"], 168)

    def test_inventoried_counter_missing_from_history(self):
        row = status_of(self.report, "GHOST")
        self.assertFalse(row["in_history"])
        self.assertEqual(row["coverage_status"], coverage.STATUS_INVENTORY_ONLY)
        self.assertEqual(row["reason"], "missing_from_history")

    def test_counter_without_scenario_is_out_of_scope(self):
        row = status_of(self.report, "OUT")
        self.assertEqual(row["coverage_status"], coverage.STATUS_OUT_OF_SCOPE)
        self.assertIn("excluded", row["reason"])

    def test_data_but_no_available_method(self):
        # SIMULÉ : aucune méthode disponible sur cette machine.
        with patch.object(
            orchestration,
            "method_availability",
            return_value=(False, "dependency_missing:simulated"),
        ):
            report = run(inventory(("GOOD", "S_train", "retained")), HISTORY)
        row = status_of(report, "GOOD")
        self.assertTrue(row["history_sufficient"])
        self.assertEqual(row["coverage_status"], coverage.STATUS_NO_METHOD)
        self.assertEqual(row["reason"], "dependency_missing")
        self.assertEqual(report.count("method_eligible"), 0)


class CoverageRateTests(unittest.TestCase):
    def test_rates_use_inventory_as_denominator(self):
        report = run()
        self.assertEqual(report.data_label, LABEL)
        expected = {
            "inventoried": (5, 1.0),
            "in_history": (3, 0.6),
            "measured_history": (2, 0.4),
            "sufficient_history": (1, 0.2),
            "method_eligible": (1, 0.2),
        }
        for name, (count, rate) in expected.items():
            self.assertEqual(report.count(name), count, name)
            self.assertAlmostEqual(report.rate(name), rate, msg=name)
        denominators = set(report.summary["denominator"].iloc[:6])
        self.assertEqual(denominators, {5})

    def test_success_is_not_measured_unless_forecasts_are_computed(self):
        report = run()
        self.assertIsNone(report.count("forecast_complete"))
        self.assertIsNone(report.rate("forecast_complete"))

    def test_computed_forecasts_count_real_successes(self):
        report = run(compute_forecasts=True)  # appel réel de la référence E2
        row = status_of(report, "GOOD")
        self.assertTrue(row["forecast_computed"])
        self.assertTrue(row["forecast_complete"])
        self.assertEqual(row["selected_method"], "e2-weekly-profile-median")
        self.assertEqual(row["coverage_status"], coverage.STATUS_FALLBACK_COMPLETE)
        self.assertEqual(report.count("forecast_complete"), 1)
        self.assertAlmostEqual(report.rate("forecast_complete"), 0.2)
        self.assertAlmostEqual(report.rate("forecast_complete_among_eligible"), 1.0)

    def test_eligible_but_forecast_fails_is_not_counted_as_success(self):
        # SIMULÉ : nouveau site, Chronos absent, aucune prévision E3 enregistrée.
        inv = inventory(("NEW", "S_dev_new", "reserved_dev_new"))
        with (
            patch.object(orchestration, "_module_available", return_value=False),
            patch.object(orchestration, "saved_forecast", side_effect=FileNotFoundError),
        ):
            report = run(inv, counter_history("NEW", 21), compute_forecasts=True)
        row = status_of(report, "NEW")
        self.assertEqual(
            row["eligible_methods"],
            "e3-chronos2-adapted-precomputed;e3-chronos2-frozen-precomputed",
        )
        self.assertEqual(report.count("method_eligible"), 1)
        self.assertEqual(report.count("method_eligible_on_demand"), 0)
        self.assertEqual(row["coverage_status"], coverage.STATUS_UNAVAILABLE)
        self.assertEqual(report.count("forecast_complete"), 0)

    def test_rejection_reasons_are_grouped(self):
        reasons = run().reasons.set_index("coverage_status")["reason_code"].to_dict()
        self.assertEqual(
            reasons,
            {
                coverage.STATUS_INVENTORY_ONLY: "missing_from_history",
                coverage.STATUS_DATA_UNAVAILABLE: "no_measured_history_before_cutoff",
                coverage.STATUS_INSUFFICIENT: "insufficient_history",
                # Codes triés par ordre alphabétique par _reason_code.
                coverage.STATUS_OUT_OF_SCOPE: "selection_status=excluded;site_role=none",
            },
        )
        self.assertEqual(run().reasons["n_counters"].sum(), 4)


class EdgeCaseTests(unittest.TestCase):
    def test_empty_network(self):
        empty_inv = pd.DataFrame(columns=["counter_id", "site_role"])
        report = run(empty_inv, pd.DataFrame(columns=HISTORY.columns))
        self.assertTrue(report.counters.empty)
        self.assertTrue(report.reasons.empty)
        self.assertEqual(report.count("inventoried"), 0)
        for name in ("inventoried", "in_history", "method_eligible", "forecast_complete"):
            self.assertIsNone(report.rate(name), name)

    def test_data_label_is_mandatory(self):
        with self.assertRaises(ValueError):
            coverage.compute_coverage(NETWORK, HISTORY, ORIGIN, data_label="")

    def test_duplicate_counter_is_rejected(self):
        with self.assertRaises(ValueError):
            run(inventory(("GOOD", "S_train", "retained"), ("GOOD", "S_train", "retained")))


def stale_history(counter_id: str, age_days: int) -> pd.DataFrame:
    """21 jours mesurés, puis plus rien pendant ``age_days`` jours avant la coupure."""
    history = counter_history(counter_id, 21 + age_days)
    last_end = ORIGIN - pd.Timedelta(hours=LAG) - pd.Timedelta(days=age_days)
    return history.loc[history["interval_end"] <= last_end].reset_index(drop=True)


class FreshnessCoverageTests(unittest.TestCase):
    def setUp(self):
        inv = inventory(
            ("FRESH", "S_train", "retained"),
            ("STALE", "S_train", "retained"),
            ("NONE", "S_train", "retained"),
        )
        hist = pd.concat(
            [counter_history("FRESH", 21), stale_history("STALE", 30)], ignore_index=True
        )
        self.inv, self.hist = inv, hist

    def test_fresh_stale_and_missing_counters(self):
        report = run(self.inv, self.hist)
        fresh, stale, none = (status_of(report, c) for c in ("FRESH", "STALE", "NONE"))
        self.assertEqual(fresh["coverage_status"], coverage.STATUS_SUPPORTED)
        self.assertTrue(fresh["history_fresh"])
        self.assertEqual(stale["coverage_status"], coverage.STATUS_STALE)
        self.assertTrue(stale["history_sufficient"])  # assez de mesures, mais anciennes
        self.assertFalse(stale["history_fresh"])
        self.assertEqual(stale["history_age_hours"], 30 * 24)
        self.assertEqual(stale["reason"], "stale_history:age=720h,max=168h")
        self.assertEqual(none["coverage_status"], coverage.STATUS_INVENTORY_ONLY)
        self.assertTrue(pd.isna(none["history_age_hours"]))  # aucune mesure : âge inconnu
        self.assertEqual(report.count("sufficient_history"), 2)
        self.assertEqual(report.count("fresh_history"), 1)
        self.assertEqual(report.count("method_eligible"), 1)
        self.assertEqual(report.max_history_age_hours, 168)

    def test_stale_counter_is_not_counted_as_success(self):
        report = run(self.inv, self.hist, compute_forecasts=True)
        self.assertEqual(status_of(report, "STALE")["coverage_status"], coverage.STATUS_STALE)
        self.assertEqual(report.count("forecast_complete"), 1)  # FRESH seulement

    def test_disabling_the_rule_restores_previous_behaviour(self):
        report = run(self.inv, self.hist, compute_forecasts=True, max_history_age_hours=None)
        self.assertEqual(
            status_of(report, "STALE")["coverage_status"], coverage.STATUS_FALLBACK_COMPLETE
        )
        self.assertEqual(report.count("forecast_complete"), 2)


class SpatialRoleTests(unittest.TestCase):
    """Les cas de couverture doivent passer la validation réelle d'E3 (aucun mock d'E3)."""

    def test_technical_case_carries_inventory_role(self):
        new = coverage.technical_case(
            "N", {"site_role": "S_dev_new"}, ORIGIN, budget=168, snapshot_id="s"
        )
        known = coverage.technical_case(
            "K", {"site_role": "S_train"}, ORIGIN, budget=168, snapshot_id="s"
        )
        self.assertEqual((new.scenario, new.spatial_role), ("new_site", "S_dev_new"))
        self.assertEqual((known.scenario, known.spatial_role), ("known_site", "S_train"))
        self.assertIsNone(known.local_budget_hours)  # site connu : inchangé
        self.assertIsNone(
            coverage.technical_case("X", {"site_role": "none"}, ORIGIN, budget=1, snapshot_id="s")
        )

    def test_real_e3_validation_accepts_coverage_case(self):
        import dataclasses
        import importlib.util

        from src.models.new import predict as e3_predict

        if importlib.util.find_spec("chronos") is not None:
            self.skipTest("Chronos installé : le test chargerait le vrai modèle")
        case = coverage.technical_case(
            "N", {"site_role": "S_test_new"}, ORIGIN, budget=168, snapshot_id="s"
        )
        history = counter_history("N", 21)
        # Témoin : sans rôle, la vraie validation E3 refuse le cas (le défaut corrigé).
        with self.assertRaisesRegex(ValueError, "spatial_role"):
            e3_predict.predict_24h(dataclasses.replace(case, spatial_role=None), history)
        # Avec le rôle de l'inventaire, la validation passe ; seul Chronos manque ici.
        with self.assertRaisesRegex(RuntimeError, "Chronos"):
            e3_predict.predict_24h(case, history, publication_lag_hours=LAG)

    def test_coverage_reaches_real_e3_beyond_role_validation(self):
        # Seule la détection du paquet (fonction E5) est forcée : E3 est appelé pour de vrai.
        inv = inventory(("N", "S_dev_new", "reserved_dev_new"))
        with patch.object(orchestration, "_module_available", return_value=True):
            report = run(inv, counter_history("N", 21), compute_forecasts=True)
        row = status_of(report, "N")
        reason = row["reason"] or ""
        # Le rôle spatial n'est jamais la cause du refus : la validation E3 est franchie.
        self.assertNotIn("spatial_role", reason)
        if importlib.util.find_spec("chronos") is None:
            # Sans le groupe dl, seul le paquet Chronos manque.
            self.assertIn("Chronos", reason)
            self.assertEqual(row["coverage_status"], coverage.STATUS_ERROR)
        else:
            # Avec le groupe dl (dépendance de dev), Chronos-2 adapté v2 (premier de la
            # chaîne) calcule réellement 24 heures.
            self.assertTrue(row["forecast_complete"])
            self.assertEqual(row["selected_method"], "e3-chronos2-adapted")
            self.assertEqual(row["method_run_id"], "e3-chronos-2-adapted-v2")

    def test_known_site_cases_are_unaffected(self):
        report = run(inventory(("GOOD", "S_train", "retained")), HISTORY, compute_forecasts=True)
        row = status_of(report, "GOOD")
        self.assertEqual(row["coverage_status"], coverage.STATUS_FALLBACK_COMPLETE)
        self.assertEqual(row["selected_method"], "e2-weekly-profile-median")


if __name__ == "__main__":
    unittest.main()
