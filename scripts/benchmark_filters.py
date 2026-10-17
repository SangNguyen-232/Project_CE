"""Provisional paired simulation benchmark. Held-out seeds cannot tune the config."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nir_pipeline.config import load_config
from nir_pipeline.simulation import simulate,SCENARIOS
from nir_pipeline.core import process_records
from nir_pipeline.references import compute_absorbance
from nir_pipeline.schema import CHANNELS
from nir_pipeline.provenance import sha256,write_csv,write_json,environment,code_identity


SAP_BEGIN = '<!-- SAP-A:BEGIN -->'
SAP_END = '<!-- SAP-A:END -->'


def sap_sha256(document_path=None):
    """Hash the single document's SAP section, excluding unrelated prose."""
    path = Path(document_path) if document_path is not None else Path(__file__).resolve().parents[1]/'SOURCE_CODE_CHANGE_ANALYSIS.md'
    document = path.read_text(encoding='utf-8')
    if document.count(SAP_BEGIN) != 1 or document.count(SAP_END) != 1:
        raise ValueError('Document must contain exactly one SAP-A section')
    start = document.index(SAP_BEGIN) + len(SAP_BEGIN)
    end = document.index(SAP_END)
    section = document[start:end].strip()
    if end <= start or not section:
        raise ValueError('SAP-A section must be ordered and nonempty')
    return hashlib.sha256(section.encode('utf-8')).hexdigest()


def wilson(success,total):
    if not total: return None
    z=1.96;p=success/total;d=1+z*z/total
    center=(p+z*z/(2*total))/d;half=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/d
    return [max(0,center-half),min(1,center+half)]


def run_benchmark(config_path,out,split='validation',trials=3,lock_path=None):
    if trials<2: raise ValueError('At least two independent simulation seeds required')
    out=Path(out)
    if out.exists() and any(out.iterdir()): raise FileExistsError(out)
    config=load_config(config_path);identity=code_identity();digest=sha256(config_path)
    sap_digest=sap_sha256()
    if split=='heldout':
        if not lock_path: raise ValueError('Held-out simulation requires the validation lock')
        lock=json.loads(Path(lock_path).read_text())
        if (lock['config_sha256']!=digest or lock['code_identity']!=identity or lock['test_seed_start']!=10000
            or lock['sap_sha256']!=sap_digest):
            raise ValueError('Locked code/config/SAP changed; new validation version required')
    base={'calibration':0,'validation':1000,'heldout':10000}[split]
    observations=[]
    for n in (10,20,30):
        for scale,correlation in ((0.5,0.0),(1.5,0.7)):
            for trial in range(trials):
                seed=base+trial
                rows,truth=simulate(config,seed,n,session=f'{split}_{n}_{scale}_{trial}',noise_scale=scale,correlation=correlation)
                frames,groups,comparisons=process_records(rows,config)
                reference_rows,absorbance=compute_absorbance(groups,config)
                refs_by_group={r['group_id']:r for r in reference_rows}
                abs_by_group={r['group_id']:r for r in absorbance}
                groups_by_id={g['group_id']:g for g in groups}
                labels={r['run_order']:r for r in truth}
                truth_by_sample={r['sample_id']:r for r in truth}
                for group in groups:
                    rr=[r for r in frames if r['group_id']==group['group_id']]
                    label=labels[rr[0]['run_order']];scenario=label['scenario']
                    if scenario=='reference': continue
                    comparison=[p for p in comparisons if p['group_id']==group['group_id']]
                    clean=[r for r in rr if not labels[r['run_order']]['injected_error']]
                    damaged=[r for r in rr if labels[r['run_order']]['expected_frame_fault']]
                    row={'split':split,'seed':seed,'n':n,'noise_scale':scale,'correlation':correlation,
                        'scenario':scenario,'group_decision':group['group_decision'],'n_valid':group['n_valid'],
                        'n_raw':group['n_raw'],'reject_fraction':group['reject_fraction'],
                        'false_reject_count':sum(r['frame_decision']=='REJECT' for r in clean),'clean_frame_count':len(clean),
                        'damaged_frame_count':len(damaged),'rejected_damaged_count':sum(r['frame_decision']=='REJECT' for r in damaged),
                        'shadow_detected_count':sum(bool(r['frame_warning_flags']) for r in damaged),
                        'group_truth_unstable':label['group_unstable'],'comparator_positions':len(comparison)//3}
                    for ch in CHANNELS:
                        targets=[r for r in damaged if ch in labels[r['run_order']]['affected_channels']]
                        row[f'{ch}_fault_count']=len(targets)
                        row[f'{ch}_fault_detected']=sum(bool(r['channel_flags'][ch]) for r in targets)
                        row[f'{ch}_clean_false_detected']=sum(bool(r['channel_flags'][ch]) for r in clean)
                    raw_bias=[]
                    for ch in CHANNELS:
                        mean=group[f'I{ch}_mean_mv']
                        if mean is not None: raw_bias.append(mean-label[f'I{ch}_true_mv'])
                    row['P0_all_available_bias_mv']=float(np.mean(raw_bias)) if raw_bias else None
                    row['P0_all_available_mse_mv2']=float(np.mean(np.square(raw_bias))) if raw_bias else None
                    row['P0_A_bias_au']=None
                    if group['group_id'] in abs_by_group and abs_by_group[group['group_id']]['calculation_decision']=='CALCULATED':
                        ref=refs_by_group[group['group_id']];w=ref['right_weight']
                        left_truth=truth_by_sample[groups_by_id[ref['left_reference_id']]['sample_id']]
                        right_truth=truth_by_sample[groups_by_id[ref['right_reference_id']]['sample_id']]
                        a_errors=[]
                        for ch in CHANNELS:
                            i0_true=(1-w)*left_truth[f'I{ch}_true_mv']+w*right_truth[f'I{ch}_true_mv']
                            a_true=-math.log10(label[f'I{ch}_true_mv']/i0_true)
                            a_errors.append(abs_by_group[group['group_id']][f'A{ch}_au']-a_true)
                        row['P0_A_bias_au']=float(np.mean(a_errors))
                    for method in ('P0_mv','P1_ma_mv','P2_sg_mv'):
                        errors=[]
                        for ch in CHANNELS:
                            points=[p for p in comparison if p['channel']==ch]
                            if points: errors.append(float(np.mean([p[method] for p in points]))-label[f'I{ch}_true_mv'])
                        row[method+'_paired_bias_mv']=float(np.mean(errors)) if errors else None
                        row[method+'_paired_mse_mv2']=float(np.mean(np.square(errors))) if errors else None
                    observations.append(row)
    summary=[]
    for scenario in SCENARIOS:
        for n in (10,20,30):
            rr=[r for r in observations if r['scenario']==scenario and r['n']==n]
            count_clean=sum(r['clean_frame_count'] for r in rr);false=sum(r['false_reject_count'] for r in rr)
            damaged=sum(r['damaged_frame_count'] for r in rr);detected=sum(r['rejected_damaged_count'] for r in rr)
            entry={'scenario':scenario,'n':n,'independent_simulated_groups':len(rr),
                'false_reject_fraction':false/count_clean if count_clean else None,
                'false_reject_wilson95_descriptive':wilson(false,count_clean),
                'damaged_frame_reject_fraction':detected/damaged if damaged else None,
                'damaged_reject_wilson95_descriptive':wilson(detected,damaged),
                'remeasure_fraction':sum(r['group_decision']=='REMEASURE' for r in rr)/len(rr),
                'mean_n_valid':float(np.mean([r['n_valid'] for r in rr]))}
            entry['frame_reject_precision']=detected/(detected+false) if detected+false else None
            for ch in CHANNELS:
                total=sum(r[f'{ch}_fault_count'] for r in rr)
                hits=sum(r[f'{ch}_fault_detected'] for r in rr)
                entry[f'{ch}_fault_recall']=hits/total if total else None
                entry[f'{ch}_false_detect_fraction']=sum(r[f'{ch}_clean_false_detected'] for r in rr)/count_clean if count_clean else None
            a_errors=[r['P0_A_bias_au'] for r in rr if r['P0_A_bias_au'] is not None]
            entry['P0_A_eligible_groups']=len(a_errors)
            entry['P0_A_rmse_au']=float(np.sqrt(np.mean(np.square(a_errors)))) if a_errors else None
            for method in ('P0_mv','P1_ma_mv','P2_sg_mv'):
                errors=np.array([r[method+'_paired_bias_mv'] for r in rr if r[method+'_paired_bias_mv'] is not None])
                mse=[r[method+'_paired_mse_mv2'] for r in rr if r[method+'_paired_mse_mv2'] is not None]
                entry[method+'_paired_rmse_mv']=float(np.sqrt(np.mean(mse))) if mse else None
                entry[method+'_paired_bias_mv']=float(np.mean(errors)) if len(errors) else None
                entry[method+'_eligible_groups']=len(errors)
                entry[method+'_mean_error_ci95_approx_mv']=[float(np.mean(errors)-1.96*np.std(errors,ddof=1)/np.sqrt(len(errors))),float(np.mean(errors)+1.96*np.std(errors,ddof=1)/np.sqrt(len(errors)))] if len(errors)>=2 else None
            summary.append(entry)
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'trials.csv',observations);write_csv(out/'summary.csv',summary)
    report={'status':'PROVISIONAL_SIMULATION_ONLY','split':split,'seed_range':[base,base+trials-1],
        'config_sha256':digest,'code_identity':identity,'environment':environment(),'summary':summary,
        'limitations':['Noise profile is assumed, not empirical E0-E4. No clinical or glucose sensitivity conclusions.',
            'Paired P0/P1/P2 use identical interior positions; unsupported segments are omitted and counted.',
            'Frame Wilson intervals are descriptive; correlated frames are not independent experimental replicates.',
            'Approximate bias CI uses independent simulated groups and pools the declared sensitivity settings; not a real-data confidence bound.',
            'A truth is the synthetic intensity ratio with the same bracket rule; no calibrated relation to glucose concentration is claimed.',
            'No numerical SAP acceptance thresholds have been approved. This report does not declare validation PASS.']}
    write_json(out/'report.json',report)
    if split=='validation':
        write_json(out/'simulation_lock.json',{'status':'PROVISIONAL_SIMULATION_LOCK','config_sha256':digest,
            'code_identity':identity,'validation_seeds':[base,base+trials-1],'test_seed_start':10000,
            'sap_status':'DRAFT_PENDING_REAL_PILOT_AND_SUPERVISOR','sap_sha256':sap_digest})
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',default='calibration_config.json');p.add_argument('--output',required=True)
    p.add_argument('--split',choices=('calibration','validation','heldout'),default='validation')
    p.add_argument('--trials',type=int,default=3);p.add_argument('--lock')
    a=p.parse_args();run_benchmark(a.config,a.output,a.split,a.trials,a.lock)
