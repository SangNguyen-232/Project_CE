"""Inference publishes complete new CSVs and never overwrites source/model data."""
import csv
import json
import os
from pathlib import Path
import sys

import pytest

import glucose_ce.cli as cli


def _fixtures(tmp_path):
    source = tmp_path / "input.csv"
    source.write_text("sample_id,a850,a940,a1050,temperature_c\nrow-1,1,2,3,\n", encoding="utf-8")
    model = tmp_path / "model.json"
    artifact = {
        "kind": "affine", "algorithm": "ols", "algorithm_version": "1.2.0",
        "features": ["a850", "a940", "a1050"],
        "weights": [10, 20, 30], "intercept_mg_dl": 5,
    }
    model.write_text(json.dumps(artifact), encoding="utf-8")
    return source, model, artifact


def _run(monkeypatch, source, model, output):
    monkeypatch.setattr(sys, "argv", ["glucose-ce", "predict", "--input", str(source),
                                     "--model", str(model), "--out", str(output)])
    cli.main()


def test_new_affine_output_is_complete_and_inputs_remain_unchanged(tmp_path, monkeypatch):
    source, model, _ = _fixtures(tmp_path)
    before = source.read_bytes(), model.read_bytes()
    output = tmp_path / "new-directory" / "predictions.csv"
    _run(monkeypatch, source, model, output)
    with output.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1
    assert rows[0]["sample_id"] == "row-1"
    assert float(rows[0]["estimated_glucose_mg_dl"]) == 145
    assert rows[0]["algorithm"] == "ols"
    assert (source.read_bytes(), model.read_bytes()) == before
    assert not list(output.parent.glob(".*.tmp"))


def test_temperature_cli_applies_only_frozen_fit_median(tmp_path, monkeypatch):
    source, model, artifact = _fixtures(tmp_path)
    artifact.update(algorithm="ols_temperature", features=[*artifact["features"], "temperature_c"],
                    weights=[10, 20, 30, 2], temperature_imputation={"median_c": 37})
    model.write_text(json.dumps(artifact), encoding="utf-8")
    output = tmp_path / "temperature.csv"
    _run(monkeypatch, source, model, output)
    with output.open(newline="", encoding="utf-8") as stream:
        row = next(csv.DictReader(stream))
    assert float(row["estimated_glucose_mg_dl"]) == 219
    assert row["temperature_c"] == ""
    assert row["algorithm"] == "ols_temperature"


@pytest.mark.parametrize("target", ["input", "model"])
@pytest.mark.parametrize("alias", ["same", "symlink", "hardlink"])
def test_input_or_model_alias_is_refused_without_modification(tmp_path, monkeypatch, target, alias):
    source, model, _ = _fixtures(tmp_path)
    protected = source if target == "input" else model
    before = source.read_bytes(), model.read_bytes()
    output = protected if alias == "same" else tmp_path / f"{alias}-alias"
    if alias == "symlink":
        output.symlink_to(protected)
    elif alias == "hardlink":
        os.link(protected, output)
    with pytest.raises(SystemExit) as error:
        _run(monkeypatch, source, model, output)
    assert error.value.code == 2
    assert (source.read_bytes(), model.read_bytes()) == before
    assert output.exists()


@pytest.mark.parametrize("dangling_symlink", [False, True])
def test_existing_output_or_dangling_symlink_is_never_replaced(tmp_path, monkeypatch, dangling_symlink):
    source, model, _ = _fixtures(tmp_path)
    output = tmp_path / "existing.csv"
    if dangling_symlink:
        target = tmp_path / "not-created.csv"
        output.symlink_to(target)
    else:
        output.write_text("retain this result", encoding="utf-8")
    with pytest.raises(SystemExit) as error:
        _run(monkeypatch, source, model, output)
    assert error.value.code == 2
    if dangling_symlink:
        assert output.is_symlink() and not target.exists()
    else:
        assert output.read_text() == "retain this result"


def test_invalid_model_input_does_not_create_an_output(tmp_path, monkeypatch):
    source, model, _ = _fixtures(tmp_path)
    source.write_text("a850,a940,a1050\n1,not-a-number,3\n", encoding="utf-8")
    output = tmp_path / "predictions.csv"
    with pytest.raises(ValueError):
        _run(monkeypatch, source, model, output)
    assert not output.exists()
    assert not list(tmp_path.glob(".*.tmp"))


def test_competing_writer_cannot_be_clobbered_between_validation_and_publish(tmp_path, monkeypatch):
    source, model, _ = _fixtures(tmp_path)
    output = tmp_path / "predictions.csv"
    real_link = os.link

    def competing_link(temporary, destination):
        Path(destination).write_text("concurrent complete result", encoding="utf-8")
        return real_link(temporary, destination)

    monkeypatch.setattr(cli.os, "link", competing_link)
    with pytest.raises(SystemExit) as error:
        _run(monkeypatch, source, model, output)
    assert error.value.code == 2
    assert output.read_text() == "concurrent complete result"
    assert not list(tmp_path.glob(".*.tmp"))
