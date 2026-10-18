# Cấu trúc dự án

<a id="struct-1"></a>

## 1. Phạm vi

Cập nhật theo source ngày 18/10/2026. Dự án có firmware C++ thu tín hiệu NIR 850/940/1050 nm và Python mô phỏng, kiểm QC, lọc tín hiệu. Cây dưới liệt kê toàn bộ file dự án, không gồm metadata Git hoặc thư mục do môi trường công cụ quản lý.

Tài liệu này giải thích **file nằm ở đâu và chịu trách nhiệm gì**. Quy tắc thuật toán/ngưỡng nằm trong [Map.md](Map.md); lệnh cài/chạy/test nằm trong [Instruct.md](Instruct.md); thay đổi so với commit 09b0351 nằm trong [Compare.md](Compare.md).

<a id="struct-2"></a>

## 2. Cây thư mục có chú thích

```text
Project_CE/
├── Compare.md                         # So sánh source hiện tại với commit 09b0351
├── Instruct.md                        # Cài đặt, chạy, kiểm thử, build và thu dữ liệu
├── Map.md                             # Ánh xạ năm yêu cầu và bảy tình huống tín hiệu
├── Struct.md                          # Cấu trúc dự án và trách nhiệm từng file
├── .gitignore                         # Bỏ qua dữ liệu/kết quả, cache, venv và build
├── requirements.txt                   # Phiên bản bốn thư viện Python trực tiếp
├── calibration_config.json            # Cấu hình hardware, gate, model và bộ lọc
│
├── generate_fake_data.py              # CLI tạo raw frame mô phỏng và truth riêng
├── serial_logger.py                   # CLI thu frame qua serial, kiểm ACK và lưu chứng cứ
├── signal_processing.py               # CLI kiểm schema hoặc xử lý raw frame bằng Python
│
├── nir_pipeline/                      # Thư viện Python thực thi pipeline và thuật toán
│   ├── __init__.py                    # Khai báo package và phiên bản 3.1.0
│   ├── config.py                      # Mặc định và kiểm tra cấu hình chặt
│   ├── schema.py                      # Parser CSV frame, kiểu dữ liệu, metadata/order/clock
│   ├── acquisition.py                 # Kiểm capture manifest, raw-prefix và quarantine
│   ├── core.py                        # Gate, Hampel theo nhóm, QC và quyết định frame/nhóm
│   ├── signals.py                     # Chia đoạn liên tục, Hampel, Theil–Sen, MA và SG
│   ├── simulation.py                  # 19 kịch bản frame và fixture hiệu chỉnh nhiệt
│   ├── models.py                      # Fit model nhiệt hoặc tạo đối chứng quang sạch
│   ├── mains.py                       # Parser burst, mô phỏng, hồi quy hài và tổng hợp pha
│   ├── output_schema.py               # Header CSV đầu ra ổn định kể cả khi không có dòng
│   ├── provenance.py                  # Ghi CSV/JSON, SHA-256, môi trường và định danh mã
│   └── runner.py                      # Điều phối luồng frame, ghi output/manifest và vẽ plot
│
├── scripts/                           # CLI bổ trợ cho đánh giá, đặc trưng và ADC burst
│   ├── compare_filters.py             # So none/MA3/SG5 với truth trên cùng tập điểm
│   ├── characterize_signal.py         # Tạo config model nhiệt hoặc đối chứng sạch
│   ├── capture_mains.py               # Thu raw ADC burst theo kênh/pha qua serial
│   └── process_mains.py               # Mô phỏng hoặc xử lý burst 50/100/150 Hz
│
├── schemas/                           # Hợp đồng dữ liệu và danh mục mã QC
│   ├── columns.json                   # Danh sách cột v1, v2 và frame wire v2
│   ├── raw_v2.schema.json             # JSON Schema mô tả một record raw v2 đã có kiểu
│   └── qc_registry.json               # Version và tên cờ record/frame/nhóm
│
├── firmware/                          # Mã firmware và cấu hình biên dịch ESP32-S3
│   ├── platformio.ini                 # Platform, board, framework và build flags USB
│   ├── include/
│   │   ├── board_config.h             # GPIO, địa chỉ I²C và settling đề xuất
│   │   ├── columns.h                  # Header 33 cột frame do firmware xuất
│   │   ├── protocol.h                 # MODE MEAS: request/ACK, state machine, frame
│   │   └── burst_protocol.h           # BURST: request/ACK, timing, pha và raw 9 cột
│   ├── src/
│   │   └── main.cpp                   # Driver cảm biến/LED, setup và vòng lặp thiết bị
│   └── test/
│       └── native/
│           ├── protocol_test.cpp      # Test controller frame với hardware giả
│           └── burst_test.cpp         # Test controller burst với hardware giả
│
├── tests/                             # Kiểm thử Python dùng unittest
│   ├── test_pipeline.py               # Schema/config/gate/lọc/QC/output và native frame
│   ├── test_logger.py                 # Thu frame, ACK/STOP, metadata, boot và hash
│   └── test_mapping.py                # Model, bảy tình huống, burst và native burst
│
└── .github/
    └── workflows/
        └── tests.yml                  # CI Python, smoke flows và build firmware
```

<a id="struct-3"></a>

## 3. Điểm vào và quan hệ giữa các module

<a id="struct-3-1"></a>

### 3.1. Luồng frame thông thường

```text
Nguồn thật: firmware/src/main.cpp + include/protocol.h
    → serial_logger.py → raw frame v2 + wire/quarantine/capture manifest

Nguồn mô phỏng: generate_fake_data.py → nir_pipeline/simulation.py
    → raw frame v2 + truth/simulation sidecar riêng

Raw frame → signal_processing.py → nir_pipeline/runner.py
    → config.py: đọc/kiểm config
    → schema.py: kiểm CSV, metadata và thứ tự
    → acquisition.py: kiểm capture sidecar nếu có
    → core.py: gate, detector và quyết định QC
        → signals.py: chia đoạn, Hampel, Theil–Sen, MA/SG
    → output_schema.py + provenance.py: ghi CSV/config/manifest
    → plot_signals() trong runner.py khi bật --plots
```

`core.py::physical_gate()` tính D/I, gate và bù nhiệt có điều kiện; `detect_group()` tạo mask xung; `summarize_group()` tính ứng viên lọc và QC từ quan sát chưa làm mượt, rồi gắn quyết định cuối. `process_records()` điều phối các lượt nhóm liên tiếp và liên hệ dòng lỗi. Truth không được runner dùng để quyết định QC.

Trong `schema.py`, `parse_record()` kiểm một dòng; `RecordValidator` giữ trạng thái metadata/order/boot qua các dòng; `read_csv()` trả record hợp lệ và quarantine. Trong logger, `RequestClient` dùng chung cho hai kiểu capture để ghép request/ACK, còn `capture()` của từng CLI quản lý bộ dữ liệu riêng.

<a id="struct-3-2"></a>

### 3.2. Model và công cụ đánh giá

```text
Raw frame có điều kiện quang được kiểm soát
    → scripts/characterize_signal.py → nir_pipeline/models.py::characterize()
    → config model mới + .fit.json → dùng trong luồng frame

Config + simulator + dải seed
    → scripts/compare_filters.py::compare()
    → core.py / signals.py + truth
    → metrics.csv + summary.json
```

`models.py` chỉ fit hệ số nhiệt hoặc baseline quang, không dự đoán glucose. `compare_filters.py` đánh giá none/MA3/SG5 trên cùng tập điểm hỗ trợ và mask. Điều kiện fit, trạng thái TRIAL/EMPIRICAL và cách diễn giải benchmark nằm trong Map và Compare.

<a id="struct-3-3"></a>

### 3.3. Luồng ADC burst riêng

```text
firmware/src/main.cpp + include/burst_protocol.h
    → scripts/capture_mains.py → raw burst 9 cột + wire/capture manifest

Raw burst hoặc --simulate
    → scripts/process_mains.py → nir_pipeline/mains.py
    → read_bursts() / process_bursts() / harmonic_filter()
    → summarize_phase_triplets()
    → filtered_burst.csv / burst_summary.csv / phase_intensity_summary.csv
      config / manifest / plot tùy chọn
```

`mains.py` định nghĩa `BURST_COLUMNS`, parser, mô phỏng, hồi quy hài và tổng hợp bộ pha. Burst là chẩn đoán ADC riêng, không thay clean dataset full-frame QC. Không truyền CSV frame vào parser burst.

<a id="struct-4"></a>

## 4. Những file phải cập nhật cùng nhau khi sửa hợp đồng

- **Cột frame:** `schema.py` là parser thực thi; `schemas/columns.json` công bố danh sách cột; `raw_v2.schema.json` mô tả record đã chuyển kiểu. Firmware xuất header từ `include/columns.h`; `protocol.h` ghép giá trị; logger thêm giờ host. Khi đổi cột cần rà cả các file này, `output_schema.py` và test.
- **Cột/giao thức burst:** rà `include/burst_protocol.h`, `mains.py`, `capture_mains.py`, `process_mains.py` và test burst. Đây là hợp đồng riêng với frame.
- **Cấu hình/ngưỡng:** `calibration_config.json` là file người chạy truyền vào; `config.py` kiểm kiểu, khóa và giá trị; `core.py`/`signals.py`/`mains.py` thực thi. `schemas/qc_registry.json` khai báo tên cờ và version. Chi tiết điều kiện và điểm metadata chưa đồng bộ được ghi tại Map.
- **Phần cứng:** `board_config.h` tập trung pin/địa chỉ/settling; `platformio.ini` chọn target build; `main.cpp::Sensors` triển khai giao tiếp cảm biến/LED. `setup()` tạo boot/controller và `loop()` điều phối request/thu. `protocol.h` và `burst_protocol.h` giữ logic controller qua interface phần cứng để test được trên máy tính.

JSON Schema không thay parser CSV/order trong Python; source hiện không có bước tự sinh code từ các file schema. `__init__.py` chỉ khai báo package/version. `provenance.py` chứa hàm ghi CSV/JSON, SHA-256, thông tin môi trường và định danh source; nó không ký xác thực dữ liệu.

<a id="struct-5"></a>

## 5. Kiểm thử, CI và thư mục sinh ra

`test_pipeline.py` bao phủ schema/config/gate/lọc/QC/output và native frame; `test_logger.py` dùng transport giả để kiểm capture frame; `test_mapping.py` kiểm bảy tình huống, model, burst và native burst. Hai file C++ ở `firmware/test/native` dùng hardware giả và được test Python gọi biên dịch/chạy bằng g++.

`.github/workflows/tests.yml` có job Python với unittest/smoke flows và job build firmware. `requirements.txt` pin dependency Python trực tiếp; PlatformIO cài riêng cho firmware. Cách chạy và điều kiện skip native test nằm trong Instruct.

Cây source sạch không chứa `.venv/`, `data/`, `output/`, `firmware/.pio/` hoặc cache bytecode. Chúng sinh khi cài/chạy và được `.gitignore` loại khỏi version control. `data/` giữ raw/truth/sidecar; `output/` giữ kết quả/config/model/manifest/plot. Ignored không đồng nghĩa đã sao lưu.
