"""Full measured spectra remain aligned; diagnostics never retune from test."""
import csv
import copy
import json
import os
from pathlib import Path
import shutil

import numpy as np
import pytest

from glucose_ce.data import FEATURES, load_samples, partition
from glucose_ce.io import sha256, write_json
import glucose_ce.spectrum_diagnostic as diagnostic


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def full_data():
    return diagnostic.load_full_spectra(ROOT)


def test_full_archive_preserves_every_source_row_and_exact_three_channel_anchors(full_data):
    spectra, ids, wavelength, reference, metadata = full_data
    rows = load_samples(ROOT / "data/reference/samples.csv")
    assert spectra.shape == (393, 4200)
    assert metadata["numeric_dtype"] == "float64"
    assert list(ids) == [r["sample_id"] for r in rows]
    np.testing.assert_array_equal(wavelength, np.arange(400, 2500, .5))
    np.testing.assert_array_equal(spectra[:, [900, 1080, 1300]],
                                  [[float(r[k]) for k in FEATURES] for r in rows])
    np.testing.assert_array_equal(reference, [float(r["glucose_mg_dl"]) for r in rows])
    assert metadata["paper"]["replication"] is False


def test_archive_loader_rejects_changed_bytes(tmp_path):
    destination = tmp_path / "data/reference"
    destination.mkdir(parents=True)
    for name in ("samples.csv", diagnostic.METADATA_NAME):
        shutil.copyfile(ROOT / "data/reference" / name, destination / name)
    (destination / diagnostic.ARCHIVE_NAME).write_bytes(b"corrupt archive")
    with pytest.raises(ValueError, match="archive SHA256"):
        diagnostic.load_full_spectra(tmp_path)


def test_original_raw_extraction_is_byte_reproducible_when_cache_available(tmp_path, full_data):
    cache = Path(os.environ.get("PROJECT_CE_RAW_CACHE", ROOT / "data/raw"))
    if not all((cache / name).is_file() for name in ("CalibrationData.txt", "ValidationData.txt")):
        pytest.skip("Optional pinned original source cache absent")
    audit = diagnostic.extract_full_spectra(ROOT, cache, tmp_path)
    assert audit == full_data[-1]
    assert sha256(tmp_path / diagnostic.ARCHIVE_NAME) == full_data[-1]["archive_sha256"]
    assert (tmp_path / diagnostic.METADATA_NAME).read_bytes() == (ROOT / "data/reference" / diagnostic.METADATA_NAME).read_bytes()


@pytest.mark.parametrize("components", [[], [0], [True], [1, 1], [1.5]])
def test_invalid_component_grid_rejected(components):
    with pytest.raises(ValueError, match="component grid"):
        diagnostic._settings({"components": components})


@pytest.fixture(scope="module")
def diagnostic_run(tmp_path_factory):
    config = json.loads((ROOT / "config/study.json").read_text())
    config["full_spectrum"] = {"components": [1, 2], "bootstrap_repetitions": 20}
    splits = partition(load_samples(ROOT / "data/reference/samples.csv"), config)
    out = tmp_path_factory.mktemp("full-spectrum-diagnostic")
    summary = diagnostic.run_spectrum_diagnostic(ROOT, out, splits, config)
    return out, config, splits, summary


def test_full_spectrum_diagnostic_freezes_fit_only_model_and_exports_consistent_test(diagnostic_run, full_data):
    out, _, splits, summary = diagnostic_run
    directory = out / "full_spectrum"
    frozen = json.loads((directory / "frozen_diagnostic.json").read_text())
    x, ids, _, _, _ = full_data
    index = {k: i for i, k in enumerate(ids)}
    fit_i = [index[r["sample_id"]] for r in splits["fit"]]
    test_i = [index[r["sample_id"]] for r in splits["test"]]
    with np.load(directory / "frozen_model.npz", allow_pickle=False) as model:
        np.testing.assert_allclose(model["fit_mean"], x[fit_i].mean(axis=0), rtol=1e-14, atol=1e-15)
        predicted = x[test_i] @ model["weights"] + model["intercept_mg_dl"]
    with (directory / "glucose_estimates.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    np.testing.assert_array_equal(predicted, [float(r["estimated_glucose_mg_dl"]) for r in rows])
    assert len(rows) == 120
    assert frozen["fit_sample_ids"] == [r["sample_id"] for r in splits["fit"]]
    assert frozen["test_used_for_component_selection"] is False
    assert frozen["purpose"] == "diagnostic_only_not_selection"
    assert summary["paper_replication"] is False
    assert frozen["model_sha256"] == sha256(directory / "frozen_model.npz")
    assert (directory / "paired_baseline.json").is_file()


def test_test_reference_changes_cannot_retune_diagnostic_components_or_coefficients(
    diagnostic_run, full_data, tmp_path, monkeypatch
):
    original_out, config, splits, original_summary = diagnostic_run
    x, ids, wavelengths, reference, metadata = full_data
    changed_reference = reference.copy()
    changed_splits = copy.deepcopy(splits)
    index = {k: i for i, k in enumerate(ids)}
    for row in changed_splits["test"]:
        row["glucose_mg_dl"] = str(float(row["glucose_mg_dl"]) + 100)
        changed_reference[index[row["sample_id"]]] += 100
    # Bypass only physical source loading to perturb held-out targets; every
    # downstream calibration and diagnostic selection runs unchanged.
    monkeypatch.setattr(diagnostic, "load_full_spectra", lambda root: (x, ids, wavelengths, changed_reference, metadata))
    changed = diagnostic.run_spectrum_diagnostic(ROOT, tmp_path, changed_splits, config)
    assert changed["n_components"] == original_summary["n_components"]
    assert (tmp_path / "full_spectrum/frozen_model.npz").read_bytes() == (original_out / "full_spectrum/frozen_model.npz").read_bytes()
    assert changed["metrics"]["bias_mg_dl"] != original_summary["metrics"]["bias_mg_dl"]


def test_overlapping_composition_groups_are_rejected(diagnostic_run, tmp_path):
    _, config, splits, _ = diagnostic_run
    changed = copy.deepcopy(splits)
    changed["test"][0]["group_id"] = changed["fit"][0]["group_id"]
    with pytest.raises(ValueError, match="composition overlap"):
        diagnostic.run_spectrum_diagnostic(ROOT, tmp_path, changed, config)
