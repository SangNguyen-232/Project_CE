# Kiến trúc mã nguồn và hợp đồng dữ liệu

Tài liệu này mô tả **mã ở đâu, dữ liệu đi đâu và những hợp đồng cần đồng bộ**. Công thức và QC xem [SPECIFICATIONS.md](SPECIFICATIONS.md); lệnh thực thi xem [MANUAL.md](MANUAL.md); lập luận bảo vệ xem [DEFENSE_GUIDE.md](DEFENSE_GUIDE.md).

**Simulation-First:** luồng nghiên cứu chính là simulator → pipeline Python → so sánh development → đánh giá validation độc lập về seed. `compare_filters.py` dùng truth cho đánh giá sau xử lý; quyết định pipeline không đọc truth. Firmware/logger được giữ làm nhánh tích hợp sau. Các kiểm thử và mô phỏng có thể chạy khi chưa nối bo hoặc cảm biến.

<a id="arch-1"></a>

## 1. Các luồng xử lý

```text
Mô phỏng:  generate_fake_data.py -> CSV 34 cột + truth + simulation manifest
Thu thật sau: firmware (MEAS, protocol 2) -> serial_logger.py -> CSV 34 cột
                                     |
                                     v
signal_processing.py -> runner.py -> schema/acquisition -> core/signals -> đầu ra

Nghiên cứu bộ lọc: compare_filters.py -> simulate -> process_records
                                       |              |
                                    truth          cùng mask KEEP
                                       |              v
                                       +----> none / MA / SG trên giao hỗ trợ
                                                      |
                                         chọn development -> đánh giá validation

Burst mô phỏng: process_mains.py --simulate -> CSV burst + truth
Thu thật sau: firmware (BURST, protocol 1) -> capture_mains.py -> CSV 9 cột
                                     |
                                     v
process_mains.py -> mains.py -> các bảng burst và chẩn đoán ba pha

Characterization: CSV cùng điều kiện quang -> characterize_signal.py -> models.py
                                     -> config mới + báo cáo .fit.json
```

Frame và burst là hai luồng riêng; kết quả burst không thay thế QC frame có telemetry nhiệt/ánh sáng. Firmware không thêm bộ làm mượt theo thời gian. Các chế độ ADC và tốc độ thực được giải thích tại [đặc tả bộ lọc](SPECIFICATIONS.md#filters).

Nhánh benchmark tạo bản ghi và truth trong bộ nhớ, gọi trực tiếp `process_records()`; không đi qua logger, bước đọc/kiểm tra CSV hoặc bằng chứng thu nhận của `runner.py`. Vì vậy benchmark kiểm tra thuật toán trên dữ liệu simulator hợp lệ, còn demo frame và kiểm thử schema/logger kiểm tra các hợp đồng vào/ra tương ứng. Truth chỉ tham gia tính sai số sau xử lý. `compare_study()` giữ nguyên đề xuất development trước khi đánh giá validation; cả hai tập dùng cùng cấu hình và điều kiện mô phỏng.

<a id="arch-2"></a>

## 2. Vai trò các thành phần

| Thành phần | Trách nhiệm |
| :--- | :--- |
| `generate_fake_data.py`, `nir_pipeline/simulation.py` | Sinh bản ghi mô phỏng và truth tách biệt |
| `serial_logger.py` | Bắt tay REQ/ACK, thu frame, giữ bytes nguồn và hồ sơ phiên thu |
| `signal_processing.py`, `nir_pipeline/runner.py` | CLI xử lý frame; điều phối đọc, QC, xuất kết quả và vẽ |
| `nir_pipeline/config.py` | Nạp/kiểm tra cấu hình; mặc định và đơn vị |
| `nir_pipeline/schema.py`, `acquisition.py` | Kiểm tra CSV, thứ tự/clock và bằng chứng thu nhận |
| `nir_pipeline/core.py`, `signals.py` | Gate, Hampel, phân đoạn, MA/SG, Theil–Sen và QC cụm |
| `nir_pipeline/models.py`, `scripts/characterize_signal.py` | Fit mô hình nhiệt hoặc baseline quang trong điều kiện kiểm soát |
| `nir_pipeline/mains.py`, `scripts/capture_mains.py`, `scripts/process_mains.py` | Hợp đồng và thu/xử lý burst |
| `nir_pipeline/output_schema.py`, `provenance.py` | Header đầu ra, CSV/JSON, SHA-256, môi trường và danh tính mã |
| `firmware/src/main.cpp` | Driver cảm biến, chuyển LED, cấu hình/chuyển đổi ADC và vòng lặp |
| `firmware/include/protocol.h`, `burst_protocol.h` | Máy trạng thái frame/burst và REQ/ACK |
| `firmware/include/columns.h`, `board_config.h` | Header frame, GPIO, địa chỉ I2C và settling |
| `schemas/` | Danh mục cột, JSON Schema và registry cờ QC |
| `tests/`, `firmware/test/native/` | Kiểm thử Python và giao thức C++ với phần cứng giả |
| `scripts/compare_filters.py` | So sánh bộ lọc, điều kiện nhiễu, chọn bằng development và đánh giá validation bằng seed riêng |
| `.github/workflows/tests.yml` | CI mặc định kiểm thử/mô phỏng; build firmware chỉ khi chạy thủ công và bật `build_firmware` |

<a id="arch-3"></a>

## 3. Hợp đồng đầu vào và bằng chứng nguồn

| Luồng | Schema và tệp đi kèm |
| :--- | :--- |
| Frame protocol 2 | Firmware 33 cột; host thêm `host_received_at_utc` thành 34. Nguồn: [columns.json](../schemas/columns.json), [schema.py](../nir_pipeline/schema.py) |
| Thu frame vào `raw.csv` | Bytes nguồn: `raw.csv.wire.bin`; phiên thu: `raw.csv.<token>.manifest.json`; sidecar lỗi: `raw.csv.<token>.manifest.invalid_records.csv` |
| Mô phỏng vào `raw.csv` | `raw.truth.csv`, `raw.simulation.json`; truth chỉ phục vụ đánh giá |
| Burst protocol 1 | CSV 9 cột, theo [mains.py](../nir_pipeline/mains.py); `dev_ts_us` là clock thiết bị tại lúc đọc trả dữ liệu |
| Thu burst vào `burst.csv` | `burst.wire.bin`, `burst.capture.json` |
| Characterization | Config mới và báo cáo `.fit.json`, có hash nguồn và trạng thái `TRIAL`/`EMPIRICAL` |

Host UTC lấy từ đồng hồ hệ điều hành, không bảo đảm đồng bộ nguyên tử. Frame dùng `dev_ts_ms` để phân đoạn và tính dốc; giữ riêng clock thiết bị và thời gian nhận. SHA-256 kiểm tra sự thay đổi so với bản kê, không xác nhận độ đúng vật lý. Hành vi đọc/cách ly lỗi xem [đặc tả](SPECIFICATIONS.md#record-validation).

<a id="outputs"></a>

### Đầu ra frame

| Tệp | Nội dung |
| :--- | :--- |
| `processed_signal.csv` | Tất cả frame đã xử lý: pha nguồn, đại lượng suy ra, lọc, cờ và quyết định |
| `sample_summary.csv` | Thống kê cụm: `I850_mean_mv`, `I850_filtered_mean_mv`, SD/CV/Trend và hai kênh còn lại |
| `clean_dataset.csv` | Từng frame có `accepted_for_analysis=true`; không phải bảng trung bình |
| `rejected_log.csv` | Điểm không vào tập sạch: lỗi frame, lỗi cụm hoặc thiếu cửa sổ lọc |
| `invalid_records.csv` | Bản ghi bị cách ly do dữ liệu hoặc bằng chứng thu nhận không hợp lệ |
| `config_used.json`, `manifest.json` | Cấu hình, nguồn, môi trường, hash và số lượng; trạng thái xác nhận khoa học |
| `signals.png` | Đồ thị khi dùng `--plots` |

Header frame do [output_schema.py](../nir_pipeline/output_schema.py) quản lý, kể cả đầu ra rỗng. Khi dùng `--acquisition-config`, runner còn lưu `acquisition_config_used.json`. Burst xuất `filtered_burst.csv`, `burst_summary.csv`, `phase_intensity_summary.csv`, config/manifest và `mains.png` nếu yêu cầu vẽ. Bộ mô phỏng burst còn xuất `raw_burst.csv`, `truth.csv`.

<a id="benchmark-contract"></a>

### Đầu ra nghiên cứu bộ lọc

`compare_filters.py` chỉ ghi **`metrics.csv` và `summary.json`**, không tự lưu raw/truth hoặc bản sao `config_used.json`. Cần lưu riêng đúng tệp cấu hình đã dùng. Hợp đồng chi tiết của tham số và trường kết quả nằm tại [SPECIFICATIONS.md](SPECIFICATIONS.md#comparison-contract).

- `metrics.csv`: một dòng cho mỗi seed × kịch bản × phương án; có `split=development/validation` khi bật validation. Ba phương án dùng cùng mask và giao hỗ trợ; `group_decision` là quyết định của pipeline với bộ lọc đang cấu hình, không phải ba lần QC riêng.
- `summary.json`: đề xuất từ RMSE `stable` của development, đánh giá phương án đó trong `validation`, điều kiện nhiễu, seed, hash cấu hình/metrics, môi trường và danh tính mã. Không có validation nếu không truyền `--validation-seed`.
- `git_commit` là HEAD khi chạy, có thể chưa chứa thay đổi của working tree. `source_sha256` và `contract_sha256` ghi hash các tệp mã/hợp đồng được liệt kê; khi tái lập phải đối chiếu chúng cùng `config_sha256`, không chỉ so commit hoặc phiên bản `3.1.0`. Các hash này không bao gồm toàn bộ tài liệu, test và workflow; muốn lưu trọn trạng thái nghiên cứu cần giữ thêm các tệp đó.

<a id="arch-4"></a>

## 4. Đồng bộ khi thay đổi

Rà soát các nơi dưới đây theo loại thay đổi; chỉ sửa nơi bị ảnh hưởng, không thay giao thức chỉ vì đổi một ngưỡng cấu hình.

| Thay đổi | Các nơi cần rà soát |
| :--- | :--- |
| Cột frame | `columns.h`, `protocol.h`, `schemas/columns.json`, `raw_v2.schema.json`, `schema.py`, `output_schema.py`, logger, simulator và kiểm thử |
| Burst | `burst_protocol.h`, `main.cpp`, `mains.py`, hai CLI burst và kiểm thử native/Python |
| Cấu trúc config hoặc cờ QC | `calibration_config.json`, `config.py`, `core.py`/`signals.py`, `schemas/qc_registry.json`, kiểm thử và đặc tả |
| GPIO, ADC hoặc bo mạch | `board_config.h`, `main.cpp`, `platformio.ini`, metadata bắt tay và cấu hình host |
| Tên/header đầu ra | `runner.py`, `output_schema.py`, script sử dụng kết quả và bảng đầu ra ở trên |
| Tham số hoặc cách chọn/đánh giá bộ lọc | `compare_filters.py`, `simulation.py`, `signals.py`, `tests/test_pipeline.py`, workflow CI; hợp đồng benchmark, hướng dẫn chạy và bằng chứng trong cẩm nang |

### Kiểm thử và CI theo giai đoạn

[tests.yml](../.github/workflows/tests.yml) chạy job Python khi `push`, `pull_request` hoặc `workflow_dispatch`: kiểm tra dependencies, bộ kiểm thử và các demo frame, development/validation, bù nhiệt, đối chứng quang, burst. Benchmark CI chỉ dùng 3 seed mỗi tập và 30 frame/kịch bản để kiểm tra quy trình; đó không phải báo cáo nghiên cứu 20 + 20 seed ở cẩm nang. Hai kiểm thử C++ native vẫn thuộc bộ kiểm thử Python, chạy khi có `g++` và dùng phần cứng giả.

Job firmware chỉ chạy khi sự kiện là `workflow_dispatch` và `build_firmware=true` (mặc định `false`); job này cài PlatformIO 6.1.18 rồi compile, không nạp bo hoặc đo thật. Việc khai báo workflow chưa chứng minh một lượt CI từ xa đã thành công; kết quả cục bộ hiện được ghi ở [MANUAL.md](MANUAL.md#instruct-3).

<a id="arch-5"></a>

## 5. Workspace và dữ liệu sinh ra

[Project_CE.code-workspace](../Project_CE.code-workspace) mở gốc repository và `firmware/`. PlatformIO có project root trong `firmware`; các lệnh build dùng `-d firmware`. `esp32-s3-devkitc-1` là compile target, chưa xác nhận bo mạch thực tế tương đương.

Theo [.gitignore](../.gitignore), `.venv/`, `data/`, `output/`, `firmware/.pio/` và wire/log cục bộ không được đưa vào Git. Muốn giữ bằng chứng thực nghiệm, cần lưu riêng cả raw, sidecar, cấu hình và kết quả; một đường dẫn trong tài liệu không thay cho việc lưu dữ liệu.
