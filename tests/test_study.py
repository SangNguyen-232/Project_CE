"""One self-contained study: fit-only calibration, freeze, complete reporting."""
import csv
import json
import os
from pathlib import Path

import numpy as np
import pytest

from glucose_ce.data import arrays, load_samples, partition
from glucose_ce.io import sha256
from glucose_ce.models import predict_export
import glucose_ce.study as study


ROOT = Path(__file__).resolve().parents[1]
ALGORITHMS = ["ols", "ridge", "pls", "svr_rbf", "ols_temperature"]


def _policy():
    return {"near_best_fraction": .05, "score_tie_atol_mg_dl": 1e-8, "score_tie_rtol": 1e-10}


def _complexity():
    return {"ols": 0, "ridge": 1, "pls": 1, "svr_rbf": 3}


def _json(path):
    return json.loads(path.read_text())


def _csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_rounding_tie_prefers_affine_implementation_without_hyperparameters():
    rows = [
        {"algorithm": "pls", "score_mg_dl": 265.0, "payload_float32_bytes": 16},
        {"algorithm": "ols", "score_mg_dl": 265.0 + 1e-13, "payload_float32_bytes": 16},
        {"algorithm": "ridge", "score_mg_dl": 265.03, "payload_float32_bytes": 16},
    ]
    result = study.canonical_affine_recommendation(rows, _policy(), _complexity())
    assert result["canonical_implementation"] == "ols"
    assert set(result["numerically_tied_algorithms"]) == {"ols", "pls"}


def test_scores_outside_numeric_tolerance_are_not_ties():
    rows = [
        {"algorithm": "pls", "score_mg_dl": 100.0, "payload_float32_bytes": 16},
        {"algorithm": "ols", "score_mg_dl": 100.001, "payload_float32_bytes": 16},
    ]
    result = study.canonical_affine_recommendation(rows, _policy(), _complexity())
    assert result["canonical_implementation"] == "pls"
    assert result["numerically_tied_algorithms"] == ["pls"]


def test_small_payload_cannot_win_outside_tune_quality_envelope():
    rows = [
        {"algorithm": "svr_rbf", "score_mg_dl": 100.0, "payload_float32_bytes": 3120},
        {"algorithm": "ols", "score_mg_dl": 106.0, "payload_float32_bytes": 16},
    ]
    result = study.canonical_affine_recommendation(rows, _policy(), _complexity())
    assert result["canonical_implementation"] == "svr_rbf"
    assert result["recommended_family"] == "rbf_kernel_regression"


def test_all_reference_rows_retained_in_disjoint_composition_groups():
    rows = load_samples(ROOT / "data/reference/samples.csv")
    config = _json(ROOT / "config/study.json")
    splits = partition(rows, config)
    assert {name: len(batch) for name, batch in splits.items()} == {"fit": 197, "tune": 76, "test": 120}
    assert sum(map(len, splits.values())) == len(rows) == 393
    assert {r["sample_id"] for batch in splits.values() for r in batch} == {r["sample_id"] for r in rows}
    groups = {name: {r["group_id"] for r in batch} for name, batch in splits.items()}
    for a, b in (("fit", "tune"), ("fit", "test"), ("tune", "test")):
        assert not groups[a] & groups[b]
    assert partition(rows, config) == splits


@pytest.fixture(scope="module")
def completed(tmp_path_factory):
    # The one-shot project runner supplies its completed science output. Tests
    # inspect that same run instead of invoking a second complete pipeline.
    supplied = os.environ.get("GLUCOSE_CE_RESULTS")
    out = Path(supplied).resolve() if supplied else tmp_path_factory.mktemp("single-study") / "run"
    config = _json(ROOT / "config/study.json")
    splits = partition(load_samples(ROOT / "data/reference/samples.csv"), config)
    protected = [p for p in (ROOT / "data").rglob("*") if p.is_file()]
    protected.append(ROOT / "config/study.json")
    before = {str(p): sha256(p) for p in protected}
    summary = None if supplied else study.run_study(ROOT, out)
    assert (out / "manifest.json").is_file()
    assert {str(p): sha256(p) for p in protected} == before
    return out, summary, config, splits


def test_every_model_is_frozen_before_test_evaluation_and_all_fits_use_fit_only(tmp_path, monkeypatch):
    config = _json(ROOT / "config/study.json")
    splits = partition(load_samples(ROOT / "data/reference/samples.csv"), config)
    fit_x, fit_y, _ = arrays(splits["fit"])
    fitted = []
    original_fit = study.fit_model

    def require_fit_only(name, params, x, y):
        np.testing.assert_array_equal(x, fit_x)
        np.testing.assert_array_equal(y, fit_y)
        fitted.append((name, dict(params)))
        return original_fit(name, params, x, y)

    class FrozenBeforeEvaluation(Exception):
        pass

    def stop_at_first_evaluation(*args, **kwargs):
        destination = args[0]
        assert (destination / "decision.json").is_file()
        protocol = _json(destination / "protocol.json")
        assert protocol["test_metrics_used_for_model_choice"] is False
        assert set(protocol["frozen_models"]) == set(ALGORITHMS)
        for name, digest in protocol["frozen_models"].items():
            assert sha256(destination / "models" / f"{name}.json") == digest
        assert len(fitted) == 29
        raise FrozenBeforeEvaluation

    monkeypatch.setattr(study, "fit_model", require_fit_only)
    monkeypatch.setattr(study, "_evaluate", stop_at_first_evaluation)
    with pytest.raises(FrozenBeforeEvaluation):
        study.run_study(ROOT, tmp_path / "partial-freeze-check")


def test_one_run_calibrates_all_grid_candidates_then_selects_from_tune(completed):
    out, _, config, _ = completed
    audit = _csv(out / "all_tuning_candidates.csv")
    comparison = _csv(out / "algorithm_comparison.csv")
    assert len(audit) == 29
    assert {r["algorithm"] for r in audit} == set(ALGORITHMS[:4])
    assert len(comparison) == 4
    for row in comparison:
        algorithm = row["algorithm"]
        choices = [r for r in audit if r["algorithm"] == algorithm]
        assert float(row["score_mg_dl"]) == min(float(r["score_mg_dl"]) for r in choices)
        model = _json(out / "models" / f"{algorithm}.json")
        parameters = json.loads(row["parameters_json"]) if "parameters_json" in row else row["parameters"]
        assert model["parameters"] == parameters
    decision = _json(out / "decision.json")
    assert decision["canonical_implementation"] == "ols"
    assert decision["temperature_and_full_spectrum_used_for_recommendation"] is False
    assert config["selection"]["score_tie_atol_mg_dl"] > 0


def test_all_methods_have_aligned_predictions_metrics_bootstraps_and_examples(completed):
    out, _, _, splits = completed
    expected_rows = splits["test"]
    fit_ids = [r["sample_id"] for r in splits["fit"]]
    for algorithm in ALGORITHMS:
        estimates = _csv(out / f"glucose_estimates_{algorithm}.csv")
        artifact = _json(out / "models" / f"{algorithm}.json")
        assert artifact["training"]["fit_sample_ids"] == fit_ids
        median = artifact.get("temperature_imputation", {}).get("median_c")
        matrix = np.asarray([[float(r[k]) if r[k] != "" else median for k in artifact["features"]] for r in estimates])
        predicted = predict_export(artifact, matrix)
        actual = np.asarray([float(r["glucose_mg_dl"]) for r in expected_rows])
        assert [r["sample_id"] for r in estimates] == [r["sample_id"] for r in expected_rows]
        np.testing.assert_array_equal(predicted, [float(r["estimated_glucose_mg_dl"]) for r in estimates])
        assert {r["model_sha256"] for r in estimates} == {sha256(out / "models" / f"{algorithm}.json")}
        assert {r["used_for_reselection"] for r in estimates} == {"False"}
        metric = _json(out / f"test_metrics_{algorithm}.json")
        assert metric["n"] == 120
        assert metric["mard_n"] == 87
        assert metric["mard_excluded_zero_reference_n"] == 33
        assert metric["mae_mg_dl"] == pytest.approx(np.mean(np.abs(predicted-actual)), abs=1e-10)
        assert metric["rmse_mg_dl"] == pytest.approx(np.sqrt(np.mean((predicted-actual)**2)), abs=1e-10)
        assert metric["bias_mg_dl"] == pytest.approx(np.mean(predicted-actual), abs=1e-10)
        positive = actual > 0
        assert metric["mard_percent"] == pytest.approx(100*np.mean(np.abs(predicted[positive]-actual[positive])/actual[positive]), abs=1e-10)
        for row, value in zip(estimates, actual):
            if value == 0:
                assert row["relative_error_percent"] == ""
        uncertainty = _json(out / f"uncertainty_{algorithm}.json")
        paired = _json(out / f"paired_baseline_{algorithm}.json")
        assert uncertainty["groups"] == paired["n_groups"] == 35
        assert uncertainty["repetitions"] == paired["repetitions"] == 1000
        example = _json(out / f"worked_example_{algorithm}.json")
        assert example["sample_id"] == "test-0001"
        assert example["estimated_glucose_mg_dl"] == pytest.approx(predicted[0], abs=1e-8)


def test_svr_example_records_every_distance_kernel_and_weight_product(completed):
    out, _, _, _ = completed
    rows = _csv(out / "worked_example_svr_rbf_kernel.csv")
    model = _json(out / "models/svr_rbf.json")
    example = _json(out / "worked_example_svr_rbf.json")
    assert len(rows) == len(model["support_vectors"]) == len(model["dual_weights"]) == 193
    z = (np.asarray(example["input_values_used"])-model["mean"])/model["scale"]
    support = np.asarray(model["support_vectors"])
    distance = np.sum((support-z)**2, axis=1)
    kernel = np.exp(-model["gamma"]*distance)
    products = kernel*np.asarray(model["dual_weights"])
    np.testing.assert_array_equal(distance, [float(r["squared_distance"]) for r in rows])
    np.testing.assert_array_equal(kernel, [float(r["kernel"]) for r in rows])
    np.testing.assert_array_equal(products, [float(r["product_mg_dl"]) for r in rows])
    assert model["intercept_mg_dl"]+sum(products) == pytest.approx(example["estimated_glucose_mg_dl"], abs=1e-8)


def test_temperature_uses_fit_median_and_marks_missing_values_without_dropping_rows(completed):
    out, _, _, splits = completed
    calibration = _json(out / "temperature_calibration.json")
    median = np.median([float(r["temperature_c"]) for r in splits["fit"] if r["temperature_c"]])
    assert calibration["imputation"]["median_c"] == median
    assert calibration["missing_rows_by_split"] == {k: sum(not r["temperature_c"] for r in batch) for k, batch in splits.items()}
    estimates = _csv(out / "glucose_estimates_ols_temperature.csv")
    assert sum(r["temperature_imputed"] == "True" for r in estimates) == 6
    assert all((r["temperature_imputed"] == "True") == (r["temperature_c"] == "") for r in estimates)
    assert "not measured by TMP117" in calibration["sensor_provenance"]
    model = _json(out / "models/ols_temperature.json")
    assert len(model["weights"]) == 4
    assert model["deployment_payload_float32_bytes"] == 24


def test_sparse_reference_band_reports_three_rows_and_one_group(completed):
    out, _, _, _ = completed
    strata = _csv(out / "test_condition_comparison.csv")
    for algorithm in ALGORITHMS:
        record = next(r for r in strata if r["algorithm"] == algorithm and r["condition"] == "reference_glucose_mg_dl" and r["value"] == "[70,180)")
        assert int(record["n"]) == 3
        assert int(record["n_groups"]) == 1


def test_manifest_covers_all_nested_products_and_full_spectrum_stays_diagnostic(completed):
    out, _, _, _ = completed
    manifest = _json(out / "manifest.json")
    assert manifest["protocol_kind"] == "single_run_study"
    files = {str(p.relative_to(out)) for p in out.rglob("*") if p.is_file() and p.name != "manifest.json"}
    assert set(manifest["artifact_sha256"]) <= files
    for path, digest in manifest["artifact_sha256"].items():
        assert sha256(out / path) == digest
    assert "full_spectrum/frozen_model.npz" in manifest["artifact_sha256"]
    frozen = _json(out / "full_spectrum/frozen_diagnostic.json")
    assert frozen["purpose"] == "diagnostic_only_not_selection"
    assert frozen["test_used_for_component_selection"] is False
    assert frozen["paper_replication"] is False
    assert len(_csv(out / "full_spectrum/glucose_estimates.csv")) == 120
    assert (out / "full_spectrum/paired_baseline.json").is_file()

    # The pipeline must not merge a later run into an existing output set.
    with pytest.raises(ValueError, match="must be empty"):
        study.run_study(ROOT, out)
