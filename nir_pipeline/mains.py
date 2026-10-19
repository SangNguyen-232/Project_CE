"""Timestamped ADC burst analysis: harmonic regression, not a notch on 2-Hz frames."""
import csv
import math
import numpy as np
from .schema import CHANNELS,validate_identifier
from .signals import hampel_mask,robust_slope

BURST_COLUMNS=['session_id','boot_id','sample_id','channel','phase','dev_ts_us','value_mv','pga_mv','config_version']
PHASES=('DARK_PRE','ON','DARK_POST')


def harmonic_filter(times_s, values_mv, config):
    """Fit DC + linear trend + sin/cos harmonics; subtract only periodic terms.

    A complete burst must sample above all requested harmonics. Spike residuals
    are masked once and the harmonic model is refitted; missing data stay missing.
    """
    t=np.asarray(times_s,dtype=float);y=np.asarray(values_mv,dtype=float)
    m=config['mains'];f=m['fundamental_hz'];frequencies=f*np.arange(1,m['harmonics']+1)
    if t.ndim!=1 or y.shape!=t.shape or len(t)<12 or not np.isfinite(t).all() or not np.isfinite(y).all():
        raise ValueError('A finite 1-D burst of at least 12 samples is required')
    dt=np.diff(t)
    if np.any(dt<=0):raise ValueError('Burst device timestamps must strictly increase')
    if frequencies[-1]>=.5/float(np.max(dt)):
        raise ValueError('MAINS_NOT_IDENTIFIABLE: sampling must exceed twice the highest harmonic (150 Hz by default)')
    if np.max(np.abs(dt/np.median(dt)-1))>m['max_gap_fraction']:
        raise ValueError('Burst timing gap/jitter exceeds tolerance; no resampling is performed')
    span=float(t[-1]-t[0])
    if span*f<m['min_cycles']:raise ValueError('Burst is too short for the requested number of mains cycles')
    relative=t-t[0];centered=(relative-relative.mean())/span
    periodic=np.column_stack([fn(2*np.pi*freq*relative) for freq in frequencies for fn in (np.sin,np.cos)])
    design=np.column_stack([np.ones(len(t)),centered,periodic])
    def fit(keep):
        coef,_,rank,singular=np.linalg.lstsq(design[keep],y[keep],rcond=None)
        if rank!=design.shape[1] or singular[0]/singular[-1]>1e6:raise ValueError('Harmonic model is not identifiable')
        return coef
    coef=fit(np.ones(len(t),dtype=bool))
    residual=y-design@coef
    spike,_=hampel_mask(residual,config['hampel']['window'],config['hampel']['k'],
                        min(c['noise_floor_mv'] for c in config['channels'].values()))
    # Complete-window Hampel leaves endpoints unchecked: a robust global residual
    # test also covers them for a stationary, modelled burst (not used on frame CSV).
    scale=max(1.4826*float(np.median(np.abs(residual-np.median(residual)))),
              min(c['noise_floor_mv'] for c in config['channels'].values()))
    spike|=np.abs(residual-np.median(residual))>config['hampel']['k']*scale
    if spike.mean()>config['group_qc']['max_reject_fraction']:raise ValueError('Too many spikes in burst; recapture')
    coef=fit(~spike);component=periodic@coef[2:];filtered=y-component
    usable=filtered[~spike];baseline=float(np.mean(usable))
    trend=abs(robust_slope(t[~spike]*1000,usable))*span/max(abs(baseline),1.0)
    amplitudes={str(float(freq)):float(np.hypot(*coef[2+2*i:4+2*i])) for i,freq in enumerate(frequencies)}
    relative_rms=float(np.sqrt(np.mean(component[~spike]**2))/max(abs(baseline),1.0))
    flags=['LIGHT_NOISE'] if relative_rms>m['max_relative_rms'] else []
    remeasure=trend>config['group_qc']['max_trend_fraction']
    if remeasure:flags.append('TREND')
    residual_rms=float(np.sqrt(np.mean((y-design@coef)[~spike]**2)))
    noise_floor=min(c['noise_floor_mv'] for c in config['channels'].values())
    if residual_rms > max(abs(baseline)*m['max_relative_rms'], noise_floor):
        flags.append('LIGHT_NOISE_RESIDUAL');remeasure=True
    summary={'sampling_hz':float(1/np.median(dt)),'duration_s':span,'n_raw':len(y),'n_valid':int((~spike).sum()),
        'harmonic_amplitudes_mv':amplitudes,'periodic_rms_mv':float(np.sqrt(np.mean(component[~spike]**2))),
        'relative_periodic_rms':relative_rms,'mean_before_mv':float(np.mean(y[~spike])),
        'residual_rms_mv':residual_rms,
        'mean_after_mv':baseline,'trend_fraction':float(trend),'flags':flags,
        'decision':'REMEASURE' if remeasure else 'FILTERED','method':'HARMONIC_REGRESSION_WITH_SPIKE_MASK',
        'scope':'Stationary ADC phase burst; removes coherent configured frequencies, not proof of environmental causation'}
    return np.where(spike,np.nan,filtered),spike,summary


def parse_burst_record(values):
    if len(values)!=len(BURST_COLUMNS) or any(not isinstance(v,str) or not v or v!=v.strip() for v in values):
        raise ValueError('Exact nonempty ADC burst fields required')
    row=dict(zip(BURST_COLUMNS,values))
    for key in ('session_id','boot_id','sample_id','config_version'):validate_identifier(row[key])
    if row['channel'] not in CHANNELS or row['phase'] not in PHASES:raise ValueError('Invalid burst channel/phase')
    for key in ('dev_ts_us','pga_mv'):
        if not row[key].isascii() or not row[key].isdigit():raise ValueError(f'Nonnegative integer {key} required')
        row[key]=int(row[key])
        if row[key]>2**63-1:raise ValueError('Burst integer exceeds int64')
    row['value_mv']=float(row['value_mv'])
    if not math.isfinite(row['value_mv']) or row['pga_mv'] not in (2048,4096):raise ValueError('Invalid burst voltage/PGA')
    return row


def read_bursts(path):
    groups=[];seen=set();previous={}
    with open(path,encoding='utf-8-sig',newline='') as f:
        reader=csv.reader(f,strict=True)
        if next(reader,None)!=BURST_COLUMNS:raise ValueError('Exact ADC burst header required')
        for line,values in enumerate(reader,2):
            row=parse_burst_record(values)
            key=tuple(row[k] for k in ('session_id','boot_id','sample_id','channel','phase'))
            clock_key=key[:2]
            if row['dev_ts_us']<=previous.get(clock_key,-1):raise ValueError('Burst clock/order reversed or duplicated')
            previous[clock_key]=row['dev_ts_us']
            if not groups or key!=tuple(groups[-1][0][k] for k in ('session_id','boot_id','sample_id','channel','phase')):
                if key in seen:raise ValueError('Burst segment repeated; use a new sample ID')
                seen.add(key);groups.append([])
            row['source_line']=line;groups[-1].append(row)
    if not groups:raise ValueError('Empty ADC burst file')
    return groups


def process_bursts(groups,config,acquisition_config_version=None):
    points=[];summaries=[]
    for rows in groups:
        first=rows[0];ch=first['channel']
        expected_version=acquisition_config_version or config['config_version']
        if any(r['config_version']!=expected_version or r['pga_mv']!=config['hardware']['pga_mv'] for r in rows):
            raise ValueError('Burst acquisition config/PGA mismatch')
        if any(r['value_mv']>=min(r['pga_mv'],config['channels'][ch]['saturation_mv']) or r['value_mv']<0 for r in rows):
            raise ValueError('SATURATION/INVALID_OPTICAL in ADC burst; filtering cannot recover clipped observations')
        filtered,spike,summary=harmonic_filter([r['dev_ts_us']/1e6 for r in rows],[r['value_mv'] for r in rows],config)
        summary.update({k:first[k] for k in ('session_id','boot_id','sample_id','channel','phase')})
        summary.update(start_us=rows[0]['dev_ts_us'],end_us=rows[-1]['dev_ts_us'])
        for r,value,bad in zip(rows,filtered,spike):
            points.append({**r,'value_filtered_mv':float(value) if np.isfinite(value) else None,
                           'frame_decision':'REJECT' if bad else 'KEEP','reason':'SPIKE_CH' if bad else '',
                           'burst_decision':summary['decision']})
        summaries.append(summary)
    return points,summaries


def summarize_phase_triplets(summaries,config):
    """Dark-correct complete phase sets; this diagnostic lacks TMP/TSL telemetry."""
    grouped={}
    for s in summaries:
        key=tuple(s[k] for k in ('session_id','boot_id','sample_id','channel'))
        grouped.setdefault(key,{})[s['phase']]=s
    results=[]
    for key,phases in grouped.items():
        row=dict(zip(('session_id','boot_id','sample_id','channel'),key));flags=[]
        row.update(I_before_mv=None,I_after_mv=None,qualification='ADC_PHASE_DIAGNOSTIC_ONLY_NO_TEMPERATURE_TSL_QC')
        if set(phases)!=set(PHASES):flags.append('INCOMPLETE_PHASE_SET')
        else:
            pre,on,post=(phases[p] for p in PHASES);ch=key[-1];v=config['channels'][ch]
            if not (pre['end_us']<on['start_us'] and on['end_us']<post['start_us']):flags.append('PHASE_ORDER_INVALID')
            for name,field in (('I_before_mv','mean_before_mv'),('I_after_mv','mean_after_mv')):
                row[name]=on[field]-(pre[field]+post[field])/2
            dark=(pre['mean_after_mv']+post['mean_after_mv'])/2
            if row['I_after_mv']<v['weak_min_mv']:flags.append('WEAK_SIGNAL')
            if abs(post['mean_after_mv']-pre['mean_after_mv'])>v['dark_drift_mv']:flags.append('DARK_DRIFT')
            if dark-v['dark_baseline_mv']>v['dark_excess_mv']:flags.append('AMBIENT_LEAK')
            if any(s['decision']=='REMEASURE' for s in phases.values()):flags.append('PHASE_REMEASURE')
        row.update(flags=flags,decision='REMEASURE' if flags else 'ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC')
        results.append(row)
    return results


def simulate_bursts(config,seed=42,fs=500.0,duration=1.0,amplitudes=(2.0,1.0,0.5),spike=False):
    if not np.isfinite(fs) or not np.isfinite(duration) or fs<=0 or duration<=0 or fs*duration>1e6:
        raise ValueError('Finite positive bounded burst sampling/duration required')
    rng=np.random.default_rng(seed);rows=[];truth=[];offset=0
    for ch in CHANNELS:
        for phase in PHASES:
            n=int(round(fs*duration));t=np.arange(n)/fs
            baseline=config['channels'][ch]['dark_baseline_mv']+(300 if phase=='ON' else 0)
            y=np.full(n,baseline)+rng.normal(0,.05,n)
            for h,amp in enumerate(amplitudes,1):y+=amp*np.sin(2*np.pi*config['mains']['fundamental_hz']*h*t+.3*h)
            if spike:y[n//2]+=30
            for i,value in enumerate(y):
                row=dict(zip(BURST_COLUMNS,['SIM_BURST','BOOT_BURST','S_BURST',ch,phase,
                    offset+int(round(i*1e6/fs)),float(value),config['hardware']['pga_mv'],config['config_version']]))
                rows.append(row);truth.append({'source_line':len(rows)+1,'true_value_mv':baseline})
            offset+=int((duration+.1)*1e6)
    return rows,truth
