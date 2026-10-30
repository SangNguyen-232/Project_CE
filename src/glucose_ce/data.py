"""Validate measured reference inputs and separate compositions before any fit."""
from __future__ import annotations

import csv
from pathlib import Path
import numpy as np
from sklearn.model_selection import GroupShuffleSplit

FEATURES = ["a850", "a940", "a1050"]


def load_samples(path):
    with Path(path).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("Empty reference dataset")
    required = set(FEATURES + ["sample_id", "group_id", "source_partition", "glucose_mmol_l", "glucose_mg_dl"])
    if not required <= rows[0].keys():
        raise ValueError(f"Missing columns: {sorted(required - rows[0].keys())}")
    ids = [r["sample_id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate sample IDs")
    for row in rows:
        values = [float(row[k]) for k in FEATURES + ["glucose_mmol_l", "glucose_mg_dl"]]
        if not np.isfinite(values).all() or values[-2] < 0 or values[-1] < 0:
            raise ValueError(f"Invalid numerical model input/reference: {row['sample_id']}")
        if not np.isclose(values[-1], values[-2] * 18.0156, rtol=1e-10, atol=1e-8):
            raise ValueError("Reference unit conversion mismatch")
        if not row["group_id"]:
            raise ValueError("Missing composition grouping")
    return rows


def arrays(rows):
    return (np.asarray([[float(r[k]) for k in FEATURES] for r in rows]),
            np.asarray([float(r["glucose_mg_dl"]) for r in rows]),
            np.asarray([r["group_id"] for r in rows]))


def partition(rows, config):
    calibration = [r for r in rows if r["source_partition"] == "calibration"]
    test = [r for r in rows if r["source_partition"] == "test"]
    if len(calibration) + len(test) != len(rows) or not calibration or not test:
        raise ValueError("Only calibration and independent test partitions are supported")
    x, y, groups = arrays(calibration)
    splitter = GroupShuffleSplit(n_splits=1, test_size=config["tune_group_fraction"], random_state=config["seed"])
    fit_idx, tune_idx = next(splitter.split(x, y, groups))
    result = {"fit": [calibration[i] for i in fit_idx], "tune": [calibration[i] for i in tune_idx], "test": test}
    sample_sets = {k: {r["sample_id"] for r in v} for k, v in result.items()}
    group_sets = {k: {r["group_id"] for r in v} for k, v in result.items()}
    for a, b in (("fit", "tune"), ("fit", "test"), ("tune", "test")):
        if sample_sets[a] & sample_sets[b] or group_sets[a] & group_sets[b]:
            raise ValueError(f"Overlapping samples/compositions across {a}/{b}")
    return result
