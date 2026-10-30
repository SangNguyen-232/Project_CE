"""Check measured reference data, provenance and source-parser failure modes."""

import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "data" / "reference"
MODULE_SPEC = importlib.util.spec_from_file_location(
    "fetch_reference_under_test", ROOT / "scripts" / "fetch_reference.py"
)
FETCH = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(FETCH)


@pytest.fixture(scope="module")
def bundled():
    with (REFERENCE / "samples.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    metadata = json.loads((REFERENCE / "metadata.json").read_text(encoding="utf-8"))
    return rows, metadata


def test_bundled_csv_is_the_frozen_complete_extraction(bundled):
    rows, metadata = bundled
    digest = hashlib.sha256((REFERENCE / "samples.csv").read_bytes()).hexdigest()
    assert digest == metadata["samples_sha256"]
    assert digest == "a372411aff6fc88d7f43c1a4f31ed7095ae2ebb41083550e074d78285e74d579"
    assert len(rows) == 393
    assert len({r["sample_id"] for r in rows}) == 393
    for filename, partition, count in [
        ("CalibrationData.txt", "calibration", 273),
        ("ValidationData.txt", "test", 120),
    ]:
        selected = [r for r in rows if r["source_file"] == filename]
        assert len(selected) == count
        assert {r["source_partition"] for r in selected} == {partition}
        assert sorted(int(r["source_row"]) for r in selected) == list(range(2, count + 2))
    assert metadata["source_rows_removed_by_this_project"] == 0
    # Independent anchors from the original UTF-16 export, not model results.
    first = rows[0]
    assert first["sample_id"] == "cal-0001"
    assert [float(first[k]) for k in ("a850", "a940", "a1050")] == [
        0.0199048519134521, 0.0274149477481842, 0.0245300531387329
    ]


def test_pinned_sources_match_bundled_repository_snapshot(bundled):
    _, metadata = bundled
    snapshot = json.loads((REFERENCE / "repository_metadata.json").read_text(encoding="utf-8"))
    version = snapshot["data"]["latestVersion"]
    assert (version["versionNumber"], version["versionMinorNumber"]) == (2, 1)
    assert version["license"]["rightsIdentifier"] == "CC0-1.0"
    assert metadata["dataset_doi"] == "10.18710/NSHFAK"
    files = {entry["dataFile"]["filename"]: entry["dataFile"] for entry in version["files"]}
    assert len(FETCH.SOURCES) == 3
    for pinned in FETCH.SOURCES:
        source = files[pinned["filename"]]
        assert (source["id"], source["filesize"], source["md5"]) == (
            pinned["id"], pinned["bytes"], pinned["md5"]
        )
        exported = next(s for s in metadata["source_files"] if s["filename"] == pinned["filename"])
        assert exported["sha256"] == pinned["sha256"]
    readme = REFERENCE / "source_readme.txt"
    FETCH.verified_bytes(readme, FETCH.SOURCES[0])


def test_optical_inputs_units_and_missing_metadata_are_not_fabricated(bundled):
    rows, metadata = bundled
    assert metadata["feature_names"] == ["a850", "a940", "a1050"]
    assert "unspecified" in metadata["feature_unit"]
    assert metadata["classification"] == "external_experimental_reference_dataset"
    for row in rows:
        assert all(math.isfinite(float(row[k])) for k in metadata["feature_names"])
        reference = float(row["glucose_mmol_l"])
        assert reference >= 0
        assert float(row["glucose_mg_dl"]) == reference * 18.0156
    assert sum(float(r["glucose_mg_dl"]) == 0 for r in rows) == 69
    assert sum(r["temperature_c"] == "" for r in rows) == 27
    assert sum(r["temperature_c"] == "" and r["source_partition"] == "test" for r in rows) == 6


def test_grouping_keeps_exact_replicate_compositions_together(bundled):
    rows, _ = bundled
    composition_to_group = {}
    group_to_composition = {}
    keys = ["glucose_mmol_l", "lactate_mmol_l", "acetaminophen_mmol_l",
            "caffeine_mmol_l", "ethanol_mmol_l"]
    for row in rows:
        composition = tuple(float(row[key]) for key in keys)
        group = row["group_id"]
        assert composition_to_group.setdefault(composition, group) == group
        assert group_to_composition.setdefault(group, composition) == composition
    calibration = {r["group_id"] for r in rows if r["source_partition"] == "calibration"}
    test = {r["group_id"] for r in rows if r["source_partition"] == "test"}
    assert (len(calibration), len(test)) == (56, 35)
    assert calibration.isdisjoint(test)
    assert {int(r["acquisition_day"]) for r in rows if r["source_partition"] == "test"} == {5}


def test_download_verification_rejects_truncation_and_same_size_corruption(tmp_path):
    path = tmp_path / "download.txt"
    content = b"a verified public source\n"
    specification = {"bytes": len(content),
                     "md5": hashlib.md5(content).hexdigest(),
                     "sha256": hashlib.sha256(content).hexdigest()}
    path.write_bytes(content)
    assert FETCH.verified_bytes(path, specification) == content
    path.write_bytes(content[:-1])
    with pytest.raises(ValueError, match="byte length"):
        FETCH.verified_bytes(path, specification)
    path.write_bytes(b"X" + content[1:])
    with pytest.raises(ValueError, match="md5 mismatch"):
        FETCH.verified_bytes(path, specification)
    # Even a matching MD5 field cannot bypass the independently pinned SHA256.
    specification["md5"] = hashlib.md5(path.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="sha256 mismatch"):
        FETCH.verified_bytes(path, specification)


@pytest.mark.parametrize("corrupt", ["metadata_header", "wavelength_grid"])
def test_parser_rejects_changed_schema_even_with_matching_file_hash(tmp_path, corrupt):
    header = ["Glucose (mM)", "Lactate (mM)", "Acetaminophen (mM)",
              "Caffeine (mM)", "Ethanol (mM)", "Temperature (C)", "Kuvette", "Day", "Run"]
    header.extend(format(400 + i / 2, "g") for i in range(4200))
    if corrupt == "metadata_header":
        header[0] = "Unspecified concentration"
        message = "metadata columns"
    else:
        header[100] = "999.25"
        message = "wavelength grid"
    path = tmp_path / "changed-export.txt"
    with path.open("w", encoding="utf-16", newline="") as handle:
        writer = csv.writer(handle, delimiter="\t")
        writer.writerow(header)
        writer.writerow([1, 0, 0, 0, 0, 37, 2, 5, 4] + [0.1] * 4200)
    content = path.read_bytes()
    spec = {"bytes": len(content), "md5": hashlib.md5(content).hexdigest(),
            "sha256": hashlib.sha256(content).hexdigest(), "partition": "test", "rows": 1,
            "filename": path.name}
    with pytest.raises(ValueError, match=message):
        FETCH.extract_file(path, spec)


def test_original_raw_cache_maps_every_selected_value_to_its_original_source_line(bundled):
    # Optional source audit: never require a developer's temporary directory.
    # Set PROJECT_CE_RAW_CACHE to any independently downloaded pinned raw cache.
    cache = Path(os.environ.get("PROJECT_CE_RAW_CACHE", ROOT / "data" / "raw"))
    if not all((cache / s["filename"]).is_file() for s in FETCH.SOURCES):
        pytest.skip("Optional original raw cache absent; bundled integrity checks still run")
    rows, _ = bundled
    for pinned in FETCH.SOURCES:
        FETCH.verified_bytes(cache / pinned["filename"], pinned)
        if "partition" not in pinned:
            continue
        selected = {int(r["source_row"]): r for r in rows if r["source_file"] == pinned["filename"]}
        with (cache / pinned["filename"]).open(encoding="utf-16", newline="") as handle:
            reader = csv.reader(handle, delimiter="\t")
            header = next(reader)
            # Compute indices from the grid, independently of the production header lookup.
            indices = [9 + 2 * (w - 400) for w in (850, 940, 1050)]
            assert [float(header[i]) for i in indices] == [850, 940, 1050]
            for line, original in enumerate(reader, start=2):
                exported = selected.pop(line)
                assert [float(exported[k]) for k in ("a850", "a940", "a1050")] == [
                    float(original[i]) for i in indices
                ]
                assert float(exported["glucose_mmol_l"]) == float(original[0])
                assert float(exported["ethanol_mmol_l"]) == float(original[4])
                temperature = float(original[5])
                assert (exported["temperature_c"] == "") == math.isnan(temperature)
        assert not selected
