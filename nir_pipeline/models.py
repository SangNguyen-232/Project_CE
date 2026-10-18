"""Small, inspectable models for a fixed optical setup, never glucose prediction."""
import copy
import numpy as np
from .schema import CHANNELS
from .core import process_records


def characterize(records, config, mode, source_sha256, data_source, acquisition_config_version=None):
    if mode not in {'temperature','optical-reference'} or data_source not in {'real','simulation'}:
        raise ValueError('Explicit model mode and data source required')
    if config['temperature']['compensation_enabled'] and mode=='temperature':
        raise ValueError('Characterize temperature from uncorrected observations')
    metadata={tuple(r[k] for k in ('batch_id','cuvette_id','pga_mv','fw_version','tsl2591_gain','tsl2591_integration_ms','concentration')) for r in records}
    if len(metadata)!=1:raise ValueError('Characterization metadata must describe one fixed optical setup and concentration')
    if data_source=='real' and config['temperature']['compensation_enabled'] and config['temperature']['model']['status']!='EMPIRICAL':
        raise ValueError('Real optical characterization cannot use trial temperature coefficients')
    frames,groups=process_records(records,config,acquisition_config_version=acquisition_config_version)
    if not groups or any(g['group_decision']!='ACCEPTED' for g in groups):
        raise ValueError('Characterization requires only stable, accepted groups; inspect QC first')
    status='EMPIRICAL' if data_source=='real' else 'TRIAL'
    fitted=copy.deepcopy(config)
    fitted['config_version']=config['config_version']+'-'+('temp' if mode=='temperature' else 'optical')
    report={'status':status,'data_source':data_source,'source_sha256':source_sha256,
            'assumption':'Operator explicitly asserts same sample, concentration, cuvette, LED drive and optical geometry across groups',
            'scientifically_validated':False,'groups':[g['group_id'] for g in groups]}
    if mode=='optical-reference':
        if len(groups)!=1:raise ValueError('Use one clean fixed-condition reference group')
        group=groups[0]
        fitted['optical_reference'].update(enabled=True,status=status,reference_id=group['group_id'],source_sha256=source_sha256)
        for ch in CHANNELS:
            # The comparison space must match later processing (temperature correction if enabled).
            fitted['optical_reference']['baseline_mv'][ch]=float(np.median([r[f'I{ch}_input_mv'] for r in frames if r['frame_decision']=='KEEP']))
        report['baseline_mv']=fitted['optical_reference']['baseline_mv']
    else:
        temps=np.array([np.mean([r['tmp117_temp_c'] for r in frames if r['group_id']==g['group_id'] and r['frame_decision']=='KEEP']) for g in groups])
        if len(temps)<3 or len(np.unique(np.round(temps,3)))<3 or np.ptp(temps)<0.5:
            raise ValueError('Temperature model needs >=3 stable groups at distinct temperatures spanning >=0.5 C')
        reference=config['temperature']['reference_c']
        if not temps.min()<reference<temps.max():raise ValueError('Temperature observations must bracket reference_c')
        design=np.column_stack([np.ones(len(temps)),temps-reference])
        alphas={};residuals={}
        for ch in CHANNELS:
            values=np.array([g[f'I{ch}_mean_mv'] for g in groups])
            coefficients,_,rank,_=np.linalg.lstsq(design,values,rcond=None)
            intercept,slope=coefficients
            if rank!=2 or intercept<=0:raise ValueError('Temperature model is not identifiable')
            alphas[ch]=float(slope/intercept)
            residuals[ch]=float(np.sqrt(np.mean((values-design@coefficients)**2))/intercept)
            if residuals[ch]>config['group_qc']['max_cv_percent']/100:
                raise ValueError('Temperature model residual exceeds configured stability limit')
        fitted['temperature']['compensation_enabled']=True
        observed=[r['tmp117_temp_c'] for r in frames if r['frame_decision']=='KEEP']
        fitted['temperature']['model'].update(status=status,source_sha256=source_sha256,
            min_c=float(min(observed)),max_c=float(max(observed)),alpha_per_c=alphas)
        report.update(alpha_per_c=alphas,relative_fit_rmse=residuals,temperature_groups_c=temps.tolist(),
                      model='I(T)=I_ref*(1+alpha*(T-T_ref)); inverse correction only inside measured interval')
        if fitted['optical_reference']['enabled']:
            raise ValueError('Fit temperature before optical reference; the intensity spaces must match')
    return fitted,report
