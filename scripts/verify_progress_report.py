#!/usr/bin/env python3
"""Run and retain reproducible, simulation-only progress-report evidence.

Run from the repository root with the project's Python interpreter. This script
never changes the production configuration, processing code, or maintained tests.
READY means this rehearsal completed its declared software checks, not physical
validation, clinical accuracy, or exhaustive test coverage.
"""
import argparse
import copy
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from datetime import datetime, timezone
import traceback


ROOT = Path(__file__).resolve().parents[1]
CHANNELS = ("850", "940", "1050")


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    allow_nan=False) + "\n", encoding="utf-8")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_rows(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def extra_identity():
    paths = [ROOT / "calibration_config.json", Path(__file__).resolve()]
    paths += sorted((ROOT / "tests").glob("*.py"))
    paths += sorted((ROOT / "firmware/test/native").glob("*.cpp"))
    return {str(p.relative_to(ROOT)): digest(p) for p in paths}


def parse_tests(log):
    ran = re.search(r"Ran (\d+) tests? in ([\d.]+)s", log)
    def count(label):
        found = re.search(r"\b" + label + r"=(\d+)", log)
        return int(found.group(1)) if found else 0
    return {"tests_run": int(ran.group(1)) if ran else None,
            "elapsed_seconds": float(ran.group(2)) if ran else None,
            "failures": count("failures"), "errors": count("errors"),
            "skipped": count("skipped"),
            "ok": bool(re.search(r"^OK(?:\s*\([^\n]*\))?\s*$", log, re.M))}


def boundary_checks(config):
    """Explicit fixtures, separate from unittest counts; not exhaustive coverage."""
    import numpy as np
    from nir_pipeline.core import physical_gate, process_records
    from nir_pipeline.signals import hampel_mask, filter_segments
    from nir_pipeline.simulation import simulate

    checks = []
    def check(name, observed, expected):
        passed = observed == expected
        checks.append({"name": name, "observed": observed,
                       "expected": expected, "passed": bool(passed)})

    def fixture(n=30, level=100.0):
        rows, _ = simulate(config, seed=42, n=max(n, 3), scenarios=("stable",))
        rows = rows[:n]
        for row in rows:
            row.update(tmp117_temp_c=25.0, tmp117_age_ms=100,
                       tmp117_status="OK", tsl2591_status="OK",
                       tsl2591_ch0_raw=12, tsl2591_ch1_raw=4,
                       tsl2591_lux=0.0025)
            for ch in CHANNELS:
                row[f"S{ch}_on"] = level + 7.5
                row[f"S{ch}_dark_pre"] = 7.5
                row[f"S{ch}_dark_post"] = 7.5
        return rows

    def flagged(record, flag):
        return flag in physical_gate(record, config)["frame_reject_reasons"]

    for level, expected in ((4.999, True), (5.0, False), (5.001, False)):
        check(f"weak_{level}_mv", flagged(fixture(1, level)[0], "WEAK_SIGNAL:850"), expected)
    for value, expected in ((1899.999, False), (1900.0, True), (1900.001, True)):
        row = fixture(1)[0]; row["S850_on"] = value
        check(f"saturation_{value}_mv", flagged(row, "SATURATION:850"), expected)
    for value, expected in ((2.999, False), (3.0, False), (3.001, True)):
        row = fixture(1)[0]; row["S850_dark_post"] += value
        check(f"dark_drift_{value}_mv", flagged(row, "DARK_DRIFT:850"), expected)
    for age, expected in ((999, False), (1000, False), (1001, True)):
        row = fixture(1)[0]; row["tmp117_age_ms"] = age
        check(f"temperature_age_{age}_ms", flagged(row, "TEMP_STALE"), expected)
    for temp, expected in ((25.999, False), (26.0, False), (26.001, True)):
        row = fixture(1)[0]; row["tmp117_temp_c"] = temp
        check(f"temperature_{temp}_c", flagged(row, "TEMP_OUT_OF_RANGE"), expected)
    for value, expected in ((1.499, False), (1.5, False), (1.501, True)):
        x = np.full(9, 100.0); x[4] += value
        mask, _ = hampel_mask(x, 5, 3.0, 0.5)
        check(f"hampel_deviation_{value}_mv", bool(mask[4]), expected)
    for count, expected in ((7, "REMEASURE"), (8, "ACCEPTED"), (9, "ACCEPTED")):
        _, groups = process_records(fixture(count), config)
        check(f"constant_group_{count}_frames", groups[0]["group_decision"], expected)
    for count, expected in ((6, "ACCEPTED"), (7, "REMEASURE")):
        rows = fixture()
        for row in rows[:count]: row["S850_on"] = 8.5
        _, groups = process_records(rows, config)
        check(f"rejected_{count}_of_30", groups[0]["group_decision"], expected)
    rows = fixture(); untouched = copy.deepcopy(rows)
    rows[15]["S940_on"] += 30.0; source = copy.deepcopy(rows)
    frames, groups = process_records(rows, config)
    check("processing_preserves_input_records", rows == source, True)
    check("single_channel_spike_rejects_vector", frames[15]["frame_decision"], "REJECT")
    check("single_spike_valid_and_filtered", [groups[0]["n_valid"], groups[0]["n_filtered"]], [29, 25])
    check("no_replacement_at_spike", [frames[15][f"I{ch}_filtered_mv"] for ch in CHANNELS], [None] * 3)
    check("neighbors_keep_without_filter_support", [frames[i]["filter_status"] for i in (14, 16)],
          ["INSUFFICIENT_FILTER_CONTEXT"] * 2)
    _, groups = process_records(untouched, config)
    check("constant_ma3_complete_support", groups[0]["n_filtered"], 28)
    for key in ("dev_ts_ms", "run_order", "source_line"):
        rows = fixture()
        for i, row in enumerate(rows):
            row["source_line"] = i + 2
        for row in rows[15:]: row[key] += 1000 if key == "dev_ts_ms" else 1
        for row in rows:
            for ch in CHANNELS: row[f"I{ch}_mv"] = 100.0
        output = filter_segments(rows, [True] * 30, config)
        check(f"filter_splits_{key}_gap", bool(np.isnan(output[[14, 15]]).all()), True)
    frames, groups = process_records([], config)
    check("empty_input_returns_no_frames_or_groups", [len(frames), len(groups)], [0, 0])
    return {"scope": "Selected deterministic API fixtures; separate from unittest; not exhaustive coverage",
            "n_checks": len(checks), "all_passed": all(r["passed"] for r in checks), "checks": checks}


def core_summary(folder, truth_path):
    frames = read_rows(folder / "processed_signal.csv")
    groups = read_rows(folder / "sample_summary.csv")
    clean = read_rows(folder / "clean_dataset.csv")
    group_counts = []
    for group in groups:
        group_counts.append({"sample_id": group["sample_id"],
            "raw": int(group["n_raw"]), "valid": int(group["n_valid"]),
            "filtered": int(group["n_filtered"]),
            "clean": sum(r["sample_id"] == group["sample_id"] for r in clean),
            "decision": group["group_decision"], "flags": json.loads(group["group_qc_flags"])})
    breakdown = {"frame_reject": sum(r["frame_decision"] == "REJECT" for r in frames),
        "keep_without_filter_support": sum(r["frame_decision"] == "KEEP" and r["filter_status"] != "FILTERED" for r in frames),
        "keep_filtered_in_remeasure_group": sum(r["frame_decision"] == "KEEP" and r["filter_status"] == "FILTERED" and r["group_decision"] == "REMEASURE" for r in frames)}
    targets = {r["run_order"]: r for r in read_rows(truth_path)}
    bias = []
    for scenario in ("stable", "dirty_cuvette", "temperature_shift"):
        selected = [r for r in clean if r["sample_id"].endswith("_" + scenario)]
        if not selected: continue
        per_channel = {}
        for ch in CHANNELS:
            errors = [float(r[f"I{ch}_filtered_mv"]) - float(targets[r["run_order"]][f"I{ch}_true_mv"]) for r in selected]
            per_channel[ch] = {"bias_mv": sum(errors) / len(errors),
                               "rmse_mv": math.sqrt(sum(e * e for e in errors) / len(errors))}
        bias.append({"scenario": scenario, "n_clean": len(selected), "channels": per_channel})
    return {"counts": read_json(folder / "manifest.json")["counts"], "groups": group_counts,
            "excluded_breakdown": breakdown, "accepted_bias_against_simulator_truth": bias,
            "temperature_correction_statuses": sorted({r["temperature_correction_status"] for r in frames})}


def create_plots(output, evidence):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    folder = output / "plots"; folder.mkdir()
    metrics = evidence["basic_benchmark"]["validation"]["stable_rmse_mv"]
    fig, ax = plt.subplots(figsize=(8, 4.4))
    labels = list(metrics); values = [metrics[k] for k in labels]
    ax.bar(labels, values, color="#34799b")
    ax.set(title="Stable validation RMSE: same simulator, shared support",
           xlabel="Temporal filter", ylabel="Pooled RMSE (mV)")
    ax.grid(axis="y", alpha=.2)
    for i, value in enumerate(values): ax.text(i, value, f"{value:.6f}", ha="center", va="bottom")
    fig.text(.02, .015, "Source: comparison/summary.json; validation seeds 2000–2002, 30 frames/scenario. Simulation only.", fontsize=8)
    fig.tight_layout(rect=(0, .055, 1, 1)); fig.savefig(folder / "benchmark_validation.png", dpi=160); plt.close(fig)
    rows = evidence["core"]["accepted_bias_against_simulator_truth"]
    fig, ax = plt.subplots(figsize=(9, 4.8)); x = np.arange(len(rows)); width = .24
    for i, ch in enumerate(CHANNELS):
        ax.bar(x + (i - 1) * width, [r["channels"][ch]["bias_mv"] for r in rows], width, label=ch + " nm")
    ax.set_xticks(x, [r["scenario"] for r in rows]); ax.axhline(0, color="black", linewidth=.7)
    ax.set(title="Bias can remain in frames accepted by current QC",
           xlabel="Simulator scenario", ylabel="Mean filtered error against truth (mV)")
    ax.legend(title="Optical channel"); ax.grid(axis="y", alpha=.2)
    fig.text(.02, .015, "Source: core/clean_dataset.csv joined to raw.truth.csv by run_order; seed 42. Simulation only.", fontsize=8)
    fig.tight_layout(rect=(0, .055, 1, 1)); fig.savefig(folder / "accepted_bias.png", dpi=160); plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, help="New evidence directory; existing paths are refused")
    args = parser.parse_args(argv)
    if Path.cwd().resolve() != ROOT:
        parser.error("Run this script from the repository root")
    output = Path(args.output).resolve()
    try:
        output.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        parser.error("Use a new output path; no files were overwritten")
    (output / "logs").mkdir()
    os.environ["MPLCONFIGDIR"] = str(output / "matplotlib-cache")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["PYTHONOPTIMIZE"] = "0"
    sys.path.insert(0, str(ROOT))
    commands = []
    evidence = {"format_version": 1, "status": "RUNNING", "started_at_utc": utc_now(),
                "data_source": "simulation", "scientifically_validated": False,
                "scope": "Software verification and synthetic experiments; no physical or clinical validation",
                "output_directory": str(output)}
    save_json(output / "report_evidence.json", evidence)
    def run(name, arguments):
        log = output / "logs" / (name + ".log")
        command = {"name": name, "argv": [sys.executable] + list(map(str, arguments)),
                   "cwd": str(ROOT), "log": str(log.relative_to(output)), "started_at_utc": utc_now()}
        commands.append(command); save_json(output / "commands.json", commands)
        print("Running:", name, flush=True)
        with log.open("w", encoding="utf-8") as stream:
            result = subprocess.run(command["argv"], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        command.update(returncode=result.returncode, finished_at_utc=utc_now())
        save_json(output / "commands.json", commands)
        if result.returncode:
            raise RuntimeError(f"{name} failed with exit code {result.returncode}; see {log}")

    try:
        from nir_pipeline.config import load_config
        from nir_pipeline.provenance import code_identity, environment
        evidence["environment"] = environment()
        evidence["identity_before"] = {**code_identity(), "additional_sha256": extra_identity()}
        save_json(output / "report_evidence.json", evidence)
        config = load_config(ROOT / "calibration_config.json")
        if config["status"] != "PROVISIONAL" or config["hardware"]["verified"]:
            raise RuntimeError("This rehearsal documents provisional thresholds and unverified hardware")
        if config["filter"]["method"] != "moving_average" or config["filter"]["ma_window"] != 3:
            raise RuntimeError("This report rehearsal expects the MA3 operating baseline")
        if config["temperature"]["compensation_enabled"] or config["optical_reference"]["enabled"]:
            raise RuntimeError("This report rehearsal expects conditional models disabled in the baseline")
        cfg = ROOT / "calibration_config.json"
        run("pip-check", ["-m", "pip", "check"])
        run("tests", ["-m", "unittest", "discover", "-s", "tests", "-v"])
        evidence["tests"] = parse_tests((output / "logs/tests.log").read_text())
        if not evidence["tests"]["ok"] or not evidence["tests"]["tests_run"] or evidence["tests"]["skipped"]:
            raise RuntimeError("Suite did not complete with OK and zero skips; inspect tests.log")
        run("generate", ["generate_fake_data.py", "--config", cfg, "--output", output / "raw.csv", "--seed", 42, "--n", 30])
        run("validate", ["signal_processing.py", "--input", output / "raw.csv", "--config", cfg, "--data-source", "simulation", "--validate-only"])
        run("core", ["signal_processing.py", "--input", output / "raw.csv", "--config", cfg, "--output", output / "core", "--data-source", "simulation", "--plots"])
        run("repeat-generate", ["generate_fake_data.py", "--config", cfg, "--output", output / "repeatability/raw.csv", "--seed", 42, "--n", 30])
        run("comparison", ["scripts/compare_filters.py", "--config", cfg, "--output", output / "comparison", "--seed", 1000, "--trials", 3, "--n", 30, "--validation-seed", 2000, "--validation-trials", 3])
        for command, n in (("filters", 60), ("fault-sweep", 30), ("threshold-sweep", 30), ("ablation", 30)):
            arguments = ["scripts/research_study.py", "--config", cfg, "--output", output / ("research-" + command), "--seed", 1000, "--trials", 3, "--n", n, command]
            if command == "filters": arguments += ["--validation-seed", 2000]
            run("research-" + command, arguments)
        run("burst", ["scripts/process_mains.py", "--config", cfg, "--simulate", "--data-source", "simulation", "--seed", 42, "--spike", "--plots", "--output", output / "burst"])
        run("temperature-generate", ["generate_fake_data.py", "--config", cfg, "--temperature-calibration", "--output", output / "temperature.csv", "--seed", 42, "--n", 30])
        run("temperature-input-qc", ["signal_processing.py", "--input", output / "temperature.csv", "--config", cfg, "--output", output / "temperature-input-qc", "--data-source", "simulation"])
        run("temperature-fit", ["scripts/characterize_signal.py", "--input", output / "temperature.csv", "--config", cfg, "--mode", "temperature", "--data-source", "simulation", "--same-optical-sample", "--output", output / "temp-config.json"])
        run("temperature-core", ["signal_processing.py", "--input", output / "temperature.csv", "--config", output / "temp-config.json", "--acquisition-config", cfg, "--output", output / "temperature-core", "--data-source", "simulation"])
        run("clean-generate", ["generate_fake_data.py", "--config", cfg, "--fixed-optics", "--scenarios", "stable", "--output", output / "clean.csv", "--seed", 42, "--n", 30])
        run("clean-input-qc", ["signal_processing.py", "--input", output / "clean.csv", "--config", cfg, "--output", output / "clean-input-qc", "--data-source", "simulation"])
        run("optical-fit", ["scripts/characterize_signal.py", "--input", output / "clean.csv", "--config", cfg, "--mode", "optical-reference", "--data-source", "simulation", "--same-optical-sample", "--output", output / "optical-config.json"])
        run("dirty-generate", ["generate_fake_data.py", "--config", output / "optical-config.json", "--fixed-optics", "--scenarios", "stable", "dirty_cuvette", "--output", output / "dirty.csv", "--seed", 42, "--n", 30])
        run("optical-core", ["signal_processing.py", "--input", output / "dirty.csv", "--config", output / "optical-config.json", "--output", output / "optical-core", "--data-source", "simulation"])
        run("channel-thresholds", ["scripts/research_study.py", "--config", cfg, "--output", output / "channel-thresholds", "--seed", 1000, "--trials", 3, "--n", 30, "channel-thresholds", "--input", output / "clean.csv", "--sample", "SIM_01_S_00_stable", "--data-source", "simulation"])

        boundaries = boundary_checks(config)
        save_json(output / "boundary_checks.json", boundaries)
        if not boundaries["all_passed"]:
            raise RuntimeError("A selected boundary/invariant fixture failed; see boundary_checks.json")
        evidence["boundary_checks"] = {k: boundaries[k] for k in ("scope", "n_checks", "all_passed")}
        evidence["core"] = core_summary(output / "core", output / "raw.truth.csv")
        evidence["basic_benchmark"] = read_json(output / "comparison/summary.json")
        evidence["extended_benchmark"] = read_json(output / "research-filters/summary.json")
        expected_counts = {"processed_signal.csv": 570, "sample_summary.csv": 19,
            "invalid_records.csv": 0, "clean_dataset.csv": 184, "rejected_log.csv": 386,
            "frame_keep": 354, "frame_reject": 216, "groups_accepted": 7}
        rehearsal_checks = {"baseline_counts_match_declared_fixture": evidence["core"]["counts"] == expected_counts,
            "baseline_temperature_compensation_disabled": evidence["core"]["temperature_correction_statuses"] == ["DISABLED"]}
        basic = evidence["basic_benchmark"]
        rehearsal_checks["basic_selection_frozen"] = basic["recommended_for_stationary_simulation"] == basic["validation"]["selected_method_from_development"]
        rehearsal_checks["basic_seeds_disjoint"] = not bool(set(basic["seeds"]) & set(basic["validation"]["seeds"]))
        extended = evidence["extended_benchmark"]
        rehearsal_checks["extended_selection_frozen"] = extended["development"]["recommended"] == extended["validation"]["selected_from_development"]
        for split, values in (("development", extended["development"]), ("validation", extended["validation"]["summary"])):
            rehearsal_checks[f"extended_{split}_metrics_present_and_finite"] = all(
                isinstance(value, (float, int)) and math.isfinite(value)
                for metrics in values["per_filter"].values() for value in metrics.values())
        evidence["rehearsal_checks"] = rehearsal_checks
        if not all(rehearsal_checks.values()):
            raise RuntimeError("A report-fixture consistency check failed; inspect actual values in report_evidence.json")
        evidence["research"] = {name: {"metrics_rows": len(read_rows(output / ("research-" + name) / "metrics.csv")),
                                             "summary": read_json(output / ("research-" + name) / "summary.json")}
                                for name in ("fault-sweep", "threshold-sweep", "ablation")}
        evidence["optional"] = {
            "burst_manifest": read_json(output / "burst/manifest.json"),
            "burst_summary": read_rows(output / "burst/burst_summary.csv"),
            "phase_intensity_summary": read_rows(output / "burst/phase_intensity_summary.csv"),
            "temperature_fit": read_json(output / "temp-config.fit.json"),
            "temperature_core_counts": read_json(output / "temperature-core/manifest.json")["counts"],
            "optical_fit": read_json(output / "optical-config.fit.json"),
            "optical_groups": read_rows(output / "optical-core/sample_summary.csv"),
            "channel_thresholds": read_json(output / "channel-thresholds/summary.json")}
        hash_checks = []
        def same_hash(label, path, expected):
            actual = digest(path)
            hash_checks.append({"name": label, "path": str(path.relative_to(output)) if path.is_relative_to(output) else str(path),
                                "expected": expected, "observed": actual, "passed": actual == expected})
        configs_by_folder = {"core": cfg, "temperature-input-qc": cfg,
            "temperature-core": output / "temp-config.json", "clean-input-qc": cfg,
            "optical-core": output / "optical-config.json", "burst": cfg}
        for folder in ("core", "temperature-input-qc", "temperature-core", "clean-input-qc", "optical-core", "burst"):
            manifest = read_json(output / folder / "manifest.json")
            for name, expected in manifest["output_sha256"].items():
                same_hash(folder + "/" + name, output / folder / name, expected)
            if folder != "burst":
                same_hash(folder + " input", Path(manifest["input_path"]), manifest["input_sha256"])
                if manifest.get("acquisition_config_sha256"):
                    same_hash(folder + " acquisition configuration", cfg, manifest["acquisition_config_sha256"])
            else:
                same_hash("burst input", output / "burst/raw_burst.csv", manifest["input_sha256"])
            same_hash(folder + " configuration", configs_by_folder[folder], manifest["config_sha256"])
        for folder in ("comparison", "research-filters", "research-fault-sweep", "research-threshold-sweep", "research-ablation"):
            same_hash(folder + "/metrics.csv", output / folder / "metrics.csv", read_json(output / folder / "summary.json")["metrics_sha256"])
        for stem in ("raw", "temperature", "clean", "dirty"):
            metadata = read_json(output / (stem + ".simulation.json"))
            same_hash(stem + " observations", output / (stem + ".csv"), metadata["raw_sha256"])
            same_hash(stem + " truth", output / (stem + ".truth.csv"), metadata["truth_sha256"])
        for suffix in ("csv", "truth.csv"):
            same_hash("repeatability/raw." + suffix, output / ("repeatability/raw." + suffix), digest(output / ("raw." + suffix)))
        evidence["hash_checks"] = {"n_checks": len(hash_checks), "all_passed": all(r["passed"] for r in hash_checks), "checks": hash_checks}
        if not evidence["hash_checks"]["all_passed"]:
            raise RuntimeError("An artifact or repeatability hash check failed")
        breakdown = evidence["core"]["excluded_breakdown"]
        if sum(breakdown.values()) != evidence["core"]["counts"]["rejected_log.csv"]:
            raise RuntimeError("Excluded-frame accounting does not reconcile")
        create_plots(output, evidence)
        evidence["identity_after"] = {**code_identity(), "additional_sha256": extra_identity()}
        if evidence["identity_before"] != evidence["identity_after"]:
            raise RuntimeError("Source, configuration, tests, or runner changed during this rehearsal")
        evidence.update(status="READY", finished_at_utc=utc_now(), commands_completed=len(commands))
        evidence["artifact_sha256"] = {str(p.relative_to(output)): digest(p) for p in sorted(output.rglob("*"))
                                       if p.is_file() and p.name not in {"report_evidence.json", "READY.json", "FAILED.json"}
                                       and "matplotlib-cache" not in p.parts}
        save_json(output / "report_evidence.json", evidence)
        save_json(output / "READY.json", {"status": "READY", "scientifically_validated": False,
            "report_evidence_sha256": digest(output / "report_evidence.json"),
            "finished_at_utc": evidence["finished_at_utc"], "commands_completed": len(commands),
            "tests": evidence["tests"], "core_counts": evidence["core"]["counts"]})
        print("READY: software rehearsal completed; simulation only.")
        print("Evidence:", output)
        return 0
    except BaseException as error:
        failure = {"status": "FAILED", "failed_at_utc": utc_now(),
                   "error_type": type(error).__name__, "error": str(error)}
        (output / "logs/harness-error.log").write_text(traceback.format_exc(), encoding="utf-8")
        if (output / "logs/tests.log").is_file():
            evidence["tests"] = parse_tests((output / "logs/tests.log").read_text())
        try:
            from nir_pipeline.provenance import code_identity
            evidence["identity_after"] = {**code_identity(), "additional_sha256": extra_identity()}
        except Exception as identity_error:
            evidence["identity_after_error"] = str(identity_error)
        evidence.update(failure)
        save_json(output / "report_evidence.json", evidence)
        save_json(output / "FAILED.json", failure)
        print("FAILED:", error, file=sys.stderr)
        print("Logs retained at:", output, file=sys.stderr)
        return 130 if isinstance(error, KeyboardInterrupt) else 1


if __name__ == "__main__":
    raise SystemExit(main())
