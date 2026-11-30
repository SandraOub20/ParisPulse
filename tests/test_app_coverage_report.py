"""Tests de la commande de couverture reproductible (src/app/coverage_report.py).

INSTANTANÉ SYNTHÉTIQUE écrit dans un dossier temporaire : il vérifie le format et les
règles, il ne décrit pas le réseau réel. Les résultats réels sont dans
reports/experiments/E5-couverture.md.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.app import coverage, coverage_report, orchestration, routing

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "2026-08-10T00:00:00+00:00"
CUTOFF = pd.Timestamp(ORIGIN) - pd.Timedelta(hours=24)


def counts(counter_id: str, days: int, stale_days: int = 0) -> pd.DataFrame:
    end = CUTOFF - pd.Timedelta(days=stale_days)
    hours = pd.date_range(end - pd.Timedelta(days=days), end, freq="h", tz="UTC", inclusive="left")
    values = (np.arange(len(hours)) % 40).astype(float)
    return pd.DataFrame(
        {
            "counter_id": counter_id,
            "timestamp": hours.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "interval_end": (hours + pd.Timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S+00:00"),
            "count_raw": values,
            "count": values,
            "is_observed": True,
            "is_scoreable": True,
        }
    )


# K1 site connu récent ; K2 site connu arrêté 30 jours ; N1 nouveau site ;
# G site connu absent de counts.csv ; X exclu par E1 (rôle "none").
ROLES = {
    "K1": ("S_train", "retained"),
    "K2": ("S_train", "retained"),
    "N1": ("S_dev_new", "reserved_dev_new"),
    "G": ("S_train", "retained"),
    "X": ("none", "excluded"),
}


def write_snapshot(folder: Path) -> None:
    ids = list(ROLES)
    pd.DataFrame(
        {
            "counter_id": ids,
            "site_group_id": ids,
            "counter_name": ids,
            "site_name": ids,
            "direction": "A",
            "latitude": 48.85,
            "longitude": 2.35,
        }
    ).to_csv(folder / "counters.csv", index=False)
    pd.DataFrame(
        {
            "counter_id": ids,
            "period_role": "selection",
            "site_role": [ROLES[c][0] for c in ids],
            "selection_status": [ROLES[c][1] for c in ids],
            "status_reason": "",
            "n_observed": 0,
        }
    ).to_csv(folder / "inventory_quality.csv", index=False)
    pd.concat(
        [counts("K1", 21), counts("K2", 21, stale_days=30), counts("N1", 21), counts("X", 21)],
        ignore_index=True,
    ).to_csv(folder / "counts.csv", index=False)


class CoverageCommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.snap = self.base / "snap"
        self.snap.mkdir()
        write_snapshot(self.snap)

    def tearDown(self):
        self.tmp.cleanup()

    def run_command(self, out: str, *extra: str) -> Path:
        out_dir = self.base / out
        argv = [
            "--snapshot-dir", str(self.snap),
            "--snapshot-id", "syn",
            "--data-label", "synthetic:test",
            "--origins", ORIGIN,
            "--budgets", "24", "168",
            "--publication-lag-hours", "24",
            "--out-dir", str(out_dir),
            "--report-md", str(out_dir / "report.md"),
            *extra,
        ]  # fmt: skip
        # Chronos non installé de façon déterministe (détection E5 uniquement).
        with patch.object(orchestration, "_module_available", return_value=False):
            self.assertEqual(coverage_report.main(argv), 0)
        return out_dir

    def test_contract_file_matches_template_exactly(self):
        out = self.run_command("a")
        template = (ROOT / "doc/templates/coverage.csv").read_text(encoding="utf-8")
        header = (out / "coverage.csv").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(header, template.splitlines()[0])
        self.assertEqual(header.split(","), coverage.CONTRACT_COLUMNS)

    def test_every_counter_appears_and_budgets_only_split_new_sites(self):
        rows = pd.read_csv(self.run_command("a") / "coverage.csv", dtype=str, keep_default_na=False)
        per_counter = rows.groupby("counter_id").size().to_dict()
        self.assertEqual(per_counter, {"G": 1, "K1": 1, "K2": 1, "X": 1, "N1": 2})
        new = rows.loc[rows["counter_id"] == "N1"]
        self.assertEqual(sorted(new["local_budget_hours"]), ["168", "24"])
        self.assertTrue(all(c.endswith(("_b24", "_b168")) for c in new["case_id"]))
        self.assertEqual(rows["case_id"].nunique(), len(rows))
        known = rows.loc[rows["counter_id"] == "K1"].iloc[0]
        self.assertEqual(known["local_budget_hours"], "")

    def test_statuses_and_reasons_are_explicit(self):
        rows = pd.read_csv(self.run_command("a") / "coverage.csv", keep_default_na=False)
        rows = rows.set_index("case_id")
        by_counter = rows.groupby("counter_id")["coverage_status"].first().to_dict()
        self.assertEqual(by_counter["K1"], "fallback_complete")
        self.assertEqual(by_counter["K2"], "stale_history")
        self.assertEqual(by_counter["G"], "inventory_only")
        self.assertEqual(by_counter["X"], "out_of_scope")
        self.assertEqual(by_counter["N1"], "unavailable")
        k2 = rows.loc[rows["counter_id"] == "K2"].iloc[0]
        self.assertEqual(k2["status_reason"], "stale_history:age=720h,max=168h")
        self.assertEqual(str(k2["n_predicted_hours"]), "0")
        self.assertEqual(str(k2["is_complete_24h"]), "False")
        k1 = rows.loc[rows["counter_id"] == "K1"].iloc[0]
        self.assertEqual(int(k1["n_predicted_hours"]), 24)
        self.assertTrue(k1["method_run_id"])

    def test_two_denominators_without_dropping_counters(self):
        summary = pd.read_csv(self.run_command("a") / "coverage_summary.csv")
        for budget in (24, 168):
            view = summary.loc[summary["view_budget_hours"] == budget].set_index(
                ["scope", "indicator"]
            )
            self.assertEqual(view.loc[("inventory", "inventoried"), "denominator"], 5)
            self.assertEqual(view.loc[("in_scope", "inventoried"), "denominator"], 4)
            self.assertEqual(view.loc[("inventory", "forecast_complete"), "numerator"], 1)
            self.assertAlmostEqual(view.loc[("inventory", "forecast_complete"), "rate"], 0.2)
            self.assertAlmostEqual(view.loc[("in_scope", "forecast_complete"), "rate"], 0.25)
            self.assertEqual(view.loc[("inventory", "sufficient_history"), "numerator"], 3)
            self.assertEqual(view.loc[("inventory", "fresh_history"), "numerator"], 2)

    def test_manifest_records_threshold_version_and_label(self):
        manifest = json.loads(
            (self.run_command("a") / "coverage_manifest.json").read_text(encoding="utf-8")
        )
        self.assertEqual(manifest["data_label"], "synthetic:test")
        self.assertEqual(manifest["max_history_age_hours"], 168)
        self.assertEqual(manifest["freshness_status"], "provisional_not_validated")
        self.assertEqual(manifest["routing_version"], routing.ROUTING_VERSION)
        self.assertEqual(manifest["budgets"], [24, 168])
        self.assertEqual(manifest["n_inventoried"], 5)
        self.assertEqual(
            set(manifest["non_contract_statuses"]), {"out_of_scope", "stale_history", "unavailable"}
        )
        self.assertEqual(len(manifest["sha256"]["counts.csv"]), 64)

    def test_synthetic_report_is_never_labelled_real(self):
        text = (self.run_command("a") / "report.md").read_text(encoding="utf-8")
        self.assertIn("DONNÉES SYNTHÉTIQUES", text)
        self.assertNotIn("Données réelles", text)

    def test_outputs_are_reproducible(self):
        a, b = self.run_command("a"), self.run_command("b")
        for name in ("coverage.csv", "coverage_summary.csv", "coverage_reasons.csv"):
            self.assertEqual((a / name).read_bytes(), (b / name).read_bytes(), name)

    def test_freshness_rule_can_be_disabled_for_comparison(self):
        rows = pd.read_csv(
            self.run_command("off", "--max-history-age-hours", "0") / "coverage.csv",
            keep_default_na=False,
        )
        k2 = rows.loc[rows["counter_id"] == "K2"].iloc[0]
        self.assertEqual(k2["coverage_status"], "fallback_complete")

    def test_eligibility_only_run_does_not_claim_success(self):
        rows = pd.read_csv(
            self.run_command("elig", "--no-forecasts") / "coverage.csv", keep_default_na=False
        )
        k1 = rows.loc[rows["counter_id"] == "K1"].iloc[0]
        self.assertEqual(k1["coverage_status"], "supported")
        self.assertEqual(k1["n_predicted_hours"], "")  # non calculé : vide, pas 0 ni 24
        self.assertEqual(k1["is_complete_24h"], "")

    def test_report_documents_e5_statuses_against_contract(self):
        text = (self.run_command("a") / "report.md").read_text(encoding="utf-8")
        self.assertIn("## Statuts E5 et contrat partagé", text)
        self.assertIn("| `stale_history` | `insufficient_history` |", text)
        self.assertIn("| `no_available_method` | aucun équivalent |", text)
        # Comptes des cas : K2 périmé, X hors périmètre, N1 indisponible pour 2 budgets.
        self.assertRegex(text, r"\| `stale_history` \|[^\n]*\| 1 \|")
        self.assertRegex(text, r"\| `out_of_scope` \|[^\n]*\| 1 \|")
        self.assertRegex(text, r"\| `unavailable` \|[^\n]*\| 2 \|")

    def test_report_explains_budget_effect_from_outputs(self):
        text = (self.run_command("a") / "report.md").read_text(encoding="utf-8")
        self.assertIn("## Effet du budget local (nouveaux sites)", text)
        self.assertIn("24 h : 24 ; 168 h : 168", text)  # le support suit bien le budget
        self.assertIn("Compteurs dont le statut change selon le budget : **0**", text)
        self.assertIn("aucune méthode exécutée ne l'utilise", text)

    def test_report_separates_provisional_and_measured(self):
        text = (self.run_command("a") / "report.md").read_text(encoding="utf-8")
        self.assertIn("## Hypothèses provisoires et résultats mesurés", text)
        self.assertIn("provisoire, non validé par E4", text)
        self.assertIn("**mesurés**", text)


class BudgetSectionTests(unittest.TestCase):
    def test_status_change_between_budgets_is_counted_without_false_explanation(self):
        details = pd.DataFrame(
            {
                "origin": "o",
                "scenario": "new_site",
                "counter_id": ["N", "N"],
                "local_budget_hours": [24, 168],
                "coverage_status": ["insufficient_history", "supported"],
                "n_measured_hours": [24, 168],
                "eligible_methods": [None, "e3-chronos2-frozen"],
                "reason": ["insufficient_history:measured=24h,required=48h", None],
            }
        )
        text = "\n".join(coverage_report._budget_effect_section(details, {"budgets": [24, 168]}))
        self.assertIn("Compteurs dont le statut change selon le budget : **1**", text)
        self.assertNotIn("aucune méthode exécutée ne l'utilise", text)


if __name__ == "__main__":
    unittest.main()
