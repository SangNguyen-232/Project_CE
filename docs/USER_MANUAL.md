# Cài đặt, mô phỏng và kiểm chứng Project_CE

Tài liệu PUBLIC này hướng dẫn từ chuẩn bị môi trường đến đọc tín hiệu, trạng thái chất lượng và bằng chứng. Bộ tài liệu công khai gồm [PROJECT_OVERVIEW](../PROJECT_OVERVIEW.md), [Tutorial](TECHNICAL_TUTORIAL.md) và hướng dẫn này; ba tài liệu đủ để chạy mô phỏng. Lý thuyết nằm ở Tutorial, còn lệnh thao tác tập trung tại đây.

**Lộ trình:** Simulation → Verification → Validation → Hardware Integration. Quy trình mô phỏng dưới đây không cần bo mạch, cảm biến hoặc cổng serial. Việc một lệnh chạy thành công chỉ xác nhận thao tác đó; phải đọc QC và giới hạn trước khi sử dụng kết quả.

## Mục lục

1. [Chuẩn bị công cụ](#chuan-bi)
2. [Clone và xác định thư mục root](#clone-sach)
3. [Tạo môi trường Python](#cai-dat)
4. [Chạy kiểm thử](#test)
5. [Sinh dữ liệu mô phỏng](#du-lieu-mo-phong)
6. [Validate, xử lý và đọc kết quả](#pipeline)
7. [So sánh bộ lọc](#benchmark)
8. [Thử nghiệm nhiệt](#nhiet-do)
9. [Đối chứng quang](#doi-chung-quang)
10. [Nhánh burst và điện lưới](#burst)
11. [Nghiên cứu mở rộng](#nghien-cuu)
12. [CLI và hướng tích hợp phần cứng](#thu-that)
13. [Kết quả đã kiểm tra và truy vết](#ket-qua)
14. [Xử lý lỗi, dừng và chạy lại](#xu-ly-loi)

<a id="chuan-bi"></a>

## 1. Chuẩn bị công cụ

**Môi trường đã kiểm tra ngày 26/10/2026:** Linux, Bash, Python **3.11.7**, pip **23.2.1**, Git **2.53.0**, g++ **15.2.0**. [requirements.txt](../requirements.txt) ghim NumPy 1.26.4, SciPy 1.11.4, Matplotlib 3.9.4 và pyserial 3.5. Đây là phiên bản đã xác minh, không phải khẳng định mọi phiên bản mới hơn đều tương thích. CI trong [workflow](../.github/workflows/tests.yml) dùng Ubuntu và Python 3.11. Không có lockfile cho toàn bộ phụ thuộc gián tiếp.

Các khối lệnh dùng **Bash** và phải chạy trong **cùng một terminal** để giữ biến `CE_ROOT`, `CE_RUN`. Windows có thể thử Bash trong WSL; macOS có thể thử Bash và Python tương ứng, nhưng hai môi trường này **chưa được xác minh**. Không chép cú pháp `source`, `export`, `$CE_RUN` trực tiếp vào PowerShell/CMD. Repository chưa có bộ cài riêng cho các hệ đó.

Nếu máy chưa có công cụ, cài Git, Python 3.11 có module `venv` và pip qua nguồn phân phối của hệ điều hành hoặc trang chính thức tương ứng. Trên hệ có package manager, tên gói và quyền cài đặt tùy bản phân phối; hướng dẫn này không giả định một lệnh cài hệ thống dùng được cho mọi máy. Editor tùy chọn; có thể mở [Project_CE.code-workspace](../Project_CE.code-workspace).

Ở terminal bất kỳ, kiểm tra:

```bash
bash --version
git --version
python3.11 --version
python3.11 -m pip --version
python3.11 -m venv --help
```

**Đạt:** mỗi lệnh hiển thị phiên bản/trợ giúp, không báo `command not found` hoặc thiếu module. Nếu Python có tên khác, kiểm đúng phiên bản trước khi thay `python3.11` bằng đường dẫn của nó. Việc thiết lập cần mạng tới nguồn package và quyền ghi vào thư mục dự án/thư mục chạy. Không có thông số RAM hoặc dung lượng tối thiểu được đo trong repository nên chưa thể đưa mức bảo đảm.

`g++` hỗ trợ C++17 là tùy chọn cho hai test native; thiếu nó thì hai test có thể skip. PlatformIO chỉ cần cho build firmware tùy chọn; mô phỏng Python không cần công cụ này.

<a id="clone-sach"></a>

## 2. Clone và xác định thư mục root

**Mục đích:** lấy source công khai. **Điều kiện:** Git đã hoạt động, terminal Bash tại thư mục cha muốn lưu dự án. Remote được kiểm tra từ checkout hiện tại là `git@github.com:SangNguyen-232/Project_CE.git`; không kiểm tra mạng hoặc quyền truy cập GitHub trong đợt này. Có thể lấy URL clone hiện hành từ nút **Code** của repository mà bạn được quyền truy cập.

```bash
git clone git@github.com:SangNguyen-232/Project_CE.git
cd Project_CE
pwd
git status --short
ls PROJECT_OVERVIEW.md requirements.txt calibration_config.json generate_fake_data.py signal_processing.py
ls docs/TECHNICAL_TUTORIAL.md docs/USER_MANUAL.md
```

**Đạt:** các tên file đều xuất hiện; `pwd` là thư mục chứa `requirements.txt` và `nir_pipeline/`. Đây là **root repository**, nơi chạy mọi lệnh còn lại, không phải `docs/` hay `firmware/`. Clone chỉ lấy nội dung đã commit; thay đổi đang sửa cục bộ chưa có trong remote. Các lệnh `ls` dùng tên tài liệu của phiên bản này: nếu remote chưa có bản đổi tên, clone có thể còn tên cũ. Chỉ kiểm các tên mới trên phiên bản đã chứa chúng; không xem thay đổi cục bộ chưa commit là bằng chứng clone remote đã cập nhật. Nếu Git báo lỗi SSH, kiểm quyền và URL của repository hoặc dùng URL HTTPS do GitHub cung cấp. Không đưa token vào lệnh/tài liệu.

Nếu đã có checkout, mở terminal tại root và bắt đầu từ bước 3; không cần clone lại. `data/` và `output/` là đường dẫn bị ignore, nên clone không kèm dữ liệu cục bộ trong các thư mục này. Các ví dụ sau tự sinh đầu vào, không phụ thuộc output có sẵn. Không copy toàn bộ thư mục cá nhân hoặc patch không được rà soát vào clone dùng để chia sẻ.

<a id="cai-dat"></a>

## 3. Tạo môi trường Python và lưu cấu hình

**Mục đích:** cô lập thư viện và tạo chỗ lưu bằng chứng. **Điều kiện/CWD:** Bash tại root; đã kiểm Python 3.11. **Đầu vào:** `requirements.txt`. **Đầu ra:** `.venv/` và thư mục chạy mới dưới thư mục tạm.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
CE_ROOT="$(pwd -P)"
CE_RUN="$(mktemp -d -t project-ce-run-XXXXXX)"
export CE_ROOT CE_RUN
export PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=0
export MPLCONFIGDIR="$CE_RUN/mpl"
export PIP_CACHE_DIR="$CE_RUN/pip-cache"
python --version
python -m pip install -r requirements.txt
python -m pip check
python -m pip freeze > "$CE_RUN/environment.txt"
printf 'Kết quả sẽ lưu tại: %s\n' "$CE_RUN"
python -c 'import sys,numpy,scipy,matplotlib,serial; print(sys.executable); print(numpy.__version__,scipy.__version__,matplotlib.__version__,serial.__version__)'
```

**Đạt:** executable thuộc `.venv`, các import thành công và `pip check` báo không có dependency hỏng. Luôn dùng `python -m pip` để pip thuộc cùng Python. `.venv` sẵn có có thể được kích hoạt lại; lệnh tạo venv trên không phải cách xóa hoặc khôi phục môi trường sạch. Đợt kiểm 26/10 sử dụng venv sẵn có, **chưa xác minh cài mới qua mạng hoặc clone remote mới**. Cần phân biệt điều này khi ghi báo cáo tái hiện.

Mở [calibration_config.json](../calibration_config.json) để đọc cấu hình. File đang mang `status=PROVISIONAL`, `hardware.verified=false`, `hardware.revision=UNVERIFIED`; bù nhiệt và tham chiếu quang mặc định tắt. Không thay metadata `config_version` tùy ý khi xử lý raw cũ. [Cấu hình](TECHNICAL_TUTORIAL.md#cau-hinh) và [ngưỡng QC](TECHNICAL_TUTORIAL.md#nguong-qc) giải thích đơn vị và các ràng buộc.

<a id="test"></a>

## 4. Chạy bộ kiểm thử hiện có

**Mục đích:** verification về schema, QC, lọc, output, nghiên cứu và giao thức giả lập. **Điều kiện/CWD:** venv đã hoạt động, root repository. **Đầu ra:** log trong thư mục chạy; fixture và build native dùng thư mục tạm của test.

```bash
if command -v g++ >/dev/null; then
  g++ --version
fi
CE_TEST_STATUS=0
python -m unittest discover -s tests -v > "$CE_RUN/tests.log" 2>&1 || CE_TEST_STATUS=$?
tail -12 "$CE_RUN/tests.log"
printf 'Mã thoát test: %s\n' "$CE_TEST_STATUS"
test "$CE_TEST_STATUS" -eq 0
```

**Đạt:** mã thoát 0, kết luận `OK`; đọc từng `skipped` nếu có. Đợt kiểm Linux 26/10/2026: **87 test, OK, không skip**. Các log `STOP` thất bại, output đã tồn tại hoặc parser lỗi có thể là tình huống lỗi được test chủ động tạo; kết luận từng test và cuối suite mới xác định pass/fail. Nếu có fail/error, lưu traceback và môi trường, xác định nguyên nhân trước khi dùng kết quả; không sửa ngưỡng/test để che lỗi.

Các nhóm quan trọng:

- [test_pipeline.py](../tests/test_pipeline.py): weak/zero/negative/equal threshold, saturation trước trừ tối, dữ liệu không hữu hạn/thiếu metadata, cadence và ranh giới nhóm, Hampel, hỗ trợ lọc, CSV rỗng, giữ raw/hash và không ghi đè.
- [test_mapping.py](../tests/test_mapping.py): bù nhiệt và baseline quang, ràng buộc burst, Nyquist, spike, clipping, timestamp/gap, sidecar capture và native burst.
- [test_research.py](../tests/test_research.py): mô hình nhiễu, nghiên cứu bộ lọc, sweep, ablation, ngưỡng kênh và không ghi đè.
- [test_logger.py](../tests/test_logger.py): ACK/STOP, quarantine, duplicate, boot thay đổi, hash capture; serial dùng giả lập, không xác nhận đã thu trên bo thật.

<a id="du-lieu-mo-phong"></a>

## 5. Sinh dữ liệu mô phỏng sau thu nhận

**Mục đích:** tạo CSV v2 giống hợp đồng dữ liệu sau firmware và truth riêng để đối chiếu. **Điều kiện/CWD:** test không có lỗi chưa giải quyết, root, venv; đường output mới. **Đầu vào:** config gốc, seed 42. **Đầu ra:** raw và sidecar trong `CE_RUN`.

```bash
python generate_fake_data.py --config calibration_config.json --output "$CE_RUN/raw.csv" --seed 42 --n 30
```

`--seed` điều khiển bộ sinh ngẫu nhiên, `--n 30` là 30 frame cho mỗi kịch bản, không phải 30 frame toàn file. Mặc định có 19 kịch bản, nên lệnh trên sinh **570 frame**. Mỗi frame có ba kênh 850/940/1050 nm, điện áp ON/DARK_PRE/DARK_POST đơn vị **mV**, nhiệt độ °C, telemetry ánh sáng và định danh/timestamp thiết bị. Cadence cấu hình là 500 ms/frame (danh định 2 Hz); ADC 128 SPS là tốc độ chuyển đổi cấu hình, khác tốc độ frame và tốc độ burst.

**Đạt:** có `raw.csv`, `raw.truth.csv`, `raw.simulation.json`. Truth không được dùng làm input của pipeline. Đây là dữ liệu tổng hợp, không phải bản thu firmware hoặc dữ liệu hiệu chuẩn nồng độ glucose. Phân biệt nguồn `simulation` và `real` bằng nguồn gốc dữ liệu, không bằng sửa nhãn CLI. Mô hình, nhiễu và giới hạn nằm ở [Tutorial](TECHNICAL_TUTORIAL.md#mo-phong).

Muốn thử riêng tín hiệu chuẩn, yếu và biến động mạnh, dùng tên scenario có thật. Lệnh dưới đã được chạy kiểm tra; nó tạo 90 frame/3 cụm, 1 cụm ACCEPTED và 28 điểm dùng được:

```bash
python generate_fake_data.py --config calibration_config.json --output "$CE_RUN/scenarios.csv" --seed 43 --n 30 --scenarios stable weak step_motion
python signal_processing.py --input "$CE_RUN/scenarios.csv" --config calibration_config.json --output "$CE_RUN/scenarios-core" --data-source simulation --plots
```

`--noise-scale` phải hữu hạn và dương; `--correlation` nằm trong [0,1) và là **tương quan giữa các kênh**, không phải tương quan theo thời gian. Dùng các giá trị này để khảo sát có kiểm soát; không suy ra nhiễu vật lý đã được đo. Khi đường raw hoặc sidecar đã có, simulator từ chối ghi đè: tạo tên/thư mục lượt chạy mới.

<a id="pipeline"></a>

## 6. Validate, chạy pipeline và đọc kết quả

### 6.1. Kiểm CSV rồi xử lý

**Mục đích:** kiểm hợp đồng dữ liệu, sau đó chạy trừ tối/gate vật lý → mask Hampel → lọc đoạn liên tục và xác định hỗ trợ → quyết định QC cụm → xuất. Các thống kê QC dùng tín hiệu chưa làm mượt, dù hàm đã tính kết quả lọc để kiểm hỗ trợ. **Điều kiện/CWD:** đã có raw ở bước 5, root repository. **Đầu ra:** bảng và hình trong thư mục `core` mới.

```bash
python signal_processing.py --input "$CE_RUN/raw.csv" --config calibration_config.json --data-source simulation --validate-only
python signal_processing.py --input "$CE_RUN/raw.csv" --config calibration_config.json --output "$CE_RUN/core" --data-source simulation --plots
```

`--validate-only` chỉ gọi bộ đọc/kiểm CSV theo `--schema-version` (mặc định 2), **không** nạp/kiểm config, gate, lọc, QC hoặc capture sidecar. Schema 1 chỉ dùng để validate; xử lý chính yêu cầu v2, không tự bịa metadata timing còn thiếu. Các module trong `nir_pipeline/` là thư viện, không có CLI riêng; xem [luồng xử lý](TECHNICAL_TUTORIAL.md#luong-xu-ly).

**Đạt ở lệnh chuẩn:** `valid=570 invalid=0`; pipeline báo 570 frame, 19 cụm, **7 cụm ACCEPTED**, **184 điểm lọc dùng được**. Không đòi mọi cụm được chấp nhận: dữ liệu cố tình chứa nhiều trường hợp lỗi. Hình chỉ có khi bật `--plots` và được lưu PNG, không tự mở cửa sổ.

### 6.2. Đọc từng đầu ra

| File trong `core/` | Ý nghĩa và cách kiểm |
|---|---|
| `processed_signal.csv` | Mọi frame đã xử lý: dữ liệu pha nguồn, tín hiệu suy ra, cờ và quyết định |
| `sample_summary.csv` | Một dòng mỗi cụm; đọc `group_decision`/cờ trước khi sử dụng thống kê |
| `clean_dataset.csv` | Frame `accepted_for_analysis`; không phải dataset glucose hoặc bảng trung bình |
| `rejected_log.csv` | Mọi frame không vào tập sạch, kể cả cụm bị loại hoặc thiếu hỗ trợ lọc |
| `invalid_records.csv` | Bản ghi cách ly; vẫn có header khi không có dòng lỗi |
| `config_used.json`, `manifest.json` | Config thực dùng, nguồn khai báo, số lượng, hash, môi trường và provenance |
| `acquisition_config_used.json` | Chỉ có khi phân tích lại bằng config mới và cung cấp config lúc thu |
| `signals.png` | Đường xám là tín hiệu đã trừ tối, đường xanh là sau lọc, dấu đỏ là frame loại, vùng tô là cụm cần đo lại |

Ô trống sau lọc nghĩa là thiếu hỗ trợ hợp lệ; không đổi thành số 0 hoặc nội suy xuyên lỗ hổng. Trục hình là `run_order`, không phải thời gian đều qua mọi khoảng mất mẫu. Để đọc bảng bằng Python tại root:

```bash
python - <<'PY'
import csv, os
from pathlib import Path
out=Path(os.environ['CE_RUN'])/'core'
for row in csv.DictReader((out/'sample_summary.csv').open()):
    print(row['sample_id'],row['group_decision'])
PY
```

### 6.3. Kiểm bằng chứng hash và mã thoát

```bash
python - <<'PY'
import hashlib, json, os
from pathlib import Path
run=Path(os.environ['CE_RUN']); out=run/'core'
m=json.loads((out/'manifest.json').read_text())
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(run/'raw.csv')==m['input_sha256']
assert digest(Path('calibration_config.json'))==m['config_sha256']
for name,expected in m['output_sha256'].items():
    assert digest(out/name)==expected,name
print(json.dumps(m['counts'],ensure_ascii=False,indent=2))
print('Nguồn:',m['data_source'],'Đã xác nhận khoa học:',m['scientifically_validated'])
PY
```

**Đạt:** không có assertion lỗi; `data_source=simulation`, `scientifically_validated=false`. Hash xác nhận nội dung khớp bản kê, không chứng minh mô hình đúng vật lý. Lượt xử lý đầy đủ trả mã 1 khi không có frame hoặc có dòng invalid/capture lỗi đưa vào bảng invalid, dù có thể đã xuất hồ sơ. Lỗi đọc/config/capture có thể làm thất bại trước khi xuất. Ngược lại, tất cả cụm `REMEASURE` vẫn có thể đi kèm mã 0 nếu đầu vào hợp lệ ở mức CLI. Luôn đọc QC, không chỉ mã thoát.

Với raw do logger thu thật, giữ cùng raw mọi `raw.csv.*.manifest.json` và sidecar invalid được tham chiếu. Runner kiểm manifest tìm thấy nhưng **không bắt buộc manifest tồn tại**; `capture_evidence=[]` chưa chứng minh phiên thu hoàn chỉnh. Không bỏ sidecar để vượt hash/quarantine/STOP; khai báo `--data-source real` cũng chưa chứng minh nguồn hoặc thiết bị.

<a id="thu-savgol"></a>

### 6.4. Thử Savitzky–Golay bằng cấu hình riêng — tùy chọn

**Mục đích:** thử bộ lọc khác trên cùng raw mà không đổi config gốc. **Điều kiện/CWD:** đã hoàn tất bước 5–6, terminal vẫn ở root và giữ `CE_RUN`; hai đường mới bên dưới chưa tồn tại. **Đầu ra:** `config-savgol.json`, thư mục `core-savgol` trong lượt chạy.

```bash
python - <<'PY'
import json, os
from pathlib import Path
cfg=json.loads(Path('calibration_config.json').read_text())
cfg['filter']['method']='savgol'
out=Path(os.environ['CE_RUN'])/'config-savgol.json'
if out.exists(): raise SystemExit('Chọn đường cấu hình mới; không ghi đè')
out.write_text(json.dumps(cfg,indent=2)+'\n')
print(out)
PY
python signal_processing.py --input "$CE_RUN/raw.csv" --config "$CE_RUN/config-savgol.json" --output "$CE_RUN/core-savgol" --data-source simulation --plots
```

**Xác minh:** đọc `core-savgol/manifest.json`, bảng QC và hình như bước 6.2–6.3; kết quả này dùng config mới nên kiểm hash theo `config-savgol.json`, không theo config gốc. Cửa sổ SG5 có thể mất hỗ trợ nhiều hơn MA3; không so hai trung bình trên tập điểm khác nhau để kết luận bộ lọc tốt hơn. Để đánh giá RMSE công bằng, dùng benchmark bước 7 với hỗ trợ chung. Một lần đổi tham số chưa chốt thuật toán cuối; `median5` chỉ có trong nghiên cứu, chưa là giá trị hợp lệ cho `filter.method` vận hành.

<a id="benchmark"></a>

## 7. Benchmark baseline và lựa chọn thuật toán

**Mục đích:** so `none`, moving average và Savitzky–Golay trên cùng các điểm có hỗ trợ, chọn bằng development rồi đánh giá validation. **Điều kiện/CWD:** môi trường đạt, root; không cần raw trước đó. **Đầu vào:** config, hai dải seed không giao; simulator tạo dữ liệu trong bộ nhớ. **Đầu ra:** thư mục comparison mới.

```bash
python scripts/compare_filters.py --config calibration_config.json --output "$CE_RUN/comparison" --seed 1000 --trials 3 --n 30 --validation-seed 2000 --validation-trials 3
```

**Đạt:** `metrics.csv`, `summary.json`; development seed 1000–1002 và validation 2000–2002. Trong summary, lựa chọn development được giữ nguyên ở `validation.selected_method_from_development`. Kết quả kiểm lại 26/10: development stable RMSE (mV) là `none=0.4803275211`, `moving_average=0.2584456720`, `savgol=0.3109812879`; MA được chọn và RMSE validation của MA là `0.3124269709`.

Đây là lựa chọn cho **cụm ổn định trong mô hình mô phỏng này**. Không chốt MA là tốt nhất cho mọi nhiễu, dữ liệu thực hoặc động học. Đọc RMSE cùng `n_common`, bias, hỗ trợ và quyết định QC; null RMSE là không có hỗ trợ, không phải sai số 0. Script không cập nhật config. Dải seed giao hoặc đường output đã có sẽ bị từ chối. [Thiết kế và giới hạn benchmark](TECHNICAL_TUTORIAL.md#nghien-cuu).

<a id="nhiet-do"></a>

## 8. Characterization nhiệt mô phỏng — tùy chọn

**Mục đích:** thử đường fit và áp dụng profile nhiệt. **Điều kiện/CWD:** root; đường mới, cùng quang học giả định. **Đầu ra:** fixture, QC, config/báo cáo fit và hồ sơ phân tích lại.

```bash
python generate_fake_data.py --config calibration_config.json --temperature-calibration --output "$CE_RUN/temperature.csv" --seed 42 --n 30
python signal_processing.py --input "$CE_RUN/temperature.csv" --config calibration_config.json --output "$CE_RUN/temperature-input-qc" --data-source simulation
python scripts/characterize_signal.py --input "$CE_RUN/temperature.csv" --config calibration_config.json --mode temperature --data-source simulation --same-optical-sample --output "$CE_RUN/temp-config.json"
python signal_processing.py --input "$CE_RUN/temperature.csv" --config "$CE_RUN/temp-config.json" --acquisition-config calibration_config.json --output "$CE_RUN/temperature-core" --data-source simulation
```

**Đạt trong đợt kiểm:** 150 frame, 5 nhóm đều ACCEPTED, 140 điểm dùng được trước và sau áp dụng profile; config fit mang `TRIAL`, báo cáo `temp-config.fit.json`. Manifest phân tích lại có hash config phân tích và config lúc sinh. `--acquisition-config` cung cấp version metadata cũ và yêu cầu toàn bộ `hardware` giống config phân tích; không lấy ngưỡng QC cũ để xử lý.

Trước fit, đọc `temperature-input-qc/sample_summary.csv` và bảng invalid: các nhóm dùng fit phải đạt QC. Đầu vào chưa bật bù nhiệt hoặc tham chiếu quang; có ít nhất ba nhóm nhiệt khác nhau, độ trải ít nhất 0,5°C và nằm hai phía `reference_c`. Source còn kiểm metadata cố định, tính nhận dạng và residual. Fixture nhiệt có mô hình riêng; tham số scenario/nhiễu chung không điều khiển nhánh này. Fit fixture không phải hiệu chuẩn thiết bị. [Giải thích nhiệt](TECHNICAL_TUTORIAL.md#nhiet-do).

<a id="doi-chung-quang"></a>

## 9. Baseline quang và mô phỏng cuvette bẩn — tùy chọn

**Mục đích:** thử phát hiện suy giảm cố định bằng đối chứng sạch. **Điều kiện/CWD:** root; cùng mẫu/nồng độ/cuvette/hình học/nguồn phát giả định, đường mới. **Đầu ra:** profile, báo cáo fit và bảng QC.

```bash
python generate_fake_data.py --config calibration_config.json --fixed-optics --scenarios stable --output "$CE_RUN/clean.csv" --seed 42 --n 30
python signal_processing.py --input "$CE_RUN/clean.csv" --config calibration_config.json --output "$CE_RUN/clean-input-qc" --data-source simulation
python scripts/characterize_signal.py --input "$CE_RUN/clean.csv" --config calibration_config.json --mode optical-reference --data-source simulation --same-optical-sample --output "$CE_RUN/optical-config.json"
python generate_fake_data.py --config "$CE_RUN/optical-config.json" --fixed-optics --scenarios stable dirty_cuvette --output "$CE_RUN/dirty.csv" --seed 42 --n 30
python signal_processing.py --input "$CE_RUN/dirty.csv" --config "$CE_RUN/optical-config.json" --output "$CE_RUN/optical-core" --data-source simulation
```

**Đạt trong đợt kiểm:** clean 30 frame/1 cụm ACCEPTED/25 điểm dùng được; clean+dirty 60 frame/2 cụm, chỉ 1 ACCEPTED/25 điểm dùng được. Đọc cờ lệch baseline từng kênh; so với trường hợp tham chiếu tắt trong demo mặc định. Cờ lệch baseline không tự xác định nguyên nhân vết bẩn. [Nguyên lý và giới hạn](TECHNICAL_TUTORIAL.md#doi-chung-quang).

Optical-reference yêu cầu đúng một nhóm sạch ở điều kiện cố định. Nếu sẽ bù nhiệt, fit nhiệt trước rồi dựng baseline trong cùng không gian điện áp dùng sau này; không ghép baseline chưa bù với tín hiệu đã bù. Nếu thay nồng độ/hình học, không dùng baseline cũ để kết luận mẫu bị bẩn.

Cả hai chế độ characterization yêu cầu `--same-optical-sample`: đó là khẳng định có trách nhiệm của người vận hành, CSV không tự chứng minh nó. CLI kiểm CSV và nhóm nhưng **không gọi `capture_evidence()`**; với dữ liệu logger thật, cần runner kiểm raw cùng đầy đủ sidecar trước fit. Báo cáo gán `TRIAL` cho simulation hoặc `EMPIRICAL` cho real; cả hai vẫn có `scientifically_validated=false`. Không đổi nhãn/status để biến fixture thành hiệu chuẩn thật.

<a id="burst"></a>

## 10. Burst ADC và thành phần điện lưới — nhánh riêng

**Mục đích:** kiểm harmonic regression trên dữ liệu burst có timestamp microsecond. **Điều kiện/CWD:** root, đường mới; không đưa CSV frame 2 Hz vào đây. **Đầu ra:** raw/truth burst, bảng điểm/tổng hợp/pha, config, manifest và hình.

```bash
python scripts/process_mains.py --config calibration_config.json --simulate --data-source simulation --seed 42 --spike --plots --output "$CE_RUN/burst"
```

**Đạt trong đợt kiểm:** 9 burst, có `filtered_burst.csv`, `burst_summary.csv`, `phase_intensity_summary.csv`, `manifest.json`, `mains.png`, raw và truth riêng. Lệnh dùng mặc định simulator `--sample-rate 500` SPS và `--duration 1` s. Đây khác frame cadence 2 Hz và ADC 128 SPS của config phần cứng hiện tại. [Thuật toán và giới hạn burst](TECHNICAL_TUTORIAL.md#burst).

Khi phân tích burst có sẵn, dùng `--input` thay `--simulate`; CLI yêu cầu đúng một trong hai. Dữ liệu tự sinh chỉ được khai báo nguồn simulation. Nếu có `.capture.json`, CLI kiểm hash, trạng thái COMPLETE và STOP; thiếu sidecar vẫn có thể xử lý nên nhãn real hoặc mã thoát 0 chưa xác nhận thu hoàn chỉnh.

Đọc quyết định/cờ trong `burst_summary.csv`; accepted ở mức pha không tương đương đạt toàn bộ QC frame. Timing, Nyquist, clipping hoặc residual không đạt cần thu lại/đổi thiết kế; không sửa timestamp để vượt kiểm tra. Nhánh frame không thể nhận dạng và tuyên bố loại riêng 50/100/150 Hz từ dữ liệu 2 Hz.

<a id="nghien-cuu"></a>

## 11. Nghiên cứu mở rộng — tùy chọn

**Mục đích:** nghiên cứu các bộ lọc, độ mạnh lỗi, độ nhạy ngưỡng và ablation. **Điều kiện/CWD:** root; các output phải mới. **Đầu vào:** config và panel tổng hợp tách truth. **Đầu ra:** mỗi nhánh có `metrics.csv`, `summary.json`.

```bash
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-filters" --seed 1000 --trials 3 --n 60 filters --validation-seed 2000
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-fault-sweep" --seed 1000 --trials 3 --n 30 fault-sweep
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-threshold-sweep" --seed 1000 --trials 3 --n 30 threshold-sweep
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-ablation" --seed 1000 --trials 3 --n 30 ablation
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/channel-thresholds" --seed 1000 --trials 3 --n 30 channel-thresholds --input "$CE_RUN/clean.csv" --sample SIM_01_S_00_stable --data-source simulation
```

**Đạt trong đợt kiểm:** filters 378 dòng metrics, fault-sweep 243, threshold-sweep 42, ablation 42; nhánh cuối xuất `config_proposed.json`, `summary.json`. Chỉ chạy nhánh cuối sau khi đã tạo/kiểm `clean.csv` ở bước 9. Giữ config đề xuất riêng; không chép đè config gốc. Lượt nghiên cứu ba trial đề xuất `median5` theo quy tắc development: hỗ trợ ≥0,85 và relative dynamic RMSE ≤1,5 rồi tối thiểu relative stationary RMSE. Đây là ràng buộc thí nghiệm tạm thời của script, không phải tiêu chuẩn khoa học; kết quả không thay MA trong pipeline. [Hợp đồng nghiên cứu](TECHNICAL_TUTORIAL.md#nghien-cuu).

Nhánh `filters` tự ép số frame mỗi kịch bản lên ít nhất 60, dù truyền `--n` nhỏ hơn; report cấp ngoài ghi `args.n`. Vì vậy lệnh ở trên dùng `--n 60` để tránh nhầm số khai báo với số thực dùng. Các seed validation không cho phép chọn lại ứng viên. Không so RMSE từ bộ dữ liệu/hỗ trợ khác nhau để tuyên bố phương án thắng.

`channel-thresholds` chọn dòng bằng `--sample` rồi ước lượng trên CSV; hiện chưa tự chặn danh sách invalid hoặc xác nhận đầy đủ gate/QC/capture, và thiếu hash/môi trường/mã trong báo cáo. Phải đọc `clean-input-qc` và giữ raw/config/bản kê riêng trước khi cân nhắc đề xuất. `seed/trials/n` vẫn bị parser kiểm tra và ghi vào báo cáo nhưng không điều khiển phép fit CSV.

<a id="nghien-cuu-2026-10-26"></a>

Có thể tăng panel để kiểm lặp dưới cùng mô hình; đây là lệnh tái hiện thiết kế mở rộng, tách khỏi số liệu ba trial vừa kiểm:

```bash
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-filters-20" --seed 1000 --trials 20 --n 60 filters --validation-seed 2000
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-cv-sweep" --seed 1000 --trials 3 --n 30 threshold-sweep --params group_qc.max_cv_percent
```

Lệnh đầu dùng development 1000–1019, validation 2000–2019, 60 frame/kịch bản; lệnh sau chỉ quét CV cụm. Không tự diễn giải nhiều seed trong cùng simulator là nhiều thiết bị hoặc nhiều phiên đo độc lập.

<a id="thu-that"></a>

## 12. Tra cứu CLI và hướng tích hợp phần cứng

**Mục đích:** biết giao diện có sẵn mà chưa mở serial hoặc nạp firmware. **Điều kiện/CWD:** root, venv hoạt động. **Đầu ra:** trợ giúp terminal.

```bash
python generate_fake_data.py --help
python signal_processing.py --help
python serial_logger.py --help
python scripts/capture_mains.py --help
python scripts/characterize_signal.py --help
python scripts/compare_filters.py --help
python scripts/process_mains.py --help
python scripts/research_study.py --help
python scripts/research_study.py filters --help
python scripts/research_study.py fault-sweep --help
python scripts/research_study.py threshold-sweep --help
python scripts/research_study.py ablation --help
python scripts/research_study.py channel-thresholds --help
```

**Đạt:** parser trả trợ giúp, không cần thiết bị. Thu thật chưa được thực hiện trong đợt kiểm này. Trước khi chọn port và metadata thật phải xác nhận bo, GPIO/I2C, LED/driver, timing, cấu hình và điều kiện quang. Không dùng cổng ví dụ để tuyên bố đã nghiệm thu thu nhận.

[platformio.ini](../firmware/platformio.ini) là cấu hình build firmware; target compile chưa xác nhận bo thực. CI có job tùy chọn với PlatformIO 6.1.18, nhưng build đầy đủ không được chạy lại ở đợt này. Hai test native dùng hardware giả. [Giới hạn thiết bị](TECHNICAL_TUTORIAL.md#gioi-han).

Điều kiện chuyển giai đoạn: giữ được raw/config/seed và mô hình có kiểm soát để qua Simulation; suite/biên/hợp đồng và log đạt để qua Verification; chốt tiêu chí sai số, coverage, tỷ lệ loại nhầm trên dữ liệu phù hợp rồi đánh giá bộ lọc/ngưỡng đã khóa để qua Validation. Chỉ sau đó mới xét tích hợp với hồ sơ bo/timing và kế hoạch so sánh dữ liệu thật. Khi không đạt, ghi lỗi và quay lại mô hình/thí nghiệm tương ứng, không tự nâng trạng thái bằng đổi nhãn. Chưa có ngưỡng chấp nhận khoa học cuối cùng hoặc bằng chứng phần cứng.

<a id="ket-qua"></a>

## 13. Kết quả đã kiểm tra và truy vết bốn yêu cầu

Các kết quả ở bước 4–11 được kiểm lại ngày **26/10/2026** bằng venv sẵn có nêu ở bước 1. Bộ lệnh main/compare/nhiệt/quang/burst và nghiên cứu ba trial đều hoàn thành; hash input/config và 7 output của lượt core được đối chiếu. Hình `signals.png`, `mains.png` được tạo, không suy ra chất lượng khoa học chỉ từ việc có file. Log và output của một lượt nằm trong `CE_RUN`; thư mục tạm không thuộc clone và có thể bị hệ điều hành dọn, nên sao lưu vào nơi cá nhân cần giữ.

Khi tiếp tục phiên, thư mục tạm của lượt trước không còn; đã tái chạy và lưu hồ sơ cục bộ tại `output/documentation-final-2026-10-26/verification.json`: **41 lệnh đều mã 0**, **87 test đạt, không skip**, cùng hash dữ liệu/log và source/contract trước–sau không đổi. `logs/tests.log` là log suite; `run/` giữ dữ liệu và kết quả. Có **19 assertion biên bổ sung** được lưu riêng, không cộng vào 87 unittest. Thư mục này bị Git ignore, không có sẵn trong clone; người thực hành dùng các bước trên để tạo hồ sơ của mình trong `CE_RUN`. Tên đường dẫn local không phải một yêu cầu để chạy source.

| Yêu cầu nguyên văn | Tiêu chí kiểm tra tại đây | Module/giải pháp | Test và bằng chứng | Trạng thái, phần còn thiếu |
|---|---|---|---|---|
| **Yêu cầu cốt lõi là phải tìm hiểu và chốt được thuật toán phù hợp** | So cùng hỗ trợ; chọn development, không chọn lại ở validation | `scripts/compare_filters.py`, `nir_pipeline/research.py` | Bước 7/11, summary và tests so sánh/đóng băng lựa chọn | Đã triển khai nhưng chưa kiểm chứng đầy đủ; chưa chốt mục tiêu/tiêu chí và phương án cuối; tích hợp ứng viên mới nếu được chọn, rồi validation độc lập |
| **Sau khi thu được tín hiệu thì sẽ dùng Python để mô phỏng và xử lý tín hiệu. Ví dụ: sau khi đi qua firmware thu => có dữ liệu ban đầu nhiễu, rung tay, mẫu đo yếu, nhiễu sáng nhiệt,...** | Raw v2, truth riêng, seed lặp và pipeline dùng raw | `generate_fake_data.py`, `nir_pipeline/simulation.py`, `nir_pipeline/runner.py` | Bước 5/6; raw570, schema570/0, manifest và tests repeatability/truth | Đã triển khai và đã kiểm chứng trong mô phỏng/fixture; chưa validation bằng dữ liệu thật, mô hình rung/nhiệt/quang còn giả định |
| **Dùng Python để lọc nhiễu** | Đọc trước/sau lọc, RMSE và hỗ trợ, giữ raw | `nir_pipeline/signals.py`, `nir_pipeline/mains.py` | Bước 6/7/10; hash, 184 điểm core, test hỗ trợ/biên/ba harmonic | Đã triển khai và đã kiểm chứng trên fixture; chưa xác nhận hiệu năng phần cứng |
| **Set điều kiện: vd: biên độ quá nhỏ thì loại,...** | Đọc cờ frame/cụm, equality/empty/invalid, khảo sát ngưỡng | `nir_pipeline/core.py`, `nir_pipeline/schema.py` | Bước 4/6/11; `sample_summary.csv`, `rejected_log.csv`, tests gate/threshold | Đã triển khai và đã kiểm chứng quy tắc/biên; ngưỡng PROVISIONAL chưa hiệu chỉnh thực nghiệm |

Cần giữ mã nguồn cùng phiên bản, config, raw/truth, `environment.txt`, tests log, CSV/JSON/PNG và lệnh/seed. Manifest không hash toàn bộ tài liệu, test hoặc workflow; chỉ giữ commit ID chưa đủ khi checkout có sửa cục bộ. Không công bố dataset nhạy cảm hoặc hồ sơ cá nhân chỉ để chứng minh một lần chạy.

<a id="xu-ly-loi"></a>

## 14. Xử lý lỗi, dừng an toàn và chạy lại

| Triệu chứng | Nguyên nhân khả dĩ | Cách kiểm tra | Cách xử lý | Cách chạy lại |
|---|---|---|---|---|
| `command not found`, thiếu `venv`/pip | Chưa cài công cụ hoặc sai PATH | Chạy kiểm tra bước 1 | Cài đúng công cụ Python 3.11/venv qua nguồn của hệ điều hành | Bước 3 |
| Import lỗi hoặc version không khớp | Sai venv, pip khác Python | `python --version`, `python -m pip check`, đoạn import bước 3 | Kích hoạt đúng venv rồi cài requirements | Bước 3 rồi bước 4 |
| DNS/index khi cài package | Mạng/quyền truy cập package | Đọc lỗi pip, kiểm kết nối nguồn package | Sửa kết nối hoặc dùng bộ package đúng phiên bản đã có; ghi rõ phạm vi | Cài lại requirements, `pip check` |
| Không tìm thấy config/script/raw | Đứng sai thư mục hoặc biến `CE_RUN` mất | `pwd`, `printf '%s\n' "$CE_RUN"`, `ls` đường nhập | Về root đã xác nhận; gán lại đúng đường chạy cũ nếu mở terminal mới | Lệnh bị lỗi với đường tường minh |
| Raw/sidecar/output đã tồn tại | Script bảo vệ ghi đè | Đọc tên đường trong lỗi | Tạo lượt chạy/đường mới; giữ output cũ | Bước 5 hoặc nhánh tương ứng với tên mới |
| Header/metadata/schema sai | File sai phiên bản, hỏng hoặc mất mẫu | `--validate-only`, `invalid_records.csv` | Kiểm nguồn raw, schema và logger; không thêm timestamp giả | Validate rồi xử lý ở output mới |
| `CONFIG_MISMATCH` | Config lúc thu khác config phân tích | Đọc `config_version`, phần hardware, manifest | Giữ config lúc thu; dùng `--acquisition-config` khi phần hardware thực sự giống | Theo bước 8, output mới |
| Không có điểm sạch hoặc cụm REMEASURE | Tín hiệu yếu, nhiễu, thiếu context/hỗ trợ hoặc gate không đạt | Cờ frame/cụm, reject log, filter support | Tìm nguyên nhân; thu/mô phỏng lại có kiểm soát, không tự nới ngưỡng để che lỗi | Bước 5/6 với đầu vào và output mới |
| Hình không xuất hiện | Không bật `--plots` hoặc hiểu nhầm chế độ lưu | Kiểm PNG và log, không chờ cửa sổ | Dùng `--plots`, `MPLCONFIGDIR` ghi được; đọc bảng kèm hình | Output mới, cùng input |
| Profile TRIAL bị từ chối ở nguồn real | Dùng fixture như hiệu chuẩn thật | Kiểm source/status profile | Dùng đúng nguồn; cần hiệu chuẩn thực để có profile phù hợp | Lượt phân tích mới, không sửa status để vượt gate |
| Burst bị loại hoặc lỗi Nyquist/timing | Tốc độ, gap, clipping, residual không đạt | Burst summary, timestamp, config và sidecar | Sửa thiết kế thu hoặc thu lại; không sửa timestamp/raw | Nhánh burst với input/output mới |
| Native test skip | Thiếu compiler C++17 | `command -v g++`, chi tiết skip | Cài compiler phù hợp nếu cần native; báo đúng skip | Chạy suite và đọc tổng kết |
| Test fail/error | Môi trường, source hoặc hành vi sai đặc tả | `tests.log`, traceback, phiên bản | Lưu bằng chứng và tìm lỗi, không đổi test/thuật toán chỉ để qua | Chạy lại test bị ảnh hưởng rồi suite khi cần |

Các CLI mô phỏng/xử lý là batch hữu hạn. Có thể nhấn **Ctrl+C** để dừng; giữ raw và hồ sơ đã có, kiểm lại output/manifest trước khi dùng. Runner core/burst dùng staging rồi đổi tên khi hoàn tất, nhưng simulator sinh nhiều file liên tiếp nên dừng giữa chừng có thể để lại raw/sidecar chưa đủ; không coi file hiện diện là lượt chạy hoàn chỉnh. Khi thu serial trong tương lai, Ctrl+C cần được đối chiếu ACK STOP trong manifest; STOP chưa xác nhận thì không coi phiên thu hoàn chỉnh.

Để chạy lại từ đầu trong cùng terminal, tạo thư mục mới và cập nhật cache đồ thị; lệnh này **không xóa** output cũ:

```bash
CE_RUN="$(mktemp -d -t project-ce-run-XXXXXX)"
export CE_RUN
export MPLCONFIGDIR="$CE_RUN/mpl"
python -m pip freeze > "$CE_RUN/environment.txt"
printf 'Lượt mới: %s\n' "$CE_RUN"
```

Sau đó chạy lại từ bước 4 hoặc 5; các bước nhiệt/quang/nghiên cứu có phụ thuộc nêu riêng. Khi kết thúc có thể `deactivate`; việc này không xóa dữ liệu hoặc venv. Nếu cần giữ bằng chứng lâu dài, sao lưu thư mục chạy vào nơi lưu trữ phù hợp trước khi dọn thư mục tạm. Không có lệnh xóa hàng loạt trong quy trình này.

<a id="ho-so-tong-hop"></a>

## Hồ sơ kiểm chứng tổng hợp có thể chạy lại

Tại root và trong môi trường đã chuẩn bị, chọn thư mục chưa tồn tại:

```bash
.venv/bin/python scripts/verify_progress_report.py --output output/progress-report-new-run
```

[Script](../scripts/verify_progress_report.py) gọi 22 lệnh: pip check, suite, demo/validate/core, lặp seed, benchmark cơ bản/mở rộng, fault/threshold sweep, cộng dồn stage, burst, fixture nhiệt, reference quang và đề xuất ngưỡng. Nó không thay cấu hình vận hành; output của các nhánh được lưu riêng. Chỉ tạo READY.json khi lệnh và các đối chiếu đã hoàn tất; lỗi giữ log và FAILED.json. Đích đã tồn tại bị từ chối.

Đọc commands.json để biết argv/mã thoát, logs/tests.log cho suite, boundary_checks.json cho kiểm bổ sung riêng, report_evidence.json cho số liệu/hash/source trước–sau và plots/ cho hình định lượng. Lượt cục bộ 27/10/2026 có87 test không skip,33 kiểm bổ sung và67 đối chiếu hash đạt; không cộng thành 120 unittest. Các con số có phạm vi mô hình/fixture. Tài liệu hướng dẫn hiện hành cũng được kiểm cấu trúc riêng; không suy READY thành cài sạch, CI từ xa, kiểm bo hoặc độ đúng glucose.
