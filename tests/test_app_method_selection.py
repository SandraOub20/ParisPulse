"""Tests du banc E5-SELECT-001 (src/app/method_selection.py).

DONNÉES SYNTHÉTIQUES uniquement : elles vérifient les garde-fous et les calculs, elles ne
disent rien des performances sur Paris.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from src.app import method_selection as ms
from src.models.schemas import Case

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = {"periods": {"validation": ["2026-07-01", "2026-08-31"], "test": ["2026-10-01", "x"]}}
ORIGIN = pd.Timestamp("2026-08-10T22:00:00+00:00")


def case_rows(**overrides) -> pd.DataFrame:
    base = {
        "case_id": "c1",
        "counter_id": "A",
        "site_group_id": "A",
        "origin": "2026-07-01T22:00:00+00:00",
        "scenario": "known_site",
        "temporal_split": "validation",
        "spatial_role": "S_train",
        "local_budget_hours": "",
        "support_start": "",
        "support_end": "",
        "protocol_id": "p",
        "snapshot_id": "s",
    }
    return pd.DataFrame([{**base, **overrides}])


def history(counter_id: str = "A", days: int = 21) -> pd.DataFrame:
    hours = pd.date_range(
        ORIGIN - pd.Timedelta(days=days), ORIGIN + pd.Timedelta(hours=23), freq="h", tz="UTC"
    )
    values = (np.arange(len(hours)) % 50).astype(float)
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


def case(counter_id: str = "A") -> Case:
    return Case(
        case_id=f"{counter_id}-case",
        counter_id=counter_id,
        site_group_id=counter_id,
        origin=ORIGIN,
        scenario="known_site",
        protocol_id="p",
        snapshot_id="s",
        temporal_split="validation",
    )


class SafeguardTests(unittest.TestCase):
    def test_validation_limit_is_end_of_last_local_day(self):
        self.assertEqual(
            ms.validation_target_limit(MANIFEST), pd.Timestamp("2026-08-31T22:00:00+00:00")
        )

    def test_test_and_new_site_cases_are_never_selected(self):
        rows = pd.concat(
            [
                case_rows(case_id="v"),
                case_rows(case_id="t", temporal_split="test", origin="2026-10-01T22:00:00+00:00"),
                case_rows(case_id="n", scenario="new_site"),
            ]
        )
        self.assertEqual(ms.select_validation_cases(rows, MANIFEST)["case_id"].tolist(), ["v"])

    def test_target_beyond_validation_is_refused(self):
        late = case_rows(origin="2026-08-31T23:00:00+00:00")  # cibles le 01/09
        with self.assertRaisesRegex(ValueError, "au-delà de la validation"):
            ms.select_validation_cases(late, MANIFEST)

    def test_last_validation_origin_is_accepted(self):
        last = case_rows(origin="2026-08-30T22:00:00+00:00")  # cibles jusqu'au 31/08 21h UTC
        self.assertEqual(len(ms.select_validation_cases(last, MANIFEST)), 1)

    def test_hash_mismatch_is_refused(self):
        data = b"case_id\nc1\n"
        good = {"cases_sha256": ms.sha256_bytes(data), "inputs_sha256": {"counts.csv": "abc"}}
        self.assertEqual(
            ms.check_hashes(data, good, "abc"), {"cases_sha256": True, "counts_sha256": True}
        )
        with self.assertRaisesRegex(ValueError, "cases_sha256"):
            ms.check_hashes(b"other", good, "abc")
        with self.assertRaisesRegex(ValueError, "counts_sha256"):
            ms.check_hashes(data, good, "zzz")

    def test_scores_header_matches_template(self):
        header = (ROOT / "doc/templates/scores.csv").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(header.split(","), ms.SCORES_COLUMNS)


class LeakageTests(unittest.TestCase):
    def test_changing_target_observations_does_not_change_forecasts(self):
        h = history()
        meta_a, err_a = ms.evaluate_case(case(), h)
        changed = h.copy()
        target = changed["timestamp"] >= ORIGIN
        changed.loc[target, ["count_raw", "count"]] = 1e6  # futur modifié
        meta_b, err_b = ms.evaluate_case(case(), changed)
        self.assertEqual(err_a["y_pred"].tolist(), err_b["y_pred"].tolist())
        self.assertNotEqual(err_a["y_true"].tolist(), err_b["y_true"].tolist())
        self.assertTrue(all(m["complete"] for m in meta_a))

    def test_both_methods_are_called_separately_without_routing(self):
        meta, errors = ms.evaluate_case(case(), history())
        self.assertEqual([m["method"] for m in meta], list(ms.METHODS))
        self.assertEqual(set(errors["method"]), set(ms.METHODS))
        self.assertEqual(len(errors), 48)


def synthetic_meta_errors() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Erreurs fabriquées à la main pour vérifier l'agrégation (pas des prévisions)."""
    meta, errors = [], []

    def add(case_id, counter, method, complete, values, evaluable=True, stale=False):
        meta.append(
            {
                "case_id": case_id,
                "counter_id": counter,
                "method": method,
                "method_run_id": method,
                "status": "ok",
                "complete": complete,
                "fallback": False,
                "stale": stale,
            }
        )
        if complete:
            for h, (y_true, y_pred) in enumerate(values, start=1):
                errors.append((case_id, counter, method, h, y_true, y_pred, evaluable))

    n, p = ms.CURRENT_PREFERRED, ms.CHALLENGER
    # Compteur A : erreurs absolues naïve 1 et 3 (MAE 2) ; profil 1 et 1 (MAE 1).
    add("a1", "A", n, True, [(10, 11), (10, 13)])
    add("a1", "A", p, True, [(10, 11), (10, 11)])
    # Compteur B : un cas complet pour naïve 10 ; profil 4.
    add("b1", "B", n, True, [(0, 10)])
    add("b1", "B", p, True, [(0, 4)])
    # Compteur B : cas incomplet pour le profil -> exclu pour LES DEUX méthodes.
    add("b2", "B", n, True, [(0, 100)])
    add("b2", "B", p, False, [])
    # Compteur C : aucune heure évaluable -> MAE nulle, pas zéro.
    add("c1", "C", n, True, [(np.nan, 5)], evaluable=False)
    add("c1", "C", p, True, [(np.nan, 5)], evaluable=False)
    return pd.DataFrame(meta), pd.DataFrame(errors, columns=ms.ERROR_COLUMNS)


class AggregationTests(unittest.TestCase):
    def setUp(self):
        self.meta, self.errors = synthetic_meta_errors()

    def test_intersection_of_complete_cases(self):
        self.assertEqual(
            ms.comparison_population(self.meta, ms.METHODS, fresh_only=False), {"a1", "b1", "c1"}
        )

    def test_macro_mae_is_mean_of_counter_maes(self):
        result = ms.analyse(self.meta, self.errors, "p", "s", n_boot=200)
        scores = result["scores"].set_index(["comparison_population_id", "method_run_id"])
        naive = scores.loc[("intersection_complete", ms.CURRENT_PREFERRED)]
        # Compteurs A (MAE 2) et B (MAE 10) ; C sans heure évaluable -> exclu.
        self.assertAlmostEqual(naive["mae_macro"], 6.0)  # (2 + 10) / 2, pas 14 / 3
        self.assertEqual(naive["n_evaluable_counters"], 2)
        self.assertEqual(naive["n_compared_cases"], 3)
        self.assertEqual(naive["n_compared_hours"], 3)
        self.assertEqual(naive["n_expected_cases"], 4)
        self.assertEqual(naive["n_complete_cases"], 4)
        profile = scores.loc[("intersection_complete", ms.CHALLENGER)]
        self.assertAlmostEqual(profile["mae_macro"], 2.5)  # (1 + 4) / 2
        self.assertAlmostEqual(profile["coverage_24h"], 0.75)
        table = result["per_counter"]["intersection_complete"][ms.CURRENT_PREFERRED]
        self.assertTrue(pd.isna(table.loc["C", "mae"]))
        self.assertEqual(table.loc["C", "n_hours"], 0)

    def test_different_masks_are_refused(self):
        errors = self.errors.copy()
        mask = (errors["method"] == ms.CHALLENGER) & (errors["case_id"] == "a1")
        errors.loc[mask & (errors["horizon"] == 1), "evaluable"] = False
        with self.assertRaisesRegex(ValueError, "masques"):
            ms.analyse(self.meta, errors, "p", "s", n_boot=50)

    def test_stale_cases_only_leave_the_secondary_population(self):
        meta = self.meta.copy()
        meta.loc[meta["case_id"] == "b1", "stale"] = True
        result = ms.analyse(meta, self.errors, "p", "s", n_boot=50)
        scores = result["scores"].set_index(["comparison_population_id", "method_run_id"])
        self.assertEqual(
            scores.loc[("intersection_complete", ms.CURRENT_PREFERRED), "n_compared_cases"], 3
        )
        self.assertEqual(
            scores.loc[("intersection_complete_fresh", ms.CURRENT_PREFERRED), "n_compared_cases"], 2
        )


class DecisionTests(unittest.TestCase):
    def test_bootstrap_is_reproducible(self):
        diffs = np.array([-1.0, -2.0, 0.5, -0.5])
        self.assertEqual(ms.paired_bootstrap(diffs, 500, 7), ms.paired_bootstrap(diffs, 500, 7))
        mean, low, high = ms.paired_bootstrap(np.full(5, -1.0), 200, 1)
        self.assertEqual((mean, low, high), (-1.0, -1.0, -1.0))

    def test_rule_requires_clear_improvement(self):
        self.assertEqual(ms.decide(-1.0, -0.2)["preferred_method"], ms.CHALLENGER)
        self.assertEqual(ms.decide(-1.0, 0.3)["preferred_method"], ms.CURRENT_PREFERRED)
        self.assertEqual(ms.decide(0.0, 0.0)["preferred_method"], ms.CURRENT_PREFERRED)
        self.assertEqual(ms.decide(0.5, 1.0)["preferred_method"], ms.CURRENT_PREFERRED)
        self.assertEqual(
            ms.decide(float("nan"), float("nan"))["preferred_method"], ms.CURRENT_PREFERRED
        )
        self.assertIn("provisional", ms.decide(-1.0, -0.2)["status"])

    def test_decision_follows_main_population_on_synthetic_errors(self):
        meta, errors = synthetic_meta_errors()
        result = ms.analyse(meta, errors, "p", "s", n_boot=200)
        main = result["comparisons"]["intersection_complete"]
        self.assertEqual(main["n_counters"], 2)
        self.assertAlmostEqual(main["mean_diff_challenger_minus_current"], -3.5)  # (-1 + -6) / 2
        self.assertEqual(json.loads(json.dumps(result["decision"]))["status"], ms.EVIDENCE_STATUS)


def forbid_forecasts_and_scores():
    """Patchs qui font échouer tout appel de prévision ou de score."""
    from contextlib import ExitStack
    from unittest.mock import patch

    from src.app import orchestration
    from src.models.known import predict as e2_predict

    stack = ExitStack()
    boom = AssertionError("prévision ou score interdit en essai à blanc")
    for target, name in (
        (orchestration, "request_forecast"),
        (e2_predict, "predict_24h"),
        (ms, "run_cases"),
        (ms, "evaluate_case"),
        (ms, "analyse"),
        (ms, "paired_bootstrap"),
    ):
        stack.enter_context(patch.object(target, name, side_effect=boom))
    return stack


class DryRunTests(unittest.TestCase):
    def setUp(self):
        self.cases = pd.concat(
            [
                case_rows(case_id="a", origin=ORIGIN.isoformat()),
                case_rows(case_id="b", origin=ORIGIN.isoformat()),
            ]
        )
        self.history = history()
        self.loader = lambda _cid: self.history

    def test_dry_run_checks_compute_no_forecast_and_no_score(self):
        with forbid_forecasts_and_scores():
            report = ms.dry_run_checks(self.cases, self.loader, publication_lag_hours=24)
        self.assertEqual(report["n_cases_checked"], 2)
        self.assertTrue(report["identical_inputs"] and report["identical_cutoffs"])
        self.assertTrue(report["identical_case_ids"] and report["identical_evaluable_masks"])
        self.assertEqual(report["cutoff_rule"], "origin - 24 h")
        self.assertEqual(report["n_evaluable_target_hours"], 48)
        self.assertEqual((report["forecasts_computed"], report["scores_computed"]), (0, 0))

    def test_unscoreable_targets_are_counted(self):
        h = self.history.copy()
        h.loc[h["timestamp"] >= ORIGIN, "is_scoreable"] = False
        report = ms.dry_run_checks(self.cases.head(1), lambda _c: h, publication_lag_hours=24)
        self.assertEqual(report["n_evaluable_target_hours"], 0)
        self.assertEqual(report["n_cases_without_evaluable_hour"], 1)

    def test_inputs_differing_between_methods_are_refused(self):
        from unittest.mock import patch

        real = ms.method_inputs

        def skewed(case, hist, method):
            out = real(case, hist, method)
            if method == ms.CHALLENGER:
                out["input_fingerprint"] = "different"
            return out

        with patch.object(ms, "method_inputs", side_effect=skewed):
            with self.assertRaisesRegex(ValueError, "input_fingerprint"):
                ms.dry_run_checks(self.cases, self.loader, publication_lag_hours=24)

    def test_wrong_cutoff_is_refused(self):
        with self.assertRaisesRegex(ValueError, "coupure"):
            ms.dry_run_checks(self.cases, self.loader, publication_lag_hours=48)

    def test_history_after_validation_is_dropped(self):
        late = history()
        late["timestamp"] = late["timestamp"] + pd.Timedelta(days=30)  # jusqu'en septembre
        kept, dropped = ms.trim_history_to_validation(late, MANIFEST)
        self.assertGreater(dropped, 0)
        self.assertLess(kept["timestamp"].max(), pd.Timestamp("2026-08-31T22:00:00+00:00"))
        self.assertEqual(len(kept) + dropped, len(late))

    def test_excluded_cases_are_reported(self):
        rows = pd.concat(
            [
                case_rows(case_id="v"),
                case_rows(case_id="t", temporal_split="test"),
                case_rows(case_id="n", scenario="new_site"),
            ]
        )
        selected = ms.select_validation_cases(rows, MANIFEST)
        self.assertEqual(
            ms.excluded_cases_summary(rows, selected),
            {"test/known_site": 1, "validation/new_site": 1},
        )

    def test_main_dry_run_writes_nothing_and_computes_nothing(self):
        import tempfile
        from contextlib import contextmanager
        from unittest.mock import patch

        from src.app import coverage_report

        with tempfile.TemporaryDirectory() as tmp:
            snap = Path(tmp) / "snap"
            snap.mkdir()
            (snap / "counts.csv").write_bytes(b"synthetic")
            cases_bytes = (
                pd.concat([self.cases, case_rows(case_id="t", temporal_split="test")])
                .to_csv(index=False)
                .encode()
            )
            manifest = {
                **MANIFEST,
                "cases_sha256": ms.sha256_bytes(cases_bytes),
                "inputs_sha256": {"counts.csv": coverage_report._sha256(snap / "counts.csv")},
            }

            @contextmanager
            def fake_snapshot(*_args):
                yield snap

            def fake_git_show(ref):
                return json.dumps(manifest).encode() if "manifest" in ref else cases_bytes

            out_dir = Path(tmp) / "out"
            with (
                forbid_forecasts_and_scores(),
                patch.object(ms, "_git_show", side_effect=fake_git_show),
                patch.object(coverage_report, "snapshot_directory", side_effect=fake_snapshot),
                patch.object(coverage_report, "load_snapshot", return_value=(None, self.history)),
            ):
                code = ms.main(
                    [
                        "--dry-run",
                        "--snapshot-zip", "x.zip",
                        "--snapshot-id", "syn",
                        "--cases-ref", "ref:cases",
                        "--manifest-ref", "ref:manifest",
                        "--out-dir", str(out_dir),
                    ]
                )  # fmt: skip
            self.assertEqual(code, 0)
            self.assertFalse(out_dir.exists())


if __name__ == "__main__":
    unittest.main()
