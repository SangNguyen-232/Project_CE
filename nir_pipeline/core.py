"""P0: immutable optical observations -> frame masks -> group QC -> raw valid mean."""
import math
import numpy as np
from .schema import CHANNELS
from .signals import contiguous_segments, hampel_mask, robust_slope, lag1, compare_segments


def physical_gate(record, config):
    r=dict(record)
    flags={c:[] for c in CHANNELS}; reasons=[]
    def fail(name, ch=None):
        if ch is not None: flags[ch].append(name)
        label=f"{name}:{ch}" if ch else name
        if label not in reasons: reasons.append(label)
    hw=config["hardware"]; temp=config["temperature"]; amb=config["ambient"]
    if r["pga_mv"] != hw["pga_mv"] or r["config_version"] != config["config_version"]:
        fail("CONFIG_MISMATCH")
    if r["tsl2591_gain"] != hw["tsl_gain"] or r["tsl2591_integration_ms"] != hw["tsl_integration_ms"]:
        fail("CONFIG_MISMATCH")
    for c in CHANNELS:
        v=config["channels"][c]
        on,pre,post=(r[f"S{c}_{p}"] for p in ("on","dark_pre","dark_post"))
        dark=(pre+post)/2; intensity=on-dark
        r[f"D{c}_mv"]=dark; r[f"I{c}_mv"]=intensity
        if on>v["saturation_mv"] or max(on,pre,post)>=r["pga_mv"]:
            fail("SATURATION",c)
        if min(pre,post)<0: fail("INVALID_OPTICAL",c)
        if intensity<=0 or intensity<v["weak_min_mv"]: fail("WEAK_SIGNAL",c)
        if abs(post-pre)>v["dark_drift_mv"]: fail("DARK_DRIFT",c)
        if dark-v["dark_baseline_mv"]>v["dark_excess_mv"]: fail("DARK_EXCESS",c)
    if r["tmp117_status"] != "OK" or r["tsl2591_status"] != "OK": fail("SENSOR_FAULT")
    if r["tmp117_age_ms"]>temp["max_age_ms"]: fail("TEMP_STALE")
    if not temp["min_c"]<=r["tmp117_temp_c"]<=temp["max_c"] or abs(r["tmp117_temp_c"]-temp["reference_c"])>temp["tolerance_c"]:
        fail("TEMP_OUT_OF_RANGE")
    if max(r["tsl2591_ch0_raw"],r["tsl2591_ch1_raw"])>=amb["saturation_counts"]: fail("SATURATION")
    if r["tsl2591_lux"]<0: fail("SENSOR_FAULT")
    if (r["tsl2591_ch0_raw"]-amb["baseline_ch0"]>amb["max_delta_ch0"] or
        r["tsl2591_ch1_raw"]-amb["baseline_ch1"]>amb["max_delta_ch1"] or r["tsl2591_lux"]>amb["max_lux"]):
        fail("AMBIENT_EXCESS")
    r.update(channel_flags=flags,frame_reject_reasons=reasons,frame_warning_flags=list(r.get("acquisition_warning_flags",[])),
             frame_context_status="NOT_EVALUATED",qc_registry_version=config["qc_registry_version"])
    return r


def _add_warning(row,name):
    if name not in row["frame_warning_flags"]: row["frame_warning_flags"].append(name)


def detect_group(rows,config):
    """Detect once on gate-valid contiguous raw segments; never compress a gap."""
    gate_valid=np.array([not r["frame_reject_reasons"] for r in rows])
    g=config["group_qc"]; h=config["hampel"]; shadow=config["shadow"]
    context=np.zeros(len(rows),dtype=bool)
    segments=contiguous_segments(rows,gate_valid,g["cadence_ms"],g["cadence_tolerance_fraction"])
    for idx in segments:
        for c in CHANNELS:
            x=np.array([rows[i][f"I{c}_mv"] for i in idx])
            mask,ctx=hampel_mask(x,h["window"],h["k"],config["channels"][c]["noise_floor_mv"])
            for pos,i in enumerate(idx):
                context[i]|=ctx[pos]
                if mask[pos]:
                    rows[i]["channel_flags"][c].append("SPIKE_CH")
                    rows[i]["frame_reject_reasons"].append(f"SPIKE_CH:{c}")
    for i,r in enumerate(rows):
        r["frame_context_status"]=("FULL_CONTEXT" if context[i] else "INSUFFICIENT_CONTEXT") if gate_valid[i] else "NOT_EVALUATED"
    indices=np.flatnonzero(gate_valid)
    if len(indices)>=shadow["min_n"]:
        x=np.array([[rows[i][f"I{c}_mv"] for c in CHANNELS] for i in indices])
        # Gate-valid intensities are strictly positive. No clipping before log.
        logs=np.log(x); centers=np.median(logs,axis=0)
        common=np.mean(logs-centers,axis=1)
        ratios=np.column_stack([logs[:,0]-logs[:,1],logs[:,2]-logs[:,1]])
        ratio_residual=ratios-np.median(ratios,axis=0)
        ratio_delta=np.max(np.abs(ratio_residual),axis=1)
        log_floor=np.array([config["channels"][c]["noise_floor_mv"] for c in CHANNELS])/np.exp(centers)
        scales=np.maximum(1.4826*np.median(np.abs(logs-centers),axis=0),log_floor)
        standardized=np.clip((logs-centers)/scales,-3,3)
        if np.all(np.std(standardized,axis=0)>1e-12):
            corr=np.corrcoef(standardized,rowvar=False)
        else: corr=np.eye(3)
        # Provisional robust shrinkage: record diagnostics, never promote to reject.
        covariance=np.diag(scales)@(0.8*corr+0.2*np.eye(3))@np.diag(scales)
        common_z=common/math.sqrt(float(np.sum(covariance))/9)
        transform=np.array([[1,-1,0],[0,-1,1]])
        ratio_covariance=transform@covariance@transform.T
        ratio_z=np.sqrt(np.maximum(0,np.einsum('ij,jk,ik->i',ratio_residual,np.linalg.pinv(ratio_covariance),ratio_residual)))
        for pos,i in enumerate(indices):
            rows[i]["common_mode_log"]=float(common[pos]); rows[i]["ratio_delta_log"]=float(ratio_delta[pos])
            rows[i]["common_mode_z"]=float(common_z[pos]);rows[i]["ratio_mahalanobis"]=float(ratio_z[pos])
            if abs(common[pos])>shadow["common_mode_log_limit"] and abs(common_z[pos])>shadow["k_common"]: _add_warning(rows[i],"COMMON_MODE_CANDIDATE")
            if ratio_delta[pos]>shadow["ratio_log_limit"] and ratio_z[pos]>shadow["k_ratio"]: _add_warning(rows[i],"RATIO_ANOMALY_CANDIDATE")
        for col,c in enumerate(CHANNELS):
            median=float(np.median(x[:,col])); mad=float(np.median(np.abs(x[:,col]-median)))
            scale=max(1.4826*mad,config["channels"][c]["noise_floor_mv"])
            for pos,i in enumerate(indices):
                if not context[i] and abs(x[pos,col]-median)>h["global_candidate_k"]*scale:
                    _add_warning(rows[i],f"GLOBAL_OUTLIER_CANDIDATE:{c}")
    return gate_valid,context


def summarize_group(rows,config,gate_valid,context,invalid_count=0):
    g=config["group_qc"]; valid=np.array([not r["frame_reject_reasons"] for r in rows])
    first=rows[0]; n=int(valid.sum()); n_raw=len(rows)+invalid_count
    fraction=(n_raw-n)/n_raw; flags=[]
    def flag(name):
        if name not in flags: flags.append(name)
    if n<g["min_valid"]: flag("LOW_N_VALID")
    if fraction>g["max_reject_fraction"]: flag("HIGH_REJECT_RATE")
    coverage=float(context.sum()/gate_valid.sum()) if gate_valid.sum() else 0.0
    if coverage<g["min_context_coverage"]: flag("LOW_DETECTION_COVERAGE")
    if invalid_count: flag("INVALID_RECORDS_IN_GROUP")
    result={k:first[k] for k in ("session_id","batch_id","boot_id","sample_id","sample_type","cuvette_id",
                                  "pga_mv","config_version","fw_version","tsl2591_gain","tsl2591_integration_ms","concentration")}
    result.update(group_id=first["group_id"],n_raw=n_raw,n_valid=n,reject_fraction=fraction,
        detection_coverage=coverage,start_ms=first["dev_ts_ms"],end_ms=rows[-1]["dev_ts_ms"],
        time_ms=(first["dev_ts_ms"]+rows[-1]["dev_ts_ms"])/2)
    gate_indices=np.flatnonzero(gate_valid); valid_indices=np.flatnonzero(valid)
    if len(gate_indices)>=3:
        times=[rows[i]["dev_ts_ms"] for i in gate_indices]
        temperatures=[rows[i]["tmp117_temp_c"] for i in gate_indices]
        result["temp_slope_c_per_s"]=robust_slope(times,temperatures)
        if abs(result["temp_slope_c_per_s"])>config["temperature"]["max_slope_c_per_s"]: flag("TEMP_TREND")
    for c in CHANNELS:
        values=np.array([rows[i][f"I{c}_mv"] for i in valid_indices])
        mean=float(np.mean(values)) if n else None
        sd=float(np.std(values,ddof=1)) if n>=2 else None
        median=float(np.median(values)) if n else None
        mad=float(np.median(np.abs(values-median))) if n else None
        cv=sd/abs(mean)*100 if sd is not None and mean and abs(mean)>=config["channels"][c]["weak_min_mv"] else None
        # SD/sqrt(n) is reported only as an explicitly conditional diagnostic.
        ac=lag1(values)
        cadence_ok=all(rows[b]["run_order"]==rows[a]["run_order"]+1 and
                       abs(rows[b]["dev_ts_ms"]-rows[a]["dev_ts_ms"]-g["cadence_ms"])<=g["cadence_ms"]*g["cadence_tolerance_fraction"]
                       for a,b in zip(valid_indices,valid_indices[1:]))
        independent_diagnostic=n>=4 and cadence_ok and abs(ac)<=g["max_abs_lag1"]
        for key,value in {"mean_mv":mean,"sd_mv":sd,"median_mv":median,"mad_mv":mad,"cv_percent":cv,
                          "lag1":ac,"u_repeat_conditional_mv":sd/math.sqrt(n) if sd is not None and independent_diagnostic else None}.items():
            result[f"I{c}_{key}"]=value
        if not independent_diagnostic: result[f"I{c}_uncertainty_flag"]="INDEPENDENCE_NOT_ESTABLISHED"
        else: result[f"I{c}_uncertainty_flag"]="IID_APPROXIMATION_NOT_FULL_UNCERTAINTY"
        if cv is not None and cv>g["max_cv_percent"]: flag("UNSTABLE_GROUP")
        if len(gate_indices)>=3:
            times=[rows[i]["dev_ts_ms"] for i in gate_indices]
            raw_values=[rows[i][f"I{c}_mv"] for i in gate_indices]
            slope=robust_slope(times,raw_values)
            scale=max(abs(float(np.median(raw_values))),config["channels"][c]["weak_min_mv"])
            trend=abs(slope)*(max(times)-min(times))/1000/scale
            result[f"I{c}_trend_fraction"]=float(trend)
            # Also test sustained endpoint shifts; only a warning requiring remeasurement,
            # not an attempted diagnosis of motion or a detrending operation.
            block=max(1,len(raw_values)//3)
            endpoint=abs(float(np.median(raw_values[-block:]))-float(np.median(raw_values[:block])))/scale
            result[f"I{c}_endpoint_fraction"]=endpoint
            if max(trend,endpoint)>g["max_trend_fraction"]: flag("TREND")
    result["group_qc_flags"]=flags
    result["group_decision"]="REMEASURE" if flags else "ACCEPTED"
    result["parameter_status"]=config["status"]
    return result,valid


def process_records(records,config,invalid_records=None):
    frames=[]; groups=[]; comparisons=[]
    invalid_records=invalid_records or []
    runs=[]
    for record in records:
        key=tuple(record[k] for k in ("session_id","boot_id","sample_id"))
        if not runs or key!=tuple(runs[-1][0][k] for k in ("session_id","boot_id","sample_id")):
            runs.append([])
        runs[-1].append(record)
    invalid_counts=[0]*len(runs)
    for bad in invalid_records:
        key=tuple(bad.get(k+"_hint") for k in ("session_id","boot_id","sample_id"))
        matches=[i for i,rr in enumerate(runs) if key==tuple(rr[0][k] for k in ("session_id","boot_id","sample_id"))]
        if matches:
            line=bad["source_line"]
            def distance(i):
                lo=runs[i][0].get("source_line",line);hi=runs[i][-1].get("source_line",line)
                return max(lo-line,line-hi,0)
            invalid_counts[min(matches,key=distance)]+=1
    def complete(block,invalid_count):
        if not block: return
        gate,ctx=detect_group(block,config)
        summary,valid=summarize_group(block,config,gate,ctx,invalid_count)
        for r,keep in zip(block,valid):
            r["frame_decision"]="KEEP" if keep else "REJECT"
            r["group_qc_flags"]=summary["group_qc_flags"]
            r["group_decision"]=summary["group_decision"]
            r["accepted_for_analysis"]=bool(keep and summary["group_decision"]=="ACCEPTED")
        groups.append(summary); comparisons.extend(compare_segments(block,valid,config));frames.extend(block)
    for rr,count in zip(runs,invalid_counts):
        block=[]
        for record in rr:
            r=physical_gate(record,config)
            r["group_id"]=f"{record['session_id']}:{record['boot_id']}:{record['sample_id']}:{rr[0]['run_order']}"
            block.append(r)
        complete(block,count)
    return frames,groups,comparisons
