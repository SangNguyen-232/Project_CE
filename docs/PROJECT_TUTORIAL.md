# Project_CE: từ phép đo NIR đến xử lý tín hiệu và QC

Tài liệu này giải thích nền tảng, công thức, ngưỡng và toàn bộ logic thuật toán của repository.
Lệnh cài đặt/chạy chỉ có trong [Instruct](Instruct.md); kết quả thực thi chỉ có tại [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).
Ví dụ số dưới đây là **ví dụ tính tay do người viết đặt ra**, không phải số đo hoặc kết quả chạy phần mềm.

Lộ trình đọc: [phạm vi](#pham-vi) → [NIR và cuvette](#nir-va-cuvette) → [yêu cầu](#yeu-cau) → [kiến trúc](#kien-truc) → [dữ liệu](#du-lieu) → [thuật toán](#thuat-toan) → [nghiên cứu](#nghien-cuu) → [kiểm thử](#kiem-thu).
Khi đọc source, dùng [bản đồ file](#cau-truc-file); khi giải thích một lần đo bị loại, dùng [bảng ngưỡng QC](#nguong-qc) rồi [quy tắc QC cụm](#qc-cum).

<a id="pham-vi"></a>

## 1. Bài toán và giới hạn của sản phẩm hiện tại

Theo **bối cảnh đề cương do người dùng cung cấp**, Giai đoạn 1 hướng đến phần cứng NIR ba bước sóng 850/940/1050 nm, đo cuvette chứa dung dịch glucose pha trong nước cất ở nhiều nồng độ, xây dataset NIR–glucose in-vitro và phân tích thăm dò EDA.
Repository không chứa Proposal gốc để xác minh nguyên văn; không viện dẫn số mục, Bảng hoặc Task của Proposal như một nguồn đã đọc.

Nhánh hiện tại thực hiện **Simulation-First**: tạo quan sát điện áp có kiểm soát, xử lý nhiễu và quyết định chất lượng bằng Python.
Firmware và logger chuẩn bị hợp đồng cho giai đoạn thu thật.
Chưa có dataset glucose đo thật, EDA trên dataset đó hoặc mô hình dự đoán nồng độ trong source hiện tại.
Đây là khoảng cách công việc cần hoàn thành tiếp, không thể lấp bằng cách đổi nhãn một tệp mô phỏng thành dữ liệu thật.

Đầu vào của pipeline là các điện áp, telemetry và metadata; đầu ra là điện áp suy ra/đã lọc cùng quyết định frame và cụm.
Cột `concentration` giữ nhãn mẫu và giúp kiểm tra sự nhất quán metadata; nó không làm đáp án cho bộ lọc và không được pipeline dự đoán lại.
Một cụm `ACCEPTED` chỉ đạt chính sách QC đang cấu hình, không tự bảo đảm điện áp đúng tuyệt đối hoặc nồng độ đúng.

Các nhãn được dùng nhất quán trong [Map](Map.md):

- **HOÀN THÀNH:** có mã trong đường runner/CLI liên quan, test hành vi, lệnh trong Instruct và kết quả thực thi xác nhận.
- **MỘT PHẦN:** có mã nhưng còn thiếu tích hợp, test hoặc kiểm chứng; phải chỉ rõ phần thiếu.
- **CHƯA TRIỂN KHAI:** chưa có mã hoặc mới là kế hoạch.
- **SIMULATION_ONLY:** kết luận dựa trên dữ liệu tổng hợp trong mô hình đã công bố.
- **FIXTURE_TEST:** dữ liệu/phần cứng giả được dựng để xác nhận hành vi phần mềm.
- **REAL_UNVALIDATED:** dữ liệu thu thật chưa được xác nhận đo lường; hiện chưa có bằng chứng dữ liệu thật đã xác nhận.

Không dùng nhãn dữ liệu thay cho trạng thái chức năng.
Một bộ lọc có thể HOÀN THÀNH trong phạm vi SIMULATION_ONLY nhưng phần xác nhận thiết bị vẫn CHƯA TRIỂN KHAI.
`PROVISIONAL` là trạng thái ngưỡng thử nghiệm; `UNVERIFIED` và `verified=false` là trạng thái phần cứng hiện hành trong [cấu hình](../calibration_config.json).

<a id="nir-va-cuvette"></a>

## 2. NIR, transmittance, Beer–Lambert và cuvette

NIR là ánh sáng cận hồng ngoại; tên kênh trong dự án chỉ ba bước sóng danh định.
Ở mức phần mềm hiện có, đại lượng được lưu là **điện áp mV** của chuỗi thu quang, chưa phải công suất quang tuyệt đối.
Một phép đo quang cần phân biệt ánh sáng tới mẫu, ánh sáng qua mẫu và đáp ứng của mạch điện biến ánh sáng thành điện áp.

### 2.1. Transmittance và absorbance trong mô hình lý thuyết

Ký hiệu công suất phổ tham chiếu là $P^0_\lambda$ và công suất sau mẫu là $P_\lambda$.
Transmittance và absorbance được viết:

$$T_\lambda=\frac{P_\lambda}{P^0_\lambda},\qquad A_\lambda=-\log_{10}T_\lambda.$$

Với chùm đơn sắc phù hợp, môi trường đồng nhất và các giả thiết Beer–Lambert, quan hệ lý tưởng là:

$$A_\lambda=\varepsilon_\lambda c l.$$

Ở đây $c$ là nồng độ, $l$ là chiều dài đường quang, còn $\varepsilon_\lambda$ là hệ số hấp thụ theo bước sóng; các đơn vị phải tương thích.
Định nghĩa và điều kiện băng phổ hẹp được trình bày trong [IUPAC Gold Book — Beer–Lambert law](https://goldbook.iupac.org/terms/view/B00626).

Ví dụ tính tay: nếu mẫu cho công suất bằng một nửa tham chiếu thì $T=0.5$ và $A\approx0.301$.
Ví dụ này chỉ minh họa quan hệ logarithm, không gán đáp ứng đó cho glucose hoặc cho thiết bị của dự án.

**Source hiện không tính transmittance/absorbance, không chứa hệ số hấp thụ đã hiệu chuẩn và không suy nồng độ từ Beer–Lambert.**
Tỷ số hai điện áp chỉ có thể đại diện tỷ số quang khi quan hệ điện–quang, phép trừ nền, điều kiện tham chiếu và miền tuyến tính đã được xác nhận.
Không suy ra điều đó chỉ vì một cột có tên cường độ hoặc vì hai đường điện áp trông tương tự.

### 2.2. Cuvette làm gì và vì sao cần kiểm soát?

Cuvette giữ mẫu trong đường quang có hình học xác định.
Chiều dài đường quang, hướng đặt, bề mặt, mức dung dịch và vị trí nguồn/đầu thu cần được giữ nhất quán khi so mẫu.
Một vết bẩn hoặc bọt khí có thể thay đổi tín hiệu mà không phải thay đổi nồng độ cần đo.
Nguồn LED hoặc hình học thay đổi cũng có thể làm đổi mức điện áp.

Độ ổn định theo thời gian và độ đúng của mức tín hiệu là hai thuộc tính khác nhau.
Một cuvette bẩn ổn định có thể tạo chuỗi điện áp ít dao động nhưng lệch khỏi điều kiện sạch.
Đó là lý do [QC cụm](#qc-cum) và [đối chứng quang](#doi-chung-quang) có vai trò khác nhau.

Tham chiếu phải phù hợp mục đích đo và điều kiện áp dụng; tài liệu [NIST về truy xuất chuẩn quang phổ](https://www.nist.gov/programs-projects/traceability-molecular-spectrophotometry) cũng nêu việc dùng chuẩn transmittance/absorbance trong phạm vi điều kiện được chỉ định.
Baseline phần mềm của dự án chưa phải một chuẩn quang được chứng nhận.
Muốn đi từ nhánh hiện tại đến dataset NIR–glucose cần thiết kế mẫu/đối chứng, đo thật có hồ sơ, xác nhận hệ quang–điện và đánh giá độc lập.

<a id="yeu-cau"></a>

## 3. Yêu cầu chức năng và phi chức năng

Bốn yêu cầu hiện tại được truy vết chi tiết tại [Map](Map.md).
Ở đây chúng được nối với câu hỏi kỹ thuật mà người đọc cần trả lời:

1. **Tìm hiểu, so sánh và lựa chọn thuật toán:** xác định tín hiệu cần giữ, lỗi cần loại, tiêu chí chọn và phạm vi xác nhận.
2. **Mô phỏng đầu ra sau thu nhận bằng Python:** tạo đúng quan sát mà pipeline nhận, giữ truth riêng, thay seed và điều kiện trong mô hình.
3. **Lọc nhiễu/xử lý tín hiệu bằng Python:** tính hiệu nền, phát hiện ngoại lai, lọc theo thời gian và bảo toàn dữ liệu nguồn.
4. **Đặt điều kiện chất lượng/loại bỏ:** công bố ngưỡng, số liệu tối thiểu, hỗ trợ cửa sổ và lý do cần đo lại.

Yêu cầu phi chức năng đi kèm:

- Không sửa raw để khiến một lần đo bất lợi trở thành hợp lệ.
- Không sắp xếp, bù mẫu hoặc nội suy để che lỗi thứ tự và khoảng mất dữ liệu.
- Không cho pipeline nhìn đáp án truth khi quyết định gate, mask hoặc QC.
- Không báo sai số bằng không khi không có điểm đủ hỗ trợ để tính.
- Ghi được cấu hình, nguồn, mã, môi trường và dấu vân tay nội dung cho đường chạy hỗ trợ provenance.
- Không gộp kết quả FIXTURE_TEST/SIMULATION_ONLY thành xác nhận phần cứng hoặc định lượng glucose.

Yêu cầu 1 vẫn **MỘT PHẦN** ở mức chọn phương án cuối: nhánh nghiên cứu có nhiều ứng viên, nhưng median/EMA/Kalman chưa tích hợp vào cấu hình vận hành.
Yêu cầu 2/3/4 được xét **HOÀN THÀNH trong phạm vi phần mềm SIMULATION_ONLY** khi đủ các điều kiện nghiệm thu ở Map và hồ sơ chạy từ clone sạch.
Tích hợp median, ngưỡng từ thu ổn định, mô hình nhiệt vật lý và xác nhận phần cứng còn **MỘT PHẦN**.
Dataset glucose thật và EDA vật lý là **CHƯA TRIỂN KHAI**.
Số liệu xác nhận và điều kiện chạy nằm duy nhất tại [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

<a id="kien-truc"></a>

## 4. Kiến trúc: quan sát, xử lý và đánh giá

Luồng frame mô phỏng: [bộ sinh](../generate_fake_data.py) ghi CSV v2 trực tiếp; luồng frame thu thật: firmware MEAS → [logger](../serial_logger.py) → CSV v2.
Hai nguồn CSV cùng đi qua [CLI xử lý](../signal_processing.py) → [runner](../nir_pipeline/runner.py) → parser/capture verification → core/signals → bảng kết quả.
Luồng đánh giá dùng simulator và truth riêng để chấm phương án sau khi xử lý.
Hai benchmark xử lý trong bộ nhớ; chúng không thay việc kiểm CSV/capture của runner.

Luồng burst thu thật: firmware BURST → [thu burst](../scripts/capture_mains.py) → CSV burst → [CLI burst](../scripts/process_mains.py).
Luồng burst mô phỏng do chính CLI burst tạo quan sát; cả hai cùng dùng [mains](../nir_pipeline/mains.py) để tạo kết quả từng burst/chẩn đoán pha.
Frame và burst là hai hợp đồng riêng, có clock và telemetry khác nhau.
Luồng characterization là CSV có kiểm soát → [CLI characterization](../scripts/characterize_signal.py) → [models](../nir_pipeline/models.py) → config mới và fit report.

Đường thu thật dự kiến gồm LED/driver → mẫu/cuvette → OPT101 → ADS1115 → ESP32 → Serial → máy tính.
TMP117 cung cấp nhiệt độ, TSL2591 cung cấp telemetry ánh sáng môi trường.
Đây là sơ đồ chức năng theo source, chưa là sơ đồ đấu nối đã nghiệm thu.

Pipeline frame hiện là **xử lý batch sau khi có CSV**.
Hampel và các bộ lọc cửa sổ dùng điểm phía sau; QC còn cần thống kê cả cụm.
Logger thu liên tục không có nghĩa bộ lọc đã streaming trên bo hoặc trả quyết định tức thời.
Các bước triển khai nằm tại [Instruct — pipeline](Instruct.md#pipeline) và [thu thật](Instruct.md#thu-that).

<a id="cau-truc-file"></a>

## 5. Bản đồ source và quan hệ phụ thuộc

Mỗi nhóm dưới nối vai trò → đầu vào → xử lý/hàm → đầu ra → kiểm chứng.
Tên test chỉ mô tả hành vi được kiểm, không thay cho kết quả chạy mới.
Hướng dẫn vận hành và giải thích lỗi tập trung tại [Instruct](Instruct.md).

### 5.1. Các CLI ở root

[`generate_fake_data.py`](../generate_fake_data.py) có `main()` để nhận thiết kế mô phỏng, đọc config và gọi simulator.
Nó cần tách quan sát/truth nhằm tránh pipeline biết trước đáp án; đầu ra là raw CSV cùng truth/simulation sidecar.
Nó phụ thuộc `config`, `simulation`, `schema`, `provenance`; runner nhận raw do nó tạo nhưng không đọc truth.
Kiểm bằng `IntegrationTests.test_simulation_repeatable_and_truth_never_consumed` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`signal_processing.py`](../signal_processing.py) có `main()` để chọn validate-only hoặc xử lý đầy đủ.
Đầu vào là đường CSV/config/nguồn dữ liệu; nó ủy quyền cho `read_csv()` ở [`schema.py`](../nir_pipeline/schema.py) hoặc `run()` ở [`runner.py`](../nir_pipeline/runner.py).
Nó xuất mã thoát/log, còn bảng kết quả do runner ghi; exit thành công chưa có nghĩa dữ liệu đạt QC.
Kiểm đường runner bằng `IntegrationTests.test_run_immutable_outputs_hashes_and_no_overwrite` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`serial_logger.py`](../serial_logger.py) có `ProtocolError`, `RequestClient`, `validate_acquisition()`, `capture()` và `main()`.
Nó nhận cổng Serial/metadata/config, gửi lệnh có sequence, chờ đúng ACK, kiểm header/record rồi thêm host UTC.
`RequestClient.readline()` giữ byte nhận trước decode; `RequestClient.send()` ghép ACK đúng request.
`capture()` giữ raw/wire/manifest/dòng lỗi và luôn cố STOP; `validate_acquisition()` kiểm ID, điều kiện thu và cadence.
Nó cần PySerial và các module schema/config/provenance; `acquisition` sẽ kiểm sidecar khi phân tích.
Kiểm bằng các test cổng giả trong [`tests/test_logger.py`](../tests/test_logger.py), không cần thiết bị thật.

### 5.2. Hợp đồng và cấu hình

[`nir_pipeline/schema.py`](../nir_pipeline/schema.py) là cửa vào hợp đồng dữ liệu.
`validate_identifier()` kiểm token; `parse_record()` chuyển kiểu/kiểm một record; `RecordValidator` kiểm trạng thái chuỗi; `read_csv()` chia record hợp lệ và dòng cách ly.
Nguồn vào là CSV hoặc giá trị từ logger; đầu ra là record typed kèm vị trí nguồn và danh sách invalid.
Logger, runner, simulator và mains dùng các hằng/kiểm tra của module; phụ thuộc chính là thư viện chuẩn.
Kiểm bằng `SchemaTests.test_exact_versions`, `test_duplicate_and_reverse_clock`, `test_bad_header_and_quarantine` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`nir_pipeline/config.py`](../nir_pipeline/config.py) định nghĩa `DEFAULT_CONFIG`, `_same_shape()`, `validate_config()`, `load_config()`.
Nó nhận JSON, yêu cầu đúng cấu trúc/kiểu/miền và trả bản sao config hợp lệ; không tự điền trường thiếu.
Các CLI dùng nó để chặn cấu hình không nhất quán trước xử lý; nó còn đối chiếu version registry.
Kiểm bằng `ConfigTests.test_valid_and_fail_closed` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py) và `MappingTests.test_invalid_model_shapes_and_denominators` trong [`tests/test_mapping.py`](../tests/test_mapping.py).

[`calibration_config.json`](../calibration_config.json) giữ chính sách hiện hành.
[`schemas/columns.json`](../schemas/columns.json) liệt kê cột; [`schemas/raw_v2.schema.json`](../schemas/raw_v2.schema.json) khai báo typed row; [`schemas/qc_registry.json`](../schemas/qc_registry.json) đăng ký cờ QC.
Các JSON này không tự thực thi thuật toán; parser/config/core là nơi dùng hoặc kiểm hợp đồng.
Khi đổi cột/cờ/config trong tương lai phải đối chiếu cả firmware, logger, test và tài liệu.

### 5.3. Xử lý và điều phối

[`nir_pipeline/core.py`](../nir_pipeline/core.py) chứa `physical_gate()`, `detect_group()`, `summarize_group()`, `process_records()`.
Nó nhận record/config/invalid, tính tín hiệu, đánh cờ và trả bảng frame/cụm; không nhận truth.
Các CLI vận hành, characterization và nghiên cứu dùng core để chung logic xử lý.
Phụ thuộc NumPy, `schema`, `signals`; kiểm bằng `GateTests`, `AlgorithmTests`, `IntegrationTests` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`nir_pipeline/signals.py`](../nir_pipeline/signals.py) chứa `contiguous_segments()`, `hampel_mask()`, `robust_slope()`, `filter_segments()`.
Nó nhận chuỗi/mask/timestamp/config, trả đoạn liên tục, mask/context, slope hoặc ma trận giá trị lọc.
Tách các phép tính này giúp core kiểm soát quyết định mà không trộn với I/O.
Nó dùng NumPy, SciPy; core, mains, nghiên cứu và benchmark phụ thuộc vào nó.
Kiểm bằng `AlgorithmTests.test_temporal_filter_uses_each_channel_and_complete_window`, `test_rejection_and_time_order_source_gaps_split_filters` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`nir_pipeline/runner.py`](../nir_pipeline/runner.py) chứa `run()` và `plot_signals()`.
Nó nhận đường tệp/config/nguồn dữ liệu, điều phối parser/capture/core, ghi staging và chỉ rename khi hoàn tất.
Đầu ra gồm bảng, config, manifest và hình tùy chọn; Matplotlib chỉ cần khi vẽ.
Nó phụ thuộc `acquisition`, `config`, `core`, `output_schema`, `provenance`, `schema`.
Kiểm bằng `IntegrationTests.test_all_rejected_and_empty_output_headers`, `test_invalid_records_count_and_missing_metadata_fail_closed` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`nir_pipeline/acquisition.py`](../nir_pipeline/acquisition.py) có `capture_evidence()` để kiểm manifest thu frame nếu có.
Nó nhận raw path, kiểm prefix/hash/sidecar/STOP và trả invalid bổ sung cùng bằng chứng capture.
Runner dùng nó trước core; phụ thuộc thư viện chuẩn và `sha256()` của [`provenance.py`](../nir_pipeline/provenance.py).
Không có sidecar thì hàm trả rỗng; chế độ real không tự chứng nhận đã có hồ sơ thu.
Kiểm các tình huống capture trong [`tests/test_logger.py`](../tests/test_logger.py).

[`nir_pipeline/output_schema.py`](../nir_pipeline/output_schema.py) giữ `FRAME`, `GROUP`, `COLUMNS` và `table_columns()`.
Nó nhận tên bảng/các row, giữ header chuẩn kể cả bảng rỗng rồi nối trường phát sinh.
Runner phụ thuộc module để công cụ đọc sau đó không phải đoán cấu trúc theo dữ liệu còn lại.
Kiểm header rỗng bằng `IntegrationTests.test_all_rejected_and_empty_output_headers` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`nir_pipeline/provenance.py`](../nir_pipeline/provenance.py) cung cấp `sha256()`, `write_csv()`, `write_json()`, `environment()`, `code_identity()`, `utc_now()`.
Đầu vào là nội dung/đường tệp; đầu ra là tệp, hash và metadata môi trường/mã/giờ.
CLI/logger/runner dùng nó để truy vết; phụ thuộc thư viện chuẩn và Git đọc nhận diện commit khi có.
List/dict trong CSV được mã hóa JSON; JSON không chấp nhận NaN.
Kiểm hash/không ghi đè qua `IntegrationTests.test_run_immutable_outputs_hashes_and_no_overwrite` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

### 5.4. Mô phỏng và nghiên cứu

[`nir_pipeline/simulation.py`](../nir_pipeline/simulation.py) có `simulate()` và `simulate_temperature_calibration()`.
Nó nhận config/seed/thiết kế, tạo quan sát và truth riêng; dùng NumPy và datetime.
Bộ sinh, benchmark cơ bản và test dùng module; chi tiết mô hình ở [mục mô phỏng](#mo-phong).
Kiểm bằng `IntegrationTests.test_simulation_repeatable_and_truth_never_consumed` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py) và `MappingTests.test_temperature_characterization_matches_fixture` trong [`tests/test_mapping.py`](../tests/test_mapping.py).

[`nir_pipeline/simulation_ext.py`](../nir_pipeline/simulation_ext.py) có `unit_series()`, `_apply()`, `simulate_ext()`.
Nó nhận mô hình nhiễu/biên độ/kịch bản, tạo chuỗi mở rộng và truth; nghiên cứu dùng nó để thử nhiễu màu/tín hiệu động.
Phụ thuộc NumPy, datetime, schema và hệ số fixture từ simulation.
Kiểm bằng `ExtSimTests.test_rows_are_schema_valid_repeatable_and_truth_free`, `test_real_change_only_moves_truth_when_requested` trong [`tests/test_research.py`](../tests/test_research.py).

[`nir_pipeline/filters_ext.py`](../nir_pipeline/filters_ext.py) có `FILTERS`, `_kalman()`, `filter_series()`, `filter_frames()`.
Nó nhận series hoặc frame/mask/config/tên ứng viên, trả kết quả với NaN tại nơi không hỗ trợ.
Nghiên cứu phụ thuộc module; pipeline vận hành chưa dùng danh mục 14 ứng viên này qua `filter.method`.
Phụ thuộc NumPy/SciPy/schema/signals; kiểm bằng `FilterTests.test_constant_and_support`, `test_median_removes_isolated_spike_ma_does_not` trong [`tests/test_research.py`](../tests/test_research.py).

[`nir_pipeline/research.py`](../nir_pipeline/research.py) tổ chức benchmark, sweep, ablation và đề xuất ngưỡng.
`filter_benchmark()`/`summarize_filters()`/`filter_study()` tạo metrics, tổng hợp và giữ lựa chọn trước validation.
`fault_sweep()`/`summarize_sweep()` khảo sát biên độ; `build_panel()`/`evaluate_panel()`/`threshold_sweep()` khảo sát chính sách ngưỡng.
`ablation()` tháo từng bước; `estimate_channel_thresholds()` đề xuất tham số từ một nhóm.
`wilson()`, `_target()`, `_pool()`, `_detected()`, `set_path()`, `get_path()` hỗ trợ thống kê/điều phối.
Đầu vào là config/seed hoặc record; đầu ra là metrics/report/config đề xuất, không tự thay config gốc.
Nó phụ thuộc NumPy và các module config/core/schema/signals/simulation_ext/filters_ext.
Kiểm bằng `ResearchTests` trong [`tests/test_research.py`](../tests/test_research.py); diễn giải ở [mục nghiên cứu](#nghien-cuu).

[`scripts/compare_filters.py`](../scripts/compare_filters.py) có `compare()`, `compare_study()`, `main()`.
Nó so ba phương án vận hành trên cùng mask/giao hỗ trợ, rồi ghi metrics/report; phụ thuộc simulator/core/signals/provenance.
Kiểm bằng `IntegrationTests.test_compare_common_support_and_reduces_stationary_noise`, `test_validation_cannot_reselect_development_candidate` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`scripts/research_study.py`](../scripts/research_study.py) có `_flat()` và `main()`.
Nó nối CLI với research, ghi bảng/report hoặc config đề xuất; các lệnh có hợp đồng đầu ra khác nhau.
Kiểm CLI không ghi đè bằng `ResearchTests.test_cli_refuses_overwrite` trong [`tests/test_research.py`](../tests/test_research.py).
Các caveat của CLI ở [nghiên cứu](#nghien-cuu); lệnh cụ thể ở [Instruct](Instruct.md#nghien-cuu).

### 5.5. Characterization và burst

[`nir_pipeline/models.py`](../nir_pipeline/models.py) có `characterize()` cho mode nhiệt hoặc baseline quang.
Nó nhận record/config/khai báo nguồn/hash, yêu cầu điều kiện đồng nhất và nhóm ACCEPTED, rồi trả config mới/fit report.
CLI [`scripts/characterize_signal.py`](../scripts/characterize_signal.py) có `main()` để kiểm input/khai báo cùng mẫu và ghi hai tệp đó.
Models phụ thuộc NumPy/schema/core; CLI thêm config/parser/provenance.
Kiểm bằng `MappingTests.test_temperature_characterization_matches_fixture`, `test_characterization_rejects_uncontrolled_or_unidentifiable_data`, `test_optical_baseline_characterization` trong [`tests/test_mapping.py`](../tests/test_mapping.py).

[`nir_pipeline/mains.py`](../nir_pipeline/mains.py) có `harmonic_filter()`, `parse_burst_record()`, `read_bursts()`, `process_bursts()`, `summarize_phase_triplets()`, `simulate_bursts()`.
Nó nhận burst timestamped, kiểm hợp đồng/timing, lọc hài và trả điểm/summary/chẩn đoán ba pha.
Phụ thuộc NumPy/schema/signals; không tạo telemetry TMP/TSL còn thiếu.
Kiểm bằng `MainsTests` trong [`tests/test_mapping.py`](../tests/test_mapping.py).

[`scripts/capture_mains.py`](../scripts/capture_mains.py) có `capture()`/`main()` để thu burst qua RequestClient và giữ sidecar.
[`scripts/process_mains.py`](../scripts/process_mains.py) có `main()` để chọn mô phỏng hoặc input, kiểm capture nếu có, gọi mains và ghi staging.
Đầu ra là bảng burst/pha, config/manifest/hình tùy chọn; hai script phụ thuộc các module config/mains/schema/provenance.
Kiểm bằng `BurstLoggerTests.test_capture_metadata_order_stop_hash_and_existing_file` và `MainsTests.test_mains_cli_staging_cleanup_and_no_overwrite` trong [`tests/test_mapping.py`](../tests/test_mapping.py).

### 5.6. Firmware và các tệp hỗ trợ

[`firmware/src/main.cpp`](../firmware/src/main.cpp) hiện thực lớp `Sensors` kế thừa `nir::Hardware` và `nir::BurstHardware`.
Nó nhận lệnh controller, đọc I2C/GPIO và tạo Reading/quan sát ADC; `setup()` khởi tạo, `loop()` điều phối Serial và hai controller.
Các hàm `beginFrame()`/`pollFrame()` thu từng bước; `beginBurst()`/`startBurstConversion()`/`pollBurstConversion()`/`endBurst()` phục vụ burst.
Phụ thuộc Arduino/Wire/ESP32 và các header firmware; test native không chạy lớp sensor thật này.

[`firmware/include/protocol.h`](../firmware/include/protocol.h) định nghĩa `Reading`, `Hardware`, `Controller` và logic frame REQ/ACK.
[`firmware/include/burst_protocol.h`](../firmware/include/burst_protocol.h) định nghĩa `BurstHardware`, `BurstController` và hợp đồng burst.
[`firmware/include/columns.h`](../firmware/include/columns.h) giữ header wire; [`firmware/include/board_config.h`](../firmware/include/board_config.h) giữ pin/I2C/settling đề xuất.
[`firmware/platformio.ini`](../firmware/platformio.ini) chọn target compile; không chứng nhận target tương đương bo thực.
Kiểm hợp đồng với phần cứng giả tại [`firmware/test/native/protocol_test.cpp`](../firmware/test/native/protocol_test.cpp) và [`firmware/test/native/burst_test.cpp`](../firmware/test/native/burst_test.cpp).

[`nir_pipeline/__init__.py`](../nir_pipeline/__init__.py) định danh phiên bản package.
[`requirements.txt`](../requirements.txt) ghim thư viện; [`Project_CE.code-workspace`](../Project_CE.code-workspace) mở root/firmware; [`.gitignore`](../.gitignore) và [`firmware/.gitignore`](../firmware/.gitignore) loại tệp cục bộ có thể tái tạo.
[`.github/workflows/tests.yml`](../.github/workflows/tests.yml) mô tả CI; tồn tại workflow không tự chứng minh lần CI từ xa đã đạt.
Các nguồn kiểm thử Python nằm trong [`tests/test_pipeline.py`](../tests/test_pipeline.py), [`tests/test_logger.py`](../tests/test_logger.py), [`tests/test_mapping.py`](../tests/test_mapping.py), [`tests/test_research.py`](../tests/test_research.py).

<a id="du-lieu"></a>

## 6. Cấu trúc dữ liệu và thời gian

### 6.1. Frame v2, wire và phiên bản cũ

Frame v2 có 34 cột, đúng tên và đúng thứ tự theo [`schema.py`](../nir_pipeline/schema.py) và [`columns.json`](../schemas/columns.json).
Các nhóm trường là:

| Nhóm | Trường | Ý nghĩa/đơn vị |
| :--- | :--- | :--- |
| Nhận diện | `session_id`, `batch_id`, `sample_id`, `repetition_id` | Phiên, lô, cụm mẫu, lần lặp |
| Nhãn | `concentration`, `sample_type`, `cuvette_id` | Metadata; sample type AIR/WATER_BRACKET/STANDARD |
| Quang | `S850_on`, `S940_on`, `S1050_on`; các cột tương ứng `dark_pre`, `dark_post` | Chín điện áp mV |
| Nhiệt | `tmp117_temp_c`, `tmp117_status`, `tmp117_age_ms` | °C, trạng thái, tuổi ms |
| Ambient | `tsl2591_ch0_raw`, `tsl2591_ch1_raw`, `tsl2591_lux`, `tsl2591_gain`, `tsl2591_integration_ms`, `tsl2591_status` | counts, lux, gain, ms, trạng thái |
| Cấu hình | `schema_version`, `config_version`, `fw_version`, `pga_mv` | Phiên bản và biên một phía mV |
| Thứ tự/clock | `timestamp`, `run_order`, `dev_ts_ms`, `boot_id`, `host_received_at_utc` | ISO, số thứ tự, clock ms, lần boot, UTC nhận |

Firmware gửi 33 cột wire; logger thêm host time thành 34, không ghi đè device time.
Schema v1 có 24 cột và chỉ được validate; không tự bịa metadata để xử lý như v2.
Typed JSON Schema trong [`raw_v2.schema.json`](../schemas/raw_v2.schema.json) không thay parser CSV/stateful validator.

Parser giữ điện áp có dấu để [gate](#gate) quyết định; NaN/Inf bị cách ly ngay.
Số nguyên yêu cầu chữ số ASCII, không chấp nhận dạng thập phân như `1.0`.
ID có độ dài 1–96, chỉ chữ/số ASCII và `_.-`; dấu colon không thuộc ID vì được dùng phân tách group ID.
Sample ID không được dùng lại với metadata thu khác trong cùng luồng kiểm tra.

### 6.2. Clock nào dùng cho việc gì?

`dev_ts_ms` dùng phân đoạn và tính dốc frame; `run_order` dùng kiểm thứ tự/mất mẫu.
`boot_id` phân biệt clock reset khi bo khởi động, không reset mỗi START/STOP.
Timestamp ISO của firmware mã hóa elapsed boot time theo mốc giả định, không chứng minh có RTC.
Host UTC là thời điểm máy tính nhận dòng theo đồng hồ hệ điều hành, không bảo đảm đồng bộ với thời điểm ADC đo.
Không sắp xếp lại quan sát bằng host time để sửa một clock thiết bị không hợp lệ.

Burst có chín cột: `session_id`, `boot_id`, `sample_id`, `channel`, `phase`, `dev_ts_us`, `value_mv`, `pga_mv`, `config_version`.
`phase` thuộc DARK_PRE/ON/DARK_POST; timestamp là thời điểm thiết bị đọc trả dữ liệu tính bằng µs.
CSV burst không chứa đủ metadata/telemetry của frame; không dùng lẫn hai parser.

<a id="luong-xu-ly"></a>

## 7. Lần theo một lần xử lý frame

`run()` trong [`runner.py`](../nir_pipeline/runner.py) kiểm output mới và config trước khi đọc quan sát.
Nếu khai báo real, mọi profile nhiệt/quang đang bật phải EMPIRICAL; hai profile tắt thì config mặc định vẫn có thể chạy real.
Đây là kiểm chính sách sử dụng model, không là xác nhận hardware.

`read_csv()` ở [`schema.py`](../nir_pipeline/schema.py) trả record hợp lệ và invalid.
`capture_evidence()` ở [`acquisition.py`](../nir_pipeline/acquisition.py) bổ sung lỗi/nguồn từ capture sidecar nếu có.
`process_records()` ở [`core.py`](../nir_pipeline/core.py) chia đoạn liên tiếp cùng session/boot/sample.
Chuỗi mẫu A A B B A tạo các đoạn riêng; không gom hai lần xuất hiện A cách xa nhau.

Với mỗi đoạn, core trừ nền/gate → bù nhiệt đủ điều kiện → Hampel → lọc trên mask còn lại → tổng hợp QC cụm.
Mã tính hỗ trợ lọc trước khi biết quyết định cuối; các chỉ tiêu ổn định vẫn lấy từ quan sát chưa làm mượt.
Invalid có ID khớp được gán vào đoạn gần số dòng; invalid không gán được khiến mọi cụm bị cờ tương ứng.

Runner tạo toàn bộ bảng, snapshot config và manifest trong staging rồi rename.
Những gì không vào tập sạch vẫn còn trong bảng truy vết hoặc bảng invalid.
Thực hành theo [Instruct — pipeline](Instruct.md#pipeline), sau đó đọc [output](#output) để phân biệt chạy thành công và đo đạt.

<a id="mo-phong"></a>

## 8. Mô phỏng quan sát mà không lộ truth

### 8.1. Bộ sinh gốc

`simulate()` trong [`simulation.py`](../nir_pipeline/simulation.py) tạo một cụm cho mỗi scenario.
Mức danh định ba kênh là 300/310/320 mV; mặc định nhân hệ số đều trong [0.65, 1.1), rồi thêm refill Gaussian SD 0.0005 cố định trong cụm.
`fixed_optics` giữ cùng mức danh định giữa các cụm, không xóa nhiễu/refill.
Truth phân biệt mức nominal trước refill và mức true sau refill; đáp án không nằm trong record quan sát.

Với mức thật của kênh $L_c$, nhiễu cường độ được tạo theo:

$$\sigma_c=\sqrt{\sigma_{0,c}^2+(\rho_c L_c)^2},\qquad n_{c,i}=k\sigma_c\left(\sqrt r\,z_i+\sqrt{1-r}\,z_{c,i}\right).$$

$z_i,z_{c,i}$ là Gaussian chuẩn độc lập; $k$ là noise scale, $r$ là hệ số trộn tương quan giữa kênh.
`noise_rho` là hệ số nhiễu phụ thuộc mức tín hiệu, khác `correlation` giữa kênh và khác tương quan thời gian.
Mặc định $\sigma_0=0.5$ mV, $\rho=0$, $k=1$, $r=0.3$; đây là giả định mô phỏng.
Đổi noise scale không đổi mọi nguồn nhiễu khác như jitter dark, telemetry, lượng tử hóa hoặc biên độ lỗi.

Dark có jitter riêng; ON được dựng từ mức tín hiệu và nền, rồi các pha được giới hạn/lượng tử hóa theo bước `PGA/32768`.
Với PGA mặc định, bước lượng tử là 0.0625 mV; bước lượng tử không đồng nghĩa RMS nhiễu toàn hệ thống.
Không coi mô hình clip/round này là mô tả đầy đủ đáp ứng analog/ADC thật.

Danh sách scenario gốc gồm `stable`, `spike_one`, `spike_three`, `common_mode`, `ratio_change`, `step_motion`, `led_drift`, `ambient_constant`, `dark_drift`, `weak`, `saturation`, `temp_trend`, `ambient_light`, `temperature_high`, `sensor_stale`, `bubble_step`, `bubble_transient`, `dirty_cuvette`, `temperature_shift`.
Các tên mô tả cách dựng disturbance, chưa xác nhận duy nhất nguyên nhân vật lý.
Truth có nhãn lỗi frame, bất ổn cụm và yêu cầu baseline; chèn sai lệch không luôn đồng nghĩa phải loại từng frame.

### 8.2. Fixture nhiệt và sidecar

`simulate_temperature_calibration()` trong [`simulation.py`](../nir_pipeline/simulation.py) dùng năm nhóm ổn định ở 24.2/24.6/25/25.4/25.8 °C.
Hệ số nhiệt giả định lần lượt 0.003/0.004/0.005 mỗi °C; fixture dùng nhiễu cố định để thử fit và phép nghịch đảo.
Nhánh này không áp các lựa chọn scenario/noise scale/correlation của chế độ sinh thông thường, dù simulation manifest vẫn ghi đối số CLI.
Đọc trường `temperature_calibration` và thiết kế fixture; không mô tả đối số bị bỏ qua như một phép stress đã áp dụng.

[`generate_fake_data.py`](../generate_fake_data.py) ghi raw, `.truth.csv`, `.simulation.json` riêng và chặn ghi đè các đường đã tồn tại.
Simulation manifest có seed/giả định/hash/môi trường; cần giữ cùng code và config để tái lập.
Thao tác sinh/đọc/chạy được hướng dẫn tại [Instruct — dữ liệu mô phỏng](Instruct.md#du-lieu-mo-phong).

### 8.3. Bộ sinh mở rộng

`unit_series()` và `simulate_ext()` trong [`simulation_ext.py`](../nir_pipeline/simulation_ext.py) bổ sung white, AR1, pink, Student-t.
AR1 có tham số tương quan thời gian; pink được chuẩn hóa trên chính chuỗi hữu hạn; Student-t tạo đuôi nặng.
Trong `unit_series()`, AR1 dùng truy hồi $x_i=\phi x_{i-1}+e_i$, bỏ 50 điểm đầu rồi nhân $\sqrt{1-\phi^2}$ để chuẩn hóa thang. Pink lấy FFT chuỗi dài gấp đôi, chia biên độ theo căn tần số, IFFT rồi lấy/chuẩn hóa đoạn đầu; không coi một chuỗi hữu hạn là phổ thiết bị đã xác nhận. Student-t dùng bậc tự do 3 và chia $\sqrt3$ để có phương sai đơn vị về lý thuyết.
Các fault gồm stable, spike, step, drift, random walk, tremor sine/burst, ambient flicker, lid open, dark offset, weak1050, temp ramp và combined.
Biên độ/đơn vị mặc định nằm trong `FAULTS`; ánh xạ ambient sang TSL counts/lux là giả định.

`real_change=False` coi step/drift/random walk là disturbance của mức sạch cố định.
`real_change=True` đưa chúng vào truth, biến bài toán thành bám tín hiệu thật thay vì làm phẳng nó.
Cùng một đường cong có thể có hai ý nghĩa; thực nghiệm cần thiết kế/đối chứng để biết ý nghĩa đúng.
Các mức rung và flicker tổng hợp chưa đại diện một phổ nhiễu thiết bị đã đo.

<a id="thuat-toan"></a>

## 9. Chuỗi thuật toán vận hành

Chuỗi mặc định là trừ nền ba pha → gate → bù nhiệt có điều kiện → Hampel → moving average → quyết định QC cụm.
Kênh được xử lý riêng theo trục thời gian, không lấy trung bình ba bước sóng thành một kênh.
Các điểm giữ lại phải đủ hỗ trợ ở cả ba kênh để vào tập sạch.
Các công thức sau mô tả đúng source hiện hành, với cấu hình mặc định **PROVISIONAL**.

<a id="tru-nen"></a>

### 9.1. Trừ nền ba pha

Với từng kênh $\lambda$ và frame:

$$D_\lambda=\frac{S_{\lambda,dark\_pre}+S_{\lambda,dark\_post}}2,\qquad I_{\lambda,raw}=S_{\lambda,on}-D_\lambda.$$

Trong cột output, `D<λ>_mv` là nền, `I<λ>_mv` là hiệu raw sau trừ nền.
`I<λ>_input_mv` là hiệu dùng cho phát hiện/lọc, mặc định bằng raw, hoặc đã bù nhiệt nếu đủ điều kiện.
Các pha nguồn được giữ để xem sai lệch xuất phát từ ON hay từ dark.
Nguồn triển khai là `physical_gate()` trong [`core.py`](../nir_pipeline/core.py).

Ví dụ tính tay: PRE=7, POST=8, ON=107.5 mV cho D=7.5 mV và I=100 mV.
Phép tính chỉ loại nền cộng được ước lượng, không cứu tín hiệu đã clipping hoặc điều kiện nền không hợp lệ.
Nếu nền tuyến tính theo thời gian, trung bình hai dark đúng tại ON khi ON nằm giữa hai thời điểm dark.
Frame CSV chưa có timestamp từng pha để tự chứng minh tính đối xứng đó trên bo.

Nếu nhiễu ba pha độc lập thì:

$$\operatorname{Var}(I_{raw})=\sigma_{on}^2+\frac{\sigma_{pre}^2+\sigma_{post}^2}{4}.$$

Vì vậy trừ nền không mặc nhiên giảm phương sai ngẫu nhiên; công dụng chính là giảm sai lệch nền cộng.
Nếu các pha tương quan thì phải tính cả hiệp phương sai, không áp máy móc công thức độc lập.
Sàn nhiễu dùng cho Hampel cần phù hợp đại lượng sau trừ nền.

<a id="gate"></a>

### 9.2. Gate: quyết định điều kiện quan sát trước làm mượt

`physical_gate()` trong [`core.py`](../nir_pipeline/core.py) kiểm phần thu và telemetry trước khi cho frame tham gia cửa sổ.
Ngưỡng yếu áp vào **hiệu I**, ngưỡng bão hòa áp vào **mỗi pha ON/PRE/POST**.
Không rút gọn hợp đồng thành một khoảng duy nhất cho I, vì sẽ bỏ mất điều kiện của các pha và cảm biến phụ.
Một lỗi kênh hoặc telemetry chung đủ loại toàn frame đa kênh.

Kiểm config gồm PGA, version lúc thu, gain và thời gian tích phân TSL.
Khi phân tích lại với QC/model mới, config lúc thu được khai báo riêng và phải có phần hardware giống hệt.
Không dùng đường phân tích lại để hợp thức hóa một lần thu với phần cứng thực sự khác.

Các cờ dark/ambient mô tả dấu hiệu quan sát, không chứng minh duy nhất hở sáng là nguyên nhân.
TSL counts, lux và điện áp mV giữ đơn vị riêng; không lấy lux trừ trực tiếp khỏi điện áp NIR.
Các dấu so sánh và ngưỡng nằm ở [bảng gate](#nguong-qc).

<a id="hampel"></a>

### 9.3. Hampel: phát hiện, đánh mask, giữ số gốc

`detect_group()` ở [`core.py`](../nir_pipeline/core.py) chạy `hampel_mask()` ở [`signals.py`](../nir_pipeline/signals.py) trên từng đoạn qua gate.
Với cửa sổ đầy đủ $\mathcal W_i=\{i-2,\ldots,i+2\}$:

$$\widetilde x_i=\operatorname{median}_{j\in\mathcal W_i}x_j,\qquad MAD_i=\operatorname{median}_{j\in\mathcal W_i}|x_j-\widetilde x_i|,$$
$$s_i=\max(1.4826MAD_i,noise\_floor_\lambda),\qquad |x_i-\widetilde x_i|>k s_i\Rightarrow SPIKE\_CH:\lambda.$$

Mặc định W=5, k=3, noise floor=0.5 mV; hệ số MAD đưa về thang sigma trong trường hợp Gaussian.
Sàn dương tránh ngưỡng bằng không khi nhiều điểm bằng nhau sau lượng tử hóa.
Hampel không thay một điểm bằng median và không chạy lặp cho đến khi đường cong trông đẹp.
Mask một kênh làm mất cả vector ba kênh của frame.

Ví dụ tính tay: [100,100,130,100,100] mV có median=100, MAD=0, ngưỡng=1.5 mV; điểm 130 bị flag.
Độ lệch đúng ngưỡng không bị flag vì phép so sánh là `>`.
Một nửa đoạn giữ ổn định ở mức mới có thể không là spike đơn; [QC cụm](#qc-cum) xử lý biến đổi kéo dài.

Điểm đủ cửa sổ 5 có `FULL_CONTEXT`.
Biên có thể xét bằng cửa sổ đối xứng nhỏ hơn; điểm đầu/cuối đoạn dài ít nhất 3 dùng median/MAD của đoạn.
Các điểm ấy vẫn là `INSUFFICIENT_CONTEXT`, không được tính như đủ ngữ cảnh 5.
Frame đã trượt gate có `NOT_EVALUATED`.
Sau một lượt Hampel mới chia lại đoạn còn hợp lệ để lọc, tránh cửa sổ làm mượt đi xuyên điểm lỗi.

<a id="loc-thoi-gian"></a>

### 9.4. Lọc thời gian, hỗ trợ cửa sổ và độ dốc

`contiguous_segments()` trong [`signals.py`](../nir_pipeline/signals.py) ngắt ở frame không dùng được, order hụt, dòng nguồn hụt hoặc timing lệch.
Với cấu hình mặc định, điều kiện ngắt timing là:

$$|\Delta t-500\ \mathrm{ms}|>50\ \mathrm{ms}.$$

Không lọc xuyên cụm hoặc tạo mẫu giả qua khoảng mất dữ liệu.
`filter_segments()` cùng module hỗ trợ `none`, `moving_average`, `savgol`.
Với MA3:

$$y_i=\frac{x_{i-1}+x_i+x_{i+1}}3,\qquad x_i=I_{\lambda,input,i}.$$

Đoạn dài L có tối đa max(0,L−2) điểm MA3; hai đầu không xuất kết quả đủ hỗ trợ.
Ví dụ tính tay: [99,100,101,100,100] cho các điểm trong 100, 100.333..., 100.333... mV.
Giá trị trống ở hai biên không là điện áp bằng không.

Savitzky–Golay fit đa thức cục bộ; mặc định cửa sổ 5, bậc 2.
Mã dùng SciPy để tính rồi bỏ các biên chịu ảnh hưởng nội suy/ngoại suy, chỉ xuất cửa sổ đủ dữ liệu.
`none` giữ giá trị tại frame hợp lệ, nghĩa là không làm mượt sau trừ nền/gate/Hampel; nó không phải ON thô.

MA có gain DC bằng một, nhưng có thể làm mờ bước thay đổi hoặc giảm biên độ biến thiên nhanh.
Trong giả thiết nhiễu độc lập cùng phương sai, trung bình ba điểm làm phương sai nhiễu bằng một phần ba; có tương quan thì lợi ích khác.
Độ mượt không tự chứng minh gần truth hơn; phải báo cả sai số và hỗ trợ.

`robust_slope()` ở [`signals.py`](../nir_pipeline/signals.py) dùng Theil–Sen của SciPy: median các độ dốc cặp quan sát theo thời gian giây.
Mã chỉ đánh giá slope hữu ích khi có ít nhất ba điểm và khoảng thời gian dương.
Theil–Sen giúp giảm ảnh hưởng điểm cực đoan đơn lẻ, không nhận biết được đâu là biến đổi mẫu thật và đâu là disturbance.

<a id="qc-cum"></a>

### 9.5. QC cụm: KEEP chưa đủ để xuất sạch

`summarize_group()` trong [`core.py`](../nir_pipeline/core.py) phân biệt ba tập:

- G: frame qua gate, trước khi áp mask Hampel.
- V: frame qua cả gate và Hampel.
- F: frame trong V có giá trị lọc hữu hạn ở cả ba kênh.

`n_raw` là số record đọc được của cụm cộng invalid gán được, không phải mọi frame vật lý từng tồn tại.
`n_valid=|V|`, `n_filtered=|F|`; `detection_coverage` bằng số frame full-context chia |G|, bằng không khi G rỗng.
Context được xác định trước mask; một spike có đủ cửa sổ vẫn góp vào coverage phát hiện.

Mean, SD mẫu và CV dùng raw sau trừ nền của V:

$$\bar I_\lambda=\frac1{|V|}\sum_{i\in V}I_{\lambda,raw,i},\qquad CV_\lambda=100\frac{SD_\lambda}{|\bar I_\lambda|}.$$

SD dùng `ddof=1`; khi thiếu điểm thì không bịa SD/CV bằng không.
Kênh chỉ bị `UNSTABLE_GROUP` khi CV>2% **và** SD>0.5 mV theo cấu hình mặc định.
Nhánh SD cho phép nhiễu tuyệt đối nhỏ ở mức tín hiệu thấp, không xác nhận độ chính xác tương đối cho mọi mẫu.
Ngay cả khi bù nhiệt bật, mean/SD/CV này vẫn dùng `I<λ>_mv` chưa bù.

Trend quang dùng `I_input` trên G để không che thay đổi kéo dài bằng mask Hampel.
Đặt q=max(|median(x)|,weak_min), b=max(1,floor(|G|/3)); với slope s theo giây và khoảng thời gian Δt:

$$Trend_\lambda=\frac{\max(|s_\lambda|\Delta t,\ |\operatorname{median}(x_{cuối\ b})-\operatorname{median}(x_{đầu\ b})|)}q.$$

Temp slope cũng lấy trên G; baseline quang lấy median `I_input` trên V.
Tất cả các chỉ tiêu ổn định dùng quan sát chưa làm mượt.
Tuy vậy quyết định cuối còn cần `n_filtered`, nên không nói toàn bộ QC hoàn toàn độc lập bộ lọc.

Cụm ACCEPTED khi không có cờ; bất kỳ cờ nào khiến REMEASURE.
`accepted_for_analysis=true` cần frame KEEP, đủ F và cụm ACCEPTED.
Frame KEEP có thể thiếu hỗ trợ lọc, hoặc thuộc cụm xấu, nên vẫn nằm ngoài tập sạch.

### 9.6. Ba ví dụ tính tay nối frame, cửa sổ và cụm

Giả sử các pha/metadata/telemetry hợp lệ và các điều kiện không được nhắc đều đạt:

- **30 frame cùng 100 mV:** MA3 có 28 điểm trong, full-context Hampel có 26 điểm; nếu cụm đạt thì chỉ 28 điểm sạch.
- **Thêm spike tại frame 16:** khi frame ấy bị loại, đoạn 1–15 và 17–30 tạo tổng 25 điểm MA3; thiếu hỗ trợ thêm ở hai hàng xóm sát điểm lỗi.
- **15 frame đầu 100, 15 frame sau 90 mV:** có thể tất cả KEEP và có 28 điểm MA3, nhưng CV/trend chưa làm mượt vượt ngưỡng cụm; không điểm nào sạch.

Đây là suy luận từ định nghĩa cửa sổ/chính sách, không phải kết quả chạy được chép lại.
Các ca phần mềm tương ứng được truy vết trong [Map](Map.md); số liệu chạy thật ở [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

<a id="nhiet-do"></a>

## 10. Nhiệt độ: gate và bù có điều kiện

Gate nhiệt/age/slope từ chối điều kiện ngoài phạm vi, không tự hiệu chỉnh ảnh hưởng nhiệt của LED, đầu thu và mẫu.
`characterize()` trong [`models.py`](../nir_pipeline/models.py) có mode nhiệt cho setup quang/nồng độ cố định.
Nó yêu cầu dữ liệu chưa bù, mọi nhóm ACCEPTED, ít nhất ba nhiệt độ phân biệt trải ≥0.5 °C và bao quanh Tref.
Metadata kiểm gồm batch, cuvette, PGA, firmware, TSL gain/integration và concentration; điều kiện cùng mẫu/LED/hình học còn cần cam kết người vận hành.

Mỗi kênh fit tuyến tính $I(T)=a+b(T-T_{ref})$, lấy $\alpha=b/a$ với intercept dương.
Fit phải đủ hạng và relative RMSE không vượt giới hạn ổn định đang cấu hình.
Khi áp dụng trong `physical_gate()` ở [`core.py`](../nir_pipeline/core.py):

$$I_{corrected,\lambda}=\frac{I_{raw,\lambda}}{1+\alpha_\lambda(T-T_{ref})}.$$

Chỉ áp khi model bật, nhiệt nằm trong miền quan sát của model và frame chưa trượt gate.
Không ngoại suy; ngoài miền model tạo `TEMP_MODEL_OUT_OF_RANGE`.
Raw vẫn giữ, `I_input` mới đổi sang corrected; denominator phải dương trong miền model.

Ví dụ tính tay: I=310.744 mV, α=0.004/°C, T=25.6 °C, Tref=25 °C cho corrected=310 mV.
Các số này minh họa phép nghịch đảo, không là hệ số thiết bị đã đo.
Simulation tạo profile TRIAL; khai báo real tạo EMPIRICAL nhưng fit report vẫn `scientifically_validated=false`.
Runner chỉ cho model bật EMPIRICAL với dữ liệu real; profile mặc định UNAVAILABLE và bù tắt.
Fit trúng fixture chưa thay kiểm tra thực nghiệm độc lập; thực hành tại [Instruct — nhiệt độ](Instruct.md#nhiet-do).

<a id="doi-chung-quang"></a>

## 11. Baseline quang: phát hiện sai lệch ổn định

Một sai lệch cố định như cuvette bẩn có thể không làm CV/trend tăng.
Khi baseline tắt, hệ thống chỉ cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED`, không tự loại mọi sai lệch đó.
Mode optical-reference của `characterize()` trong [`models.py`](../nir_pipeline/models.py) yêu cầu đúng một nhóm sạch, ổn định và cùng điều kiện mẫu/quang.
Baseline mỗi kênh là median `I_input` trên KEEP.

Khi bật, `summarize_group()` ở [`core.py`](../nir_pipeline/core.py) kiểm trên V:

$$d_\lambda=\left|\frac{\operatorname{median}_{i\in V}(I_{\lambda,input,i})}{baseline_\lambda}-1\right|.$$

Nếu d>0.02 thì gán `OPTICAL_BASELINE_DEVIATION:λ`; `np.isclose` bảo vệ biên khỏi sai số dấu phẩy động.
Tham chiếu phải cùng mẫu/nồng độ/cuvette/LED/hình học phù hợp; không dùng baseline một nồng độ để loại đáp ứng thật của nồng độ khác.
Cờ lệch baseline không tự phân biệt vết bẩn, nguồn LED đổi và thay hình học.

Nếu fit cả nhiệt lẫn quang, fit nhiệt trước để baseline và số đo được so trong cùng không gian cường độ.
Mã từ chối fit nhiệt khi baseline đã bật nhằm tránh trộn hai không gian.
Profile TRIAL chỉ phục vụ simulation; quy trình tại [Instruct — đối chứng quang](Instruct.md#doi-chung-quang).

<a id="burst"></a>

## 12. Nhánh burst cho các thành phần 50/100/150 Hz

Frame mặc định cách 500 ms tương ứng 2 Hz, Nyquist 1 Hz; không đủ xác định riêng các hài điện lưới cao hơn.
Trong lấy mẫu lý tưởng đúng nhịp, một số hài có thể alias về DC; lệch tần số/jitter cho biểu hiện khác.
Không chẩn đoán nguyên nhân 50 Hz chỉ từ dao động chậm của frame.

Firmware burst cấu hình ADS1115 ở 860 SPS, nhưng yêu cầu đọc mỗi 2000–3000 µs chỉ tương ứng danh định khoảng 333–500 quan sát/s.
Đó là tốc độ đọc trả dữ liệu, không phải cam kết 860 điểm CSV mỗi giây hoặc thời điểm lấy mẫu analog chính xác.
`harmonic_filter()` trong [`mains.py`](../nir_pipeline/mains.py) kiểm timestamp tăng, đủ mẫu/chu kỳ, jitter/gap và điều kiện bảo thủ:

$$\frac1{\max(\Delta t)}>2\times150\ \mathrm{Hz}.$$

Mặc định cần ít nhất 10 chu kỳ fundamental, gap/jitter tương đối không vượt 0.2; không resample để che khoảng mất mẫu.
Model là DC + xu thế tuyến tính + các sin/cos theo frequency cấu hình:

$$y(t)=a_0+a_1\frac{t-\bar t}{\Delta T}+\sum_{m=1}^3\left[u_m\sin(2\pi mf_0t)+v_m\cos(2\pi mf_0t)\right],\quad f_0=50\ \mathrm{Hz}.$$

Mã fit least squares, kiểm đủ hạng/condition, đánh mask spike residual rồi refit một lần.
Chỉ trừ thành phần tuần hoàn, giữ DC và xu thế; điểm spike vẫn bị loại, không sửa raw.
Periodic relative RMS>0.02 tạo `LIGHT_NOISE`; bản thân cờ này chưa buộc REMEASURE nếu thành phần đã được xử lý và phần còn lại đạt.
Trend quá ngưỡng hoặc residual RMS lớn hơn max(|baseline|×0.02,noise floor) tạo REMEASURE.
Mẫu âm/bão hòa bị từ chối trước, vì lọc không khôi phục clipping.

`summarize_phase_triplets()` ở [`mains.py`](../nir_pipeline/mains.py) chỉ trừ nền khi đủ DARK_PRE/ON/DARK_POST đúng thứ tự.
Nó kiểm mức yếu, chênh dark, dark cao và quyết định pha; thiếu TMP/TSL nên chỉ có nhãn chẩn đoán ADC.
`ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC` không đồng nghĩa đạt QC frame.
Nhiễu lệch khỏi các hài cấu hình, chống alias analog và đáp ứng thực ADC vẫn cần nghiên cứu/đo thật.
Nhánh này không phục hồi thông tin đã alias trong frame; thực hành tại [Instruct — burst](Instruct.md#burst).

<a id="nghien-cuu"></a>

## 13. Thiết kế nghiên cứu: so sánh, chọn và kiểm tra

### 13.1. So sánh công bằng cần cùng mục tiêu và hỗ trợ

Benchmark cơ bản trong [`scripts/compare_filters.py`](../scripts/compare_filters.py) dùng cùng mask KEEP rồi tính none/MA/SG.
Nó lấy giao vị trí có kết quả hữu hạn ở mọi phương án và cả ba kênh.
Với tập hỗ trợ chung C, sai số gộp đúng là:

$$RMSE_m=\sqrt{\frac{\sum_{i\in C}\sum_\lambda(\widehat I_{m,i,\lambda}-I^{truth}_{i,\lambda})^2}{3|C|}}.$$

Qua nhiều seed/cụm, cộng SSE và số giá trị trước khi lấy căn; không trung bình máy móc các RMSE khác cỡ hỗ trợ.
Không có hỗ trợ thì RMSE/bias để trống, không là zero error.
Các số lỗi phát hiện giống nhau giữa phương án vì mask được dùng chung; không dùng chúng để chứng minh bộ làm mượt phát hiện spike tốt hơn.
Quy tắc cơ bản chỉ chọn RMSE thấp nhất trên stable; không tự chọn tốt cho mọi tín hiệu/lỗi.

Development dùng để chọn; validation dùng để chấm lựa chọn đã đóng băng.
`compare_study()` trong [`scripts/compare_filters.py`](../scripts/compare_filters.py) từ chối seed giao và không chọn lại theo validation.
Validation cơ bản chỉ đổi seed dưới cùng mô hình; chưa là xác nhận mô hình vật lý độc lập.
Quy trình lệnh tại [Instruct — benchmark](Instruct.md#benchmark).

### 13.2. Các ứng viên mở rộng và nhiều mục tiêu

[`filters_ext.py`](../nir_pipeline/filters_ext.py) có none; MA3/5/7; median3/5; SG5 bậc2, SG7 bậc2/3; EMA α0.5/0.3/0.2; Kalman Q/R0.01/0.1.
Median lấy trung vị cửa sổ; EMA kết hợp điểm mới với ước lượng trước; Kalman ở đây là trạng thái vô hướng đơn giản, không là mô hình vật lý đầy đủ.
Với cửa sổ đối xứng W và $h=\lfloor W/2\rfloor$, median trả $y_i=\operatorname{median}(x_{i-h},\ldots,x_{i+h})$. Savitzky–Golay fit đa thức bậc p trên cửa sổ rồi lấy giá trị ở tâm; các cặp (W,p) nằm trong tên ứng viên.

EMA khởi tạo $y_0=x_0$ và cập nhật:

$$y_i=\alpha x_i+(1-\alpha)y_{i-1}.$$

Kalman đặt $R=noise\_floor^2$, $Q=q\_ratio\,R$, $\hat x_0=x_0$, $P_0=R$. Từ điểm tiếp theo:

$$P_i^-=P_{i-1}+Q,\quad K_i=\frac{P_i^-}{P_i^-+R},\quad \hat x_i=\hat x_{i-1}+K_i(x_i-\hat x_{i-1}),\quad P_i=(1-K_i)P_i^-.$$

Các hệ số này là cấu hình ứng viên, chưa phải tham số nhiễu được fit từ phần cứng. Warm-up dưới đây là quy tắc thực thi cố định, không chứng minh đã hội tụ cho mọi Q/R.
Window filters bỏ biên không đủ cửa sổ; EMA/Kalman bỏ hai điểm warm-up và reset theo đoạn.
Đầu ra không hỗ trợ là NaN, không zero-fill.

`filter_benchmark()` trong [`research.py`](../nir_pipeline/research.py) so sai số trên giao cả ứng viên, đồng thời ghi hỗ trợ riêng.
`summarize_filters()` gộp RMSE theo scenario, chia RMSE none rồi lấy trung bình nhân cho stationary/dynamic.
Support fraction là tổng điểm hỗ trợ riêng chia tổng KEEP; Pareto front xét sai số dừng, sai số động và mất hỗ trợ.
Khuyến nghị tối thiểu hóa sai số dừng trong các ứng viên đủ hỗ trợ và không vượt dynamic limit đã đặt.
Mặc định ràng buộc là support_fraction≥0.85 và dynamic_rel_rmse≤1.5. Đây là tiêu chí nghiên cứu thử nghiệm, không phải ngưỡng thiết bị. Các tỷ số RMSE theo scenario được gộp bằng trung bình nhân, nên không đánh đồng với RMSE mV gộp của benchmark cơ bản. Chỉ số vùng chuyển tiếp và thứ hạng riêng sai số dừng được báo cáo nhưng không thay hai ràng buộc lựa chọn.

`filter_study()` cùng file dùng white/AR1 nhẹ và step/drift thật ở development; validation đổi sang AR1 mạnh hơn, pink, đuôi nặng, step nhiễu pink và random walk thật.
Vẫn là cùng họ simulator tổng hợp, chưa phải dữ liệu thiết bị độc lập.
Đọc lựa chọn development và metrics của chính lựa chọn đó trên validation; khuyến nghị mô tả riêng validation không thay quyết định ban đầu.
Ứng viên nghiên cứu được đề xuất không tự ghi lại cấu hình vận hành.
Median/EMA/Kalman chưa có trong `filter.method`: tích hợp vận hành còn MỘT PHẦN.

### 13.3. Fault sweep, threshold sweep và khoảng bất định

`fault_sweep()` trong [`research.py`](../nir_pipeline/research.py) thay biên độ lỗi trên cùng dải seed.
Spike được chấm bằng REJECT ở frame chèn; lỗi khác bằng REMEASURE cụm, không yêu cầu đúng cờ nguyên nhân.
Mức spike bằng không dùng frame giữa làm đối chứng; weak1050 dùng mức tín hiệu còn lại, nên lưới đi từ lớn xuống nhỏ mới là tăng mức nghiêm trọng.
`summarize_sweep()` ghi tỷ lệ phát hiện và Wilson với z=1.96; crossing là mức đầu theo lưới đạt tỷ lệ điểm, không nội suy/ép đơn điệu/đòi cận dưới đạt.
Với k phát hiện trên n trial, đặt $\hat p=k/n$ và $d=1+z^2/n$. Khoảng được code trả có tâm và bán kính:

$$c_W=\frac{\hat p+z^2/(2n)}d,\qquad h_W=\frac{z\sqrt{\hat p(1-\hat p)/n+z^2/(4n^2)}}d.$$

Hai đầu là max(0,c_W−h_W) và min(1,c_W+h_W); n bằng không trả thiếu giá trị. Diễn giải xác suất cần xét giả thiết của phép thử và phụ thuộc giữa các nhóm, không chỉ công thức khoảng.

Lưới mặc định `SWEEP_GRIDS` trong source là thiết kế thử, không phải kết quả tìm được hoặc ngưỡng đảm bảo phát hiện:

| Lỗi | Các mức theo thứ tự quét | Đơn vị |
|---|---|---|
| spike | 0, 1, 2, 3, 5, 10, 20, 30, 50 | mV cộng |
| step | 0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.1 | Tỷ phần |
| drift | 0, 0.005, 0.01, 0.02, 0.04, 0.08 | Tỷ phần tổng |
| random_walk | 0, 0.001, 0.002, 0.004, 0.008 | SD tỷ phần mỗi frame |
| tremor_sine, tremor_burst | 0, 0.005, 0.01, 0.02, 0.05, 0.1 | Biên độ tỷ phần |
| ambient_flicker | 0, 0.5, 1, 2, 4, 8 | mV |
| lid_open | 0, 1, 2, 5, 10, 40 | mV |
| dark_offset | 0, 1, 2, 3, 4, 6, 8 | mV |
| weak_1050 | 310, 50, 20, 10, 8, 6, 5, 4, 3, 2, 1 | mV tín hiệu còn lại |
| temp_ramp | 0, 0.01, 0.02, 0.04, 0.05, 0.06, 0.08 | °C/s |
| combined | 0, 0.25, 0.5, 1, 2 | Thang chung |

`build_panel()`/`evaluate_panel()` trong [`research.py`](../nir_pipeline/research.py) dùng stable làm âm và các fault cấp cụm làm dương.
TPR là tỷ lệ cụm dương bị REMEASURE; FPR là tỷ lệ cụm âm bị REMEASURE.
Tỷ lệ frame âm bị REJECT trả lời câu hỏi khác; FPR cụm bằng không không chứng minh không loại nhầm frame.
`threshold_sweep()` đổi một đường config mỗi lần, kiểm config rồi đánh giá panel; dòng INVALID_CONFIG không là TPR/FPR bằng không.
Wildcard channels đổi cả ba kênh; `is_current` chỉ đối chiếu kênh đầu, cần thận trọng với config bất đối xứng.
CLI chưa tự tính AUC/chọn ngưỡng/validation; phải thiết kế tập xác nhận riêng.
Panel mặc định có ba đối chứng stable white/AR1/pink và các lỗi được đánh nhãn dương cấp cụm; spike đơn không nằm trong dương tính cấp cụm. `THRESHOLD_GRIDS` khảo sát từng tham số sau, giữ nguyên các tham số khác:

| Đường tham số | Giá trị thử |
|---|---|
| `channels.*.weak_min_mv` | 1, 2, 3, 5, 8, 10, 20 mV |
| `group_qc.max_cv_percent` | 0.5, 1, 1.5, 2, 3, 5, 10% |
| `group_qc.max_trend_fraction` | 0.005, 0.01, 0.02, 0.03, 0.05, 0.1 |
| `hampel.k` | 2, 2.5, 3, 4, 5, 6 |
| `group_qc.max_reject_fraction` | 0.05, 0.1, 0.2, 0.3, 0.5 |
| `channels.*.dark_excess_mv` | 0.5, 1, 2, 3, 5, 8 mV |
| `temperature.max_slope_c_per_s` | 0.01, 0.02, 0.05, 0.1, 0.2 °C/s |

### 13.4. Ablation và ngưỡng từ bản ghi ổn định

`ablation()` trong [`research.py`](../nir_pipeline/research.py) chấm ON → trừ PRE → trừ trung bình dark → thêm gate → thêm Hampel → thêm moving average.
Nó báo RMSE, phần frame còn hỗ trợ và phần giữ có ít nhất một kênh sai số >3 mV theo mặc định.
Mỗi stage dùng hỗ trợ riêng; RMSE giảm sau loại nhiều dữ liệu không tự chứng minh hơn ở mọi mặt.
Chưa áp toàn bộ QC cụm; tên S5_ma3 chỉ đúng nếu ma_window giữ 3, và bù nhiệt bật có thể đổi không gian I ở stage cuối.

`estimate_channel_thresholds()` trong [`research.py`](../nir_pipeline/research.py) yêu cầu ≥10 record cùng tuple session/boot/sample và khai báo nguồn.
Nó đề xuất floor=max(SD(I),LSB), weak=10×floor, dark baseline=median(D), dark excess/drift theo 3×SD cùng sàn 5LSB.
Nếu mean(I)<3×weak thì dừng, yêu cầu sửa quang/driver thay vì dùng bộ lọc để che kênh yếu.
Đây là heuristic điện áp PROVISIONAL, không là LOQ nồng độ.
Nhánh CLI hiện bỏ qua biến invalid, không gọi capture/QC, chưa lưu hash input/config/môi trường/mã như các lệnh nghiên cứu khác.
Cần kiểm input/QC độc lập trước; chức năng này còn MỘT PHẦN.

[`scripts/research_study.py`](../scripts/research_study.py) ép filters ít nhất 60 frame nhưng report giữ n CLI nhập; thiết kế chạy phải khai báo n đúng với thực tế.
Các bảng có dict/tuple được `_flat()` đổi sang chuỗi biểu diễn Python, khác JSON trong ô do bộ ghi chung tạo.
Không giả định mọi ô lồng đều đưa thẳng vào JSON parser được.
Thực hành và caveat đầu vào ở [Instruct — nghiên cứu](Instruct.md#nghien-cuu); kết quả chỉ ở [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

<a id="nguong-qc"></a>

## 14. Bảng ngưỡng và cờ QC mặc định

Nguồn: [`calibration_config.json`](../calibration_config.json), [`config.py`](../nir_pipeline/config.py), [`core.py`](../nir_pipeline/core.py), [`qc_registry.json`](../schemas/qc_registry.json).
Mọi ngưỡng dưới là **PROVISIONAL**, chưa phải giới hạn đo lường đã xác nhận.
λ là kênh 850/940/1050; đơn vị mV/counts/lux/°C/ms không thay cho nhau.

| Cờ gate/frame | Điều kiện kích hoạt mặc định | Biên/ý nghĩa |
| :--- | :--- | :--- |
| `CONFIG_MISMATCH` | PGA, config version lúc thu, TSL gain/integration không khớp | Không tự bỏ qua metadata |
| `WEAK_SIGNAL:λ` | I≤0 hoặc I<5 mV | Đúng 5 không bị cờ yếu |
| `SATURATION:λ` | Bất kỳ ON/PRE/POST≥1900 mV hoặc ≥PGA | Đúng ngưỡng bị loại; PGA mặc định 2048 mV |
| `INVALID_OPTICAL:λ` | PRE/POST âm hoặc 7.5−D>3 mV | D<4.5 mV không phù hợp baseline |
| `DARK_DRIFT:λ` | Độ chênh tuyệt đối POST−PRE>3 mV | Đúng 3 chưa là drift |
| `DARK_EXCESS:λ`, `AMBIENT_LEAK:λ` | D−7.5>3 mV | D>10.5; dấu hiệu nền cao |
| `SENSOR_FAULT` | TMP/TSL status khác OK hoặc lux<0 | Telemetry không sử dụng được |
| `TEMP_STALE` | age>1000 ms | Đúng 1000 chưa là stale |
| `TEMP_OUT_OF_RANGE` | T ngoài [15,40] °C hoặc độ lệch tuyệt đối so 25>1 °C | Miền thực tế [24,26] °C |
| `SATURATION` | TSL ch0/ch1≥36863 counts | Bão hòa cảm biến ambient |
| `AMBIENT_EXCESS`, `AMBIENT_LEAK` | ch0−12>80 hoặc ch1−4>50 counts hoặc lux>0.2 | Tương đương ch0>92/ch1>54 |
| `TEMP_MODEL_OUT_OF_RANGE` | Bù bật và T ngoài miền model | Không ngoại suy |
| `SPIKE_CH:λ` | Độ lệch tuyệt đối I_input−median>3×scale | Một kênh loại cả frame |

| Cờ cụm | Điều kiện kích hoạt mặc định | Tập điểm/cách hiểu |
| :--- | :--- | :--- |
| `LOW_N_VALID` | n_valid<8 | Sau gate và Hampel |
| `HIGH_REJECT_RATE` | (n_raw−n_valid)/n_raw>0.20 | Gồm cả invalid gán được |
| `LOW_DETECTION_COVERAGE` | Số full-context/số frame G<0.50 | G rỗng thì coverage=0 |
| `LOW_FILTER_SUPPORT` | n_filtered<3 | Hữu hạn đủ cả ba kênh |
| `INVALID_RECORDS_IN_GROUP` | Có invalid gán vào cụm | Không giấu bản ghi lỗi |
| `INVALID_RECORDS_UNASSIGNED` | Có invalid không gán vào cụm nào | Mọi cụm nhận cờ |
| `TEMP_TREND` | Trị tuyệt đối slope nhiệt>0.05 °C/s | Theil–Sen trên G |
| `UNSTABLE_GROUP:λ` | CV>2% và SD>0.5 mV | Raw sau trừ nền trên V |
| `TREND:λ` | Trend>0.02 | I_input trên G |
| `OPTICAL_BASELINE_DEVIATION:λ` | Baseline bật, d>0.02 ngoài dung sai isclose | I_input trên V |

`ORDER_GAP` là cảnh báo thứ tự hụt, không tự là cờ reject; khoảng đó vẫn chia đoạn cửa sổ.
`OPTICAL_BASELINE_NOT_CONFIGURED` và `MAINS_NOT_IDENTIFIABLE_FROM_FRAME_CSV` là cảnh báo giới hạn, không chứng nhận đã kiểm được hai vấn đề ấy.
`FULL_CONTEXT`/`INSUFFICIENT_CONTEXT`/`NOT_EVALUATED` mô tả ngữ cảnh Hampel.
`FILTERED`/`REJECTED_INPUT`/`INSUFFICIENT_FILTER_CONTEXT` mô tả hỗ trợ lọc.
Cờ quarantine `INVALID_RECORD`/`DUPLICATE_ORDER`/`CLOCK_INVALID` thuộc lớp trước gate; capture lỗi còn được phản ánh bằng lý do invalid.

<a id="cau-hinh"></a>

## 15. Cấu hình, phiên bản và nguồn gốc ngưỡng

Phiên bản package là 3.1.0; config mặc định 3.1.0-mapping-trial, QC registry 3.1.0, schema frame 2.
Đây là các đại lượng khác runtime Python tham chiếu 3.11.7.
Hardware mặc định revision UNVERIFIED, PGA2048 mV, ADC128 SPS, LED current metadata50 mA/kênh, TSL25X_MED/100 ms, verified=false.
Bù nhiệt/baseline quang tắt, profile UNAVAILABLE; các giá trị chờ model không phải hệ số thực nghiệm.

`_same_shape()`/`validate_config()` trong [`config.py`](../nir_pipeline/config.py) yêu cầu đúng key/kiểu/số hữu hạn, quan hệ weak<saturation<PGA, cửa sổ lẻ phù hợp và miền model hợp lệ.
`load_config()` cùng file còn kiểm version registry.
Một JSON parse được chưa đủ; thay cấu trúc hoặc giữ sai version vẫn phải qua validator.

Weak mặc định bằng mười lần floor đang đặt, chưa là floor đã đo hoặc giới hạn định lượng glucose.
Saturation là cổng phòng ngừa dưới PGA, chưa xác nhận điểm phi tuyến OPT101.
CV/trend/age/ambient và các tỷ lệ tối thiểu cần được khảo sát theo mục tiêu sai số rồi xác nhận độc lập.
Không nới ngưỡng chỉ để một mẫu bất lợi thành ACCEPTED.

`code_identity()` trong [`provenance.py`](../nir_pipeline/provenance.py) giữ HEAD/hash source và hợp đồng; working tree vẫn có thể khác HEAD.
Nó không hash mọi tài liệu/test/workflow, nên hồ sơ tái lập cần giữ thêm các tệp liên quan.
SHA-256 phát hiện khác biệt với bản kê, không xác nhận đúng vật lý.
Cách dùng config và reanalysis ở [Instruct — pipeline](Instruct.md#pipeline).

<a id="output"></a>

## 16. Đọc output theo lớp quyết định

Đường dẫn output được người chạy chọn; các tên dưới là **sản phẩm sinh khi chạy**, không phải tệp phải có sẵn trong checkout.
Header frame do [`output_schema.py`](../nir_pipeline/output_schema.py) giữ ổn định kể cả bảng rỗng.

| Sản phẩm frame | Cách đọc |
| :--- | :--- |
| `processed_signal.csv` | Mọi frame đọc được, pha nguồn, D/I/input/filtered, cờ và quyết định |
| `sample_summary.csv` | Mỗi cụm một dòng: đếm, thống kê, lý do ACCEPTED/REMEASURE |
| `clean_dataset.csv` | Từng frame accepted_for_analysis=true; không là bảng trung bình |
| `rejected_log.csv` | Mọi frame ngoài tập sạch, gồm KEEP thiếu hỗ trợ hoặc thuộc cụm xấu |
| `invalid_records.csv` | Record schema/logger/capture bị cách ly, không trộn thành frame đã xử lý |
| `config_used.json`, `manifest.json` | Snapshot config, nguồn/hash/số lượng/môi trường/mã/cảnh báo |
| `acquisition_config_used.json` | Có khi reanalysis khai báo config lúc thu |
| `signals.png` | Hình tùy chọn; khoảng không hỗ trợ đứt, cụm REMEASURE có vùng tô |

Đọc sample summary trước, rồi lần về frame và raw/sidecar tại vùng gây cờ.
Mean raw và filtered mean có thể dùng tập điểm khác; không coi chênh hai mean là bias thuần do bộ lọc.
Số dòng rejected log không nhất thiết bằng số frame REJECT.
Exit0 không chứng nhận có điểm sạch; exit1 do input invalid vẫn có thể kèm bảng để điều tra.

Thu frame giữ raw cùng wire log và từng manifest/invalid sidecar theo token; kiểm prefix giúp nối thêm mà vẫn kiểm các lần thu cũ.
Mô phỏng frame giữ truth và simulation sidecar; không truyền truth vào runner.
Characterization xuất config mới cùng fit report có nguồn/hash/status, không là kiểm định nồng độ.

Burst xuất `filtered_burst.csv`, `burst_summary.csv`, `phase_intensity_summary.csv`, config/manifest và hình tùy chọn.
Mô phỏng burst còn giữ raw/truth; nhãn chẩn đoán pha không thay frame QC.
Nghiên cứu ghi `metrics.csv`/`summary.json`, riêng ngưỡng kênh ghi `config_proposed.json`/`summary.json`.
Không nhầm sản phẩm có thể tái tạo với bằng chứng đã lưu bền vững; ngoại lệ provenance đã nêu tại [nghiên cứu](#nghien-cuu).

<a id="kiem-thu"></a>

## 17. Kiểm thử xác nhận được điều gì?

[`tests/test_pipeline.py`](../tests/test_pipeline.py) kiểm schema/config/gate/Hampel/phân đoạn/lọc/QC/runner và benchmark cơ bản.
[`tests/test_logger.py`](../tests/test_logger.py) dùng cổng/firmware giả để kiểm ACK, metadata, record lỗi, STOP và bằng chứng capture.
[`tests/test_mapping.py`](../tests/test_mapping.py) kiểm nhiệt/baseline quang/burst, capture burst và hợp đồng C++–Python.
[`tests/test_research.py`](../tests/test_research.py) kiểm simulator mở rộng, hỗ trợ bộ lọc, sweep/ablation/threshold và CLI nghiên cứu.

Hai test native compile C++ với g++ rồi parse output bằng Python thật.
Chúng dùng giao diện hardware giả, không chạy I2C/GPIO/Sensors/USB trên bo.
Thiếu g++ thì test native bị skip; cần đọc số skip khi diễn giải kết quả.
Build PlatformIO thêm bằng chứng compile target; upload thêm bằng chứng nạp; phép đo đối chứng thật mới đánh giá hệ đo.

Workflow [`tests.yml`](../.github/workflows/tests.yml) có discovery và demo mô phỏng; job firmware là tùy chọn thủ công.
Các CLI nghiên cứu mở rộng chưa có smoke riêng trong workflow, dù discovery thu nhận test nghiên cứu.
Không suy trạng thái CI từ xa từ nội dung YAML hoặc một lần test cục bộ.
Lệnh ở [Instruct — test](Instruct.md#test); kết quả trước/sau và clone sạch ở [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

<a id="tai-lap"></a>

## 18. Tái lập mà không ghi đè bằng chứng

Giữ cùng raw/sidecar, config, source, môi trường, lệnh và seed thì mới có đủ điều kiện đối chiếu một nghiên cứu.
Seed mới là lần rút nhiễu khác dưới giả thiết đã đặt, không tự là một hệ vật lý mới.
Benchmark không tự sao chép mọi quan sát/truth/config/mã; cần lưu hồ sơ thiết kế riêng khi dùng kết quả để báo cáo.
Channel-thresholds còn thiếu provenance tự động, nên không áp dụng giả định provenance chung cho nó.

`data/` và `output/` được Git bỏ qua; bản clone sạch không có dữ liệu chạy mẫu.
Phải tái tạo đầu vào theo [Instruct — clone sạch](Instruct.md#clone-sach) và [dữ liệu mô phỏng](Instruct.md#du-lieu-mo-phong).
Dùng thư mục chạy mới ở ngoài checkout cho hồ sơ nghiệm thu; không xóa bằng chứng cũ chỉ để tránh lỗi output tồn tại.
Hướng dẫn môi trường ở [Instruct — cài đặt](Instruct.md#cai-dat); chẩn đoán lỗi ở [Instruct — xử lý lỗi](Instruct.md#xu-ly-loi).

<a id="gioi-han"></a>

## 19. Giới hạn hiện tại và hướng mở rộng

**Mô phỏng:** magnitude, phân phối và ánh xạ telemetry là giả định; kết quả chỉ hỗ trợ kết luận trong thiết kế đã thử.
**Thuật toán:** ổn định không đồng nghĩa đúng mức; Hampel không nhận mọi bước thay đổi; bộ làm mượt có thể làm mất biến thiên thật.
**Ngưỡng:** PROVISIONAL, cần dark/noise/linearity/timing/đối chứng thực và xác nhận độc lập.
**Nhiệt/quang:** code fit có nhưng model vật lý chưa xác nhận; cùng mẫu/hình học là điều kiện thực không tự chứng minh được từ record.
**Mains:** burst chỉ bỏ thành phần hài mô hình hóa; không khôi phục alias hoặc thay telemetry frame.

**Phần cứng:** pin trong [`board_config.h`](../firmware/include/board_config.h) còn UNVERIFIED; target trong [`platformio.ini`](../firmware/platformio.ini) chưa chứng nhận tương đương bo thực.
Dòng LED ghi trong config là metadata kỳ vọng; firmware bật/tắt GPIO, chưa có mã điều khiển ổn dòng.
Driver, nguồn, dòng thực, quang học, điện áp, timing và hành vi USB cần xác minh trên thiết bị.
Làm theo [Instruct — thu thật](Instruct.md#thu-that) khi đủ điều kiện phần cứng; đổi data source không thay các phép xác nhận đó.

**Đề cương:** cần thu cuvette/nồng độ thật, xây dataset có provenance, thực hiện EDA, rồi mới xác định bài toán định lượng/đánh giá tương ứng.
**Tích hợp:** đánh giá ứng viên nghiên cứu với tiêu chí đã chốt trước khi mở rộng filter.method; không tự thay MA chỉ vì một bảng khuyến nghị.
**Dữ liệu:** tăng đa dạng mô hình và thử dữ liệu độc lập; công bố cả bỏ sót/loại nhầm, hỗ trợ, biến dạng và điều kiện thất bại.

Người đọc nên tự lần được: record đến từ đâu, I được tính ở đâu, mask ngắt cửa sổ thế nào, thống kê lấy tập nào và vì sao cụm cần đo lại.
[Map](Map.md) nối các câu hỏi đó với code/test; [DEFENSE_GUIDE](DEFENSE_GUIDE.md) nối với lập luận và giới hạn bằng chứng.
