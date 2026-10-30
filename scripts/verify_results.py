#!/usr/bin/env python3
"""Verify source provenance, frozen selection, model use and numerical products."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from glucose_ce.data import arrays, load_samples, partition
from glucose_ce.io import sha256, write_json
from glucose_ce.metrics import errors
from glucose_ce.models import fit_model, predict_export, predict_model
from glucose_ce.study import choose


def read(path):
    return json.loads(path.read_text())


def verify(root: Path, out: Path):
    manifest, model, decision = [read(out / name) for name in ("manifest.json", "selected_model.json", "decision.json")]
    config = read(root / "config/study.json")
    source = root / "data/reference/samples.csv"
    metadata = read(root / "data/reference/metadata.json")
    assert sha256(source) == metadata["samples_sha256"] == manifest["source_dataset_sha256"]
    assert sha256(root / "config/study.json") == manifest["config_sha256"]
    assert sha256(root / "docs/Proposal.md") == manifest["proposal_sha256"] == read(root / "data/provenance/cleanup.json")["proposal_sha256"]
    for name, digest in manifest["artifact_sha256"].items():
        assert sha256(out / name) == digest, f"Changed result: {name}"
    for name, digest in manifest["code_sha256"].items():
        assert sha256(root / name) == digest, f"Changed code: {name}; regenerate study"
    splits = partition(load_samples(source), config)
    x, y, _ = arrays(splits["test"])
    prediction = predict_export(model, x)
    expected = errors(y, prediction)
    assert expected == read(out / "test_metrics.json")["selected"]
    assert decision["frozen_model_sha256"] == sha256(out / "selected_model.json")
    assert model["algorithm"] == decision["selected_algorithm"]
    assert model["parameters"] == decision["parameters"]
    assert decision["test_used_for_selection"] is False
    assert model["training"]["fit_sample_ids"] == [r["sample_id"] for r in splits["fit"]]
    with (out / "algorithm_comparison.csv").open(newline="") as f:
        comparison = list(csv.DictReader(f))
    for r in comparison:
        r["score_mg_dl"], r["payload_float32_bytes"] = float(r["score_mg_dl"]), int(r["payload_float32_bytes"])
    chosen, _ = choose(comparison, config["selection"]["near_best_fraction"])
    assert chosen["candidate_id"] == decision["candidate_id"]
    # Independent refit of the chosen library estimator using fit IDs only.
    fit_x, fit_y, _ = arrays(splits["fit"])
    refit = fit_model(model["algorithm"], model["parameters"], fit_x, fit_y)
    np.testing.assert_allclose(prediction, predict_model(refit, x), rtol=1e-10, atol=1e-7)
    with (out / "glucose_estimates.csv").open(newline="") as f:
        estimates = list(csv.DictReader(f))
    assert [r["sample_id"] for r in estimates] == [r["sample_id"] for r in splits["test"]]
    assert {r["model_sha256"] for r in estimates} == {sha256(out / "selected_model.json")}
    assert {r["algorithm"] for r in estimates} == {model["algorithm"]}
    np.testing.assert_array_equal([float(r["estimated_glucose_mg_dl"]) for r in estimates], prediction)
    json_rows = read(out / "glucose_estimates.json")
    assert len(json_rows) == len(estimates)
    np.testing.assert_array_equal([r["estimated_glucose_mg_dl"] for r in json_rows], prediction)
    for row, predicted, reference in zip(estimates, prediction, y):
        assert float(row["absolute_error_mg_dl"]) == abs(predicted-reference)
        if reference == 0:
            assert row["relative_error_percent"] == ""
        else:
            assert np.isclose(float(row["relative_error_percent"]), 100*abs(predicted-reference)/reference)
    example = read(out / "worked_example.json")
    assert example["sample_id"] == estimates[0]["sample_id"]
    np.testing.assert_allclose(example["estimated_glucose_mg_dl"], prediction[0], rtol=0, atol=1e-8)
    return {"passed": True, "checks": ["source and Proposal SHA256", "all result and module hashes", "group-isolated split", "frozen multi-criterion selection", "refit from fit-only matches portable model", "CSV and JSON concentrations", "zero-reference relative errors", "worked example"], "test_rows": len(y), "algorithm": model["algorithm"], "model_sha256": sha256(out / "selected_model.json")}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--results", type=Path, default=ROOT / "results/reference_run")
    p.add_argument("--receipt", type=Path)
    args = p.parse_args()
    result = verify(ROOT, args.results.resolve())
    if args.receipt: write_json(args.receipt, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
