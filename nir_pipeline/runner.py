"""CSV -> signal QC -> denoising -> auditable outputs. No concentration model."""
import json
import os
from pathlib import Path
import shutil
import tempfile

from .acquisition import capture_evidence
from .config import load_config
from .core import process_records
from .output_schema import table_columns
from .provenance import write_csv, write_json, sha256, code_identity, environment, utc_now
from .schema import read_csv, CHANNELS


def plot_signals(frames, target):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    groups = list(dict.fromkeys(r['group_id'] for r in frames))
    fig, axes = plt.subplots(3,1,figsize=(14,10),sharex=True)
    for ax, ch in zip(axes,CHANNELS):
        for number, group in enumerate(groups):
            rr = [r for r in frames if r['group_id']==group]
            x = [r['run_order'] for r in rr]
            # Break curves at unsupported/rejected points and group boundaries.
            ax.plot(x,[r[f'I{ch}_mv'] for r in rr],color='0.65',linewidth=.8,label='Dark-corrected input' if number==0 else None)
            ax.plot(x,[r[f'I{ch}_filtered_mv'] if r[f'I{ch}_filtered_mv'] is not None else np.nan for r in rr],
                    color='#176aa1',linewidth=1.5,label='Temporal filter' if number==0 else None)
            rejected = [r for r in rr if r['frame_decision']=='REJECT']
            ax.scatter([r['run_order'] for r in rejected],[r[f'I{ch}_mv'] for r in rejected],
                       color='#c63838',marker='x',s=18,label='Rejected frame' if number==0 else None)
            if rr[0]['group_decision']=='REMEASURE': ax.axvspan(x[0],x[-1],color='#f6c177',alpha=.18)
        ax.set_ylabel(f'{ch} nm (mV)'); ax.grid(alpha=.2)
    axes[0].legend(loc='upper right')
    axes[0].set_title('NIR signal QC and denoising | shaded group = REMEASURE | thresholds PROVISIONAL')
    axes[-1].set_xlabel('Device run_order (not a uniform time axis across gaps)')
    fig.tight_layout(); fig.savefig(target,dpi=140); plt.close(fig)


def run(input_path, config_path, output_path, data_source, plots=False, acquisition_config_path=None):
    if data_source not in {'simulation','real'}: raise ValueError('Explicit data source required')
    raw, destination = Path(input_path).resolve(), Path(output_path).resolve()
    if destination.exists(): raise FileExistsError(f'Use a new output directory: {destination}')
    config = load_config(config_path)
    if data_source=='real':
        profiles=[config['temperature']['model']] if config['temperature']['compensation_enabled'] else []
        if config['optical_reference']['enabled']: profiles.append(config['optical_reference'])
        if any(profile['status']!='EMPIRICAL' for profile in profiles):
            raise ValueError('Real data requires empirical temperature/optical models; TRIAL profiles are simulation only')
    acquisition_version = None
    if acquisition_config_path:
        # Accept the old acquisition config only as metadata, never its obsolete QC structure.
        acquired = json.loads(Path(acquisition_config_path).read_text(encoding='utf-8'))
        if not isinstance(acquired,dict) or acquired.get('hardware') != config['hardware']:
            raise ValueError('Reanalysis requires identical hardware settings')
        acquisition_version = acquired.get('config_version')
        if not isinstance(acquisition_version,str) or not acquisition_version:
            raise ValueError('Original acquisition config_version is required')
    records, invalid = read_csv(raw)
    capture_invalid, evidence = capture_evidence(raw)
    invalid += capture_invalid
    frames, groups = process_records(records,config,invalid,acquisition_version)
    destination.parent.mkdir(parents=True,exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.'+destination.name+'-',dir=destination.parent))
    try:
        tables = {'processed_signal.csv':frames, 'sample_summary.csv':groups, 'invalid_records.csv':invalid,
                  'clean_dataset.csv':[r for r in frames if r['accepted_for_analysis']],
                  # Include every point excluded from the final output, also group-level rejection and missing support.
                  'rejected_log.csv':[r for r in frames if not r['accepted_for_analysis']]}
        for name, rows in tables.items(): write_csv(stage/name,rows,table_columns(name,rows))
        write_json(stage/'config_used.json',config)
        if acquisition_config_path: shutil.copyfile(acquisition_config_path,stage/'acquisition_config_used.json')
        if plots: plot_signals(frames,stage/'signals.png')
        manifest = {'format_version':3,'created_at_utc':utc_now(),'data_source':data_source,
            'parameter_status':config['status'],'scientifically_validated':False,
            'algorithm':'dark correction -> physical gate -> Hampel mask -> contiguous temporal filter; group QC before smoothing',
            'filter':config['filter'],'temperature_model':config['temperature']['model'],
            'optical_reference':config['optical_reference'],'mains_status':'NOT_IDENTIFIABLE_FROM_FRAME_CSV',
            'input_path':str(raw),'input_sha256':sha256(raw),
            'config_sha256':sha256(config_path),'acquisition_config_sha256':sha256(acquisition_config_path) if acquisition_config_path else None,
            'counts':{**{name:len(rows) for name,rows in tables.items()},
                      'frame_keep':sum(r['frame_decision']=='KEEP' for r in frames),
                      'frame_reject':sum(r['frame_decision']=='REJECT' for r in frames),
                      'groups_accepted':sum(g['group_decision']=='ACCEPTED' for g in groups)},
            'capture_evidence':evidence,'warnings':['THRESHOLDS_PROVISIONAL','HARDWARE_UNVERIFIED'] if not config['hardware']['verified'] else ['THRESHOLDS_PROVISIONAL'],
            'environment':environment(),**code_identity(),
            'output_sha256':{p.name:sha256(p) for p in sorted(stage.iterdir()) if p.is_file()}}
        write_json(stage/'manifest.json',manifest)
        os.rename(stage,destination)
    except BaseException:
        shutil.rmtree(stage)
        raise
    return frames, groups, manifest
