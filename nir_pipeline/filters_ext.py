"""Candidate temporal denoisers evaluated on contiguous KEEP segments.
NaN = no support (never zero). Causal filters (ema/kalman) drop a 2-point warm-up."""
import numpy as np
from scipy.signal import savgol_filter
from .schema import CHANNELS
from .signals import contiguous_segments

FILTERS = {
    "none": ("none", {}), "ma3": ("ma", {"w": 3}), "ma5": ("ma", {"w": 5}), "ma7": ("ma", {"w": 7}),
    "median3": ("median", {"w": 3}), "median5": ("median", {"w": 5}),
    "sg5_2": ("sg", {"w": 5, "p": 2}), "sg7_2": ("sg", {"w": 7, "p": 2}), "sg7_3": ("sg", {"w": 7, "p": 3}),
    "ema_0p5": ("ema", {"a": .5}), "ema_0p3": ("ema", {"a": .3}), "ema_0p2": ("ema", {"a": .2}),
    "kalman_q0p01": ("kalman", {"q": .01}), "kalman_q0p1": ("kalman", {"q": .1}),
}
CAUSAL = {"ema", "kalman"}


def _kalman(x, q_ratio, r):
    out = np.full(len(x), np.nan)
    xh, P, q = x[0], r, q_ratio * r
    for i in range(1, len(x)):
        P += q
        K = P / (P + r)
        xh += K * (x[i] - xh)
        P *= 1 - K
        out[i] = xh
    out[:2] = np.nan
    return out


def filter_series(x, name, noise_floor=0.5):
    kind, p = FILTERS[name]
    x = np.asarray(x, float)
    n = len(x)
    y = np.full(n, np.nan)
    if kind == "none":
        return x.copy()
    if kind in ("ma", "median", "sg"):
        w = p["w"]
        if n < w:
            return y
        m = w // 2
        if kind == "ma":
            full = np.convolve(x, np.ones(w) / w, mode="same")
        elif kind == "median":
            full = np.array([np.median(x[max(0, i - m):i + m + 1]) if m <= i < n - m else np.nan for i in range(n)])
        else:
            full = savgol_filter(x, w, p["p"], mode="interp")
        y[m:n - m] = full[m:n - m]
        return y
    if n < 3:
        return y
    if kind == "ema":
        out = np.empty(n)
        out[0] = x[0]
        for i in range(1, n):
            out[i] = p["a"] * x[i] + (1 - p["a"]) * out[i - 1]
        out[:2] = np.nan
        return out
    return _kalman(x, p["q"], noise_floor ** 2)


def filter_frames(rows, valid, config, name):
    """(n_frames, 3) filtered I_input_mv; segments never cross rejected frames or gaps."""
    g = config["group_qc"]
    out = np.full((len(rows), 3), np.nan)
    for idx in contiguous_segments(rows, valid, g["cadence_ms"], g["cadence_tolerance_fraction"]):
        for j, ch in enumerate(CHANNELS):
            x = [rows[i][f"I{ch}_input_mv"] for i in idx]
            out[idx, j] = filter_series(x, name, config["channels"][ch]["noise_floor_mv"])
    return out
