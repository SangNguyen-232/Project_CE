"""Paired error comparisons with whole-composition-cluster resampling.

The model and fixed baseline are evaluated on exactly the same resampled rows.
This estimates a conditional sampling interval for their difference; marginal
interval overlap is not used as a test and bootstrap sign frequencies are not
reported as p-values.
"""
from __future__ import annotations

import numpy as np

from .metrics import errors


def paired_cluster_bootstrap(
    reference, prediction, baseline, groups, *, seed: int,
    repetitions: int, coverage: float = 0.95,
) -> dict:
    """Compare model-minus-baseline MAE/RMSE using paired group bootstrap.

    Each draw samples the original number of composition groups with
    replacement. All rows of every selected group are retained, including
    duplicated groups and unequal group sizes. Thus the estimand is the same
    row-weighted MAE/RMSE used in the main report, under cluster resampling.
    Negative differences favor the model. Baseline predictions must already
    have been frozen (for example, the mean of fit references), never estimated
    again from a bootstrap test sample.
    """
    y = np.asarray(reference, dtype=float)
    prediction = np.asarray(prediction, dtype=float)
    baseline = np.asarray(baseline, dtype=float)
    model_metrics = errors(y, prediction)
    baseline_metrics = errors(y, baseline)
    g = np.asarray(groups)
    if g.shape != y.shape:
        raise ValueError("Group labels must be one-dimensional and align with all samples")
    for value in g:
        if value is None or (isinstance(value, str) and not value.strip()):
            raise ValueError("Missing composition group label")
        if isinstance(value, (int, float, complex, np.number)) and not np.isfinite(value):
            raise ValueError("Nonfinite composition group label")
    try:
        keys = np.unique(g)
    except (TypeError, ValueError) as exc:
        raise ValueError("Group labels must be comparable scalar values") from exc
    if len(keys) < 2:
        raise ValueError("At least two composition groups are required")
    if isinstance(repetitions, (bool, np.bool_)) or not isinstance(repetitions, (int, np.integer)) or repetitions < 2:
        raise ValueError("At least two integer bootstrap repetitions are required")
    if not np.isscalar(coverage) or not np.isfinite(coverage) or not 0 < coverage < 1:
        raise ValueError("Coverage must be finite and strictly between zero and one")

    names = ("mae_mg_dl", "rmse_mg_dl")
    observed = {name: float(model_metrics[name] - baseline_metrics[name]) for name in names}
    indices = [np.flatnonzero(g == key) for key in keys]
    model_error, baseline_error = prediction - y, baseline - y
    model_absolute, baseline_absolute = np.abs(model_error), np.abs(baseline_error)
    model_squared, baseline_squared = model_error**2, baseline_error**2
    rng = np.random.default_rng(seed)
    draws = {name: np.empty(repetitions, dtype=float) for name in names}
    for repetition in range(repetitions):
        selected = np.concatenate([indices[i] for i in rng.integers(len(keys), size=len(keys))])
        # One shared index vector is essential: two independent resamplings
        # would discard the pairing and estimate a different distribution.
        draws["mae_mg_dl"][repetition] = np.mean(model_absolute[selected]) - np.mean(baseline_absolute[selected])
        draws["rmse_mg_dl"][repetition] = np.sqrt(np.mean(model_squared[selected])) - np.sqrt(np.mean(baseline_squared[selected]))

    alpha = (1 - float(coverage)) / 2
    intervals = {}
    for name in names:
        values = draws[name]
        low, high = (float(v) for v in np.quantile(values, [alpha, 1 - alpha]))
        includes_zero = low <= 0 <= high
        if high < 0:
            interpretation = "Interval below zero: conditional error reduction versus the fixed baseline"
        elif low > 0:
            interpretation = "Interval above zero: conditional error increase versus the fixed baseline"
        else:
            interpretation = "Interval includes zero: this conditional comparison does not establish an error reduction"
        intervals[name] = {
            "low": low, "high": high, "contains_zero": bool(includes_zero),
            "fraction_delta_below_zero": float(np.mean(values < 0)),
            "fraction_delta_equal_zero": float(np.mean(values == 0)),
            "valid_draws": int(repetitions), "interpretation": interpretation,
        }
    return {
        "method": "paired percentile composition-cluster bootstrap",
        "difference_definition": "model error minus fixed baseline error; negative values favor the model",
        "observed_difference": observed, "model_metrics": model_metrics,
        "baseline_metrics": baseline_metrics, "intervals": intervals,
        "n_rows": len(y), "n_groups": len(keys), "seed": int(seed),
        "repetitions": int(repetitions), "coverage": float(coverage),
        "sampling_unit": "Whole composition groups with replacement; retain every row and duplicate selected groups",
        "sign_frequency_note": "Bootstrap sign frequencies are descriptive, not p-values or posterior probabilities",
        "scope": "Conditional on frozen model and baseline, observed composition distribution and observed test acquisition day(s); excludes calibration, model-selection and hardware-transfer uncertainty",
    }
