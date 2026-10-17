"""Single-pass detectors and comparators. No resampling or hidden interpolation."""
import numpy as np
from scipy.signal import savgol_filter
from scipy.stats import theilslopes


def contiguous_segments(rows, usable, cadence_ms, tolerance):
    segments, current = [], []
    for i, row in enumerate(rows):
        if not usable[i]:
            if current: segments.append(current)
            current=[]
            continue
        if current:
            previous=rows[current[-1]]
            dt=row["dev_ts_ms"]-previous["dev_ts_ms"]
            if row["run_order"] != previous["run_order"]+1 or abs(dt-cadence_ms)>cadence_ms*tolerance:
                segments.append(current); current=[]
        current.append(i)
    if current: segments.append(current)
    return segments


def hampel_mask(x, window, k, noise_floor):
    x=np.asarray(x,dtype=float)
    mask=np.zeros(len(x),dtype=bool); context=np.zeros(len(x),dtype=bool)
    h=window//2
    for i in range(h,len(x)-h):
        w=x[i-h:i+h+1]; center=float(np.median(w))
        scale=max(1.4826*float(np.median(np.abs(w-center))),noise_floor)
        context[i]=True
        mask[i]=abs(x[i]-center)>k*scale
    return mask,context


def robust_slope(times_ms, values):
    times=np.asarray(times_ms,dtype=float)/1000
    values=np.asarray(values,dtype=float)
    return float(theilslopes(values,times)[0]) if len(values)>=3 and np.ptp(times)>0 else 0.0


def lag1(values):
    x=np.asarray(values,dtype=float)
    if len(x)<4 or np.std(x[:-1])<1e-12 or np.std(x[1:])<1e-12: return 0.0
    return float(np.corrcoef(x[:-1],x[1:])[0,1])


def compare_segments(rows, valid, config):
    """Same eligible interior positions for P0/MA/SG. Unsupported points stay absent."""
    g=config["group_qc"]; c=config["comparators"]
    segments=contiguous_segments(rows,valid,g["cadence_ms"],g["cadence_tolerance_fraction"])
    outputs=[]
    width=max(c["ma_window"],c["sg_window"]); margin=width//2
    for idx in segments:
        if len(idx)<width: continue
        for ch in ("850","940","1050"):
            x=np.array([rows[i][f"I{ch}_mv"] for i in idx])
            ma=np.convolve(x,np.ones(c["ma_window"])/c["ma_window"],mode="same")
            sg=savgol_filter(x,c["sg_window"],c["sg_polyorder"],mode="interp")
            # A common interior mask eliminates unequal endpoint support.
            for pos in range(margin,len(idx)-margin):
                outputs.append({"group_id":rows[idx[pos]]["group_id"],"run_order":rows[idx[pos]]["run_order"],
                    "channel":ch,"P0_mv":float(x[pos]),"P1_ma_mv":float(ma[pos]),"P2_sg_mv":float(sg[pos])})
    return outputs
