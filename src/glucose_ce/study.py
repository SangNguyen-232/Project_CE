"""Predeclared comparison -> freeze -> selected-model-only independent evaluation."""
from __future__ import annotations

import json
import platform
from pathlib import Path
from time import perf_counter_ns
import numpy as np
import scipy
import sklearn
import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/project-ce-mpl")
import matplotlib

from .data import FEATURES, arrays, load_samples, partition
from .io import sha256, write_csv, write_json
from .metrics import cluster_bootstrap, errors, group_errors, selection_score
from .models import candidates, export_model, fit_model, jacobian, payload_bytes, predict_export, predict_model


def choose(rows, near_best_fraction):
    """Composite accuracy/stability first, then a transparent resource preference."""
    if not rows or not 0 <= near_best_fraction <= 1:
        raise ValueError("Candidates and a valid near-best fraction required")
    best = min(r["score_mg_dl"] for r in rows)
    pool = [r for r in rows if r["score_mg_dl"] <= best * (1 + near_best_fraction) + 1e-12]
    return min(pool, key=lambda r: (r["payload_float32_bytes"], r["score_mg_dl"], r["algorithm"])), pool


def _worked_example(model, row):
    x = np.asarray([float(row[k]) for k in FEATURES])
    result = {
        "sample_id": row["sample_id"], "source_file": row["source_file"], "source_row": row["source_row"],
        "features_in_order": FEATURES, "input_absorbance": x.tolist(),
        "input_type": "Measured external instrument absorbance; not ADC codes or simulated voltage",
        "source_log_base": "unspecified; calibration uses unchanged source units",
        "reference_mmol_l": float(row["glucose_mmol_l"]),
        "reference_conversion": "mg/dL = mmol/L × 18.0156",
        "reference_mg_dl": float(row["glucose_mg_dl"]),
        "algorithm": model["algorithm"], "intercept_mg_dl": model["intercept_mg_dl"],
    }
    if model["kind"] == "affine":
        result.update(formula="g_hat = intercept + sum_j(weight_j * a_j)", weights=model["weights"], products_mg_dl=(x * model["weights"]).tolist())
        result["sum_products_mg_dl"] = float(np.sum(x * model["weights"]))
    else:
        z = (x - model["mean"]) / model["scale"]
        distance = np.sum((np.asarray(model["support_vectors"]) - z)**2, axis=1)
        kernel = np.exp(-model["gamma"] * distance)
        result.update(formula="z=(a-mean)/scale; g_hat=b+sum_i dual_i*exp(-gamma*||z-SV_i||²)", mean=model["mean"], scale=model["scale"], standardized_input=z.tolist(), gamma=model["gamma"], squared_distances=distance.tolist(), kernel_values=kernel.tolist(), dual_weights=model["dual_weights"], kernel_products_mg_dl=(kernel * model["dual_weights"]).tolist())
        result["sum_kernel_products_mg_dl"] = float(kernel @ model["dual_weights"])
    value = float(predict_export(model, x[None, :])[0])
    result.update(estimated_glucose_mg_dl=value, signed_error_mg_dl=value - result["reference_mg_dl"], absolute_error_mg_dl=abs(value - result["reference_mg_dl"]))
    result["relative_error_percent"] = 100 * result["absolute_error_mg_dl"] / result["reference_mg_dl"] if result["reference_mg_dl"] > 0 else None
    return result


def run_study(root: Path, out: Path):
    config_path, dataset_path = root / "config/study.json", root / "data/reference/samples.csv"
    config = json.loads(config_path.read_text())
    if config["features"] != FEATURES or config["uncertainty"]["coverage"] != 0.95:
        raise ValueError("This implementation requires the declared three features and 95% CI")
    out.mkdir(parents=True, exist_ok=True)
    # Prevent stale scientific products from a previous configuration in this output.
    if any(out.iterdir()):
        raise ValueError(f"Output directory must be empty: {out}. Use a fresh --out directory.")
    rows = load_samples(dataset_path)
    splits = partition(rows, config)
    fit_x, fit_y, _ = arrays(splits["fit"])
    tune_x, tune_y, tune_g = arrays(splits["tune"])
    assignments = [{"sample_id": r["sample_id"], "group_id": r["group_id"], "split": k} for k, samples in splits.items() for r in samples]
    write_csv(out / "split_assignments.csv", assignments)
    write_json(out / "selection_policy.json", config)
    audit, fitted = [], {}
    for name, params in candidates(config):
        model = fit_model(name, params, fit_x, fit_y)
        artifact = export_model(model, name, params, FEATURES, config["algorithm_version"])
        key = name + ":" + json.dumps(params, sort_keys=True)
        prediction = predict_model(model, tune_x)
        parity = float(np.max(np.abs(predict_export(artifact, np.vstack([fit_x, tune_x])) - predict_model(model, np.vstack([fit_x, tune_x])))))
        if parity > 1e-7:
            raise ArithmeticError(f"Portable export mismatch for {key}: {parity}")
        result = {"candidate_id": key, "algorithm": name, "parameters_json": json.dumps(params, sort_keys=True), **selection_score(tune_y, prediction, tune_g), "payload_float32_bytes": payload_bytes(artifact), "portable_max_abs_error_mg_dl": parity}
        audit.append(result)
        fitted[key] = model, artifact
    write_csv(out / "all_tuning_candidates.csv", audit)
    comparison = [min((r for r in audit if r["algorithm"] == name), key=lambda r: (r["score_mg_dl"], r["payload_float32_bytes"], r["candidate_id"])) for name in ("ols", "ridge", "pls", "svr_rbf")]
    write_csv(out / "algorithm_comparison.csv", comparison)
    # Descriptive fit diagnostics; neither the test set nor a new selection rule.
    z = (fit_x - fit_x.mean(axis=0)) / fit_x.std(axis=0)
    singular = np.linalg.svd(z, compute_uv=False)
    family_best = {r["algorithm"]: fitted[r["candidate_id"]][0] for r in comparison}
    ols_pls_gap = float(np.max(np.abs(predict_model(family_best["ols"], tune_x) - predict_model(family_best["pls"], tune_x))))
    write_json(out / "calibration_diagnostics.json", {
        "standardized_fit_rank": int(np.linalg.matrix_rank(z)),
        "standardized_fit_singular_values": singular.tolist(),
        "standardized_fit_condition_number": float(singular[0] / singular[-1]),
        "fit_feature_correlation": np.corrcoef(fit_x, rowvar=False).tolist(),
        "best_ols_vs_pls_max_tune_prediction_difference_mg_dl": ols_pls_gap,
        "interpretation": "Full-rank PLS and OLS can be numerically equivalent; microscopic score differences do not establish scientific superiority",
    })
    selected, eligible = choose(comparison, config["selection"]["near_best_fraction"])
    model, artifact = fitted[selected["candidate_id"]]
    baseline_value = float(np.mean(fit_y))
    baseline_tune = selection_score(tune_y, np.full(len(tune_y), baseline_value), tune_g)
    artifact.update(training={"fit_n": len(fit_y), "fit_sample_ids": [r["sample_id"] for r in splits["fit"]], "feature_min": fit_x.min(axis=0).tolist(), "feature_max": fit_x.max(axis=0).tolist(), "reference_min_mg_dl": float(fit_y.min()), "reference_max_mg_dl": float(fit_y.max()), "dataset_sha256": sha256(dataset_path), "config_sha256": sha256(config_path)})
    write_json(out / "selected_model.json", artifact)
    model_sha = sha256(out / "selected_model.json")
    decision = {
        "selected_algorithm": selected["algorithm"], "candidate_id": selected["candidate_id"],
        "parameters": artifact["parameters"], "status": "provisional_reference_only",
        "rule": config["selection"], "selected_tuning_metrics": selected,
        "eligible_candidate_ids": [r["candidate_id"] for r in eligible],
        "frozen_model_sha256": model_sha,
        "baseline_fit_mean_mg_dl": baseline_value, "baseline_tuning_metrics": baseline_tune,
        "beats_baseline_tuning_rmse": bool(selected["rmse_mg_dl"] < baseline_tune["rmse_mg_dl"]),
        "beats_baseline_tuning_composite": bool(selected["score_mg_dl"] < baseline_tune["score_mg_dl"]),
        "selection_scope": "All hyperparameters and family selection use tuning compositions only; final parameters fitted on fit split only",
        "test_used_for_selection": False,
        "sensitivity_diagnostic": [{"near_best_fraction": f, "algorithm": choose(comparison, f)[0]["algorithm"]} for f in (0.0, 0.05, 0.1)],
    }
    # Write freeze evidence BEFORE independent predictions or test metrics.
    write_json(out / "decision.json", decision)

    test_x, test_y, test_g = arrays(splits["test"])
    prediction = predict_export(artifact, test_x)
    test_metrics = errors(test_y, prediction)
    baseline_test = errors(test_y, np.full(len(test_y), baseline_value))
    bounds_low, bounds_high = fit_x.min(axis=0), fit_x.max(axis=0)
    outside = ((test_x < bounds_low) | (test_x > bounds_high)).any(axis=1)
    estimates = []
    for i, (r, value) in enumerate(zip(splits["test"], prediction)):
        reference = float(r["glucose_mg_dl"])
        status = ["external_reference_only"]
        if value < 0: status.append("negative_nonphysical_prediction")
        if outside[i]: status.append("outside_fit_feature_range")
        if value < fit_y.min() or value > fit_y.max(): status.append("prediction_outside_fit_reference_range")
        estimates.append({**r, "algorithm": artifact["algorithm"], "algorithm_version": artifact["algorithm_version"], "model_sha256": model_sha, "calibration_parameters_file": "selected_model.json", "estimated_glucose_mg_dl": float(value), "unit": "mg/dL", "absolute_error_mg_dl": float(abs(value-reference)), "signed_error_mg_dl": float(value-reference), "relative_error_percent": float(100*abs(value-reference)/reference) if reference > 0 else None, "result_status": ";".join(status), "limitation": "Measured external spectra; not Proposal hardware; no verified calibration transfer"})
    write_csv(out / "glucose_estimates.csv", estimates)
    write_json(out / "glucose_estimates.json", estimates)
    write_csv(out / "test_composition_metrics.csv", group_errors(test_y, prediction, test_g))
    write_json(out / "test_metrics.json", {"selected": test_metrics, "fit_mean_baseline": baseline_test, "beats_baseline_rmse": bool(test_metrics["rmse_mg_dl"] < baseline_test["rmse_mg_dl"]), "outside_fit_feature_range_n": int(outside.sum()), "prediction_min_mg_dl": float(prediction.min()), "prediction_max_mg_dl": float(prediction.max()), "reference_min_mg_dl": float(test_y.min()), "reference_max_mg_dl": float(test_y.max())})
    write_json(out / "uncertainty.json", cluster_bootstrap(test_y, prediction, test_g, seed=config["seed"], repetitions=config["uncertainty"]["bootstrap_groups"]))
    strata = []
    # These strata describe results; they never discard samples or train features.
    for key in ("acquisition_day", "cuvette_id", "lactate_mmol_l", "ethanol_mmol_l", "caffeine_mmol_l", "acetaminophen_mmol_l"):
        if key in splits["test"][0]:
            values = np.asarray([r[key] for r in splits["test"]])
            for value in sorted(set(values)):
                ix = values == value
                strata.append({"condition": key, "value": value, **errors(test_y[ix], prediction[ix])})
    for low, high, label in ((0, 70, "[0,70)"), (70, 180, "[70,180)"), (180, np.inf, "[180,infinity)")):
        ix = (test_y >= low) & (test_y < high)
        if ix.any(): strata.append({"condition": "reference_glucose_mg_dl", "value": label, **errors(test_y[ix], prediction[ix])})
    write_csv(out / "test_condition_metrics.csv", strata)
    worked = _worked_example(artifact, splits["test"][0])
    write_json(out / "worked_example.json", worked)
    gradients = jacobian(artifact, test_x)
    q_config = config["quantization_scenario"]
    q = 2 * q_config["adc_fsr_v"] / 2**q_config["signed_bits"]
    quantization = []
    for v in q_config["assumed_equal_blank_and_sample_voltages_v"]:
        sigma_a = q / np.sqrt(12) * np.sqrt(2) / (np.log(10) * v)
        sigma_g = sigma_a * np.linalg.norm(gradients, axis=1)
        quantization.append({"assumed_voltage_v": v, "adc_lsb_v": q, "sigma_absorbance_decadic": float(sigma_a), "median_sigma_glucose_mg_dl": float(np.median(sigma_g)), "max_sigma_glucose_mg_dl": float(np.max(sigma_g)), "status": "conditional_math_only_source_log_base_unverified"})
    write_csv(out / "quantization_scenario.csv", quantization)
    prediction32 = predict_export(artifact, test_x, dtype=np.float32).astype(float)
    resource = {"algorithm": artifact["algorithm"], "kind": artifact["kind"], "payload_float32_bytes": payload_bytes(artifact), "support_vectors": len(artifact.get("dual_weights", [])), "float32_test_max_abs_difference_mg_dl": float(np.max(np.abs(prediction32 - prediction))), "float32_test_rmse_difference_mg_dl": float(np.sqrt(np.mean((prediction32-prediction)**2))), "inference_complexity": "O(3) multiply-add; 3 multiplications + 3 additions" if artifact["kind"] == "affine" else "O(3*n_support); n_support exponentials; can stream supports", "minimal_input_and_output_float32_bytes": 16, "exclusions": ["firmware and libraries", "I2C buffers", "RTOS stack and heap", "JSON export metadata", "physical LED/ADC energy", "measured ESP32-S3 latency"], "energy_conclusion": "Arithmetic size comparison only; no measured device energy or board memory claim"}
    write_json(out / "resources.json", resource)
    timings = []
    for row in comparison:
        candidate_model, _ = fitted[row["candidate_id"]]
        for _ in range(5): predict_model(candidate_model, tune_x)
        durations = []
        for _ in range(30):
            start = perf_counter_ns(); predict_model(candidate_model, tune_x); durations.append(perf_counter_ns()-start)
        timings.append({"algorithm": row["algorithm"], "batch_samples": len(tune_y), "host_batch_median_us": float(np.median(durations)/1000), "host_amortized_median_us_per_sample": float(np.median(durations)/1000/len(tune_y)), "interpretation": "Python sklearn batched host timing; not MCU single-sample latency; excludes training and I/O"})
    write_csv(out / "host_timings.csv", timings)
    from .plots import figures
    figures(out, comparison, test_y, prediction, baseline_value, artifact["algorithm"], test_g, quantization)
    from .report import write_report
    write_report(out, splits, comparison, decision, test_metrics, baseline_test, worked, resource)
    manifest = {"schema_version": 1, "algorithm_version": config["algorithm_version"], "data_classification": "externally_measured_reference_dataset", "hardware_experiment": False, "source_dataset_sha256": sha256(dataset_path), "config_sha256": sha256(config_path), "proposal_sha256": sha256(root / "docs/Proposal.md"), "split_counts": {k: {"rows": len(v), "groups": len({r['group_id'] for r in v})} for k, v in splits.items()}, "environment": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__, "sklearn": sklearn.__version__, "matplotlib": matplotlib.__version__, "platform": platform.platform()}, "code_sha256": {str(p.relative_to(root)): sha256(p) for p in sorted((root / "src/glucose_ce").glob("*.py"))}, "artifact_sha256": {p.name: sha256(p) for p in sorted(out.iterdir()) if p.is_file()}, "nondeterministic_artifacts": ["host_timings.csv"], "reproduction_policy": "Exact numerical JSON/CSV in pinned environment; host timing excluded; figure bytes may vary across fonts/platforms"}
    write_json(out / "manifest.json", manifest)
    return {"selected_algorithm": artifact["algorithm"], "status": decision["status"], "test_n": len(test_y), "test_rmse_mg_dl": test_metrics["rmse_mg_dl"], "test_mae_mg_dl": test_metrics["mae_mg_dl"], "beats_fit_mean_baseline_rmse": bool(test_metrics["rmse_mg_dl"] < baseline_test["rmse_mg_dl"]), "output": str(out)}
