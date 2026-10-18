#!/usr/bin/env python3
"""Process post-firmware NIR signals in Python without modifying raw data."""
import argparse
import logging
from nir_pipeline.runner import run
from nir_pipeline.schema import read_csv


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',default='data/raw_v2.csv')
    p.add_argument('--config',default='calibration_config.json')
    p.add_argument('--output',default='output/core')
    p.add_argument('--data-source',choices=('simulation','real'),required=True)
    p.add_argument('--plots',action='store_true')
    p.add_argument('--acquisition-config',help='Original acquisition config for explicit reanalysis with unchanged hardware')
    p.add_argument('--validate-only',action='store_true')
    p.add_argument('--schema-version',type=int,choices=(1,2),default=2,help='v1 is validation only; processing requires v2 metadata')
    args=p.parse_args(argv)
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    try:
        if args.validate_only:
            records,invalid=read_csv(args.input,args.schema_version)
            logging.info('schema v%s: valid=%s invalid=%s',args.schema_version,len(records),len(invalid))
            return 0 if records and not invalid else 1
        if args.schema_version!=2: raise ValueError('Processing requires v2; do not invent missing device timing metadata')
        frames,groups,manifest=run(args.input,args.config,args.output,args.data_source,args.plots,args.acquisition_config)
        logging.info('%s frames, %s groups, %s accepted groups, %s usable filtered points; parameters PROVISIONAL',
                     len(frames),len(groups),manifest['counts']['groups_accepted'],manifest['counts']['clean_dataset.csv'])
        # Quarantined/empty input is visible as a failed command as well as in saved outputs.
        return 0 if frames and not manifest['counts']['invalid_records.csv'] else 1
    except (ValueError,OSError) as exc:
        logging.error('%s',exc)
        return 1


if __name__=='__main__': raise SystemExit(main())
