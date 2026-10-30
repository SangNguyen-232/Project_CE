#!/usr/bin/env python3
"""Replace results/run with exactly one study run, one pytest run and verification.

Install dependencies with: python -m pip install -e '.[test]'
Then execute this script. Inputs and source stay outside the generated output.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ.setdefault("MPLCONFIGDIR", "/tmp/project-ce-mpl")
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from glucose_ce.io import sha256, write_json
from glucose_ce.study import run_study
from verify_results import verify


def main():
    out = ROOT / "results/run"
    if (ROOT / "results").is_symlink() or out.is_symlink():
        raise ValueError("Generated output must be a real project directory, not a symlink")
    if out.exists():
        shutil.rmtree(out)
    summary = run_study(ROOT, out)
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "GLUCOSE_CE_RESULTS": str(out)}
    # Integration tests inspect this same output. Unit-test scratch products
    # live outside the project and are removed when this single pytest exits.
    with tempfile.TemporaryDirectory(prefix="ce-single-test-") as temporary:
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
             "--basetemp", temporary, "--junitxml", str(out / "pytest.xml")],
            cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
    print(completed.stdout, end="")
    manifest = json.loads((out / "manifest.json").read_text())
    manifest["execution"] = {"study_runs": 1, "pytest_invocations": 1,
                             "pytest_exit_code": completed.returncode,
                             "status": "tests_passed" if completed.returncode == 0 else "tests_failed"}
    manifest["artifact_sha256"] = {str(p.relative_to(out)): sha256(p) for p in sorted(out.rglob("*"))
                                    if p.is_file() and p.name not in {"manifest.json", "verification.json"}}
    write_json(out / "manifest.json", manifest)
    if completed.returncode:
        raise SystemExit(completed.returncode)
    verification = verify(ROOT, out)
    write_json(out / "verification.json", verification)
    print(json.dumps({**summary, "execution": manifest["execution"], "verification_passed": verification["passed"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
