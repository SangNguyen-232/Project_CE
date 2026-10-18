#!/usr/bin/env python3
"""Filter 50/100/150-Hz components in timestamped ADC phase bursts using Python."""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import os,shutil,tempfile,json,csv
from nir_pipeline.config import load_config
from nir_pipeline.mains import BURST_COLUMNS,read_bursts,process_bursts,simulate_bursts,summarize_phase_triplets
from nir_pipeline.provenance import write_csv,write_json,sha256,code_identity,environment


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',help='Timestamped phase-burst CSV; never pass 2-Hz frame CSV')
    p.add_argument('--simulate',action='store_true');p.add_argument('--seed',type=int,default=42)
    p.add_argument('--sample-rate',type=float,default=500);p.add_argument('--duration',type=float,default=1)
    p.add_argument('--spike',action='store_true');p.add_argument('--plots',action='store_true')
    p.add_argument('--config',default='calibration_config.json');p.add_argument('--output',required=True)
    p.add_argument('--data-source',choices=('simulation','real'),required=True)
    a=p.parse_args(argv);out=Path(a.output).resolve()
    if bool(a.input)==a.simulate:p.error('Choose exactly one of --input and --simulate')
    if a.simulate and a.data_source!='simulation':p.error('Generated bursts are simulation only')
    if out.exists():p.error('Use a new output directory')
    stage=None
    try:
        cfg=load_config(a.config);out.parent.mkdir(parents=True,exist_ok=True)
        stage=Path(tempfile.mkdtemp(prefix='.'+out.name+'-',dir=out.parent))
        if a.simulate:
            rows,truth=simulate_bursts(cfg,a.seed,a.sample_rate,a.duration,spike=a.spike)
            raw=stage/'raw_burst.csv';write_csv(raw,rows,BURST_COLUMNS);write_csv(stage/'truth.csv',truth)
        else:raw=Path(a.input).resolve()
        capture=raw.with_suffix('.capture.json')
        evidence=None
        if capture.is_file():
            evidence=json.loads(capture.read_text())
            if not isinstance(evidence,dict) or evidence.get('raw_sha256')!=sha256(raw) or evidence.get('status')!='COMPLETE' or not evidence.get('stop_acknowledged'):
                raise ValueError('Burst capture incomplete, STOP unverified or raw hash mismatch')
        points,summary=process_bursts(read_bursts(raw),cfg)
        write_csv(stage/'filtered_burst.csv',points)
        write_csv(stage/'burst_summary.csv',summary)
        write_csv(stage/'phase_intensity_summary.csv',summarize_phase_triplets(summary,cfg))
        write_json(stage/'config_used.json',cfg)
        if a.plots:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            import numpy as np
            fig,axes=plt.subplots(3,1,figsize=(12,9))
            for ax,ch in zip(axes,('850','940','1050')):
                rr=[r for r in points if r['channel']==ch and r['phase']=='ON']
                if not rr:continue
                t=np.array([r['dev_ts_us'] for r in rr])/1e6;t-=t[0]
                ax.plot(t,[r['value_mv'] for r in rr],color='.65',label='Raw ON')
                ax.plot(t,[r['value_filtered_mv'] if r['value_filtered_mv'] is not None else np.nan for r in rr],label='Harmonics removed')
                ax.set_ylabel(ch+' nm (mV)');ax.grid(alpha=.2)
            axes[0].legend();axes[-1].set_xlabel('Device time within ON burst (s)');fig.tight_layout();fig.savefig(stage/'mains.png',dpi=140);plt.close(fig)
        report={'status':'SIMULATION_ONLY' if a.data_source=='simulation' else 'REAL_ADC_ANALYSIS_NOT_HARDWARE_VALIDATION',
            'scientifically_validated':False,'data_source':a.data_source,'input_sha256':sha256(raw),
            'config_sha256':sha256(a.config),'capture_manifest_sha256':sha256(capture) if evidence else None,
            'n_bursts':len(summary),'n_points':len(points),
            'method':'timestamp-based harmonic regression at fundamental and two harmonics; DC and linear trend retained',
            'seed':a.seed if a.simulate else None,'environment':environment(),**code_identity(),
            'output_sha256':{p.name:sha256(p) for p in stage.iterdir() if p.is_file()}}
        write_json(stage/'manifest.json',report);os.rename(stage,out);stage=None
        print(f'{len(summary)} ADC bursts processed; {out}')
        return 0
    except (ValueError,OSError,csv.Error) as e:p.error(str(e))
    finally:
        if stage is not None:shutil.rmtree(stage)


if __name__=='__main__':raise SystemExit(main())
