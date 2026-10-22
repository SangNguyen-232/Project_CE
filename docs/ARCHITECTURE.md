# Kiến trúc mã nguồn và hợp đồng dữ liệu

Luồng chính là mô phỏng → pipeline Python → chọn trên development → đánh giá validation. Công thức/QC ở [SPECIFICATIONS.md](SPECIFICATIONS.md), thiết kế đánh giá ở [RESEARCH.md](RESEARCH.md), lệnh ở [MANUAL.md](MANUAL.md). Firmware/logger chuẩn bị cho giai đoạn tích hợp sau.

<a id="arch-1"></a>

## 1. Các luồng xử lý

```text
Frame: generate_fake_data.py hoặc firmware MEAS → serial_logger.py
       → CSV v2 → signal_processing.py → runner.py → schema/acquisition
       → core/signals → bảng frame, bảng cụm, tập sạch và provenance
Benchmark: compare_filters.py → simulation.py → process_records/filter_segments
Mở rộng: research_study.py → research.py → simulation_ext/core/filters_ext
Burst: process_mains.py --simulate hoặc firmware BURST → capture_mains.py
       → CSV burst → process_mains.py → mains.py → bảng burst/chẩn đoán pha
Characterization: CSV có kiểm soát → characterize_signal.py → models.py → config + fit
```

Simulator trả bản ghi và truth riêng; truth chỉ phục vụ đánh giá sau xử lý. Hai benchmark chạy trong bộ nhớ, không thay kiểm tra CSV/capture của `runner.py`. Frame và burst là hai hợp đồng riêng; chẩn đoán burst thiếu telemetry để thay QC frame.

<a id="arch-2"></a>

## 2. Vai trò module

- [config.py](../nir_pipeline/config.py): cấu trúc config, miền giá trị và đơn vị; [schemas/](../schemas/): danh mục cột, JSON Schema, registry cờ QC.
- [schema.py](../nir_pipeline/schema.py), [acquisition.py](../nir_pipeline/acquisition.py): bản ghi, thứ tự/clock, cách ly lỗi và kiểm tra bằng chứng thu nhận.
- [core.py](../nir_pipeline/core.py), [signals.py](../nir_pipeline/signals.py): gate, Hampel, đoạn liên tục, MA/SG, Theil–Sen và QC cụm.
- [runner.py](../nir_pipeline/runner.py), [output_schema.py](../nir_pipeline/output_schema.py), [provenance.py](../nir_pipeline/provenance.py): điều phối frame, header ổn định, ghi bảng/hash/môi trường/mã, vẽ.
- [models.py](../nir_pipeline/models.py): fit mô hình nhiệt/baseline quang; [mains.py](../nir_pipeline/mains.py): hợp đồng và lọc burst.
- [simulation.py](../nir_pipeline/simulation.py), [simulation_ext.py](../nir_pipeline/simulation_ext.py): simulator gốc/mở rộng; [filters_ext.py](../nir_pipeline/filters_ext.py), [research.py](../nir_pipeline/research.py): ứng viên và phép đánh giá. Các script trong [scripts/](../scripts/) cung cấp CLI tương ứng.
- [serial_logger.py](../serial_logger.py): frame REQ/ACK và bằng chứng phiên thu; [main.cpp](../firmware/src/main.cpp): driver cảm biến, LED, ADC và vòng lặp; [protocol.h](../firmware/include/protocol.h)/[burst_protocol.h](../firmware/include/burst_protocol.h): máy trạng thái; [columns.h](../firmware/include/columns.h)/[board_config.h](../firmware/include/board_config.h): header/GPIO/I2C/settling.
- [tests/](../tests/), [firmware/test/native/](../firmware/test/native/): kiểm thử Python và C++ với phần cứng giả.

<a id="arch-3"></a>

## 3. Đầu vào và bằng chứng nguồn

- **Frame protocol 2:** firmware gửi 33 cột, host thêm `host_received_at_utc` thành 34; [columns.json](../schemas/columns.json) và `schema.py` định nghĩa hợp đồng.
- **Thu frame vào `raw.csv`:** `raw.csv.wire.bin`, `raw.csv.<token>.manifest.json`, `raw.csv.<token>.manifest.invalid_records.csv`.
- **Mô phỏng frame:** `raw.truth.csv`, `raw.simulation.json` bên cạnh raw; truth không truyền vào pipeline.
- **Burst protocol 1:** CSV 9 cột theo `mains.py`; thu `burst.csv` kèm `burst.wire.bin`, `burst.capture.json`.
- **Characterization:** config mới và `.fit.json`, có hash nguồn, trạng thái `TRIAL`/`EMPIRICAL`; điều kiện tại [đặc tả](SPECIFICATIONS.md#temperature).

Frame dùng `dev_ts_ms` để phân đoạn/tính dốc; host UTC là thời gian nhận theo hệ điều hành, không bảo đảm đồng bộ nguyên tử. Burst `dev_ts_us` ghi thời điểm đọc trả dữ liệu. Hành vi header/cách ly lỗi ở [SPECIFICATIONS.md](SPECIFICATIONS.md#record-validation).

<a id="outputs"></a>

### Đầu ra frame và burst

- `processed_signal.csv`: mọi frame đã xử lý, pha nguồn, đại lượng suy ra, giá trị lọc và quyết định.
- `sample_summary.csv`: thống kê cụm; `I<λ>_mean_mv` và `I<λ>_filtered_mean_mv` có thể dùng tập điểm khác nhau.
- `clean_dataset.csv`: từng frame `accepted_for_analysis=true`, không phải bảng trung bình.
- `rejected_log.csv`: điểm không vào tập sạch; `invalid_records.csv`: bản ghi bị cách ly.
- `config_used.json`, `manifest.json`: cấu hình, nguồn, số lượng, trạng thái khoa học và provenance; thêm `acquisition_config_used.json` khi phân tích lại với config lúc thu.
- `signals.png`: khi bật `--plots`. Header được `output_schema.py` giữ ổn định kể cả bảng rỗng.

Burst xuất `filtered_burst.csv`, `burst_summary.csv`, `phase_intensity_summary.csv`, config/manifest, thêm `mains.png` khi vẽ. Mô phỏng burst còn lưu `raw_burst.csv`, `truth.csv`. Các nhãn chẩn đoán pha không đồng nghĩa đạt QC frame.

<a id="benchmark-contract"></a>
<a id="extended-research-contract"></a>

### Đầu ra nghiên cứu

Hai CLI benchmark và các sweep/ablation xuất `metrics.csv`, `summary.json`; `channel-thresholds` xuất `config_proposed.json`, `summary.json`. Trường kết quả, ngoại lệ provenance và cách đọc được tập trung tại [benchmark ba phương án](RESEARCH.md#comparison-contract) và [schema mở rộng](RESEARCH.md#research-outputs). Các công cụ không tự thay config gốc hoặc lưu đồ thị benchmark.

### Provenance và cách ghi

[code_identity()](../nir_pipeline/provenance.py) ghi HEAD cùng hash Python trong package/scripts và ba CLI gốc; hash hợp đồng bao gồm schemas, requirements và firmware. Working tree có thể khác HEAD; tái lập cần giữ config, mã, tài liệu/test/workflow và các hash, không chỉ phiên bản `3.1.0`.

`runner.py`/CLI xử lý burst dùng staging rồi rename. CLI nghiên cứu ghi trực tiếp vào thư mục mới; nhánh ngưỡng kênh còn thiếu hash/môi trường/mã và kiểm tra capture/QC, xem [giới hạn](RESEARCH.md#channel-thresholds). SHA-256 phát hiện thay đổi so với bản kê, không xác nhận độ đúng vật lý.

<a id="arch-4"></a>

## 4. Đồng bộ hợp đồng và CI

Khi sửa mã, rà soát theo loại thay đổi:

- **Cột frame:** firmware columns/protocol, schemas, parser/output schema, logger, simulator và test.
- **Burst:** burst protocol/main, `mains.py`, hai CLI burst và test native/Python.
- **Config/QC:** config JSON, validator, core/signals, registry cờ, test và đặc tả.
- **GPIO/ADC/bo:** board config/main/PlatformIO, metadata bắt tay và config host.
- **Đầu ra:** runner/output schema, script sử dụng và danh mục phía trên.
- **Thiết kế nghiên cứu:** simulator/filter/research/CLI liên quan, test, workflow, RESEARCH và MANUAL; đối chiếu bằng chứng bảo vệ khi hành vi thay đổi.

[tests.yml](../.github/workflows/tests.yml) chạy discovery và demo frame, benchmark ba phương án, nhiệt, đối chứng quang, burst khi push/PR/workflow thủ công. Benchmark CI chỉ dùng 3 seed/tập, 30 frame/kịch bản; không thay nghiên cứu 20 seed/tập. Hai bài native chạy khi có `g++`, dùng phần cứng giả. Discovery sẽ thu nhận `test_research.py`, nhưng workflow chưa có smoke CLI riêng cho năm lệnh nghiên cứu mới.

Job firmware chỉ compile khi `workflow_dispatch` và `build_firmware=true` (mặc định false), dùng PlatformIO 6.1.18; không nạp/đo bo. Kết quả cục bộ và ánh xạ kiểm thử tại [DEFENSE_GUIDE.md](DEFENSE_GUIDE.md#extended-research-evidence), cách chạy tại [MANUAL.md](MANUAL.md#instruct-3); không suy ra trạng thái CI từ xa.

<a id="arch-5"></a>

## 5. Workspace và tệp cục bộ

[Project_CE.code-workspace](../Project_CE.code-workspace) mở root Python và `firmware/`; lệnh PlatformIO dùng `-d firmware`. Target `esp32-s3-devkitc-1` chưa xác nhận tương đương bo thực. [.gitignore](../.gitignore) loại môi trường, `data/`, `output/`, cache/build, wire/log; các kết quả cục bộ đã được dọn. Muốn giữ một nghiên cứu, lưu riêng raw/sidecar/config/mã/báo cáo hoặc tái lập bằng manual.
