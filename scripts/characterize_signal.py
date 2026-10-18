#!/usr/bin/env python3
"""Estimate temperature coefficients or a clean optical baseline from controlled CSV."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nir_pipeline.config import load_config,validate_config
from nir_pipeline.schema import read_csv
from nir_pipeline.models import characterize
from nir_pipeline.provenance import sha256,write_json


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True);p.add_argument('--config',default='calibration_config.json')
    p.add_argument('--acquisition-config',help='Original acquisition config for explicit reanalysis of unchanged hardware')
    p.add_argument('--mode',choices=('temperature','optical-reference'),required=True)
    p.add_argument('--data-source',choices=('real','simulation'),required=True)
    p.add_argument('--same-optical-sample',action='store_true',help='Assert unchanged sample/geometry/drive; temperature is the only deliberately changed variable')
    p.add_argument('--output',required=True)
    a=p.parse_args(argv);out=Path(a.output)
    if not a.same_optical_sample:p.error('Characterization requires --same-optical-sample; no fitting across glucose levels or changed optics')
    if out.exists() or out.with_suffix('.fit.json').exists():p.error('Use new output paths')
    try:
        rows,bad=read_csv(a.input)
        if bad:raise ValueError('Invalid records in characterization input')
        cfg=load_config(a.config);version=None
        if a.acquisition_config:
            original=json.loads(Path(a.acquisition_config).read_text())
            if not isinstance(original,dict) or original.get('hardware')!=cfg['hardware'] or not isinstance(original.get('config_version'),str):
                raise ValueError('Original acquisition config must declare version and identical hardware')
            version=original['config_version']
        fitted,report=characterize(rows,cfg,a.mode,sha256(a.input),a.data_source,version)
        validate_config(fitted)
        out.parent.mkdir(parents=True,exist_ok=True);write_json(out,fitted)
        report['config_sha256']=sha256(out);write_json(out.with_suffix('.fit.json'),report)
        print(f'{a.mode}: {report["status"]}; saved {out}; not a validated physical compensation model')
        return 0
    except (ValueError,OSError) as e:p.error(str(e))


if __name__=='__main__':raise SystemExit(main())
