# Hướng dẫn clone, chạy và kiểm thử pipeline NIR v2

Hướng dẫn này áp dụng khi **source v2 hiện tại đã được commit và push đầy đủ lên GitHub**. Repository chỉ phân phối source, cấu hình/schema, test và hai tài liệu Markdown. Không kèm dataset, kết quả, biểu đồ, log hoặc PDF. Thư mục `data/` và `output/` được chương trình tạo lại khi cần.

Mục tiêu phần mềm là kiểm tra chất lượng tín hiệu quang học cuvette và tạo kết quả đại diện theo nhóm mẫu. Nhánh P0: validate → GATE/trừ dark → Hampel → QC nhóm → mean frame gốc hợp lệ → I0/A theo water brackets. Cấu hình vẫn **PROVISIONAL**, hardware **UNVERIFIED**, noise profile **PENDING_REAL_E0_E4**; chưa có firmware MCU hoặc dữ liệu thực nghiệm chứng minh đo được glucose.

[Phân tích source cũ/mới, thuật toán, firmware contract và SAP](SOURCE_CODE_CHANGE_ANALYSIS.md) giải thích cơ chế, đánh đổi và giới hạn. File đó cần được giữ nguyên tên: benchmark đọc phần SAP được đánh dấu bên trong. README này là điểm vào để cài/chạy; không phải kết quả hiệu chuẩn.

## 1. Điều kiện cần

- Git để clone; Python **3.11** có `venv` và `pip`. Môi trường kiểm chứng của dự án dùng Python 3.11.7. Chưa xác nhận mọi phiên bản Python khác.
- Có mạng khi tải thư viện lần đầu. Sau cài đặt, unit test, mô phỏng và benchmark không cần mạng hoặc tài khoản/API key.
- Không cần ESP32, cảm biến, GPU, database, Node.js hoặc Docker để chạy phần mô phỏng và kiểm thử hiện có.
- Chạy các lệnh từ **thư mục gốc repository**, nơi có `calibration_config.json`, `signal_processing.py` và `nir_pipeline/`.

Các lệnh Python phía dưới dùng `python` sau khi kích hoạt môi trường ảo. Nếu không kích hoạt, thay bằng đường dẫn Python trong `.venv` tương ứng.

## 2. Clone và xác nhận đúng bản source

Dùng Terminal hoặc PowerShell:

```bash
git clone https://github.com/SangNguyen-232/Project_CE.git
cd Project_CE
git branch --show-current
git rev-parse HEAD
git status --short
```

Ghi lại SHA từ `git rev-parse HEAD` để biết phiên bản đang chạy. Một bản clone sạch không có thay đổi làm việc. Không checkout commit v1 `09b0351` nếu muốn chạy v2.

Cấu trúc source cần có:

```text
Project_CE/
├── README.md
├── SOURCE_CODE_CHANGE_ANALYSIS.md
├── requirements.txt
├── calibration_config.json
├── noise_profile.json
├── signal_processing.py
├── generate_fake_data.py
├── serial_logger.py
├── nir_pipeline/
├── scripts/
├── schemas/
└── tests/
```

**Không có `data/raw_v2.csv` ngay sau clone là đúng.** Nếu thiếu `nir_pipeline/`, `schemas/` hoặc bộ test, kiểm tra lại commit đã push; có thể remote vẫn là source v1. Hướng dẫn này không tự push thay đổi hoặc cập nhật remote.

## 3. Tạo môi trường ảo

### Linux/macOS — Bash hoặc Zsh

```bash
python3.11 --version
python3.11 -m venv .venv
source .venv/bin/activate
python --version
```

Nếu máy chỉ có lệnh `python3`, xác nhận nó là Python 3.11 rồi dùng `python3 -m venv .venv`.

### Windows — PowerShell

```powershell
py -3.11 --version
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
```

Nếu PowerShell không cho chạy script kích hoạt, có thể dùng trực tiếp Python của môi trường ảo mà không thay đổi chính sách máy:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Với Command Prompt, lệnh kích hoạt là `.venv\Scripts\activate.bat`. Các ví dụ còn lại là lệnh Python một dòng, dùng được sau khi kích hoạt đúng môi trường.

## 4. Cài dependency và kiểm tra môi trường

```bash
python -m pip install -r requirements.txt
python -m pip check
python -c "import sys; print(sys.executable); print(sys.version)"
python -c "import numpy, scipy, matplotlib, serial; print(numpy.__version__, scipy.__version__, matplotlib.__version__, serial.__version__)"
```

Bốn dependency trực tiếp được pin:

- NumPy 1.26.4.
- SciPy 1.11.4.
- Matplotlib 3.9.4.
- pyserial 3.5; tên module khi import là `serial`.

`pip check` thành công nghĩa là các dependency trong môi trường đang cài không có mâu thuẫn mà pip phát hiện. Không cần cài pandas, scikit-learn, pytest hoặc jsonschema cho quy trình chính. `requirements.txt` chưa phải lockfile đầy đủ của các dependency bắc cầu.

Nếu pip không tìm thấy phiên bản do DNS/proxy/mất mạng, xử lý kết nối trước khi kết luận pin sai. Không đổi phiên bản thư viện tùy ý để vượt lỗi cài đặt; việc đổi phiên bản cần kiểm thử lại.

## 5. Chạy unit test trước khi tạo dữ liệu

```bash
python -m unittest discover -s tests -v
```

Bộ test hiện có **51 test methods**; nhiều test có subtest nhưng không cộng subtest thành test riêng. Khi đạt, cuối log có:

```text
Ran 51 tests in ...s

OK
```

Thời gian thay đổi theo máy. Exit code phải bằng 0. `FAILED`, `ERROR` hoặc traceback là kiểm thử chưa đạt; dừng kiểm tra nguyên nhân trước khi tiếp tục.

Test tự tạo dữ liệu trong thư mục tạm và dọn sau chạy. Python có thể tạo bytecode cache __pycache__, được .gitignore loại trừ. **Không cần dataset mẫu, thư mục output, cổng Serial hoặc thiết bị thật.** File `SOURCE_CODE_CHANGE_ANALYSIS.md` vẫn phải có vì các test khóa SAP sử dụng nó.

Có thể chạy riêng từng nhóm:

```bash
python -m unittest discover -s tests -p test_pipeline.py -v
python -m unittest discover -s tests -p test_logger.py -v
python -m unittest discover -s tests -p test_tools.py -v
```

Phân bố hiện tại: 35 test pipeline/schema/config/reference, 4 test logger giả lập, 12 test công cụ/SAP. Logger test dùng firmware giả lập, chưa xác minh timing hoặc STOP trên MCU thật.

## 6. Sinh dữ liệu mô phỏng sau clone

```bash
python generate_fake_data.py --output data/raw_v2.csv --seed 42 --n 30
```

Chương trình tự tạo `data/` và ba file:

- `data/raw_v2.csv`: 420 frame, schema host 34 cột.
- `data/raw_v2.truth.csv`: nhãn lỗi và cường độ thật theo mô hình sinh, tách khỏi đầu vào detector.
- `data/raw_v2.simulation.json`: seed, cấu hình được băm, hash raw, môi trường và giả định.

Mặc định có 14 nhóm ×30 frame: hai nhóm nước cất và 12 kịch bản kiểm tra. Mức tín hiệu được sinh độc lập với nhãn concentration; đây không phải mô phỏng đã hiệu chuẩn quan hệ glucose–hấp thụ. Cờ sample_type quyết định nước cất, không suy từ concentration.

`--n` là số frame mỗi nhóm; có thể nghiên cứu N=10/20/30. Các số đếm kết quả minh họa trong README chỉ áp dụng seed42/N30 và cấu hình đi kèm.

Simulator từ chối ghi đè nếu raw hoặc một sidecar đã tồn tại. Khi chạy lại, dùng tên mới, ví dụ:

```bash
python generate_fake_data.py --output data/demo_seed43.csv --seed 43 --n 30
```

## 7. Kiểm tra schema trước xử lý

```bash
python signal_processing.py --input data/raw_v2.csv --schema-version 2 --validate-only --data-source simulation
```

Với dữ liệu vừa sinh, log dự kiến:

```text
INFO schema v2: valid=420 invalid=0
```

Validate-only không tạo kết quả xử lý. Nó kiểm header, kiểu số, schema, metadata và clock/order; chưa thay thế GATE vật lý hoặc QC nhóm. Nếu có invalid record hoặc không có record hợp lệ thì exit code khác 0.

## 8. Chạy pipeline P0 và tạo biểu đồ

```bash
python signal_processing.py --input data/raw_v2.csv --config calibration_config.json --output output/demo --data-source simulation --plots
```

`output/demo` phải mới hoặc rỗng. Pipeline không ghi đè một lần chạy trước. `--plots` dùng backend Agg để lưu PNG, không cần mở cửa sổ đồ họa; bỏ cờ này nếu không cần ảnh.

Với seed42/N30 và cấu hình đi kèm, kết quả dự kiến:

- 420 valid record; 0 invalid record.
- 293 frame KEEP; 127 frame REJECT.
- 14 nhóm: 7 ACCEPTED, 7 REMEASURE.
- 203 frame trong clean_dataset.
- 5 nhóm STANDARD tính được A.

Các ca lỗi được chèn có chủ đích, nên có frame REJECT/nhóm REMEASURE là bình thường. 293 KEEP không đồng nghĩa 293 frame được chấp nhận phân tích: 90 KEEP thuộc nhóm cần đo lại. Exit0/manifest COMPLETE chỉ xác nhận phần mềm hoàn tất xử lý, không có nghĩa mọi nhóm đạt QC hoặc đã đo được glucose.

Để xử lý dataset seed43 đã tạo ở mục 6:

```bash
python signal_processing.py --input data/demo_seed43.csv --output output/demo_seed43 --data-source simulation --plots
```

Không kỳ vọng số đếm seed43 giống seed42.

## 9. Đọc kết quả và xác minh input không đổi

Trong mỗi thư mục pipeline:

- `invalid_records.csv`: dòng không parse/validate được và nguyên nhân.
- `frame_qc.csv`: mọi frame parse hợp lệ, cường độ hiệu chỉnh và cờ/đánh giá frame, nhóm.
- `sample_summary.csv`: thống kê và ACCEPTED/REMEASURE từng nhóm.
- `reference_summary.csv`: water brackets, I0, trọng số và lỗi tham chiếu.
- `absorbance_summary.csv`: A ở cấp nhóm STANDARD, uncertainty có điều kiện và quyết định tính.
- `clean_dataset.csv`: frame KEEP trong nhóm ACCEPTED, loại AIR; không bảo đảm mọi mẫu đã có A.
- `rejected_log.csv`: frame REJECT. Frame KEEP trong nhóm REMEASURE chỉ còn ở frame_qc.
- `comparator_points.csv`: P0/MA/SG trên cùng vị trí đủ hỗ trợ, không nối qua gap.
- `config_used.json`, `manifest.json`: cấu hình, counts, source/config/input/output hashes, môi trường và trạng thái.
- `pipeline_qc.png`: chỉ có khi dùng `--plots`.

Đọc counts và kiểm hash bằng thư viện chuẩn, không cần pandas:

```bash
python -c "import json; from pathlib import Path; m=json.loads(Path('output/demo/manifest.json').read_text(encoding='utf-8')); print(m['run_status']); print(m['counts'])"
python -c "import csv; from pathlib import Path; print(len(list(csv.DictReader(Path('output/demo/clean_dataset.csv').open(encoding='utf-8')))))"
python -c "import hashlib,json; from pathlib import Path; m=json.loads(Path('output/demo/manifest.json').read_text(encoding='utf-8')); assert hashlib.sha256(Path('data/raw_v2.csv').read_bytes()).hexdigest()==m['input_sha256']; print('Input SHA-256 unchanged')"
```

`scientifically_validated` vẫn false và parameter_status vẫn PROVISIONAL. Hash hỗ trợ truy xuất lần chạy, không chứng nhận thiết bị hoặc tính đúng khoa học của mô hình sinh.

## 10. Benchmark validation và heldout

Không cần đọc `data/raw_v2.csv`: công cụ benchmark tự sinh dữ liệu trong RAM. Nó vẫn cần config và phần SAP trong tài liệu phân tích.

Chạy đúng thứ tự:

```bash
python scripts/benchmark_filters.py --split validation --output output/benchmark_validation --trials 3
python scripts/benchmark_filters.py --split heldout --output output/benchmark_heldout --trials 3 --lock output/benchmark_validation/simulation_lock.json
```

Validation tạo `report.json`, `summary.csv`, `trials.csv`, `simulation_lock.json`. Heldout tạo report/summary/trials sau khi kiểm lock. Mỗi report có 36 ô tổng hợp (12 kịch bản ×3 giá trị N), dùng hai điều kiện noise/correlation và ba seed.

- Validation dùng seeds1000–1002.
- Heldout dùng seeds10000–10002.
- Status phải được hiểu là **PROVISIONAL_SIMULATION_ONLY**; không có tiêu chí SAP đã duyệt để báo nghiệm thu PASS.

Đọc trạng thái:

```bash
python -c "import json; from pathlib import Path; r=json.loads(Path('output/benchmark_heldout/report.json').read_text(encoding='utf-8')); print(r['status']); print(r['seed_range']); print(len(r['summary']))"
```

Lock kiểm config, code_identity (gồm commit nếu có) và hash nội dung vùng SAP. Đổi source/config/commit hoặc SAP thì tạo validation lock mới rồi heldout mới; không sửa lock cũ bằng tay. Chỉnh README hoặc prose ngoài vùng SAP không tự đổi hash kế hoạch.

Mỗi vùng SAP phải có marker duy nhất trong `SOURCE_CODE_CHANGE_ANALYSIS.md`; không xóa/đổi tên file hoặc nhân bản marker. Source v1, lock trước hợp nhất tài liệu, hoặc lock từ trạng thái Git khác có thể bị từ chối đúng thiết kế.

Dùng `--trials 3` như trên cho lần chạy đầu. Script chưa chặn mọi trường hợp trials lớn làm giao các dải seed; không tùy ý tăng rồi gọi là test độc lập. Chỉ tiêu P0_A_rmse_au hiện dựa trên bias đã gộp kênh, có thể triệt tiêu sai số trái dấu; chưa dùng nó làm bằng chứng ưu thế từng bước sóng. Xem các hạn chế đã ghi trong tài liệu phân tích.

Nếu cần split calibration mô phỏng riêng, có thể chạy:

```bash
python scripts/benchmark_filters.py --split calibration --output output/benchmark_calibration --trials 3
```

Split này dùng seeds0–2, không tạo empirical noise profile và không thay thế việc khóa SAP/validation thật. Không tune tham số sau xem heldout rồi báo cùng heldout là xác nhận độc lập.

## 11. Chạy công cụ noise trên dữ liệu mô phỏng

Đây là kiểm tra công cụ, không hiệu chuẩn phần cứng. Input chỉ được có AIR/WATER_BRACKET, nên không đưa toàn bộ raw_demo có STANDARD vào trực tiếp.

Sau khi đã sinh `data/raw_v2.csv`, lọc các nhóm nước cất vào file mới:

```bash
python -c "import csv; from pathlib import Path; from nir_pipeline.schema import V2_COLUMNS; from nir_pipeline.provenance import write_csv; target=Path('data/water_demo.csv'); assert not target.exists(), 'Choose a new output filename'; rows=[r for r in csv.DictReader(Path('data/raw_v2.csv').open(encoding='utf-8', newline='')) if r['sample_type']=='WATER_BRACKET']; write_csv(target,rows,V2_COLUMNS)"
python scripts/calibrate_noise.py --input data/water_demo.csv --source simulation --output output/noise_demo.json
```

Kết quả có status SIMULATED_NOT_EMPIRICAL và thresholds_locked=false. Hai water brackets không đủ chứng minh mô hình nhiễu theo ít nhất ba mức tín hiệu tách biệt; noise_model có thể là null. Không ghi đè `noise_profile.json` bằng kết quả này hoặc đổi nhãn nó thành EMPIRICAL.

Trên dữ liệu thật, `--source real` chỉ tạo EMPIRICAL_CANDIDATE. Công cụ chưa ước lượng đầy đủ refill/session/covariance và còn hạn chế gộp loạt đo khi cùng sample tái xuất hiện. Cần review E0–E4 trước sử dụng để khóa tham số.

## 12. Thu và xử lý dữ liệu thật — chỉ khi đã có firmware tương thích

Source hiện tại không có mã MCU. Logger mới yêu cầu protocol2, ACK, wire33/host34, metadata và clock đúng hợp đồng firmware trong tài liệu phân tích. Không chạy trực tiếp với firmware giao thức v1 rồi coi là đã tích hợp.

Liệt kê cổng:

```bash
python serial_logger.py --list-ports
```

Không có cổng thì lệnh có thể không in gì; đây không phải phép xác minh thiết bị. Dùng đúng cổng được liệt kê, ví dụ Linux `/dev/ttyACM0` hoặc Windows `COM3`, không mặc định chọn cổng đầu tiên.

Ví dụ thu một nhóm nước cất trên Linux:

```bash
python serial_logger.py --port /dev/ttyACM0 --session SESS_01 --batch BATCH_A --sample WATER_PRE_01 --sample-type WATER_BRACKET --cuvette C01 --conc 0 --reps 30 --interval 500 --output data/pilot_01.csv
```

Trên Windows thay giá trị cổng bằng COM thực tế. IDs không chứa khoảng trắng/dấu phẩy/newline. Gán sample_id mới cho mẫu/loạt có metadata thay đổi; không tái sử dụng ID tùy ý giữa session/boot/config.

Logger ghi raw CSV, `.wire.bin`, capture manifest và invalid_records sidecar; giữ timestamp thiết bị, thêm giờ nhận UTC. Mặc định dừng sau N frame hợp lệ, có idle/ACK timeout, Ctrl+C cố gửi STOP. `stop_acknowledged=false` không chứng minh LED đã tắt; xem thiết bị và manifest trước tiếp tục.

Cần thu nước cất trước–STANDARD–nước cất sau với session/boot/cấu hình phù hợp để tính A. Nếu mở Serial làm MCU reset/đổi boot, không thể tự ghép tham chiếu qua boot; phải kiểm chứng quy trình thực. Chỉ có một nhóm nước cất sẽ không tạo kết quả A của STANDARD.

Sau khi có raw đúng schema:

```bash
python signal_processing.py --input data/pilot_01.csv --validate-only --schema-version 2 --data-source real
python signal_processing.py --input data/pilot_01.csv --output output/pilot_01 --data-source real --allow-provisional --plots
```

`--allow-provisional` cho phép pilot với ngưỡng chưa khóa, không làm kết quả thành đã hiệu chuẩn. Bỏ cờ này với cấu hình PROVISIONAL sẽ bị từ chối. Không dùng `--data-source simulation` cho dữ liệu thật để vượt guard.

**Hạn chế cần sửa/kiểm trước thu thật:** logger chưa đối chiếu concentration trong frame với kế hoạch ACK; profile/timing/PGA/STOP và noise chưa validation thiết bị. Test giả lập không thay thế kiểm tra phần cứng. Cấu hình CALIBRATED chỉ được xét khi hardware verified và profile EMPIRICAL cùng config_version; không chỉ đổi chuỗi status để tuyên bố đạt.

## 13. Chuyển dữ liệu v1 — tùy chọn

Chỉ chạy khi đã có CSV v1 24 cột và hồ sơ metadata đầy đủ. Hai input dưới đây không được kèm trong repository:

```bash
python signal_processing.py --input data/v1.csv --schema-version 1 --validate-only --data-source simulation
python scripts/migrate_v1.py --input data/v1.csv --mapping data/mapping.json --output data/migrated_v2.csv
```

Chọn data-source đúng nguồn CSV. Mapping là object theo số dòng nguồn, ví dụ key `"2"` cho dòng dữ liệu đầu; mỗi entry phải có đúng mười trường V2_EXTRA. Chi tiết và ví dụ đầy đủ cấu trúc nằm ở mục22.3 của tài liệu phân tích. Không suy sample_type từ concentration hoặc bịa boot/PGA/clock/UTC bị mất. Migration bảo toàn giá trị số, không cam kết lexical bytes CSV v1 giữ nguyên.

Output mới gồm CSV v2 và `.migration.json` có hash source/mapping/output; input v1 được giữ nguyên. File output đã tồn tại hoặc metadata thiếu thì công cụ từ chối.

## 14. Chạy lại và quản lý kết quả

- Chọn tên raw/output mới cho mỗi seed/phiên/cấu hình; không ghi đè kết quả đang dùng làm bằng chứng.
- `data/`, `output/`, cache, `.venv/`, log/wire và PDF không được đưa lên Git mặc định. Gitignore không bảo vệ file đã tracked/staged trước đó.
- Sau chạy trên bản clone sạch, `git status --short` nên vẫn sạch nếu không chỉnh source/config/SAP. Kiểm tra các file runtime thực tế được ignore:

```bash
git status --short
git check-ignore data/raw_v2.csv output/demo/manifest.json .venv/
```

Nếu runtime đã được Git theo dõi thì cần xử lý staging/commit đúng nguồn; đừng dùng git add -f để đưa raw thật hoặc toàn bộ output vào Git. Manifest có thể chứa đường dẫn máy, ID phiên và cấu hình; dữ liệu nghiên cứu thật cần nơi lưu/sao lưu được quản lý riêng.

Muốn dọn kết quả sau khi đã xem/sao lưu, chỉ xóa các thư mục/file được xác nhận là đầu ra của lần chạy. Không xóa `calibration_config.json`, `noise_profile.json`, `schemas/` hoặc `SOURCE_CODE_CHANGE_ANALYSIS.md`: chúng là input/đặc tả cần thiết, không phải output để dọn.

## 15. Lỗi thường gặp và cách kiểm tra

- **Không tìm thấy data/raw_v2.csv:** repository không kèm dataset; chạy generator mục6 trước pipeline. Unit test không cần file này.
- **ModuleNotFoundError:** kiểm `sys.executable`, kích hoạt đúng .venv, cài requirements và chạy từ root. Không cần pip install chính repository vì chưa có pyproject/setup.
- **Python/pip không đúng môi trường:** dùng `python -m pip`, kiểm đường dẫn interpreter; tránh cài vào một Python rồi chạy bằng Python khác.
- **Refusing to overwrite raw or simulation sidecars:** chọn tên input sinh mới; cả truth/metadata cũng phải chưa tồn tại.
- **Output directory must be empty/new hoặc FileExistsError:** chọn thư mục output mới; pipeline/benchmark/noise/migration không có cờ force để ghi đè.
- **Header must exactly match/schema invalid:** kiểm đúng version và thứ tự cột. Parser không tự sửa/sort/migrate dữ liệu.
- **No valid v2 observations:** xem invalid_records và failure manifest; pipeline đã quarantine dữ liệu lỗi, không phải thiếu bộ lọc làm mượt.
- **Real pilot requires --allow-provisional:** giữ đúng nguồn real; dùng cờ cho pilot hoặc hoàn tất quy trình hiệu chuẩn, không đổi metadata cho qua kiểm tra.
- **Locked code/config/SAP changed:** quay lại validation với source/config/commit/SAP hiện tại và dùng lock mới cho một heldout mới.
- **Thiếu SAP hoặc marker sai:** giữ tài liệu phân tích cùng source; phần SAP phải có đúng một vùng không rỗng. Không cần khôi phục docs/SAP-A.md cũ.
- **PermissionError với Matplotlib cache:** chọn thư mục cache được phép ghi; Linux/macOS có thể đặt MPLCONFIGDIR tới một thư mục tạm của người dùng. Biểu đồ được lưu PNG, không cần desktop GUI.
- **ACK timeout, Firmware header mismatch, STOP not acknowledged:** kiểm firmware/cổng/đơn vị/schema theo contract; phần mềm không thể tự bổ sung protocol cho MCU.
- **Permission denied mở Serial:** kiểm quyền truy cập thiết bị của tài khoản và việc cổng có bị ứng dụng khác chiếm; xử lý theo cấu hình máy.
- **Không có A dù có clean:** kiểm sample_type, hai water brackets, boot/config/time/QC và absorbance_summary; clean chỉ biểu thị optical frame/group đạt điều kiện.

Exit0 là thành công của lệnh tương ứng, không phải nghiệm thu khoa học. Lỗi tham số argparse thường trả2; lỗi xử lý/validate có thể trả1; serial bị Ctrl+C trả130. Có thể kiểm `$?` ngay sau lệnh trên Bash/Zsh hoặc `$LASTEXITCODE` trên PowerShell.

## 16. Phạm vi đã kiểm chứng cho hướng dẫn

Đã kiểm chứng trên Linux/Python3.11.7 bằng bản sao sạch chỉ gồm27 file source/config/schema/test/tài liệu, bắt đầu không có data/output. Tạo môi trường venv mới không dùng system-site-packages, tải/cài đúng requirements từ PyPI, pip check đạt; môi trường không có pandas/scikit-learn.

Kết quả thực chạy:

- 51/51 unit test đạt khi chưa có data/output.
- Sinh seed42/N30, validate420/0, xử lý --plots đúng các counts mục8; raw/truth tái tạo khớp SHA-256 dataset đã xóa, input không đổi sau xử lý và mọi output hash khớp manifest.
- Seed43 xử lý hoàn tất; guard ghi đè raw/output từ chối đúng thiết kế.
- Calibration/validation/heldout đều hoàn tất, mỗi report36 ô; lock SAP/config/code hợp lệ. Trạng thái vẫn PROVISIONAL_SIMULATION_ONLY.
- Các lệnh đọc kết quả bằng python -c, noise demo và migration từ metadata mô phỏng đầy đủ đều chạy thành công; migration420 record hợp lệ. --help của sáu script và --list-ports chạy được.

Kiểm chứng dùng bản sao source sạch, không thực hiện git clone từ remote hoặc xác nhận GitHub đã có v2. Kết quả/log QA được tạo ngoài repository, nên source bàn giao vẫn không có data/output. Thông tin commit trong manifest của bản sao không có .git có thể là null; trên bản clone có Git hợp lệ sẽ ghi SHA thực tế.

Windows/macOS, thiết bị Serial thật, firmware MCU, ngưỡng thực nghiệm và khả năng đo glucose chưa được xác minh bằng quy trình phần mềm này. Hướng dẫn các nền tảng đó dựa trên cùng CLI hiện hành, không phải kết quả đã chạy trên mọi hệ điều hành.
