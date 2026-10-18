#!/usr/bin/env python3
"""Compare denoisers on identical simulated points; never infer hardware validation."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from nir_pipeline.config import load_config
from nir_pipeline.core import process_records
from nir_pipeline.signals import filter_segments
from nir_pipeline.simulation import simulate, SCENARIOS
from nir_pipeline.schema import CHANNELS
from nir_pipeline.provenance import write_csv, write_json, sha256, code_identity, environment

METHODS = ('none','moving_average','savgol')


def compare(config, seeds, n=60):
    metrics = []
    for seed in seeds:
        records, truth = simulate(config,seed=seed,n=n)
        frames, groups = process_records(records,config)
        truth_by_order = {r['run_order']:r for r in truth}
        for group in groups:
            rr = [r for r in frames if r['group_id']==group['group_id']]
            valid = [r['frame_decision']=='KEEP' for r in rr]
            candidates = {method:filter_segments(rr,valid,config,method) for method in METHODS}
            support = np.logical_and.reduce([np.all(np.isfinite(x),axis=1) for x in candidates.values()])
            truth_rows = [truth_by_order[r['run_order']] for r in rr]
            target = np.array([[t[f'I{ch}_true_mv'] for ch in CHANNELS] for t in truth_rows])
            faults = np.array([t['expected_frame_fault'] for t in truth_rows])
            rejected = np.logical_not(valid)
            for method, result in candidates.items():
                error = result[support]-target[support]
                # Empty support remains explicitly missing, not a perfect score of zero.
                metrics.append({'seed':seed,'scenario':truth_rows[0]['scenario'],'method':method,
                    'n_raw':len(rr),'n_common':int(support.sum()),'n_frame_keep':int(sum(valid)),
                    'expected_faults':int(faults.sum()),'detected_faults':int((faults & rejected).sum()),
                    'false_rejects':int((~faults & rejected).sum()),
                    'group_decision':group['group_decision'],
                    'expected_group_unstable':truth_rows[0]['group_unstable'],
                    'sum_squared_error_mv2':float(np.sum(error**2)) if error.size else None,
                    'n_error_values':int(error.size),
                    'rmse_mv':float(np.sqrt(np.mean(error**2))) if error.size else None,
                    'bias_mv':float(np.mean(error)) if error.size else None})
    stable_rmse = {}
    for method in METHODS:
        selected = [r for r in metrics if r['scenario']=='stable' and r['method']==method and r['n_error_values']]
        count = sum(r['n_error_values'] for r in selected)
        stable_rmse[method] = float(np.sqrt(sum(r['sum_squared_error_mv2'] for r in selected)/count)) if count else None
    # Recommendation is deliberately restricted to stationary Gaussian simulator assumptions.
    ranked = [m for m in METHODS if stable_rmse[m] is not None]
    report = {'status':'SIMULATION_ONLY','selection_scope':'Stationary stable groups on shared support; no real-data or spectral-filter claim',
        'stable_rmse_mv':stable_rmse,'recommended_for_stationary_simulation':min(ranked,key=stable_rmse.get) if ranked else None,
        'configured_method':config['filter']['method'],'seeds':list(seeds),'n_per_group':n,
        'scenarios':list(SCENARIOS),'notes':['RMSE squares errors before pooling channels and seeds.',
            'Fault-group metrics do not authorize using REMEASURE groups.',
            'No support means null RMSE. Detection counts are identical across denoisers because the mask is shared.',
            'The physical baseline must be estimated on real dark recordings before field use.']}
    return metrics, report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='calibration_config.json')
    parser.add_argument('--output',required=True)
    parser.add_argument('--seed',type=int,default=1000)
    parser.add_argument('--trials',type=int,default=20)
    parser.add_argument('--n',type=int,default=60)
    args=parser.parse_args(argv)
    if not 1<=args.trials<=1000 or args.n<10 or args.seed<0: parser.error('trials 1..1000, n >=10 and seed >=0 required')
    out=Path(args.output)
    if out.exists(): parser.error('Use a new output directory')
    metrics,report=compare(load_config(args.config),range(args.seed,args.seed+args.trials),args.n)
    out.mkdir(parents=True)
    write_csv(out/'metrics.csv',metrics)
    report.update(config_sha256=sha256(args.config),metrics_sha256=sha256(out/'metrics.csv'),environment=environment(),**code_identity())
    write_json(out/'summary.json',report)
    print(f"Simulation comparison saved to {out}; stable RMSE (mV): {report['stable_rmse_mv']}")
    return 0


if __name__=='__main__': raise SystemExit(main())
