#!/usr/bin/env python3
"""serial_logger.py
CHUONG TRINH THU THAP DU LIEU SERIAL TU ESP32-S3 CHO PIPELINE TASK T7
Ket noi USB Serial CDC, dieu khien phien do, va ghi tap tin data/raw_dataset.csv.

CHU Y KHOA HOC VA VAN HANH:
- Bo loc du lieu thuc nghiem chi hoat dong tren dung dich mau hoac nuoc cat (in-vitro).
- Tu dong gui lenh STOP khi ngat chuong trinh de dam bao LED luon tat an toan.
- Schema du lieu dong bo 100% voi pipeline xu ly tin hieu Task T7.
"""

import sys
import os
import time
import argparse
import datetime
from typing import Optional

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    print("[ERROR] Thieu thu vien 'pyserial'. Vui long cai dat: pip install pyserial")
    sys.exit(1)

# Schema chuan Task T7 (24 cot)
STANDARD_CSV_HEADER = (
    "session_id,batch_id,sample_id,concentration,repetition_id,timestamp,"
    "S850_on,S940_on,S1050_on,"
    "S850_dark_pre,S940_dark_pre,S1050_dark_pre,"
    "S850_dark_post,S940_dark_post,S1050_dark_post,"
    "tmp117_temp_c,tmp117_status,tmp117_age_ms,"
    "tsl2591_ch0_raw,tsl2591_ch1_raw,tsl2591_lux,tsl2591_gain,tsl2591_integration_ms,tsl2591_status"
)


def list_serial_ports():
    """Liet ke danh sach cac cong COM hien co."""
    ports = serial.tools.list_ports.comports()
    print("\n[DANH SACH CONG SERIAL KHA DUNG]:")
    if not ports:
        print("  (Khong tim thay cong COM nao. Kiem tra cap ket noi USB ESP32-S3)")
        return []
    for p in ports:
        desc = f"  * {p.device}: {p.description}"
        if "USB" in p.description or "JTAG" in p.description or "CDC" in p.description or "CH340" in p.description or "CP210" in p.description:
            desc += " <-- [GOI Y ESP32-S3]"
        print(desc)
    print()
    return [p.device for p in ports]


def ensure_csv_file(filepath: str):
    """Kiem tra va khoi tao tep CSV voi tieu de neu chua ton tai."""
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    if not os.path.exists(filepath) or os.path.getsize(filepath) == 0:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(STANDARD_CSV_HEADER + "\n")
        print(f"[FILE] Da tao tep moi voi tieu de chuan: {filepath}")
    else:
        print(f"[FILE] Ghi noi tiep vao tep ton tai: {filepath}")


def parse_and_display_frame(line: str, out_file, replace_iso_timestamp: bool = True):
    """
    Kiem tra va luu dong CSV, hien thi thong tin truc quan tren console.
    """
    parts = line.strip().split(',')
    if len(parts) < 24:
        # Dong khong du so cot CSV
        return

    # Thay the timestamp bang thoi gian ISO 8601 chuan tu may tinh neu yeu cau
    if replace_iso_timestamp:
        iso_now = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        parts[5] = iso_now
        formatted_line = ",".join(parts)
    else:
        formatted_line = line.strip()

    # Ghi vao tap tin CSV
    out_file.write(formatted_line + "\n")
    out_file.flush()

    # Hien thi tong ket truc quan
    try:
        sample_id = parts[2]
        conc = float(parts[3])
        rep = int(parts[4])
        s850_corr = float(parts[6]) - (float(parts[9]) + float(parts[12])) / 2.0
        s940_corr = float(parts[7]) - (float(parts[10]) + float(parts[13])) / 2.0
        s1050_corr = float(parts[8]) - (float(parts[11]) + float(parts[14])) / 2.0
        temp = float(parts[15])
        t_status = parts[16]
        ch0 = int(parts[18])
        ch1 = int(parts[19])
        amb_status = parts[23]

        print(f"[FRAME {rep:2d}] {sample_id:<12} (C={conc:5.1f}) | "
              f"CORR: [850={s850_corr:6.2f}mV, 940={s940_corr:6.2f}mV, 1050={s1050_corr:6.2f}mV] | "
              f"TMP117: {temp:5.2f}°C ({t_status}) | "
              f"TSL2591: [CH0={ch0:3d}, CH1={ch1:3d}] ({amb_status})")
    except Exception as e:
        print(f"[CSV RAW] {formatted_line}")


def run_logger(args):
    """Chuong trinh thu thap du lieu chinh."""
    port_name = args.port
    if not port_name:
        available = list_serial_ports()
        if not available:
            print("[ERROR] Khong tim thay cong COM nao. Vui long cam ESP32-S3.")
            return 1
        port_name = available[0]
        print(f"[AUTO] Tu dong chon cong: {port_name}")

    print(f"[CONNECT] Dang mo cong {port_name} tai {args.baud} baud...")
    try:
        ser = serial.Serial(
            port=port_name,
            baudrate=args.baud,
            timeout=1.0,
            write_timeout=1.0
        )
        # ESP32-S3 USB CDC DTR/RTS flags
        ser.dtr = True
        ser.rts = False
        time.sleep(1.0)
    except Exception as err:
        print(f"[ERROR] Khong the ket noi {port_name}: {err}")
        return 1

    print(f"[SUCCESS] Ket noi thanh cong voi {port_name}!")
    ensure_csv_file(args.output)

    try:
        with open(args.output, 'a', encoding='utf-8') as csv_out:
            # Gui cau hinh phien do neu duoc chi dinh
            if args.sample:
                ser.write(f"SET SAMPLE {args.sample}\n".encode())
                time.sleep(0.05)
            if args.conc is not None:
                ser.write(f"SET CONC {args.conc}\n".encode())
                time.sleep(0.05)
            if args.reps:
                ser.write(f"SET REPS {args.reps}\n".encode())
                time.sleep(0.05)
            if args.interval:
                ser.write(f"SET INTERVAL {args.interval}\n".encode())
                time.sleep(0.05)

            # Chon che do
            if args.mode.upper().startswith("DIAG"):
                ser.write(b"MODE DIAG\n")
            else:
                ser.write(b"MODE MEAS\n")
            time.sleep(0.05)

            # Bat dau thu thap neu co co --start
            if args.start:
                print(f"[START] Gui lenh bat dau thu thap me: {args.sample or 'WATER_A'} (reps={args.reps})...")
                ser.write(b"START\n")

            print("\n[STREAMING] Dang lang nghe du lieu... Nhan Ctrl+C de dung an toan.\n")

            while True:
                line_bytes = ser.readline()
                if not line_bytes:
                    continue
                try:
                    line = line_bytes.decode('utf-8', errors='replace').strip()
                except Exception:
                    continue

                if not line:
                    continue

                # Kiem tra dong chu thich / he thong
                if line.startswith("#"):
                    print(line)
                    continue

                # Kiem tra tieu de CSV (neu ESP32 gui)
                if line.startswith("session_id,"):
                    print(f"[HEADER NHAN DUOC] {line}")
                    continue

                # Parse va luu frame du lieu
                parse_and_display_frame(line, csv_out)

    except KeyboardInterrupt:
        print("\n[INTERRUPT] Nguoi dung yeu cau dung (Ctrl+C).")
    finally:
        print("[SAFETY] Gui lenh STOP toi ESP32-S3 de ngat toan bo LED...")
        try:
            ser.write(b"STOP\n")
            ser.flush()
            time.sleep(0.2)
        except Exception:
            pass
        ser.close()
        print(f"[CLOSED] Cong {port_name} da dong an toan. Du lieu duoc luu tai {args.output}\n")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Thu thap du lieu quang pho NIR tu ESP32-S3 vao file CSV chuan Task T7."
    )
    parser.add_argument("--port", "-p", type=str, default=None, help="Cong COM ket noi ESP32-S3 (vd: COM3, /dev/ttyACM0)")
    parser.add_argument("--baud", "-b", type=int, default=115200, help="Toc do baud Serial (mac dinh: 115200)")
    parser.add_argument("--output", "-o", type=str, default="data/raw_dataset.csv", help="Duong dan tep CSV luu du lieu")
    parser.add_argument("--sample", "-s", type=str, default=None, help="Ma mau vat ly (vd: WATER_A, GLUC_100_A)")
    parser.add_argument("--conc", "-c", type=float, default=None, help="Nong do glucose mg/dL (vd: 0.0, 100.0)")
    parser.add_argument("--reps", "-r", type=int, default=10, help="So lan lap lai phep do (reps, mac dinh: 10)")
    parser.add_argument("--interval", "-i", type=int, default=500, help="Khoang cach giua cac frame tinh bang ms (mac dinh: 500)")
    parser.add_argument("--mode", "-m", type=str, default="MEAS", choices=["MEAS", "DIAG"], help="Che do: MEAS (CSV) hoac DIAG (debug)")
    parser.add_argument("--start", action="store_true", help="Tu dong phat lenh START sau khi ket noi")
    parser.add_argument("--list-ports", action="store_true", help="Liet ke cac cong serial va thoat")

    args = parser.parse_args()

    if args.list_ports:
        list_serial_ports()
        return 0

    return run_logger(args)


if __name__ == "__main__":
    sys.exit(main())
