#!/usr/bin/env python3
"""NIR v2 entry point. Importing performs no I/O."""
import argparse
import logging
from nir_pipeline.runner import run
from nir_pipeline.schema import read_csv


def main(argv=None):
    p=argparse.ArgumentParser(description='NIR P0 v2: raw-valid mean, group QC, water brackets')
    p.add_argument('--input',default='data/raw_v2.csv')
    p.add_argument('--config',default='calibration_config.json')
    p.add_argument('--output',default='output/v2')
    p.add_argument('--data-source',choices=('simulation','real'),required=True)
    p.add_argument('--allow-provisional',action='store_true')
    p.add_argument('--plots',action='store_true')
    p.add_argument('--validate-only',action='store_true')
    p.add_argument('--schema-version',type=int,choices=(1,2),default=2)
    p.add_argument('--log-level',choices=('DEBUG','INFO','WARNING','ERROR'),default='INFO')
    args=p.parse_args(argv)
    logging.basicConfig(level=args.log_level,format='%(levelname)s %(message)s')
    try:
        if args.validate_only:
            records,invalid=read_csv(args.input,args.schema_version)
            logging.info('schema v%s: valid=%s invalid=%s',args.schema_version,len(records),len(invalid))
            return 0 if records and not invalid else 1
        if args.schema_version!=2:
            raise ValueError('v1 source is available in Git history; migrate with explicit acquisition metadata')
        run(args.input,args.config,args.output,args.data_source,args.allow_provisional,args.plots)
        return 0
    except (ValueError,OSError) as exc:
        logging.error('%s',exc)
        return 1


if __name__=='__main__':
    raise SystemExit(main())
