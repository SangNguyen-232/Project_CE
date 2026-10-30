"""Exploratory affine calibration using source temperature metadata.

The temperature column is supplied by the external dataset, not by a TMP117
measurement. Missing temperatures alone are imputed with the fit median. This
module does not perform optical filtering, sample gating or a physical thermal
correction inferred from a sensor datasheet.
"""
from __future__ import annotations

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .data import FEATURES
from .models import export_model, payload_bytes, predict_export, predict_model

TEMPERATURE_FEATURES = [*FEATURES, "temperature_c"]


def _raw_matrix(rows) -> np.ndarray:
    rows = list(rows)
    if not rows:
        raise ValueError("At least one row of temperature-model inputs is required")
    values = []
    for row in rows:
        try:
            optical = [float(row[name]) for name in FEATURES]
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("All three optical input columns must be finite numbers") from exc
        if not np.isfinite(optical).all():
            raise ValueError("All three optical input columns must be finite numbers")
        value = row.get("temperature_c")
        if value is None or (isinstance(value, str) and not value.strip()):
            temperature = np.nan
        else:
            try:
                temperature = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError("Temperature must be numeric or missing") from exc
            if np.isinf(temperature):
                raise ValueError("Infinite temperature is invalid, not missing")
        values.append([*optical, temperature])
    return np.asarray(values, dtype=float)


def prepare_temperature_rows(rows, median) -> np.ndarray:
    """Return [a850,a940,a1050,temperature_c], filling only missing T.

    The caller must pass the median already frozen from fit. No statistic is
    learned from the supplied inference rows, and the original row dictionaries
    remain unchanged.
    """
    try:
        median = float(median)
    except (TypeError, ValueError) as exc:
        raise ValueError("A finite fit temperature median is required") from exc
    if not np.isfinite(median):
        raise ValueError("A finite fit temperature median is required")
    matrix = _raw_matrix(rows)
    missing = np.isnan(matrix[:, -1])
    matrix[missing, -1] = median
    return matrix


def fit_temperature_model(fit_rows, version="1.2.0"):
    """Fit median imputation -> scaling -> OLS, then export an affine model."""
    fit_rows = list(fit_rows)
    raw = _raw_matrix(fit_rows)
    observed = np.isfinite(raw[:, -1])
    if not observed.any():
        raise ValueError("Cannot calibrate temperature model when all fit temperatures are missing")
    try:
        y = np.asarray([float(row["glucose_mg_dl"]) for row in fit_rows], dtype=float)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Finite nonnegative fit glucose references are required") from exc
    if not np.isfinite(y).all() or (y < 0).any():
        raise ValueError("Finite nonnegative fit glucose references are required")
    ids = [row.get("sample_id") for row in fit_rows]
    if any(not isinstance(value, str) or not value.strip() for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("Unique nonempty sample IDs are required for fit provenance")

    pipeline = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LinearRegression())
    pipeline.fit(raw, y)
    median = float(pipeline.steps[0][1].statistics_[-1])
    artifact = export_model(pipeline, "ols_temperature", {}, TEMPERATURE_FEATURES, version)
    artifact.update(
        input_unit="Three source absorbances (AU) and source dataset temperature (degrees Celsius)",
        input_units={**{name: "source instrument AU; log base unspecified" for name in FEATURES}, "temperature_c": "degrees Celsius from external dataset metadata"},
        applicability="Exploratory source-temperature candidate; not TMP117 measurements or validated hardware thermal compensation",
        temperature_imputation={"strategy": "fit_median", "median_c": median,
                                "fit_observed_n": int(observed.sum()), "fit_missing_n": int((~observed).sum()),
                                "source": "External dataset temperature metadata; not a TMP117 reading",
                                "payload_float32_bytes": 4},
        training={"fit_n": len(fit_rows), "fit_sample_ids": ids,
                  "feature_min_after_imputation": np.nanmin(raw, axis=0).tolist(),
                  "feature_max_after_imputation": np.nanmax(raw, axis=0).tolist()},
    )
    # Base affine parameters have five floats. A deployable missing-T path also
    # needs the frozen fit median, so its complete parameter payload is six.
    artifact["affine_payload_float32_bytes"] = payload_bytes(artifact)
    artifact["deployment_payload_float32_bytes"] = payload_bytes(artifact) + 4
    filled = prepare_temperature_rows(fit_rows, median)
    portable = predict_export(artifact, filled)
    library = predict_model(pipeline, raw)
    difference = float(np.max(np.abs(portable - library)))
    if difference > 1e-7:
        raise ArithmeticError(f"Temperature affine export mismatch: {difference} mg/dL")
    artifact["portable_fit_max_abs_error_mg_dl"] = difference
    return pipeline, artifact


def predict_temperature(artifact, rows) -> np.ndarray:
    """Apply frozen fit imputation and affine calibration to new source rows."""
    if artifact.get("features") != TEMPERATURE_FEATURES or artifact.get("algorithm") != "ols_temperature":
        raise ValueError("Expected the four-feature source-temperature affine artifact")
    try:
        median = artifact["temperature_imputation"]["median_c"]
    except KeyError as exc:
        raise ValueError("Temperature artifact lacks the frozen fit median") from exc
    return predict_export(artifact, prepare_temperature_rows(rows, median))
