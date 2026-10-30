#!/usr/bin/env python3
"""Verify the single study output using current source, inputs and frozen models."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from glucose_ce.data import arrays, load_samples, partition
from glucose_ce.io import sha256, write_json
from glucose_ce.metrics import cluster_bootstrap, errors
from glucose_ce.models import candidates, payload_bytes, predict_export
from glucose_ce.paired import paired_cluster_bootstrap
from glucose_ce.spectrum_diagnostic import load_full_spectra
from glucose_ce.study import canonical_affine_recommendation
from glucose_ce.temperature import predict_temperature

ALGORITHMS = ("ols", "ridge", "pls", "svr_rbf", "ols_temperature")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def _check_error_rows(rows, prediction, reference):
    np.testing.assert_allclose(
        [float(row["estimated_glucose_mg_dl"]) for row in rows], prediction,
        rtol=1e-10, atol=1e-7,
    )
    for row, value, truth in zip(rows, prediction, reference):
        assert np.isclose(float(row["absolute_error_mg_dl"]), abs(value-truth), rtol=1e-10, atol=1e-7)
        assert (row["relative_error_percent"] == "") == bool(truth == 0)
        if truth > 0:
            assert np.isclose(float(row["relative_error_percent"]), 100*abs(value-truth)/truth, rtol=1e-10, atol=1e-7)


def _verify_tuning(out, config):
    audit = read_csv(out / "all_tuning_candidates.csv")
    expected = {
        (name, json.dumps(parameters, sort_keys=True))
        for name, parameters in candidates(config)
    }
    recorded = {(row["algorithm"], json.dumps(json.loads(row["parameters_json"]), sort_keys=True)) for row in audit}
    assert len(audit) == len(expected) and recorded == expected, "Incomplete or duplicate tuning grid"
    # Validate recorded tuning calculations without fitting or executing a second study.
    for row in audit:
        q = (float(row["rmse_mg_dl"]) + float(row["mae_mg_dl"]) + abs(float(row["bias_mg_dl"]))
             + float(row["group_rmse_p90_mg_dl"])) / 4
        assert np.isclose(q, float(row["score_mg_dl"]), rtol=1e-12, atol=1e-10)
        expected_id = row["algorithm"] + ":" + json.dumps(json.loads(row["parameters_json"]), sort_keys=True)
        assert row["candidate_id"] == expected_id
    comparison = read_csv(out / "algorithm_comparison.csv")
    assert {row["algorithm"] for row in comparison} == set(ALGORITHMS[:-1])
    assert len(comparison) == 4
    for row in comparison:
        same_family = [candidate for candidate in audit if candidate["algorithm"] == row["algorithm"]]
        best = min(same_family, key=lambda candidate: (
            float(candidate["score_mg_dl"]), int(candidate["payload_float32_bytes"]), candidate["candidate_id"],
        ))
        assert json.loads(row["parameters_json"]) == json.loads(best["parameters_json"])
        assert np.isclose(float(row["score_mg_dl"]), float(best["score_mg_dl"]), rtol=1e-10, atol=1e-7)
    return comparison


def verify(root: Path, out: Path):
    root, out = Path(root).resolve(), Path(out).resolve()
    manifest = read(out / "manifest.json")
    assert manifest["protocol_kind"] == "single_run_study"
    config = read(root / "config/study.json")
    required_inputs = {"config/study.json", "data/reference/samples.csv",
                       "data/reference/full_spectra.npz", "data/reference/full_spectra_metadata.json"}
    assert required_inputs <= set(manifest["input_sha256"]), "Required runtime input absent from manifest"
    for name, digest in manifest["input_sha256"].items():
        assert sha256(root / name) == digest, f"Changed input: {name}"
    for name, digest in manifest["artifact_sha256"].items():
        assert sha256(out / name) == digest, f"Changed result: {name}"
    module_names = {str(path.relative_to(root)) for path in (root / "src/glucose_ce").glob("*.py")}
    assert module_names <= set(manifest["code_sha256"]), "Current source module absent from manifest"
    for name, digest in manifest["code_sha256"].items():
        assert sha256(root / name) == digest, f"Changed source: {name}"
    receipt_name = manifest.get("verification_receipt", "verification.json")
    assert not Path(receipt_name).is_absolute() and ".." not in Path(receipt_name).parts
    assert receipt_name not in manifest["artifact_sha256"], "Verification receipt cannot hash itself"
    actual = {str(path.relative_to(out)) for path in out.rglob("*") if path.is_file()}
    allowed = set(manifest["artifact_sha256"]) | {"manifest.json"}
    if (out / receipt_name).is_file():
        allowed.add(receipt_name)
    assert actual == allowed, "Unlisted or missing generated files"

    splits = partition(load_samples(root / "data/reference/samples.csv"), config)
    _, fit_y, _ = arrays(splits["fit"])
    test_x, test_y, groups = arrays(splits["test"])
    baseline = np.full(len(test_y), float(np.mean(fit_y)))
    protocol, decision = read(out / "protocol.json"), read(out / "decision.json")
    assert protocol["test_metrics_used_for_model_choice"] is False
    assert protocol["config"] == config
    assert set(protocol["frozen_models"]) == set(ALGORITHMS)
    comparison = _verify_tuning(out, config)
    reconstructed = canonical_affine_recommendation(
        decision["tuning_rows"], config["selection"], config["selection"]["hyperparameter_count"],
    )
    for key, value in reconstructed.items():
        assert decision[key] == value, key
    assert {row["algorithm"] for row in decision["tuning_rows"]} == set(ALGORITHMS[:-1])
    for row in decision["tuning_rows"]:
        corresponding = next(r for r in comparison if r["algorithm"] == row["algorithm"])
        assert row["parameters"] == json.loads(corresponding["parameters_json"])
        assert np.isclose(row["score_mg_dl"], float(corresponding["score_mg_dl"]), rtol=1e-10, atol=1e-7)
        assert row["payload_float32_bytes"] == int(corresponding["payload_float32_bytes"])

    predictions = {}
    for name in ALGORITHMS:
        artifact = read(out / f"models/{name}.json")
        model_hash = sha256(out / f"models/{name}.json")
        assert model_hash == protocol["frozen_models"][name]
        assert artifact["training"]["fit_sample_ids"] == [row["sample_id"] for row in splits["fit"]]
        if name == "ols_temperature":
            prediction = predict_temperature(artifact, splits["test"])
            observed = [float(row["temperature_c"]) for row in splits["fit"] if row["temperature_c"]]
            assert artifact["temperature_imputation"]["median_c"] == float(np.median(observed))
            assert artifact["temperature_imputation"]["fit_missing_n"] == len(splits["fit"]) - len(observed)
        else:
            comparison_row = next(row for row in comparison if row["algorithm"] == name)
            assert artifact["parameters"] == json.loads(comparison_row["parameters_json"])
            assert payload_bytes(artifact) == int(comparison_row["payload_float32_bytes"])
            prediction = predict_export(artifact, test_x)
        predictions[name] = prediction
        assert errors(test_y, prediction) == read(out / f"test_metrics_{name}.json")
        rows = read_csv(out / f"glucose_estimates_{name}.csv")
        assert [row["sample_id"] for row in rows] == [row["sample_id"] for row in splits["test"]]
        assert {row["model_sha256"] for row in rows} == {model_hash}
        _check_error_rows(rows, prediction, test_y)
        example = read(out / f"worked_example_{name}.json")
        assert example["sample_id"] == rows[0]["sample_id"]
        np.testing.assert_allclose(example["estimated_glucose_mg_dl"], prediction[0], rtol=0, atol=1e-7)
        expected_paired = paired_cluster_bootstrap(
            test_y, prediction, baseline, groups, seed=config["seed"],
            repetitions=config["uncertainty"]["bootstrap_groups"],
        )
        assert read(out / f"paired_baseline_{name}.json") == expected_paired
        assert read(out / f"uncertainty_{name}.json") == cluster_bootstrap(
            test_y, prediction, groups, seed=config["seed"],
            repetitions=config["uncertainty"]["bootstrap_groups"],
        )
    summary_rows = read_csv(out / "test_comparison.csv")
    assert len(summary_rows) == len(ALGORITHMS) + 1
    assert {row["algorithm"] for row in summary_rows} == set(ALGORITHMS) | {"fit_mean_baseline"}
    for row in summary_rows:
        name = row["algorithm"]
        metric = errors(test_y, predictions[name] if name in predictions else baseline)
        for key in ("mae_mg_dl", "rmse_mg_dl", "bias_mg_dl", "mard_percent"):
            assert np.isclose(float(row[key]), metric[key], rtol=1e-10, atol=1e-7)
        for key in ("n", "mard_n", "mard_excluded_zero_reference_n", "negative_prediction_n"):
            assert int(row[key]) == metric[key]
    assert read(out / "paired_temperature_vs_ols.json") == paired_cluster_bootstrap(
        test_y, predictions["ols_temperature"], predictions["ols"], groups,
        seed=config["seed"], repetitions=config["uncertainty"]["bootstrap_groups"],
    )

    kernel = read_csv(out / "worked_example_svr_rbf_kernel.csv")
    svr = read(out / "models/svr_rbf.json")
    example = read(out / "worked_example_svr_rbf.json")
    assert len(kernel) == len(svr["support_vectors"]) == len(svr["dual_weights"])
    z = (np.asarray(example["input_values_used"]) - svr["mean"]) / svr["scale"]
    distances = np.sum((np.asarray(svr["support_vectors"]) - z)**2, axis=1)
    kernels = np.exp(-svr["gamma"] * distances)
    np.testing.assert_array_equal([float(row["squared_distance"]) for row in kernel], distances)
    np.testing.assert_array_equal([float(row["kernel"]) for row in kernel], kernels)
    np.testing.assert_array_equal([float(row["product_mg_dl"]) for row in kernel], kernels * svr["dual_weights"])
    np.testing.assert_allclose(
        sum(float(row["product_mg_dl"]) for row in kernel) + svr["intercept_mg_dl"],
        predictions["svr_rbf"][0], rtol=0, atol=1e-7,
    )

    spectra, sample_ids, _, _, _ = load_full_spectra(root)
    full_freeze = read(out / "full_spectrum/frozen_diagnostic.json")
    assert full_freeze["test_used_for_component_selection"] is False
    assert full_freeze["purpose"] == "diagnostic_only_not_selection"
    assert full_freeze["fit_sample_ids"] == [row["sample_id"] for row in splits["fit"]]
    assert full_freeze["model_sha256"] == sha256(out / "full_spectrum/frozen_model.npz")
    with np.load(out / "full_spectrum/frozen_model.npz", allow_pickle=False) as model:
        index = {sample_id: i for i, sample_id in enumerate(sample_ids)}
        full_test = spectra[[index[row["sample_id"]] for row in splits["test"]]]
        full_prediction = full_test @ model["weights"] + float(model["intercept_mg_dl"])
    full_rows = read_csv(out / "full_spectrum/glucose_estimates.csv")
    assert [row["sample_id"] for row in full_rows] == [row["sample_id"] for row in splits["test"]]
    assert {row["model_sha256"] for row in full_rows} == {full_freeze["model_sha256"]}
    _check_error_rows(full_rows, full_prediction, test_y)
    np.testing.assert_array_equal([float(row["reference_glucose_mg_dl"]) for row in full_rows], test_y)
    assert errors(test_y, full_prediction) == read(out / "full_spectrum/test_metrics.json")["diagnostic"]
    assert read(out / "full_spectrum/paired_baseline.json") == paired_cluster_bootstrap(
        test_y, full_prediction, baseline, groups, seed=config["seed"],
        repetitions=config["full_spectrum"]["bootstrap_repetitions"],
    )

    test_receipt = None
    if (out / "pytest.xml").exists():
        suites = ET.parse(out / "pytest.xml").getroot()
        test_receipt = {key: sum(int(suite.attrib.get(key, 0)) for suite in suites.iter("testsuite"))
                        for key in ("tests", "errors", "failures", "skipped")}
        assert test_receipt["tests"] > 0 and test_receipt["errors"] == test_receipt["failures"] == 0
    return {
        "passed": True, "protocol": "single_run_study", "test_rows_per_model": len(test_y),
        "models": [*predictions, "pls_full_spectrum_diagnostic"],
        "canonical_implementation": decision["canonical_implementation"],
        "model_sha256": sha256(out / f"models/{decision['canonical_implementation']}.json"),
        "checks": ["current source and input hashes", "one generated artifact set",
                   "complete fit/tune grid and tolerance-based selection",
                   "fit provenance and fit-only temperature median", "all prediction CSVs and metrics",
                   "group bootstrap and paired baseline intervals", "complete SVR kernel example",
                   "full-spectrum diagnostic model and estimates"],
        "pytest": test_receipt,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=ROOT / "results/run")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    result = verify(ROOT, args.results.resolve())
    if args.receipt:
        write_json(args.receipt, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
