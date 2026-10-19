"""Temporal filters on contiguous frames; no gap filling or edge padding."""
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
            source_gap = ("source_line" in row and "source_line" in previous and
                          row["source_line"] != previous["source_line"]+1)
            if source_gap or row["run_order"] != previous["run_order"]+1 or abs(dt-cadence_ms)>cadence_ms*tolerance:
                segments.append(current); current=[]
        current.append(i)
    if current: segments.append(current)
    return segments


def hampel_mask(x, window, k, noise_floor):
    x=np.asarray(x,dtype=float)
    n=len(x)
    mask=np.zeros(n,dtype=bool); context=np.zeros(n,dtype=bool)
    if n==0: return mask,context
    h=window//2
    for i in range(h,n-h):
        w=x[i-h:i+h+1]; center=float(np.median(w))
        scale=max(1.4826*float(np.median(np.abs(w-center))),noise_floor)
        context[i]=True
        mask[i]=abs(x[i]-center)>k*scale
    for i in range(n):
        if context[i]: continue
        avail_h=min(i,n-1-i)
        if avail_h>=1:
            w=x[i-avail_h:i+avail_h+1]; center=float(np.median(w))
            scale=max(1.4826*float(np.median(np.abs(w-center))),noise_floor)
            mask[i]=abs(x[i]-center)>k*scale
        elif n>=3:
            center=float(np.median(x))
            scale=max(1.4826*float(np.median(np.abs(x-center))),noise_floor)
            mask[i]=abs(x[i]-center)>k*scale
    return mask,context


def robust_slope(times_ms, values):
    times=np.asarray(times_ms,dtype=float)/1000
    values=np.asarray(values,dtype=float)
    return float(theilslopes(values,times)[0]) if len(values)>=3 and np.ptp(times)>0 else 0.0


def filter_segments(rows, valid, config, method=None):
    """Return a (frame, channel) array. NaN means no complete window, never zero."""
    g=config["group_qc"]; c=config["filter"]
    method = method or c["method"]
    if method not in {"none", "moving_average", "savgol"}:
        raise ValueError("Unknown temporal filter")
    segments=contiguous_segments(rows,valid,g["cadence_ms"],g["cadence_tolerance_fraction"])
    outputs=np.full((len(rows),3),np.nan)
    width=1 if method=="none" else c["ma_window"] if method=="moving_average" else c["sg_window"]
    margin=width//2
    for idx in segments:
        if len(idx)<width: continue
        for column,ch in enumerate(("850","940","1050")):
            x=np.array([rows[i].get(f"I{ch}_input_mv",rows[i][f"I{ch}_mv"]) for i in idx])
            if method=="none": y=x
            elif method=="moving_average": y=np.convolve(x,np.ones(width)/width,mode="same")
            else: y=savgol_filter(x,width,c["sg_polyorder"],mode="interp")
            # Exclude every endpoint value influenced by padding/extrapolation.
            for pos in range(margin,len(idx)-margin):
                outputs[idx[pos],column]=float(y[pos])
    return outputs
