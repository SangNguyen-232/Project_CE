# Cẩm nang vận hành và tái lập

Chạy từ gốc repository trong shell đã kích hoạt `.venv`. Mọi ví dụ dùng **đường dẫn mới**; đổi tên lần chạy nếu raw, sidecar hoặc thư mục output đã tồn tại. Các kết quả cục bộ trước đây đã được dọn, cần chạy lại để đối chiếu.

Mục 1–4 phục vụ [bốn yêu cầu Simulation-First](../README.md#bon-yeu-cau), chưa cần thiết bị. Mục 5 chuẩn bị cho giai đoạn tích hợp sau. Công thức tại [SPECIFICATIONS.md](SPECIFICATIONS.md), tiêu chí/schema nghiên cứu tại [RESEARCH.md](RESEARCH.md), danh mục tệp tại [ARCHITECTURE.md](ARCHITECTURE.md#outputs), số liệu tham chiếu tại [DEFENSE_GUIDE.md](DEFENSE_GUIDE.md).

<a id="instruct-1"></a>

## 1. Môi trường

Runtime tham chiếu Python 3.11.7, dependencies ghim trong [requirements.txt](../requirements.txt). Cần `g++` C++17 cho hai test native.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

<a id="instruct-2"></a>

## 2. Workspace

Mở [Project_CE.code-workspace](../Project_CE.code-workspace) qua **File → Open Workspace from File…** để dùng root Python và `firmware/`. Terminal của các ví dụ dưới ở root.

<a id="instruct-3"></a>

## 3. Kiểm thử

```bash
python -m unittest discover -s tests -v
```

Lần đối chiếu 22/10/2026 đạt **87 bài, không skip**, gồm hai bài native dùng phần cứng giả. Thiếu `g++` có thể gây skip; phải đọc và báo đúng kết quả. Thông báo STOP lỗi hoặc `Use a new output directory` trong bài giả lập lỗi vẫn phải đi kèm `ok`, toàn bộ bộ kiểm thử kết thúc `OK`. Phạm vi discovery/demo/firmware CI tại [ARCHITECTURE.md](ARCHITECTURE.md#arch-4); ánh xạ bằng chứng tại [cẩm nang](DEFENSE_GUIDE.md#extended-research-evidence).

<a id="instruct-4"></a>
<a id="demo-frame"></a>

## 4. Các quy trình mô phỏng

### 4.1. Frame và QC

```bash
python generate_fake_data.py --config calibration_config.json \
  --output data/demo/raw.csv --seed 42 --n 30
python signal_processing.py --input data/demo/raw.csv --config calibration_config.json \
  --output output/demo/frame --data-source simulation --plots
```

Đọc `sample_summary.csv`, `clean_dataset.csv`, `signals.png`; exit code 0 chưa có nghĩa mọi cụm `ACCEPTED`. Truth/manifest mô phỏng ở cạnh raw, không truyền truth vào pipeline.

<a id="benchmark"></a>

### 4.2. Benchmark ba phương án

```bash
python scripts/compare_filters.py --config calibration_config.json \
  --output output/demo/filters --seed 1000 --trials 20 --n 60
```

Lệnh này chỉ chạy một tập. [Hợp đồng CLI và chỉ số](RESEARCH.md#comparison-contract) giải thích cách so `none`/MA3/SG5 trên cùng hỗ trợ; số tham chiếu tại [cẩm nang mục 2.4](DEFENSE_GUIDE.md#benchmark-results).

<a id="simulation-study"></a>

### 4.2.1. Development/validation và điều kiện stress

```bash
python scripts/compare_filters.py --config calibration_config.json \
  --output output/research/baseline --seed 1000 --trials 20 --n 60 \
  --validation-seed 2000 --validation-trials 20 --noise-scale 1.0 --correlation 0.3
```

Development dùng seed 1000–1019, validation 2000–2019. Đối chiếu lựa chọn development với `validation.selected_method_from_development`/`selected_method_rmse_mv`; CSV có `split`. `--validation-seed` mới bật validation, `--validation-trials` đứng riêng không bật. Không chọn lại hoặc chỉnh ngưỡng trên validation.

Điều kiện stress riêng, nhiễu cường độ gấp 2 và tương quan giữa kênh 0,8:

```bash
python scripts/compare_filters.py --config calibration_config.json \
  --output output/research/noise2_corr08 --seed 3000 --trials 20 --n 60 \
  --validation-seed 4000 --validation-trials 20 --noise-scale 2.0 --correlation 0.8
```

Kết quả hai điều kiện tại [cẩm nang mục 2.5](DEFENSE_GUIDE.md#validation-results). `correlation` không phải tương quan thời gian; `noise-scale` không thay sàn Hampel/QC. Muốn vẽ điều kiện stress, chạy riêng generator với cùng config/seed/n và các đối số nhiễu, rồi pipeline `--plots`; hỗ trợ riêng MA3 có thể lớn hơn giao benchmark.

<a id="temperature-model"></a>

### 4.3. Mô hình nhiệt

```bash
python generate_fake_data.py --temperature-calibration --output data/demo/temp.csv
python scripts/characterize_signal.py --input data/demo/temp.csv --mode temperature \
  --data-source simulation --same-optical-sample --output output/demo/temp_config.json
python signal_processing.py --input data/demo/temp.csv --config output/demo/temp_config.json \
  --acquisition-config calibration_config.json --output output/demo/temp_run --data-source simulation
```

`--acquisition-config` khai báo config lúc thu khi phân tích lại với cùng phần cứng. Fixture tạo profile `TRIAL`; [điều kiện fit/sử dụng](SPECIFICATIONS.md#temperature) quy định miền nhiệt và nguồn dữ liệu.

<a id="optical-reference"></a>

### 4.4. Đối chứng quang

```bash
python generate_fake_data.py --fixed-optics --scenarios stable --output data/demo/clean.csv
python scripts/characterize_signal.py --input data/demo/clean.csv --mode optical-reference \
  --data-source simulation --same-optical-sample --output output/demo/optical_config.json
python generate_fake_data.py --fixed-optics --config output/demo/optical_config.json \
  --scenarios stable dirty_cuvette --output data/demo/dirty.csv
python signal_processing.py --input data/demo/dirty.csv --config output/demo/optical_config.json \
  --output output/demo/optical_run --data-source simulation
```

So sánh cụm `stable`/`dirty_cuvette` và cờ `OPTICAL_BASELINE_DEVIATION:λ`. Baseline phải cùng mẫu/nồng độ/điều kiện quang theo [đặc tả](SPECIFICATIONS.md#optical-reference).

<a id="demo-mains"></a>

### 4.5. Burst điều hòa

```bash
python scripts/process_mains.py --simulate --data-source simulation --spike \
  --output output/demo/mains --plots
```

Đọc `burst_summary.csv`, `phase_intensity_summary.csv`, `filtered_burst.csv`, `mains.png`. Nhánh này dùng CSV burst riêng, không nhận frame 2 Hz.

<a id="extended-research"></a>

### 4.6. Năm lệnh nghiên cứu mở rộng

Đặt đối số chung (`--config/output/seed/trials/n`) **trước tên lệnh con**. Bốn lệnh mô phỏng lưu metrics/báo cáo, không tự giữ raw/truth/config/đồ thị; lưu riêng mã/config và các bằng chứng cần thiết. Ý nghĩa đầu ra tại [RESEARCH.md](RESEARCH.md#research-outputs).

#### 4.6.1. Mười bốn cấu hình và validation đổi mô hình

```bash
python scripts/research_study.py --config calibration_config.json \
  --output output/research_ext/run01/filters --seed 1000 --trials 20 --n 60 \
  filters --validation-seed 2000 --min-support 0.85 --dynamic-limit 1.5
```

Đọc `development.recommended`, `validation.selected_from_development`, `selected_metrics`. Truyền rõ `--n 60` vì công cụ ép tối thiểu 60 nhưng báo cáo n yêu cầu; validation có cùng số trial, không có `--validation-trials`. Thiết kế và tiêu chí tại [RESEARCH.md](RESEARCH.md#extended-filters), kết quả tại [cẩm nang](DEFENSE_GUIDE.md#extended-research-results).

#### 4.6.2. Quét biên độ lỗi

```bash
python scripts/research_study.py --config calibration_config.json \
  --output output/research_ext/run01/fault-sweep --seed 1000 --trials 20 --n 30 \
  fault-sweep
```

Đọc `curve`, `crossings`, `group_flags` theo [định nghĩa phát hiện/Wilson](RESEARCH.md#fault-sweep). Thu hẹp bằng `fault-sweep --faults spike step weak_1050`.

#### 4.6.3. Quét ngưỡng QC

```bash
python scripts/research_study.py --config calibration_config.json \
  --output output/research_ext/run01/threshold-sweep --seed 1000 --trials 20 --n 30 \
  threshold-sweep
```

Đọc TPR/FPR, khoảng tin cậy và tỷ lệ loại frame âm theo [panel/ngưỡng](RESEARCH.md#threshold-sweep). Thu hẹp bằng `threshold-sweep --params group_qc.max_cv_percent hampel.k`. Chọn trên development rồi chạy riêng bằng seed mới để xác nhận; lệnh này chưa tự tách validation.

#### 4.6.4. Ablation

```bash
python scripts/research_study.py --config calibration_config.json \
  --output output/research_ext/run01/ablation --seed 1000 --trials 20 --n 30 \
  ablation
```

Đọc cùng lúc RMSE, tỷ lệ giữ và tỷ lệ nhiễm. Các bước có hỗ trợ riêng, chưa áp dụng toàn bộ QC cụm; giữ config mặc định khi tái lập. Chi tiết tại [RESEARCH.md](RESEARCH.md#ablation).

#### 4.6.5. Ước lượng ngưỡng kênh và phân tích lại

Tạo fixture mô phỏng và xem QC trước:

```bash
python generate_fake_data.py --config calibration_config.json \
  --output data/research_ext/run01/stable.csv --seed 42 --n 30 --fixed-optics --scenarios stable
python signal_processing.py --input data/research_ext/run01/stable.csv \
  --config calibration_config.json --output output/research_ext/run01/stable_qc \
  --data-source simulation --plots
```

Kiểm tra không có bản ghi cách ly, nhóm `SIM_01_S_00_stable` đạt `ACCEPTED`, raw/telemetry ổn định, rồi chạy:

```bash
python scripts/research_study.py --config calibration_config.json \
  --output output/research_ext/run01/channel-thresholds \
  channel-thresholds --input data/research_ext/run01/stable.csv \
  --sample SIM_01_S_00_stable --data-source simulation
```

Đọc `config_proposed.json`, `summary.json`; trạng thái vẫn thử nghiệm. Nhánh này chưa tự kiểm tra QC/capture và chưa lưu hash/môi trường/mã; giữ riêng bằng chứng theo [hợp đồng ngưỡng kênh](RESEARCH.md#channel-thresholds). Với dữ liệu thật phải dùng raw/ID/nguồn thực, không đổi nhãn nguồn của fixture.

Thử phân tích lại cùng raw, khai báo đúng config lúc thu:

```bash
python signal_processing.py --input data/research_ext/run01/stable.csv \
  --config output/research_ext/run01/channel-thresholds/config_proposed.json \
  --acquisition-config calibration_config.json \
  --output output/research_ext/run01/channel_reanalysis --data-source simulation --plots
```

Giữ phần cứng giống hệt khi dùng `--acquisition-config`; config mới đã đổi version. Đồ thị ở lệnh pipeline chưa phải so sánh trực quan 14 ứng viên.

<a id="instruct-5"></a>

## 5. Giai đoạn sau: tích hợp phần cứng

Cần xác nhận bo, OPT101, LED/driver, bố trí quang và đủ ADS1115/TMP117/TSL2591. `Sensors::ready()` kiểm tra ba cảm biến; chỉ cắm USB hoặc nhận `HELLO` chưa xác nhận đường quang sẵn sàng. GPIO/I2C đề xuất ở [board_config.h](../firmware/include/board_config.h): SDA11, SCL12, ADS `0x48`, TMP `0x49`, TSL `0x29`; đối chiếu mạch thực trước khi dùng.

### 5.1. Build và nạp

Kiểm tra target/GPIO/flash/USB trong board config và [platformio.ini](../firmware/platformio.ini), rồi build bằng đúng interpreter:

```bash
python -m pip install platformio==6.1.18
python -m platformio --version
python -m platformio run -d firmware
```

Đóng các serial monitor/logger khác, thay cổng thực và upload:

```bash
python -m platformio run -d firmware --target upload --upload-port /dev/ttyACM0
```

Build thành công chỉ xác nhận compile; upload cần kết quả thành công riêng. Lỗi kết nối cần kiểm tra cổng và bootloader đúng bo; thao tác BOOT/EN theo [Espressif](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/boot-mode-selection.html), kiểm tra lại cổng sau USB nhận diện lại, rồi reset về chế độ ứng dụng. Nếu gọi nhầm Core, dùng [hướng dẫn nhiều PlatformIO Core](https://docs.platformio.org/en/latest/core/installation/troubleshooting.html#multiple-platformio-cores-in-a-system).

### 5.2. Frame qua Serial

Dùng session/sample ID mới và cổng thực:

```bash
python serial_logger.py --list-ports
python serial_logger.py --port /dev/ttyACM0 --baud 115200 \
  --session SES_001 --sample SMP_001 --batch B_001 --cuvette C_001 \
  --sample-type STANDARD --reps 30 --config calibration_config.json --output data/real/raw.csv && \
python signal_processing.py --input data/real/raw.csv --config calibration_config.json \
  --output output/real/frame --data-source real --plots
```

`&&` chỉ chạy xử lý sau thu thành công. Logger dùng REQ/ACK `HELLO 2` → SET → MODE MEAS → START → STOP; cadence phải khớp config. Native USB CDC là mặc định, cầu UART dùng `--uart`. Giữ [wire/manifest/sidecar](ARCHITECTURE.md#arch-3), kiểm tra STOP đã ACK. Mô hình nhiệt/quang bật cho dữ liệu thật phải `EMPIRICAL`.

### 5.3. Burst qua Serial

Ví dụ ba pha kênh 940, 500 điểm/pha:

```bash
python scripts/capture_mains.py --port /dev/ttyACM0 --baud 115200 \
  --channels 940 --phases DARK_PRE ON DARK_POST --samples 500 --period-us 2000 \
  --session SES_B001 --sample SMP_B001 --config calibration_config.json --output data/real/burst.csv && \
python scripts/process_mains.py --input data/real/burst.csv --config calibration_config.json \
  --output output/real/burst --data-source real --plots
```

Ưu tiên CDC; `--uart` cần baud ≥921600. Không thu frame/burst đồng thời; không phân tích capture `FAILED` hoặc 0 mẫu. Phân biệt tốc độ ADC và nhịp timestamp theo [đặc tả burst](SPECIFICATIONS.md#mains).

<a id="instruct-6"></a>

## 6. Xử lý sự cố

- **Output đã tồn tại:** đổi đường dẫn lần chạy, kể cả sidecar của lần thất bại; không xóa raw chỉ để vượt kiểm tra.
- **`REMEASURE`/tập sạch rỗng:** đọc `sample_summary.csv`, `rejected_log.csv`, đối chiếu [QC](SPECIFICATIONS.md#group-qc). Exit code 0 không thay quyết định cụm.
- **CLI nghiên cứu không nhận đối số:** đặt đối số chung trước lệnh con; không có `--plots`, `--validation-trials`, `--noise-model` ở CLI này. Seed development/validation phải không giao; chi tiết [CLI](RESEARCH.md#research-cli).
- **Tên `median5` không hợp lệ trong config:** tên ứng viên nghiên cứu chưa phải `filter.method` vận hành. Giữ giá trị được validator chấp nhận.
- **`mean signal ... < 3x weak_min`:** kiểm tra mức quang/driver, đặc biệt 1050 nm, trước khi đề xuất ngưỡng. `CONFIG_MISMATCH` sau đổi version: dùng đúng `--acquisition-config` khi phân tích lại và giữ phần cứng giống hệt.
- **Native test skip/IntelliSense:** cài `g++` C++17; mở workspace và rebuild index PlatformIO nếu extension hỗ trợ.
- **Serial permission/timeout/NO ACK:** kiểm tra quyền cổng, cáp, CDC/UART, baud và công cụ đang giữ cổng. STOP chưa ACK thì không báo phiên thu hoàn chỉnh; giữ wire/manifest.
- **Upload `No serial data received`:** theo mục 5.1. `REQUEST_TOO_LONG` sau HELLO: đóng monitor, reset về ứng dụng, thử lại bằng đường dẫn mới; chưa đủ bằng chứng quy lỗi cho cảm biến.
- **`BURST_HARDWARE_NOT_READY`:** kiểm tra đủ ba cảm biến, nguồn/I2C/cấu hình; USB đơn thuần chưa đủ thu thật. Thiếu `raw.csv` sau lỗi logger: sửa lỗi thu trước, không tạo CSV giả hoặc chạy xử lý trên file chưa có.
- **Burst incomplete/STOP/hash mismatch:** đọc `.capture.json`, giữ hồ sơ lỗi, thu lại vào đường dẫn mới. Burst không nhận dạng/residual cao: kiểm tra timestamp/gap/số chu kỳ/tần số mô hình, không đưa CSV frame vào CLI burst.
