import copy, tempfile, unittest
from pathlib import Path
import numpy as np
from test_pipeline import config
from nir_pipeline.schema import V2_COLUMNS, parse_record
from nir_pipeline.core import process_records
from nir_pipeline.simulation_ext import simulate_ext, unit_series, EXT_SCENARIOS
from nir_pipeline.filters_ext import filter_series, FILTERS
from nir_pipeline import research as R


class ExtSimTests(unittest.TestCase):
    def test_noise_models_unit_variance_and_correlation(self):
        rng = np.random.default_rng(1)
        for m in ("white", "ar1", "student_t"):
            x = unit_series(rng, 20000, m, .7)
            self.assertAlmostEqual(float(np.std(x)), 1, delta=.1, msg=m)
        x = unit_series(rng, 20000, "ar1", .7); self.assertAlmostEqual(float(np.corrcoef(x[:-1], x[1:])[0, 1]), .7, delta=.03)
        self.assertAlmostEqual(float(np.std(unit_series(rng, 64, "pink"))), 1, places=6)

    def test_rows_are_schema_valid_repeatable_and_truth_free(self):
        a, t = simulate_ext(config(), 3, 20, EXT_SCENARIOS); b, u = simulate_ext(config(), 3, 20, EXT_SCENARIOS)
        self.assertEqual(a, b); self.assertEqual(t, u)
        for r in a[::7]: parse_record([str(r[k]) for k in V2_COLUMNS])
        self.assertNotIn("I850_signal_mv", a[0]); self.assertNotIn("scenario", a[0])
        for bad in (dict(n=5), dict(noise_model="x"), dict(noise_scale=0), dict(correlation=1)):
            with self.assertRaises(ValueError): simulate_ext(config(), **bad)

    def test_real_change_only_moves_truth_when_requested(self):
        _, t = simulate_ext(config(), 1, 20, ("step",), real_change=True)
        self.assertLess(t[-1]["I850_signal_mv"], t[0]["I850_signal_mv"])
        _, t = simulate_ext(config(), 1, 20, ("step",))
        self.assertEqual(t[-1]["I850_signal_mv"], t[0]["I850_signal_mv"])

    def test_stable_is_accepted_and_ambient_leaks_are_rejected(self):
        _, g = process_records(simulate_ext(config(), 5, 30)[0], config()); self.assertEqual(g[0]["group_decision"], "ACCEPTED")
        _, g = process_records(simulate_ext(config(), 5, 30, ("lid_open",))[0], config()); self.assertEqual(g[0]["group_decision"], "REMEASURE")


class FilterTests(unittest.TestCase):
    def test_constant_and_support(self):
        x = np.full(12, 100.)
        for name in FILTERS:
            y = filter_series(x, name); ok = y[np.isfinite(y)]
            self.assertTrue(len(ok) > 0 and np.allclose(ok, 100), name)
        self.assertTrue(np.isnan(filter_series(x, "ma7")[[0, 1, 2, -1]]).all())
        self.assertTrue(np.isnan(filter_series(x, "kalman_q0p1")[:2]).all())

    def test_median_removes_isolated_spike_ma_does_not(self):
        x = np.full(11, 100.); x[5] = 160
        self.assertEqual(filter_series(x, "median5")[5], 100); self.assertGreater(filter_series(x, "ma3")[5], 110)


class ResearchTests(unittest.TestCase):
    def test_fault_sweep_endpoints(self):
        rows = R.fault_sweep(config(), "spike", [0, 30], [1, 2, 3]); res, _ = R.summarize_sweep(rows)
        self.assertEqual([r["rate"] for r in res], [0, 1])
        rows = R.fault_sweep(config(), "step", [0, .1], [1, 2, 3]); res, cross = R.summarize_sweep(rows)
        self.assertEqual([r["rate"] for r in res], [0, 1]); self.assertEqual(cross["step"]["first_magnitude_rate>=0.95"], .1)

    def test_filter_study_freezes_choice_and_rejects_overlap(self):
        with self.assertRaisesRegex(ValueError, "overlap"): R.filter_study(config(), [1, 2], [2, 3])
        rows, rep = R.filter_study(config(), [1], [50], n=30)
        self.assertEqual(rep["validation"]["selected_from_development"], rep["development"]["recommended"])
        self.assertEqual({r["split"] for r in rows}, {"development", "validation"})
        self.assertIn("none", rep["development"]["pareto_front"])  # no filter has lower dynamic error than none

    def test_threshold_sweep_and_invalid_config(self):
        panel = R.build_panel(config(), [1], 30)
        rows = R.threshold_sweep(config(), "group_qc.max_cv_percent", [.5, 2., 10.], panel)
        self.assertTrue(all(r["status"] == "OK" for r in rows)); self.assertEqual([r["is_current"] for r in rows], [False, True, False])
        self.assertLessEqual(rows[2]["tpr"], rows[0]["tpr"] + 1e-12)  # looser CV limit cannot flag more groups
        bad = R.threshold_sweep(config(), "channels.*.weak_min_mv", [5000.], panel)
        self.assertTrue(bad[0]["status"].startswith("INVALID_CONFIG"))

    def test_ablation_dark_subtraction_helps_and_gates_remove_frames(self):
        rows = {(r["fault"], r["stage"]): r for r in R.ablation(config(), ["stable", "spike"], [1, 2])}
        self.assertLess(rows[("stable", "S2_dark_mean")]["rmse_mv"], rows[("stable", "S0_raw_on")]["rmse_mv"])
        self.assertLessEqual(rows[("spike", "S4_hampel")]["kept_fraction"], rows[("spike", "S3_physical_gate")]["kept_fraction"])
        self.assertLess(rows[("spike", "S4_hampel")]["rmse_mv"], rows[("spike", "S3_physical_gate")]["rmse_mv"])

    def test_channel_thresholds_and_weak_1050(self):
        rec, _ = simulate_ext(config(), 1, 30)
        new, rep = R.estimate_channel_thresholds(rec, config(), "simulation")
        self.assertAlmostEqual(new["channels"]["850"]["noise_floor_mv"], .5, delta=.25); self.assertEqual(rep["status"], "PROVISIONAL_ESTIMATE_NOT_VALIDATED")
        weak, _ = simulate_ext(config(), 1, 30, ("weak_1050",))
        with self.assertRaisesRegex(ValueError, "1050"): R.estimate_channel_thresholds(weak, config(), "simulation")

    def test_cli_refuses_overwrite(self):
        from scripts.research_study import main
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "o"; out.mkdir()
            with self.assertRaises(SystemExit): main(["--output", str(out), "ablation"])


if __name__ == "__main__":
    unittest.main()
