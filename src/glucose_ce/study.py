"""One self-contained calibration, comparison, freeze and evaluation run."""
from __future__ import annotations

import json
import platform
from pathlib import Path
import numpy as np
import scipy
import sklearn

from .data import FEATURES, arrays, load_samples, partition
from .io import sha256, write_csv, write_json
from .metrics import cluster_bootstrap, errors, selection_score
from .models import candidates, export_model, fit_model, payload_bytes, predict_export, predict_model
from .paired import paired_cluster_bootstrap
from .temperature import fit_temperature_model, predict_temperature, prepare_temperature_rows

ALGORITHMS = ("ols", "ridge", "pls", "svr_rbf")


def canonical_affine_recommendation(comparison, selection, complexity):
    """Amended engineering tie convention, using only the current tuning scores."""
    minimum = min(r["score_mg_dl"] for r in comparison)
    near = [r for r in comparison if r["score_mg_dl"] <= minimum * (1 + selection["near_best_fraction"]) + selection["score_tie_atol_mg_dl"]]
    smallest = min(r["payload_float32_bytes"] for r in near)
    payload_pool = [r for r in near if r["payload_float32_bytes"] == smallest]
    score = min(r["score_mg_dl"] for r in payload_pool)
    tolerance = selection["score_tie_atol_mg_dl"] + selection["score_tie_rtol"] * abs(score)
    tied = [r for r in payload_pool if abs(r["score_mg_dl"] - score) <= tolerance]
    canonical = min(tied, key=lambda r: (complexity[r["algorithm"]], r["algorithm"]))
    family = "rbf_kernel_regression" if canonical["algorithm"] == "svr_rbf" else "three_channel_affine_calibration"
    return {"recommended_family": family, "canonical_implementation": canonical["algorithm"],
            "status": "engineering_proposal_not_validated_glucose_measurement", "numerically_tied_algorithms": [r["algorithm"] for r in tied],
            "score_tolerance_mg_dl": tolerance, "basis": "Tuning scores and parameter payload only; never test metrics",
            "amendment_timing": "Declared in response to review after historical test was already inspected; not original preregistration",
            "temperature_and_full_spectrum_used_for_recommendation": False,
            "tuning_rows": [{**row, "parameters": json.loads(row["parameters_json"])} if "parameters_json" in row else row for row in comparison]}


def _trace(model, row, x):
    reference = float(row["glucose_mg_dl"])
    result = {"sample_id": row["sample_id"], "source_file": row["source_file"], "source_row": row["source_row"],
              "algorithm": model["algorithm"], "features": model["features"], "input_values_used": x.tolist(),
              "original_temperature_c": row["temperature_c"], "formula_output_unit": "mg/dL", "intercept_mg_dl": model["intercept_mg_dl"]}
    if model["kind"] == "affine":
        products = x * np.asarray(model["weights"])
        result.update(formula="g_hat=intercept+sum_j(weights_j*x_j)", weights=model["weights"], products_mg_dl=products.tolist(), sum_products_mg_dl=float(products.sum()))
    else:
        z = (x - np.asarray(model["mean"])) / np.asarray(model["scale"])
        support = np.asarray(model["support_vectors"])
        distances = np.sum((support-z)**2, axis=1)
        kernel = np.exp(-model["gamma"]*distances)
        dual = np.asarray(model["dual_weights"])
        result.update(formula="z=(x-mean)/scale; g_hat=intercept+sum_i(dual_i*exp(-gamma*||z-SV_i||^2))", mean=model["mean"], scale=model["scale"], standardized_input=z.tolist(), gamma=model["gamma"], squared_distances=distances.tolist(), kernel_values=kernel.tolist(), dual_weights=dual.tolist(), kernel_products_mg_dl=(dual*kernel).tolist(), sum_kernel_products_mg_dl=float(dual@kernel))
    value = float(predict_export(model, x[None, :])[0])
    result.update(estimated_glucose_mg_dl=value, reference_mmol_l=float(row["glucose_mmol_l"]), reference_mg_dl=reference,
                  signed_error_mg_dl=value-reference, absolute_error_mg_dl=abs(value-reference),
                  relative_error_percent=100*abs(value-reference)/reference if reference > 0 else None,
                  scope="Retrospective independent-source test reporting; not used to reselect algorithms; not Proposal hardware")
    return result


def _evaluate(out, name, artifact, rows, x, prediction, baseline, config, role):
    _, y, groups = arrays(rows)
    model_path = out / "models" / f"{name}.json"
    model_hash = sha256(model_path)
    estimates = []
    for row, value in zip(rows, prediction):
        reference = float(row["glucose_mg_dl"])
        estimates.append({**row, "algorithm": name, "algorithm_version": artifact["algorithm_version"], "model_sha256": model_hash,
                          "calibration_parameters_file": f"models/{name}.json", "estimated_glucose_mg_dl": float(value), "unit": "mg/dL",
                          "absolute_error_mg_dl": float(abs(value-reference)), "signed_error_mg_dl": float(value-reference),
                          "relative_error_percent": float(100*abs(value-reference)/reference) if reference > 0 else None,
                          "temperature_imputed": bool(name == "ols_temperature" and not row["temperature_c"]),
                          "result_status": "negative_nonphysical_prediction" if value < 0 else "external_reference_only",
                          "evaluation_role": role, "used_for_reselection": False, "limitation": "External source spectrum and temperature; no Proposal hardware validation"})
    write_csv(out / f"glucose_estimates_{name}.csv", estimates)
    metric = errors(y, prediction)
    write_json(out / f"test_metrics_{name}.json", metric)
    boot = cluster_bootstrap(y, prediction, groups, seed=config["seed"], repetitions=config["uncertainty"]["bootstrap_groups"])
    write_json(out / f"uncertainty_{name}.json", boot)
    paired = paired_cluster_bootstrap(y, prediction, baseline, groups, seed=config["seed"], repetitions=config["uncertainty"]["bootstrap_groups"])
    write_json(out / f"paired_baseline_{name}.json", paired)
    example = _trace(artifact, rows[0], x[0])
    write_json(out / f"worked_example_{name}.json", example)
    if artifact["kind"] == "rbf_svr":
        kernel_rows = [{"support_index": i, "support_z850": sv[0], "support_z940": sv[1], "support_z1050": sv[2],
                        "squared_distance": example["squared_distances"][i], "kernel": example["kernel_values"][i],
                        "dual_weight": example["dual_weights"][i], "product_mg_dl": example["kernel_products_mg_dl"][i]}
                       for i, sv in enumerate(artifact["support_vectors"])]
        write_csv(out / "worked_example_svr_rbf_kernel.csv", kernel_rows)
    resources = artifact.get("deployment_payload_float32_bytes", payload_bytes(artifact))
    return {"algorithm": name, "evaluation_role": role, "payload_float32_bytes": resources, **metric}, paired


def run_study(root: Path, out: Path):
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"Output directory must be empty: {out}")
    (out / "models").mkdir(parents=True, exist_ok=True)
    config = json.loads((root / "config/study.json").read_text())
    dataset_path = root / "data/reference/samples.csv"
    metadata = json.loads((root / "data/reference/metadata.json").read_text())
    if sha256(dataset_path) != metadata["samples_sha256"]:
        raise ValueError("Reference CSV differs from its pinned extraction")
    rows = load_samples(dataset_path)
    splits = partition(rows, config)
    write_csv(out / "split_assignments.csv", [{"sample_id": r["sample_id"], "group_id": r["group_id"], "split": k} for k, batch in splits.items() for r in batch])
    fit_x, fit_y, _ = arrays(splits["fit"])
    tune_x, tune_y, tune_g = arrays(splits["tune"])
    fitted, audit = {}, []
    training = {"fit_n":len(fit_y),"fit_sample_ids":[r["sample_id"] for r in splits["fit"]],
                "feature_min":fit_x.min(axis=0).tolist(),"feature_max":fit_x.max(axis=0).tolist(),
                "reference_min_mg_dl":float(fit_y.min()),"reference_max_mg_dl":float(fit_y.max()),
                "dataset_sha256":sha256(dataset_path),"config_sha256":sha256(root/"config/study.json")}
    for name,params in candidates(config):
        estimator=fit_model(name,params,fit_x,fit_y)
        artifact=export_model(estimator,name,params,FEATURES,config["study"]["version"])
        artifact["training"]=training
        prediction=predict_model(estimator,tune_x)
        parity=float(np.max(np.abs(predict_export(artifact,np.vstack([fit_x,tune_x]))-predict_model(estimator,np.vstack([fit_x,tune_x])))))
        if parity>1e-7:raise ArithmeticError(f"Portable export mismatch: {name}")
        key=name+":"+json.dumps(params,sort_keys=True)
        record={"candidate_id":key,"algorithm":name,"parameters_json":json.dumps(params,sort_keys=True),
                **selection_score(tune_y,prediction,tune_g),"payload_float32_bytes":payload_bytes(artifact),"portable_max_abs_error_mg_dl":parity}
        audit.append(record);fitted[key]=(estimator,artifact)
    write_csv(out/"all_tuning_candidates.csv",audit)
    comparison=[min((r for r in audit if r["algorithm"]==name),key=lambda r:(r["score_mg_dl"],r["payload_float32_bytes"],r["candidate_id"])) for name in ALGORITHMS]
    write_csv(out/"algorithm_comparison.csv",comparison)
    artifacts={}
    for record in comparison:
        name=record["algorithm"];_,artifact=fitted[record["candidate_id"]]
        artifacts[name]=artifact;write_json(out/"models"/f"{name}.json",artifact)
    z=(fit_x-fit_x.mean(axis=0))/fit_x.std(axis=0)
    singular=np.linalg.svd(z,compute_uv=False)
    write_json(out/"calibration_diagnostics.json",{"standardized_fit_rank":int(np.linalg.matrix_rank(z)),
               "standardized_fit_singular_values":singular.tolist(),"standardized_fit_condition_number":float(singular[0]/singular[-1]),
               "fit_feature_correlation":np.corrcoef(fit_x,rowvar=False).tolist(),
               "ols_vs_pls_max_tune_prediction_difference_mg_dl":float(np.max(np.abs(predict_export(artifacts["ols"],tune_x)-predict_export(artifacts["pls"],tune_x))))})
    # Freeze all four fitted candidates and the exploratory temperature model before test evaluation.
    # Requested temperature candidate: fit-only imputer/scaler/OLS; never choose by test.
    _, temperature_artifact = fit_temperature_model(splits["fit"], version=config["study"]["version"])
    write_json(out / "models/ols_temperature.json", temperature_artifact)
    temp_tune = predict_temperature(temperature_artifact, splits["tune"])
    missing_counts = {k: sum(not r["temperature_c"] for r in batch) for k, batch in splits.items()}
    write_json(out / "temperature_calibration.json", {"algorithm": "ols_temperature", "features": temperature_artifact["features"],
               "imputation": temperature_artifact["temperature_imputation"], "missing_rows_by_split": missing_counts,
               "tuning_metrics": selection_score(tune_y, temp_tune, tune_g), "role": config["study"]["temperature_role"],
               "sensor_provenance": "Source instrument metadata, not measured by TMP117; no TSL2591 data available"})
    recommendation = canonical_affine_recommendation(comparison, config["selection"], config["selection"]["hyperparameter_count"])
    write_json(out / "decision.json", recommendation)
    # Freeze these reconstructions and new exploratory model before computing their test reports.
    write_json(out / "protocol.json", {"config": config, "historical_test_already_seen": True,
               "test_metrics_used_for_model_choice": False,
               "frozen_models": {name: sha256(p) for name, p in ((p.stem, p) for p in sorted((out/"models").glob("*.json")))},
               "scope": "Four candidates chosen by fit/tune only; temperature and full spectrum are exploratory. Historical test inspection prevents confirmatory claims."})
    test_x, test_y, test_g = arrays(splits["test"])
    baseline = np.full(len(test_y), float(np.mean(fit_y)))
    metric_rows, paired_results, predictions = [], {}, {}
    for name in ALGORITHMS:
        prediction = predict_export(artifacts[name], test_x)
        row, paired = _evaluate(out, name, artifacts[name], splits["test"], test_x, prediction, baseline, config, "tune_selected_candidate_reporting_only")
        metric_rows.append(row); paired_results[name] = paired; predictions[name] = prediction
    median = temperature_artifact["temperature_imputation"]["median_c"]
    temp_test_x = prepare_temperature_rows(splits["test"], median)
    temp_prediction = predict_temperature(temperature_artifact, splits["test"])
    row, paired = _evaluate(out, "ols_temperature", temperature_artifact, splits["test"], temp_test_x, temp_prediction, baseline, config, "new_exploratory_temperature_candidate_not_selection")
    metric_rows.append(row); paired_results["ols_temperature"] = paired; predictions["ols_temperature"] = temp_prediction
    metric_rows.append({"algorithm": "fit_mean_baseline", "evaluation_role": "constant_reference_comparator", "payload_float32_bytes": 4, **errors(test_y, baseline)})
    write_csv(out / "test_comparison.csv", metric_rows)
    write_json(out / "paired_temperature_vs_ols.json", paired_cluster_bootstrap(test_y, temp_prediction, predictions["ols"], test_g, seed=config["seed"], repetitions=config["uncertainty"]["bootstrap_groups"]))
    strata = []
    for name, prediction in predictions.items():
        for lo, hi, label in ((0,70,"[0,70)"),(70,180,"[70,180)"),(180,np.inf,"[180,infinity)")):
            indices = (test_y >= lo) & (test_y < hi)
            if indices.any(): strata.append({"algorithm": name, "condition": "reference_glucose_mg_dl", "value": label, "n_groups": len(set(test_g[indices])), **errors(test_y[indices],prediction[indices])})
        observed = np.asarray([bool(r["temperature_c"]) for r in splits["test"]])
        for indices, label in ((observed,"observed_source_temperature"),(~observed,"missing_source_temperature")):
            if indices.any(): strata.append({"algorithm": name, "condition": "temperature_availability", "value": label, "n_groups": len(set(test_g[indices])), **errors(test_y[indices],prediction[indices])})
    write_csv(out / "test_condition_comparison.csv", strata)
    from .spectrum_diagnostic import run_spectrum_diagnostic
    spectrum = run_spectrum_diagnostic(root, out, splits, config)
    from .report import figures, write_report
    figures(out, test_y, predictions, baseline, paired_results, spectrum)
    write_report(out, recommendation, metric_rows, paired_results, spectrum, missing_counts, median, strata, float(baseline[0]))
    input_paths=[root/"config/study.json",*sorted((root/"data/reference").glob("*")),root/"pyproject.toml"]
    code_paths=[*sorted((root/"src/glucose_ce").glob("*.py")),*sorted((root/"scripts").glob("*.py")),*sorted((root/"tests").glob("*.py"))]
    manifest={"schema_version":3,"protocol_kind":"single_run_study","version":config["study"]["version"],
              "input_sha256":{str(p.relative_to(root)):sha256(p) for p in input_paths if p.is_file()},
              "code_sha256":{str(p.relative_to(root)):sha256(p) for p in code_paths},
              "environment":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"sklearn":sklearn.__version__},
              "artifact_sha256":{str(p.relative_to(out)):sha256(p) for p in sorted(out.rglob("*")) if p.is_file()},
              "verification_receipt":"verification.json","execution":{"study_runs":1,"pytest_invocations":0,"status":"study_complete"},
              "test_role":config["study"]["test_role"]}
    write_json(out/"manifest.json",manifest)
    return {"canonical_implementation":recommendation["canonical_implementation"],"test_n":len(test_y),
            "models":[*ALGORITHMS,"ols_temperature"],"temperature_rmse_mg_dl":row["rmse_mg_dl"],
            "full_spectrum_rmse_mg_dl":spectrum["metrics"]["rmse_mg_dl"],"output":str(out)}
