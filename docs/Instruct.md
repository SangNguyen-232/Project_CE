# Cài đặt, chạy và kiểm chứng Project_CE

Đây là nơi duy nhất chứa lệnh chạy chi tiết. Chạy tuần tự các khối Bash trong **cùng một terminal Bash**; các biến `CE_SOURCE`, `CE_ROOT`, `CE_RUN` được dùng xuyên suốt. Mọi dữ liệu/kết quả nằm trong thư mục tạm.

Lý thuyết và ngưỡng: [Tutorial](PROJECT_TUTORIAL.md#thuat-toan). Số liệu hiện hành: [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). Khai báo nguồn `real` trong CLI không phải chứng nhận dữ liệu đo thật.

## Yêu cầu hệ thống và workspace

- Bash, Git, Python 3.11; runtime tham chiếu Python 3.11.7. Đợt kiểm này dùng Linux; chưa xác nhận riêng môi trường Windows/macOS.
- `g++` hỗ trợ C++17 **tùy chọn**. Thiếu compiler thì hai test native skip; vẫn phải báo đúng số skip.
- PlatformIO **tùy chọn**, chỉ cần khi compile firmware. Target trong [platformio.ini](../firmware/platformio.ini) là cấu hình compile, chưa xác nhận tương đương bo thực. Hướng dẫn này không nạp firmware hay xác nhận thiết bị.
- Có kết nối tới nguồn package khi cài dependency. Phiên bản trực tiếp ghim trong [requirements.txt](../requirements.txt); giữ bản kê môi trường vì dependency gián tiếp chưa ghim toàn bộ.
- Có thể mở [Project_CE.code-workspace](../Project_CE.code-workspace) trong editor. Sau bước clone, mọi lệnh đều chạy ở root clone, không phải thư mục firmware.

<a id="clone-sach"></a>

## 1. Clone sạch và chụp tài liệu đang review

**Mục đích:** kiểm từ môi trường không có dữ liệu/venv cũ. **Điều kiện/CWD:** terminal ở root repo nguồn; năm tài liệu đích hiện diện. **Vào:** HEAD, diff và tài liệu đang review. **Ra:** clone, patch và bản chụp tài liệu trong thư mục tạm.

Git clone chỉ chứa nội dung đã commit. Vì đợt này không commit/push, phải apply diff và copy cả tài liệu chưa được Git theo dõi để kiểm đúng bản hiện tại. Đây là clone sạch ban đầu rồi áp bản chụp thay đổi; không khẳng định tài liệu mới đã nằm trong HEAD.

```bash
CE_SOURCE="$(pwd -P)"
CE_ROOT="$(mktemp -d -t project-ce-reproduce-XXXXXX)"
git diff HEAD --binary > "$CE_ROOT/review.patch"
git clone --no-hardlinks "$CE_SOURCE" "$CE_ROOT/Project_CE"
git -C "$CE_ROOT/Project_CE" apply --allow-empty "$CE_ROOT/review.patch"
for CE_DOC in README.md docs/Instruct.md docs/Map.md docs/DEFENSE_GUIDE.md docs/PROJECT_TUTORIAL.md; do
  cp "$CE_SOURCE/$CE_DOC" "$CE_ROOT/Project_CE/$CE_DOC"
done
cd "$CE_ROOT/Project_CE"
test ! -d data
test ! -d output
test ! -d .venv
```

**Xác minh:** các điều kiện cuối thành công; source/tài liệu clone khớp bản đang review. **Lỗi:** thiếu tài liệu hoặc chạy sai root thì dừng, không tuyên bố đã kiểm bản hiện tại. `data/` và `output/` bị [.gitignore](../.gitignore) loại nên clone không có dữ liệu; mọi dữ liệu phải tái tạo bằng simulator/các script.

<a id="cai-dat"></a>

## 2. Venv, dependency và cấu hình

**Mục đích:** cài đúng dependency. **Điều kiện/CWD:** đã clone, root clone. **Vào:** requirements. **Ra:** venv, bản kê môi trường và thư mục chạy mới, đều ngoài repo clone.

```bash
python3.11 -m venv "$CE_ROOT/venv"
source "$CE_ROOT/venv/bin/activate"
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$CE_ROOT/mpl"
export PIP_CACHE_DIR="$CE_ROOT/pip-cache"
python --version
python -m pip install -r requirements.txt
python -m pip check
python -m pip freeze > "$CE_ROOT/environment.txt"
CE_RUN="$(mktemp -d "$CE_ROOT/run-XXXXXX")"
export CE_RUN
```

**Xác minh:** Python thuộc venv, kiểm dependency không hỏng. **Lỗi DNS/index:** sửa kết nối rồi cài lại; không thay phiên bản hoặc source để né lỗi.

[calibration_config.json](../calibration_config.json) tách phần cứng, kênh, telemetry, Hampel, lọc, QC cụm và profile tùy chọn. `config_version` là metadata thu nhận; không đổi tùy tiện khi xử lý raw cũ. Config mang `PROVISIONAL`, phần cứng `UNVERIFIED`.

[Cấu hình](PROJECT_TUTORIAL.md#cau-hinh) và [bảng QC](PROJECT_TUTORIAL.md#nguong-qc) giải thích đơn vị/giới hạn. Mặc định bù nhiệt/đối chứng quang tắt. Characterization tạo config mới. Khi giữ nguyên phần cứng và phân tích lại bằng config mới, cung cấp config lúc thu như bước nhiệt bên dưới.

<a id="test"></a>

## 3. Unit/integration/native test

**Mục đích:** kiểm schema, xử lý, xuất, nghiên cứu và giao thức giả lập. **Điều kiện/CWD:** cài đặt đạt, root clone. **Vào:** source/tests/config. **Ra:** báo cáo terminal; fixture/build native nằm trong thư mục tạm của test.

```bash
if command -v g++ >/dev/null; then
  g++ --version
fi
python -m unittest discover -s tests -v
```

**Xác minh:** đọc kết luận cuối cùng và từng skip. Một số test chủ động gây lỗi STOP hoặc output trùng; thông báo lỗi đó phải đi kèm kết quả test đạt. **Fail/error:** dừng, lưu tên test/traceback/môi trường; không sửa thuật toán, ngưỡng hoặc test để làm qua. [Kết quả thực](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

<a id="du-lieu-mo-phong"></a>

## 4. Sinh dữ liệu sau thu nhận

**Mục đích:** tạo quan sát và truth riêng. **Điều kiện/CWD:** test đạt, root clone; đường ra mới. **Vào:** config gốc, seed tường minh. **Ra:** raw cùng sidecar mô phỏng trong `CE_RUN`.

```bash
python generate_fake_data.py --config calibration_config.json --output "$CE_RUN/raw.csv" --seed 42 --n 30
```

**Xác minh:** raw có header v2; `.truth.csv` và `.simulation.json` dùng cùng tên gốc, không đưa truth vào đầu vào xử lý. **Lỗi:** simulator từ chối ghi đè raw/sidecar; tạo lượt chạy mới. [Mô hình và ngoại lệ](PROJECT_TUTORIAL.md#mo-phong).

<a id="pipeline"></a>

## 5. Validate, pipeline và đọc output

**Mục đích:** kiểm CSV rồi xuất tín hiệu/QC. **Điều kiện/CWD:** đã sinh raw, root clone. **Vào:** raw và config lúc sinh. **Ra:** báo cáo validate, thư mục kết quả mới.

```bash
python signal_processing.py --input "$CE_RUN/raw.csv" --config calibration_config.json --data-source simulation --validate-only
python signal_processing.py --input "$CE_RUN/raw.csv" --config calibration_config.json --output "$CE_RUN/core" --data-source simulation --plots
```

Các module thư viện không có CLI riêng; pipeline gọi chúng theo [luồng xử lý](PROJECT_TUTORIAL.md#luong-xu-ly). **Lỗi schema/header:** kiểm raw, không thêm metadata giả. **Xác minh:** kiểm bảng/manifest dưới đây; mã thoát thành công không đảm bảo mọi cụm được chấp nhận hoặc tập sạch có dữ liệu.

| Output trong thư mục `core` | Cách đọc |
|---|---|
| `processed_signal.csv` | Mọi frame đã xử lý, pha nguồn, tín hiệu suy ra, cờ và quyết định |
| `sample_summary.csv` | Một dòng mỗi cụm; đọc cờ/quyết định trước khi dùng thống kê |
| `clean_dataset.csv` | Frame đủ điều kiện phân tích; không phải dataset glucose hoặc bảng trung bình |
| `rejected_log.csv` | Mọi điểm không vào tập sạch, kể cả thiếu hỗ trợ lọc hoặc cụm bị loại |
| `invalid_records.csv` | Bản ghi cách ly; có header cả khi không có dòng lỗi |
| `config_used.json`, `manifest.json` | Config thực dùng, nguồn, số lượng và provenance |
| `acquisition_config_used.json` | Chỉ xuất khi có config thu nhận cho phân tích lại |
| `signals.png` | Chỉ xuất khi bật vẽ; phải đọc cùng bảng/cờ |

```bash
python - <<'PY'
import hashlib, json, os
from pathlib import Path
run = Path(os.environ['CE_RUN'])
out = run / 'core'
manifest = json.loads((out / 'manifest.json').read_text())
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(run / 'raw.csv') == manifest['input_sha256']
assert digest(Path('calibration_config.json')) == manifest['config_sha256']
for name, expected in manifest['output_sha256'].items():
    assert digest(out / name) == expected, name
print(json.dumps(manifest['counts'], ensure_ascii=False, indent=2))
print('Nguồn:', manifest['data_source'], 'Đã xác nhận khoa học:', manifest['scientifically_validated'])
PY
```

**Xác minh:** assertion không lỗi; đối chiếu số đếm với [kết quả cùng lệnh/seed/config](DEFENSE_GUIDE.md#ket-qua-kiem-chung). Hash xác nhận nội dung khớp bản kê, không xác nhận đúng vật lý. Ô trống kết quả lọc là thiếu hỗ trợ, không tự đổi thành số không.

<a id="benchmark"></a>

## 6. Benchmark baseline

**Mục đích:** so sánh phương án vận hành trên cùng hỗ trợ, chọn development rồi đánh giá validation. **Điều kiện/CWD:** môi trường đạt, root clone; không cần raw trước đó. **Vào:** config/seed dưới; dữ liệu sinh trong bộ nhớ. **Ra:** thư mục comparison mới.

```bash
python scripts/compare_filters.py --config calibration_config.json --output "$CE_RUN/comparison" --seed 1000 --trials 3 --n 30 --validation-seed 2000 --validation-trials 3
```

**Xác minh:** `metrics.csv`, `summary.json`; kiểm seed không giao và lựa chọn development được giữ khi validation. Đọc RMSE cùng hỗ trợ/QC. **Lỗi:** sửa dải seed giao hoặc đường output đã có; không thay thuật toán. [Thiết kế benchmark](PROJECT_TUTORIAL.md#nghien-cuu).

<a id="nhiet-do"></a>

## 7. Characterization nhiệt mô phỏng

**Mục đích:** kiểm đường fit và áp dụng profile nhiệt. **Điều kiện/CWD:** root clone, đường ra mới, giữ cùng quang học giả định. **Vào:** fixture nhiệt riêng. **Ra:** raw/sidecar, config/báo cáo fit, bảng pipeline phân tích lại.

```bash
python generate_fake_data.py --config calibration_config.json --temperature-calibration --output "$CE_RUN/temperature.csv" --seed 42 --n 30
python scripts/characterize_signal.py --input "$CE_RUN/temperature.csv" --config calibration_config.json --mode temperature --data-source simulation --same-optical-sample --output "$CE_RUN/temp-config.json"
python signal_processing.py --input "$CE_RUN/temperature.csv" --config "$CE_RUN/temp-config.json" --acquisition-config calibration_config.json --output "$CE_RUN/temperature-core" --data-source simulation
```

**Xác minh:** profile `TRIAL`, báo cáo `.fit.json`, manifest có hash config phân tích và lúc thu. **Lỗi:** thiếu xác nhận cùng mẫu, nhóm không ổn định hoặc ngoài miền mô hình thì kiểm lại thiết kế. Fixture nhiệt có mô hình riêng; tham số nhiễu/scenario tổng quát không điều khiển nhánh này. Fit fixture không phải hiệu chuẩn thật. [Giải thích nhiệt](PROJECT_TUTORIAL.md#nhiet-do).

<a id="doi-chung-quang"></a>

## 8. Baseline quang và cuvette bẩn

**Mục đích:** kiểm sai lệch cố định và đối chứng có kiểm soát. **Điều kiện/CWD:** root clone, cùng mẫu/điều kiện quang giả định. **Vào:** nhóm sạch để fit, rồi raw đối chứng dùng config mới. **Ra:** profile/báo cáo fit và bảng QC.

```bash
python generate_fake_data.py --config calibration_config.json --fixed-optics --scenarios stable --output "$CE_RUN/clean.csv" --seed 42 --n 30
python scripts/characterize_signal.py --input "$CE_RUN/clean.csv" --config calibration_config.json --mode optical-reference --data-source simulation --same-optical-sample --output "$CE_RUN/optical-config.json"
python generate_fake_data.py --config "$CE_RUN/optical-config.json" --fixed-optics --scenarios stable dirty_cuvette --output "$CE_RUN/dirty.csv" --seed 42 --n 30
python signal_processing.py --input "$CE_RUN/dirty.csv" --config "$CE_RUN/optical-config.json" --output "$CE_RUN/optical-core" --data-source simulation
```

**Xác minh:** đọc cờ lệch baseline theo kênh, so với trường hợp tham chiếu tắt trong demo mặc định. **Lỗi:** không có nhóm sạch đạt QC hoặc đã thay nồng độ/hình học thì không dùng baseline đó. Cờ lệch baseline không tự xác định nguyên nhân vết bẩn. [Nguyên lý/giới hạn](PROJECT_TUTORIAL.md#doi-chung-quang).

<a id="burst"></a>

## 9. Burst và thành phần điện lưới

**Mục đích:** kiểm harmonic regression trên dữ liệu burst riêng. **Điều kiện/CWD:** root clone, đường ra mới; không dùng CSV frame thay burst. **Vào:** mô phỏng timestamp dưới. **Ra:** raw/truth burst, bảng lọc/tổng hợp/chẩn đoán pha, config/manifest và hình.

```bash
python scripts/process_mains.py --config calibration_config.json --simulate --data-source simulation --seed 42 --spike --plots --output "$CE_RUN/burst"
```

**Xác minh:** đọc `filtered_burst.csv`, `burst_summary.csv`, `phase_intensity_summary.csv`, `manifest.json`, `mains.png`. Chấp nhận pha không đồng nghĩa đạt QC frame đầy đủ. **Lỗi timing/Nyquist/clipping/residual:** thu lại hoặc đổi thiết kế, không sửa timestamp để vượt kiểm tra. [Thuật toán burst](PROJECT_TUTORIAL.md#burst).

<a id="nghien-cuu"></a>

## 10. Nghiên cứu mở rộng

**Mục đích:** kiểm ứng viên lọc, quét lỗi/ngưỡng và đóng góp từng bước. **Điều kiện/CWD:** root clone, đường ra mới; raw sạch đã qua characterization ở bước đối chứng. **Vào:** config/seed bên dưới. **Ra:** thư mục riêng cho từng nghiên cứu.

Đối số chung đứng trước tên lệnh con. Nhánh filters dùng độ dài tường minh phù hợp mức tối thiểu thực thi. CLI không có tùy chọn vẽ. Đây là thiết kế kiểm chứng gọn, không phải toàn bộ nghiên cứu mặc định nhiều trial.

```bash
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-filters" --seed 1000 --trials 3 --n 60 filters --validation-seed 2000
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-fault-sweep" --seed 1000 --trials 3 --n 30 fault-sweep
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-threshold-sweep" --seed 1000 --trials 3 --n 30 threshold-sweep
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/research-ablation" --seed 1000 --trials 3 --n 30 ablation
python scripts/research_study.py --config calibration_config.json --output "$CE_RUN/channel-thresholds" --seed 1000 --trials 3 --n 30 channel-thresholds --input "$CE_RUN/clean.csv" --sample SIM_01_S_00_stable --data-source simulation
```

**Xác minh:** các nhánh đầu có `metrics.csv`, `summary.json`; nhánh ngưỡng có `config_proposed.json`, `summary.json`. Không chép đề xuất đè config gốc. `median5` chưa phải giá trị hợp lệ của config vận hành.

**Giới hạn:** nhánh ngưỡng chưa tự kiểm invalid/QC/capture, thiếu hash/môi trường/mã trong báo cáo; giữ raw/config/bản kê riêng. Seed/trials/n không điều khiển phép fit trên CSV của nhánh này. [Hợp đồng nghiên cứu](PROJECT_TUTORIAL.md#nghien-cuu).

<a id="thu-that"></a>

## 11. Tra cứu CLI thu thật và firmware

**Mục đích:** xác nhận giao diện có sẵn mà không cần bo. **Điều kiện/CWD:** root clone, venv hoạt động. **Vào:** parser CLI. **Ra:** trợ giúp terminal; không mở serial.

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

**Xác minh:** các parser hiển thị trợ giúp thành công. **Thu thật chưa thực hiện:** cần xác nhận bo, GPIO/I2C, LED/driver, timing, cấu hình và điều kiện quang trước khi chọn cổng/metadata thật. Không đưa lệnh thu dùng cổng giả thành nghiệm thu đã chạy.

PlatformIO dùng [cấu hình firmware](../firmware/platformio.ini); build đầy đủ chưa tái chạy trong hồ sơ này. Native test chỉ compile controller với phần cứng giả. Khi có bo cần quy trình phần cứng riêng. [Giới hạn thiết bị](PROJECT_TUTORIAL.md#gioi-han).

<a id="xu-ly-loi"></a>

## 12. Xử lý lỗi và giữ hồ sơ

| Hiện tượng | Kiểm tra và xử lý |
|---|---|
| Import lỗi | Kiểm đúng venv, dependency và root clone |
| Raw/output đã tồn tại | Tạo lượt chạy mới từ đầu; giữ dữ liệu cũ để đối chiếu |
| Header/metadata sai | Đối chiếu schema; không thêm timing thiếu nguồn hoặc tự sửa raw |
| `CONFIG_MISMATCH` với config mới | Kiểm config lúc thu/phần cứng; xem bước phân tích lại nhiệt |
| Tập sạch rỗng | Đọc cờ frame/cụm và hỗ trợ lọc; không tự nới ngưỡng |
| Profile `TRIAL` bị từ chối ở nguồn real | Dùng đúng nguồn; không đổi status để vượt kiểm tra |
| Native test skip | Kiểm compiler; không gọi skip là xác nhận firmware |
| Test fail/error | Dừng, lưu traceback/môi trường; chỉ khôi phục lỗi do tinh gọn nếu có |

Giữ `CE_ROOT`: patch review, môi trường, raw/truth, config và kết quả. Manifest không hash toàn bộ tài liệu/test/workflow; muốn tái lập cần giữ cả bản tương ứng. Những tên output trong bảng là sản phẩm sinh ra, không phải file được version-control.

Tái lập đầy đủ bằng cách chạy tuần tự mục 1–11 trong cùng terminal, không dùng lại output cũ. [Hồ sơ kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung) phân biệt bước đã chạy, bước chưa chạy và mức bằng chứng.
