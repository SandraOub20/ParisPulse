"""Intégration E5 sur données réelles : l'orchestration réseau et l'interface s'accordent.

Pour un même cas, ``orchestration.request_forecast`` (couche réseau et lots, E5 passage à
l'échelle) doit produire exactement la prévision que l'interface obtient avec
``src/app/service.py`` (Sandra, Emmanuelle). Aucun fichier d'une autre personne n'est
modifié ni simulé ici : les deux chemins sont appelés tels quels.

Ces tests demandent l'instantané E1 extrait à la racine du dépôt
(``livraison/hist-20261117.zip``, comme ``./run.sh demo``) ; ils sont sautés sinon.
"""

from __future__ import annotations

import importlib.util
import unittest
from datetime import date

import pandas as pd

from src.app import orchestration, routing, v1_service
from src.common.config import data_path

SNAPSHOT_ID = "hist-20261117"
SNAPSHOT = data_path("processed") / SNAPSHOT_ID
HAS_SNAPSHOT = (SNAPSHOT / "counts.csv").is_file() and (SNAPSHOT / "context.csv").is_file()


def _y(frame: pd.DataFrame) -> pd.Series:
    return pd.to_numeric(frame["y_pred"]).reset_index(drop=True)


@unittest.skipUnless(HAS_SNAPSHOT, "instantané E1 non extrait (./run.sh demo)")
class KnownSiteIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.app import service

        cls.service = service
        inventory = v1_service.load_inventory(SNAPSHOT)
        known = inventory.loc[inventory.apply(service.counter_role, axis=1).eq("S_train")]
        cls.counter = known.iloc[0]
        cls.history = v1_service.load_counter_history(SNAPSHOT, str(cls.counter["counter_id"]))
        last = pd.Timestamp(cls.history["timestamp"].max()).date()
        day = service.default_known_day(date(2026, 1, 1), last)
        cls.case = service.technical_case(cls.counter, day, SNAPSHOT_ID)
        cls.lag = orchestration.publication_lag()

    def test_hgb_matches_interface(self):
        ours = orchestration.request_forecast(self.case, "e2-hgb", self.history)
        theirs = self.service.calculate_hgb(self.case, self.history, self.lag)
        self.assertIn(ours.status, ("ok", "fallback"))
        self.assertTrue(ours.is_complete)
        pd.testing.assert_series_equal(_y(ours.forecast), _y(theirs.forecast))
        self.assertEqual(
            ours.forecast["method_used"].tolist(), theirs.forecast["method_used"].tolist()
        )

    def test_mlp_a_matches_interface(self):
        ours = orchestration.request_forecast(self.case, "e2-mlp-a", self.history)
        theirs = self.service.calculate_mlp(self.case, self.history, "mlp_a", self.lag)
        pd.testing.assert_series_equal(_y(ours.forecast), _y(theirs.forecast))
        self.assertEqual(
            ours.forecast["method_run_id"].iloc[0], theirs.forecast["method_run_id"].iloc[0]
        )

    def test_routing_selects_hgb_for_a_known_site(self):
        decision = routing.route_forecast(self.case, self.history)
        self.assertEqual(decision.steps[0].method, "e2-hgb")
        self.assertNotEqual(decision.steps[0].outcome, routing.OUTCOME_SKIPPED)
        self.assertTrue(decision.result.is_complete)


@unittest.skipUnless(HAS_SNAPSHOT, "instantané E1 non extrait (./run.sh demo)")
class FreshnessIntegrationTests(unittest.TestCase):
    """Cas signalé dans le rapport E5 (§8) : compteur sans mesure depuis le 5 juillet."""

    def test_stopped_counter_is_refused_with_explicit_reason(self):
        from src.app import service

        inventory = v1_service.load_inventory(SNAPSHOT)
        counter = inventory.loc[inventory["counter_id"].eq("100036718-104036718")].iloc[0]
        history = v1_service.load_counter_history(SNAPSHOT, str(counter["counter_id"]))
        case = service.technical_case(counter, date(2026, 8, 31), SNAPSHOT_ID)

        decision = routing.route_forecast(case, history)

        self.assertEqual(decision.status, "unavailable")
        self.assertIsNone(decision.selected_method)
        for step in decision.steps:
            self.assertEqual(step.outcome, routing.OUTCOME_SKIPPED)
            self.assertTrue(step.reason.startswith(routing.REASON_STALE_HISTORY))
        self.assertTrue(decision.result.forecast["y_pred"].isna().all())


@unittest.skipUnless(HAS_SNAPSHOT, "instantané E1 non extrait (./run.sh demo)")
class NewSiteIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.app import service

        cls.service = service
        paths = tuple(sorted(data_path("predictions").glob("*/*.pred.csv")))
        cls.catalog = service.archived_forecasts(paths, SNAPSHOT_ID)
        both = cls.catalog.groupby("case_id")["method_run_id"].agg(set)
        wanted = {"e3-chronos-2-frozen-v1", "e3-chronos-2-adapted-v2"}
        shared = both[both.apply(lambda ids: wanted <= ids)]
        if shared.empty:
            raise unittest.SkipTest("aucun cas archivé avec les deux méthodes E3")
        case_id = shared.index[0]
        row = cls.catalog.loc[cls.catalog["case_id"].eq(case_id)].iloc[0]
        inventory = v1_service.load_inventory(SNAPSHOT)
        counter = inventory.loc[inventory["counter_id"].eq(row["counter_id"])].iloc[0]
        cases = service.archived_cases(cls.catalog, counter, pd.DataFrame())
        cls.case = next(case for case in cases if case.case_id == case_id)
        cls.history = v1_service.load_counter_history(SNAPSHOT, str(row["counter_id"]))

    def test_archived_adaptation_matches_interface(self):
        ours = orchestration.request_forecast(
            self.case, "e3-chronos2-adapted-precomputed", self.history
        )
        frozen, adapted = self.service.open_adaptation_archives(self.case, self.catalog)
        self.assertEqual(ours.method_run_id, "e3-chronos-2-adapted-v2")
        pd.testing.assert_series_equal(_y(ours.forecast), _y(adapted.forecast))
        ours_frozen = orchestration.request_forecast(
            self.case, "e3-chronos2-frozen-precomputed", self.history
        )
        pd.testing.assert_series_equal(_y(ours_frozen.forecast), _y(frozen.forecast))

    @unittest.skipUnless(importlib.util.find_spec("chronos"), "groupe dl non installé")
    def test_live_chronos_matches_interface(self):
        lag = orchestration.publication_lag()
        ours = orchestration.request_forecast(self.case, "e3-chronos2-frozen", self.history)
        theirs = self.service.calculate_chronos(self.case, self.history, lag)
        self.assertEqual(ours.status, "ok")
        pd.testing.assert_series_equal(_y(ours.forecast), _y(theirs.forecast), atol=1e-6)


if __name__ == "__main__":
    unittest.main()
