"""generate_fake_data.py
CHUONG TRINH MO PHONG DU LIEU QUANG PHO NIR GIAI DOAN 1 (IN-VITRO)
Tich hop day du cam bien TMP117 va TSL2591 cung bo do quang OPT101 + ADS1115.

CHU Y KHOA HOC:
- Day la DU LIEU MO PHONG (SIMULATED DATA), KHONG PHAI KET QUA DO THUC NGHIEM.
- Co che sinh nhieu, truyen qua Beer-Lambert va cac tinh huong loi duoc khai bao minh bach.
- Random seed duoc co dinh (seed=42) de bao dam kha nang tai lap 100%.
"""

import numpy as np
import pandas as pd
import json
import os

def generate_nir_dataset(seed: int = 42, output_path: str = 'data/raw_dataset.csv') -> pd.DataFrame:
    np.random.seed(seed)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # He so hap thu Beer-Lambert gia dinh (epsilon * l) tai 3 buoc song (AU / (mg/dL))
    # Kenh 940 nm dac trung cho peak C-H cua glucose, 850 nm tham chieu, 1050 nm ket hop O-H nuoc
    abs_coeff = {'850': 0.00025, '940': 0.00045, '1050': 0.00030}

    # Cuong do truyen qua tieu chuan I0 (qua nuoc cat khong hap thu boi glucose) tai 25°C
    i0_nominal = {'850': 95.0, '940': 100.0, '1050': 105.0}  # mV (sau khi tru nen)

    # Thong so nen toi OPT101 (dong toi + dien ap offset op-amp)
    dark_mean_nominal = {'850': 2.05, '940': 2.15, '1050': 2.08}  # mV

    # Thong so TSL2591 trong buong toi kin (Closed Dark Box baseline)
    tsl_ch0_dark = 12.0   # counts (Gain 25X, 100ms)
    tsl_ch1_dark = 4.0    # counts (IR channel)
    tsl_lux_dark = 0.0025 # Lux

    rows = []

    # =========================================================================
    # PHAN 1: SINH DU LIEU CHUAN QUA CAC PHIEN VA ME PHA (SESSIONS & BATCHES)
    # =========================================================================
    # Thiet ke 2 phien do doc lap (SESS_01, SESS_02) voi cac me pha A va B
    sessions = [
        {'session_id': 'SESS_01', 'date': '2026-10-10T09', 'batch_id': 'BATCH_A', 'temp_base': 24.8},
        {'session_id': 'SESS_02', 'date': '2026-10-10T14', 'batch_id': 'BATCH_B', 'temp_base': 25.3}
    ]

    concentrations = [0, 50, 100, 150] # mg/dL

    for sess in sessions:
        s_id = sess['session_id']
        b_id = sess['batch_id']
        t_base = sess['temp_base']
        date_prefix = sess['date']

        for conc in concentrations:
            if conc == 0:
                sample_name = f"WATER_{b_id[-1]}"
            else:
                sample_name = f"GLUC_{conc}_{b_id[-1]}"

            # Moi mau vat ly do lap 10 lan (repetition 1..10)
            for rep in range(1, 11):
                # 1. Mo phong nhiet do TMP117
                # Dao dong nhiet nho quanh nhiet do nen cua phien do
                t_noise = np.random.normal(0.0, 0.08)
                t_val = round(t_base + t_noise, 4)
                tmp_status = 'OK'
                tmp_age = int(np.random.uniform(50, 250)) # ms

                # Anh huong nhiet do len cuong do quang (gia dinh he so troi nhiet)
                # alpha ~ +0.25%/°C
                t_factor = 1.0 + 0.0025 * (t_val - 25.0)

                # 2. Mo phong cam bien anh sang TSL2591 (buong toi binh thuong)
                ch0_val = max(0, int(tsl_ch0_dark + np.random.normal(0, 1.2)))
                ch1_val = max(0, int(tsl_ch1_dark + np.random.normal(0, 0.8)))
                lux_val = round(max(0.0001, tsl_lux_dark + np.random.normal(0, 0.0005)), 4)
                tsl_status = 'OK'
                tsl_gain = '25X_MED'
                tsl_itime = 100 # ms

                # 3. Mo phong nen toi OPT101: Do truoc (PRE) va sau (POST) xung LED
                # Trôi nền vi mô giữa pre và post (< 0.2 mV)
                dark_pre = {}
                dark_post = {}
                for ch in ['850', '940', '1050']:
                    base_d = dark_mean_nominal[ch] + 0.02 * (t_val - 25.0) # dong toi tang theo T
                    d_pre = base_d + np.random.normal(0.0, 0.04)
                    drift_micro = np.random.normal(0.0, 0.03)
                    d_post = d_pre + drift_micro
                    dark_pre[ch] = round(d_pre, 3)
                    dark_post[ch] = round(d_post, 3)

                # 4. Mo phong cuong do truyen qua Beer-Lambert:
                # I = I0 * 10^(-A) voi A = epsilon * conc * l
                s_on = {}
                for ch in ['850', '940', '1050']:
                    a_true = abs_coeff[ch] * conc
                    i_trans = i0_nominal[ch] * (10.0 ** (-a_true)) * t_factor
                    # Nhiễu photon & nhiễu quang điện ngẫu nhiên
                    i_meas = i_trans + np.random.normal(0.0, 0.45)
                    # Tin hieu ON tong hop = Tin hieu quang truyen qua + nen toi trung binh
                    dark_avg = (dark_pre[ch] + dark_post[ch]) / 2.0
                    s_on[ch] = round(i_meas + dark_avg, 3)

                rows.append({
                    'session_id': s_id,
                    'batch_id': b_id,
                    'sample_id': sample_name,
                    'concentration': conc,
                    'repetition_id': rep,
                    'timestamp': f"{date_prefix}:{rep:02d}:00",
                    # Kenh quang LED ON
                    'S850_on': s_on['850'],
                    'S940_on': s_on['940'],
                    'S1050_on': s_on['1050'],
                    # Kenh quang LED OFF (Truoc va sau xung LED)
                    'S850_dark_pre': dark_pre['850'],
                    'S940_dark_pre': dark_pre['940'],
                    'S1050_dark_pre': dark_pre['1050'],
                    'S850_dark_post': dark_post['850'],
                    'S940_dark_post': dark_post['940'],
                    'S1050_dark_post': dark_post['1050'],
                    # Cam bien nhiet do TMP117
                    'tmp117_temp_c': t_val,
                    'tmp117_status': tmp_status,
                    'tmp117_age_ms': tmp_age,
                    # Cam bien anh sang moi truong TSL2591
                    'tsl2591_ch0_raw': ch0_val,
                    'tsl2591_ch1_raw': ch1_val,
                    'tsl2591_lux': lux_val,
                    'tsl2591_gain': tsl_gain,
                    'tsl2591_integration_ms': tsl_itime,
                    'tsl2591_status': tsl_status
                })

    # =========================================================================
    # PHAN 2: CHEN 10 TINH HUONG LOI DE THU NGHIEM PHYSICAL GATE & OUTLIER
    # =========================================================================
    # Loi 1: LED 940 bi dut day / tat dot ngot (tin hieu sut sat muc dark)
    rows.append({
        'session_id': 'SESS_01', 'batch_id': 'BATCH_A', 'sample_id': 'GLUC_100_A',
        'concentration': 100, 'repetition_id': 91, 'timestamp': '2026-10-10T09:45:00',
        'S850_on': 90.5, 'S940_on': 2.3, 'S1050_on': 98.2,
        'S850_dark_pre': 2.05, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.08,
        'S850_dark_post': 2.06, 'S940_dark_post': 2.16, 'S1050_dark_post': 2.09,
        'tmp117_temp_c': 24.85, 'tmp117_status': 'OK', 'tmp117_age_ms': 120,
        'tsl2591_ch0_raw': 12, 'tsl2591_ch1_raw': 4, 'tsl2591_lux': 0.0025,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    # Loi 2: OPT101 bi bao hoa dien ap (> 2400 mV tren nguon 3.3V)
    rows.append({
        'session_id': 'SESS_01', 'batch_id': 'BATCH_A', 'sample_id': 'WATER_A',
        'concentration': 0, 'repetition_id': 92, 'timestamp': '2026-10-10T09:46:00',
        'S850_on': 2480.0, 'S940_on': 102.1, 'S1050_on': 107.0,
        'S850_dark_pre': 2.05, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.08,
        'S850_dark_post': 2.06, 'S940_dark_post': 2.16, 'S1050_dark_post': 2.09,
        'tmp117_temp_c': 24.82, 'tmp117_status': 'OK', 'tmp117_age_ms': 110,
        'tsl2591_ch0_raw': 13, 'tsl2591_ch1_raw': 4, 'tsl2591_lux': 0.0026,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    # Loi 3: Ho nap hop che sang (TSL2591 phat hien anh sang phong ro ri vao manh)
    rows.append({
        'session_id': 'SESS_01', 'batch_id': 'BATCH_A', 'sample_id': 'GLUC_50_A',
        'concentration': 50, 'repetition_id': 93, 'timestamp': '2026-10-10T09:47:00',
        'S850_on': 92.5, 'S940_on': 96.0, 'S1050_on': 101.5,
        'S850_dark_pre': 2.10, 'S940_dark_pre': 2.20, 'S1050_dark_pre': 2.12,
        'S850_dark_post': 2.11, 'S940_dark_post': 2.21, 'S1050_dark_post': 2.13,
        'tmp117_temp_c': 24.88, 'tmp117_status': 'OK', 'tmp117_age_ms': 95,
        'tsl2591_ch0_raw': 420, 'tsl2591_ch1_raw': 165, 'tsl2591_lux': 0.850, # Ro sang nang!
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    # Loi 4: TSL2591 bi bao hoa do chieu den pin truc tiep vao hop
    rows.append({
        'session_id': 'SESS_01', 'batch_id': 'BATCH_A', 'sample_id': 'GLUC_150_A',
        'concentration': 150, 'repetition_id': 94, 'timestamp': '2026-10-10T09:48:00',
        'S850_on': 88.0, 'S940_on': 87.5, 'S1050_on': 95.0,
        'S850_dark_pre': 2.05, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.08,
        'S850_dark_post': 2.06, 'S940_dark_post': 2.16, 'S1050_dark_post': 2.09,
        'tmp117_temp_c': 24.81, 'tmp117_status': 'OK', 'tmp117_age_ms': 130,
        'tsl2591_ch0_raw': 36863, 'tsl2591_ch1_raw': 18000, 'tsl2591_lux': 95.0,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'SATURATED'
    })

    # Loi 5: TSL2591 bi loi truyen I2C / mat ket noi
    rows.append({
        'session_id': 'SESS_02', 'batch_id': 'BATCH_B', 'sample_id': 'WATER_B',
        'concentration': 0, 'repetition_id': 95, 'timestamp': '2026-10-10T14:45:00',
        'S850_on': 96.0, 'S940_on': 101.2, 'S1050_on': 106.1,
        'S850_dark_pre': 2.05, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.08,
        'S850_dark_post': 2.06, 'S940_dark_post': 2.16, 'S1050_dark_post': 2.09,
        'tmp117_temp_c': 25.25, 'tmp117_status': 'OK', 'tmp117_age_ms': 80,
        'tsl2591_ch0_raw': -1, 'tsl2591_ch1_raw': -1, 'tsl2591_lux': -1.0,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'I2C_ERR'
    })

    # Loi 6: TMP117 bi loi ket noi I2C
    rows.append({
        'session_id': 'SESS_02', 'batch_id': 'BATCH_B', 'sample_id': 'GLUC_50_B',
        'concentration': 50, 'repetition_id': 96, 'timestamp': '2026-10-10T14:46:00',
        'S850_on': 92.8, 'S940_on': 96.5, 'S1050_on': 102.0,
        'S850_dark_pre': 2.05, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.08,
        'S850_dark_post': 2.06, 'S940_dark_post': 2.16, 'S1050_dark_post': 2.09,
        'tmp117_temp_c': -999.0, 'tmp117_status': 'I2C_ERR', 'tmp117_age_ms': 4500,
        'tsl2591_ch0_raw': 12, 'tsl2591_ch1_raw': 4, 'tsl2591_lux': 0.0025,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    # Loi 7: Nhiet do buong do lech ngoai dung sai cho phep (T = 31.8°C > 25 ± 1.5°C)
    rows.append({
        'session_id': 'SESS_02', 'batch_id': 'BATCH_B', 'sample_id': 'GLUC_100_B',
        'concentration': 100, 'repetition_id': 97, 'timestamp': '2026-10-10T14:47:00',
        'S850_on': 91.0, 'S940_on': 92.0, 'S1050_on': 98.0,
        'S850_dark_pre': 2.45, 'S940_dark_pre': 2.55, 'S1050_dark_pre': 2.48,
        'S850_dark_post': 2.46, 'S940_dark_post': 2.56, 'S1050_dark_post': 2.49,
        'tmp117_temp_c': 31.85, 'tmp117_status': 'OK', 'tmp117_age_ms': 75,
        'tsl2591_ch0_raw': 13, 'tsl2591_ch1_raw': 4, 'tsl2591_lux': 0.0026,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    # Loi 8: Troi nen OPT101 dot bien giua pre va post (> 3.0 mV)
    rows.append({
        'session_id': 'SESS_02', 'batch_id': 'BATCH_B', 'sample_id': 'GLUC_150_B',
        'concentration': 150, 'repetition_id': 98, 'timestamp': '2026-10-10T14:48:00',
        'S850_on': 88.5, 'S940_on': 87.0, 'S1050_on': 94.2,
        'S850_dark_pre': 2.10, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.10,
        'S850_dark_post': 6.20, 'S940_dark_post': 6.35, 'S1050_dark_post': 6.18, # Troi > 4 mV
        'tmp117_temp_c': 25.32, 'tmp117_status': 'OK', 'tmp117_age_ms': 120,
        'tsl2591_ch0_raw': 12, 'tsl2591_ch1_raw': 4, 'tsl2591_lux': 0.0025,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    # Loi 9: Ngoai lai do bot khi lon bam thanh cuvette (tan xa manh ca 3 kenh)
    rows.append({
        'session_id': 'SESS_01', 'batch_id': 'BATCH_A', 'sample_id': 'GLUC_50_A',
        'concentration': 50, 'repetition_id': 99, 'timestamp': '2026-10-10T09:49:00',
        'S850_on': 62.0, 'S940_on': 65.5, 'S1050_on': 71.0, # Sut sau bat thuong!
        'S850_dark_pre': 2.05, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.08,
        'S850_dark_post': 2.06, 'S940_dark_post': 2.16, 'S1050_dark_post': 2.09,
        'tmp117_temp_c': 24.84, 'tmp117_status': 'OK', 'tmp117_age_ms': 110,
        'tsl2591_ch0_raw': 12, 'tsl2591_ch1_raw': 4, 'tsl2591_lux': 0.0025,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    # Loi 10: Ngoai lai do rung tay / cuvette bi chenh lech quang lo
    rows.append({
        'session_id': 'SESS_02', 'batch_id': 'BATCH_B', 'sample_id': 'GLUC_100_B',
        'concentration': 100, 'repetition_id': 100, 'timestamp': '2026-10-10T14:50:00',
        'S850_on': 74.0, 'S940_on': 75.0, 'S1050_on': 81.5, # Sut bat thuong
        'S850_dark_pre': 2.05, 'S940_dark_pre': 2.15, 'S1050_dark_pre': 2.08,
        'S850_dark_post': 2.06, 'S940_dark_post': 2.16, 'S1050_dark_post': 2.09,
        'tmp117_temp_c': 25.28, 'tmp117_status': 'OK', 'tmp117_age_ms': 105,
        'tsl2591_ch0_raw': 13, 'tsl2591_ch1_raw': 4, 'tsl2591_lux': 0.0026,
        'tsl2591_gain': '25X_MED', 'tsl2591_integration_ms': 100, 'tsl2591_status': 'OK'
    })

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)

    print(f"\n{'='*75}")
    print(f" SINH DU LIEU MO PHONG T7 HOAN TAT (RANDOM SEED = {seed})")
    print(f"{'='*75}")
    print(f" * Tong so ban ghi sinh ra : {len(df)}")
    print(f" * So mau vat ly doc lap  : {df['sample_id'].nunique()} ({list(df['sample_id'].unique())})")
    print(f" * So phien do (Sessions) : {df['session_id'].nunique()}")
    print(f" * Cac kenh cam bien moi  : TMP117 (temp_c, status, age_ms)")
    print(f"                            TSL2591 (ch0_raw, ch1_raw, lux, gain, itime, status)")
    print(f"                            OPT101 Dark Pre/Post (S_dark_pre, S_dark_post)")
    print(f" * So mau loi chu dong chen: 10 mau kiem thu (Physical GATE & Outlier)")
    print(f" * Tep luu tru             : {output_path}")
    print(f"{'='*75}\n")

    return df

if __name__ == '__main__':
    generate_nir_dataset(seed=42)