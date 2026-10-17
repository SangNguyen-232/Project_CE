"""Fail-closed configuration with explicit units and provisional/calibrated status."""
import copy
import json
import math
from pathlib import Path

CHANNELS = ("850", "940", "1050")
DEFAULT_CONFIG = {
    "schema_version": 2, "config_version": "2.0.0-trial", "qc_registry_version": "2.0.0",
    "status": "PROVISIONAL", "hardware": {"revision": "UNVERIFIED", "pga_mv": 2048,
        "adc_rate_sps": 128, "led_current_ma": {c: 20.0 for c in CHANNELS},
        "tsl_gain": "25X_MED", "tsl_integration_ms": 100, "verified": False},
    "channels": {c: {"weak_min_mv": 5.0, "saturation_mv": 1900.0, "dark_baseline_mv": 7.5,
        "dark_excess_mv": 3.0, "dark_drift_mv": 3.0, "noise_floor_mv": 0.5,
        "noise_sigma0_mv": 0.5, "noise_rho": 0.0} for c in CHANNELS},
    "temperature": {"min_c": 15.0, "max_c": 40.0, "reference_c": 25.0,
        "tolerance_c": 1.0, "max_age_ms": 1000, "max_slope_c_per_s": 0.05,
        "compensation_enabled": False},
    "ambient": {"baseline_ch0": 12, "baseline_ch1": 4, "max_delta_ch0": 80,
        "max_delta_ch1": 50, "max_lux": 0.2, "saturation_counts": 36863},
    "hampel": {"window": 5, "k": 3.0, "global_candidate_k": 3.5},
    "shadow": {"min_n": 5, "common_mode_log_limit": 0.02, "ratio_log_limit": 0.02,
        "k_common": 3.5, "k_ratio": 4.0, "policy": "warn"},
    "group_qc": {"min_valid": 8, "max_reject_fraction": 0.2, "min_context_coverage": 0.5,
        "max_trend_fraction": 0.02, "max_cv_percent": 2.0, "cadence_ms": 500,
        "cadence_tolerance_fraction": 0.1, "max_abs_lag1": 0.4},
    "reference": {"interpolation_enabled": True, "max_gap_ms": 3600000,
        "max_drift_fraction": 0.02, "interpolation_uncertainty_fraction": 0.002},
    "comparators": {"ma_window": 3, "sg_window": 5, "sg_polyorder": 2},
    "calibration": {"noise_profile": "noise_profile.json", "source": "ASSUMED_NOT_EMPIRICAL"},
}


def _same_shape(value, template, path="config"):
    if isinstance(template, dict):
        if not isinstance(value, dict) or set(value) != set(template):
            raise ValueError(f"{path}: expected keys {sorted(template)}")
        for key in template:
            _same_shape(value[key], template[key], f"{path}.{key}")
    elif isinstance(template, bool):
        if type(value) is not bool:
            raise ValueError(f"{path}: boolean required")
    elif isinstance(template, (float, int)):
        if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
            raise ValueError(f"{path}: finite number required")
        if isinstance(template, int) and (not isinstance(value, int)):
            raise ValueError(f"{path}: integer required")
    elif not isinstance(value, str) or not value:
        raise ValueError(f"{path}: nonempty string required")


def validate_config(config):
    _same_shape(config, DEFAULT_CONFIG)
    if config["schema_version"] != 2 or config["status"] not in {"PROVISIONAL", "CALIBRATED"}:
        raise ValueError("Unsupported configuration version/status")
    hw = config["hardware"]
    if hw["pga_mv"] not in (2048, 4096) or hw["adc_rate_sps"] not in (8,16,32,64,128,250,475,860):
        raise ValueError("Invalid PGA/ADC rate")
    if hw["tsl_integration_ms"] not in (100,200,300,400,500,600):
        raise ValueError("Invalid integration time")
    if any(v <= 0 for v in hw["led_current_ma"].values()):
        raise ValueError("LED currents must be positive")
    for ch, v in config["channels"].items():
        if not (0 < v["weak_min_mv"] < v["saturation_mv"] < hw["pga_mv"]):
            raise ValueError(f"{ch}: invalid weak/saturation limits")
        if any(v[k] <= 0 for k in ("dark_excess_mv","dark_drift_mv","noise_floor_mv","noise_sigma0_mv")) or v["noise_rho"] < 0:
            raise ValueError(f"{ch}: invalid noise/physical thresholds")
    t = config["temperature"]
    if not t["min_c"] < t["reference_c"] < t["max_c"] or min(t["tolerance_c"],t["max_age_ms"],t["max_slope_c_per_s"]) <= 0:
        raise ValueError("Invalid temperature limits")
    if t["compensation_enabled"]:
        raise ValueError("Temperature compensation intentionally unavailable until empirical model is implemented/validated")
    for k in ("window",):
        w = config["hampel"][k]
        if w < 3 or w % 2 != 1:
            raise ValueError("Hampel window must be odd >=3")
    if min(config["hampel"]["k"],config["hampel"]["global_candidate_k"]) <= 0:
        raise ValueError("Positive detector coefficients required")
    shadow = config["shadow"]
    if shadow["policy"] != "warn" or shadow["min_n"] < 3 or min(shadow["common_mode_log_limit"],shadow["ratio_log_limit"],shadow["k_common"],shadow["k_ratio"]) <= 0:
        raise ValueError("Shadow detectors must remain warn-only with positive thresholds")
    g = config["group_qc"]
    if g["min_valid"] < 2 or not 0 <= g["max_reject_fraction"] < 1 or not 0 <= g["min_context_coverage"] <= 1:
        raise ValueError("Invalid group counts/fractions")
    if min(g["max_trend_fraction"],g["max_cv_percent"],g["cadence_ms"]) <= 0 or not 0 <= g["cadence_tolerance_fraction"] < 1 or not 0 <= g["max_abs_lag1"] < 1:
        raise ValueError("Invalid group limits")
    r = config["reference"]
    if r["max_gap_ms"] <= 0 or r["max_drift_fraction"] <= 0 or r["interpolation_uncertainty_fraction"] < 0:
        raise ValueError("Invalid reference limits")
    for key, value in config["ambient"].items():
        if value < 0 or (key == "saturation_counts" and value == 0):
            raise ValueError("Invalid ambient thresholds")
    b = config["comparators"]
    if any(b[k] < 3 or b[k] % 2 != 1 for k in ("ma_window", "sg_window")) or not 0 <= b["sg_polyorder"] < b["sg_window"]:
        raise ValueError("Invalid comparator window/order")
    return copy.deepcopy(config)


def load_config(path):
    with Path(path).open(encoding="utf-8") as stream:
        return validate_config(json.load(stream))
