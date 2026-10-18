# Cài đặt, chạy và kiểm thử dự án từ GitHub

<a id="instruct-1"></a>

## 1. Phạm vi và điều kiện ban đầu

Giả định toàn bộ source hiện tại đã được commit/push lên `SangNguyen-232/Project_CE`. Bản clone sạch có source/config/schema/test/CI và bốn tài liệu; chưa có dữ liệu/kết quả, binary hoặc môi trường Python. Các lệnh bên dưới tự tạo phần cần dùng.

Tài liệu này tập trung **thao tác cài/chạy/test và đọc kết quả**. Quy tắc/ngưỡng/model xem [Map.md](Map.md); thay đổi và số liệu benchmark xem [Compare.md](Compare.md); cây source xem [Struct.md](Struct.md). Phần mềm hiện tại `3.1.0`, config `3.1.0-mapping-trial`, frame/protocol v2 và burst protocol 1.

Các lệnh chính dưới đây dùng Bash trên Linux, WSL hoặc macOS và chạy tại **thư mục gốc Project_CE**. Mô phỏng và kiểm thử Python không cần board. Thu thật cần firmware đúng giao thức cùng ESP32-S3/ADS1115/OPT101/TMP117/TSL2591 đã lắp và xác minh.

<a id="instruct-2"></a>

## 2. Chuẩn bị công cụ, clone và tạo môi trường

### Bước 1 — Cài công cụ hệ thống

Cần Git, Python 3.11 kèm pip/venv và trình biên dịch `g++` hỗ trợ C++17 nếu muốn chạy đầy đủ hai test native. Trên Ubuntu/Debian có Python 3.11 trong nguồn gói đang dùng:

```bash
sudo apt update
sudo apt install git python3.11 python3.11-venv python3-pip g++
git --version
python3.11 --version
g++ --version
```

Nếu bản phân phối không cung cấp `python3.11`, cài Python 3.11 bằng bộ cài/trình quản lý môi trường của hệ điều hành trước khi tiếp tục; không tự thay bằng phiên bản khác rồi coi đã kiểm tương thích. macOS cần Python 3.11 và command-line developer tools có `g++` tương thích. Windows có thể dùng WSL với quy trình trên; nếu chạy PowerShell trực tiếp, dùng `py -3.11 -m venv .venv` và `.\.venv\Scripts\Activate.ps1`, rồi chạy các CLI Python tương tự. Compiler native phải xuất hiện dưới tên `g++` trong PATH; thiếu compiler thì hai test sẽ **skip**, không phải đã xác nhận firmware.

Môi trường đã kiểm: Python 3.11.7, numpy 1.26.4, scipy 1.11.4, matplotlib 3.9.4, pyserial 3.5. `requirements.txt` pin dependency trực tiếp; không cần pandas, scikit-learn, Jupyter hoặc dịch vụ cloud để chạy core.

### Bước 2 — Clone đúng repository

```bash
git clone https://github.com/SangNguyen-232/Project_CE.git
cd Project_CE
git status --short
git rev-parse HEAD
```

Nếu repo yêu cầu quyền truy cập, đăng nhập bằng cơ chế GitHub của bạn hoặc dùng SSH đã thiết lập: `git clone git@github.com:SangNguyen-232/Project_CE.git`. Không đặt token vào source/config. Sau clone, `git status --short` nên rỗng. Ghi lại commit để biết chính xác bản đang kiểm. Hướng dẫn này không tự thực hiện commit/push.

Sơ đồ thư mục và chú thích từng file nằm trong [Struct.md](Struct.md).

### Bước 3 — Tạo venv và cài dependency

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -c "import sys,numpy,scipy,matplotlib,serial; print(sys.executable); print(sys.version); print(numpy.__version__,scipy.__version__,matplotlib.__version__,serial.__version__)"
```

`pip check` cần báo `No broken requirements found`; bốn version cần khớp requirements. Mỗi terminal mới phải activate lại venv. Dùng `python -m pip` để chắc pip thuộc đúng interpreter. Không dùng môi trường Python toàn hệ thống đã cài lẫn nhiều thư viện làm chuẩn tái tạo.

Nếu môi trường headless/hạn chế quyền ghi cache Matplotlib, đặt thư mục cache cục bộ cho phiên Bash:

```bash
export MPLCONFIGDIR="${TMPDIR:-/tmp}/project_ce_mpl"
export PYTHONDONTWRITEBYTECODE=1
```

Matplotlib vẽ bằng backend Agg trong source, không cần màn hình đồ họa. Biến thứ hai chỉ giúp tránh tạo bytecode, không bắt buộc cho thuật toán.

<a id="instruct-3"></a>

## 3. Chạy kiểm thử trước khi dùng

### Bước 4 — Chạy đủ bộ test

```bash
python -m unittest discover -s tests -v
```

Bản hiện tại có **69 test**; lần kiểm đã ghi nhận là `Ran 69 tests ... OK`, không skip khi có g++. Phân loại trách nhiệm ba file test nằm trong Struct.

Hai test native tự biên dịch/chạy C++17 trong thư mục tạm rồi đưa output qua parser Python. Chúng không đòi PlatformIO, không kết nối cảm biến hoặc nạp firmware. Dòng log STOP bị từ chối trong test cố ý tạo lỗi là bình thường nếu test đó kết thúc `ok`; xem tổng kết cuối, không chỉ một dòng log.

Nếu muốn khoanh vùng lỗi, chạy từng file bằng discovery, ví dụ:

```bash
python -m unittest discover -s tests -p 'test_mapping.py' -v
```

Không dùng `pytest` làm điều kiện bắt buộc; repo dùng unittest. Tiếp tục các demo sau khi test không còn failure/error; ghi rõ mọi test skip.

<a id="instruct-4"></a>

## 4. Demo mô phỏng → xử lý → đọc kết quả

### Bước 5 — Sinh dữ liệu ban đầu sau firmware

```bash
python generate_fake_data.py --output data/core_demo.csv --seed 42 --n 30
```

Generator tự tạo `data/`, xuất ba file:

- `core_demo.csv`: raw v2, 570 frame =19 kịch bản×30 frame, 34 cột.
- `core_demo.truth.csv`: tín hiệu latent, loại lỗi, kênh bị tác động; dành cho đánh giá mô phỏng.
- `core_demo.simulation.json`: seed, giả định, tham số sinh và hash raw/truth/config.

Không sửa truth để thay quyết định QC. Pipeline không đọc truth. Generator từ chối nếu raw **hoặc một trong hai sidecar** đã tồn tại; khi chạy lại dùng tên khác, ví dụ `core_demo_02.csv`.

### Bước 6 — Kiểm schema và chạy pipeline

```bash
python signal_processing.py --input data/core_demo.csv --data-source simulation --validate-only
python signal_processing.py --input data/core_demo.csv --output output/core_demo --data-source simulation --plots
```

Validate cần báo 570 valid/0 invalid. Pipeline tự tạo `output/`, nhưng `output/core_demo` phải chưa tồn tại. Trình tự và điều kiện QC xem [Map, mục 2](Map.md#map-2)–5; ở đây kiểm kết quả của đúng source/config/seed đã chọn.

Kết quả kiểm seed 42/N30/config gốc: 570 processed frame,19 nhóm;215 frame REJECT và 355 KEEP;7 nhóm ACCEPTED;184 dòng clean,386 dòng rejected log,0 invalid. Đây là số liệu để kiểm tái tạo khi giữ nguyên source/config/seed, không phải mục tiêu phải ép dữ liệu thật đạt được. Một nhóm suy giảm ổn định có thể qua QC mặc định vì đối chứng quang chưa bật.

### Bước 7 — Đọc đúng các file đầu ra

1. `manifest.json`: data_source, trạng thái tham số, counts, hash input/config/source/contract/output, môi trường, filter/model và bằng chứng capture. `scientifically_validated=false` là có chủ đích.
2. `sample_summary.csv`: kiểm `group_decision`, `group_qc_flags`, n_raw/n_valid/n_filtered, reject_fraction, detection_coverage, CV/trend theo kênh và xu thế nhiệt.
3. `processed_signal.csv`: mọi frame parse được; raw ON/dark còn nguyên, có D, I raw, I_temperature_corrected, I_input, I_filtered và cờ/quyết định.
4. `clean_dataset.csv`: chỉ frame `accepted_for_analysis=true`, tức có đủ hỗ trợ lọc và nhóm ACCEPTED. Không đồng nghĩa đã đạt xác nhận phần cứng hay kiểm sạch mọi nguyên nhân vật lý.
5. `rejected_log.csv`: mọi frame parse được nhưng không vào tập cuối. Có thể `frame_decision=KEEP` mà vẫn bị loại vì nhóm REMEASURE hoặc thiếu cửa sổ.
6. `invalid_records.csv`: dòng hỏng/duplicate/order/clock/capture bị cách ly, khác với frame bị gate loại. File rỗng vẫn có header.
7. `config_used.json`: snapshot cấu hình phân tích; thêm `acquisition_config_used.json` nếu dùng `--acquisition-config`.
8. `signals.png`: xuất khi có `--plots`; raw xám, tín hiệu lọc xanh, điểm loại đỏ, vùng nhóm REMEASURE có tô nền. Trục x là `run_order`, không phải thời gian đều qua mọi gap.

Các cờ danh sách/dictionary trong CSV là JSON; khi đọc bằng Python dùng `json.loads`, không tách chuỗi tùy tiện. Ô `I_filtered` trống là thiếu hỗ trợ hoặc bị loại, không phải 0 mV. Không nối đường qua ô trống để kết luận dữ liệu liên tục.

Có thể xem tóm tắt mà không cài thêm thư viện:

```bash
python - <<'PY'
import csv, json
from pathlib import Path
out = Path('output/core_demo')
print(json.loads((out/'manifest.json').read_text())['counts'])
with (out/'sample_summary.csv').open(newline='') as f:
    for row in csv.DictReader(f):
        print(row['sample_id'], row['group_decision'], row['group_qc_flags'])
PY
```

**Mã thoát:** CLI frame trả 0 nếu có frame parse được và không có invalid record; trả 1 khi input rỗng, quarantine hoặc lỗi. Nhóm REMEASURE hoặc toàn bộ frame bị gate loại vẫn có thể trả 0 nếu file hợp lệ; luôn đọc counts và group_decision. `--validate-only` chỉ kiểm schema/thứ tự, không chạy gate, model, lọc hoặc kiểm capture sidecar.

### Bước 8 — Khảo sát riêng các tình huống

```bash
python generate_fake_data.py --output data/focus.csv --seed 42 --n 30 --scenarios stable spike_one step_motion weak ambient_light --noise-scale 1 --correlation 0.3
python signal_processing.py --input data/focus.csv --output output/focus --data-source simulation --plots
```

Các tên scenario và tác động được liệt kê đầy đủ trong [Map, mục 3](Map.md#map-3); `python generate_fake_data.py --help` hiển thị các lựa chọn CLI.

`--n` là số frame mỗi nhóm, không phải số mẫu vật lý độc lập. `--noise-scale` phải dương; `--correlation` trong [0,1). `--fixed-optics` giữ cùng mức danh định giữa nhóm để tạo đối chứng có kiểm soát. Chọn số điểm quá ít có thể sinh raw hợp lệ nhưng nhóm không đủ 8 valid/3filtered hoặc đủ độ phủ Hampel. Mô phỏng rung tay/bọt là các nhiễu được lập trình, không phải bản sao đầy đủ cơ chế sinh học hoặc cơ học.

<a id="instruct-5"></a>

## 5. Tái tạo quyết định chọn thuật toán

```bash
python scripts/compare_filters.py --output output/filter_selection --seed 1000 --trials 20 --n 60
python scripts/compare_filters.py --output output/filter_confirmation --seed 5000 --trials 20 --n 60
```

Mỗi thư mục mới chứa `metrics.csv` và `summary.json`. Đọc RMSE cùng `n_common`, số fault phát hiện/loại nhầm và group_decision; ba phương pháp dùng chung mask/hỗ trợ. Số liệu tham chiếu và phạm vi kết luận MA3 nằm trong [Compare, mục 10.1](Compare.md#compare-10-1). Không dùng nhóm REMEASURE chỉ vì RMSE thấp.

Muốn thử config khác, sao chép JSON, đổi `config_version` và giữ đủ khóa; `filter.method` nhận `none`, `moving_average`, `savgol`. Cửa sổ MA/SG phải lẻ≥3, SG order<window. Không tự đổi tên/mất cột CSV. Phân tích lại raw thu bằng version cũ cần chỉ rõ config khi thu và giữ phần hardware giống nhau, ví dụ Bash:

```bash
cp calibration_config.json qc_sg.json
python - <<'PY'
import json
from pathlib import Path
p = Path('qc_sg.json')
cfg = json.loads(p.read_text())
cfg['config_version'] += '-sg'
cfg['filter']['method'] = 'savgol'
p.write_text(json.dumps(cfg, indent=2) + '\n')
PY
python signal_processing.py --input data/core_demo.csv --config qc_sg.json --acquisition-config calibration_config.json --output output/core_sg --data-source simulation
```

`--acquisition-config` chỉ lấy version và đối chiếu hardware của lần thu; không chạy lại thuật toán QC cũ. Giữ file config thu gốc để tái phân tích. `qc_sg.json` là cấu hình tùy chọn do người chạy tạo, không phải dependency còn thiếu khi clone.

<a id="instruct-6"></a>

## 6. Bù nhiệt có hệ số và đối chứng quang

### Bước 9 — Tạo fixture và fit model nhiệt thử

```bash
python generate_fake_data.py --temperature-calibration --output data/temp_cal.csv --seed 42 --n 30
python scripts/characterize_signal.py --input data/temp_cal.csv --mode temperature --data-source simulation --same-optical-sample --output output/temp_config.json
python signal_processing.py --input data/temp_cal.csv --config output/temp_config.json --acquisition-config calibration_config.json --output output/temp_corrected --data-source simulation --plots
```

Tool tạo `temp_config.json`, `temp_config.fit.json` với trạng thái TRIAL, alpha/range/residual và hash nguồn. Kiểm báo cáo fit và các cột raw/corrected/input trong output. `--acquisition-config` chỉ ra config của fixture gốc; không đổi hardware. Số liệu tham chiếu nằm trong [Compare, mục 10.1](Compare.md#compare-10-1).

Muốn fit dữ liệu thật, thu các plateau ổn định cùng mẫu/geometry/drive đúng [Map, mục 7.2](Map.md#map-7-2), kiểm QC và hồ sơ capture, rồi dùng `--data-source real --same-optical-sample` trong characterization. Dùng config mới và `--acquisition-config` gốc để phân tích lại. Profile TRIAL không được dùng với dữ liệu real; EMPIRICAL không tự chứng nhận điều kiện thí nghiệm.

### Bước 10 — Tạo đối chứng sạch và thử suy giảm ổn định

```bash
python generate_fake_data.py --fixed-optics --scenarios stable --output data/clean_optics.csv --seed 42 --n 30
python scripts/characterize_signal.py --input data/clean_optics.csv --mode optical-reference --data-source simulation --same-optical-sample --output output/optical_config.json
python generate_fake_data.py --fixed-optics --config output/optical_config.json --scenarios stable dirty_cuvette bubble_step bubble_transient --output data/optical_cases.csv --seed 42 --n 30
python signal_processing.py --input data/optical_cases.csv --config output/optical_config.json --output output/optical_run --data-source simulation --plots
```

Đọc `optical_config.fit.json`, `optical_reference` trong config và `sample_summary.csv`: fixture trên cho stable ACCEPTED; dirty_cuvette, bubble_step, bubble_transient REMEASURE. Dirty dùng `OPTICAL_BASELINE_DEVIATION`; bubble có thể bị trend/CV chặn mà không nhất thiết mọi trường hợp đều có cùng bộ cờ.

Điều kiện đối chứng sạch ở [Map, mục 7.1](Map.md#map-7-1). Nếu dùng cả hai model, fit nhiệt trước rồi tạo baseline bằng config đã bù. Đối chứng mô phỏng là TRIAL; chưa cấu hình baseline sẽ có OPTICAL_BASELINE_NOT_CONFIGURED dù nhóm ACCEPTED.

<a id="instruct-7"></a>

## 7. Mô phỏng và xử lý 50/100/150 Hz

### Bước 11 — Chạy nhánh burst trong Python

```bash
python scripts/process_mains.py --simulate --data-source simulation --seed 42 --spike --plots --output output/mains_demo
```

Mặc định sinh 9 burst (3 kênh×3 pha),500 Hz,1s/pha, có ba hài/Gaussian và spike khi yêu cầu. Output gồm raw/truth mô phỏng, `filtered_burst.csv`, `burst_summary.csv`, `phase_intensity_summary.csv`, config/manifest và `mains.png` khi có `--plots`.

Đọc `flags`, `decision` và `qualification` ở hai file summary. LIGHT_NOISE riêng không đồng nghĩa REMEASURE nếu hài đã được loại; trend/residual không đạt yêu cầu thu lại. CLI có thể trả 0 khi summary REMEASURE, nên không chỉ kiểm mã thoát. Thiếu/đảo pha có cờ riêng. Qualification ADC_PHASE_DIAGNOSTIC_ONLY_NO_TEMPERATURE_TSL_QC cho biết burst không thay clean dataset full-frame QC.

Thuật toán và điều kiện Nyquist/timing/clipping ở [Map, mục 8.1](Map.md#map-8-1); số liệu fixture ở [Compare, mục 10.1](Compare.md#compare-10-1). Không truyền CSV frame 34 cột vào processor burst 9 cột.

<a id="instruct-8"></a>

## 8. Biên dịch firmware và chuẩn bị thu thật

### Bước 12 — Cài và build PlatformIO

Phần này chỉ cần khi dùng/kiểm firmware; mô phỏng Python có thể hoàn tất trước. Có thể cài trong venv đang activate:

```bash
python -m pip install platformio==6.1.18
platformio --version
platformio run -d firmware
```

Lần đầu cần mạng tải platform/framework/toolchain. Project pin `espressif32@7.0.1`, board `esp32-s3-devkitc-1`, Arduino; driver dùng Wire có trong core. Binary sinh ở `firmware/.pio/`. Lệnh cài Core 6.1.18 khớp CI; phiên bản Core/build đã kiểm local và cảnh báo USB được ghi riêng trong [Compare, mục 10.2](Compare.md#compare-10-2).

Không dùng thành công build để suy rằng board Yolo UNO có cùng flash/pinout với target DevKitC. Trước nạp, đối chiếu schematic/board thật và sửa `platformio.ini`, `firmware/include/board_config.h` nếu cần, rồi build/test lại.

Thông số source hiện tại, **chưa xác minh trên mạch thật**:

- ESP32-S3; SDA/SCL GPIO11/12; ADS1115 địa chỉ 0x48, TMP117 0x49, TSL2591 0x29.
- LED850/940/1050 lần lượt GPIO47/21/48. GPIO chỉ điều khiển driver MOSFET, không cấp trực tiếp dòng LED. Cần pull-down để LED tắt lúc khởi động/mất điều khiển. 50 mA trong config là danh định mạch, không phải dòng đo hoặc vòng điều khiển kín firmware.
- Frame MODE MEAS: ADS AIN0, PGA±2048 mV mặc định, ADC 128 SPS, một conversion/pha, settling 3 ms đề xuất. TSL25X, integration 100 ms mới mỗi frame khi LED tắt. TMP117 no averaging, chu kỳ 125 ms, kiểm data-ready; age xuất là cận trên tuổi dữ liệu.
- Sau ambient, quét 940→850→1050; từng kênh dark-pre→ON→dark-post, chỉ LED tương ứng bật trong ON. Cột CSV vẫn xếp 850/940/1050.
- Host cadence 500 ms; firmware từ chối interval<300 ms và dừng nếu frame chưa xong đúng ngân sách. Config khác cadence cần đổi version và interval host cho khớp.
- USB native TinyUSB: `ARDUINO_USB_MODE=0`, `ARDUINO_USB_CDC_ON_BOOT=1`, tắt CDC reboot bằng `enableReboot(false)`. Không bảo đảm mọi board có hành vi reset giống nhau.

Sau khi đã xác nhận board/pinout và chọn cổng thật, người vận hành có thể nạp:

```bash
platformio run -d firmware -t upload --upload-port /dev/ttyACM0
```

Thay cổng trước chạy; thao tác này ghi firmware lên board. Tài liệu này không tự nạp. Đóng Serial Monitor/ứng dụng khác đang giữ cổng trước khi dùng logger.

### Bước 13 — Kiểm chức năng phần cứng trước thu

1. Kiểm pin/địa chỉ cảm biến/PGA/quy đổi mV, driver và headroom quang của từng LED, đặc biệt 1050 nm.
2. Dùng oscilloscope/logic analyzer xác nhận chỉ một LED bật, dark bao quanh ON, ADC hoàn tất và frame nằm trong interval. Chốt settling bằng đo, không chỉ dùng 3 ms theo source.
3. Thử hai lượt START/STOP, đóng/mở lại CDC; nếu MCU không reset thì boot/order/clock cần tiếp tục. Reset thật phải đổi boot_id.
4. Thử STOP trong các pha, rút cáp, timeout/lỗi I²C; đo LED thực sự tắt. ACK/native test không thay phép kiểm điện này.
5. Đo dark kín, noise floor, mẫu ổn định và perturbation rung/rò sáng/nhiệt có kiểm soát. Chốt ngưỡng trên dữ liệu thật trước khi công bố hiệu quả.

<a id="instruct-9"></a>

## 9. Thu và xử lý frame thật

### Bước 14 — Xác định cổng và thu một nhóm

```bash
python serial_logger.py --list-ports
python serial_logger.py --port /dev/ttyACM0 --session REAL_001 --sample SIGNAL_001 --reps 30 --output data/real_001.csv
python signal_processing.py --input data/real_001.csv --output output/real_001 --data-source real --plots
```

Thay `/dev/ttyACM0` theo kết quả list ports, ví dụ `/dev/ttyUSB0`, `/dev/cu.usbmodem...` hoặc `COM3` trên Windows. Không tự chọn cổng đầu danh sách. Linux báo permission denied thì kiểm quyền nhóm thiết bị, ví dụ quyền `dialout` và đăng nhập lại theo quản trị máy; không chạy cả pipeline bằng sudo để né quyền.

Mặc định logger: baud 115200, batchB, cuvetteC, sample typeSTANDARD, concentration 0, reps 30, interval theo config 500 ms, ACK timeout 3s, idle timeout 15s. Định danh 1–96 ký tự ASCII chữ/số/`_ . -`, không khoảng trắng/dấu hai chấm. Mỗi nhóm thu mới dùng sample ID mới; không tái dùng ID với metadata khác.

Logger mặc định USB CDC, DTR/RTS high. `--uart` giữ hai đường low cho UART bridge; phải kiểm board có reset hay không. `--continuous` dùng REPS0 và thu đến ngắt; Ctrl+C có thể trả 130 và vẫn phải xem STOP/status trong manifest. Nhóm quá dài còn tăng chi phí QC Theil–Sen.

Giao thức host thực hiện: `REQ seq HELLO 2` → SET SESSION/BATCH/SAMPLE/SAMPLE_TYPE/CUVETTE/CONC/PGA_MV/CONFIG_VERSION/REPS/INTERVAL có ACK → MODE MEAS → START có ACK → header 33 cột + dữ liệu → STOP. Host thêm UTC nhận thành 34 cột, không thay timestamp thiết bị.

Thiết bị chưa có RTC: timestamp ISO mốc 1970 là placeholder theo boot, không phải ngày đo thật. Dùng `dev_ts_ms` cho cadence/trend và `host_received_at_utc` cho giờ nhận. `fw_version`, `config_version`, `pga_mv`, boot và metadata phải khớp capture.

### Bước 15 — Giữ đủ hồ sơ và kiểm capture

Với `data/real_001.csv`, logger tạo raw CSV, file `.csv.wire.bin`, manifest có token thời gian dạng `.csv.<token>.manifest.json` và quarantine tương ứng `.invalid_records.csv`. Tên token thay đổi mỗi lần thu. Logger có thể append file raw hiện có sau khi kiểm hợp đồng/order; không sửa/xóa các dòng trước đó. Mỗi lần append có manifest và hash prefix riêng. Không gộp file bằng cách sửa tay bỏ sidecar hoặc đổi header.

Chỉ gọi capture hoàn tất khi manifest `status=COMPLETE`, `stop_acknowledged=true`, số frame đúng kỳ vọng và không có lỗi cần xử lý. STOP không xác nhận có trạng thái STOP_UNVERIFIED; failure có bằng chứng riêng. Lượt xử lý frame tìm sidecar theo tên raw và kiểm raw-prefix/hash quarantine, đưa lỗi capture vào QC nhóm. Không có sidecar vẫn chạy được nhưng mất bằng chứng thu; nhãn real là khai báo người dùng.

Config mặc định chưa bù nhiệt/chưa đối chứng nên xử lý real được. Nếu bật model thì phải là EMPIRICAL có hash nguồn; TRIAL bị từ chối. Không dùng đổi `--data-source` để hợp thức hóa model mô phỏng.

<a id="instruct-10"></a>

## 10. Thu ADC burst thật

Sau khi firmware mới đã được nạp và kiểm timing/USB trên board, chạy:

```bash
python scripts/capture_mains.py --port /dev/ttyACM0 --session MAINS_001 --sample PHASES_001 --samples 500 --period-us 2000 --output data/adc_burst.csv
python scripts/process_mains.py --input data/adc_burst.csv --data-source real --plots --output output/mains_real
```

Mặc định thu đủ 3 kênh×DARK_PRE/ON/DARK_POST,9 pha; tổng thời gian hơn 9s. Có thể chọn `--channels`/`--phases` để chẩn đoán riêng, nhưng thiếu/đảo bộ pha sẽ bị ghi lỗi trong phase summary. Không đồng thời chạy MODE MEAS.

Hợp đồng lệnh BURST và điều kiện timing ở [Map, mục 8.1](Map.md#map-8-1). Capture yêu cầu N=128–2000, period=2000–3000 µs, PGA 2048/4096 và capability `burst_protocol=1 burst_adc_rate_sps=860`; Python kiểm timestamp đọc thực. Không coi cadence đặt trước là cadence đã đo chắc chắn.

Raw burst có 9 cột: `session_id,boot_id,sample_id,channel,phase,dev_ts_us,value_mv,pga_mv,config_version`. Không thêm telemetry frame giả. Capture tạo `.wire.bin`, `.capture.json`; processor kiểm status/STOP/raw hash nếu manifest có mặt. File raw/sidecar/output phải mới, burst không append như logger frame. UART cần `--uart --baud 921600` hoặc cao hơn; CDC được ưu tiên nhưng vẫn có thể fail nếu I²C/USB quá chậm.

Đọc cả burst_summary và phase_intensity_summary. Đủ pha thì tính I trước/sau lọc, kiểm yếu/nền; thiếu pha là INCOMPLETE_PHASE_SET, đảo pha là PHASE_ORDER_INVALID. Dù quyết định ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC, đây vẫn chỉ là chẩn đoán ADC không có QC nhiệt/TSL. Dùng MODE MEAS cho kết quả full-frame QC.

<a id="instruct-11"></a>

## 11. Dữ liệu cũ, xử lý lỗi và chạy lại

CSV của commit 09b0351 là v1,24 cột. Repo hiện không chứa file này; nếu cần lấy bản lịch sử để **kiểm schema**, chạy trong Bash:

```bash
mkdir -p data
git show 09b0351:data/raw_dataset.csv > data/legacy_v1.csv
python signal_processing.py --input data/legacy_v1.csv --data-source simulation --validate-only --schema-version 1
```

Nếu clone shallow thiếu commit, fetch lịch sử trước. Không truyền v1 vào luồng core v2; không tự bịa boot/clock/PGA. Không dùng `--schema-version 1` để lách yêu cầu metadata khi xử lý.

Các lỗi thường gặp và cách xử lý:

- `ModuleNotFoundError`: activate đúng venv, kiểm `python -m pip check`, cài requirements; không cài riêng version ngẫu nhiên.
- Không tìm thấy config/module: quay về thư mục gốc repo hoặc truyền đường dẫn config đầy đủ. Không đổi working directory vào `scripts/` rồi dùng default tương đối.
- `Use a new output directory`/`Refusing to overwrite`: dùng tên mới cho raw và output. Không xóa bằng chứng thu thật chỉ để chạy lại. Generator kiểm cả sidecar nên chỉ đổi tên raw có thể chưa đủ nếu sidecar cùng stem đã tồn tại.
- Header/config/PGA mismatch: kiểm đúng loại CSV34 cột hay burst 9 cột, config khi thu và hardware; không sửa nhãn metadata cho qua QC. Tái phân tích frame dùng `--acquisition-config` khi hardware không đổi.
- Nhóm REMEASURE: đọc flags, ổn định mạch/mẫu rồi thu lại; không tăng cửa sổ để che trend hoặc chỉ nới ngưỡng nhằm lấy nhiều clean.
- `INSUFFICIENT_CONTEXT`/`LOW_FILTER_SUPPORT`: tăng số frame liên tục và tìm nguồn gap/loại; không điền dữ liệu vào ô trống.
- ACK/idle timeout/boot đổi: kiểm firmware/cổng/cáp/board reset; giữ wire/manifest và dùng nhóm mới sau xử lý lỗi.
- Burst Nyquist/jitter/clip/residual lỗi: kiểm tốc độ thực, ADC, headroom và tần số nguồn; tăng tốc/thu lại đúng điều kiện. Không áp harmonic regression lên frame 2 Hz.
- Native test skip: cài `g++` vào PATH rồi chạy lại nếu cần chứng cứ native. PlatformIO build riêng không thay test giao thức.
- Build không tải được gói: kiểm mạng/quyền ghi cache PlatformIO và đúng platform pin; không bỏ build rồi ghi “đã pass”.

<a id="instruct-12"></a>

## 12. CI và trạng thái thư mục sau sử dụng

Sau push/pull_request, kiểm hai job Python và firmware trong tab Actions của repo. Phạm vi workflow nằm trong Struct; kết quả local không chứng minh Actions đã chạy.

`data/`, `output/`, `.venv/`, `__pycache__/`, firmware`.pio/`, log/wire được `.gitignore` loại khỏi version control. Cấu hình thử đặt ở gốc như `qc_sg.json` không tự được ignore: chỉ commit nếu đó là cấu hình có chủ đích được rà soát. Không coi ignored là đã sao lưu; dữ liệu thực và sidecar cần nơi lưu riêng trước khi dọn máy.

Muốn chạy lại toàn quy trình, dùng tên output/raw mới hoặc một bản clone/thư mục thử mới. Repo bàn giao không giữ kết quả chạy; các lệnh phía trên tái tạo chúng. Thoát venv khi xong bằng `deactivate`. Việc cài/chạy/test không đòi push mã hoặc upload dữ liệu lên dịch vụ ngoài.
