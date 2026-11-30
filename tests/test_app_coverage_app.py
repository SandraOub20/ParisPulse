"""Tests de la vue « Couverture du réseau » (src/app/coverage_app.py)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.app import coverage_app

ORIGIN = "2026-06-30T22:00:00+00:00"


def details() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "case_id": ["k", "n24", "n168", "x"],
            "counter_id": ["K", "N", "N", "X"],
            "origin": ORIGIN,
            "local_budget_hours": [None, 24, 168, None],
            "scenario": ["known_site", "new_site", "new_site", None],
            "coverage_status": ["complete", "data_unavailable", "complete", "out_of_scope"],
            "selected_method": ["e2-hgb", None, "e3-chronos2-adapted", None],
            "eligible_methods": ["e2-hgb", None, "e3-chronos2-adapted", None],
            "n_eligible_methods": [1, 0, 1, 0],
            "n_measured_hours": [500, 0, 168, 0],
            "history_age_hours": [0, None, 0, None],
            "reason": [None, "no_measured_history_before_local_support", None, "site_role=none"],
        }
    )


class ViewTests(unittest.TestCase):
    def test_one_row_per_counter_with_the_chosen_budget(self):
        rows = coverage_app.view(details(), ORIGIN, 168)
        self.assertEqual(sorted(rows["counter_id"]), ["K", "N", "X"])
        self.assertEqual(rows.set_index("counter_id").loc["N", "case_id"], "n168")
        rows = coverage_app.view(details(), ORIGIN, 24)
        self.assertEqual(
            rows.set_index("counter_id").loc["N", "coverage_status"], "data_unavailable"
        )

    def test_status_counts_are_labelled(self):
        counts = coverage_app.status_counts(coverage_app.view(details(), ORIGIN, 168))
        self.assertEqual(int(counts["n"].sum()), 3)
        self.assertIn("Prévision complète", set(counts["statut"]))
        self.assertIn("Hors périmètre", set(counts["scénario"]))


class AppRenderTests(unittest.TestCase):
    def test_page_renders_a_saved_run_without_exception(self):
        from streamlit.testing.v1 import AppTest

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "E5-couverture-test"
            folder.mkdir()
            details().to_csv(folder / "coverage_details.csv", index=False)
            pd.DataFrame(
                {
                    "origin": ORIGIN,
                    "view_budget_hours": 168,
                    "scope": "in_scope",
                    "indicator": ["inventoried", "forecast_complete"],
                    "numerator": [3, 2],
                    "denominator": [3, 3],
                    "rate": [1.0, 2 / 3],
                }
            ).to_csv(folder / "coverage_summary.csv", index=False)
            pd.DataFrame(columns=["origin"]).to_csv(folder / "coverage_reasons.csv", index=False)
            (folder / "coverage_manifest.json").write_text(
                json.dumps({"snapshot_id": "absent", "routing_version": "e5-routing-v0.4"}),
                encoding="utf-8",
            )
            script = f"""
from pathlib import Path
from src.app import coverage_app
coverage_app.RESULTS = Path(r"{tmp}")
coverage_app.main()
"""
            app = AppTest.from_string(script, default_timeout=60).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "Couverture du réseau")
        # Budget par défaut = le plus grand (168 h) ; X est hors périmètre.
        self.assertEqual([m.value for m in app.metric][:3], ["2", "2", "2"])


if __name__ == "__main__":
    unittest.main()
