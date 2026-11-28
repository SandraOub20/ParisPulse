"""Tests des prototypes de cache E5-CACHE-001 (src/app/cache_experiment.py).

DONNÉES SYNTHÉTIQUES uniquement, dans des dossiers temporaires. Les mesures réelles
(intermédiaires, prototypes non intégrés) sont dans reports/experiments/E5-CACHE-001.md.
"""

from __future__ import annotations

import dataclasses
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.app import cache_experiment as ce
from src.app import orchestration, routing, v1_service
from src.models.schemas import Case, target_timestamps

ORIGIN = pd.Timestamp("2026-08-10T00:00:00+00:00")


def history(counter_id: str = "K", days: int = 21) -> pd.DataFrame:
    end = ORIGIN - pd.Timedelta(hours=24)
    hours = pd.date_range(end - pd.Timedelta(days=days), end, freq="h", tz="UTC", inclusive="left")
    values = (np.arange(len(hours)) % 30).astype(float)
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


def case(case_id: str = "c1", counter_id: str = "K", **kw) -> Case:
    base = dict(
        case_id=case_id,
        counter_id=counter_id,
        site_group_id=counter_id,
        origin=ORIGIN,
        scenario="known_site",
        protocol_id="p",
        snapshot_id="s",
    )
    return Case(**{**base, **kw})


def key(c: Case | None = None, **kw) -> ce.ForecastKey:
    options = {"catalogue": "cat", "artifacts": "art", **kw}
    return ce.forecast_key(c or case(), snapshot_sha="snap", publication_lag_hours=24, **options)


class TempDir(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()


class KeyTests(unittest.TestCase):
    def test_every_key_component_changes_the_digest(self):
        base = key()
        alternatives = {
            "snapshot_sha": "other",
            "context_version": "ctx-2",
            "protocol_id": "p2",
            "case_id": "c2",
            "scenario": "new_site",
            "local_budget_hours": 72,
            "support_start": "2026-08-01T00:00:00+00:00",
            "support_end": "2026-08-09T00:00:00+00:00",
            "routing_version": "e5-routing-v9",
            "publication_lag_hours": 48,
            "max_history_age_hours": 72,
            "methods_fingerprint": "cat2",
            "artifacts_fingerprint": "art2",
            "cache_format": "c2",
        }
        fields = {f.name for f in dataclasses.fields(ce.ForecastKey)}
        self.assertEqual(set(alternatives), fields)  # aucune composante oubliée
        for name, value in alternatives.items():
            changed = dataclasses.replace(base, **{name: value})
            self.assertNotEqual(changed.digest(), base.digest(), name)

    def test_key_follows_case_routing_and_environment(self):
        base = key()
        self.assertEqual(key().digest(), base.digest())  # déterministe
        self.assertNotEqual(key(case(local_budget_hours=24)).digest(), base.digest())
        self.assertNotEqual(key(max_history_age_hours=None).digest(), base.digest())
        with patch.object(routing, "ROUTING_VERSION", "e5-routing-test"):
            self.assertNotEqual(key().digest(), base.digest())

    def test_catalogue_fingerprint_tracks_method_availability(self):
        with patch.object(orchestration, "_module_available", return_value=False):
            without = ce.methods_fingerprint()
        with patch.object(orchestration, "_module_available", return_value=True):
            with_chronos = ce.methods_fingerprint()
        self.assertNotEqual(without, with_chronos)


class ArtifactsFingerprintTests(TempDir):
    def test_saved_forecasts_and_models_change_the_key(self):
        pred = self.dir / "data" / "prediction_results" / "EXP" / "run.pred.csv"
        model = self.dir / "artifacts" / "models" / "m1" / "weights.bin"
        for path in (pred, model):
            path.parent.mkdir(parents=True)
            path.write_bytes(b"v1")
        seen = [ce.artifacts_fingerprint(self.dir)]
        self.assertEqual(ce.artifacts_fingerprint(self.dir), seen[0])  # déterministe
        pred.write_bytes(b"v2")
        seen.append(ce.artifacts_fingerprint(self.dir))
        model.write_bytes(b"v2")
        seen.append(ce.artifacts_fingerprint(self.dir))
        (pred.parent / "new.pred.csv").write_bytes(b"v1")
        seen.append(ce.artifacts_fingerprint(self.dir))
        model.unlink()
        seen.append(ce.artifacts_fingerprint(self.dir))
        self.assertEqual(len(set(seen)), len(seen))

    def test_changed_artifacts_invalidate_a_cached_forecast(self):
        cache, h = ce.ForecastCache(self.dir / "c2"), history()
        with patch.object(ce, "artifacts_fingerprint", return_value="before"):
            ce.forecast_with_cache(case(), lambda c: h, cache, key(artifacts=None))
            _, _, hit = ce.forecast_with_cache(case(), lambda c: h, cache, key(artifacts=None))
        self.assertTrue(hit)
        with patch.object(ce, "artifacts_fingerprint", return_value="after"):
            _, _, hit = ce.forecast_with_cache(case(), lambda c: h, cache, key(artifacts=None))
        self.assertFalse(hit)


class OrchestratorTests(TempDir):
    def test_worker_is_stopped_by_remaining_budget(self):
        expired = ce.subprocess.TimeoutExpired("cmd", 5.0)
        with patch.object(ce.subprocess, "run", side_effect=expired) as run:
            with self.assertRaises(ce.subprocess.TimeoutExpired):
                ce._run_worker("verify", self.dir, 5.0)
        self.assertEqual(run.call_args.kwargs["timeout"], 5.0)

    def test_timeout_writes_partial_results_without_retry(self):
        from src.app import coverage_report, method_selection

        archive = self.dir / "s.zip"
        with ce.zipfile.ZipFile(archive, "w") as z:
            for name in ce.SNAPSHOT_FILES:
                z.writestr(f"data/processed/s/{name}", "x")
        out, calls = self.dir / "out", []

        def fake(task, work, timeout):
            calls.append((task, timeout))
            if task == "build_c3":
                raise ce.subprocess.TimeoutExpired("cmd", timeout)
            return {"task": task, "seconds": 1.0, "peak_rss_mb": 1}

        argv = ["--work-dir", str(self.dir / "w"), "--snapshot-zip", str(archive)]
        argv += ["--snapshot-id", "s", "--cases-ref", "a", "--manifest-ref", "b"]
        argv += ["--out-dir", str(out), "--max-minutes", "1"]
        with (
            patch.object(method_selection, "_git_show", return_value=b"{}"),
            patch.object(method_selection, "check_hashes", return_value={}),
            patch.object(coverage_report, "_sha256", return_value="sha"),
            patch.object(ce, "_run_worker", side_effect=fake),
        ):
            ce.main(argv)
        self.assertEqual([c[0] for c in calls], ["build_c1", "build_c3"])
        self.assertTrue(all(0 < c[1] <= 60 for c in calls))
        summary = ce.json.loads((out / "summary.json").read_text(encoding="utf-8"))
        self.assertFalse(summary["complete"])
        self.assertIn("pendant build_c3 #1", summary["stopped_reason"])
        self.assertEqual(len((out / "journal.jsonl").read_text().splitlines()), 1)

    def test_published_command_masks_work_dir(self):
        raw = (self.dir / "w").as_posix()  # barres obliques, comme dans la vraie commande
        for argv in (["--work-dir", raw], [f"--work-dir={raw}"], ["--work-dir", str(Path(raw))]):
            command = ce.masked_command(argv, Path(raw))
            self.assertIn("<work-dir>", command)
            self.assertNotIn(self.dir.name, command)


class ForecastCacheTests(TempDir):
    def setUp(self):
        super().setUp()
        self.cache = ce.ForecastCache(self.dir / "c2")
        self.h = history()
        self.loader = lambda _cid: self.h

    def test_cached_output_is_identical_to_uncached(self):
        fresh, meta, hit = ce.forecast_with_cache(case(), self.loader, None, None, use_cache=False)
        first, _, hit1 = ce.forecast_with_cache(case(), self.loader, self.cache, key())
        second, meta2, hit2 = ce.forecast_with_cache(case(), self.loader, self.cache, key())
        self.assertEqual((hit, hit1, hit2), (False, False, True))
        pd.testing.assert_frame_equal(fresh, first)
        pd.testing.assert_frame_equal(fresh, second)
        self.assertEqual(meta2["routing_version"], routing.ROUTING_VERSION)

    def test_cache_hit_does_not_load_history_or_route(self):
        ce.forecast_with_cache(case(), self.loader, self.cache, key())
        with patch.object(routing, "route_forecast", side_effect=AssertionError("non")):
            _, _, hit = ce.forecast_with_cache(
                case(), lambda c: (_ for _ in ()).throw(AssertionError("non")), self.cache, key()
            )
        self.assertTrue(hit)

    def test_missing_entry_recomputes(self):
        forecast, _, hit = ce.forecast_with_cache(case(), self.loader, self.cache, key())
        self.assertFalse(hit)
        self.assertEqual(self.cache.misses, 1)
        self.assertEqual(len(forecast), 24)

    def test_corrupted_entry_recomputes_and_is_repaired(self):
        ce.forecast_with_cache(case(), self.loader, self.cache, key())
        data_path, _ = self.cache._paths(key())
        data_path.write_bytes(b"corrupted")
        forecast, _, hit = ce.forecast_with_cache(case(), self.loader, self.cache, key())
        self.assertFalse(hit)
        self.assertTrue(forecast["y_pred"].notna().all())
        _, _, hit_again = ce.forecast_with_cache(case(), self.loader, self.cache, key())
        self.assertTrue(hit_again)

    def test_missing_checksum_is_a_miss(self):
        ce.forecast_with_cache(case(), self.loader, self.cache, key())
        self.cache._paths(key())[1].unlink()
        self.assertIsNone(self.cache.get(key()))

    def test_entry_stored_under_another_key_is_rejected(self):
        ce.forecast_with_cache(case(), self.loader, self.cache, key())
        other = key(case("c2"))
        for src, dst in zip(self.cache._paths(key()), self.cache._paths(other), strict=True):
            dst.write_bytes(src.read_bytes())
        self.assertIsNone(self.cache.get(other))  # contenu d'une autre clé

    def test_use_cache_false_never_reads_or_writes(self):
        with (
            patch.object(ce.ForecastCache, "get", side_effect=AssertionError("lecture")),
            patch.object(ce.ForecastCache, "put", side_effect=AssertionError("écriture")),
        ):
            _, _, hit = ce.forecast_with_cache(
                case(), self.loader, self.cache, key(), use_cache=False
            )
        self.assertFalse(hit)
        self.assertEqual(list((self.dir / "c2").iterdir()), [])

    def test_changed_component_invalidates_previous_entry(self):
        ce.forecast_with_cache(case(), self.loader, self.cache, key())
        with patch.object(routing, "ROUTING_VERSION", "e5-routing-next"):
            _, _, hit = ce.forecast_with_cache(case(), self.loader, self.cache, key())
        self.assertFalse(hit)
        _, _, hit = ce.forecast_with_cache(
            case(), self.loader, self.cache, key(max_history_age_hours=72)
        )
        self.assertFalse(hit)


class HistoryStoreTests(TempDir):
    def setUp(self):
        super().setUp()
        self.h = pd.concat([history("A"), history("B")], ignore_index=True)
        self.store = ce.HistoryStore(self.dir / "c1", "snap")
        self.store.build(self.h)

    def test_round_trip_is_identical(self):
        expected = self.h.loc[self.h["counter_id"] == "A"].reset_index(drop=True)
        pd.testing.assert_frame_equal(self.store.load("A"), expected)

    def test_other_snapshot_is_invalid(self):
        self.assertIsNone(ce.HistoryStore(self.dir / "c1", "other-snapshot").load("A"))

    def test_missing_or_corrupted_entries_fall_back_to_normal_loading(self):
        calls = []

        def fallback(cid):
            calls.append(cid)
            return self.h.loc[self.h["counter_id"] == cid]

        loader = self.store.loader(fallback)
        manifest = self.store._manifest()
        (self.dir / "c1" / manifest["counters"]["B"]["file"]).write_bytes(b"corrupted")
        self.assertEqual(len(loader("B")), len(fallback("B")))
        loader("UNKNOWN")
        self.assertEqual(calls, ["B", "B", "UNKNOWN"])
        (self.dir / "c1" / "manifest.json").write_text("{not json", encoding="utf-8")
        self.assertIsNone(self.store.load("A"))


def saved_frame(case_id: str, counter_id: str, status: str = "ok") -> pd.DataFrame:
    return target_timestamps(ORIGIN).assign(
        case_id=case_id,
        method_run_id="e3-run",
        model_run_id="m",
        counter_id=counter_id,
        origin=ORIGIN.isoformat(),
        scenario="new_site",
        y_pred=4.0,
        variant="frozen",
        method_used="chronos-2",
        prediction_status=status,
        status_reason="",
        snapshot_id="s",
    )


class SavedIndexTests(TempDir):
    def setUp(self):
        super().setUp()
        self.sources = self.dir / "data" / "prediction_results"
        (self.sources / "EXP").mkdir(parents=True)
        frame = pd.concat([saved_frame("n1", "N"), saved_frame("n2", "M")], ignore_index=True)
        frame.to_csv(self.sources / "EXP" / "run.pred.csv", index=False)
        self.index = ce.SavedResultIndex(self.dir / "c3", self.sources)
        self.index.build()

    def new_case(self, case_id: str, counter_id: str) -> Case:
        return case(case_id, counter_id, scenario="new_site", local_budget_hours=24)

    def test_lookup_matches_existing_v1_reader(self):
        loaded = self.index.load()
        for cid, counter in (("n1", "N"), ("n2", "M")):
            c = self.new_case(cid, counter)
            expected = v1_service.precomputed_new_forecast(c, root=self.dir)
            pd.testing.assert_frame_equal(
                ce.saved_lookup(loaded, c).reset_index(drop=True), expected.reset_index(drop=True)
            )

    def test_unknown_case_raises_like_v1(self):
        with self.assertRaises(FileNotFoundError):
            ce.saved_lookup(self.index.load(), self.new_case("absent", "N"))

    def test_changed_source_file_invalidates_index(self):
        path = self.sources / "EXP" / "run.pred.csv"
        path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        self.assertIsNone(self.index.load())

    def test_corrupted_index_is_invalid(self):
        (self.dir / "c3" / "index.pkl").write_bytes(b"corrupted")
        self.assertIsNone(self.index.load())


class SummaryTests(unittest.TestCase):
    def test_break_even_and_ratios(self):
        records = [
            {"task": "build_c1", "seconds": 20.0, "disk_bytes": 100},
            {"task": "s1_cold", "seconds": 4.0, "peak_rss_mb": 150},
            {"task": "s1_cold", "seconds": 6.0, "peak_rss_mb": 160},
            {"task": "s1_warm", "seconds": 0.5, "peak_rss_mb": 90},
            {"task": "build_c2", "seconds": 3.0, "per_entry_seconds": 0.12},
            {"task": "s2_cold", "seconds": 0.10, "peak_rss_mb": 1},
            {"task": "s2_warm", "seconds": 0.02, "peak_rss_mb": 1},
        ]
        layers = ce.summarize(records)
        c1 = layers["C1_history_s1"]
        self.assertEqual((c1["cold_median_s"], c1["warm_median_s"]), (5.0, 0.5))
        self.assertAlmostEqual(c1["warm_over_cold"], 0.1)
        self.assertAlmostEqual(c1["break_even_requests"], 20.0 / 4.5)
        c2 = layers["C2_forecast_s2"]
        self.assertAlmostEqual(c2["build_seconds"], 0.02)  # surcoût d'écriture seulement
        self.assertAlmostEqual(c2["break_even_requests"], 0.02 / 0.08)
        self.assertIsNone(layers["C3_saved_index_s4"]["cold_median_s"])


if __name__ == "__main__":
    unittest.main()
