# Cẩm nang vận hành và tái lập kết quả

Đây là nơi duy trì lệnh chạy. Công thức/ngưỡng xem [SPECIFICATIONS.md](SPECIFICATIONS.md); kết quả tham chiếu và phạm vi kết luận xem [DEFENSE_GUIDE.md](DEFENSE_GUIDE.md). Chạy từ gốc repository, trong cùng shell đã kích hoạt `.venv`. Dùng đường dẫn mới cho mỗi lần chạy để giữ bằng chứng cũ, kể cả sau lần thu thất bại: sidecar lỗi có thể đã tồn tại dù CSV chưa được tạo.

**Luồng chính hiện tại là Simulation-First:** hoàn thành mục 1–4 trên máy tính để nghiên cứu, so sánh và kiểm chứng thuật toán. Mục 5 là giai đoạn tích hợp phần cứng sau, không phải điều kiện để hoàn thành nghiên cứu mô phỏng. Chỉ cắm bo qua USB chưa đủ điều kiện thu thật; cần lắp và xác nhận phần cứng trước khi chạy các lệnh thu.

<a id="instruct-1"></a>

## 1. Môi trường

Môi trường tham chiếu: Python 3.11.7; dependencies ghim trong [requirements.txt](../requirements.txt). Cần `g++` hỗ trợ C++17 cho hai kiểm thử native. Cài Python 3.11 và trình biên dịch theo hệ điều hành trước khi chạy; tài liệu không mặc định mọi nền tảng đã được kiểm chứng.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

<a id="instruct-2"></a>

## 2. Workspace

Trong VS Code, dùng **File → Open Workspace from File…** và chọn [Project_CE.code-workspace](../Project_CE.code-workspace). Workspace mở cả root Python và project PlatformIO `firmware/`. Kiểm tra terminal đang ở gốc repository trước khi dùng lệnh bên dưới.

<a id="instruct-3"></a>

## 3. Kiểm thử

```bash
python -m unittest discover -s tests -v
```

Mã hiện tại đã chạy đạt **75 kiểm thử** ngày 22/10/2026, gồm hai kiểm thử C++ native khi có `g++`; baseline ngày 21/10/2026 có 72 kiểm thử. Ba kiểm thử bổ sung xác nhận không chọn lại bằng validation, ghi đúng split/điều kiện CLI, và từ chối seed chồng lấn hoặc điều kiện nhiễu không hợp lệ trước khi tạo đầu ra. Thiếu `g++` có thể làm kiểm thử native bị skip; khi báo cáo phải nêu rõ skip thay vì xem như đã kiểm tra firmware. Kiểm thử native dùng phần cứng giả, không cần kết nối bo và không xác nhận mạch thật. Dòng `STOP not acknowledged` trong `test_stop_failure_is_not_reported_as_complete` là lỗi STOP được cố ý giả lập; test đó vẫn phải kết thúc `ok`, toàn bộ bộ kiểm thử kết thúc `OK`.

CI mặc định chạy kiểm thử cùng các demo mô phỏng, kể cả development/validation. Build firmware chỉ chạy qua workflow thủ công với `build_firmware=true`; xem [phạm vi CI](ARCHITECTURE.md#arch-4). Kết quả test cục bộ không tự xác nhận trạng thái một lượt CI trên GitHub.

<a id="instruct-4"></a>
<a id="demo-frame"></a>

## 4. Các quy trình mô phỏng

### 4.1. Frame và tiền xử lý

```bash
python generate_fake_data.py --config calibration_config.json \
  --output data/demo/raw.csv --seed 42 --n 30
python signal_processing.py --input data/demo/raw.csv --config calibration_config.json \
  --output output/demo/frame --data-source simulation --plots
```

Đối chiếu quyết định trong `sample_summary.csv`, điểm xuất trong `clean_dataset.csv` và đồ thị `signals.png`. Danh mục đầy đủ: [đầu ra](ARCHITECTURE.md#outputs). CLI kết thúc thành công không có nghĩa mọi cụm được chấp nhận; phải đọc kết quả QC. Truth và simulation manifest được lưu cạnh raw, không truyền truth vào pipeline.

<a id="benchmark"></a>

### 4.2. So sánh none / MA3 / SG5

```bash
python scripts/compare_filters.py --config calibration_config.json \
  --output output/demo/filters --seed 1000 --trials 20 --n 60
```

Đối chiếu `summary.json` và `metrics.csv` với [benchmark tham chiếu](DEFENSE_GUIDE.md#benchmark-results). Giữ nguyên seed, số frame, cấu hình và phiên bản thư viện khi muốn tái lập số liệu. Lệnh này chưa bật validation; chỉ thêm `--validation-trials` cũng không bật validation.

<a id="simulation-study"></a>

### 4.2.1. Chọn trên development, kiểm chứng trên validation

```bash
python scripts/compare_filters.py --config calibration_config.json \
  --output output/research/baseline --seed 1000 --trials 20 --n 60 \
  --validation-seed 2000 --validation-trials 20 --noise-scale 1.0 --correlation 0.3
```

Development dùng seed 1000–1019 để đề xuất cấu hình lọc; validation dùng 2000–2019 để đánh giá phương án đã chọn. Seed trùng giữa hai tập bị từ chối. `summary.json` ghi `recommended_for_stationary_simulation` từ development, còn `validation.selected_method_from_development` và `validation.selected_method_rmse_mv` ghi đánh giá sau lựa chọn; `metrics.csv` có cột `split`. Cả hai tập vẫn dùng cùng mô hình mô phỏng, chưa phải xác nhận trên phần cứng hoặc trên một mô hình vật lý độc lập.

Nếu `output/research/baseline` đã có kết quả, thay bằng tên mới, chẳng hạn `output/research/baseline_run02`, trước khi chạy; làm tương tự cho thí nghiệm sau. Công cụ không tự đổi tên thư mục hoặc ghi đè. Cần lưu riêng config và mã: benchmark chỉ tạo hai tệp trên, không có `config_used.json`, raw/truth hay đồ thị riêng. Giới hạn đối số và nghĩa từng trường xem [hợp đồng benchmark](SPECIFICATIONS.md#comparison-contract).

Ví dụ thí nghiệm riêng với mức nhiễu gấp 2 và tương quan giữa kênh 0,8:

```bash
python scripts/compare_filters.py --config calibration_config.json \
  --output output/research/noise2_corr08 --seed 3000 --trials 20 --n 60 \
  --validation-seed 4000 --validation-trials 20 --noise-scale 2.0 --correlation 0.8
```

Đây là một điều kiện stress bổ sung, chưa phải khảo sát đầy đủ. Trước mỗi nghiên cứu cần định trước các điều kiện, phương án, ngưỡng và tiêu chí đánh giá. Không chọn lại phương án bằng kết quả validation; khi thay tham số sau đánh giá, dùng một tập kiểm chứng mới. RMSE tổng hợp hiện chỉ xét nhóm `stable`; xem thêm bias, số điểm hỗ trợ, loại nhầm và quyết định cụm theo kịch bản trong `metrics.csv`. MA3 là baseline nghiên cứu, không được coi là tối ưu trước khi so sánh. Quy trình đầy đủ tại [SPECIFICATIONS.md](SPECIFICATIONS.md#simulation-first).

Kết quả tham chiếu ngày 22/10/2026: ở điều kiện mặc định, MA3 có RMSE development 0,292110 mV và validation 0,294416 mV; với `noise-scale=2`, `correlation=0.8`, các giá trị tương ứng là 0,562855 và 0,575064 mV. Cả hai chọn MA3 trên development. Bảng đủ ba phương án, seed và hash ở [cẩm nang bảo vệ](DEFENSE_GUIDE.md#validation-results). Exit code 0 xác nhận chạy xong, không phải validation tự đạt một tiêu chí khoa học.

`correlation` điều khiển tương quan giữa kênh, không phải theo thời gian. `noise-scale` không tự thay sàn Hampel hoặc các ngưỡng QC; xem [mô hình nhiễu](SPECIFICATIONS.md#simulation-noise). Nếu cần quan sát raw/lọc ở điều kiện stress, chạy riêng `generate_fake_data.py` với cùng `--noise-scale`, `--correlation` rồi xử lý bằng `signal_processing.py --plots` như mục 4.1. Cần giữ cùng seed, số frame và config nếu muốn khớp một lần mô phỏng; các điểm MA3 xuất riêng có thể nhiều hơn giao hỗ trợ của benchmark.

<a id="temperature-model"></a>

### 4.3. Mô hình bù nhiệt

```bash
python generate_fake_data.py --temperature-calibration --output data/demo/temp.csv
python scripts/characterize_signal.py --input data/demo/temp.csv --mode temperature \
  --data-source simulation --same-optical-sample --output output/demo/temp_config.json
python signal_processing.py --input data/demo/temp.csv --config output/demo/temp_config.json \
  --acquisition-config calibration_config.json --output output/demo/temp_run --data-source simulation
```

`--acquisition-config` khai báo cấu hình lúc thu để phân tích lại với mô hình mới nhưng cùng phần cứng. Dữ liệu mô phỏng tạo profile `TRIAL`; điều kiện tạo và sử dụng mô hình xem [đặc tả nhiệt](SPECIFICATIONS.md#temperature).

<a id="optical-reference"></a>

### 4.4. Đối chứng quang sạch

```bash
python generate_fake_data.py --fixed-optics --scenarios stable --output data/demo/clean.csv
python scripts/characterize_signal.py --input data/demo/clean.csv --mode optical-reference \
  --data-source simulation --same-optical-sample --output output/demo/optical_config.json
python generate_fake_data.py --fixed-optics --config output/demo/optical_config.json \
  --scenarios stable dirty_cuvette --output data/demo/dirty.csv
python signal_processing.py --input data/demo/dirty.csv --config output/demo/optical_config.json \
  --output output/demo/optical_run --data-source simulation
```

So sánh `stable` và `dirty_cuvette` trong bảng cụm; mẫu suy giảm được gắn `OPTICAL_BASELINE_DEVIATION:λ`. Đối chứng chỉ có ý nghĩa với [cùng mẫu/nồng độ và điều kiện quang](SPECIFICATIONS.md#optical-reference), không dùng baseline tùy tiện giữa các nồng độ.

<a id="demo-mains"></a>

### 4.5. Burst điều hòa

```bash
python scripts/process_mains.py --simulate --data-source simulation --spike \
  --output output/demo/mains --plots
```

Đọc `burst_summary.csv`, `phase_intensity_summary.csv`, `filtered_burst.csv` và `mains.png`. Nhánh này dùng schema burst, không nhận CSV frame 2 Hz.

<a id="instruct-5"></a>

## 5. Giai đoạn sau: tích hợp và thu nhận thật

**Điều kiện trước khi thu:** firmware phải chạy được trên đúng bo, và ADS1115, TMP117, TSL2591 phải được cấp nguồn, nối I2C và cấu hình đúng. [Sensors::ready()](../firmware/src/main.cpp) kiểm tra cả ba cảm biến; thiếu một cảm biến cũng có thể chặn thu. Mặc định hiện tại là SDA GPIO11, SCL GPIO12, địa chỉ ADS `0x48`, TMP `0x49`, TSL `0x29`; đây là cấu hình đề xuất trong [board_config.h](../firmware/include/board_config.h), phải đối chiếu bo và mạch thật. Phép đo quang còn cần OPT101, LED/driver và bố trí mẫu phù hợp.

Nếu mới cắm bo qua USB, dùng các demo ở mục 4 để kiểm chứng phần mềm. `HELLO` trả lời được chỉ xác nhận giao tiếp ứng dụng, chưa xác nhận cảm biến hoặc đường quang sẵn sàng.

### 5.1. Build và nạp firmware

Kiểm tra bo mạch, GPIO, flash và đường USB trong [board_config.h](../firmware/include/board_config.h) và [platformio.ini](../firmware/platformio.ini) trước khi nạp. Compile target hiện tại chưa xác nhận tương đương phần cứng thực.

```bash
python -m pip install platformio==6.1.18
python -m platformio --version
python -m platformio run -d firmware
```

Lệnh `python -m platformio` dùng Core của đúng interpreter `.venv`, giúp tránh gọi nhầm một Core khác trên PATH. Nếu có cảnh báo `Obsolete PIO Core`, kiểm tra các bản đang dùng; không cần gỡ môi trường khác để thử lại. Xem [hướng dẫn nhiều Core](https://docs.platformio.org/en/latest/core/installation/troubleshooting.html#multiple-platformio-cores-in-a-system).

Sau khi build thành công, đóng các serial monitor/logger khác rồi nạp qua cổng thực:

```bash
python -m platformio run -d firmware --target upload --upload-port /dev/ttyACM0
```

`[SUCCESS]` của build chỉ xác nhận tạo được firmware. Chỉ báo nạp thành công khi lệnh upload cũng kết thúc thành công. Nếu `Failed to connect ... No serial data received`, kiểm tra đúng cổng và chế độ bootloader; với bo có nút BOOT/EN tương ứng, giữ BOOT, nhấn–thả EN/RESET rồi thả BOOT, kiểm tra lại cổng sau khi USB nhận diện lại và thử upload. Sau nạp, thả BOOT và reset về chế độ chạy ứng dụng. Thực hiện theo hướng dẫn đúng bo; xem [Espressif: Boot Mode Selection](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/boot-mode-selection.html) và [Troubleshooting](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/troubleshooting.html).

### 5.2. Frame qua Serial

Thay `/dev/ttyACM0` bằng cổng thực, dùng session/sample ID mới cho lần đo mới:

```bash
python serial_logger.py --list-ports
python serial_logger.py --port /dev/ttyACM0 --baud 115200 \
  --session SES_001 --sample SMP_001 --batch B_001 --cuvette C_001 \
  --sample-type STANDARD --reps 30 --config calibration_config.json --output data/real/raw.csv && \
python signal_processing.py --input data/real/raw.csv --config calibration_config.json \
  --output output/real/frame --data-source real --plots
```

Logger dùng `HELLO 2`, các lệnh `SET`, `MODE MEAS`, `START` và `STOP` qua REQ/ACK. Dấu `&&` chỉ chạy xử lý nếu lệnh thu trả về thành công. Chu kỳ mặc định phải khớp config. Native USB CDC là mặc định; cầu UART dùng thêm `--uart`. Giữ cả [wire, manifest và sidecar](ARCHITECTURE.md#arch-3); kiểm tra trạng thái phiên thu và ACK STOP. Khi bật mô hình nhiệt/quang trên dữ liệu thật, profile phải là `EMPIRICAL`.

### 5.3. Burst qua Serial

Ví dụ thu ba pha ở riêng kênh 940, với 500 điểm/pha:

```bash
python scripts/capture_mains.py --port /dev/ttyACM0 --baud 115200 \
  --channels 940 --phases DARK_PRE ON DARK_POST --samples 500 --period-us 2000 \
  --session SES_B001 --sample SMP_B001 --config calibration_config.json --output data/real/burst.csv && \
python scripts/process_mains.py --input data/real/burst.csv --config calibration_config.json \
  --output output/real/burst --data-source real --plots
```

Burst ưu tiên native USB CDC; nếu dùng `--uart`, CLI yêu cầu baud ít nhất 921600. Phân biệt tốc độ ADC và timestamp quan sát theo [đặc tả burst](SPECIFICATIONS.md#mains). Không chạy frame và burst đồng thời. `BURST_HARDWARE_NOT_READY` là lỗi khởi tạo/kiểm tra phần cứng, chưa phải lỗi thuật toán lọc; kiểm tra mục điều kiện trước khi thu. Không phân tích burst có `status=FAILED` hoặc `samples=0`.

<a id="instruct-6"></a>

## 6. Xử lý sự cố

| Hiện tượng | Kiểm tra và xử lý |
| :--- | :--- |
| Serial `Permission denied` | Kiểm tra quyền truy cập cổng theo hệ điều hành; trên Linux kiểm tra nhóm sở hữu thiết bị và quyền của tài khoản |
| NO ACK / timeout / STOP chưa xác nhận | Kiểm tra cáp dữ liệu, cổng, transport CDC/UART và baud; giữ wire/manifest, không báo phiên thu hoàn chỉnh khi STOP chưa được xác nhận |
| Upload `No serial data received` | Build có thể đã đạt nhưng chưa nạp được; kiểm tra cổng, công cụ đang giữ cổng và chế độ BOOT/RESET theo mục 5.1 |
| `HELLO 2` timeout và wire có `REQUEST_TOO_LONG` | Parser firmware đã gặp dòng quá dài; chưa đủ bằng chứng quy lỗi cho cảm biến. Sau khi đóng các công cụ Serial, reset về chế độ ứng dụng để bắt đầu phiên mới rồi thử lại với đường dẫn mới |
| `BURST_HARDWARE_NOT_READY` | Kiểm tra đủ ADS1115/TMP117/TSL2591, nguồn, SDA/SCL, địa chỉ và cấu hình; bo chỉ cắm USB chưa thể thu thật |
| Không có `raw.csv` sau lỗi logger | Sửa lỗi thu trước; thiếu file là hệ quả. Không chạy riêng bước xử lý, không tạo CSV giả để vượt qua lỗi |
| `Burst capture incomplete, STOP unverified or raw hash mismatch` | Đây là thông báo chung cho nhiều tình trạng; đọc `.capture.json` để biết trạng thái, số mẫu và ACK STOP thực tế. Giữ hồ sơ lỗi, dùng đường dẫn mới khi thu lại |
| Native test bị skip | Cài `g++` C++17 và chạy lại kiểm thử native |
| IntelliSense báo lỗi include | Mở workspace; dùng `PlatformIO: Rebuild C/C++ Project Index` nếu extension hỗ trợ |
| Thư mục đầu ra đã tồn tại | Chọn đường dẫn lần chạy mới; không xóa raw để né kiểm tra ghi đè |
| `REMEASURE` hoặc tập sạch rỗng | Đọc cờ trong `sample_summary.csv`/`rejected_log.csv`, đối chiếu [QC](SPECIFICATIONS.md#group-qc); kiểm tra bố trí quang, cuvette, ổn định nguồn/nhiệt và cảm biến theo lý do cụ thể |
| Burst không nhận dạng được / residual cao | Kiểm tra timestamp, gap, số chu kỳ và tần số không được mô hình hóa; không đưa CSV frame vào CLI burst |
