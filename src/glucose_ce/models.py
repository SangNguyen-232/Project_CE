"""Four complete concentration estimators and portable mathematical exports."""
from __future__ import annotations

from itertools import product
import numpy as np
from sklearn.cross_decomposition import PLSRegression
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR


def candidates(config):
    for name in ("ols", "ridge", "pls"):
        for params in config["grids"][name]:
            yield name, params
    grid = config["grids"]["svr_rbf"]
    for c, eps, gamma in product(grid["C"], grid["epsilon"], grid["gamma"]):
        yield "svr_rbf", {"C": c, "epsilon": eps, "gamma": gamma}


def fit_model(name, params, x, y):
    estimators = {
        "ols": LinearRegression,
        "ridge": lambda **p: Ridge(solver="svd", **p),
        "pls": lambda **p: PLSRegression(scale=False, **p),
        "svr_rbf": SVR,
    }
    if name not in estimators:
        raise ValueError(f"Unknown algorithm: {name}")
    model = make_pipeline(StandardScaler(), estimators[name](**params))
    model.fit(np.asarray(x), np.asarray(y))
    return model


def predict_model(model, x):
    return np.asarray(model.predict(x), dtype=float).reshape(-1)


def export_model(model, name, params, features, version):
    artifact = {
        "schema_version": 1, "algorithm": name, "algorithm_version": version,
        "features": features, "input_unit": "source instrument absorbance (log base unspecified)",
        "output_unit": "mg/dL", "parameters": params,
        "applicability": "External reference instrument only; calibration transfer to Proposal hardware unverified",
    }
    if name != "svr_rbf":
        # Entire composition of scalers/PLS centering is affine: probe basis,
        # then verify against sklearn over the observed domain in the runner.
        b = float(predict_model(model, np.zeros((1, len(features))))[0])
        w = predict_model(model, np.eye(len(features))) - b
        artifact.update(kind="affine", intercept_mg_dl=b, weights=w.tolist())
    else:
        scaler, svr = model.steps[0][1], model.steps[-1][1]
        artifact.update(
            kind="rbf_svr", mean=scaler.mean_.tolist(), scale=scaler.scale_.tolist(),
            support_vectors=svr.support_vectors_.tolist(), dual_weights=svr.dual_coef_[0].tolist(),
            gamma=float(svr._gamma), intercept_mg_dl=float(svr.intercept_[0]),
        )
    return artifact


def payload_bytes(artifact):
    """Mathematical float32 parameters only; NOT full firmware RAM/Flash."""
    if artifact["kind"] == "affine":
        return 4 * (len(artifact["weights"]) + 1)
    n, p = len(artifact["dual_weights"]), len(artifact["features"])
    return 4 * (n * (p + 1) + 2 * p + 2)


def predict_export(artifact, x, *, dtype=np.float64):
    x = np.asarray(x, dtype=dtype)
    p = len(artifact["features"])
    if x.ndim != 2 or x.shape[1] != p or not np.isfinite(x).all():
        raise ValueError(f"Expected finite (n,{p}) source absorbances in declared feature order")
    if artifact["kind"] == "affine":
        return x @ np.asarray(artifact["weights"], dtype=dtype) + dtype(artifact["intercept_mg_dl"])
    if artifact["kind"] != "rbf_svr":
        raise ValueError("Unsupported portable model kind")
    z = (x - np.asarray(artifact["mean"], dtype=dtype)) / np.asarray(artifact["scale"], dtype=dtype)
    sv = np.asarray(artifact["support_vectors"], dtype=dtype)
    # Row loop avoids allocating a full n_sample * n_support * n_feature tensor.
    return np.asarray([
        np.exp(-dtype(artifact["gamma"]) * np.sum((sv - row)**2, axis=1)) @ np.asarray(artifact["dual_weights"], dtype=dtype) + dtype(artifact["intercept_mg_dl"])
        for row in z
    ], dtype=dtype)


def jacobian(artifact, x):
    x = np.asarray(x, dtype=float)
    if artifact["kind"] == "affine":
        return np.tile(artifact["weights"], (len(x), 1))
    scale = np.asarray(artifact["scale"])
    z = (x - artifact["mean"]) / scale
    sv, dual, gamma = np.asarray(artifact["support_vectors"]), np.asarray(artifact["dual_weights"]), artifact["gamma"]
    return np.asarray([np.sum((-2 * gamma * (r - sv) / scale) * (dual * np.exp(-gamma * np.sum((r - sv)**2, axis=1)))[:, None], axis=0) for r in z])
