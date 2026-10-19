# Cẩm nang vận hành, kiểm thử và xử lý sự cố (Operations & Troubleshooting Manual)

<a id="instruct-1"></a>

## 1. Môi trường phát triển và yêu cầu hệ thống

Hệ thống được xác thực trên nền tảng **Linux (Ubuntu/Debian)**, **WSL2 (Windows)** và **macOS**.
- **Python:** Bắt buộc **Python 3.11** (đã xác thực trên Python 3.11.7).
- **Trình biên dịch C++:** Yêu cầu `g++` hỗ trợ chuẩn C++17 (dùng để chạy tự động 2 bài native unit test mô phỏng firmware).
- **PlatformIO Core:** Dùng để biên dịch và nạp firmware cho vi điều khiển ESP32-S3.

### Cài đặt công cụ hệ thống (Ubuntu / Debian)
```bash
sudo apt update
sudo apt install -y git python3.11 python3.11-venv python3-pip g++
```

### Tạo môi trường ảo và cài đặt thư viện Python
Tại thư mục gốc `Project_CE/`:
```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip check
```
Phiên bản 4 thư viện chính được cố định tại `requirements.txt`:
`numpy==1.26.4`, `scipy==1.11.4`, `matplotlib==3.9.4`, `pyserial==3.5`.

---

<a id="instruct-2"></a>

## 2. Mở dự án trong VS Code

Để tránh xung đột cấu hình đường dẫn thư viện giữa Python ở gốc và PlatformIO trong thư mục con `firmware/`:
1. Mở VS Code, chọn **File → Open Workspace from File…**.
2. Chọn tệp [Project_CE.code-workspace](../Project_CE.code-workspace).
3. Workspace này sẽ mở đồng thời 2 folder:
   - `Project_CE`: Thư mục gốc chứa Python, các CLI, script và test.
   - `firmware`: Dự án con PlatformIO.
4. Mọi terminal mới mở ra sẽ tự động đặt thư mục làm việc tại gốc `Project_CE`.

---

<a id="instruct-3"></a>

## 3. Chạy bộ kiểm thử tự động (Unit Tests)

Bộ kiểm thử bao gồm **72 bài test** tự động (kiểm tra toàn diện schema, parser, physical gate, mô hình bù nhiệt, bộ lọc Hampel, MA3, Group QC, chẩn đoán burst, và 2 chương trình C++ native):

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
```
> Kết quả thành công phải đạt: **`Ran 72 tests in ...s - OK`** (không có lỗi và không bị skip).

---

<a id="instruct-4"></a>

## 4. Các kịch bản chạy thử nghiệm (Simulation Demos)

### Demo 1 — Luồng mô phỏng và tiền xử lý hoàn chỉnh
```bash
# 1. Sinh dữ liệu thô mô phỏng 19 kịch bản lỗi (mỗi kịch bản 30 frame)
python generate_fake_data.py --output data/demo_raw.csv --seed 42 --n 30

# 2. Chạy pipeline xử lý dữ liệu và vẽ biểu đồ tín hiệu
python signal_processing.py --input data/demo_raw.csv --config calibration_config.json \
  --output output/demo_core --data-source simulation --plots
```
Kết quả trong `output/demo_core/`:
- `clean_dataset.csv`: Dữ liệu sạch đạt tất cả các cổng kiểm tra và Group QC.
- `rejected_frames.csv`: Danh sách các frame bị loại kèm mã cờ vi phạm (ví dụ: `SPIKE_CH:940`, `WEAK_SIGNAL:850`).
- `manifest.json`: Thống kê số lượng frame đạt/hỏng, thời gian thực thi và hash SHA-256.
- `signal_plot.png`: Đồ thị trực quan hóa tín hiệu thô và sau lọc.

### Demo 2 — So sánh định lượng các bộ lọc (None vs MA3 vs SG5)
```bash
python scripts/compare_filters.py --output output/comparison --trials 3 --n 30
```
Lệnh này đánh giá hiệu quả giảm nhiễu so với latent truth trên cùng các điểm hợp lệ, xuất kết quả ra `metrics.csv` và `summary.json`.

### Demo 3 — Khớp mô hình bù nhiệt (Temperature Characterization)
```bash
# 1. Sinh fixture mô phỏng 5 bậc nhiệt độ ổn định (plateau)
python generate_fake_data.py --temperature-calibration --output data/temp_calib.csv

# 2. Khớp mô hình và tạo tệp cấu hình mới có chứa hệ số alpha
python scripts/characterize_signal.py --input data/temp_calib.csv --mode temperature \
  --data-source simulation --same-optical-sample --output output/temp_config.json

# 3. Phân tích lại dữ liệu với mô hình bù nhiệt vừa tạo
python signal_processing.py --input data/temp_calib.csv --config output/temp_config.json \
  --acquisition-config calibration_config.json --output output/temp_run --data-source simulation
```

### Demo 4 — Thiết lập đối chứng quang sạch (Optical Baseline Reference)
```bash
# 1. Sinh dữ liệu đo mẫu chuẩn sạch
python generate_fake_data.py --fixed-optics --scenarios stable --output data/clean_ref.csv

# 2. Trích xuất baseline đối chứng
python scripts/characterize_signal.py --input data/clean_ref.csv --mode optical-reference \
  --data-source simulation --same-optical-sample --output output/optical_config.json

# 3. Thử nghiệm trên mẫu có cuvette bị bẩn (dirty_cuvette)
python generate_fake_data.py --fixed-optics --config output/optical_config.json \
  --scenarios stable dirty_cuvette --output data/dirty_sample.csv

# 4. Pipeline sẽ phát hiện sự suy giảm quang học và gán cờ OPTICAL_BASELINE_DEVIATION
python signal_processing.py --input data/dirty_sample.csv --config output/optical_config.json \
  --output output/optical_run --data-source simulation
```

### Demo 5 — Mô phỏng và khử nhiễu điện lưới 50/100/150 Hz
```bash
python scripts/process_mains.py --simulate --data-source simulation --spike --output output/mains_demo
```
Kết quả trong `output/mains_demo/` chứa `filtered_burst.csv`, `burst_summary.csv`, và các thành phần biên độ của 3 sóng hài điều hòa.

---

<a id="instruct-5"></a>

## 5. Thu thập dữ liệu thực từ phần cứng (Hardware Operation)

### 5.1. Biên dịch và nạp Firmware cho ESP32-S3
1. Cài đặt PlatformIO Core vào môi trường:
   ```bash
   pip install platformio==6.1.18
   ```
2. Kết nối bo mạch ESP32-S3 qua cổng USB (USB CDC hoặc UART).
3. Biên dịch firmware:
   ```bash
   platformio run -d firmware
   ```
4. Nạp firmware vào thiết bị:
   ```bash
   platformio run -d firmware --target upload
   ```

### 5.2. Thu nhận Frame thường qua Serial (`serial_logger.py`)
```bash
python serial_logger.py --port /dev/ttyACM0 --baud 115200 \
  --session SES_001 --sample SMP_001 --reps 30 --config calibration_config.json \
  --output data/real_raw.csv
```
- Lệnh sẽ thực hiện bắt tay lệnh `HELLO` và `REQ <seq> MEAS ...`.
- Dữ liệu thu được gồm 34 cột (firmware gửi 33 cột, host tự gắn thêm `host_received_at_utc`).
- Tự động tạo tệp `data/real_raw.capture.json` lưu trữ chứng cứ phiên thu (provenance manifest).

### 5.3. Xử lý tập dữ liệu thực
```bash
python signal_processing.py --input data/real_raw.csv --config calibration_config.json \
  --output output/real_run --data-source real --plots
```

### 5.4. Thu nhận chuỗi ADC Burst tốc độ cao (`capture_mains.py`)
```bash
python scripts/capture_mains.py --port /dev/ttyACM0 --baud 115200 \
  --wavelength 940 --phase ON --samples 1000 --period-us 2000 \
  --session SES_001 --sample SMP_001 --output data/burst_940_on.csv
```

---

<a id="instruct-6"></a>

## 6. Xử lý sự cố (Troubleshooting)

| Hiện tượng | Nguyên nhân có thể | Cách xử lý |
| :--- | :--- | :--- |
| **Không thể mở cổng Serial (`Permission denied`)** | Người dùng Linux chưa thuộc nhóm `dialout`. | Chạy: `sudo usermod -aG dialout $USER`, sau đó đăng xuất và đăng nhập lại. |
| **Lỗi includePath trong VS Code (`#pragma once`)** | IntelliSense chưa nhận diện được thư mục include của PlatformIO. | Mở đúng tệp `Project_CE.code-workspace`. Vào Command Palette (`Ctrl+Shift+P`) $\rightarrow$ gõ `PlatformIO: Rebuild C/C++ Project Index`. |
| **Native unit test bị SKIP** | Hệ thống thiếu trình biên dịch `g++`. | Cài đặt: `sudo apt install g++` (yêu cầu hỗ trợ C++17). |
| **Lỗi mất đồng bộ Serial (`NO ACK / TIMEOUT`)** | Cáp USB tiếp xúc kém hoặc tốc độ baudrate không khớp. | Kiểm tra cáp USB dữ liệu thật (không dùng cáp sạc), đảm bảo baudrate `115200` và cổng COM/ttyACM chính xác. |
| **Nhóm đo bị `REMEASURE` do CV $> 2\%$** | Mẫu dung dịch có bọt khí nổi lên hoặc nguồn phát LED bị trôi. | Kiểm tra lại cuvette, dùng pipet hút nhẹ bọt khí, để LED sáng ổn định trước khi bắt đầu phiên thu. |
