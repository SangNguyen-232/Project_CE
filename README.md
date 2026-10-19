# Project_CE: Hệ thống thu nhận và tiền xử lý tín hiệu NIR đa bước sóng

[![Python 3.11](https://img.shields.io/badge/Python-3.11.7-blue.svg)](https://www.python.org/)
[![Firmware ESP32-S3](https://img.shields.io/badge/Firmware-ESP32--S3-orange.svg)](https://platformio.org/)
[![Tests](https://img.shields.io/badge/Unit%20Tests-72%20PASS-brightgreen.svg)](tests/)
[![Pipeline Version](https://img.shields.io/badge/Pipeline-v3.1.0-blueviolet.svg)](nir_pipeline/)

---

## 1. Giới thiệu đề tài

**Project_CE** là hệ thống thu nhận và tiền xử lý tín hiệu quang phổ cận hồng ngoại (**Near-Infrared - NIR**) đa kênh bước sóng (**850 nm, 940 nm, 1050 nm**). Hệ thống được thiết kế nhằm phục vụ bài toán đo quang phổ truyền qua mẫu dung dịch (theo mô hình định luật Beer–Lambert, ứng dụng trong nghiên cứu xác định nồng độ các chất tan như glucose) với yêu cầu độ chính xác và tính toàn vẹn dữ liệu cao.

### Kiến trúc phân tầng (2-Tier Architecture)

1. **Tầng thiết bị (Firmware ESP32-S3 / C++):**
   - Điều khiển bật/tắt tuần tự 3 LED phát quang NIR (850, 940, 1050 nm) theo chu trình đo: `Dark-pre -> ON -> Dark-post`.
   - Thu thập tín hiệu từ photodiode tích hợp khuếch đại [OPT101](firmware/src/main.cpp) qua bộ chuyển đổi ADC 16-bit [ADS1115](firmware/src/main.cpp).
   - Giám sát trôi nhiệt bằng cảm biến nhiệt độ siêu chính xác [TMP117](firmware/src/main.cpp) ($0.1\text{ }^\circ\text{C}$) và phát hiện rò sáng buồng tối bằng cảm biến quang môi trường [TSL2591](firmware/src/main.cpp).
   - **Nguyên tắc cốt lõi:** Firmware chỉ thực hiện thu thập dữ liệu thô trung thực (Raw Acquisition) và đẩy lên máy tính qua Serial, **tuyệt đối không can thiệp làm mượt hay thay đổi giá trị thô**.

2. **Tầng xử lý máy tính (Python Pipeline v3.1.0):**
   - Bắt tay giao thức và thu nhận dữ liệu qua Serial ([serial_logger.py](serial_logger.py)).
   - Kiểm tra khuôn mẫu dữ liệu (Schema Validation) và cách ly bản ghi hỏng ([schema.py](nir_pipeline/schema.py)).
   - Kiểm tra các cổng vật lý (Physical Gate): loại bỏ tín hiệu yếu, bão hòa, rò sáng, lỗi cảm biến ([core.py](nir_pipeline/core.py)).
   - Lọc xung đột biến bằng thuật toán Hampel và làm mượt bằng Moving Average 3 điểm (MA3) trên các đoạn liên tục hợp lệ ([signals.py](nir_pipeline/signals.py)).
   - Kiểm soát chất lượng cụm đo (Group QC) và trích xuất tập dữ liệu sạch đạt chuẩn ([clean_dataset.csv](nir_pipeline/runner.py)).
   - Nhánh chẩn đoán và khử nhiễu điện lưới 50/100/150 Hz bằng kỹ thuật thu ADC Burst 860 SPS và hồi quy điều hòa ([mains.py](nir_pipeline/mains.py)).

---

## 2. Chu trình xử lý tín hiệu (Signal Processing Pipeline)

```text
[Chu trình phát quang LED]
LED tắt (Dark-pre) ──> LED bật (ON) ──> LED tắt (Dark-post)
                             │
                             ▼
[1. Trừ nền tối]             D = (Dark_pre + Dark_post) / 2
                             I_raw = ON - D
                             │
                             ▼
[2. Cổng vật lý (Gate)]      Loại frame nếu I_raw <= 0 hoặc I_raw < 5.0 mV (WEAK_SIGNAL)
                             Loại frame nếu raw >= 1900.0 mV hoặc >= PGA (SATURATION)
                             Loại frame nếu D lệch baseline hoặc TSL counts/lux cao (AMBIENT_LEAK)
                             Loại frame nếu nhiệt ngoài [15, 40]°C hoặc lệch 25°C > 1.0°C
                             │
                             ▼
[3. Bù nhiệt (Tùy chọn)]    I_corrected = I_raw / (1 + α*(T - 25°C)) (Mặc định tắt khi chưa characterization)
                             │
                             ▼
[4. Phát hiện xung (Spike)]  Hampel Filter (cửa sổ 5, k=3, ngưỡng MAD)
                             ──> Đánh mask loại frame spike (KHÔNG nội suy thay số!)
                             │
                             ▼
[5. Làm mượt (Smoothing)]    Moving Average 3 điểm (MA3) trên từng đoạn liên tục hợp lệ
                             │
                             ▼
[6. Đánh giá cụm (Group QC)] Kiểm tra cụm đo: CV <= 2% (hoặc SD <= 0.5 mV), Trend <= 2%,
                             Dốc nhiệt <= 0.05°C/s, Coverage >= 50%, Tỷ lệ loại <= 20%
                             │
                             ▼
[7. Đầu ra dữ liệu]          Nếu cụm ACCEPTED ──> Ghi vào clean_dataset.csv
```

---

## 3. Khởi động nhanh cho người mới trong 15 phút (Quickstart)

Bạn có thể chạy thử nghiệm và kiểm chứng toàn bộ hệ thống ngay trên máy tính mà **không cần phần cứng vật lý**:

### Bước 1: Thiết lập môi trường Python 3.11
```bash
# Tạo môi trường ảo
python3.11 -m venv .venv
source .venv/bin/activate

# Cài đặt các thư viện phụ thuộc ghim phiên bản
pip install -r requirements.txt
pip check
```

### Bước 2: Chạy bộ 72 Unit Tests tự động
```bash
python -m unittest discover -s tests -v
```
*(Yêu cầu máy có `g++` hỗ trợ C++17 để biên dịch tự động 2 test C++ native giả lập firmware. Kết quả phải đạt `Ran 72 tests ... OK`).*

### Bước 3: Chạy mô phỏng hoàn chỉnh và xem kết quả
```bash
# 1. Sinh dữ liệu thô mô phỏng 19 kịch bản lỗi vật lý (30 frame/kịch bản)
python generate_fake_data.py --output data/raw_demo.csv --seed 42 --n 30

# 2. Chạy pipeline xử lý dữ liệu và vẽ đồ thị trực quan
python signal_processing.py --input data/raw_demo.csv --config calibration_config.json \
  --output output/demo_run --data-source simulation --plots
```
Mở thư mục `output/demo_run/` để kiểm tra kết quả:
- `clean_dataset.csv`: Tập dữ liệu sạch đã vượt qua tất cả các bài kiểm tra và Group QC.
- `rejected_frames.csv`: Danh sách các frame bị loại kèm mã cờ QC cụ thể.
- `manifest.json`: Báo cáo chi tiết số lượng frame pass/fail, cờ QC vi phạm, hash toàn vẹn SHA-256.
- `signal_plot.png`: Biểu đồ trực quan hóa tín hiệu trước và sau khi lọc.

---

## 4. Hệ thống tài liệu dự án (Documentation Hub)

Toàn bộ tài liệu kỹ thuật chuyên sâu được phân loại và quản lý quy chuẩn trong thư mục [docs/](docs/):

| Tài liệu | Mô tả chi tiết |
| :--- | :--- |
| 📘 [docs/SPECIFICATIONS.md](docs/SPECIFICATIONS.md) | **Quy chuẩn kỹ thuật toàn diện:** Chi tiết 5 yêu cầu cốt lõi, công thức toán học, ngưỡng biên, và đối chiếu 7 tình huống lỗi vật lý với đề cương nghiên cứu. |
| 🏗️ [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | **Kiến trúc mã nguồn & Hợp đồng dữ liệu:** Cây thư mục source/firmware có chú thích, luồng dữ liệu (Frame, Burst, Characterization) và danh sách file bắt buộc cập nhật đồng thời. |
| 🛠️ [docs/MANUAL.md](docs/MANUAL.md) | **Cẩm nang vận hành & Xử lý sự cố:** Hướng dẫn chi tiết nạp firmware PlatformIO cho ESP32-S3, thu nhận dữ liệu Serial, thu ADC Burst, chạy characterization và xử lý lỗi thường gặp. |
| 🏛️ [docs/archive/AUDIT_09b0351.md](docs/archive/AUDIT_09b0351.md) | **Hồ sơ kiểm toán & Đối chiếu lịch sử:** Báo cáo so sánh kỹ thuật với commit ban đầu `09b0351`, lý giải các quyết định refactor và bảng benchmark so sánh các bộ lọc (None, MA3, SG5). |

---

## 5. Bốn nguyên tắc quan trọng cần lưu ý

1. **Tính bất biến của dữ liệu thô (Raw Invariance):**
   Dữ liệu thô sau khi thu thập không bao giờ bị sửa đổi hoặc ghi đè. Các điểm bị lỗi hoặc dính xung ngoại lai (spike) sẽ bị đánh mask và loại khỏi vector tính toán, tuyệt đối không thay thế bằng giá trị nội suy hay số trung bình nhân tạo.
2. **Trạng thái cấu hình và phần cứng:**
   Tệp cấu hình [calibration_config.json](calibration_config.json) hiện mang trạng thái **`PROVISIONAL`** (ngưỡng thử nghiệm) và phần cứng mang nhãn **`UNVERIFIED`**. Các ngưỡng kỹ thuật ($5.0$ mV, $1900.0$ mV, $CV \le 2\%$) dùng để kiểm chứng giải thuật phần mềm, không phải là kết luận y tế lâm sàng.
3. **Mô hình bù nhiệt và đối chứng quang:**
   Mặc định tính năng bù nhiệt (`compensation_enabled`) và đối chứng quang (`optical_reference`) đang tắt (`false`). Chỉ kích hoạt sau khi đã thực hiện quy trình characterization trên mẫu vật lý thật bằng [scripts/characterize_signal.py](scripts/characterize_signal.py).
4. **Mở dự án trong VS Code:**
   Luôn mở dự án thông qua tệp [Project_CE.code-workspace](Project_CE.code-workspace) (bằng menu **File → Open Workspace from File…**) để cấu hình đường dẫn includePath C/C++ cho PlatformIO và môi trường Python ở thư mục gốc hoạt động đồng bộ.
