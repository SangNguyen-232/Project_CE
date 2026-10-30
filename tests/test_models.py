"""Check portable inference and gradients independently of sklearn internals."""
import numpy as np
import pytest

from glucose_ce.models import (
    export_model,
    fit_model,
    jacobian,
    payload_bytes,
    predict_export,
    predict_model,
)


@pytest.fixture
def calibration():
    rng = np.random.default_rng(814)
    scales = np.array([0.003, 0.008, 0.04])
    offsets = np.array([0.23, 0.52, 1.3])
    x = offsets + rng.normal(size=(120, 3)) * scales
    # Unequal offsets/scales exercise both centering and scaling in the export.
    z = (x - offsets) / scales
    y = 140 + z @ [17, -8, 5] + 3 * z[:, 0] * z[:, 2]
    held_out = offsets + rng.normal(size=(19, 3)) * scales
    return x, y, held_out


def portable(name, params, calibration):
    x, y, query = calibration
    model = fit_model(name, params, x, y)
    artifact = export_model(model, name, params, ["a850", "a940", "a1050"], "test")
    return model, artifact, query


@pytest.mark.parametrize("name,params", [
    ("ols", {}),
    ("ridge", {"alpha": 2.5}),
    ("pls", {"n_components": 2}),
])
def test_affine_export_preserves_sklearn_predictions(name, params, calibration):
    model, artifact, query = portable(name, params, calibration)
    assert artifact["kind"] == "affine"
    # Queries were not used to fit the model or to construct the affine export.
    np.testing.assert_allclose(
        predict_export(artifact, query), predict_model(model, query), rtol=1e-10, atol=1e-8
    )
    assert artifact["output_unit"] == "mg/dL"
    assert payload_bytes(artifact) == 16


@pytest.mark.parametrize("name,params", [
    ("ols", {}),
    ("ridge", {"alpha": 2.5}),
    ("pls", {"n_components": 2}),
])
def test_affine_gradient_matches_local_perturbations(name, params, calibration):
    _, artifact, query = portable(name, params, calibration)
    points = query[:4]
    derivative = jacobian(artifact, points)
    assert derivative.shape == points.shape
    for feature in range(3):
        displacement = np.zeros_like(points)
        displacement[:, feature] = 1e-7
        numeric = (
            predict_export(artifact, points + displacement)
            - predict_export(artifact, points - displacement)
        ) / 2e-7
        np.testing.assert_allclose(derivative[:, feature], numeric, rtol=1e-6, atol=1e-5)


def test_rbf_export_preserves_kernel_predictions_and_resource_count(calibration):
    model, artifact, query = portable(
        "svr_rbf", {"C": 100.0, "epsilon": 0.05, "gamma": 0.4}, calibration
    )
    assert artifact["kind"] == "rbf_svr"
    np.testing.assert_allclose(
        predict_export(artifact, query), predict_model(model, query), rtol=1e-11, atol=1e-9
    )
    # Include support vectors, dual weights, scaler, gamma and intercept.
    count = len(artifact["support_vectors"])
    assert payload_bytes(artifact) == 4 * (4 * count + 8)


def test_rbf_gradient_accounts_for_standardization(calibration):
    _, artifact, query = portable(
        "svr_rbf", {"C": 100.0, "epsilon": 0.05, "gamma": 0.4}, calibration
    )
    points = query[:5]
    analytic = jacobian(artifact, points)
    assert analytic.shape == points.shape
    for feature, scale in enumerate(artifact["scale"]):
        step = float(scale) * 1e-5
        displacement = np.zeros_like(points)
        displacement[:, feature] = step
        numeric = (
            predict_export(artifact, points + displacement)
            - predict_export(artifact, points - displacement)
        ) / (2 * step)
        np.testing.assert_allclose(analytic[:, feature], numeric, rtol=2e-5, atol=1e-5)


@pytest.mark.parametrize("name,params", [
    ("ridge", {"alpha": 2.5}),
    ("svr_rbf", {"C": 100.0, "epsilon": 0.05, "gamma": 0.4}),
])
def test_float32_path_exposes_measurable_numerical_difference(name, params, calibration):
    _, artifact, query = portable(name, params, calibration)
    double = predict_export(artifact, query)
    single = predict_export(artifact, query, dtype=np.float32)
    assert single.dtype == np.dtype("float32")
    measured_difference = np.max(np.abs(single.astype(float) - double))
    assert np.isfinite(single).all()
    assert np.isfinite(measured_difference) and measured_difference > 0
    # No universal accuracy or MCU floating-point bound is inferred from this fixture.


@pytest.mark.parametrize("bad_input", [
    [0.1, 0.2, 0.3],
    [[0.1, 0.2]],
    [[0.1, 0.2, np.nan]],
    [[0.1, np.inf, 0.3]],
    [[[0.1, 0.2, 0.3]]],
])
def test_portable_inference_rejects_wrong_shape_or_nonfinite_values(bad_input):
    artifact = {"features": ["a", "b", "c"], "kind": "affine", "weights": [1, 2, 3], "intercept_mg_dl": 4}
    with pytest.raises(ValueError, match="finite"):
        predict_export(artifact, bad_input)


def test_unknown_algorithm_is_rejected(calibration):
    x, y, _ = calibration
    with pytest.raises(ValueError, match="Unknown algorithm"):
        fit_model("not_a_model", {}, x, y)
