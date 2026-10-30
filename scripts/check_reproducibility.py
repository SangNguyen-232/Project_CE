#!/usr/bin/env python3
"""Re-run the complete study and compare every deterministic numeric/text artifact."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from glucose_ce.io import sha256, write_json
from glucose_ce.study import run_study
from verify_results import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, default=ROOT / "results/reference_run")
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    verify(ROOT, args.reference)
    excluded = {"manifest.json", "host_timings.csv", "comparison.png", "glucose_test.png", "quantization_scenario.png"}
    with tempfile.TemporaryDirectory(prefix="glucose-ce-reproduce-") as d:
        out = Path(d) / "run"
        run_study(ROOT, out)
        verified = verify(ROOT, out)
        names = sorted(p.name for p in args.reference.iterdir() if p.is_file() and p.name not in excluded)
        assert set(p.name for p in out.iterdir() if p.is_file()) == set(p.name for p in args.reference.iterdir() if p.is_file())
        for name in names:
            assert sha256(args.reference / name) == sha256(out / name), f"Nonreproducible: {name}"
    result = {"passed": True, "method": "Independent complete rerun; exact SHA256 equality of all deterministic numeric/text artifacts in current pinned environment", "compared_artifacts": names, "excluded_artifacts": sorted(excluded), "excluded_reason": "Host performance varies; environment/path in manifest and font/raster PNG bytes are not scientific numerical results", "model_sha256": verified["model_sha256"]}
    if args.receipt: write_json(args.receipt, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
