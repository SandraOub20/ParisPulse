"""Tests de la comptabilité des mesures du benchmark E5 (src/app/benchmark_scale.py).

Données fictives : ces valeurs ne sont pas des mesures ; elles vérifient seulement que
chaque mesure est comptée une fois et que les mesures perturbées restent à part.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from src.app import benchmark_scale as bench


def record(mode="sequential", n=25, t=110.16, rss=172.0, run_id="r1", **extra) -> dict:
    return {
        "mode": mode,
        "n_cases": n,
        "size_requested": n,
        "end_to_end_seconds": t,
        "peak_rss_mb": rss,
        "run_id": run_id,
        "purpose": "benchmark",
        **extra,
    }


def log_row(mode="sequential", n=25, rep=1, t=110.16, rss=172.0) -> dict:
    return {
        "mode": mode,
        "n_cases": n,
        "repeat": rep,
        "end_to_end_seconds": t,
        "peak_rss_mb": rss,
        "detail": "log_only",
    }


class JournalTests(unittest.TestCase):
    def write(self, lines: list[str]) -> Path:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8")
        tmp.write("\n".join(lines) + "\n")
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink)
        return Path(tmp.name)

    def test_duplicate_run_ids_are_kept_once(self):
        a = json.dumps(record(run_id="a"))
        b = json.dumps(record(run_id="b", t=111.0))
        path = self.write([a, a, b, "", a])
        records = bench.read_journal_file(path)
        self.assertEqual([r["run_id"] for r in records], ["a", "b"])

    def test_identical_lines_without_run_id_are_kept_once(self):
        line = json.dumps({k: v for k, v in record().items() if k != "run_id"})
        self.assertEqual(len(bench.read_journal_file(self.write([line, line]))), 1)

    def test_missing_journal_is_empty(self):
        self.assertEqual(bench.read_journal_file(Path("does-not-exist.jsonl")), [])

    def test_partial_log_lines_are_parsed(self):
        path = self.write(
            [
                "batch      n= 10 rep=1 end_to_end=8.96s peak_rss=675MB",
                "noise",
                "sequential n=112 rep=2 end_to_end=700.50s peak_rss=180MB",
            ]
        )
        rows = bench.read_partial_log(path)
        self.assertEqual(
            [(r["mode"], r["n_cases"], r["repeat"]) for r in rows],
            [("batch", 10, 1), ("sequential", 112, 2)],
        )


class UniqueRunTests(unittest.TestCase):
    def test_log_line_already_in_journal_is_not_counted_twice(self):
        runs = bench.unique_runs([record(t=110.16)], [log_row(rep=2, t=110.16)], set())
        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0]["source"], "journal")

    def test_log_only_measurements_are_kept(self):
        runs = bench.unique_runs([], [log_row(rep=1, t=35.64), log_row(rep=2, t=35.42)], set())
        self.assertEqual(len(runs), 2)
        self.assertTrue(all(r["source"] == "log_only" for r in runs))

    def test_contended_flag_applies_only_to_listed_runs(self):
        runs = bench.unique_runs(
            [], [log_row(rep=1, t=148.89), log_row(rep=2, t=110.16)], {("sequential", 25, 1)}
        )
        self.assertEqual([r["contended"] for r in runs], [True, False])


class ResumeCountTests(unittest.TestCase):
    def test_resume_counts_unique_clean_runs(self):
        runs = bench.unique_runs(
            [record(t=110.16)],  # même mesure que la ligne texte rep=2
            [log_row(rep=1, t=148.89), log_row(rep=2, t=110.16)],
            {("sequential", 25, 1)},
        )
        # 1 mesure propre unique (rep=2) ; rep=1 perturbée -> 1 répétition manquante.
        self.assertEqual(bench.missing_repeats(runs, "sequential", 25, 2), 1)
        self.assertEqual(bench.missing_repeats(runs, "sequential", 50, 2), 2)
        self.assertEqual(bench.missing_repeats(runs, "sequential", 25, 1), 0)


class AggregateTests(unittest.TestCase):
    def test_contended_runs_never_enter_the_median(self):
        runs = bench.unique_runs(
            [], [log_row(rep=1, t=148.89), log_row(rep=2, t=110.16)], {("sequential", 25, 1)}
        )
        out = bench._aggregate(runs)
        self.assertEqual(out["end_to_end_seconds_median"], 110.16)
        self.assertEqual(out["repeats_clean"], 1)
        self.assertEqual(out["contended_end_to_end_seconds"], [148.89])

    def test_only_contended_runs_give_no_median(self):
        runs = bench.unique_runs([], [log_row(rep=1, t=148.89)], {("sequential", 25, 1)})
        out = bench._aggregate(runs)
        self.assertIsNone(out["end_to_end_seconds_median"])
        self.assertIsNone(out["per_case_seconds_median"])
        self.assertEqual(out["repeats_clean"], 0)
        self.assertEqual(out["contended_end_to_end_seconds"], [148.89])

    def test_log_only_runs_have_no_invented_detail(self):
        out = bench._aggregate(bench.unique_runs([], [log_row()], set()))
        self.assertEqual(out["end_to_end_seconds_median"], 110.16)
        self.assertIsNone(out["success"])  # non enregistré, pas 0
        self.assertIsNone(out["input_mb"])
        self.assertIsNone(out["outcomes_identical_across_repeats"])


if __name__ == "__main__":
    unittest.main()
