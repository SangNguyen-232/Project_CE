"""Dark correction, physical rejection, Hampel detection and temporal denoising."""
import numpy as np
from .schema import CHANNELS
from .signals import contiguous_segments, hampel_mask, robust_slope, filter_segments


def physical_gate(record, config, acquisition_config_version=None):
    r=dict(record)
    flags={c:[] for c in CHANNELS}; reasons=[]
    def fail(name, ch=None):
        if ch is not None: flags[ch].append(name)
        label=f"{name}:{ch}" if ch else name
        if label not in reasons: reasons.append(label)
    hw=config["hardware"]; temp=config["temperature"]; amb=config["ambient"]
    if r["pga_mv"] != hw["pga_mv"] or r["config_version"] != (acquisition_config_version or config["config_version"]):
        fail("CONFIG_MISMATCH")
    if r["tsl2591_gain"] != hw["tsl_gain"] or r["tsl2591_integration_ms"] != hw["tsl_integration_ms"]:
        fail("CONFIG_MISMATCH")
    for c in CHANNELS:
        v=config["channels"][c]
        on,pre,post=(r[f"S{c}_{p}"] for p in ("on","dark_pre","dark_post"))
        dark=(pre+post)/2; intensity=on-dark
        r[f"D{c}_mv"]=dark; r[f"I{c}_mv"]=intensity
        if max(on,pre,post)>=v["saturation_mv"] or max(on,pre,post)>=r["pga_mv"]:
            fail("SATURATION",c)
        if min(pre,post)<0 or (v["dark_baseline_mv"] - dark > v["dark_excess_mv"]): fail("INVALID_OPTICAL",c)
        if intensity<=0 or intensity<v["weak_min_mv"]: fail("WEAK_SIGNAL",c)
        if abs(post-pre)>v["dark_drift_mv"]: fail("DARK_DRIFT",c)
        if dark-v["dark_baseline_mv"]>v["dark_excess_mv"]:
            fail("DARK_EXCESS",c); fail("AMBIENT_LEAK",c)
    if r["tmp117_status"] != "OK" or r["tsl2591_status"] != "OK": fail("SENSOR_FAULT")
    if r["tmp117_age_ms"]>temp["max_age_ms"]: fail("TEMP_STALE")
    if not temp["min_c"]<=r["tmp117_temp_c"]<=temp["max_c"] or abs(r["tmp117_temp_c"]-temp["reference_c"])>temp["tolerance_c"]:
        fail("TEMP_OUT_OF_RANGE")
    if max(r["tsl2591_ch0_raw"],r["tsl2591_ch1_raw"])>=amb["saturation_counts"]: fail("SATURATION")
    if r["tsl2591_lux"]<0: fail("SENSOR_FAULT")
    if (r["tsl2591_ch0_raw"]-amb["baseline_ch0"]>amb["max_delta_ch0"] or
        r["tsl2591_ch1_raw"]-amb["baseline_ch1"]>amb["max_delta_ch1"] or r["tsl2591_lux"]>amb["max_lux"]):
        fail("AMBIENT_EXCESS")
        fail("AMBIENT_LEAK")
    model=temp['model']
    r['temperature_correction_status']='DISABLED'
    for c in CHANNELS:
        r[f'I{c}_temperature_corrected_mv']=None
        r[f'I{c}_input_mv']=r[f'I{c}_mv']
    if temp['compensation_enabled']:
        r['temperature_correction_status']='NOT_APPLIED_REJECTED_INPUT'
        if not model['min_c']<=r['tmp117_temp_c']<=model['max_c']:
            fail('TEMP_MODEL_OUT_OF_RANGE');r['temperature_correction_status']='OUTSIDE_MODEL_RANGE'
        elif not reasons:
            r['temperature_correction_status']='APPLIED_'+model['status']
            for c in CHANNELS:
                corrected=r[f'I{c}_mv']/(1+model['alpha_per_c'][c]*(r['tmp117_temp_c']-temp['reference_c']))
                r[f'I{c}_temperature_corrected_mv']=corrected
                r[f'I{c}_input_mv']=corrected
    warnings=list(r.get('acquisition_warning_flags',[]))
    if not config['optical_reference']['enabled']:warnings.append('OPTICAL_BASELINE_NOT_CONFIGURED')
    warnings.append('MAINS_NOT_IDENTIFIABLE_FROM_FRAME_CSV')
    r.update(channel_flags=flags,frame_reject_reasons=reasons,frame_warning_flags=warnings,
             frame_context_status="NOT_EVALUATED",qc_registry_version=config["qc_registry_version"])
    return r

def detect_group(rows, config):
    """One Hampel pass per channel; a rejected channel rejects the whole frame."""
    gate = np.array([not row['frame_reject_reasons'] for row in rows])
    context = np.zeros(len(rows), dtype=bool)
    g, h = config['group_qc'], config['hampel']
    for idx in contiguous_segments(rows, gate, g['cadence_ms'], g['cadence_tolerance_fraction']):
        for ch in CHANNELS:
            x = [rows[i][f'I{ch}_input_mv'] for i in idx]
            mask, supported = hampel_mask(x, h['window'], h['k'], config['channels'][ch]['noise_floor_mv'])
            for pos, i in enumerate(idx):
                context[i] |= supported[pos]
                if mask[pos]:
                    rows[i]['channel_flags'][ch].append('SPIKE_CH')
                    rows[i]['frame_reject_reasons'].append(f'SPIKE_CH:{ch}')
    for i, row in enumerate(rows):
        row['frame_context_status'] = ('FULL_CONTEXT' if context[i] else 'INSUFFICIENT_CONTEXT') if gate[i] else 'NOT_EVALUATED'
    return gate, context


def summarize_group(rows, config, gate, context, invalid_count=0, unassigned_invalid=False):
    """QC uses unsmoothed observations, so smoothing cannot rescue a bad group."""
    g = config['group_qc']
    valid = np.array([not r['frame_reject_reasons'] for r in rows])
    filtered = filter_segments(rows, valid, config)
    supported = np.all(np.isfinite(filtered), axis=1)
    first = rows[0]
    n, total = int(valid.sum()), len(rows)+invalid_count
    coverage = float(context.sum()/gate.sum()) if gate.any() else 0.0
    summary = {key: first[key] for key in ('group_id', 'session_id', 'boot_id', 'sample_id')}
    summary.update(n_raw=total, n_valid=n, n_filtered=int(supported.sum()),
                   reject_fraction=(total-n)/total, detection_coverage=coverage,
                   filter_method=config['filter']['method'], parameter_status=config['status'])
    flags = []
    ref=config['optical_reference']
    summary['optical_reference_id']=ref['reference_id'] if ref['enabled'] else None
    summary['mains_status']='NOT_IDENTIFIABLE_FROM_FRAME_CSV'
    if n < g['min_valid']: flags.append('LOW_N_VALID')
    if summary['reject_fraction'] > g['max_reject_fraction']: flags.append('HIGH_REJECT_RATE')
    if coverage < g['min_context_coverage']: flags.append('LOW_DETECTION_COVERAGE')
    if summary['n_filtered'] < g['min_filtered']: flags.append('LOW_FILTER_SUPPORT')
    if invalid_count: flags.append('INVALID_RECORDS_IN_GROUP')
    if unassigned_invalid: flags.append('INVALID_RECORDS_UNASSIGNED')
    gate_rows = [r for r, keep in zip(rows, gate) if keep]
    if len(gate_rows) >= 3:
        slope = robust_slope([r['dev_ts_ms'] for r in gate_rows], [r['tmp117_temp_c'] for r in gate_rows])
        summary['temperature_slope_c_per_s'] = slope
        if abs(slope) > config['temperature']['max_slope_c_per_s']: flags.append('TEMP_TREND')
    for column, ch in enumerate(CHANNELS):
        values = np.array([r[f'I{ch}_mv'] for r, keep in zip(rows, valid) if keep])
        mean = float(np.mean(values)) if n else None
        sd = float(np.std(values, ddof=1)) if n >= 2 else None
        cv = 100*sd/abs(mean) if sd is not None and mean else None
        summary.update({f'I{ch}_mean_mv': mean, f'I{ch}_sd_mv': sd, f'I{ch}_cv_percent': cv,
                        f'I{ch}_filtered_mean_mv': float(np.mean(filtered[supported,column])) if supported.any() else None})
        if ref['enabled'] and n:
            center=float(np.median([r[f'I{ch}_input_mv'] for r,keep in zip(rows,valid) if keep]))
            deviation=abs(center/ref['baseline_mv'][ch]-1)
            summary[f'I{ch}_baseline_deviation_fraction']=deviation
            limit=ref['max_deviation_fraction']
            if deviation>limit and not np.isclose(deviation,limit,rtol=1e-12,atol=1e-12):
                flags.append(f'OPTICAL_BASELINE_DEVIATION:{ch}')
        if cv is not None and cv > g['max_cv_percent']:
            if sd is None or sd > config['channels'][ch]['noise_floor_mv']:
                flags.append(f'UNSTABLE_GROUP:{ch}')
        if len(gate_rows) >= 3:
            times = np.array([r['dev_ts_ms'] for r in gate_rows])
            x = np.array([r.get(f'I{ch}_input_mv', r[f'I{ch}_mv']) for r in gate_rows])
            scale = max(abs(float(np.median(x))), config['channels'][ch]['weak_min_mv'])
            trend = abs(robust_slope(times, x))*(times[-1]-times[0])/1000/scale
            block = max(1,len(x)//3)
            endpoint = abs(float(np.median(x[-block:])-np.median(x[:block])))/scale
            summary[f'I{ch}_trend_fraction'] = float(max(trend,endpoint))
            if max(trend,endpoint) > g['max_trend_fraction']: flags.append(f'TREND:{ch}')
    summary['group_qc_flags'] = flags
    summary['group_decision'] = 'REMEASURE' if flags else 'ACCEPTED'
    for i, row in enumerate(rows):
        row.update(frame_decision='KEEP' if valid[i] else 'REJECT',
                   filter_status='FILTERED' if supported[i] else 'REJECTED_INPUT' if not valid[i] else 'INSUFFICIENT_FILTER_CONTEXT',
                   group_qc_flags=flags, group_decision=summary['group_decision'],
                   accepted_for_analysis=bool(supported[i] and not flags))
        for col, ch in enumerate(CHANNELS):
            row[f'I{ch}_filtered_mv'] = float(filtered[i,col]) if supported[i] else None
    return summary


def process_records(records, config, invalid_records=None, acquisition_config_version=None):
    """Process contiguous sample groups without reordering or reading simulator truth."""
    runs = []
    for record in records:
        key = tuple(record[k] for k in ('session_id','boot_id','sample_id'))
        if not runs or key != tuple(runs[-1][0][k] for k in ('session_id','boot_id','sample_id')):
            runs.append([])
        runs[-1].append(record)
    counts = [0]*len(runs)
    unassigned = False
    for bad in invalid_records or []:
        key = tuple(bad.get(k+'_hint') for k in ('session_id','boot_id','sample_id'))
        matches = [i for i, rr in enumerate(runs) if key == tuple(rr[0][k] for k in ('session_id','boot_id','sample_id'))]
        if not matches:
            unassigned = True
            continue
        line = bad['source_line']
        def distance(i):
            lo, hi = runs[i][0].get('source_line',line), runs[i][-1].get('source_line',line)
            return max(lo-line,line-hi,0)
        counts[min(matches,key=distance)] += 1
    frames, groups = [], []
    for rr, count in zip(runs,counts):
        block = [physical_gate(r,config,acquisition_config_version) for r in rr]
        for row in block:
            row['group_id'] = f"{row['session_id']}:{row['boot_id']}:{row['sample_id']}:{rr[0]['run_order']}"
        gate, context = detect_group(block,config)
        groups.append(summarize_group(block,config,gate,context,count,unassigned))
        frames.extend(block)
    return frames, groups