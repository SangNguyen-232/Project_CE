"""Extended simulator: temporal-noise models, tremor, flicker, combined faults.

SYNTHETIC. Ambient->TSL counts mapping and all magnitudes are assumptions, not
measurements. Truth (true signal, fault labels) is returned separately and never
placed in the rows that enter the pipeline.
"""
from datetime import datetime, timedelta, timezone
import numpy as np
from .schema import CHANNELS
from .simulation import ALPHA_TRIAL

NOISE_MODELS = ("white", "ar1", "pink", "student_t")
# name -> (unit, default magnitude, group should be REMEASURE at default magnitude)
FAULTS = {
    "stable": ("none", 0.0, False),
    "spike": ("mV", 30.0, False),                      # frame-level fault
    "step": ("fraction", 0.10, True),
    "drift": ("fraction_total", 0.08, True),
    "random_walk": ("fraction_per_frame_sd", 0.004, True),
    "tremor_sine": ("fraction_amplitude", 0.05, True),  # 0.37 Hz sampled at 2 Hz (aliasing is not modelled away)
    "tremor_burst": ("fraction_halfrange", 0.05, True),
    "ambient_flicker": ("mV", 4.0, True),
    "lid_open": ("mV", 40.0, True),
    "dark_offset": ("mV", 8.0, True),
    "weak_1050": ("mV_level_of_1050", 4.0, True),
    "temp_ramp": ("C_per_s", 0.08, True),
    "combined": ("scale", 1.0, True),
}
EXT_SCENARIOS = tuple(FAULTS)


def unit_series(rng, n, model, phi=0.3):
    """Zero-mean, unit-variance temporal noise. pink is normalised per series."""
    if model == "white":
        return rng.normal(size=n)
    if model == "ar1":
        e = rng.normal(size=n + 50)
        x = np.zeros(n + 50)
        for i in range(1, n + 50):
            x[i] = phi * x[i - 1] + e[i]
        return x[50:] * np.sqrt(1 - phi ** 2)
    if model == "pink":
        size = 2 * n
        spec = np.fft.rfft(rng.normal(size=size))
        f = np.fft.rfftfreq(size)
        f[0] = f[1]
        x = np.fft.irfft(spec / np.sqrt(f), size)[:n]
        return (x - x.mean()) / x.std()
    if model == "student_t":
        return rng.standard_t(3, size=n) / np.sqrt(3.0)
    raise ValueError("Unknown noise model")


def _apply(name, M, st):
    n, rng, cad = st["n"], st["rng"], st["cad"]
    t, mid = np.arange(n), n // 2
    if name == "spike":
        st["add"][mid, 1] += M
        st["fault_frames"].append(mid)
    elif name == "step":
        st["change"][t >= mid] -= M
    elif name == "drift":
        st["change"] -= M * t / (n - 1)
    elif name == "random_walk":
        st["change"] += np.cumsum(rng.normal(0, M, n))
    elif name == "tremor_sine":
        st["dist"] *= (1 + M * np.sin(2 * np.pi * 0.37 * t * cad / 1000 + rng.uniform(0, 2 * np.pi)))[:, None]
    elif name == "tremor_burst":
        i = 0
        while i < n:
            i += int(rng.integers(2, 6))
            length = int(rng.integers(3, 6))
            sel = np.arange(i, min(n, i + length))
            if len(sel):
                st["dist"][sel] *= (1 + rng.uniform(-M, M, len(sel)))[:, None]
            i += length
    elif name == "ambient_flicker":
        on = rng.random(n) < 1 / 3
        for k in ("pre", "on", "post"):
            st["amb"][k] += on * M * rng.uniform(0, 1, n)
    elif name == "lid_open":
        for k in ("pre", "on", "post"):
            st["amb"][k][n // 3:2 * n // 3] += M
    elif name == "dark_offset":
        for k in ("pre", "on", "post"):
            st["amb"][k] += M
    elif name == "weak_1050":
        st["level"][2] = M
    elif name == "temp_ramp":
        st["temp"] += M * (t - (n - 1) / 2) * cad / 1000
        st["thermal"] = True
    elif name == "combined":
        for sub, scale in (("random_walk", .003), ("tremor_burst", .03), ("spike", 20.), ("temp_ramp", .03), ("ambient_flicker", 2.)):
            _apply(sub, scale * M, st)


def simulate_ext(config, seed=42, n=30, scenarios=("stable",), magnitude=None, noise_model="white",
                 phi=0.3, noise_scale=1.0, correlation=0.3, real_change=False, session="EXT_01"):
    """One group per scenario. magnitude: None (defaults) | float (all) | dict name->float.
    real_change=True puts step/drift/random_walk into the TRUE signal (filter-tracking tests);
    False treats them as disturbances (fault-detection tests)."""
    if type(n) is not int or n < 10:
        raise ValueError("n must be an integer >= 10")
    if noise_model not in NOISE_MODELS or not -1 < phi < 1:
        raise ValueError("Invalid noise model/phi")
    if not np.isfinite(noise_scale) or noise_scale <= 0 or not 0 <= correlation < 1:
        raise ValueError("Invalid noise scale/correlation")
    scen = tuple(scenarios)
    if not scen or len(set(scen)) != len(scen) or any(s not in FAULTS for s in scen):
        raise ValueError("Choose distinct known scenarios")
    rng = np.random.default_rng(seed)
    cad, pga = config["group_qc"]["cadence_ms"], config["hardware"]["pga_mv"]
    lsb = pga / 32768
    clock = datetime(2026, 10, 22, tzinfo=timezone.utc)
    base_levels = np.array([300., 310., 320.])
    dark_base = np.array([config["channels"][c]["dark_baseline_mv"] for c in CHANNELS])
    sigma = np.array([np.hypot(config["channels"][c]["noise_sigma0_mv"], config["channels"][c]["noise_rho"] * base_levels[j])
                      for j, c in enumerate(CHANNELS)]) * noise_scale
    rows, truth, order = [], [], 0
    for gi, name in enumerate(scen):
        M = (magnitude.get(name, FAULTS[name][1]) if isinstance(magnitude, dict)
             else FAULTS[name][1] if magnitude is None else float(magnitude))
        sample = f"{session}_S_{gi:02d}_{name}"
        common = unit_series(rng, n, noise_model, phi)
        indep = np.column_stack([unit_series(rng, n, noise_model, phi) for _ in CHANNELS])
        noise = sigma * (np.sqrt(correlation) * common[:, None] + np.sqrt(1 - correlation) * indep)
        st = {"n": n, "rng": rng, "cad": cad, "change": np.zeros(n), "dist": np.ones((n, 3)), "add": np.zeros((n, 3)),
              "amb": {k: np.zeros(n) for k in ("pre", "on", "post")}, "level": base_levels.copy(),
              "temp": 25 + rng.normal(0, .01, n), "thermal": False, "fault_frames": []}
        _apply(name, M, st)
        if real_change:
            signal, mult = st["level"][None, :] * (1 + st["change"])[:, None], np.ones((n, 3))
        else:
            signal, mult = np.tile(st["level"], (n, 1)), (1 + st["change"])[:, None] * np.ones((1, 3))
        thermal = (1 + np.array([ALPHA_TRIAL[c] for c in CHANNELS])[None, :] * (st["temp"] - 25)[:, None]) if st["thermal"] else 1.0
        intensity = signal * mult * st["dist"] * thermal + noise + st["add"]
        dark = dark_base + rng.normal(0, .015, (n, 3))
        pre = dark + st["amb"]["pre"][:, None] + rng.normal(0, .015, (n, 3))
        post = dark + st["amb"]["post"][:, None] + rng.normal(0, .015, (n, 3))
        on = dark + st["amb"]["on"][:, None] + intensity
        q = lambda v: np.round(np.clip(v, -pga, pga - lsb) / lsb) * lsb
        pre, post, on = q(pre), q(post), q(on)
        amb_max = np.max([st["amb"][k] for k in ("pre", "on", "post")], axis=0)
        positive = FAULTS[name][2] and (M != 0 or name == "weak_1050" and M < 300)
        for i in range(n):
            order += 1
            dt = clock + timedelta(milliseconds=order * cad)
            r = {"session_id": session, "batch_id": f"B_{session}", "sample_id": sample, "concentration": 0.0,
                 "repetition_id": i + 1, "timestamp": dt.isoformat(), "tmp117_temp_c": float(st["temp"][i]),
                 "tmp117_status": "OK", "tmp117_age_ms": 100,
                 "tsl2591_ch0_raw": 12 + int(round(8 * amb_max[i])), "tsl2591_ch1_raw": 4 + int(round(3 * amb_max[i])),
                 "tsl2591_lux": float(0.0025 + 0.02 * amb_max[i]), "tsl2591_gain": config["hardware"]["tsl_gain"],
                 "tsl2591_integration_ms": config["hardware"]["tsl_integration_ms"], "tsl2591_status": "OK",
                 "schema_version": "2", "config_version": config["config_version"], "fw_version": "sim-ext-v2",
                 "sample_type": "STANDARD", "cuvette_id": "SIM_CUVETTE", "run_order": order, "pga_mv": pga,
                 "dev_ts_ms": order * cad, "boot_id": f"BOOT_{session}", "host_received_at_utc": dt.isoformat()}
            for j, ch in enumerate(CHANNELS):
                r[f"S{ch}_on"], r[f"S{ch}_dark_pre"], r[f"S{ch}_dark_post"] = float(on[i, j]), float(pre[i, j]), float(post[i, j])
            rows.append(r)
            truth.append({"session_id": session, "boot_id": r["boot_id"], "run_order": order, "sample_id": sample,
                          "scenario": name, "magnitude": M, "noise_model": noise_model, "real_change": real_change,
                          "expected_frame_fault": i in st["fault_frames"] and M != 0,
                          "group_should_remeasure": bool(positive),
                          **{f"I{ch}_signal_mv": float(signal[i, j]) for j, ch in enumerate(CHANNELS)}})
    return rows, truth
