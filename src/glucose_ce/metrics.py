"""Error and conditional uncertainty definitions shared by every candidate."""
from __future__ import annotations

import numpy as np


def errors(reference, prediction) -> dict:
    y, p = np.asarray(reference, dtype=float), np.asarray(prediction, dtype=float)
    if y.ndim != 1 or p.shape != y.shape or not len(y):
        raise ValueError("Reference and prediction must be nonempty, equally sized vectors")
    if not np.isfinite(y).all() or not np.isfinite(p).all() or (y < 0).any():
        raise ValueError("Finite vectors and nonnegative reference concentrations required")
    e = p - y
    positive = y > 0
    return {
        "n": len(y), "mae_mg_dl": float(np.mean(np.abs(e))),
        "rmse_mg_dl": float(np.sqrt(np.mean(e**2))), "bias_mg_dl": float(np.mean(e)),
        "mard_percent": float(100 * np.mean(np.abs(e[positive]) / y[positive])) if positive.any() else None,
        "mard_n": int(positive.sum()), "mard_excluded_zero_reference_n": int((~positive).sum()),
        "negative_prediction_n": int((p < 0).sum()),
    }


def group_errors(reference, prediction, groups) -> list[dict]:
    y, p, g = np.asarray(reference), np.asarray(prediction), np.asarray(groups)
    errors(y, p)
    if g.shape != y.shape:
        raise ValueError("Group labels must align with samples")
    return [{"group_id": str(k), **errors(y[g == k], p[g == k])} for k in sorted(set(g))]


def selection_score(reference, prediction, groups) -> dict:
    result = errors(reference, prediction)
    rows = group_errors(reference, prediction, groups)
    p90 = float(np.percentile([r["rmse_mg_dl"] for r in rows], 90))
    result["group_rmse_p90_mg_dl"] = p90
    result["score_mg_dl"] = (result["rmse_mg_dl"] + result["mae_mg_dl"] + abs(result["bias_mg_dl"]) + p90) / 4
    return result


def cluster_bootstrap(reference, prediction, groups, *, seed: int, repetitions: int) -> dict:
    """Resample whole composition groups, conditional on this frozen model and test day."""
    y, p, g = np.asarray(reference), np.asarray(prediction), np.asarray(groups)
    errors(y, p)
    if g.shape != y.shape:
        raise ValueError("Group labels must align with samples")
    keys = np.unique(g)
    if len(keys) < 2 or repetitions < 2:
        raise ValueError("At least two groups and two repetitions required")
    indices = [np.flatnonzero(g == k) for k in keys]
    rng = np.random.default_rng(seed)
    names = ["mae_mg_dl", "rmse_mg_dl", "bias_mg_dl", "mard_percent"]
    draws = {k: [] for k in names}
    for _ in range(repetitions):
        selected = np.concatenate([indices[i] for i in rng.integers(len(keys), size=len(keys))])
        row = errors(y[selected], p[selected])
        for k in names:
            if row[k] is not None:
                draws[k].append(row[k])
    return {
        "method": "percentile composition-cluster bootstrap", "seed": seed,
        "repetitions": repetitions, "groups": len(keys), "coverage": 0.95,
        "scope": "Conditional on fixed model, observed composition mix and single test day; not hardware or clinical uncertainty",
        "intervals": {k: {"low": float(np.percentile(v, 2.5)), "high": float(np.percentile(v, 97.5)), "valid_draws": len(v)} if v else None for k, v in draws.items()},
    }
