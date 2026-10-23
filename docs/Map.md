# Truy vết yêu cầu, triển khai và bằng chứng — Project_CE

Tài liệu nối bốn yêu cầu hiện tại với mã nguồn, đường chạy, kiểm thử và kết quả kiểm chứng.
Phạm vi đánh giá là **phần mềm Simulation-First**: xử lý điện áp NIR và QC, chưa phải xác nhận thiết bị hoặc định lượng glucose.
Bốn yêu cầu lấy từ mục “Bốn yêu cầu hiện tại” trong README trước đợt xây dựng lại tài liệu, được diễn đạt theo phạm vi người dùng yêu cầu; repository không chứa Đề cương gốc để xác minh số mục, bảng hoặc task của Đề cương.

- Định nghĩa và nhãn dữ liệu: [mục 1](#dinh-nghia).
- Chi tiết từng yêu cầu: [yêu cầu 1](#yeu-cau-1), [yêu cầu 2](#yeu-cau-2), [yêu cầu 3](#yeu-cau-3), [yêu cầu 4](#yeu-cau-4).
- Đối chiếu nhanh: [bảng truy vết](#truy-vet), [trạng thái triển khai](#trang-thai).
- Lệnh tái lập: [Instruct](Instruct.md#clone-sach); thuật toán và cấu hình: [Tutorial](PROJECT_TUTORIAL.md#thuat-toan).
- Kết quả, ngày chạy, seed, môi trường và hash: [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

<a id="dinh-nghia"></a>

## 1. Định nghĩa mức đáp ứng và nguồn bằng chứng

**HOÀN THÀNH:** có mã trong đường chạy chính runner/CLI, có test tự động xác nhận hành vi, chạy được từ lệnh trong Instruct và có kết quả kiểm chứng bằng lần chạy thực.

**MỘT PHẦN:** có mã nhưng còn thiếu tích hợp vào đường chạy chính, test hoặc kiểm chứng; phần thiếu phải được nêu rõ.

**CHƯA TRIỂN KHAI:** chưa có mã phục vụ mục tiêu đó hoặc mới là kế hoạch.

Nhãn áp dụng cho thành phần và phạm vi ghi cạnh nó; một đường phần mềm hoàn thành không làm mọi mục tiêu vật lý của đề tài hoàn thành.
Lượt kiểm thử và quy trình từ bản clone sạch được dẫn về [hồ sơ kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung), không thay bằng số liệu lịch sử.

| Nhãn dữ liệu | Ý nghĩa khi đọc bằng chứng |
| --- | --- |
| **SIMULATION_ONLY** | Dữ liệu do simulator sinh; truth là đại lượng được quy định trong mô hình. |
| **FIXTURE_TEST** | Bản ghi dựng trong test, FakeHardware hoặc transport giả; dùng xác nhận hành vi phần mềm. |
| **REAL_UNVALIDATED** | Dữ liệu nhận từ thiết bị thật nhưng chưa xác nhận phép đo, phần cứng và giá trị phân tích. Hiện chưa có bộ dữ liệu thật được xác nhận trong repo. |

Tên nguồn trên là nhãn bằng chứng của tài liệu. Giá trị CLI và trường provenance thực tế vẫn theo [hợp đồng dữ liệu](PROJECT_TUTORIAL.md#du-lieu).
Một fixture truyền nhãn `real` để thử nhánh kiểm tra vẫn là **FIXTURE_TEST**.
Hash và ACK giúp kiểm tra hồ sơ thu; chúng không xác nhận cảm biến, đường quang hoặc nồng độ.

<a id="yeu-cau-1"></a>

## 2. Yêu cầu 1 — Tìm hiểu, so sánh và lựa chọn thuật toán phù hợp

**Mục tiêu kỹ thuật:** chọn cách xử lý theo mục tiêu tín hiệu, đối chứng, sai số và lượng dữ liệu còn đủ hỗ trợ; giữ lựa chọn development trước khi đánh giá validation.

**Cơ sở lý thuyết:** phân biệt phát hiện ngoại lai, làm mượt và kiểm tra điều kiện đo; phương án tốt phụ thuộc tín hiệu cần giữ và dạng nhiễu.
Các ứng viên, tiêu chí so sánh và giới hạn của từng họ lọc nằm tại [nghiên cứu](PROJECT_TUTORIAL.md#nghien-cuu) và [lọc thời gian](PROJECT_TUTORIAL.md#loc-thoi-gian).

**Mã và vai trò:**

- [scripts/compare_filters.py](../scripts/compare_filters.py): `compare()` tạo benchmark baseline; `compare_study()` cố định lựa chọn development để đánh giá validation; `main()` cung cấp CLI.
- [nir_pipeline/filters_ext.py](../nir_pipeline/filters_ext.py): `FILTERS`, `filter_series()` và `filter_frames()` triển khai các ứng viên nghiên cứu.
- [nir_pipeline/research.py](../nir_pipeline/research.py): `filter_benchmark()` chấm ứng viên, `summarize_filters()` tổng hợp đánh đổi, `filter_study()` điều phối development/validation.
- [scripts/research_study.py](../scripts/research_study.py): `main()` cung cấp lệnh con nghiên cứu và ghi báo cáo.

**Luồng thực thi:** CLI đọc config → sinh dữ liệu/truth theo seed → pipeline tạo mask → các ứng viên lọc dữ liệu còn hợp lệ → chấm sai số trên hỗ trợ so sánh → chọn trên development → báo kết quả lựa chọn đó trên validation.
Truth chỉ dùng cho chấm điểm bên ngoài pipeline.

**Đầu vào:** [calibration_config.json](../calibration_config.json), tập seed development/validation, điều kiện mô phỏng và tiêu chí nghiên cứu.
**Đầu ra:** bảng metrics và báo cáo lựa chọn, hỗ trợ, sai số, split; tên file được giải thích tại [đọc output](PROJECT_TUTORIAL.md#output).
Đầu ra nghiên cứu không tự thay cấu hình vận hành.

**Kiểm chứng:** thực hiện [benchmark](Instruct.md#benchmark), [nghiên cứu mở rộng](Instruct.md#nghien-cuu) và [kiểm thử](Instruct.md#test).
Các test chọn/giữ lựa chọn và hỗ trợ nằm trong [bảng truy vết](#truy-vet).
Kết luận định lượng và điều kiện chạy chỉ nằm tại [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

**Giới hạn:** baseline runner dùng `moving_average`; `median5` thuộc nhánh nghiên cứu, chưa được validator và đường lọc vận hành chấp nhận.
Không coi việc chọn được ứng viên nghiên cứu là đã triển khai ứng viên đó xuyên suốt QC và xuất dữ liệu.
Các thứ hạng chỉ có bằng chứng **SIMULATION_ONLY**, chưa được xác nhận trên thiết bị.

**Mức đáp ứng: MỘT PHẦN.** Đã có so sánh và lựa chọn có kiểm thử; còn thiếu tích hợp và kiểm chứng ứng viên nghiên cứu được chọn trong toàn bộ runner.
Lập luận và điều kiện nâng mức kết luận: [bảo vệ yêu cầu 1](DEFENSE_GUIDE.md#yeu-cau-1).

<a id="yeu-cau-2"></a>

## 3. Yêu cầu 2 — Mô phỏng dữ liệu sau thu nhận bằng Python

**Mục tiêu kỹ thuật:** sinh dữ liệu theo hợp đồng sau firmware, có nhiễu và biến cố được khai báo, tái lập theo seed; tách đáp án khỏi dữ liệu đưa vào xử lý.

**Cơ sở lý thuyết:** mô hình quan sát cần phân biệt nền cộng, sai lệch nhân, nhiễu ngẫu nhiên và biến cố.
Các phép chèn và giả định vật lý được trình bày tại [mô phỏng](PROJECT_TUTORIAL.md#mo-phong); cách hiểu NIR/cuvette tại [bối cảnh phép đo](PROJECT_TUTORIAL.md#nir-va-cuvette).

**Mã và vai trò:**

- [generate_fake_data.py](../generate_fake_data.py): `main()` tạo raw, truth và manifest mô phỏng.
- [nir_pipeline/simulation.py](../nir_pipeline/simulation.py): `simulate()` tạo các kịch bản baseline; `simulate_temperature_calibration()` tạo fixture nhiệt.
- [nir_pipeline/simulation_ext.py](../nir_pipeline/simulation_ext.py): `unit_series()` tạo chuỗi nhiễu; `simulate_ext()` tạo mô phỏng mở rộng, phân biệt biến cố với biến thiên thật khi được yêu cầu.
- [nir_pipeline/schema.py](../nir_pipeline/schema.py): `parse_record()`, `RecordValidator` và `read_csv()` thực thi hợp đồng CSV và thứ tự thu.
- [nir_pipeline/core.py](../nir_pipeline/core.py): `process_records()` nhận bản ghi đo, không nhận simulator truth.

**Luồng thực thi:** generator đọc config/seed → simulator trả raw và truth riêng → ghi CSV v2 cùng sidecar → runner đọc raw → parser kiểm hợp đồng → pipeline xử lý.
Nhánh nghiên cứu có thể dùng dữ liệu trong bộ nhớ; nhánh demo CSV kiểm tra thêm đường đọc/ghi thực tế.

**Đầu vào:** config, seed, danh sách kịch bản và tùy chọn sinh dữ liệu.
**Đầu ra:** raw theo hợp đồng v2, truth riêng và manifest; fixture nhiệt và burst có mục đích, hợp đồng riêng.
Repository clone sạch không có dữ liệu sinh sẵn; xem [tạo dữ liệu mô phỏng](Instruct.md#du-lieu-mo-phong).

**Kiểm chứng:** theo [quy trình clone sạch](Instruct.md#clone-sach), [tạo dữ liệu](Instruct.md#du-lieu-mo-phong), [pipeline](Instruct.md#pipeline) và [kiểm thử](Instruct.md#test).
Test kiểm tra tái lập, schema, truth tách riêng và phản ứng trước các phép chèn được ghi trong [bảng truy vết](#truy-vet).
Kết quả thực chạy và các kịch bản còn lọt QC: [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

**Giới hạn:** tên kịch bản như rung, bọt khí hoặc hở sáng chỉ mô tả phép chèn đã lập trình, chưa chứng minh simulator đại diện đầy đủ hiện tượng thật.
Trường `concentration` là metadata, chưa tạo thành dataset glucose hoặc mô hình đáp ứng nồng độ.
Không suy diễn khả năng phát hiện mọi nguyên nhân vật lý từ nhãn mô phỏng.

**Mức đáp ứng: HOÀN THÀNH trong phạm vi phần mềm mô phỏng.** Bằng chứng gồm **SIMULATION_ONLY** và **FIXTURE_TEST**; chưa bao gồm thu nhận thiết bị hoặc đo cuvette thật.
Lập luận: [bảo vệ yêu cầu 2](DEFENSE_GUIDE.md#yeu-cau-2).

<a id="yeu-cau-3"></a>

## 4. Yêu cầu 3 — Lọc nhiễu và xử lý tín hiệu bằng Python

**Mục tiêu kỹ thuật:** xử lý raw thành điện áp có truy vết, loại quan sát không hợp lệ, làm mượt đúng ngữ cảnh và giữ nguyên bằng chứng nguồn.

**Cơ sở lý thuyết:** các bước đảm nhiệm những loại sai lệch khác nhau; bộ lọc chỉ làm việc trên đoạn có đủ dữ liệu hợp lệ.
Chi tiết tại [trừ nền](PROJECT_TUTORIAL.md#tru-nen), [Hampel](PROJECT_TUTORIAL.md#hampel), [lọc thời gian](PROJECT_TUTORIAL.md#loc-thoi-gian) và [luồng xử lý](PROJECT_TUTORIAL.md#luong-xu-ly).

**Mã và vai trò:**

- [signal_processing.py](../signal_processing.py): `main()` nhận đối số vận hành và gọi runner.
- [nir_pipeline/runner.py](../nir_pipeline/runner.py): `run()` đọc/kiểm dữ liệu, điều phối xử lý và xuất hồ sơ; `plot_signals()` tạo đồ thị tùy chọn.
- [nir_pipeline/core.py](../nir_pipeline/core.py): `physical_gate()` tính đại lượng và gate; `detect_group()` tạo mask ngoại lai; `summarize_group()` tính QC/hỗ trợ; `process_records()` điều phối theo cụm liên tiếp.
- [nir_pipeline/signals.py](../nir_pipeline/signals.py): `contiguous_segments()`, `hampel_mask()`, `filter_segments()` và `robust_slope()` cung cấp các phép xử lý chính.
- [nir_pipeline/models.py](../nir_pipeline/models.py): `characterize()` tạo profile nhiệt hoặc đối chứng quang từ đầu vào đủ điều kiện.
- [nir_pipeline/mains.py](../nir_pipeline/mains.py): `harmonic_filter()`, `process_bursts()` và `summarize_phase_triplets()` xử lý nhánh burst riêng.

**Luồng thực thi:** CSV → kiểm schema/capture → chia cụm → trừ nền/gate → bù nhiệt khi đủ điều kiện → Hampel → lọc đoạn → QC cụm và hỗ trợ → xuất dữ liệu/quyết định.
Giá trị raw, input, bù và lọc giữ ở trường riêng; dữ liệu nguồn không bị thay thế bằng đáp án mô phỏng hoặc số nội suy.

**Đầu vào:** raw CSV v2, config phân tích và config lúc thu nếu phân tích lại; burst dùng CSV riêng.
**Đầu ra:** tín hiệu từng frame, tóm tắt cụm, tập đủ điều kiện phân tích, log loại/cách ly, config và manifest.
Ý nghĩa các trường và quyền vào tập sạch tại [output](PROJECT_TUTORIAL.md#output).

**Kiểm chứng:** theo [pipeline](Instruct.md#pipeline), [nhiệt độ](Instruct.md#nhiet-do), [đối chứng quang](Instruct.md#doi-chung-quang), [burst](Instruct.md#burst) và [kiểm thử](Instruct.md#test).
Test kiểm tra mask vector, đoạn liên tục, đủ cửa sổ, bất biến raw và hành vi các nhánh trong [bảng truy vết](#truy-vet).
Hiệu quả mô phỏng và hỗ trợ còn lại: [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

**Giới hạn:** làm mượt không cứu cụm biến thiên kéo dài; các phép lọc có thể làm mất biến thiên thật hoặc mất hỗ trợ.
Bù nhiệt/đối chứng quang mặc định tắt và cần profile phù hợp; kiểm chứng phần mềm của các nhánh này chưa xác nhận hệ số thực nghiệm trên thiết bị.
Burst không khôi phục thành phần đã alias trong frame và không thay QC frame có telemetry; xem [giới hạn](PROJECT_TUTORIAL.md#gioi-han).

**Mức đáp ứng: HOÀN THÀNH cho pipeline phần mềm đang cấu hình trong phạm vi mô phỏng.** Tích hợp `median5` thuộc phần còn thiếu của yêu cầu 1; xác nhận nhiệt/quang/phần cứng vẫn **MỘT PHẦN**.
Lập luận: [bảo vệ yêu cầu 3](DEFENSE_GUIDE.md#yeu-cau-3).

<a id="yeu-cau-4"></a>

## 5. Yêu cầu 4 — Đánh giá chất lượng, loại quan sát và yêu cầu đo lại

**Mục tiêu kỹ thuật:** phân biệt lỗi bản ghi, lỗi frame và lỗi cụm; quyết định có lý do truy vết và ngăn dữ liệu không đạt vào tập phân tích.

**Cơ sở lý thuyết:** độ ổn định không đồng nghĩa độ đúng; QC phải xem dữ liệu chưa làm mượt và lượng dữ liệu hợp lệ còn lại.
Điều kiện, dấu so sánh, ngưỡng theo config và ý nghĩa từng cờ chỉ trình bày đầy đủ tại [gate](PROJECT_TUTORIAL.md#gate), [QC cụm](PROJECT_TUTORIAL.md#qc-cum) và [ngưỡng QC](PROJECT_TUTORIAL.md#nguong-qc).

**Mã và vai trò:**

- [nir_pipeline/config.py](../nir_pipeline/config.py): `validate_config()` kiểm cấu hình; `load_config()` kiểm phiên bản registry.
- [nir_pipeline/schema.py](../nir_pipeline/schema.py): `RecordValidator` và `read_csv()` cách ly bản ghi sai hợp đồng/thứ tự.
- [nir_pipeline/acquisition.py](../nir_pipeline/acquisition.py): `capture_evidence()` kiểm bằng chứng capture nếu có.
- [nir_pipeline/core.py](../nir_pipeline/core.py): `physical_gate()`, `detect_group()` và `summarize_group()` tạo cờ và quyết định.
- [nir_pipeline/research.py](../nir_pipeline/research.py): `fault_sweep()`, `summarize_sweep()`, `build_panel()`, `evaluate_panel()`, `threshold_sweep()` và `wilson()` khảo sát phát hiện/loại nhầm; `estimate_channel_thresholds()` đề xuất ngưỡng kênh.
- [schemas/qc_registry.json](../schemas/qc_registry.json) và [calibration_config.json](../calibration_config.json): danh mục cờ và cấu hình có phiên bản.

**Luồng thực thi:** kiểm cấu hình/schema/capture → cách ly bản ghi sai → gate và mask frame → thống kê cụm trên các tập điểm được quy định → quyết định `ACCEPTED` hoặc `REMEASURE` → runner chỉ xuất điểm đủ quyền phân tích.
Sweep chạy ngoài pipeline vận hành để đo phản ứng khi thay biên độ lỗi hoặc tham số, không tự cập nhật ngưỡng.

**Đầu vào:** raw, config và hồ sơ thu nếu có; sweep dùng panel mô phỏng cùng các tham số nghiên cứu.
**Đầu ra:** lý do cách ly, cờ frame/cụm, quyết định, hỗ trợ và báo cáo khảo sát; ngưỡng đề xuất chưa phải ngưỡng đã xác nhận.

**Kiểm chứng:** theo [pipeline](Instruct.md#pipeline), [nghiên cứu](Instruct.md#nghien-cuu), [kiểm thử](Instruct.md#test) và [xử lý lỗi](Instruct.md#xu-ly-loi).
Các test biên, fail-closed và quyết định cuối được dẫn trong [bảng truy vết](#truy-vet).
Tỷ lệ phát hiện, loại nhầm và trường hợp bỏ sót chỉ ghi tại [Kết quả kiểm chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung).

**Giới hạn:** ngưỡng còn `PROVISIONAL`; điều kiện đạt QC chưa xác nhận bias, độ đúng thiết bị hoặc khả năng định lượng glucose.
Nhánh đề xuất ngưỡng kênh chưa tự kiểm QC/capture trước fit và thiếu provenance đầy đủ; phải kiểm dữ liệu trước bằng runner.
Runner chưa bắt buộc manifest cho mọi CSV mang nhãn `real`; vì vậy nguồn khai báo chưa đủ xác nhận thu thật.

**Mức đáp ứng: HOÀN THÀNH cho cơ chế đánh giá/loại phần mềm trong phạm vi mô phỏng.** Hiệu chuẩn và xác nhận ngưỡng thực nghiệm vẫn **MỘT PHẦN**.
Lập luận: [bảo vệ yêu cầu 4](DEFENSE_GUIDE.md#yeu-cau-4).

<a id="truy-vet"></a>

## 6. Bảng truy vết yêu cầu → mã → kiểm thử → kết quả

Tên test dưới đây giữ đúng tên method trong source. Chúng xác nhận hành vi được ghi trong cột kết quả; kết quả chạy, số lượng và số liệu chỉ nằm ở tài liệu bằng chứng.

| Yêu cầu | Module | Hàm/Class | Test case | Kết quả kiểm chứng |
| --- | --- | --- | --- | --- |
| 1 — baseline | [scripts/compare_filters.py](../scripts/compare_filters.py) | `compare()`, `compare_study()` | [tests/test_pipeline.py](../tests/test_pipeline.py): `test_compare_common_support_and_reduces_stationary_noise`, `test_validation_cannot_reselect_development_candidate` | So cùng hỗ trợ, giữ lựa chọn development; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 1 — ứng viên mở rộng | [nir_pipeline/filters_ext.py](../nir_pipeline/filters_ext.py) | `filter_series()`, `filter_frames()` | [tests/test_research.py](../tests/test_research.py): `test_constant_and_support`, `test_median_removes_isolated_spike_ma_does_not` | Bảo toàn mức hằng, hành vi spike/hỗ trợ; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 1 — nghiên cứu lựa chọn | [nir_pipeline/research.py](../nir_pipeline/research.py) | `filter_study()`, `summarize_filters()` | [tests/test_research.py](../tests/test_research.py): `test_filter_study_freezes_choice_and_rejects_overlap` | Cố định lựa chọn, từ chối seed giao; chưa tích hợp ứng viên vào runner; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 2 — mô phỏng gốc | [nir_pipeline/simulation.py](../nir_pipeline/simulation.py) | `simulate()` | [tests/test_pipeline.py](../tests/test_pipeline.py): `test_simulation_repeatable_and_truth_never_consumed`, `test_each_scripted_fault_is_rejected_at_the_right_scope` | Tái lập, truth tách riêng, kiểm phản ứng phép chèn; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 2 — mô phỏng mở rộng | [nir_pipeline/simulation_ext.py](../nir_pipeline/simulation_ext.py) | `unit_series()`, `simulate_ext()` | [tests/test_research.py](../tests/test_research.py): `test_noise_models_unit_variance_and_correlation`, `test_rows_are_schema_valid_repeatable_and_truth_free`, `test_real_change_only_moves_truth_when_requested` | Kiểm nhiễu, hợp đồng và ý nghĩa truth; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 2 — hợp đồng CSV | [nir_pipeline/schema.py](../nir_pipeline/schema.py) | `parse_record()`, `RecordValidator`, `read_csv()` | [tests/test_pipeline.py](../tests/test_pipeline.py): `test_exact_versions`, `test_duplicate_and_reverse_clock`, `test_bad_header_and_quarantine` | Định dạng chính xác, thứ tự/clock, cách ly lỗi; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 2 — logger/firmware | [serial_logger.py](../serial_logger.py), [firmware/include/protocol.h](../firmware/include/protocol.h) | `capture()`, `RequestClient`, `nir::Controller` | [tests/test_logger.py](../tests/test_logger.py): `test_ack_stop_and_preserved_device_time`, `test_boot_change_stops_capture`; [tests/test_pipeline.py](../tests/test_pipeline.py): `test_native_firmware_contract` | Hợp đồng trên transport/FakeHardware; **FIXTURE_TEST**; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 3 — Hampel và vector | [nir_pipeline/core.py](../nir_pipeline/core.py), [nir_pipeline/signals.py](../nir_pipeline/signals.py) | `detect_group()`, `hampel_mask()` | [tests/test_pipeline.py](../tests/test_pipeline.py): `test_boundary_spikes_are_detected_and_rejected`, `test_single_channel_spike_rejects_vector_without_replacement` | Loại vector và giữ raw; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 3 — lọc đoạn | [nir_pipeline/signals.py](../nir_pipeline/signals.py) | `contiguous_segments()`, `filter_segments()` | [tests/test_pipeline.py](../tests/test_pipeline.py): `test_temporal_filter_uses_each_channel_and_complete_window`, `test_rejection_and_time_order_source_gaps_split_filters` | Lọc từng kênh, không nối qua gap, không xuất biên thiếu cửa sổ; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 3 — nhiệt/quang | [nir_pipeline/models.py](../nir_pipeline/models.py), [nir_pipeline/core.py](../nir_pipeline/core.py) | `characterize()`, `physical_gate()`, `summarize_group()` | [tests/test_mapping.py](../tests/test_mapping.py): `test_temperature_inverse_model_preserves_raw`, `test_temperature_characterization_matches_fixture`, `test_constant_attenuation_needs_clean_reference`, `test_trial_models_cannot_be_used_as_real_calibration` | Nhánh có điều kiện được kiểm bằng fixture; chưa xác nhận hệ số thiết bị; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 3 — burst | [nir_pipeline/mains.py](../nir_pipeline/mains.py) | `harmonic_filter()`, `summarize_phase_triplets()` | [tests/test_mapping.py](../tests/test_mapping.py): `test_removes_three_harmonics_preserves_dc_and_linear_trend`, `test_low_rate_nyquist_and_short_bursts_are_rejected`, `test_phase_triplets_dark_correct_without_claiming_full_frame_qc` | Phạm vi burst riêng, không thay QC frame; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 4 — biên gate | [nir_pipeline/core.py](../nir_pipeline/core.py) | `physical_gate()` | [tests/test_pipeline.py](../tests/test_pipeline.py): `test_zero_negative_and_min_boundary`, `test_dark_drift_vs_absolute_excess`; [tests/test_mapping.py](../tests/test_mapping.py): `test_saturation_at_cutoff_in_any_raw_phase` | Kiểm đại lượng và dấu biên; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 4 — QC cụm | [nir_pipeline/core.py](../nir_pipeline/core.py) | `summarize_group()`, `process_records()` | [tests/test_pipeline.py](../tests/test_pipeline.py): `test_sd_and_cv_use_unsmoothed_values`, `test_rejection_fraction_boundary`, `test_invalid_records_count_and_missing_metadata_fail_closed` | Dùng dữ liệu chưa làm mượt, ghi lý do đo lại, fail-closed; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 4 — capture lỗi | [serial_logger.py](../serial_logger.py), [nir_pipeline/acquisition.py](../nir_pipeline/acquisition.py) | `capture()`, `capture_evidence()` | [tests/test_logger.py](../tests/test_logger.py): `test_stop_failure_is_not_reported_as_complete`, `test_capture_hash_detects_raw_tampering` | STOP/hash sai không thành phiên hoàn chỉnh; **FIXTURE_TEST**; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |
| 4 — khảo sát ngưỡng | [nir_pipeline/research.py](../nir_pipeline/research.py) | `fault_sweep()`, `threshold_sweep()`, `estimate_channel_thresholds()` | [tests/test_research.py](../tests/test_research.py): `test_fault_sweep_endpoints`, `test_threshold_sweep_and_invalid_config`, `test_channel_thresholds_and_weak_1050` | Khảo sát phản ứng, từ chối cấu hình không hợp lệ; ngưỡng vẫn thử nghiệm; [bằng chứng](DEFENSE_GUIDE.md#ket-qua-kiem-chung). |

<a id="trang-thai"></a>

## 7. Trạng thái triển khai và khoảng cách còn lại

| Thành phần/phạm vi | Trạng thái | Căn cứ và phần còn thiếu |
| --- | --- | --- |
| Yêu cầu 1: lựa chọn thống nhất với runner | **MỘT PHẦN** | Có benchmark/CLI/test; ứng viên nghiên cứu `median5` chưa được tích hợp và kiểm chứng trong runner. |
| Yêu cầu 2: mô phỏng sau thu nhận | **HOÀN THÀNH** | Có simulator, generator, CSV, test và quy trình tái lập; chỉ kết luận trong phạm vi **SIMULATION_ONLY**. |
| Yêu cầu 3: pipeline lọc đang cấu hình | **HOÀN THÀNH** | Có runner/CLI, test, đầu ra và kiểm chứng mô phỏng; không đồng nghĩa đã xác nhận mọi phương pháp hoặc thiết bị. |
| Yêu cầu 4: cơ chế gate/QC và loại mẫu | **HOÀN THÀNH** | Có cờ/quyết định, test biên, sweep và kiểm chứng; ngưỡng vẫn `PROVISIONAL`. |
| Tích hợp bộ lọc nghiên cứu được chọn | **MỘT PHẦN** | Có triển khai nghiên cứu và test riêng; thiếu tích hợp vận hành, QC/hỗ trợ và đánh giá lại. |
| Đề xuất ngưỡng kênh | **MỘT PHẦN** | Có mã/CLI/test; thiếu tự kiểm QC/capture, provenance đầy đủ và xác nhận độc lập. |
| Bù nhiệt/đối chứng quang cho thiết bị thật | **MỘT PHẦN** | Có đường phần mềm và fixture; chưa có profile thực nghiệm được xác nhận cho phần cứng/mẫu thật. |
| Firmware/logger/hợp đồng burst | **MỘT PHẦN** | Có source, transport/FakeHardware và test native; thiếu xác nhận GPIO/I2C/USB/timing/đường quang trên bo thật. |
| Đo cuvette glucose thật | **CHƯA TRIỂN KHAI** | Chưa có phép đo thật được xác nhận theo Đề cương đã mô tả. |
| Dataset NIR–glucose thật | **CHƯA TRIỂN KHAI** | Raw mô phỏng và fixture không phải dataset nồng độ thực nghiệm. |
| EDA dataset glucose thật | **CHƯA TRIỂN KHAI** | Chưa có dataset đo thật làm đầu vào; đồ thị tín hiệu mô phỏng không thay EDA đó. |

Tình trạng **HOÀN THÀNH** ở yêu cầu 2–4 chỉ dùng cho chức năng phần mềm đã được chạy và kiểm thử theo [Instruct](Instruct.md#clone-sach).
Phần triển khai không được nâng mức chỉ vì CLI trả thành công hoặc test có tham số `real`.
Các giới hạn, nội dung cần thực nghiệm và điều kiện công bố kết luận nằm tại [giới hạn bằng chứng](DEFENSE_GUIDE.md#gioi-han) và [giới hạn hệ thống](PROJECT_TUTORIAL.md#gioi-han).
