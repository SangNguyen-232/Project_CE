"""Protocol tests: group isolation, auditable selection and frozen-model use."""
import csv
import json
from pathlib import Path
import shutil

import numpy as np
import pytest

from glucose_ce.data import arrays, load_samples, partition
from glucose_ce.io import sha256
from glucose_ce.models import predict_export
from glucose_ce.study import choose, run_study


ROOT = Path(__file__).resolve().parents[1]


def test_resource_preference_applies_only_inside_composite_envelope():
    rows = [
        {"algorithm": "svr_rbf", "score_mg_dl": 100.0, "payload_float32_bytes": 1800},
        {"algorithm": "ridge", "score_mg_dl": 104.0, "payload_float32_bytes": 16},
        {"algorithm": "ols", "score_mg_dl": 106.0, "payload_float32_bytes": 16},
    ]
    selected, pool = choose(rows, 0.05)
    assert selected["algorithm"] == "ridge"
    assert {r["algorithm"] for r in pool} == {"svr_rbf", "ridge"}
    assert choose(rows, 0)[0]["algorithm"] == "svr_rbf"


def test_equal_payload_prefers_composite_then_fixed_name():
    rows = [
        {"algorithm": "ridge", "score_mg_dl": 10.0, "payload_float32_bytes": 16},
        {"algorithm": "ols", "score_mg_dl": 10.0, "payload_float32_bytes": 16},
        {"algorithm": "pls", "score_mg_dl": 10.1, "payload_float32_bytes": 16},
    ]
    assert choose(rows, 0.05)[0]["algorithm"] == "ols"


def test_every_measured_reference_row_retained_with_disjoint_compositions():
    rows = load_samples(ROOT / "data/reference/samples.csv")
    config = json.loads((ROOT / "config/study.json").read_text())
    splits = partition(rows, config)
    assert len(rows) == 393
    assert len(splits["test"]) == 120
    assert sum(map(len, splits.values())) == len(rows)
    assert {r["sample_id"] for batch in splits.values() for r in batch} == {r["sample_id"] for r in rows}
    group_sets = {k: {r["group_id"] for r in batch} for k, batch in splits.items()}
    for a, b in (("fit", "tune"), ("fit", "test"), ("tune", "test")):
        assert not group_sets[a] & group_sets[b]
    assert partition(rows, config) == splits


def _isolated_root(path):
    for name in ("config/study.json", "data/reference/samples.csv", "docs/Proposal.md"):
        target = path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    return path


@pytest.fixture(scope="module")
def study_result(tmp_path_factory):
    root = _isolated_root(tmp_path_factory.mktemp("isolated-study"))
    out = root / "result"
    summary = run_study(root, out)
    return root, out, summary


def test_full_study_uses_exact_selected_export_and_hashes_every_product(study_result):
    root, out, summary = study_result
    model = json.loads((out / "selected_model.json").read_text())
    decision = json.loads((out / "decision.json").read_text())
    manifest = json.loads((out / "manifest.json").read_text())
    with (out / "glucose_estimates.csv").open(newline="") as stream:
        estimates = list(csv.DictReader(stream))
    x = [[float(r[k]) for k in model["features"]] for r in estimates]
    np.testing.assert_allclose([float(r["estimated_glucose_mg_dl"]) for r in estimates], predict_export(model, x), rtol=0, atol=1e-10)
    assert len(estimates) == summary["test_n"] == 120
    assert {r["algorithm"] for r in estimates} == {decision["selected_algorithm"]}
    assert {r["model_sha256"] for r in estimates} == {sha256(out / "selected_model.json")}
    assert decision["frozen_model_sha256"] == sha256(out / "selected_model.json")
    assert decision["test_used_for_selection"] is False
    assert manifest["source_dataset_sha256"] == sha256(root / "data/reference/samples.csv")
    for filename, digest in manifest["artifact_sha256"].items():
        assert sha256(out / filename) == digest
    assert (out / "REPORT.vi.md").is_file()
    assert list(out.glob("*.png"))
    # The fitted sample list must contain neither tuning nor test identifiers.
    splits = partition(load_samples(root / "data/reference/samples.csv"), json.loads((root / "config/study.json").read_text()))
    assert set(model["training"]["fit_sample_ids"]) == {r["sample_id"] for r in splits["fit"]}


def test_test_reference_changes_cannot_change_selected_algorithm_or_predictions(study_result, tmp_path, monkeypatch):
    original_root, original_out, _ = study_result
    modified_root = _isolated_root(tmp_path / "modified")
    path = modified_root / "data/reference/samples.csv"
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    # Keep measured features, fit/tune and group assignments fixed; only change
    # test labels, consistently in both units, to expose target leakage.
    for row in rows:
        if row["source_partition"] == "test":
            mmol_l = float(row["glucose_mmol_l"]) + 10
            row["glucose_mmol_l"] = repr(mmol_l)
            row["glucose_mg_dl"] = repr(mmol_l * 18.0156)
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    # Visualization is orthogonal to leakage; do not render it a second time.
    import glucose_ce.plots
    import glucose_ce.report
    monkeypatch.setattr(glucose_ce.plots, "figures", lambda *args: None)
    monkeypatch.setattr(glucose_ce.report, "write_report", lambda *args: None)
    changed_out = modified_root / "result"
    run_study(modified_root, changed_out)
    original = json.loads((original_out / "decision.json").read_text())
    changed = json.loads((changed_out / "decision.json").read_text())
    for key in ("selected_algorithm", "candidate_id", "parameters", "eligible_candidate_ids", "selected_tuning_metrics", "sensitivity_diagnostic"):
        assert original[key] == changed[key]
    original_model = json.loads((original_out / "selected_model.json").read_text())
    changed_model = json.loads((changed_out / "selected_model.json").read_text())
    # Provenance dataset hashes properly change, while mathematical parameters do not.
    assert original_model.pop("training")["dataset_sha256"] != changed_model.pop("training")["dataset_sha256"]
    assert original_model == changed_model
    original_metrics = json.loads((original_out / "test_metrics.json").read_text())["selected"]
    changed_metrics = json.loads((changed_out / "test_metrics.json").read_text())["selected"]
    assert original_metrics["bias_mg_dl"] != changed_metrics["bias_mg_dl"]


def test_nonempty_output_directory_refused(study_result):
    root, out, _ = study_result
    with pytest.raises(ValueError, match="must be empty"):
        run_study(root, out)
