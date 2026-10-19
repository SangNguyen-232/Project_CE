# Kiến trúc mã nguồn và hợp đồng dữ liệu (Codebase Architecture & Contracts)

<a id="arch-1"></a>

## 1. Tổng quan kiến trúc hệ thống

Kho mã nguồn **Project_CE** được tổ chức theo mô hình phân tầng chặt chẽ giữa **Firmware nhúng C++ (ESP32-S3)** và **Pipeline phần mềm máy tính (Python 3.1.0)**:

```text
┌─────────────────────────────────────────────────────────────┐
│                    TẦNG THIẾT BỊ (FIRMWARE)                 │
│  - Điều khiển tuần tự 3 LED NIR (850, 940, 1050 nm)         │
│  - Đọc ADS1115 (OPT101), TMP117 (Nhiệt), TSL2591 (Ánh sáng) │
│  - Giao thức Serial MEAS v2 (33 cột) & ADC BURST (9 cột)    │
└──────────────────────────────┬──────────────────────────────┘
                               │ Serial (USB CDC / UART)
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                   TẦNG THU THẬP & LƯU TRỮ                   │
│  - serial_logger.py (Bắt tay ACK, gắn UTC host -> 34 cột)   │
│  - capture_mains.py (Thu ADC Burst 860 SPS tốc độ cao)      │
│  - Lưu dữ liệu thô (.csv) + Hồ sơ toàn vẹn (.capture.json)  │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                 TẦNG XỬ LÝ TÍN HIỆU (PYTHON)                │
│  1. schema.py: Kiểm tra khuôn mẫu, cách ly dòng lỗi         │
│  2. core.py: Trừ nền tối, Physical Gate, Bù nhiệt           │
│  3. signals.py: Hampel Masking (Spike), MA3 Smoothing       │
│  4. core.py: Đánh giá chất lượng cụm (Group QC)             │
│  5. output_schema.py + provenance.py: Xuất tập dữ liệu sạch │
└─────────────────────────────────────────────────────────────┘
```

---

<a id="arch-2"></a>

## 2. Cây thư mục dự án có chú thích

```text
Project_CE/
├── README.md                          # Tài liệu trang chủ: Giới thiệu, sơ đồ, Quickstart 15 phút
├── docs/                              # Tài liệu kỹ thuật chi tiết
│   ├── SPECIFICATIONS.md              # Quy chuẩn 5 yêu cầu, thuật toán, ngưỡng QC & 7 tình huống
│   ├── ARCHITECTURE.md                # Cấu trúc mã nguồn, luồng dữ liệu & quy tắc đồng bộ hợp đồng
│   ├── MANUAL.md                      # Cẩm nang cài đặt, vận hành thật, gỡ lỗi & kiểm thử
│   └── archive/
│       └── AUDIT_09b0351.md           # Hồ sơ kiểm toán & so sánh đối chiếu với commit ban đầu
│
├── Project_CE.code-workspace          # Multi-root workspace cho VS Code (mở cả root và firmware)
├── requirements.txt                   # Danh mục thư viện Python ghim phiên bản (numpy, scipy, matplotlib, pyserial)
├── calibration_config.json            # Tệp cấu hình trung tâm (ngưỡng gate, thông số kênh, bộ lọc)
│
├── generate_fake_data.py              # CLI tạo dữ liệu mô phỏng 19 kịch bản lỗi vật lý
├── serial_logger.py                   # CLI thu nhận frame thường qua Serial với đầy đủ chứng cứ
├── signal_processing.py               # CLI chính thực thi pipeline xử lý dữ liệu thô
│
├── nir_pipeline/                      # Package Python lõi chứa toàn bộ logic thuật toán
│   ├── __init__.py                    # Khai báo package và phiên bản 3.1.0
│   ├── config.py                      # Trình nạp và kiểm tra tính hợp lệ của cấu hình
│   ├── schema.py                      # Parser CSV, kiểm tra thứ tự, thời gian và cách ly dòng hỏng
│   ├── acquisition.py                 # Kiểm tra tính toàn vẹn của hồ sơ thu nhận (capture manifest)
│   ├── core.py                        # Trọng tâm thuật toán: Physical Gate, Hampel theo nhóm, Group QC
│   ├── signals.py                     # Thư viện giải thuật toán học: Hampel, Theil–Sen, MA, SG
│   ├── simulation.py                  # Bộ sinh dữ liệu mô phỏng 19 kịch bản lỗi quang/nhiệt/mẫu
│   ├── models.py                      # Khớp mô hình bù nhiệt và sinh đối chứng quang sạch
│   ├── mains.py                       # Nhánh xử lý nhiễu điện lưới 50/100/150 Hz bằng hồi quy điều hòa
│   ├── output_schema.py               # Định dạng header đầu ra ổn định (kể cả khi không có bản ghi)
│   ├── provenance.py                  # Quản lý xuất file CSV/JSON, SHA-256, môi trường thực thi
│   └── runner.py                      # Điều phối luồng xử lý toàn diện, xuất kết quả và vẽ đồ thị
│
├── scripts/                           # Các công cụ CLI bổ trợ nâng cao
│   ├── compare_filters.py             # So sánh định lượng none / MA3 / SG5 so với latent truth
│   ├── characterize_signal.py         # Trích xuất tham số bù nhiệt hoặc baseline quang học
│   ├── capture_mains.py               # Thu nhận chuỗi ADC Burst 860 SPS qua Serial
│   └── process_mains.py               # Khử nhiễu điều hòa 50/100/150 Hz từ dữ liệu ADC Burst
│
├── schemas/                           # Các hợp đồng dữ liệu chuẩn JSON
│   ├── columns.json                   # Danh mục 33 cột firmware và 34 cột frame wire v2
│   ├── raw_v2.schema.json             # JSON Schema kiểm định bản ghi thô v2
│   └── qc_registry.json               # Danh mục đăng ký cờ kiểm soát chất lượng (QC Flags)
│
├── firmware/                          # Dự án Firmware PlatformIO cho ESP32-S3
│   ├── platformio.ini                 # Cấu hình biên dịch PlatformIO, bo mạch, cờ USB CDC
│   ├── include/
│   │   ├── board_config.h             # Sơ đồ chân GPIO LED/I2C, thời gian ổn định mạch (settling)
│   │   ├── columns.h                  # Định nghĩa header 33 cột dữ liệu firmware xuất ra
│   │   ├── protocol.h                 # Máy trạng thái chế độ MEAS, yêu cầu/ACK, định dạng frame
│   │   └── burst_protocol.h           # Giao thức chế độ BURST, timing, 3 pha quang và 9 cột thô
│   ├── src/
│   │   └── main.cpp                   # Điểm vào chính: Khởi tạo cảm biến/LED và vòng lặp thu thập
│   └── test/
│       └── native/
│           ├── protocol_test.cpp      # Test native C++ kiểm tra logic giao thức MEAS (Hardware giả)
│           └── burst_test.cpp         # Test native C++ kiểm tra logic giao thức BURST (Hardware giả)
│
├── tests/                             # Bộ kiểm thử tự động toàn diện (Python unittest)
│   ├── test_pipeline.py               # Kiểm tra schema, config, gate, bộ lọc, QC và native frame
│   ├── test_logger.py                 # Kiểm tra thu thập serial, bắt tay ACK/STOP, hash chứng cứ
│   └── test_mapping.py                # Kiểm tra 7 tình huống, mô hình nhiệt, nhánh burst và native burst
│
└── .github/
    └── workflows/
        └── tests.yml                  # GitHub Actions CI: Chạy 72 bài test và build firmware ESP32-S3
```

---

<a id="arch-3"></a>

## 3. Các luồng xử lý dữ liệu chính (Data Flows)

### 3.1. Luồng Frame thông thường (Chế độ đo tiêu chuẩn ~2 Hz)

```text
Thiết bị thật: firmware/src/main.cpp + protocol.h
    ──> serial_logger.py ──> raw_v2.csv + raw_v2.wire.csv + raw_v2.capture.json

Mô phỏng: generate_fake_data.py ──> simulation.py
    ──> raw_v2.csv + raw_v2.truth.csv + raw_v2.sim.json

Raw CSV ──> signal_processing.py ──> runner.py
    ├── config.py: Kiểm tra nghiêm ngặt tệp cấu hình JSON
    ├── schema.py: Parse dữ liệu, kiểm tra tính đơn điệu của thời gian/số thứ tự
    ├── acquisition.py: Đối chiếu SHA-256 của hồ sơ thu nhận (nếu có)
    ├── core.py: Trừ nền tối -> Physical Gate -> Bù nhiệt
    │   └── signals.py: Phân đoạn liên tục -> Hampel Mask (5, k=3) -> Lọc MA3
    ├── core.py: Đánh giá chất lượng cụm đo (Group QC)
    └── output_schema.py + provenance.py: Xuất clean_dataset.csv, rejected_frames.csv, manifest.json
```

### 3.2. Luồng Characterization (Xác định tham số bù nhiệt hoặc đối chứng quang)

```text
Tập dữ liệu đo kiểm soát nồng độ / nhiệt độ
    ──> scripts/characterize_signal.py ──> models.py::characterize()
    ──> Xuất tệp config mới (*.json) kèm hồ sơ khớp tham số (*.fit.json)
    ──> Sử dụng làm cấu hình đầu vào cho luồng xử lý frame chính
```

### 3.3. Luồng ADC Burst (Chẩn đoán & khử nhiễu điện lưới 50/100/150 Hz)

```text
firmware/src/main.cpp + burst_protocol.h (Đọc ADS1115 liên tục ở 860 SPS)
    ──> scripts/capture_mains.py ──> raw_burst 9 cột + capture manifest
    ──> scripts/process_mains.py ──> mains.py::harmonic_filter()
    ──> Xuất filtered_burst.csv, burst_summary.csv, phase_intensity_summary.csv
```

---

<a id="arch-4"></a>

## 4. Bảng quy tắc: Các file phải cập nhật đồng thời khi sửa hợp đồng dữ liệu

Khi có sự thay đổi về giao thức, số lượng cột hoặc ngưỡng vật lý, bắt buộc phải cập nhật đồng thời các file tương ứng sau:

| Đối tượng thay đổi               | Các file bắt buộc phải cập nhật đồng bộ                                                                                                                                                                                                      |
| :------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Cấu trúc cột Frame CSV**    | - C++ Firmware: `firmware/include/columns.h`, `firmware/include/protocol.h`- Schemas: `schemas/columns.json`, `schemas/raw_v2.schema.json`- Python: `nir_pipeline/schema.py`, `nir_pipeline/output_schema.py`, `tests/test_pipeline.py` |
| **Giao thức ADC Burst**         | - C++ Firmware: `firmware/include/burst_protocol.h`- Python: `nir_pipeline/mains.py`, `scripts/capture_mains.py`, `scripts/process_mains.py`- Test: `firmware/test/native/burst_test.cpp`, `tests/test_mapping.py`                        |
| **Cấu hình & Ngưỡng QC**     | - Tệp cấu hình: `calibration_config.json`- Trình kiểm tra: `nir_pipeline/config.py`- Thực thi thuật toán: `nir_pipeline/core.py`, `nir_pipeline/signals.py`- Danh mục cờ: `schemas/qc_registry.json`                              |
| **Sơ đồ chân & Phần cứng** | - Khai báo GPIO & I2C: `firmware/include/board_config.h`- Môi trường biên dịch: `firmware/platformio.ini`- Điều khiển thiết bị: `firmware/src/main.cpp`                                                                              |

---

<a id="arch-5"></a>

## 5. Tổ chức Workspace và Thư mục sinh tự động

### 5.1. Cấu trúc Multi-root Workspace

- **Gốc repository (`Project_CE/`):** Chứa toàn bộ mã nguồn Python, script, dữ liệu, tài liệu và các bài test.
- **Gốc project PlatformIO (`Project_CE/firmware/`):** Chứa file [firmware/platformio.ini](../firmware/platformio.ini). Khi chạy lệnh biên dịch từ thư mục gốc, sử dụng cờ `-d firmware`: `platformio run -d firmware`.
- **Tệp `Project_CE.code-workspace`:** Cho phép VS Code mở đồng thời cả hai thư mục mà không bị xung đột cấu hình includePath của IntelliSense C/C++.

### 5.2. Các thư mục không đưa vào Git (`.gitignore`)

- `.venv/`: Môi trường ảo Python cục bộ.
- `data/`: Dữ liệu thô thu thập từ thiết bị hoặc sinh ra từ mô phỏng.
- `output/`: Kết quả xử lý, tệp xuất dữ liệu sạch, manifest và biểu đồ đồ họa.
- `firmware/.pio/`: Thư mục biên dịch tạm thời và thư viện phụ thuộc của PlatformIO.
