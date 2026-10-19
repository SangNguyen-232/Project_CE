# Cài đặt, chạy, thu dữ liệu và kiểm thử dự án

<a id="instruct-1"></a>

## 1. Phạm vi và điều kiện ban đầu

Đối chiếu working tree ngày **19/10/2026**, gồm các sửa đổi chưa commit. Repository đang cấu hình remote `git@github.com:SangNguyen-232/Project_CE.git`; tài liệu này **không giả định working tree đã được commit/push**. Clone từ remote chỉ lấy các commit đã có trên remote, có thể khác bản đang rà soát. Nếu dùng checkout hiện có, bắt đầu từ bước tạo/kích hoạt môi trường; không clone đè thư mục đang làm việc.

Cây dự án hiện có source/config/schema/test/CI và năm file tài liệu, gồm [Anh_xa_proposal.md](Anh_xa_proposal.md). Dữ liệu/kết quả, binary và môi trường Python do người chạy tạo; các lệnh dưới đây không cần dữ liệu đã lưu sẵn. Bản Proposal gốc không có trong repository.

Tài liệu này tập trung **thao tác cài/chạy/test và đọc kết quả**. Quy tắc/ngưỡng/model xem [Map.md](Map.md); thay đổi và số liệu benchmark xem [Compare.md](Compare.md); cây source xem [Struct.md](Struct.md). Phần mềm hiện tại `3.1.0`, firmware `nir-stage1-3.1.0`, config `3.1.0-mapping-trial`, QC registry `3.1.0`, frame/protocol v2 và burst protocol 1.

Các lệnh chính dưới đây dùng Bash trên Linux, WSL hoặc macOS và chạy tại **thư mục gốc Project_CE**. Mô phỏng và kiểm thử Python không cần board. Thu thật cần firmware đúng giao thức cùng ESP32-S3/ADS1115/OPT101/TMP117/TSL2591 đã lắp và xác minh.

Gốc repository là `Project_CE/`, còn gốc project PlatformIO là **`Project_CE/firmware/`**, nơi chứa [platformio.ini](firmware/platformio.ini). Workspace soạn thảo hiện có tại [Project_CE.code-workspace](Project_CE.code-workspace) khai báo cả hai thư mục. Cách mở workspace và xử lý IntelliSense nằm ở [mục 2.1](#instruct-2-1) và [mục 8.1](#instruct-8-1); không cần chuyển file INI lên gốc repository.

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

<a id="instruct-2-1"></a>

### 2.1. Mở đúng workspace khi làm cả Python và firmware

Trong VS Code hoặc trình soạn thảo tương thích có hỗ trợ PlatformIO, dùng **File → Open Workspace from File…** rồi chọn [Project_CE.code-workspace](Project_CE.code-workspace). Nếu đã có lệnh `code` trong PATH, có thể chạy tại gốc repository:

```bash
code Project_CE.code-workspace
```

File hiện tại có hai workspace folder tên `Project_CE` với path `.` và `firmware` với path `firmware`. Folder thứ hai trỏ tới chính project con, không tạo bản sao source. Cấu hình `terminal.integrated.cwd=${workspaceFolder:Project_CE}` đặt thư mục ban đầu cho terminal mới ở gốc repository, thuận tiện cho các lệnh Python và `platformio run -d firmware` trong tài liệu. Terminal đã mở hoặc terminal bên ngoài vẫn cần tự kiểm thư mục bằng `pwd`.

Nếu chỉ phát triển firmware, có thể mở riêng folder `firmware/`. Khi đó terminal thường bắt đầu tại firmware: build bằng `platformio run`, hoặc quay về gốc repository trước khi chạy các ví dụ Python. Không chạy `platformio run -d firmware` ngay trong `firmware/`, vì đường dẫn tương đối đó sẽ trỏ sang `firmware/firmware`.

Workspace file hiện có trong working tree, chưa thể suy ra đã được commit/push. Nếu bản clone không có file này, mở trực tiếp thư mục `firmware/` bằng PlatformIO vẫn dùng đúng cấu hình hiện có. Chức năng multi-root và biến tham chiếu workspace được mô tả trong [PlatformIO IDE](https://docs.platformio.org/en/latest/integration/ide/vscode.html), [VS Code multi-root workspaces](https://code.visualstudio.com/docs/editing/workspaces/multi-root-workspaces) và [VS Code variables reference](https://code.visualstudio.com/docs/reference/variables-reference).

<a id="instruct-3"></a>

## 3. Chạy kiểm thử trước khi dùng

### Bước 4 — Chạy đủ bộ test

```bash
python -m unittest discover -s tests -v
```

Bản hiện tại có **72 test**; lần kiểm ngày 19/10/2026 ghi nhận `Ran 72 tests ... OK`, không skip, có g++. Phân loại trách nhiệm ba file test nằm trong Struct. Số test có thể thay đổi khi source thay đổi; đọc tổng kết của chính lượt chạy.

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

Kết quả kiểm ngày 19/10/2026, seed 42/N30/config gốc: **570 processed frame, 19 nhóm; 216 frame REJECT và 354 KEEP; 7 nhóm ACCEPTED; 184 dòng clean, 386 dòng rejected log, 0 invalid**. Đây là số liệu để kiểm tái tạo khi giữ nguyên source/config/seed, không phải mục tiêu phải ép dữ liệu thật đạt được. Nhóm `dirty_cuvette` và `temperature_shift` vẫn ACCEPTED ở fixture mặc định; đối chứng quang chưa bật và nhiệt shift còn trong gate. Nhóm ACCEPTED không có nghĩa đã loại hết sai lệch vật lý.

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

Các cột quyết định cần phân biệt: `frame_context_status=FULL_CONTEXT/INSUFFICIENT_CONTEXT/NOT_EVALUATED` nói về cửa sổ Hampel chuẩn; `filter_status=FILTERED/REJECTED_INPUT/INSUFFICIENT_FILTER_CONTEXT` nói về hỗ trợ bộ lọc. Biên vẫn có kiểm spike dự phòng nhưng không được tính là FULL_CONTEXT. Một frame thiếu full context có thể vào clean nếu MA đủ hỗ trợ và QC nhóm đạt. `n_filtered` của nhóm đếm ứng viên được lọc, kể cả nhóm REMEASURE; không dùng số này thay số dòng clean.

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

**Mã thoát:** CLI frame trả 0 nếu có frame parse được và không có invalid record; trả 1 khi input rỗng, quarantine hoặc lỗi. Nhóm REMEASURE hoặc toàn bộ frame bị gate loại vẫn có thể trả 0 nếu file hợp lệ; luôn đọc counts và group_decision. `--validate-only` chỉ kiểm parser và (với v2) trạng thái thứ tự/metadata, không chạy gate, model, lọc hoặc kiểm capture sidecar; chế độ này chỉ log số valid/invalid, không tạo thư mục output/quarantine CSV.

### Bước 8 — Khảo sát riêng các tình huống

```bash
python generate_fake_data.py --output data/focus.csv --seed 42 --n 30 --scenarios stable spike_one step_motion weak ambient_light --noise-scale 1 --correlation 0.3
python signal_processing.py --input data/focus.csv --output output/focus --data-source simulation --plots
```

Các tên scenario và tác động được liệt kê đầy đủ trong [Map, mục 3](Map.md#map-3); `python generate_fake_data.py --help` hiển thị các lựa chọn CLI.

`--n` là số frame mỗi nhóm, không phải số mẫu vật lý độc lập. `--noise-scale` phải dương; `--correlation` trong [0,1). `--fixed-optics` giữ cùng mức danh định giữa nhóm để tạo đối chứng có kiểm soát. Chọn số điểm quá ít có thể sinh raw hợp lệ nhưng nhóm không đủ 8 valid/3filtered hoặc đủ độ phủ Hampel. Mô phỏng rung tay/bọt là các nhiễu được lập trình, không phải bản sao đầy đủ cơ chế sinh học hoặc cơ học.

Generator yêu cầu N nguyên≥3; mặc định N=30, seed=42, noise-scale=1, correlation=0,3 và đủ 19 scenario. Với `--temperature-calibration`, nhánh năm plateau riêng được dùng; các tùy chọn scenarios/noise-scale/correlation vẫn được argparse nhận và ghi vào sidecar nhưng không điều khiển fixture nhiệt đó. Mức nhiễu ON của fixture nhiệt là 0,1 mV và ON không được lượng tử lại theo ADC. Xem giới hạn timestamp của fixture tại [Map, mục 9](Map.md#map-9).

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

Fixture có năm plateau 24,2/24,6/25,0/25,4/25,8 °C, mỗi plateau N frame; mặc định thành 150 frame. Fit nhiệt tự bật compensation và nối `-temp` vào config_version; fit optical nối `-optical`. Không sửa raw để đổi config_version cho khớp model. Characterization từ chối input có quarantine của parser, nhưng **chưa nhập/kiểm capture sidecar** như runner; cần kiểm hồ sơ thu trước fit dữ liệu thật.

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

`filtered_burst.csv` giữ `value_mv` raw, thêm `value_filtered_mv`, `frame_decision`, `reason`, `burst_decision`; điểm spike có filtered trống. Burst mặc định có 4500 điểm, 9 spike bị mask khi dùng `--spike`, còn 4491 điểm so sánh. `burst_summary.csv` báo amplitude hài, sampling thực, RMS tuần hoàn/residual và trend. Residual gate dùng sàn noise_floor nhỏ nhất ba kênh, không chỉ lấy tỷ lệ 2% ở pha dark mức thấp. Cờ riêng burst không nằm đầy đủ trong QC registry frame.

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

`-d firmware` chọn thư mục project chứa INI, không phải tên environment. Environment hiện tại là `esp32s3`, đã được chọn bởi `default_envs`; có thể ghi rõ khi cần:

```bash
platformio project config -d firmware --lint
platformio run -d firmware -e esp32s3
```

Không dùng thành công build để suy rằng board Yolo UNO có cùng flash/pinout với target DevKitC. Trước nạp, đối chiếu schematic/board thật và sửa `firmware/platformio.ini`, `firmware/include/board_config.h` nếu cần, rồi build/test lại.

<a id="instruct-8-1"></a>

### 8.1. Cảnh báo includePath tại `#pragma once` và IntelliSense

Thông báo `#include errors detected. Please update your includePath` là chẩn đoán của extension C/C++, có thể được gắn tại dòng đầu `#pragma once` khi thiếu thông tin header/compiler. Bản thân `#pragma once` không phải đường dẫn include cần sửa. Một lần build thành công và một phiên IntelliSense hết lỗi là hai kết quả cần phân biệt.

Trong dự án này, `platformio.ini` nằm ở `firmware/`; PlatformIO giải quyết `src/`, `include/`, `test/` và `.pio/` theo gốc project đó. Việc mở riêng gốc repository không tự chứng minh extension đã nhận project con; nếu chọn sai workspace folder/cấu hình, trình phân tích có thể không tìm thấy thư viện C++ chuẩn, Arduino hoặc ESP32 dù toolchain đã cài.

Quy trình kiểm tra:

1. Mở workspace ở mục 2.1 hoặc mở trực tiếp `firmware/`; bảo đảm extension **PlatformIO IDE** (`platformio.platformio-ide`) và **C/C++** (`ms-vscode.cpptools`) có mặt và được bật trong đúng môi trường đang mở project.
2. Trong PlatformIO Project Tasks, chọn project **firmware**, environment **esp32s3**; build bằng task tương ứng hoặc lệnh có `-d firmware` từ gốc repository.
3. Chạy **PlatformIO: Rebuild C/C++ Project Index** trong Command Palette. Nếu IDE yêu cầu chọn project, chọn `firmware`. Khi cần, chạy **Developer: Reload Window** và mở lại header từ workspace folder `firmware`.
4. Nếu cảnh báo vẫn còn, kiểm compiler/include paths mà IntelliSense đang dùng, thư viện/toolchain đã được tải và việc project có chạy trong cùng máy/WSL/container với các đường dẫn đó hay không. Đọc Build Output để phân biệt `fatal error: ... No such file or directory` từ compiler với cảnh báo của editor.

Tại thời điểm rà soát, working tree **đã có** `firmware/.vscode/c_cpp_properties.json`, `extensions.json`, `launch.json`. File cấu hình C/C++ do PlatformIO sinh có tên configuration `PlatformIO`, trỏ tới toolchain Xtensa ESP32-S3 và đường dẫn SDK/include hiện có trên máy. Đây không phải cấu hình portable để sao chép nguyên sang máy khác. Cấu hình đã tồn tại không chứng minh phiên editor đang dùng nó hoặc cảnh báo trong UI đã biến mất; đợt rà soát tài liệu không xác nhận trạng thái UI đó.

`c_cpp_properties.json` và `launch.json` có thông báo tự sinh; thay đổi thông số build trong `firmware/platformio.ini` rồi để PlatformIO tạo lại cấu hình. Không xóa `#pragma once`, thêm include thủ công vào mọi header hoặc chép cả SDK vào repository để che cảnh báo. `firmware/.vscode/` đang được `.gitignore` ở gốc loại khỏi Git; clone sạch có thể chưa có các file này trước khi PlatformIO khởi tạo/index.

Giữ `platformio.ini` ở vị trí hiện tại để khớp source/CI. Nếu sau này chủ động chuyển lên gốc repository, phải rà đồng thời các directory option, lệnh build/upload, workspace, CI và tài liệu; chỉ di chuyển file INI sẽ đổi cách giải quyết các đường dẫn mặc định. Hướng dẫn tham khảo: [PlatformIO rebuild index](https://docs.platformio.org/en/latest/librarymanager/dependencies.html) và [PlatformIO project configuration](https://docs.platformio.org/en/stable/projectconf/index.html).

### 8.2. Thông số phần cứng và bước kiểm trước thu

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

Mặc định logger: baud 115200, batch `B`, cuvette `C`, sample type `STANDARD`, concentration 0, reps 30, interval theo config 500 ms, ACK timeout 3 s, idle timeout 15 s. Định danh 1–96 ký tự ASCII chữ/số/`_ . -`, không khoảng trắng/dấu hai chấm. Mỗi nhóm thu mới dùng sample ID mới; không tái dùng ID với metadata khác. Có thể đặt rõ `--config`, `--batch`, `--sample-type AIR|WATER_BRACKET|STANDARD`, `--cuvette`, `--conc`; concentration chỉ là metadata, không dùng để quyết định lọc.

Logger mặc định USB CDC, DTR/RTS high. `--uart` giữ hai đường low cho UART bridge; phải kiểm board có reset hay không. `--continuous` dùng REPS0 và thu đến ngắt; Ctrl+C có thể trả 130 và vẫn phải xem STOP/status trong manifest. Nhóm quá dài còn tăng chi phí QC Theil–Sen.

Giao thức host thực hiện: `REQ seq HELLO 2` → SET SESSION/BATCH/SAMPLE/SAMPLE_TYPE/CUVETTE/CONC/PGA_MV/CONFIG_VERSION/REPS/INTERVAL có ACK → MODE MEAS → START có ACK → header 33 cột + dữ liệu → STOP. Mỗi lệnh đều được bọc `REQ <seq>`, nhận `ACK <seq> OK [detail]` hoặc `ACK <seq> ERROR [detail]`; không dùng lệnh cũ không có sequence. Host thêm UTC nhận thành 34 cột, không thay timestamp thiết bị. Firmware nhận dòng lệnh tối đa 512 byte; RequestClient giới hạn dòng serial nhận 8192 byte, phải kết thúc newline và UTF-8 hợp lệ.

Thiết bị chưa có RTC: timestamp ISO mốc 1970 là placeholder theo boot, không phải ngày đo thật. Dùng `dev_ts_ms` cho cadence/trend và `host_received_at_utc` cho giờ nhận. `fw_version`, `config_version`, `pga_mv`, boot và metadata phải khớp capture.

### Bước 15 — Giữ đủ hồ sơ và kiểm capture

Với `data/real_001.csv`, logger tạo raw CSV, file `.csv.wire.bin`, manifest có token thời gian dạng `.csv.<token>.manifest.json` và quarantine tương ứng `.invalid_records.csv`. Tên token thay đổi mỗi lần thu. Logger có thể append file raw hiện có sau khi kiểm hợp đồng/order; không sửa/xóa các dòng trước đó. Mỗi lần append có manifest và hash prefix riêng. Không gộp file bằng cách sửa tay bỏ sidecar hoặc đổi header.

Wire log giữ **byte nhận từ thiết bị**, không phải bản ghi hai chiều có cả request host; danh sách lệnh SET đã ACK và HELLO được lưu riêng trong manifest. Tên quarantine đầy đủ dạng `real_001.csv.<token>.manifest.invalid_records.csv`. Khi sao lưu/di chuyển, giữ raw và tất cả manifest/quarantine tương ứng cùng thư mục; đổi tên raw đơn lẻ làm runner không tự tìm lại sidecar.

Chỉ gọi capture hoàn tất khi manifest `status=COMPLETE`, `stop_acknowledged=true`, số frame đúng kỳ vọng và không có lỗi cần xử lý. STOP không xác nhận có trạng thái STOP_UNVERIFIED; failure có bằng chứng riêng. Lượt xử lý frame tìm sidecar theo tên raw và kiểm raw-prefix/hash quarantine, đưa lỗi capture vào QC nhóm. Không có sidecar vẫn chạy được nhưng mất bằng chứng thu; nhãn real là khai báo người dùng.

`COMPLETE` của logger nghĩa là đã thu đủ **số frame hợp lệ về schema/metadata** và STOP được ACK; manifest vẫn có thể chứa `invalid_records>0`, hoặc raw chứa frame fail gate vật lý. Runner nhập quarantine để chặn nhóm liên quan. Capture lỗi/STOP chưa xác nhận cũng tạo invalid tổng hợp; hash sai hoặc sidecar không hợp lệ có thể làm processor từ chối cả lượt. Runner hiện không kiểm lại wire hash hoặc chứng minh mọi dòng raw đều thuộc một manifest. Giữ nguyên tên/vị trí raw và các sidecar cạnh nó để phép tìm/kiểm hoạt động.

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

Với `data/adc_burst.csv`, tên sidecar chính xác là `data/adc_burst.wire.bin` và `data/adc_burst.capture.json` (khác cách đặt `.csv.wire.bin` của frame logger). Capture burst mặc định ACK timeout 3 s, idle timeout 5 s; STOP được yêu cầu sau mỗi pha và ở `finally`. Nó dừng khi có record lỗi, không tạo quarantine CSV riêng như frame logger. CLI processor burst chưa có `--acquisition-config`: raw phải khớp config_version/PGA của config phân tích. Không áp dụng nguyên xi cách tái phân tích config version của frame cho burst. Processor có sidecar thì kiểm raw hash/status/STOP, chưa kiểm wire hash; không có sidecar vẫn có thể chạy.

Đọc cả burst_summary và phase_intensity_summary. Đủ pha thì tính I trước/sau lọc, kiểm yếu/nền; thiếu pha là INCOMPLETE_PHASE_SET, đảo pha là PHASE_ORDER_INVALID. Dù quyết định ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC, đây vẫn chỉ là chẩn đoán ADC không có QC nhiệt/TSL. Dùng MODE MEAS cho kết quả full-frame QC.

<a id="instruct-11"></a>

## 11. Dữ liệu cũ, xử lý lỗi và chạy lại

CSV của commit 09b0351 là v1,24 cột. Repo hiện không chứa file này; nếu cần lấy bản lịch sử để **kiểm schema**, chạy trong Bash:

```bash
mkdir -p data
git show 09b0351:data/raw_dataset.csv > data/legacy_v1.csv
python signal_processing.py --input data/legacy_v1.csv --data-source simulation --validate-only --schema-version 1
```

Với đúng file lịch sử tại `09b0351`, kết quả kiểm hiện tại là **89 valid, 1 invalid, mã thoát 1**. Dòng vật lý 86 dùng sentinel TSL CH0/CH1=-1 kèm status I2C_ERR; parser hiện yêu cầu counts là integer không âm nên dòng đó không hợp lệ. Đây là kết quả phát hiện không tương thích dữ liệu cũ, không phải lệnh demo phải ép trả 0. `--validate-only` không lưu chi tiết quarantine thành file; có thể dùng `nir_pipeline.schema.read_csv(path, 1)` khi cần xem lý do/dòng lỗi. Không sửa sentinel để hợp thức hóa raw lịch sử.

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
- `Not a PlatformIO project`/không tìm thấy `platformio.ini`: kiểm `pwd`; từ gốc repository dùng `-d firmware`, còn trong `firmware/` dùng lệnh không có `-d firmware`.
- Header báo includePath tại `#pragma once`: mở workspace hoặc project firmware đúng cách và rebuild index theo [mục 8.1](#instruct-8-1). Không dùng cảnh báo IntelliSense làm bằng chứng firmware không biên dịch được.

Các mã thoát cần dùng đúng ngữ cảnh: generator/characterization/compare/burst processor dùng argparse cho lỗi tham số (thường 2); frame processor trả 1 cho lỗi đã bắt hoặc quarantine/input rỗng; hai logger trả 1 cho lỗi đã bắt và 130 khi người dùng ngắt. Mọi CLI trả 0 khi hoàn tất vẫn cần đọc quyết định QC. Lỗi ngoài các exception mà CLI bắt có thể in traceback; không xem mô tả mã thoát này là cam kết che mọi lỗi I/O/môi trường.

<a id="instruct-12"></a>

## 12. CI và trạng thái thư mục sau sử dụng

Sau push/pull_request, kiểm hai job Python và firmware trong tab Actions của repo. Phạm vi workflow nằm trong Struct; kết quả local không chứng minh Actions đã chạy.

`data/`, `output/`, `.venv/`, `__pycache__/`, `firmware/.pio/`, `firmware/.vscode/`, log/wire được `.gitignore` ở gốc loại khỏi version control. [firmware/.gitignore](firmware/.gitignore) còn có các pattern cục bộ cho `.pio` và một số file/cache editor; rule ở gốc hiện rộng hơn, bỏ qua toàn bộ `.vscode/` trong firmware. [Project_CE.code-workspace](Project_CE.code-workspace) và `firmware/.gitignore` không bị ignore, hiện có thể xuất hiện là untracked trước khi người dùng commit. Cấu hình thử đặt ở gốc như `qc_sg.json` cũng không tự được ignore: chỉ commit nếu đó là cấu hình có chủ đích được rà soát. Không coi ignored là đã sao lưu; dữ liệu thực và sidecar cần nơi lưu riêng trước khi dọn máy.

Muốn chạy lại toàn quy trình, dùng tên output/raw mới hoặc một bản clone/thư mục thử mới. Kết quả demo không phải đầu vào bắt buộc được quản lý bởi Git; checkout đang sử dụng có thể có cache/kết quả cục bộ. Thoát venv khi xong bằng `deactivate`. Việc cài/chạy/test không đòi push mã hoặc upload dữ liệu lên dịch vụ ngoài.

<a id="instruct-13"></a>

## 13. Tra cứu hợp đồng và tùy chọn CLI

[schema.py](nir_pipeline/schema.py) là parser thực thi; [columns.json](schemas/columns.json) công bố cột v1/v2/wire. Thứ tự 34 cột raw frame v2 là:

```text
session_id, batch_id, sample_id, concentration, repetition_id, timestamp,
S850_on, S940_on, S1050_on,
S850_dark_pre, S940_dark_pre, S1050_dark_pre,
S850_dark_post, S940_dark_post, S1050_dark_post,
tmp117_temp_c, tmp117_status, tmp117_age_ms,
tsl2591_ch0_raw, tsl2591_ch1_raw, tsl2591_lux,
tsl2591_gain, tsl2591_integration_ms, tsl2591_status,
schema_version, config_version, fw_version, sample_type, cuvette_id,
run_order, pga_mv, dev_ts_ms, boot_id, host_received_at_utc
```

Khối trên được xuống dòng/thêm khoảng trắng để dễ đọc; không sao chép nguyên làm header CSV. Firmware wire gồm 33 cột đầu, thiếu cột host UTC cuối; raw v1 chỉ có 24 cột đầu và chỉ dùng validation. Chín trường S mang đơn vị mV, nhiệt °C, tuổi/cadence/device time frame ms, burst device time µs, TSL counts/lux. PGA là trị số một phía của dải ±PGA. Parser giữ số điện áp có dấu để gate quyết định, không sửa số âm hoặc bịa thông tin thiếu.

[raw_v2.schema.json](schemas/raw_v2.schema.json) mô tả record đã chuyển kiểu, không thay kiểm ISO/UTC, finite, header/order/metadata nhiều dòng trong Python. [output_schema.py](nir_pipeline/output_schema.py) định nghĩa header output ổn định; cờ QC frame/record/nhóm được công bố tại [qc_registry.json](schemas/qc_registry.json). Với CSV rỗng/toàn bộ bị loại, đọc header và manifest trước khi kết luận file hỏng.

Mỗi CLI có `--help`, không cần mở serial để xem trợ giúp:

```bash
python generate_fake_data.py --help
python signal_processing.py --help
python serial_logger.py --help
python scripts/compare_filters.py --help
python scripts/characterize_signal.py --help
python scripts/capture_mains.py --help
python scripts/process_mains.py --help
```

Đường dẫn input/config/output mặc định được giải quyết theo thư mục đang chạy. Frame generator mặc định `data/raw_v2.csv`; processor mặc định đọc file đó và ghi `output/core`, nhưng vẫn buộc `--data-source`. Logger frame mặc định ghi `data/real_raw_v2.csv`; các CLI compare/characterize/capture-burst/process-burst yêu cầu `--output` rõ ràng. Các ví dụ bên trên dùng tên riêng để tránh đè output hoặc nhầm input.
