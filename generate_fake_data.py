#!/usr/bin/env python3
"""Generate schema-v2 simulation and independent truth; never overwrite observations."""
import argparse
from pathlib import Path
from nir_pipeline.config import load_config
from nir_pipeline.simulation import simulate
from nir_pipeline.schema import V2_COLUMNS
from nir_pipeline.provenance import write_csv,write_json,sha256,environment


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',default='calibration_config.json')
    p.add_argument('--output',default='data/raw_v2.csv')
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--n',type=int,default=30)
    args=p.parse_args(argv);out=Path(args.output)
    if any(pth.exists() for pth in (out,out.with_suffix('.truth.csv'),out.with_suffix('.simulation.json'))):
        p.error('Refusing to overwrite raw or simulation sidecars')
    config=load_config(args.config);rows,truth=simulate(config,args.seed,args.n)
    out.parent.mkdir(parents=True,exist_ok=True)
    write_csv(out,rows,V2_COLUMNS)
    write_csv(out.with_suffix('.truth.csv'),truth)
    write_json(out.with_suffix('.simulation.json'),{'status':'SIMULATED_NOT_EMPIRICAL','seed':args.seed,
        'n_per_group':args.n,'config_sha256':sha256(args.config),'raw_sha256':sha256(out),
        'assumptions':'Independent intensity levels; NO calibrated glucose absorption; Gaussian plus common noise, refill offsets, ADC quantization; scripted faults',
        'environment':environment()})
    print(f'Generated {len(rows)} v2 frames in {out}; ground truth is a separate sidecar')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
