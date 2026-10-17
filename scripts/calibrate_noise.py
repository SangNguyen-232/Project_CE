"""Describe pilot noise. This command never locks thresholds or certifies hardware."""
import argparse
import sys
from pathlib import Path
import numpy as np
from scipy.optimize import nnls
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nir_pipeline.schema import read_csv,CHANNELS
from nir_pipeline.config import load_config
from nir_pipeline.core import physical_gate
from nir_pipeline.provenance import write_json,sha256,environment


def characterize(input_path,config_path,output_path,source):
    if Path(output_path).exists(): raise FileExistsError(output_path)
    config=load_config(config_path);rows,invalid=read_csv(input_path)
    if invalid: raise ValueError('Pilot input contains invalid records; review before calibration')
    if not rows: raise ValueError('No observations')
    if any(r['sample_type'] not in ('AIR','WATER_BRACKET') for r in rows):
        raise ValueError('Noise characterization accepts explicitly typed AIR/WATER_BRACKET only')
    out={'status':'EMPIRICAL_CANDIDATE' if source=='real' else 'SIMULATED_NOT_EMPIRICAL',
        'config_version':config['config_version'],'source':source,'hardware_declared':config['hardware'],
        'input_sha256':sha256(input_path),'config_sha256':sha256(config_path),'environment':environment(),
        'thresholds_locked':False,'channels':{}}
    for ch in CHANNELS:
        groups={}
        for r in rows:
            if r['pga_mv']!=config['hardware']['pga_mv'] or r['config_version']!=config['config_version']:
                raise ValueError('Pilot acquisition configuration mismatch')
            key=(r['session_id'],r['boot_id'],r['sample_id'])
            if r['tmp117_status']!='OK' or r['tsl2591_status']!='OK': continue
            groups.setdefault(key,[]).append(r)
        stats=[];all_dark=[]
        for key,items in groups.items():
            values=np.array([r[f'S{ch}_on']-(r[f'S{ch}_dark_pre']+r[f'S{ch}_dark_post'])/2 for r in items])
            all_dark.extend((r[f'S{ch}_dark_pre']+r[f'S{ch}_dark_post'])/2 for r in items)
            if len(values)<3: continue
            stats.append({'session_id':key[0],'sample_id':key[2],'n':len(values),
                'mean_mv':float(np.mean(values)),'sd_mv':float(np.std(values,ddof=1)),
                'pga_mv':items[0]['pga_mv'],'sample_type':items[0]['sample_type']})
        water=[s for s in stats if s['sample_type']=='WATER_BRACKET']
        means=np.array([s['mean_mv'] for s in water]);variances=np.array([s['sd_mv']**2 for s in water])
        model=None
        # Require three substantially distinct mean levels; concentrated repeats
        # cannot identify additive and multiplicative terms separately.
        if len(water)>=3 and len(set(np.round(means,0)))>=3 and np.ptp(means)>0.2*np.mean(means):
            coeff,_=nnls(np.column_stack([np.ones(len(means)),means**2]),variances)
            residual=variances-(coeff[0]+coeff[1]*means**2)
            model={'sigma0_mv':float(np.sqrt(coeff[0])),'rho':float(np.sqrt(coeff[1])),
                'variance_residuals_mv2':residual.tolist(),'fit_status':'CANDIDATE_REQUIRES_RESIDUAL_REVIEW',
                'signal_range_mv':[float(min(means)),float(max(means))]}
        out['channels'][ch]={'group_statistics':stats,'dark_mean_mv':float(np.mean(all_dark)) if all_dark else None,
            'dark_sd_mv':float(np.std(all_dark,ddof=1)) if len(all_dark)>1 else None,
            'noise_model':model,'refill_uncertainty_mv':None,
            'uncertainty_note':'No pooling of different intensity levels as refill SD; use repeated independent refills at the same optical setting. Profile is not a complete E0-E4 validation.'}
    Path(output_path).parent.mkdir(parents=True,exist_ok=True)
    write_json(output_path,out);return out


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True);p.add_argument('--config',default='calibration_config.json')
    p.add_argument('--output',required=True);p.add_argument('--source',choices=('real','simulation'),required=True)
    a=p.parse_args();characterize(a.input,a.config,a.output,a.source)
