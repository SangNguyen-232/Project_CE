"""Fit-only median imputation and portable temperature-model correctness."""
import copy
import json
from pathlib import Path

import numpy as np
import pytest

from glucose_ce.data import FEATURES, load_samples, partition
from glucose_ce.models import predict_model
from glucose_ce.temperature import (
    TEMPERATURE_FEATURES, fit_temperature_model, predict_temperature,
    prepare_temperature_rows,
)

ROOT = Path(__file__).resolve().parents[1]


def _toy_rows():
    rng = np.random.default_rng(96)
    x = rng.uniform(0.01, 0.04, (60, 3))
    temperature = rng.uniform(20, 40, 60)
    y = 100 + x @ np.array([1000, -2000, 3000]) + 2 * temperature
    return [{"sample_id": f"row-{i}", **dict(zip(FEATURES, row)),
             "temperature_c": float(t), "glucose_mg_dl": float(target)}
            for i, (row, t, target) in enumerate(zip(x, temperature, y))]


def test_no_missing_inputs_recover_known_affine_map_and_feature_order():
    rows = _toy_rows()
    _, artifact = fit_temperature_model(rows)
    assert artifact["features"] == ["a850", "a940", "a1050", "temperature_c"]
    np.testing.assert_allclose(artifact["weights"], [1000, -2000, 3000, 2], atol=1e-9, rtol=0)
    assert artifact["intercept_mg_dl"] == pytest.approx(100)
    example = {"a850": 0.02, "a940": 0.03, "a1050": 0.04, "temperature_c": 25}
    # 100 +20 -60 +120 +50 =230 mg/dL.
    assert predict_temperature(artifact, [example])[0] == pytest.approx(230)
    assert artifact["affine_payload_float32_bytes"] == 20
    assert artifact["deployment_payload_float32_bytes"] == 24
    assert "not a TMP117" in artifact["temperature_imputation"]["source"]


def test_missing_temperatures_use_fit_median_without_learning_from_inference():
    rows = _toy_rows()
    for i in (0, 2, 5, 8): rows[i]["temperature_c"] = ""
    original = copy.deepcopy(rows)
    pipeline, artifact = fit_temperature_model(rows)
    expected_median = np.median([r["temperature_c"] for r in rows if r["temperature_c"] != ""])
    assert artifact["temperature_imputation"]["median_c"] == expected_median
    assert artifact["temperature_imputation"]["fit_missing_n"] == 4
    assert artifact["temperature_imputation"]["fit_observed_n"] == 56
    assert rows == original
    inference = [dict(rows[0], temperature_c=""), dict(rows[1], temperature_c=10000)]
    before = copy.deepcopy(inference)
    prepared = prepare_temperature_rows(inference, expected_median)
    assert prepared[0, 3] == expected_median
    assert prepared[1, 3] == 10000
    np.testing.assert_array_equal(prepared[:, :3], [[float(r[k]) for k in FEATURES] for r in inference])
    raw = prepared.copy(); raw[0, 3] = np.nan
    np.testing.assert_allclose(predict_temperature(artifact, inference), predict_model(pipeline, raw), atol=1e-7, rtol=0)
    assert inference == before
    assert artifact["temperature_imputation"]["median_c"] == expected_median


@pytest.mark.parametrize("missing", [None, "", "  ", np.nan, "NaN"])
def test_only_missing_temperature_is_filled(missing):
    row = {"a850": 0.1, "a940": 0.2, "a1050": 0.3, "temperature_c": missing}
    np.testing.assert_array_equal(prepare_temperature_rows([row], 37), [[0.1, 0.2, 0.3, 37]])


def test_source_data_all_393_rows_have_predictions_without_dropping_missing_T():
    rows = load_samples(ROOT / "data/reference/samples.csv")
    config = json.loads((ROOT / "config/study.json").read_text())
    fit = partition(rows, config)["fit"]
    ids = {r["sample_id"] for r in fit}
    model, artifact = fit_temperature_model(fit)
    prediction = predict_temperature(artifact, rows)
    assert len(prediction) == 393
    assert np.isfinite(prediction).all()
    raw = np.asarray([[float(r[k]) for k in FEATURES] + [float(r["temperature_c"]) if r["temperature_c"] else np.nan] for r in rows])
    np.testing.assert_allclose(prediction, predict_model(model, raw), rtol=0, atol=1e-7)
    assert np.isnan(raw[:, 3]).sum() == 27
    assert set(artifact["training"]["fit_sample_ids"]) == ids


def test_all_missing_fit_temperatures_are_not_silently_dropped():
    rows = _toy_rows()
    for row in rows: row["temperature_c"] = None
    with pytest.raises(ValueError, match="all fit temperatures"):
        fit_temperature_model(rows)


@pytest.mark.parametrize("column,value", [
    ("a850", ""), ("a940", None), ("a1050", np.nan),
    ("a850", np.inf), ("temperature_c", np.inf),
    ("temperature_c", -np.inf), ("temperature_c", "unknown"),
])
def test_invalid_optical_values_and_nonfinite_nonmissing_temperature_are_rejected(column, value):
    row = dict(_toy_rows()[0]); row[column] = value
    with pytest.raises(ValueError):
        prepare_temperature_rows([row], 37)


@pytest.mark.parametrize("median", [None, "unknown", np.nan, np.inf])
def test_imputation_requires_a_finite_frozen_median(median):
    with pytest.raises(ValueError): prepare_temperature_rows(_toy_rows()[:1], median)


def test_fit_reference_or_id_errors_are_rejected():
    for mutation in (lambda row: row.update(glucose_mg_dl=np.nan),
                     lambda row: row.update(glucose_mg_dl=-1),
                     lambda row: row.update(sample_id="")):
        rows = _toy_rows(); mutation(rows[0])
        with pytest.raises(ValueError): fit_temperature_model(rows)
    rows = _toy_rows(); rows[1]["sample_id"] = rows[0]["sample_id"]
    with pytest.raises(ValueError, match="Unique"): fit_temperature_model(rows)


def test_prediction_checks_artifact_feature_order_and_frozen_median():
    _, artifact = fit_temperature_model(_toy_rows())
    artifact["features"] = list(reversed(TEMPERATURE_FEATURES))
    with pytest.raises(ValueError, match="four-feature"): predict_temperature(artifact, _toy_rows()[:1])
    _, artifact = fit_temperature_model(_toy_rows())
    artifact.pop("temperature_imputation")
    with pytest.raises(ValueError, match="frozen fit median"): predict_temperature(artifact, _toy_rows()[:1])
