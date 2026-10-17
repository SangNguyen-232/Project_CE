"""signal_processing.py
PIPELINE XU LY TIN HIEU QUANG PHO NIR GIAI DOAN 1 (TASK T7) - NANG CAP TOAN DIEN
Tich hop cam bien nhiet do TMP117 va cam bien anh sang moi truong TSL2591.

CHU Y KHOA HOC:
- Xu ly tren DU LIEU MO PHONG (SIMULATED DATA) - KHONG PHAI KET QUA DO THUC NGHIEM.
- Phân biệt rõ: Gia thiet, Tham so thu nghiem, Tham so calibration, Ket qua phan tich.
- Khong tu y ap dat he so bu nhiet chua qua kiem chung thuc nghiem.
- Khong gop phep do LED OFF (OPT101) va anh sang moi truong (TSL2591).
- Loc tin hieu CHI TRONG TUNG MAU VAT LY (sample_id), khong noi diem giua cac mau khac nhau.
"""

import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter
from scipy.ndimage import median_filter
from sklearn.model_selection import GroupKFold

# =============================================================================
# 1. NAP CAU HINH HIEU CHUAN VA THIET LAP THAM SO (CALIBRATION CONFIG)
# =============================================================================
CONFIG_PATH = 'calibration_config.json'
INPUT_PATH = 'data/raw_dataset.csv'
OUTPUT_CLEAN = 'output/clean_dataset.csv'
OUTPUT_REJECTED = 'output/rejected_log.csv'
OUTPUT_SUMMARY = 'output/sample_summary.csv'
OUTPUT_PLOT = 'output/overlay_before_after.png'
OUTPUT_DASHBOARD = 'output/pipeline_dashboard.png'

os.makedirs('output', exist_ok=True)

def load_calibration_config(path: str) -> dict:
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            cfg = json.load(f)
            print(f"[CONFIG] Da nap tep cau hinh: {path} (Phien ban: {cfg['calibration_metadata']['version']})")
            return cfg
    else:
        print(f"[CONFIG WARNING] Khong tim thay {path}, su dung cau hinh mac dinh du phong.")
        return {
            'tmp117_temperature': {
                't_ref_celsius': 25.0, 't_min_valid_celsius': 15.0, 't_max_valid_celsius': 40.0,
                't_gate_tolerance_celsius': 1.5, 'max_data_age_ms': 1000,
                'enable_temperature_compensation': False,
                'thermal_coefficients': {'alpha_850': 0.0020, 'alpha_940': 0.0025, 'alpha_1050': 0.0030}
            },
            'tsl2591_ambient_light': {
                'dark_baseline': {'ch0_full_counts_baseline': 12.0, 'ch1_ir_counts_baseline': 4.0, 'lux_baseline': 0.0025},
                'leakage_thresholds': {'ch0_leakage_warning_delta_counts': 25.0, 'ch0_leakage_reject_delta_counts': 80.0,
                                       'ch1_ir_leakage_warning_delta_counts': 15.0, 'ch1_ir_leakage_reject_delta_counts': 50.0,
                                       'lux_warning_threshold': 0.05, 'lux_reject_threshold': 0.20},
                'saturation_count_limit': 36863, 'max_data_age_ms': 1000
            },
            'opt101_ads1115_optical': {
                's_min_disconnect_cutoff_mv': 10.0, 's_max_saturation_cutoff_mv': 2400.0,
                'max_baseline_drift_mv': 3.0
            },
            'outlier_detection': {'tukey_k_factor': 1.5, 'min_channels_agreement': 2, 'mad_threshold': 3.0},
            'filter_settings': {'savitzky_golay': {'polyorder': 2, 'window_length': 5}}
        }

CONFIG = load_calibration_config(CONFIG_PATH)

# =============================================================================
# 2. HAM TIEN ICH TINH TOAN VA LOC DU LIEU
# =============================================================================
def hampel_filter_1d(x: np.ndarray, window_size: int = 3, n_sigmas: float = 3.0) -> np.ndarray:
    """
    Bo loc Hampel (Median + MAD) phat hien va got phang gai nhon (SPIKES) do phong tinh dien hoac nhieu ADC.
    """
    n = len(x)
    if n < window_size:
        return x.copy()
    y = x.copy()
    k = window_size // 2
    for i in range(n):
        i_min = max(0, i - k)
        i_max = min(n, i + k + 1)
        w = x[i_min:i_max]
        med = np.median(w)
        mad = np.median(np.abs(w - med))
        scale = 1.4826 * mad
        if scale > 1e-9 and np.abs(x[i] - med) > n_sigmas * scale:
            y[i] = med
    return y

def filter_within_sample(df: pd.DataFrame, col: str, method: str = 'sg', window_len: int = 5, poly: int = 2) -> np.ndarray:
    """
    Loc tin hieu CHI TRONG TUNG sample_id (theo thu tu thoi gian/repetition_id).
    Tuyet doi khong noi hoac loc xuyen qua ranh gioi giua cac mau khac nhau.
    Tich hop tang tien loc Hampel de got phang gai nhon SPIKES truoc khi qua Savitzky-Golay.
    """
    out = pd.Series(np.nan, index=df.index, dtype=float)
    for _, group in df.groupby('sample_id', sort=False):
        x = group[col].values
        n_pts = len(x)
        # Tien xu ly got gai nhon SPIKES bang Hampel filter
        x_clean = hampel_filter_1d(x, window_size=3, n_sigmas=3.0)
        
        if n_pts < window_len:
            # So luong diem qua it (n < window_len): giu nguyen de tranh bien dang bien
            y = x_clean.copy()
        elif method == 'sg' or method == 'hampel_sg':
            y = savgol_filter(x_clean, window_length=window_len, polyorder=poly)
        elif method == 'median':
            y = median_filter(x, size=window_len, mode='nearest')
        elif method == 'ma':
            y = pd.Series(x_clean).rolling(window=window_len, center=True, min_periods=1).mean().values
        elif method == 'hampel':
            y = x_clean.copy()
        else:
            y = x_clean.copy()
        out.loc[group.index] = y
    return out.values

# =============================================================================
# 3. PIPELINE XU LY CHINH
# =============================================================================
def run_pipeline():
    print(f"\n{'='*78}")
    print(f" PIPELINE QUANG PHO NIR GIAI DOAN 1 (TASK T7) - CHUAN KHOA HOC VA DO LUONG")
    print(f" [THONG BAO]: CHAY TREN DU LIEU MO PHONG (SIMULATED DATA) - KHONG PHAI THUC NGHIEM")
    print(f"{'='*78}")

    # -------------------------------------------------------------------------
    # BƯỚC 0: DOC DU LIEU THO
    # -------------------------------------------------------------------------
    raw = pd.read_csv(INPUT_PATH)
    n_raw = len(raw)
    print(f"\n[BUOC 0 - LOAD] Doc thanh cong {n_raw} ban ghi tu {INPUT_PATH}")
    print(f"       * So mau vat ly doc lap (sample_id): {raw['sample_id'].nunique()}")
    print(f"       * So phien do (Sessions)          : {raw['session_id'].nunique()}")

    # -------------------------------------------------------------------------
    # BƯỚC 1: DARK / LED-OFF MEASUREMENT (TRU NEN TOI PRE/POST XUNG LED)
    # -------------------------------------------------------------------------
    # He thong thuc hien do nen toi OPT101 ngay truoc (pre) va sau (post) xung LED.
    # S_dark_avg = (S_dark_pre + S_dark_post) / 2
    # S_dark_corr = S_on - S_dark_avg
    # Troi nen vi mo: Delta_drift = |S_dark_post - S_dark_pre|
    print(f"\n[BUOC 1 - DARK MEASUREMENT] Thuc hien hieu chinh nen toi OPT101:")
    for ch in ['850', '940', '1050']:
        raw[f'S{ch}_dark_avg'] = (raw[f'S{ch}_dark_pre'] + raw[f'S{ch}_dark_post']) / 2.0
        raw[f'S{ch}_dark_corr'] = raw[f'S{ch}_on'] - raw[f'S{ch}_dark_avg']
        raw[f'S{ch}_drift'] = np.abs(raw[f'S{ch}_dark_post'] - raw[f'S{ch}_dark_pre'])
    raw['OPT101_max_drift'] = raw[['S850_drift', 'S940_drift', 'S1050_drift']].max(axis=1)
    print(f"       * Da tinh S_dark_corr va theo doi troi nen |S_post - S_pre| cho 3 buoc song.")

    # -------------------------------------------------------------------------
    # BƯỚC 2: REPEATABILITY CHECK THEO SAMPLE_ID (TRUOC KHI LOC GATE)
    # -------------------------------------------------------------------------
    print(f"\n[BUOC 2 - REPEATABILITY PRE-GATE] Danh gia do lap lai theo tung buoc song:")
    init_stats = raw.groupby('sample_id').agg(
        n=('repetition_id', 'count'),
        cv850=('S850_dark_corr', lambda x: x.std(ddof=1) / x.mean() * 100.0 if x.mean() > 0 else np.nan),
        cv940=('S940_dark_corr', lambda x: x.std(ddof=1) / x.mean() * 100.0 if x.mean() > 0 else np.nan),
        cv1050=('S1050_dark_corr', lambda x: x.std(ddof=1) / x.mean() * 100.0 if x.mean() > 0 else np.nan)
    )
    for s_name, row in init_stats.iterrows():
        print(f"       * {s_name:12s}: N={int(row['n']):2d} | CV850={row['cv850']:5.2f}% | CV940={row['cv940']:5.2f}% | CV1050={row['cv1050']:5.2f}%")
    print("       [Luu y]: Cac nguong CV <= 1.0% hay <= 1.5% la muc tieu thu nghiem in-vitro, khong phai tieu chuan quoc te co dinh.")

    # Kiem tra truot xu huong (NHOM 2: Loi danh lua AI do Bot khi hoac Vet ban cuvette)
    opt_cfg = CONFIG['opt101_ads1115_optical']
    trend_threshold = opt_cfg.get('air_bubble_trend_threshold_pct', 2.0)
    print(f"\n[BUOC 2.1 - TREND CHECK] Kiem tra truot xu huong (Air Bubble / Dirt Trend, nguong > {trend_threshold}%):")
    for s_name, group in raw.groupby('sample_id', sort=False):
        if len(group) >= 6:
            v_start = group['S940_dark_corr'].iloc[:3].mean()
            v_end = group['S940_dark_corr'].iloc[-3:].mean()
            v_mean = group['S940_dark_corr'].mean()
            trend_pct = abs(v_end - v_start) / v_mean * 100.0 if v_mean > 0 else 0.0
            if trend_pct > trend_threshold:
                print(f"       [CANH BAO NHOM 2 - TREND] Mau {s_name}: Truot tin hieu = {trend_pct:.2f}% > {trend_threshold}% (nghi van bot khi di chuyen/vet ban cuvette)")

    # -------------------------------------------------------------------------
    # BƯỚC 3: PHYSICAL GATE (3 NHOM LOI HE THONG: OPT101, TMP117, TSL2591)
    # -------------------------------------------------------------------------
    tmp_cfg = CONFIG['tmp117_temperature']
    tsl_cfg = CONFIG['tsl2591_ambient_light']

    gate_statuses = []
    gate_categories = [] # PASS, WARNING, REJECT
    rejection_reasons = []

    for idx, row in raw.iterrows():
        fails = []
        warnings = []

        # 1. Kiem tra phan cung do quang OPT101 (NHOM 1: LOI PHA HUY TIN HIEU)
        # a. Dut day / tat den / quang lo bi che hoan toan (WEAK_SIGNAL)
        for ch in ['850', '940', '1050']:
            if row[f'S{ch}_dark_corr'] < opt_cfg['s_min_disconnect_cutoff_mv']:
                fails.append(f"NHOM 1 (WEAK_SIGNAL): S{ch}_corr qua thap (<{opt_cfg['s_min_disconnect_cutoff_mv']}mV, dut day/tat LED)")
            # b. Bao hoa dien ap theo Proposal Muc 3.9 (SATURATION < 2.0V, cutoff = 1900mV)
            if row[f'S{ch}_on'] > opt_cfg['s_max_saturation_cutoff_mv']:
                fails.append(f"NHOM 1 (SATURATION): S{ch}_on > {opt_cfg['s_max_saturation_cutoff_mv']}mV (bao hoa OPT101 theo Proposal)")
        # c. Troi nen OPT101 dot bien giua pre va post (AMBIENT_LEAK)
        if row['OPT101_max_drift'] > opt_cfg['max_baseline_drift_mv']:
            fails.append(f"NHOM 1 (AMBIENT_LEAK): Troi nen pre/post = {row['OPT101_max_drift']:.2f}mV > {opt_cfg['max_baseline_drift_mv']}mV")

        # 2. Kiem tra cam bien nhiet do TMP117
        if row['tmp117_status'] != 'OK':
            fails.append(f"NHOM 1 (HARD_FAULT): TMP117 loi ket noi ({row['tmp117_status']})")
        if row['tmp117_age_ms'] > tmp_cfg['max_data_age_ms']:
            fails.append(f"NHOM 1 (STALE_DATA): TMP117 du lieu cu (age={row['tmp117_age_ms']}ms > {tmp_cfg['max_data_age_ms']}ms)")
        if not (tmp_cfg['t_min_valid_celsius'] <= row['tmp117_temp_c'] <= tmp_cfg['t_max_valid_celsius']):
            fails.append(f"NHOM 1 (OUT_OF_RANGE): TMP117 nhiet do phi ly ({row['tmp117_temp_c']:.1f}°C)")
        elif abs(row['tmp117_temp_c'] - tmp_cfg['t_ref_celsius']) > tmp_cfg['t_gate_tolerance_celsius']:
            fails.append(f"NHOM 2 (TEMPERATURE_DRIFT): TMP117 lech chuan (|T - 25| = {abs(row['tmp117_temp_c'] - 25):.2f}°C > {tmp_cfg['t_gate_tolerance_celsius']}°C)")

        # 3. Kiem tra cam bien anh sang moi truong TSL2591
        if row['tsl2591_status'] != 'OK':
            fails.append(f"NHOM 1 (HARD_FAULT): TSL2591 loi trang thai ({row['tsl2591_status']})")
        if row['tsl2591_ch0_raw'] >= tsl_cfg['saturation_count_limit']:
            fails.append(f"NHOM 1 (SATURATION): TSL2591 kenh CH0 bao hoa counts ({row['tsl2591_ch0_raw']})")

        # So sanh voi baseline buong toi de phat hien ro ri anh sang phong (AMBIENT_LEAK)
        delta_ch0 = row['tsl2591_ch0_raw'] - tsl_cfg['dark_baseline']['ch0_full_counts_baseline']
        delta_ch1 = row['tsl2591_ch1_raw'] - tsl_cfg['dark_baseline']['ch1_ir_counts_baseline']

        if (delta_ch0 > tsl_cfg['leakage_thresholds']['ch0_leakage_reject_delta_counts'] or
            delta_ch1 > tsl_cfg['leakage_thresholds']['ch1_ir_leakage_reject_delta_counts'] or
            row['tsl2591_lux'] > tsl_cfg['leakage_thresholds']['lux_reject_threshold']):
            fails.append(f"NHOM 1 (AMBIENT_LEAK): TSL2591 ro ri anh sang phong (dCH0={delta_ch0}, dCH1={delta_ch1}, Lux={row['tsl2591_lux']})")
        elif (delta_ch0 > tsl_cfg['leakage_thresholds']['ch0_leakage_warning_delta_counts'] or
              delta_ch1 > tsl_cfg['leakage_thresholds']['ch1_ir_leakage_warning_delta_counts'] or
              row['tsl2591_lux'] > tsl_cfg['leakage_thresholds']['lux_warning_threshold']):
            warnings.append(f"NHOM 3 (LIGHT_NOISE): TSL2591 anh sang nen cao hon baseline (dCH0={delta_ch0}, Lux={row['tsl2591_lux']})")

        # Phan loai trang thai GATE
        if len(fails) > 0:
            gate_categories.append('REJECT')
            gate_statuses.append('FAIL')
            rejection_reasons.append('; '.join(fails))
        elif len(warnings) > 0:
            gate_categories.append('WARNING')
            gate_statuses.append('PASS_WITH_WARNING')
            rejection_reasons.append('; '.join(warnings))
        else:
            gate_categories.append('PASS')
            gate_statuses.append('PASS')
            rejection_reasons.append('CLEAN')

    raw['gate_status'] = gate_statuses
    raw['gate_category'] = gate_categories
    raw['gate_reasons'] = rejection_reasons

    gated_pass = raw[raw['gate_category'].isin(['PASS', 'WARNING'])].copy()
    gated_reject = raw[raw['gate_category'] == 'REJECT'].copy()

    print(f"\n[BUOC 3 - PHYSICAL GATE] Ket qua kiem tra bien:")
    print(f"       * PASS (Sach hoan toan)      : {len(raw[raw['gate_category'] == 'PASS'])}/{n_raw}")
    print(f"       * WARNING (Dat co kem canh bao): {len(raw[raw['gate_category'] == 'WARNING'])}/{n_raw}")
    print(f"       * REJECT (Loai boi GATE)      : {len(gated_reject)}/{n_raw}")
    for idx, r_row in gated_reject.iterrows():
        print(f"         [-] Mau {r_row['sample_id']} (rep {r_row['repetition_id']}): {r_row['gate_reasons']}")

    # -------------------------------------------------------------------------
    # BƯỚC 4: OUTLIER DETECTION (TUKEY IQR VS ROBUST MAD TRONG TUNG SAMPLE_ID)
    # -------------------------------------------------------------------------
    outlier_statuses = pd.Series('INLIER', index=gated_pass.index)
    k_tukey = CONFIG['outlier_detection']['tukey_k_factor'] # 1.5
    min_ch_agree = CONFIG['outlier_detection']['min_channels_agreement'] # 2

    # Tinh toan Tukey IQR va MAD theo tung sample_id doc lap
    flag_count_tukey15 = pd.Series(0, index=gated_pass.index)
    flag_count_tukey30 = pd.Series(0, index=gated_pass.index)
    flag_count_mad = pd.Series(0, index=gated_pass.index)

    for sid, group in gated_pass.groupby('sample_id'):
        if len(group) < 4:
            continue
        for ch in ['850', '940', '1050']:
            col = f'S{ch}_dark_corr'
            vals = group[col]
            # Tukey IQR k=1.5 va k=3.0
            q1, q3 = vals.quantile(0.25), vals.quantile(0.75)
            iqr_val = q3 - q1
            if iqr_val > 0:
                bad15 = group[(vals < q1 - 1.5 * iqr_val) | (vals > q3 + 1.5 * iqr_val)].index
                bad30 = group[(vals < q1 - 3.0 * iqr_val) | (vals > q3 + 3.0 * iqr_val)].index
                flag_count_tukey15.loc[bad15] += 1
                flag_count_tukey30.loc[bad30] += 1

            # Robust MAD (Median Absolute Deviation)
            med = vals.median()
            mad_val = np.median(np.abs(vals - med))
            if mad_val > 0:
                # 1.4826 de tuong duong do lech chuan phan phoi chuan
                z_mad = np.abs(vals - med) / (1.4826 * mad_val)
                bad_mad = group[z_mad > CONFIG['outlier_detection']['mad_threshold']].index
                flag_count_mad.loc[bad_mad] += 1

    # Ap dung luat: bi gan co o it nhat min_ch_agree (2/3) buoc song
    outliers_tukey15 = flag_count_tukey15[flag_count_tukey15 >= min_ch_agree].index
    outliers_tukey30 = flag_count_tukey30[flag_count_tukey30 >= min_ch_agree].index
    outliers_mad = flag_count_mad[flag_count_mad >= min_ch_agree].index

    print(f"\n[BUOC 4 - OUTLIER BENCHMARK] So sanh cac phuong phap tren tap mau nho (N=10/mau):")
    print(f"       * Tukey IQR (k=1.5, dong thuan >= 2 kenh): Phat hien {len(outliers_tukey15)} mau")
    print(f"       * Tukey IQR (k=3.0, ngoai lai cuc doan)   : Phat hien {len(outliers_tukey30)} mau")
    print(f"       * Robust MAD (nguong z_mad > 3.0)        : Phat hien {len(outliers_mad)} mau")

    for o_idx in outliers_tukey15:
        outlier_statuses.loc[o_idx] = f"OUTLIER: Tukey IQR (k=1.5, {flag_count_tukey15.loc[o_idx]}/3 kenh)"

    gated_pass['outlier_status'] = outlier_statuses
    inliers_df = gated_pass[gated_pass['outlier_status'] == 'INLIER'].copy()
    outliers_df = gated_pass[gated_pass['outlier_status'] != 'INLIER'].copy()

    for idx, o_row in outliers_df.iterrows():
        print(f"         [-] Ngoai lai bi loai: Mau {o_row['sample_id']} (rep {o_row['repetition_id']}) -> {o_row['outlier_status']}")

    # -------------------------------------------------------------------------
    # BƯỚC 5: TEMPERATURE COMPENSATION AUDIT & IMPLEMENTATION
    # -------------------------------------------------------------------------
    # Nguyen tac do luong: Khong tu tien bu nhiet khi chua co hieu chuan thuc nghiem.
    # Cho phep vo hieu hoa de danh gia tinh trung thuc. Luu ca tin hieu truoc va sau bu.
    enable_temp = tmp_cfg['enable_temperature_compensation']
    alpha_coeffs = tmp_cfg['thermal_coefficients']
    t_ref = tmp_cfg['t_ref_celsius']

    print(f"\n[BUOC 5 - TEMPERATURE COMPENSATION]:")
    print(f"       * Che do bu nhiet: {'BAT (ENABLED)' if enable_temp else 'TAT (DISABLED - MAC DINH DE TRANH SAI SO KHI CHUA CALIBRATION)'}")
    print(f"       * Tham so thu nghiem: alpha_850={alpha_coeffs['alpha_850']}, alpha_940={alpha_coeffs['alpha_940']}, alpha_1050={alpha_coeffs['alpha_1050']} ({alpha_coeffs['status']})")

    for ch in ['850', '940', '1050']:
        a = alpha_coeffs[f'alpha_{ch}']
        # Luu tin hieu da tru nen (chua bu nhiet)
        inliers_df[f'S{ch}_pre_comp'] = inliers_df[f'S{ch}_dark_corr']
        if enable_temp:
            # S_temp_comp = S_dark_corr / [1 + alpha * (T - T_ref)]
            inliers_df[f'S{ch}_temp_comp'] = inliers_df[f'S{ch}_dark_corr'] / (1.0 + a * (inliers_df['tmp117_temp_c'] - t_ref))
        else:
            inliers_df[f'S{ch}_temp_comp'] = inliers_df[f'S{ch}_dark_corr']

    # Kiem tra thuc te: Bu nhiet co lam giam bien thien (variance) khong?
    var_pre = inliers_df['S940_pre_comp'].var()
    var_post = inliers_df['S940_temp_comp'].var()
    print(f"       * Phuong sai S940 truoc bu nhiet: {var_pre:.4f}")
    print(f"       * Phuong sai S940 sau bu nhiet  : {var_post:.4f} (Bien thien {'giam' if var_post < var_pre else 'khong doi/tang'})")

    # -------------------------------------------------------------------------
    # BƯỚC 6: NOISE FILTERING BENCHMARK (LOC CHI TRONG TUNG SAMPLE_ID)
    # -------------------------------------------------------------------------
    # Sap xep du lieu theo thu tu thoi gian va repetition de loc chuan xac
    inliers_df = inliers_df.sort_values(['session_id', 'batch_id', 'concentration', 'sample_id', 'repetition_id']).reset_index(drop=True)

    # So sanh cac bo loc: Savitzky-Golay, Median, Moving Average
    sg_w = CONFIG['filter_settings']['savitzky_golay']['window_length']
    sg_p = CONFIG['filter_settings']['savitzky_golay']['polyorder']

    sig_raw = inliers_df['S940_temp_comp'].values
    sig_sg = filter_within_sample(inliers_df, 'S940_temp_comp', method='sg', window_len=sg_w, poly=sg_p)
    sig_med = filter_within_sample(inliers_df, 'S940_temp_comp', method='median', window_len=sg_w)
    sig_ma = filter_within_sample(inliers_df, 'S940_temp_comp', method='ma', window_len=sg_w)

    rmse_sg = np.sqrt(np.mean((sig_raw - sig_sg)**2))
    rmse_med = np.sqrt(np.mean((sig_raw - sig_med)**2))
    rmse_ma = np.sqrt(np.mean((sig_raw - sig_ma)**2))

    print(f"\n[BUOC 6 - NOISE FILTERING] So sanh cac bo loc (Loc rieng trong tung sample_id, khong noi mau):")
    print(f"       * Savitzky-Golay (w={sg_w}, p={sg_p}): RMSE do lech so voi goc = {rmse_sg:.3f} mV (Bao toan hinh dang tot nhat)")
    print(f"       * Median Filter (size={sg_w})       : RMSE do lech so voi goc = {rmse_med:.3f} mV")
    print(f"       * Moving Average (size={sg_w})      : RMSE do lech so voi goc = {rmse_ma:.3f} mV (Lam bet dinh)")
    print("       [Luu y hoc thuat]: Khong su dung SNR phan du giua tin hieu truoc/sau loc lam tieu chi chon loc,")
    print("                          vi bo loc khong lam gi ca se cho SNR vo cung nhung khong co tac dung khu nhieu.")

    # Ap dung Savitzky-Golay lam bo loc chinh thuc
    chosen_filter = 'Savitzky-Golay'
    for ch in ['850', '940', '1050']:
        inliers_df[f'S{ch}_filtered'] = filter_within_sample(inliers_df, f'S{ch}_temp_comp', method='sg', window_len=sg_w, poly=sg_p)
    inliers_df['filter_type'] = chosen_filter

    # -------------------------------------------------------------------------
    # BƯỚC 7: BEER-LAMBERT ABSORBANCE ANALYSIS & BASELINE DRIFT CHECK
    # -------------------------------------------------------------------------
    # Xac dinh I0 tu mau nuoc cat (conc = 0). Theo doi trôi I0 giua phien 1 va phien 2.
    water_clean = inliers_df[inliers_df['concentration'] == 0]
    if len(water_clean) == 0:
        raise ValueError("Khong tim thay mau nuoc cat trong tap clean de tinh I0!")

    i0_sess1 = {ch: inliers_df[(inliers_df['concentration'] == 0) & (inliers_df['session_id'] == 'SESS_01')][f'S{ch}_temp_comp'].mean() for ch in ['850', '940', '1050']}
    i0_sess2 = {ch: inliers_df[(inliers_df['concentration'] == 0) & (inliers_df['session_id'] == 'SESS_02')][f'S{ch}_temp_comp'].mean() for ch in ['850', '940', '1050']}
    i0_global = {ch: water_clean[f'S{ch}_temp_comp'].mean() for ch in ['850', '940', '1050']}

    print(f"\n[BUOC 7 - BEER-LAMBERT] Theo doi I0 qua nuoc cat theo phien do:")
    print(f"       * Phien 1 (SESS_01): S850={i0_sess1['850']:.2f}, S940={i0_sess1['940']:.2f}, S1050={i0_sess1['1050']:.2f} mV")
    print(f"       * Phien 2 (SESS_02): S850={i0_sess2['850']:.2f}, S940={i0_sess2['940']:.2f}, S1050={i0_sess2['1050']:.2f} mV")
    print(f"       * Troi I0 giua 2 phien: dS940 = {abs(i0_sess2['940'] - i0_sess1['940']):.2f} mV")

    # Tinh Absorbance: A = -log10(I / I0) = log10(I0 / I)
    # Xu ly an toan: Canh bao ro rang neu I <= 0 thay vi am tham ep so
    for ch in ['850', '940', '1050']:
        i_trans_raw = inliers_df[f'S{ch}_temp_comp']
        i_trans_flt = inliers_df[f'S{ch}_filtered']
        i0_ref = i0_global[ch]

        # Kiem tra gia tri phi vat ly
        invalid_mask = i_trans_raw <= 0
        if invalid_mask.any():
            print(f"       [CANH BAO]: Co {invalid_mask.sum()} gia tri I <= 0 o kenh {ch}nm!")

        inliers_df[f'A{ch}_raw'] = -np.log10(np.clip(i_trans_raw / i0_ref, 1e-4, 10.0))
        inliers_df[f'A{ch}'] = -np.log10(np.clip(i_trans_flt / i0_ref, 1e-4, 10.0))

    # Kiem tra do tuyen tinh Beer-Lambert R2
    c_vals = inliers_df['concentration'].values
    r2_results = {}
    for ch in ['850', '940', '1050']:
        r2_raw = np.corrcoef(c_vals, inliers_df[f'A{ch}_raw'].values)[0, 1]**2
        r2_flt = np.corrcoef(c_vals, inliers_df[f'A{ch}'].values)[0, 1]**2
        r2_results[ch] = {'raw': r2_raw, 'filtered': r2_flt}
        print(f"       * R2 Beer-Lambert kenh {ch}nm: Chua loc = {r2_raw:.4f} | Sau loc = {r2_flt:.4f}")

    # -------------------------------------------------------------------------
    # BƯỚC 8: LOD / LOQ EVALUATION THEO CHUAN IUPAC & CLSI EP17
    # -------------------------------------------------------------------------
    # Tinh sigma_blank tren mau nuoc cat CHUA LOC (de khong bi danh gia qua lac quan)
    water_clean_raw = inliers_df[inliers_df['concentration'] == 0]
    sigma_blank_940 = water_clean_raw['A940_raw'].std(ddof=1)
    slope_940, intercept_940 = np.polyfit(c_vals, inliers_df['A940_raw'].values, 1)

    lob_est = (1.645 * sigma_blank_940) / slope_940
    lod_est = (3.3 * sigma_blank_940) / slope_940
    loq_est = (10.0 * sigma_blank_940) / slope_940

    lod_dict = {
        'LoB': lob_est, 'LOD': lod_est, 'LOQ': loq_est,
        'sigma_blank': sigma_blank_940, 'slope': slope_940
    }

    print(f"\n[BUOC 8 - LOD/LOQ METROLOGY] Uoc tinh theo IUPAC / ICH Q2(R1) (Kenh 940 nm):")
    print(f"       * So phep do mau trang nuoc cat (c=0): N = {len(water_clean_raw)}")
    print(f"       * Do lech chuan mau trang (sigma_blank): {sigma_blank_940:.6f} AU")
    print(f"       * Do nhay quang pho S (slope)         : {slope_940:.6f} AU/(mg/dL)")
    print(f"       * LoB (Limit of Blank, 95% tin cay)   : {lob_est:6.2f} mg/dL")
    print(f"       * LOD (est) (Limit of Detection)      : {lod_est:6.2f} mg/dL")
    print(f"       * LOQ (est) (Limit of Quantitation)   : {loq_est:6.2f} mg/dL")
    print("       [CANH BAO DO LUONG]:")
    print("       - Day la ESTIMATED LOD/LOQ tren du lieu mo phong.")
    print("       - Phep do lap tren cung mot cuvette khong hoan toan doc lap (thieu bien thien thao lap cuvette).")
    print("       - Khong ket luan he thong do duoc glucose trong dai sinh ly nguoi chi dua tren du lieu mo phong.")

    # -------------------------------------------------------------------------
    # BƯỚC 9: FEATURE ENGINEERING (TY SO QUANG PHO VA NDI AN TOAN)
    # -------------------------------------------------------------------------
    eps = 1e-6 # Chống chia cho 0
    inliers_df['ratio_850_940'] = inliers_df['S850_filtered'] / (inliers_df['S940_filtered'] + eps)
    inliers_df['ratio_940_1050'] = inliers_df['S940_filtered'] / (inliers_df['S1050_filtered'] + eps)
    inliers_df['ratio_850_1050'] = inliers_df['S850_filtered'] / (inliers_df['S1050_filtered'] + eps)
    inliers_df['NDI_850_940'] = (inliers_df['S850_filtered'] - inliers_df['S940_filtered']) / (inliers_df['S850_filtered'] + inliers_df['S940_filtered'] + eps)

    # Co danh gia chat luong tong hop
    inliers_df['quality_flag'] = np.where(inliers_df['gate_category'] == 'WARNING', 'QUALIFIED_WITH_WARNING', 'HIGH_QUALITY')

    # -------------------------------------------------------------------------
    # BƯỚC 10: XUAT DATASET CHUAN VA KIEM SOAT DATA LEAKAGE (GROUPKFOLD)
    # -------------------------------------------------------------------------
    print(f"\n[BUOC 10 - DATA LEAKAGE PREVENTION & EXPORT]:")
    gkf = GroupKFold(n_splits=4)
    groups = inliers_df['sample_id'].values
    for fold, (tr_idx, te_idx) in enumerate(gkf.split(inliers_df, groups=groups)):
        tr_s = set(inliers_df.iloc[tr_idx]['sample_id'])
        te_s = set(inliers_df.iloc[te_idx]['sample_id'])
        assert len(tr_s.intersection(te_s)) == 0, "DATA LEAKAGE PHAT HIEN!"
        if fold == 0:
            print(f"       * Kiem chung GroupKFold Fold 0: Train samples={len(tr_s)} | Test samples={len(te_s)} (Giao diem = RONG)")

    # 1. Xuat sample_summary.csv
    sample_summary = inliers_df.groupby(['session_id', 'batch_id', 'sample_id', 'concentration']).agg(
        n_clean=('repetition_id', 'count'),
        A850_mean=('A850', 'mean'), A850_std=('A850', 'std'),
        A940_mean=('A940', 'mean'), A940_std=('A940', 'std'),
        A1050_mean=('A1050', 'mean'), A1050_std=('A1050', 'std'),
        S940_CV_percent=('S940_filtered', lambda x: x.std(ddof=1) / x.mean() * 100.0 if x.mean() > 0 else 0.0),
        tmp117_temp_mean=('tmp117_temp_c', 'mean'),
        tsl2591_ch0_mean=('tsl2591_ch0_raw', 'mean'),
        tsl2591_lux_mean=('tsl2591_lux', 'mean')
    ).reset_index()
    sample_summary.to_csv(OUTPUT_SUMMARY, index=False)
    print(f"       * Xuat tong hop thong ke: {OUTPUT_SUMMARY}")

    # 2. Xuat clean_dataset.csv
    final_cols = [
        'session_id', 'batch_id', 'sample_id', 'concentration', 'repetition_id', 'timestamp',
        'S850_on', 'S940_on', 'S1050_on',
        'S850_dark_pre', 'S940_dark_pre', 'S1050_dark_pre',
        'S850_dark_post', 'S940_dark_post', 'S1050_dark_post',
        'tmp117_temp_c', 'tmp117_status', 'tmp117_age_ms',
        'tsl2591_ch0_raw', 'tsl2591_ch1_raw', 'tsl2591_lux', 'tsl2591_status',
        'gate_status', 'gate_category', 'outlier_status', 'filter_type', 'quality_flag',
        'S850_dark_corr', 'S940_dark_corr', 'S1050_dark_corr',
        'S850_temp_comp', 'S940_temp_comp', 'S1050_temp_comp',
        'S850_filtered', 'S940_filtered', 'S1050_filtered',
        'A850_raw', 'A940_raw', 'A1050_raw',
        'A850', 'A940', 'A1050',
        'ratio_850_940', 'ratio_940_1050', 'ratio_850_1050', 'NDI_850_940'
    ]
    clean_export = inliers_df[[c for c in final_cols if c in inliers_df.columns]].copy()
    clean_export.to_csv(OUTPUT_CLEAN, index=False)
    print(f"       * Xuat dataset sach: {OUTPUT_CLEAN} ({len(clean_export)} dong)")

    # 3. Xuat rejected_log.csv
    # Ket hop cac mau bi REJECT boi GATE va bi OUTLIER boi Tukey
    gated_reject['outlier_status'] = 'N/A (Loai tai Physical GATE)'
    gated_reject['filter_type'] = 'N/A'
    gated_reject['quality_flag'] = 'REJECTED_AT_GATE'

    outliers_df['quality_flag'] = 'REJECTED_AS_OUTLIER'
    outliers_df['filter_type'] = 'N/A'

    rejected_all = pd.concat([gated_reject, outliers_df], ignore_index=True)
    reject_export_cols = [
        'session_id', 'batch_id', 'sample_id', 'concentration', 'repetition_id', 'timestamp',
        'S850_on', 'S940_on', 'S1050_on', 'tmp117_temp_c', 'tmp117_status',
        'tsl2591_ch0_raw', 'tsl2591_ch1_raw', 'tsl2591_lux', 'tsl2591_status',
        'gate_category', 'gate_status', 'gate_reasons', 'outlier_status', 'quality_flag'
    ]
    rejected_export = rejected_all[[c for c in reject_export_cols if c in rejected_all.columns]].copy()
    rejected_export.to_csv(OUTPUT_REJECTED, index=False)
    print(f"       * Xuat nhat ky loai bo: {OUTPUT_REJECTED} ({len(rejected_export)} dong bi loai)")

    # -------------------------------------------------------------------------
    # BƯỚC 11: VE BIEU DO DASHBOARD VA OVERLAY CO DIEN
    # -------------------------------------------------------------------------
    generate_visualizations(raw, inliers_df, rejected_export, sample_summary, r2_results, lod_dict)

    print(f"\n{'='*78}")
    print(f" HOAN TAT PIPELINE TASK T7!")
    print(f" * Tong mau thô ban dau    : {n_raw}")
    print(f" * Mau bi loai boi GATE    : {len(gated_reject)}")
    print(f" * Mau bi loai boi Outlier : {len(outliers_df)}")
    print(f" * Mau giu lai dat chuan   : {len(clean_export)} ({len(clean_export)/n_raw*100:.1f}%)")
    print(f"{'='*78}\n")

# =============================================================================
# 4. HAM VE DO THI & DASHBOARD TONG HOP
# =============================================================================
def generate_visualizations(raw_df, clean_df, rejected_df, summary_df, r2_dict, lod_dict):
    plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')

    # -------------------------------------------------------------------------
    # HINH 1: OVERLAY BEFORE - AFTER (KHONG NOI DIEM GIUA CAC MAU KHAC NHAU)
    # -------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11, 5.5), dpi=180)
    samples = clean_df['sample_id'].unique()

    curr_idx = 0
    x_ticks = []
    x_tick_labels = []

    for s_name in samples:
        sub = clean_df[clean_df['sample_id'] == s_name]
        n_pts = len(sub)
        idx_range = np.arange(curr_idx, curr_idx + n_pts)

        # Ve tin hieu truoc va sau loc trong tung mau (khong noi sang mau tiep theo)
        lbl_raw = 'Sau tru nen (Truoc loc)' if s_name == samples[0] else ''
        lbl_flt = 'Sau loc Savitzky-Golay' if s_name == samples[0] else ''

        ax.plot(idx_range, sub['S940_temp_comp'].values, 'o--', color='#dc3545', alpha=0.55, markersize=4.5, label=lbl_raw)
        ax.plot(idx_range, sub['S940_filtered'].values, 's-', color='#0d6efd', linewidth=1.8, markersize=4.5, label=lbl_flt)

        # Duong phan chia ranh gioi mau
        if s_name != samples[-1]:
            ax.axvline(x=curr_idx + n_pts - 0.5, color='#adb5bd', linestyle=':', alpha=0.7)

        x_ticks.append(curr_idx + n_pts / 2.0 - 0.5)
        x_tick_labels.append(f"{s_name}\n({sub['concentration'].iloc[0]} mg/dL)")

        curr_idx += n_pts

    ax.set_xticks(x_ticks)
    ax.set_xticklabels(x_tick_labels, fontsize=8)
    ax.set_ylabel('Cuong do tin hieu quang S940 (mV)', fontsize=10, fontweight='bold')
    ax.set_xlabel('Cac mau vat ly doc lap (Chi noi diem trong noi bo cung 1 mau)', fontsize=10, fontweight='bold')
    ax.set_title('SO SANH TIN HIEU TRUOC VA SAU LOC SAVITZKY-GOLAY THEO RANG BUOC TUNG MAU\n[DỮ LIỆU MÔ PHỎNG – KHÔNG PHẢI KẾT QUẢ THỰC NGHIỆM]',
                 fontsize=11, fontweight='bold', color='#212529')
    ax.legend(loc='lower left', frameon=True)
    plt.tight_layout()
    plt.savefig(OUTPUT_PLOT, dpi=180)
    plt.close()

    # -------------------------------------------------------------------------
    # HINH 2: DASHBOARD TONG HOP 4-IN-1 KEM GIAM SAT TMP117 VA TSL2591
    # -------------------------------------------------------------------------
    fig, axs = plt.subplots(2, 2, figsize=(15.5, 11), dpi=180)
    fig.suptitle('DASHBOARD KIEM SOAT CHAT LUONG TIN HIEU NIR GIAI DOAN 1 (TASK T7)\n[DỮ LIỆU MÔ PHỎNG – KHÔNG PHẢI KẾT QUẢ THỰC NGHIỆM]',
                 fontsize=13, fontweight='bold', y=0.98, color='#1e293b')

    # Panel 1: Tin hieu quang theo mau kem nhiet do TMP117
    ax1 = axs[0, 0]
    ax1_temp = ax1.twinx() # Truc phu bieu dien nhiet do TMP117

    c_idx = 0
    for s_name in samples:
        sub = clean_df[clean_df['sample_id'] == s_name]
        n_p = len(sub)
        idxs = np.arange(c_idx, c_idx + n_p)
        ax1.plot(idxs, sub['S940_filtered'].values, 's-', color='#0d6efd', markersize=3.5, linewidth=1.5,
                 label='S940 Sau loc' if s_name == samples[0] else '')
        ax1_temp.plot(idxs, sub['tmp117_temp_c'].values, '^--', color='#e67e22', alpha=0.7, markersize=3.5,
                      label='TMP117 (°C)' if s_name == samples[0] else '')
        if s_name != samples[-1]:
            ax1.axvline(x=c_idx + n_p - 0.5, color='#dee2e6', linestyle=':')
        c_idx += n_p

    ax1.set_title('1. Tin hieu S940 loc kem Giam sat Nhiet do TMP117', fontsize=10.5, fontweight='bold')
    ax1.set_xlabel('Thu tu phep do sach', fontsize=9)
    ax1.set_ylabel('Cuong do quang S940 (mV)', fontsize=9, color='#0d6efd')
    ax1_temp.set_ylabel('Nhiet do TMP117 (°C)', fontsize=9, color='#e67e22')
    ax1_temp.grid(False) # Tat grid truc phu de khong roi

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1_temp.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='lower left', fontsize=8, frameon=True)

    # Panel 2: Quan he Do hap thu - Nong do theo Beer-Lambert & LOD/LOQ
    ax2 = axs[0, 1]
    concs_unique = sorted(clean_df['concentration'].unique())
    colors = {'850': '#198754', '940': '#0d6efd', '1050': '#fd7e14'}
    markers = {'850': '^', '940': 'o', '1050': 's'}

    for ch in ['850', '940', '1050']:
        means = [clean_df[clean_df['concentration'] == c][f'A{ch}'].mean() for c in concs_unique]
        stds = [clean_df[clean_df['concentration'] == c][f'A{ch}'].std() for c in concs_unique]
        ax2.errorbar(concs_unique, means, yerr=stds, fmt=f"{markers[ch]}-", color=colors[ch],
                     capsize=4, label=f"{ch} nm (R²={r2_dict[ch]['filtered']:.3f})", linewidth=1.6, markersize=5.5)

    # Duong gióng ngưỡng LOD và LOQ
    ax2.axvline(x=lod_dict['LOD'], color='#dc3545', linestyle='--', linewidth=1.3,
                label=f"LOD(est) = {lod_dict['LOD']:.1f} mg/dL")
    ax2.axvline(x=lod_dict['LOQ'], color='#ffc107', linestyle='-.', linewidth=1.3,
                label=f"LOQ(est) = {lod_dict['LOQ']:.1f} mg/dL")

    ax2.set_title('2. Quan he Beer-Lambert: Do hap thu A vs Nong do & Nguong LOD/LOQ', fontsize=10.5, fontweight='bold')
    ax2.set_xlabel('Nong do Glucose pha chuan (mg/dL)', fontsize=9)
    ax2.set_ylabel('Do hap thu quang hoc A (AU)', fontsize=9)
    ax2.legend(loc='upper left', fontsize=8, frameon=True)

    # Panel 3: Phan bo tin hieu va Ngoai lai (Tukey IQR Boxplot)
    ax3 = axs[1, 0]
    box_data = [raw_df[raw_df['concentration'] == c]['S940_on'].values for c in concs_unique if c > 0]
    tick_lbls = [f"{c} mg/dL" for c in concs_unique if c > 0]
    bp = ax3.boxplot(box_data, patch_artist=True, tick_labels=tick_lbls, widths=0.45)
    for b in bp['boxes']:
        b.set(facecolor='#e9ecef', color='#495057')

    # Danh dau cac diem ngoai lai bi loai
    outliers_data = rejected_df[rejected_df['outlier_status'].str.contains('OUTLIER', na=False)]
    for idx, r in outliers_data.iterrows():
        c_val = r['concentration']
        if c_val in concs_unique and c_val > 0:
            x_pos = [c for c in concs_unique if c > 0].index(c_val) + 1
            first_lbl = 'Ngoai lai bi Tukey IQR loai' if idx == outliers_data.index[0] else ''
            ax3.plot(x_pos, r['S940_on'], 'rx', markersize=11, markeredgewidth=2.2, label=first_lbl)

    ax3.set_title('3. Phan bo Tin hieu va Nhan dien Ngoai lai (Tukey IQR)', fontsize=10.5, fontweight='bold')
    ax3.set_xlabel('Nhom nong do Glucose', fontsize=9)
    ax3.set_ylabel('Cuong do tho S940_on (mV)', fontsize=9)
    ax3.legend(loc='lower left', fontsize=8, frameon=True)

    # Panel 4: Pheu sang loc QC Funnel & Giam sat TSL2591
    ax4 = axs[1, 1]
    n_total = len(raw_df)
    n_gate_pass = len(raw_df[raw_df['gate_category'].isin(['PASS', 'WARNING'])])
    n_clean = len(clean_df)

    stages = ['Ban dau (Raw)', 'Qua Physical GATE', 'Tap sach (Clean)']
    counts = [n_total, n_gate_pass, n_clean]
    colors_bar = ['#6c757d', '#0dcaf0', '#198754']
    bars = ax4.barh(stages[::-1], counts[::-1], color=colors_bar, height=0.45)

    for b in bars:
        w = b.get_width()
        pct = (w / n_total) * 100
        ax4.text(w + 1.2, b.get_y() + b.get_height() / 2, f"{int(w)} mau ({pct:.1f}%)",
                 va='center', ha='left', fontweight='bold', fontsize=8.5)

    ax4.set_xlim(0, n_total * 1.4)
    ax4.set_title('4. Pheu Kiem soat Chat luong (QC Funnel) & TSL2591 / TMP117', fontsize=10.5, fontweight='bold')
    ax4.set_xlabel('So luong phep do', fontsize=9)

    # Hop thong tin tich hop TSL2591 & TMP117
    info_str = (
        "TONG HOP KIEM SOAT CAM BIEN (QC METROLOGY):\n"
        f" * TSL2591: Giam sat ro ri quang doc lap (baseline={CONFIG['tsl2591_ambient_light']['dark_baseline']['lux_baseline']} lx)\n"
        f" * TMP117 : Do lech T={CONFIG['tmp117_temperature']['t_gate_tolerance_celsius']}°C | Bu nhiet: {'BAT' if CONFIG['tmp117_temperature']['enable_temperature_compensation'] else 'TAT (Tranh sai so calibration)'}\n"
        f" * OPT101 : Bao hoa nguon 3.3V tai {CONFIG['opt101_ads1115_optical']['s_max_saturation_cutoff_mv']} mV\n"
        f" * Loc SG  : Loc noi bo tung sample_id, khong noi xuyen mau\n"
        f" * Uoc tinh: LOD={lod_dict['LOD']:.1f} mg/dL | LOQ={lod_dict['LOQ']:.1f} mg/dL (IUPAC / CLSI)\n"
        " * Ghi chu : DU LIEU MO PHONG - CHUA THAM DINH LAM SANG"
    )
    ax4.text(0.04, 0.06, info_str, transform=ax4.transAxes, fontsize=8,
             bbox=dict(boxstyle='round,pad=0.5', facecolor='#f8f9fa', edgecolor='#ced4da'),
             verticalalignment='bottom')

    plt.tight_layout(rect=[0, 0.02, 1, 0.96])
    plt.savefig(OUTPUT_DASHBOARD, dpi=180)
    plt.close()

if __name__ == '__main__':
    run_pipeline()