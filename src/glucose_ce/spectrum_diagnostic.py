"""Full-spectrum PLS as a post-freeze information diagnostic, never an MCU candidate.

The entire pinned 400--2499.5 nm measured spectrum is used without smoothing,
derivatives, sample removal or the original paper's wavelength downweighting.
Consequently this is a diagnostic on the source dataset, not a replication of
the paper's preprocessing or reported accuracy.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from sklearn.cross_decomposition import PLSRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .data import FEATURES, arrays, load_samples
from .io import sha256, write_csv, write_json
from .metrics import cluster_bootstrap, errors, selection_score
from .paired import paired_cluster_bootstrap


PAPER_URL = "https://onlinelibrary.wiley.com/doi/full/10.1002/jbio.202000450"
ARCHIVE_NAME = "full_spectra.npz"
METADATA_NAME = "full_spectra_metadata.json"
DEFAULT_COMPONENTS = [1, 2, 3, 5, 8, 10, 15]


def _array_sha256(value):
    return hashlib.sha256(np.ascontiguousarray(value).tobytes()).hexdigest()


def extract_full_spectra(root: Path, cache: Path, output: Path | None = None) -> dict:
    """Extract all measured channels and align every row to the bundled CSV.

    Raw files must already be downloaded by scripts/fetch_reference.py. Their
    pinned byte length, MD5 and SHA256 are checked before any cell is parsed.
    """
    root, cache = Path(root), Path(cache)
    output = Path(output) if output is not None else root / "data/reference"
    spec = importlib.util.spec_from_file_location("_ce_full_spectrum_source", root / "scripts/fetch_reference.py")
    fetch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fetch)
    rows = load_samples(root / "data/reference/samples.csv")
    expected_meta = ["Glucose (mM)", "Lactate (mM)", "Acetaminophen (mM)",
                     "Caffeine (mM)", "Ethanol (mM)", "Temperature (C)",
                     "Kuvette", "Day", "Run"]
    spectra, ids, targets = [], [], []
    wavelengths = np.arange(400.0, 2500.0, 0.5)
    for source in fetch.SOURCES:
        if "partition" not in source:
            continue
        path = cache / source["filename"]
        fetch.verified_bytes(path, source)
        expected_rows = [r for r in rows if r["source_file"] == source["filename"]]
        with path.open(encoding="utf-16", newline="") as handle:
            reader = csv.reader(handle, delimiter="\t")
            header = [v.strip() for v in next(reader)]
            if header[:9] != expected_meta or not np.array_equal(
                np.asarray(header[9:4209], dtype=float), wavelengths
            ):
                raise ValueError("Pinned full-spectrum schema/wavelength grid changed")
            if header[4209:] != [f"Column{i+1}" for i in range(len(header)-4209)]:
                raise ValueError("Unknown trailing export columns")
            observed = 0
            for line, cells in enumerate(reader, start=2):
                if len(cells) != len(header) or any(v.strip() for v in cells[4209:]):
                    raise ValueError(f"Unexpected full-spectrum export row {line}")
                if observed >= len(expected_rows):
                    raise ValueError("Unexpected extra measured source row")
                expected = expected_rows[observed]
                values = np.asarray(cells[9:4209], dtype=np.float64)
                if not np.isfinite(values).all() or values.shape != (4200,):
                    raise ValueError("Full-spectrum diagnostic requires finite measured channels")
                if int(expected["source_row"]) != line or float(cells[0]) != float(expected["glucose_mmol_l"]):
                    raise ValueError("Full-spectrum/source CSV target or row alignment mismatch")
                anchors = values[[int(2*(w-400)) for w in (850, 940, 1050)]]
                if not np.array_equal(anchors, [float(expected[k]) for k in FEATURES]):
                    raise ValueError("Full-spectrum/source CSV optical anchor mismatch")
                spectra.append(values)
                ids.append(expected["sample_id"])
                targets.append(float(expected["glucose_mg_dl"]))
                observed += 1
            if observed != source["rows"] or observed != len(expected_rows):
                raise ValueError("Pinned full-spectrum row count changed")
    x = np.asarray(spectra, dtype=np.float64)
    sample_ids, y = np.asarray(ids), np.asarray(targets, dtype=np.float64)
    if list(sample_ids) != [r["sample_id"] for r in rows] or x.shape != (393, 4200):
        raise ValueError("Full-spectrum archive does not preserve all compact source rows")
    output.mkdir(parents=True, exist_ok=True)
    archive = output / ARCHIVE_NAME
    np.savez_compressed(archive, spectra=x, sample_ids=sample_ids, wavelength_nm=wavelengths, reference_mg_dl=y)
    metadata = {
        "schema_version": 1, "classification": "externally_measured_full_spectrum_diagnostic_input",
        "dataset_doi": "10.18710/NSHFAK", "dataset_version": "2.1", "license": "CC0-1.0",
        "archive_sha256": sha256(archive), "compact_samples_sha256": sha256(root / "data/reference/samples.csv"),
        "rows": 393, "channels": 4200, "shape": list(x.shape), "numeric_dtype": "float64",
        "wavelength_nm": {"start": 400.0, "stop": 2499.5, "step": 0.5},
        "input_unit": "source instrument absorbance AU; logarithm base unspecified",
        "spectra_array_sha256": _array_sha256(x), "reference_array_sha256": _array_sha256(y),
        "source_files": [s for s in fetch.SOURCES if "partition" in s],
        "extraction": "All4200 optical cells from every pinned source row; exact float64 parsing; no filter, derivative, downweighting or row removal",
        "paper": {"url": PAPER_URL, "verified_section": "2.3 Chemometric analysis",
                  "original_method": "Downweights water/detector regions, leaving2956 unweighted channels; Matlab PLS and grouped leave10out CV",
                  "replication": False,
                  "difference": "This diagnostic uses all4200 channels equally after fit-only standardization and the project's fixed fit/tune/test split"},
        "purpose": "Post-freeze diagnostic of spectral information; excluded from three-channel hardware algorithm selection",
        "limits": ["No Proposal hardware measurements", "Broader wavelength availability and different detectors than Proposal",
                   "Good prediction would not identify a unique glucose absorption mechanism or validate clinical accuracy"]}
    write_json(output / METADATA_NAME, metadata)
    return metadata


def load_full_spectra(root: Path):
    """Verify the archive and row-level optical/target anchors before fitting."""
    root = Path(root)
    directory = root / "data/reference"
    metadata = json.loads((directory / METADATA_NAME).read_text())
    archive = directory / ARCHIVE_NAME
    if sha256(archive) != metadata["archive_sha256"]:
        raise ValueError("Full-spectrum archive SHA256 mismatch")
    if sha256(directory / "samples.csv") != metadata["compact_samples_sha256"]:
        raise ValueError("Full-spectrum archive compact source SHA256 mismatch")
    with np.load(archive, allow_pickle=False) as data:
        expected = {"spectra", "sample_ids", "wavelength_nm", "reference_mg_dl"}
        if set(data.files) != expected:
            raise ValueError("Unexpected full-spectrum archive members")
        x, ids, wave, y = [data[k].copy() for k in ("spectra", "sample_ids", "wavelength_nm", "reference_mg_dl")]
    rows = load_samples(directory / "samples.csv")
    if x.shape != (len(rows), len(wave)) or x.shape != tuple(metadata["shape"]) or y.shape != (len(rows),):
        raise ValueError("Full-spectrum archive shape mismatch")
    if not np.isfinite(x).all() or not np.isfinite(y).all() or not np.array_equal(wave, np.arange(400, 2500, .5)):
        raise ValueError("Invalid full-spectrum numeric cells or wavelength grid")
    if list(ids) != [r["sample_id"] for r in rows] or len(set(ids)) != len(ids):
        raise ValueError("Full-spectrum sample ID order/alignment mismatch")
    if _array_sha256(x) != metadata["spectra_array_sha256"] or _array_sha256(y) != metadata["reference_array_sha256"]:
        raise ValueError("Full-spectrum array SHA256 mismatch")
    if not np.array_equal(y, [float(r["glucose_mg_dl"]) for r in rows]):
        raise ValueError("Full-spectrum reference alignment mismatch")
    compact = np.asarray([[float(r[k]) for k in FEATURES] for r in rows])
    if not np.array_equal(x[:, [900, 1080, 1300]], compact):
        raise ValueError("Full-spectrum optical anchor alignment mismatch")
    return x, ids, wave, y, metadata


def _settings(config):
    settings = config.get("full_spectrum", config)
    grid = settings.get("components", settings.get("component_grid", DEFAULT_COMPONENTS))
    if not grid or any(isinstance(k, bool) or not isinstance(k, int) or k < 1 for k in grid) or len(set(grid)) != len(grid):
        raise ValueError("Full-spectrum component grid must contain distinct positive integers")
    seed = int(config.get("seed", settings.get("seed", 20261030)))
    repetitions = int(settings.get("bootstrap_repetitions", config.get("uncertainty", {}).get("bootstrap_groups", 1000)))
    return list(grid), seed, repetitions


def run_spectrum_diagnostic(root: Path, out: Path, splits: dict, config: dict) -> dict:
    """Fit only on fit, choose diagnostic components on tune, then evaluate test.

    This function never returns a candidate for the original hardware selection.
    Its component search was added after the original test was visible; its
    result must remain exploratory even though no test labels tune components.
    """
    root, out = Path(root), Path(out) / "full_spectrum"
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Full-spectrum diagnostic output directory must be empty")
    grid, seed, repetitions = _settings(config)
    x, ids, wavelengths, reference, metadata = load_full_spectra(root)
    index = {str(k): i for i, k in enumerate(ids)}
    sample_sets = [{r["sample_id"] for r in splits[k]} for k in ("fit", "tune", "test")]
    if any(sample_sets[i] & sample_sets[j] for i, j in ((0, 1), (0, 2), (1, 2))):
        raise ValueError("Full-spectrum fit/tune/test sample overlap")
    if set.union(*sample_sets) != set(ids):
        raise ValueError("Full-spectrum diagnostic must preserve all source samples across the supplied splits")
    group_sets = [{r["group_id"] for r in splits[k]} for k in ("fit", "tune", "test")]
    if any(group_sets[i] & group_sets[j] for i, j in ((0, 1), (0, 2), (1, 2))):
        raise ValueError("Full-spectrum fit/tune/test composition overlap")
    indices = {k: np.asarray([index[r["sample_id"]] for r in splits[k]]) for k in splits}
    for key in ("fit", "tune", "test"):
        if not np.array_equal(reference[indices[key]], [float(r["glucose_mg_dl"]) for r in splits[key]]):
            raise ValueError("Full-spectrum split/source target alignment mismatch")
    fit_i, tune_i = indices["fit"], indices["tune"]
    if max(grid) > min(len(fit_i)-1, x.shape[1]):
        raise ValueError("Full-spectrum component count exceeds the centered fit dimensions")
    tune_g = np.asarray([r["group_id"] for r in splits["tune"]])
    audit, fitted = [], {}
    for k in grid:
        estimator = make_pipeline(StandardScaler(), PLSRegression(n_components=k, scale=False))
        estimator.fit(x[fit_i], reference[fit_i])
        pred = estimator.predict(x[tune_i]).reshape(-1)
        row = {"n_components": k, **selection_score(reference[tune_i], pred, tune_g), "purpose": "diagnostic_only"}
        audit.append(row); fitted[k] = estimator
    write_csv(out / "tuning_grid.csv", audit)
    best = min(audit, key=lambda r: (r["score_mg_dl"], r["n_components"]))
    estimator = fitted[best["n_components"]]
    scaler, pls = estimator.steps[0][1], estimator.steps[1][1]
    beta_z = (pls.x_rotations_ @ pls.y_loadings_.T)[:, 0] * pls._y_std[0]
    weights = beta_z / scaler.scale_
    intercept = float(pls._y_mean[0] - (scaler.mean_ / scaler.scale_ + pls._x_mean) @ beta_z)
    observed = np.concatenate([fit_i, tune_i])
    parity = float(np.max(np.abs((x[observed] @ weights + intercept) - estimator.predict(x[observed]).reshape(-1))))
    if parity > 1e-6:
        raise ArithmeticError(f"Full-spectrum affine export mismatch: {parity}")
    model_path = out / "frozen_model.npz"
    np.savez_compressed(model_path, weights=weights, intercept_mg_dl=np.asarray(intercept), wavelength_nm=wavelengths,
                        fit_mean=scaler.mean_, fit_scale=scaler.scale_)
    frozen = {
        "algorithm": "pls_full_spectrum", "purpose": "diagnostic_only_not_selection",
        "status": "post_original_freeze_exploratory_analysis", "n_components": best["n_components"],
        "features": 4200, "wavelength_nm": metadata["wavelength_nm"],
        "component_grid": grid, "component_selection": "minimum tuning Q, then fewer components on exact tie",
        "selected_at_upper_component_grid_bound": bool(best["n_components"] == max(grid)),
        "test_used_for_component_selection": False, "refit_on_tune": False,
        "fit_sample_ids": [r["sample_id"] for r in splits["fit"]],
        "tune_sample_ids": [r["sample_id"] for r in splits["tune"]],
        "source_archive_sha256": metadata["archive_sha256"], "model_sha256": sha256(model_path),
        "portable_max_abs_difference_fit_tune_mg_dl": parity,
        "paper_replication": False, "paper_method_difference": metadata["paper"]["difference"],
        "preprocessing": "fit-only per-wavelength StandardScaler; PLS scale=False; no spectral filters or downweighting",
        "selection_scope": "Component search is separate from the four hardware-compatible candidates; excluded from final algorithm selection"}
    # Freeze diagnostics before reading predictions or performance on test.
    write_json(out / "frozen_diagnostic.json", frozen)
    test_i = indices["test"]
    prediction = x[test_i] @ weights + intercept
    truth = reference[test_i]
    baseline = np.full(len(test_i), float(np.mean(reference[fit_i])))
    test_g = np.asarray([r["group_id"] for r in splits["test"]])
    estimates = []
    for row, pred, actual, base in zip(splits["test"], prediction, truth, baseline):
        estimates.append({"sample_id": row["sample_id"], "group_id": row["group_id"],
                          "source_file": row["source_file"], "source_row": row["source_row"],
                          "algorithm": "pls_full_spectrum", "n_components": best["n_components"],
                          "model_sha256": frozen["model_sha256"],
                          "estimated_glucose_mg_dl": float(pred), "reference_glucose_mg_dl": float(actual),
                          "fit_mean_baseline_mg_dl": float(base), "absolute_error_mg_dl": float(abs(pred-actual)),
                          "relative_error_percent": float(100*abs(pred-actual)/actual) if actual > 0 else None,
                          "status": "diagnostic_only_external_instrument_not_hardware_candidate"})
    write_csv(out / "glucose_estimates.csv", estimates)
    metrics = errors(truth, prediction)
    baseline_metrics = errors(truth, baseline)
    write_json(out / "test_metrics.json", {"diagnostic": metrics, "fit_mean_baseline": baseline_metrics,
                                          "purpose": "diagnostic_only", "used_for_original_algorithm_selection": False})
    write_json(out / "uncertainty.json", cluster_bootstrap(truth, prediction, test_g, seed=seed, repetitions=repetitions))
    paired = paired_cluster_bootstrap(truth, prediction, baseline, test_g, seed=seed, repetitions=repetitions)
    write_json(out / "paired_baseline.json", paired)
    summary = {"algorithm": "pls_full_spectrum", "purpose": "diagnostic_only_not_selection",
               "n_components": best["n_components"], "channels": 4200, "metrics": metrics,
               "fit_mean_baseline_metrics": baseline_metrics, "model_sha256": frozen["model_sha256"],
               "paired_baseline": paired,
               "selected_at_upper_component_grid_bound": frozen["selected_at_upper_component_grid_bound"],
               "paper_replication": False,
               "interpretation": "Broader-spectrum predictability is evaluated separately; any improvement is not proof of information at850/940/1050nm or validation of Proposal hardware"}
    write_json(out / "summary.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    extract = commands.add_parser("extract", help="Verify pinned raw files and archive all measured spectral channels")
    extract.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    extract.add_argument("--cache", type=Path, required=True)
    extract.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "extract":
        result = extract_full_spectra(args.root, args.cache, args.output)
        print(json.dumps({k: result[k] for k in ("rows", "channels", "archive_sha256")}, indent=2))


if __name__ == "__main__":
    main()
