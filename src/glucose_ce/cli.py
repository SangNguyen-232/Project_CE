"""Run comparison or apply its exact frozen model to source absorbances."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
from .io import write_csv
from .models import predict_export


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Reproduce the complete study")
    run.add_argument("--root", type=Path, default=Path.cwd())
    run.add_argument("--out", type=Path, default=Path("results/reference_run"))
    infer = commands.add_parser("predict", help="Apply frozen mathematical model; inputs must be matching reference absorbances")
    infer.add_argument("--model", type=Path, required=True)
    infer.add_argument("--input", type=Path, required=True)
    infer.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "run":
        from .study import run_study
        destination = args.out if args.out.is_absolute() else args.root / args.out
        result = run_study(args.root.resolve(), destination.resolve())
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        model = json.loads(args.model.read_text())
        with args.input.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        if not rows:
            parser.error("Input CSV is empty")
        if "estimated_glucose_mg_dl" in rows[0]:
            parser.error("Output concentration column already exists in input")
        x = [[float(r[k]) for k in model["features"]] for r in rows]
        pred = predict_export(model, x)
        for row, value in zip(rows, pred):
            row["estimated_glucose_mg_dl"] = float(value)
            row["algorithm"] = model["algorithm"]
            row["algorithm_version"] = model["algorithm_version"]
            row["result_status"] = "reference_only_unverified_hardware_transfer"
        args.out.parent.mkdir(parents=True, exist_ok=True)
        write_csv(args.out, rows)
        print(f"Wrote {len(rows)} reference-only estimates to {args.out}")


if __name__ == "__main__":
    main()
