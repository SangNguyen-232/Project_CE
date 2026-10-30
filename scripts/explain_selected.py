#!/usr/bin/env python3
"""Reconstruct the frozen PLS calculation for one measured test sample.

This educational trace does not change selection, refit on tuning/test data,
or generate hypothetical sensor voltages. It uses the recorded fit IDs only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from glucose_ce.data import FEATURES, arrays, load_samples
from glucose_ce.io import sha256, write_json
from glucose_ce.models import fit_model, predict_export, predict_model


def trace(sample_id: str) -> dict:
    model_path = ROOT / "results/reference_run/selected_model.json"
    frozen = json.loads(model_path.read_text())
    if frozen["algorithm"] != "pls" or frozen["parameters"] != {"n_components": 3}:
        raise ValueError("This explanation is specific to the published three-component PLS model")
    rows = load_samples(ROOT / "data/reference/samples.csv")
    indexed = {r["sample_id"]: r for r in rows}
    fit_rows = [indexed[k] for k in frozen["training"]["fit_sample_ids"]]
    sample = indexed[sample_id]
    if sample["source_partition"] != "test":
        raise ValueError("The step-by-step example must be from the independent test partition")
    fit_x, fit_y, _ = arrays(fit_rows)
    x, _, _ = arrays([sample])
    fitted = fit_model("pls", frozen["parameters"], fit_x, fit_y)
    scaler, pls = fitted.steps[0][1], fitted.steps[1][1]
    z = scaler.transform(x)
    centered_z = z - pls._x_mean
    scores = centered_z @ pls.x_rotations_
    contributions = scores[0] * pls.y_loadings_[0] * pls._y_std[0]
    latent_prediction = float(pls._y_mean[0] + contributions.sum())
    portable_prediction = float(predict_export(frozen, x)[0])
    library_prediction = float(predict_model(fitted, x)[0])
    np.testing.assert_allclose([latent_prediction, portable_prediction], library_prediction, atol=1e-7, rtol=0)
    reference = float(sample["glucose_mg_dl"])
    # The same first tuning example already evaluated for all four families.
    audit_rows = []
    comparison_path = ROOT / "results/reference_run/algorithm_comparison.csv"
    import csv
    with comparison_path.open(newline="") as handle:
        comparison = list(csv.DictReader(handle))
    tune_row = indexed["cal-0001"]
    assert tune_row["sample_id"] not in frozen["training"]["fit_sample_ids"]
    tune_x, _, _ = arrays([tune_row])
    for candidate in comparison:
        parameters = json.loads(candidate["parameters_json"])
        estimator = fit_model(candidate["algorithm"], parameters, fit_x, fit_y)
        audit_rows.append({"algorithm": candidate["algorithm"], "parameters": parameters,
                           "estimated_glucose_mg_dl": float(predict_model(estimator, tune_x)[0])})
    result = {
        "trace_version": "1.0.0", "type": "educational reconstruction of measured reference example",
        "model_sha256": sha256(model_path), "selected_algorithm_unchanged": True,
        "source_dataset_sha256": sha256(ROOT / "data/reference/samples.csv"),
        "sample": sample, "features": FEATURES,
        "calibration": {"fit_rows": len(fit_rows), "fit_shape": list(fit_x.shape),
                        "input_mean": scaler.mean_.tolist(), "input_scale_ddof0": scaler.scale_.tolist(),
                        "internal_standardized_x_mean": pls._x_mean.tolist(),
                        "target_mean_mg_dl": float(pls._y_mean[0]),
                        "x_weights_W": pls.x_weights_.tolist(), "x_loadings_P": pls.x_loadings_.tolist(),
                        "x_rotations_R": pls.x_rotations_.tolist(), "target_loadings_q": pls.y_loadings_[0].tolist()},
        "prediction": {"input_au": x[0].tolist(), "standardized_input_z": z[0].tolist(),
                       "centered_standardized_input": centered_z[0].tolist(),
                       "latent_scores_t": scores[0].tolist(), "component_contributions_mg_dl": contributions.tolist(),
                       "latent_prediction_mg_dl": latent_prediction,
                       "frozen_raw_weights": frozen["weights"], "frozen_raw_intercept_mg_dl": frozen["intercept_mg_dl"],
                       "raw_feature_products_mg_dl": (x[0] * frozen["weights"]).tolist(),
                       "frozen_prediction_mg_dl": portable_prediction,
                       "library_prediction_mg_dl": library_prediction,
                       "reference_glucose_mg_dl": reference,
                       "absolute_error_mg_dl": abs(portable_prediction-reference),
                       "relative_error_percent": 100*abs(portable_prediction-reference)/reference if reference > 0 else None},
        "all_four_methods_tuning_example": {"sample": tune_row, "predictions": audit_rows,
                                            "scope": "Tuning illustration, not independent test evaluation"},
        "limits": ["No input or coefficient is obtained by treating a datasheet as a glucose dataset.",
                   "Source AU logarithm base unspecified; no sample voltage or ADC code inferred.",
                   "Reconstruction is conditional on recorded calibration; no new model choice or hardware experiment."]}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", default="test-0001")
    parser.add_argument("--out", type=Path, default=ROOT / "results/explanation/worked_pls_trace.json")
    args = parser.parse_args()
    result = trace(args.sample)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, result)
    print(json.dumps({"sample": args.sample, "prediction_mg_dl": result["prediction"]["frozen_prediction_mg_dl"],
                      "latent_prediction_mg_dl": result["prediction"]["latent_prediction_mg_dl"],
                      "model_sha256": result["model_sha256"], "trace": str(args.out)}, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
