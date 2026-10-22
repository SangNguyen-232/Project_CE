"""Simulation-first research tools: filter benchmark, fault-amplitude sweeps,
threshold ROC sweeps, stage ablation, per-channel threshold estimation.
Every result is SIMULATION_ONLY unless the input is explicitly real data."""
import copy
import numpy as np
from .config import validate_config
from .core import process_records, physical_gate, detect_group
from .schema import CHANNELS
from .signals import filter_segments
from .simulation_ext import simulate_ext, FAULTS
from .filters_ext import FILTERS, filter_frames

SWEEP_GRIDS = {  # listed in order of increasing severity
    "spike": [0, 1, 2, 3, 5, 10, 20, 30, 50], "step": [0, .005, .01, .02, .03, .05, .1],
    "drift": [0, .005, .01, .02, .04, .08], "random_walk": [0, .001, .002, .004, .008],
    "tremor_sine": [0, .005, .01, .02, .05, .1], "tremor_burst": [0, .005, .01, .02, .05, .1],
    "ambient_flicker": [0, .5, 1, 2, 4, 8], "lid_open": [0, 1, 2, 5, 10, 40],
    "dark_offset": [0, 1, 2, 3, 4, 6, 8], "weak_1050": [310, 50, 20, 10, 8, 6, 5, 4, 3, 2, 1],
    "temp_ramp": [0, .01, .02, .04, .05, .06, .08], "combined": [0, .25, .5, 1, 2]}
THRESHOLD_GRIDS = {
    "channels.*.weak_min_mv": [1., 2., 3., 5., 8., 10., 20.], "group_qc.max_cv_percent": [.5, 1., 1.5, 2., 3., 5., 10.],
    "group_qc.max_trend_fraction": [.005, .01, .02, .03, .05, .1], "hampel.k": [2., 2.5, 3., 4., 5., 6.],
    "group_qc.max_reject_fraction": [.05, .1, .2, .3, .5], "channels.*.dark_excess_mv": [.5, 1., 2., 3., 5., 8.],
    "temperature.max_slope_c_per_s": [.01, .02, .05, .1, .2]}
# (label, fault, simulate_ext kwargs, kind)
DEV_SCENARIOS = [("white", "stable", {}, "stationary"), ("ar1_0.3", "stable", {"noise_model": "ar1", "phi": .3}, "stationary"),
                 ("step_real", "step", {"real_change": True}, "dynamic"), ("drift_real", "drift", {"real_change": True}, "dynamic")]
VAL_SCENARIOS = [("ar1_0.7", "stable", {"noise_model": "ar1", "phi": .7}, "stationary"),
                 ("pink", "stable", {"noise_model": "pink"}, "stationary"),
                 ("student_t", "stable", {"noise_model": "student_t"}, "stationary"),
                 ("step_real_pink", "step", {"real_change": True, "noise_model": "pink"}, "dynamic"),
                 ("random_walk_real", "random_walk", {"real_change": True}, "dynamic")]


def wilson(k, n, z=1.96):
    if n == 0:
        return None, None
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return float(max(0, c - h)), float(min(1, c + h))


def _target(truth):
    return np.array([[t[f"I{ch}_signal_mv"] for ch in CHANNELS] for t in truth])


# ---------------- 1. filter benchmark (multi-objective) ----------------
def filter_benchmark(config, seeds, scenarios, n=60, filters=tuple(FILTERS)):
    metrics = []
    for seed in seeds:
        for label, fault, kw, kind in scenarios:
            rows, truth = simulate_ext(config, seed, n, (fault,), session=f"FB_{seed}", **kw)
            frames, _ = process_records(rows, config)
            valid = np.array([f["frame_decision"] == "KEEP" for f in frames])
            target = _target(truth)
            outs = {f: filter_frames(frames, valid, config, f) for f in filters}
            sup = {f: np.all(np.isfinite(o), axis=1) for f, o in outs.items()}
            common = np.logical_and.reduce(list(sup.values()))
            near = np.abs(np.arange(n) - n // 2) <= 3
            for f, o in outs.items():
                def sse(mask):
                    e = (o - target)[mask]
                    return float(np.sum(e ** 2)), int(e.size), float(np.sum(e))
                s_c, n_c, b_c = sse(common)
                s_t, n_t, _ = sse(common & near)
                s_o, n_o, _ = sse(sup[f])
                metrics.append({"seed": seed, "scenario": label, "kind": kind, "filter": f, "n_keep": int(valid.sum()),
                                "n_support": int(sup[f].sum()), "n_common": int(common.sum()), "sse_common": s_c,
                                "n_common_values": n_c, "bias_sum_common": b_c, "sse_transition": s_t,
                                "n_transition_values": n_t, "sse_own": s_o, "n_own_values": n_o})
    return metrics


def _pool(rows, key_s, key_n):
    n = sum(r[key_n] for r in rows)
    return float(np.sqrt(sum(r[key_s] for r in rows) / n)) if n else None


def summarize_filters(metrics, min_support=0.85, dynamic_limit=1.5):
    fl = list(dict.fromkeys(m["filter"] for m in metrics))
    scen = list(dict.fromkeys((m["scenario"], m["kind"]) for m in metrics))
    table = {}
    for f in fl:
        rel = {"stationary": [], "dynamic": []}
        trans = []
        for s, kind in scen:
            a = [m for m in metrics if m["filter"] == f and m["scenario"] == s]
            b = [m for m in metrics if m["filter"] == "none" and m["scenario"] == s]
            ra, rb = _pool(a, "sse_common", "n_common_values"), _pool(b, "sse_common", "n_common_values")
            if ra is not None and rb:
                rel[kind].append(ra / rb)
            ta, tb = _pool(a, "sse_transition", "n_transition_values"), _pool(b, "sse_transition", "n_transition_values")
            if ta is not None and tb:
                trans.append(ta / tb)
        mine = [m for m in metrics if m["filter"] == f]
        gm = lambda v: float(np.exp(np.mean(np.log(v)))) if v else None
        table[f] = {"stationary_rel_rmse": gm(rel["stationary"]), "dynamic_rel_rmse": gm(rel["dynamic"]),
                    "transition_rel_rmse": gm(trans),
                    "support_fraction": sum(m["n_support"] for m in mine) / max(1, sum(m["n_keep"] for m in mine))}
    def dominated(f):
        a = table[f]
        key = lambda t: (t["stationary_rel_rmse"], t["dynamic_rel_rmse"], 1 - t["support_fraction"])
        return any(g != f and all(x <= y for x, y in zip(key(table[g]), key(a))) and key(table[g]) != key(a) for g in fl)
    eligible = [f for f in fl if table[f]["stationary_rel_rmse"] is not None and table[f]["support_fraction"] >= min_support
                and (table[f]["dynamic_rel_rmse"] or 0) <= dynamic_limit]
    return {"per_filter": table, "pareto_front": [f for f in fl if not dominated(f)],
            "rule": f"minimise stationary_rel_rmse s.t. support_fraction>={min_support}, dynamic_rel_rmse<={dynamic_limit}",
            "recommended": min(eligible, key=lambda f: table[f]["stationary_rel_rmse"]) if eligible else None}


def filter_study(config, dev_seeds, val_seeds, n=60, min_support=.85, dynamic_limit=1.5):
    if set(dev_seeds) & set(val_seeds):
        raise ValueError("Development and validation seeds must not overlap")
    dev = filter_benchmark(config, dev_seeds, DEV_SCENARIOS, n)
    dsum = summarize_filters(dev, min_support, dynamic_limit)
    chosen = dsum["recommended"]            # frozen before validation is evaluated
    val = filter_benchmark(config, val_seeds, VAL_SCENARIOS, n)
    vsum = summarize_filters(val, min_support, dynamic_limit)
    order = sorted((f for f in vsum["per_filter"] if vsum["per_filter"][f]["stationary_rel_rmse"] is not None),
                   key=lambda f: vsum["per_filter"][f]["stationary_rel_rmse"])
    report = {"status": "SIMULATION_ONLY", "development": dsum, "validation": {
        "role": "EVALUATION_ONLY_NO_RESELECTION", "scope": "model shift: different noise models (AR1 0.7, pink, heavy-tail) and a random-walk signal; still synthetic",
        "summary": vsum, "selected_from_development": chosen,
        "selected_metrics": vsum["per_filter"].get(chosen), "rank_by_stationary_rel_rmse": order.index(chosen) + 1 if chosen in order else None}}
    return [{**m, "split": "development"} for m in dev] + [{**m, "split": "validation"} for m in val], report


# ---------------- 2. fault amplitude sweep ----------------
def _detected(fault, frames, groups, truth):
    if fault == "spike":
        idx = [i for i, t in enumerate(truth) if t["expected_frame_fault"]] or [len(frames) // 2]
        return all(frames[i]["frame_decision"] == "REJECT" for i in idx)
    return groups[0]["group_decision"] == "REMEASURE"


def fault_sweep(config, fault, magnitudes, seeds, n=30, **kw):
    out = []
    for M in magnitudes:
        for seed in seeds:
            rows, truth = simulate_ext(config, seed, n, (fault,), magnitude=float(M), session=f"FS_{seed}", **kw)
            frames, groups = process_records(rows, config)
            out.append({"fault": fault, "magnitude": M, "unit": FAULTS[fault][0], "seed": seed,
                        "detected": _detected(fault, frames, groups, truth),
                        "n_accepted_frames": sum(f["accepted_for_analysis"] for f in frames),
                        "group_flags": ";".join(groups[0]["group_qc_flags"])})
    return out


def summarize_sweep(rows):
    res, seen = [], list(dict.fromkeys((r["fault"], r["magnitude"]) for r in rows))
    for fault, M in seen:
        g = [r for r in rows if r["fault"] == fault and r["magnitude"] == M]
        k = sum(r["detected"] for r in g)
        lo, hi = wilson(k, len(g))
        res.append({"fault": fault, "magnitude": M, "n": len(g), "detected": k, "rate": k / len(g), "ci_lo": lo, "ci_hi": hi})
    cross = {}
    for fault in dict.fromkeys(r["fault"] for r in res):
        series = [r for r in res if r["fault"] == fault]
        cross[fault] = {f"first_magnitude_rate>={p}": next((r["magnitude"] for r in series if r["rate"] >= p), None) for p in (.5, .95)}
    return res, cross


# ---------------- 3. threshold sweep (ROC) ----------------
def build_panel(config, seeds, n=30):
    neg = [("stable_white", {}), ("stable_ar1", {"noise_model": "ar1", "phi": .3}), ("stable_pink", {"noise_model": "pink"})]
    panel = []
    for seed in seeds:
        for label, kw in neg:
            panel.append({"label": label, "positive": False, "rows": simulate_ext(config, seed, n, ("stable",), session=f"P_{seed}_{label}", **kw)[0]})
        for fault, (_, _, pos) in FAULTS.items():
            if pos:
                panel.append({"label": fault, "positive": True, "rows": simulate_ext(config, seed, n, (fault,), session=f"P_{seed}_{fault}")[0]})
    return panel


def evaluate_panel(panel, config):
    tp = fp = pos = neg = rej = tot = 0
    per = {}
    for item in panel:
        frames, groups = process_records(item["rows"], config)
        flagged = groups[0]["group_decision"] == "REMEASURE"
        if item["positive"]:
            pos += 1; tp += flagged
            a = per.setdefault(item["label"], [0, 0]); a[0] += flagged; a[1] += 1
        else:
            neg += 1; fp += flagged
            rej += sum(f["frame_decision"] == "REJECT" for f in frames); tot += len(frames)
    return {"tpr": tp / pos if pos else None, "fpr": fp / neg if neg else None, "tpr_ci": wilson(tp, pos), "fpr_ci": wilson(fp, neg),
            "negative_frame_reject_rate": rej / tot if tot else None, "per_fault_tpr": {k: v[0] / v[1] for k, v in per.items()}}


def set_path(cfg, path, value):
    c, parts = copy.deepcopy(cfg), path.split(".")
    def rec(node, i):
        for k in (list(node) if parts[i] == "*" else [parts[i]]):
            if i == len(parts) - 1:
                node[k] = value
            else:
                rec(node[k], i + 1)
    rec(c, 0)
    return validate_config(c)


def get_path(cfg, path):
    node = cfg
    for p in path.split("."):
        node = node[next(iter(node))] if p == "*" else node[p]
    return node


def threshold_sweep(config, path, values, panel):
    rows, current = [], get_path(config, path)
    for v in values:
        try:
            res = evaluate_panel(panel, set_path(config, path, v))
            rows.append({"parameter": path, "value": v, "is_current": v == current, "status": "OK", **res,
                         "per_fault_tpr": res["per_fault_tpr"]})
        except ValueError as exc:
            rows.append({"parameter": path, "value": v, "is_current": v == current, "status": f"INVALID_CONFIG: {exc}"})
    return rows


# ---------------- 4. ablation ----------------
ABLATION_STAGES = ("S0_raw_on", "S1_dark_pre_only", "S2_dark_mean", "S3_physical_gate", "S4_hampel", "S5_ma3")


def ablation(config, faults, seeds, n=30, bad_mv=3.0, noise_model="white"):
    acc = {}
    for seed in seeds:
        for fault in faults:
            rows, truth = simulate_ext(config, seed, n, (fault,), noise_model=noise_model, session=f"AB_{seed}")
            tgt = _target(truth)
            block = [physical_gate(r, config) for r in rows]
            v3 = np.array([not b["frame_reject_reasons"] for b in block])
            detect_group(block, config)
            v4 = np.array([not b["frame_reject_reasons"] for b in block])
            col = lambda k: np.array([[r[f"S{c}_{k}"] for c in CHANNELS] for r in rows])
            on, pre, post = col("on"), col("dark_pre"), col("dark_post")
            s2, allv = on - (pre + post) / 2, np.ones(n, bool)
            stages = {"S0_raw_on": (on, allv), "S1_dark_pre_only": (on - pre, allv), "S2_dark_mean": (s2, allv),
                      "S3_physical_gate": (s2, v3), "S4_hampel": (s2, v4),
                      "S5_ma3": (filter_segments(block, v4, config, "moving_average"), v4)}
            for st, (vals, valid) in stages.items():
                m = valid & np.all(np.isfinite(vals), axis=1)
                err = (vals - tgt)[m]
                a = acc.setdefault((fault, st), [0., 0, 0, 0, 0])
                a[0] += float(np.sum(err ** 2)); a[1] += err.size; a[2] += int(m.sum()); a[3] += n
                a[4] += int((np.abs(err) > bad_mv).any(axis=1).sum()) if err.size else 0
    return [{"fault": f, "stage": s, "rmse_mv": float(np.sqrt(a[0] / a[1])) if a[1] else None, "kept_fraction": a[2] / a[3],
             "contaminated_fraction_of_kept": a[4] / a[2] if a[2] else None, "bad_threshold_mv": bad_mv}
            for (f, s), a in acc.items()]


# ---------------- 5. per-channel thresholds from a stable recording ----------------
def estimate_channel_thresholds(records, config, data_source, weak_factor=10., excess_factor=3., min_frames=10):
    if data_source not in {"real", "simulation"}:
        raise ValueError("Explicit data source required")
    if len(records) < min_frames or len({(r["session_id"], r["boot_id"], r["sample_id"]) for r in records}) != 1:
        raise ValueError(f"Need one stable group with >= {min_frames} frames")
    lsb = config["hardware"]["pga_mv"] / 32768
    new, report = copy.deepcopy(config), {}
    for ch in CHANNELS:
        on, pre, post = (np.array([r[f"S{ch}_{k}"] for r in records]) for k in ("on", "dark_pre", "dark_post"))
        dark, inten = (pre + post) / 2, on - (pre + post) / 2
        floor = max(float(np.std(inten, ddof=1)), lsb)
        weak = weak_factor * floor
        if np.mean(inten) < 3 * weak:
            raise ValueError(f"{ch}: mean signal {np.mean(inten):.2f} mV < 3x weak_min {weak:.2f} mV; fix optics/LED drive first")
        new["channels"][ch].update(noise_floor_mv=floor, noise_sigma0_mv=floor, weak_min_mv=float(weak),
            dark_baseline_mv=float(np.median(dark)), dark_excess_mv=max(excess_factor * float(np.std(dark, ddof=1)), 5 * lsb),
            dark_drift_mv=max(excess_factor * float(np.std(post - pre, ddof=1)), 5 * lsb))
        report[ch] = {k: new["channels"][ch][k] for k in ("noise_floor_mv", "weak_min_mv", "dark_baseline_mv", "dark_excess_mv", "dark_drift_mv")}
        report[ch]["mean_signal_mv"] = float(np.mean(inten))
    new["config_version"] = config["config_version"] + "-chan"
    validate_config(new)
    return new, {"status": "PROVISIONAL_ESTIMATE_NOT_VALIDATED", "data_source": data_source, "n_frames": len(records),
                 "weak_factor": weak_factor, "excess_factor": excess_factor, "channels": report}
