#!/usr/bin/env python3
"""Simulation-first research: filters | fault-sweep | threshold-sweep | ablation | channel-thresholds."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nir_pipeline.config import load_config
from nir_pipeline.provenance import write_csv, write_json, sha256, environment, code_identity
from nir_pipeline import research as R
from nir_pipeline.simulation_ext import FAULTS


def _flat(rows):
    return [{k: (v if not isinstance(v, (dict, tuple)) else str(v)) for k, v in r.items()} for r in rows]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default="calibration_config.json")
    p.add_argument("--output", required=True)
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--trials", type=int, default=20)
    p.add_argument("--n", type=int, default=30)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("filters"); f.add_argument("--validation-seed", type=int, default=2000)
    f.add_argument("--min-support", type=float, default=.85); f.add_argument("--dynamic-limit", type=float, default=1.5)
    s = sub.add_parser("fault-sweep"); s.add_argument("--faults", nargs="+", choices=[k for k in FAULTS if k != "stable"], default=[k for k in FAULTS if k != "stable"])
    t = sub.add_parser("threshold-sweep"); t.add_argument("--params", nargs="+", choices=list(R.THRESHOLD_GRIDS), default=list(R.THRESHOLD_GRIDS))
    a = sub.add_parser("ablation"); a.add_argument("--faults", nargs="+", default=["stable", "spike", "ambient_flicker", "dark_offset", "tremor_burst", "random_walk", "combined"])
    c = sub.add_parser("channel-thresholds"); c.add_argument("--input", required=True); c.add_argument("--sample", required=True)
    c.add_argument("--data-source", choices=("real", "simulation"), required=True)
    args = p.parse_args(argv)
    out = Path(args.output)
    if out.exists():
        p.error("Use a new output directory")
    if not 1 <= args.trials <= 1000 or args.n < 10 or args.seed < 0:
        p.error("trials 1..1000, n >= 10, seed >= 0 required")
    cfg = load_config(args.config)
    seeds = list(range(args.seed, args.seed + args.trials))
    report = {"status": "SIMULATION_ONLY", "command": args.cmd, "seeds": seeds, "n": args.n}
    try:
        if args.cmd == "filters":
            val = list(range(args.validation_seed, args.validation_seed + args.trials))
            if set(seeds) & set(val):
                p.error("Development and validation seeds overlap")
            rows, rep = R.filter_study(cfg, seeds, val, args.n if args.n >= 60 else 60, args.min_support, args.dynamic_limit)
            report.update(rep, validation_seeds=val)
        elif args.cmd == "fault-sweep":
            rows = []
            for fault in args.faults:
                rows += R.fault_sweep(cfg, fault, R.SWEEP_GRIDS[fault], seeds, args.n)
            curve, cross = R.summarize_sweep(rows)
            report.update(curve=curve, crossings=cross)
        elif args.cmd == "threshold-sweep":
            panel = R.build_panel(cfg, seeds, args.n)
            rows = []
            for path in args.params:
                rows += R.threshold_sweep(cfg, path, R.THRESHOLD_GRIDS[path], panel)
            report.update(panel_size=len(panel), note="TPR = REMEASURE rate on default-magnitude faults; FPR = REMEASURE rate on stable groups. Choose thresholds on development seeds, confirm on new seeds.")
        elif args.cmd == "ablation":
            rows = R.ablation(cfg, args.faults, seeds, args.n)
        else:
            from nir_pipeline.schema import read_csv
            recs, bad = read_csv(args.input)
            sel = [r for r in recs if r["sample_id"] == args.sample]
            new, rep = R.estimate_channel_thresholds(sel, cfg, args.data_source)
            out.mkdir(parents=True)
            write_json(out / "config_proposed.json", new); write_json(out / "summary.json", {**report, **rep})
            print(f"Proposed per-channel thresholds saved to {out}; PROVISIONAL, validate before use")
            return 0
    except ValueError as exc:
        p.error(str(exc))
    out.mkdir(parents=True)
    write_csv(out / "metrics.csv", _flat(rows))
    report.update(config_sha256=sha256(args.config), metrics_sha256=sha256(out / "metrics.csv"), environment=environment(), **code_identity())
    write_json(out / "summary.json", report)
    print(f"{args.cmd}: {len(rows)} rows saved to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
