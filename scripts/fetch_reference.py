#!/usr/bin/env python3
"""Fetch a pinned CC0 reference dataset and extract three measured absorbances.

The extraction uses only the Python standard library. No filtering, synthetic
spectra, concentration correction, or sample removal is performed.
"""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
DOI = "10.18710/NSHFAK"
CONVERSION = 18.0156  # mg/dL per mmol/L, glucose molar mass 180.156 g/mol.
SOURCES = [
    {"filename": "00_Readme.txt", "id": 113890, "bytes": 3124,
     "md5": "202f7cc7c9a528d65a75aceaa6222790",
     "sha256": "7e7c939d8be24a9cd05cf5c1b869405e04df32679055cfc0ea218e2be1f680f7"},
    {"filename": "CalibrationData.txt", "id": 86652, "bytes": 48515400,
     "md5": "179a38b8ba0a6183d3208513fd818ab0",
     "sha256": "d1b8b01b215d8b20bd67c1a4254c05f04542ba14645443efb5d586371c250269",
     "partition": "calibration", "rows": 273},
    {"filename": "ValidationData.txt", "id": 86651, "bytes": 18377328,
     "md5": "d5999afb2f73567da4190b7b7ffea29f",
     "sha256": "e7c8d5777febb88f38a40241ed5af98d1611b7cab72139287b194391c2cf95c4",
     "partition": "test", "rows": 120},
]
FIELDS = ["sample_id", "source_partition", "group_id", "a850", "a940", "a1050",
          "glucose_mmol_l", "glucose_mg_dl", "temperature_c", "cuvette_id",
          "acquisition_day", "source_run", "lactate_mmol_l", "ethanol_mmol_l",
          "caffeine_mmol_l", "acetaminophen_mmol_l", "source_file", "source_row"]


def verified_bytes(path: Path, spec: dict) -> bytes:
    content = path.read_bytes()
    if len(content) != spec["bytes"]:
        raise ValueError(f"Unexpected byte length: {path}")
    for algorithm in ("md5", "sha256"):
        if hashlib.new(algorithm, content).hexdigest() != spec[algorithm]:
            raise ValueError(f"{algorithm} mismatch: {path}")
    return content


def obtain(cache: Path, *, offline: bool = False) -> None:
    cache.mkdir(parents=True, exist_ok=True)
    for spec in SOURCES:
        target = cache / spec["filename"]
        if not target.exists():
            if offline:
                raise FileNotFoundError(f"Missing pinned raw source: {target}")
            # A partial download never becomes a valid cache file.
            temporary = target.with_suffix(target.suffix + ".partial")
            try:
                with urllib.request.urlopen(
                    f"https://dataverse.no/api/access/datafile/{spec['id']}", timeout=180
                ) as response, temporary.open("wb") as output:
                    while block := response.read(1024 * 1024):
                        output.write(block)
                verified_bytes(temporary, spec)
                temporary.replace(target)
            finally:
                temporary.unlink(missing_ok=True)
        verified_bytes(target, spec)


def extract_file(path: Path, spec: dict) -> list[dict]:
    verified_bytes(path, spec)
    extracted = []
    with path.open(encoding="utf-16", newline="") as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = [name.strip() for name in next(reader)]
        expected = ["Glucose (mM)", "Lactate (mM)", "Acetaminophen (mM)",
                    "Caffeine (mM)", "Ethanol (mM)", "Temperature (C)",
                    "Kuvette", "Day", "Run"]
        if header[:9] != expected:
            raise ValueError("Source metadata columns differ from the pinned export")
        wavelengths = [float(x) for x in header[9:4209]]
        if wavelengths != [400 + i / 2 for i in range(4200)]:
            raise ValueError("Unexpected wavelength grid")
        indices = [header.index(str(w)) for w in (850, 940, 1050)]
        if header[4209:] != [f"Column{i + 1}" for i in range(len(header) - 4209)]:
            raise ValueError("Unknown trailing source export columns")
        for source_row, row in enumerate(reader, start=2):
            if len(row) != len(header) or any(v.strip() for v in row[4209:]):
                raise ValueError(f"Unexpected export shape at {source_row}")
            values = [float(value.strip()) for value in row[:9]]
            glucose, lactate, apap, caffeine, ethanol, temperature, cuvette, day, run = values
            features = [float(row[index]) for index in indices]
            if not all(math.isfinite(v) for v in values[:5] + features):
                raise ValueError("Nonfinite glucose/composition or optical feature")
            if min(values[:5]) < 0:
                raise ValueError("Negative source reference concentration")
            # Group every exact five-analyte composition together, even across
            # days/runs/cuvettes. Labels are never predictors or corrected here.
            key = ",".join(format(v, ".17g") for v in values[:5])
            group = "mix-" + hashlib.sha256(key.encode("ascii")).hexdigest()[:16]
            partition = spec["partition"]
            extracted.append(dict(zip(FIELDS, [
                ("cal" if partition == "calibration" else "test") + f"-{source_row - 1:04d}",
                partition, group, *features, glucose, glucose * CONVERSION,
                temperature if math.isfinite(temperature) else "", int(cuvette),
                int(day), int(run), lactate, ethanol, caffeine, apap,
                spec["filename"], source_row,
            ])))
    if len(extracted) != spec["rows"]:
        raise ValueError("Unexpected source row count")
    return extracted


def build(cache: Path, output: Path) -> dict:
    rows = []
    for spec in SOURCES:
        if "partition" in spec:
            rows.extend(extract_file(cache / spec["filename"], spec))
    groups = {part: {r["group_id"] for r in rows if r["source_partition"] == part}
              for part in ("calibration", "test")}
    if groups["calibration"] & groups["test"]:
        raise ValueError("Reference calibration and test share an exact composition")
    output.mkdir(parents=True, exist_ok=True)
    destination = output / "samples.csv"
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    audit = {
        "schema_version": 1, "dataset_doi": DOI, "dataset_version": "2.1",
        "license": "CC0-1.0", "extraction_version": "1.0.0",
        "classification": "external_experimental_reference_dataset",
        "feature_names": ["a850", "a940", "a1050"],
        "feature_unit": "source instrument absorbance AU; logarithm base unspecified by source",
        "target": "glucose_mg_dl", "target_unit": "mg/dL",
        "source_target_unit": "mmol/L", "mg_dl_per_mmol_l": CONVERSION,
        "samples_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
        "rows": {p: sum(r["source_partition"] == p for r in rows) for p in groups},
        "composition_groups": {p: len(g) for p, g in groups.items()},
        "composition_overlap_count": 0,
        "acquisition_days": {p: sorted({r["acquisition_day"] for r in rows
                                       if r["source_partition"] == p}) for p in groups},
        "missing_temperature_rows": {p: sum(r["temperature_c"] == "" for r in rows
                                             if r["source_partition"] == p) for p in groups},
        "source_rows_removed_by_this_project": 0,
        "group_definition": "exact five-reference-analyte composition; stable SHA256 prefix; independent of partition",
        "source_row_definition": "1-based line number including header (first measurement is line 2)",
        "source_files": [{**s, "url": f"https://dataverse.no/api/access/datafile/{s['id']}"}
                         for s in SOURCES],
        "limitations": [
            "Source optical instrument is not Proposal hardware; sample is PBS plus interferents, not distilled water alone.",
            "Three point wavelengths are not LED-band-integrated measurements; no transferable calibration is demonstrated.",
            "Source logarithm base is unspecified; do not reinterpret these values as calibrated base-10 voltage absorbance.",
            "Paper describes 42 designed mixtures; exported exact label tuples comprise 56 calibration and 35 test groups. No labels changed.",
            "Exported interferent ranges can exceed ranges summarized in the paper. Exact exported labels are retained.",
            "Calibration export already contains 273 spectra, matching the paper after its author-level removal of 86 earlier spectra.",
            "Mixture labels are prepared reference concentrations, not independently assayed blood glucose with sample-level uncertainties.",
            "Test samples were prepared separately and acquired on day 5; a single day does not estimate future between-day uncertainty.",
            "Cuvette identifiers repeat physical vessels, not independent chemical preparations.",
        ],
    }
    (output / "metadata.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    return audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "reference")
    parser.add_argument("--offline", action="store_true", help="Only verify and extract existing raw cache")
    args = parser.parse_args()
    obtain(args.cache, offline=args.offline)
    result = build(args.cache, args.output)
    print(json.dumps({key: result[key] for key in ("rows", "composition_groups", "samples_sha256")}, indent=2))


if __name__ == "__main__":
    main()
