# Giải trình học thuật và bằng chứng — Project_CE

[CÓ BẰNG CHỨNG] Sản phẩm hiện tại là phần mềm xử lý tín hiệu NIR và QC theo hướng Simulation-First. Kết luận được giới hạn bằng mã, kiểm thử và các lần chạy được ghi tại [Kết quả kiểm chứng](#ket-qua-kiem-chung); chưa có xác nhận phép đo glucose.

[CÓ BẰNG CHỨNG] Tài liệu này phụ trách lập luận, phản biện và kết quả. [Instruct.md](Instruct.md) giữ lệnh chi tiết; [PROJECT_TUTORIAL.md](PROJECT_TUTORIAL.md) giữ công thức, thuật toán và ngưỡng; [Map.md](Map.md) giữ truy vết yêu cầu tới hàm và test.

- [Phạm vi và mức bằng chứng](#pham-vi)
- [Yêu cầu 1: so sánh và lựa chọn](#yeu-cau-1)
- [Yêu cầu 2: mô phỏng dữ liệu](#yeu-cau-2)
- [Yêu cầu 3: lọc nhiễu bằng Python](#yeu-cau-3)
- [Yêu cầu 4: chất lượng và loại bỏ](#yeu-cau-4)
- [Kết quả kiểm chứng](#ket-qua-kiem-chung)
- [Giới hạn và công việc tiếp theo](#gioi-han)
- [Câu hỏi phản biện](#phan-bien)

<a id="pham-vi"></a>

## 1. Phạm vi và cách đọc kết luận

### 1.1. Khoảng cách với Đề cương

[CẦN XÁC MINH] Theo bối cảnh người dùng cung cấp, Giai đoạn 1 của Đề cương hướng tới phần cứng NIR, cuvette chứa glucose pha trong nước cất ở nhiều nồng độ, dataset NIR–glucose in-vitro và EDA. Repository không có Proposal gốc để kiểm chứng nguyên văn, số mục, bảng hoặc tên Task; đây là bối cảnh được cung cấp, không phải trích dẫn đã xác minh từ repo.

[CÓ BẰNG CHỨNG] Source hiện sinh điện áp giả định, xử lý theo hợp đồng CSV, lọc theo thời gian và quyết định QC. Không có dataset glucose thật, EDA của dataset đó hoặc mô hình suy nồng độ; metadata `concentration` không được dùng làm đáp án cho thuật toán. Xem [phạm vi](PROJECT_TUTORIAL.md#pham-vi), [NIR và cuvette](PROJECT_TUTORIAL.md#nir-va-cuvette) và [mô phỏng](PROJECT_TUTORIAL.md#mo-phong).

[CẦN XÁC MINH] Muốn nối lại mục tiêu Đề cương cần xác nhận đường quang/phần cứng, thiết kế mẫu chuẩn và phương pháp tham chiếu, thu dataset rồi đánh giá EDA, hiệu chuẩn và dự đoán độc lập. Thành công của phần mềm hiện tại chỉ cung cấp nền tảng cho công việc đó.

### 1.2. Nhãn kết luận và dữ liệu

[CÓ BẰNG CHỨNG] Nhãn **[CÓ BẰNG CHỨNG]** nghĩa là có căn cứ cụ thể trong source, test hoặc lần chạy được dẫn. Nó luôn có phạm vi: một test về giao thức không tự xác nhận phép đo vật lý.

[GIẢ THUYẾT] Nhãn **[GIẢ THUYẾT]** chỉ mô hình hoặc giải thích có điều kiện, chẳng hạn coi cụm đo là gần dừng hoặc coi một dạng biến thiên là chuyển động. Giả thuyết phải được kiểm tra trước khi dùng như kết luận về thiết bị.

[CẦN XÁC MINH] Nhãn **[CẦN XÁC MINH]** chỉ phần thiếu bằng chứng, cần thí nghiệm khác hoặc còn chưa tích hợp. Các nhãn này phân loại từng kết luận, không thay nhãn trạng thái triển khai của [Map.md](Map.md).

[CÓ BẰNG CHỨNG] **SIMULATION_ONLY** áp dụng cho kết quả từ simulator; **FIXTURE_TEST** áp dụng cho dữ liệu dựng để kiểm hành vi phần mềm. Native test sử dụng phần cứng giả thuộc FIXTURE_TEST, kể cả khi binary C++ chạy thành công.

[CẦN XÁC MINH] **REAL_UNVALIDATED** dùng khi có dữ liệu thu thật nhưng chưa được xác nhận. Chưa có dữ liệu thật đã xác nhận trong hồ sơ này; khai báo nguồn `real`, trạng thái model `EMPIRICAL` hoặc một hash không tự tạo bằng chứng đo đúng.

### 1.3. Đại lượng cần bảo toàn

[CÓ BẰNG CHỨNG] Đầu ra hiện tại là điện áp mV sau xử lý của từng bước sóng và quyết định chất lượng. Ba bước sóng là các chuỗi khác nhau; bộ lọc làm việc theo thời gian trên từng kênh, không lấy chúng làm các điểm của cùng một cửa sổ.

[GIẢ THUYẾT] Khi mẫu, hình học quang và nguồn phát được giữ nguyên trong cụm, mức quang được kỳ vọng gần dừng. Dưới giả thiết đó, nhiễu nhỏ có thể làm mượt, xung thưa có thể loại và thay đổi kéo dài có thể là lý do đo lại.

[CẦN XÁC MINH] Nếu ứng dụng thực sự cần theo dõi đại lượng thay đổi nhanh, phải xác định lại điều gì là tín hiệu cần giữ và điều gì là lỗi. Không dùng một chính sách QC gần dừng như bằng chứng rằng mọi biến thiên thật đều được bảo toàn.

<a id="yeu-cau-1"></a>

## 2. Yêu cầu 1 — Tìm hiểu, so sánh và lựa chọn thuật toán

### 2.1. Bản chất vấn đề và cơ sở lựa chọn

[CÓ BẰNG CHỨNG] Mục tiêu là chọn phương án phù hợp với tín hiệu, dạng nhiễu và lượng dữ liệu còn dùng được. Đường vẽ mượt hơn chỉ cho thấy ít dao động hơn; nó chưa chứng minh điện áp gần truth hơn hoặc không làm mất biến thiên cần giữ.

[GIẢ THUYẾT] Với mức gần hằng và nhiễu ngẫu nhiên phù hợp, lấy trung bình có thể giảm phương sai; với biến thiên thật nhanh, cùng thao tác có thể làm nhòe tín hiệu. Căn cứ toán, cách gộp sai số và hỗ trợ nằm tại [lọc thời gian](PROJECT_TUTORIAL.md#loc-thoi-gian) và [thiết kế nghiên cứu](PROJECT_TUTORIAL.md#nghien-cuu).

[CÓ BẰNG CHỨNG] Dự án có hai câu hỏi nghiên cứu: benchmark cơ bản chọn giữa các phương án vận hành trên tình huống gần dừng; nghiên cứu mở rộng thêm ràng buộc bám động và hỗ trợ. Hai thiết kế khác nhau về ứng viên, mô hình và hỗ trợ so sánh, nên không trộn số của chúng thành một bảng xếp hạng chung.

### 2.2. Phương án, ưu điểm và giới hạn

- [CÓ BẰNG CHỨNG] `none` là đối chứng sau các bước trước làm mượt. Nó giữ biến thiên và lượng hỗ trợ lớn hơn, nhưng giữ cả nhiễu ngẫu nhiên còn lại; không đồng nghĩa ON thô chưa xử lý.
- [GIẢ THUYẾT] Moving average dễ giải thích và có thể phù hợp mức gần dừng. Đổi lại, cửa sổ lớn có thể làm nhòe bước thay đổi và mất thêm điểm ở biên; hiệu quả lý tưởng còn phụ thuộc tương quan nhiễu.
- [GIẢ THUYẾT] Savitzky–Golay có thể hữu ích khi tín hiệu trơn phù hợp mô hình đa thức cục bộ. Khả năng đó không bảo đảm nó ít sai số hơn moving average trên tín hiệu hằng hoặc giữ được mọi biến cố ngắn.
- [GIẢ THUYẾT] Median có thể ít bị xung thưa chi phối và giữ bước chuyển mức tốt trong một số điều kiện. Nó vẫn có thể xóa một biến thiên thật ngắn hoặc thất bại khi phần lớn cửa sổ cùng bị nhiễu.
- [GIẢ THUYẾT] EMA và Kalman có thể hữu ích khi cần cơ chế truy hồi hoặc có mô hình trạng thái phù hợp. Khởi tạo, độ trễ và các giả định về nhiễu cần được kiểm tra; những cấu hình hiện có chưa đại diện toàn bộ hai họ phương pháp.

[CÓ BẰNG CHỨNG] Các tên ứng viên và tham số thực nằm trong `FILTERS` của [filters_ext.py](../nir_pipeline/filters_ext.py). Ý nghĩa cửa sổ, bậc đa thức, hệ số EMA và tỷ số nhiễu Kalman được giải thích tại [Tutorial](PROJECT_TUTORIAL.md#loc-thoi-gian); tên cấu hình nghiên cứu không mặc nhiên là giá trị hợp lệ trong config vận hành.

### 2.3. Thiết kế để so sánh công bằng

[CÓ BẰNG CHỨNG] Các ứng viên trong một benchmark dùng cùng quan sát và mask KEEP, rồi được chấm sai số trên giao hỗ trợ hữu hạn. Báo cáo hỗ trợ riêng bổ sung cái giá dữ liệu của mỗi phương án; thiếu hỗ trợ không được xem là sai số bằng không.

[CÓ BẰNG CHỨNG] Development quyết định ứng viên; validation đánh giá lựa chọn đã cố định. `compare_study()` trong [compare_filters.py](../scripts/compare_filters.py) và `filter_study()` trong [research.py](../nir_pipeline/research.py) đều giữ lựa chọn trước khi tính kết quả validation.

[CẦN XÁC MINH] Seed mới kiểm tính lặp lại trong mô hình. Validation mở rộng đổi cả dạng nhiễu và dạng tín hiệu nhưng vẫn dùng simulator; nó chưa là đối chứng vật lý độc lập hoặc xác nhận thứ hạng trên dữ liệu đo thật.

### 2.4. Lựa chọn hiện tại và đường triển khai

[CÓ BẰNG CHỨNG] MA3 là baseline đã tích hợp trong runner; median5 là lựa chọn nghiên cứu mở rộng của lần kiểm chứng này. Bằng chứng số chỉ nằm tại [kết quả benchmark](#ket-qua-benchmark), còn quy tắc chọn và miền tham số nằm tại [Tutorial](PROJECT_TUTORIAL.md#nghien-cuu).

[CÓ BẰNG CHỨNG] `compare()` và `compare_study()` điều phối benchmark cơ bản; `filter_benchmark()`, `summarize_filters()` và `filter_study()` điều phối nghiên cứu mở rộng. `filter_series()` và `filter_frames()` thực thi các ứng viên nghiên cứu; xem [Map: yêu cầu 1](Map.md#yeu-cau-1).

[CẦN XÁC MINH] median5 chưa được `validate_config()` hoặc `filter_segments()` vận hành chấp nhận. Vì vậy yêu cầu lựa chọn cuối cùng xuyên suốt pipeline có trạng thái **MỘT PHẦN**; không thể đổi tên MA3 thành median5 trong tài liệu để coi việc tích hợp đã xong.

### 2.5. Trước/sau, chỉ số và kiểm thử

[CÓ BẰNG CHỨNG] Đối chiếu trước/sau cần dùng cùng điểm quan sát khi mục tiêu là so bộ lọc; sau đó mới đọc RMSE, bias, hỗ trợ và hành vi ở vùng chuyển tiếp. Một phương án giảm nhiễu dừng nhưng tăng lỗi bám động có thể không đủ điều kiện lựa chọn.

[CÓ BẰNG CHỨNG] `test_compare_common_support_and_reduces_stationary_noise` và `test_validation_cannot_reselect_development_candidate` trong [test_pipeline.py](../tests/test_pipeline.py) kiểm các hợp đồng đó. `test_filter_study_freezes_choice_and_rejects_overlap` trong [test_research.py](../tests/test_research.py) kiểm việc cố định lựa chọn và từ chối seed giao nhau.

[CÓ BẰNG CHỨNG] `test_constant_and_support` và `test_median_removes_isolated_spike_ma_does_not` kiểm các ví dụ xác định về giữ mức, hỗ trợ và xung. Những test này kiểm cơ chế cụ thể, không chứng minh một phương án luôn tốt nhất.

### 2.6. Thất bại, cải tiến và câu hỏi khó

[CÓ BẰNG CHỨNG] Lần chạy mới có phương án sai số dừng thấp nhưng sai số động lớn; median5 cũng không đứng đầu khi chỉ xếp sai số dừng validation. Các trường hợp này được giữ tại [kết quả benchmark](#ket-qua-benchmark), không loại khỏi lập luận vì bất lợi cho lựa chọn.

[CẦN XÁC MINH] Cần thống nhất mục tiêu dừng/động, ghi nhận căn cứ nghiệp vụ của ràng buộc, tích hợp ứng viên đã chọn rồi kiểm lại QC và đầu ra trên dữ liệu độc lập. Không chỉnh tiêu chí sau khi thấy validation rồi tiếp tục gọi tập ấy là xác nhận độc lập.

**Hỏi: Vì sao không lấy bộ lọc có sai số dừng thấp nhất?**

[CÓ BẰNG CHỨNG] Quy tắc hiện có còn yêu cầu khả năng bám động và lượng hỗ trợ. Thành viên Pareto hoặc đứng đầu một chỉ số chưa tự đủ điều kiện chọn; phải đánh giá đúng mục tiêu đã công bố.

**Hỏi: MA3 và median5 cùng được nêu có phải tự mâu thuẫn?**

[CÓ BẰNG CHỨNG] Chúng trả lời hai thiết kế nghiên cứu khác nhau và có trạng thái tích hợp khác nhau. Phần chưa hoàn thiện là thống nhất lựa chọn cuối cùng vào đường vận hành, không phải che kết quả của một benchmark.

<a id="yeu-cau-2"></a>

## 3. Yêu cầu 2 — Dùng Python mô phỏng dữ liệu sau thu nhận

### 3.1. Bản chất vấn đề và giả định

[CÓ BẰNG CHỨNG] Khi chưa có thiết bị, cần quan sát có kiểm soát để kiểm thuật toán và biết điện áp sạch được giả định là gì. Simulator tạo quan sát đúng hợp đồng đầu vào, đồng thời giữ truth riêng để công cụ đánh giá chấm sau xử lý.

[GIẢ THUYẾT] Các mức quang, nhiễu, refill, ảnh hưởng nhiệt và ánh xạ ánh sáng sang telemetry là mô hình dựng trước. Tên như rung tay, bọt khí hoặc cuvette bẩn chỉ gợi nguyên nhân cho dạng biến đổi đã chèn, chưa đại diện mọi biểu hiện vật lý cùng tên.

[CÓ BẰNG CHỨNG] Phần [mô phỏng](PROJECT_TUTORIAL.md#mo-phong) giải thích công thức, đơn vị và phạm vi từng simulator. Phần [dữ liệu](PROJECT_TUTORIAL.md#du-lieu) phân biệt schema quan sát, truth và bằng chứng thu nhận.

### 3.2. Lựa chọn dữ liệu và đánh đổi

- [CÓ BẰNG CHỨNG] Fixture xác định giúp kiểm một hành vi hoặc biên cụ thể; kết quả dễ truy nguyên nhưng phạm vi hẹp.
- [CÓ BẰNG CHỨNG] Simulator ngẫu nhiên có seed cho phép thử nhiều lần rút dưới giả định đã công bố và tái tạo lần chạy; seed mới chưa tạo vật lý mới.
- [GIẢ THUYẾT] Nhiễu màu, đuôi nặng và lỗi kết hợp có thể làm lộ giới hạn của thiết kế chỉ dựa trên nhiễu trắng. Mức đại diện với thiết bị còn phụ thuộc phổ nhiễu và điều kiện đo thật.
- [CẦN XÁC MINH] Dữ liệu thật có đối chứng là bước cần thiết để đánh giá tính đại diện và nâng mức kết luận; hiện chưa có trong hồ sơ này.

[CÓ BẰNG CHỨNG] Simulator cơ bản phục vụ đường CSV và các tình huống gate/QC; simulator mở rộng phục vụ khảo sát nhiễu theo thời gian, biên độ lỗi và bám động. Chọn nhánh theo câu hỏi cần kiểm, không gộp các tên kịch bản thành số mô hình vật lý độc lập.

### 3.3. Triển khai, tham số và luồng đánh giá

[CÓ BẰNG CHỨNG] `simulate()` và `simulate_temperature_calibration()` nằm trong [simulation.py](../nir_pipeline/simulation.py); `unit_series()`, `_apply()` và `simulate_ext()` nằm trong [simulation_ext.py](../nir_pipeline/simulation_ext.py). [generate_fake_data.py](../generate_fake_data.py) ghi quan sát, truth và simulation manifest theo [quy trình tạo dữ liệu](Instruct.md#du-lieu-mo-phong).

[CÓ BẰNG CHỨNG] Seed kiểm soát lần rút ngẫu nhiên; số frame quyết định độ dài mỗi cụm; noise scale và correlation mô tả các khía cạnh khác nhau. Ý nghĩa và ngoại lệ của nhánh nhiệt nằm tại [Tutorial](PROJECT_TUTORIAL.md#mo-phong), tránh diễn giải một đối số đã ghi trong manifest như yếu tố thật sự được áp dụng ở mọi chế độ.

[CÓ BẰNG CHỨNG] Pipeline nhận quan sát; benchmark mới ghép kết quả với truth để tính lỗi. Nhãn kịch bản và nồng độ không được dùng để cho thuật toán biết trước điểm nào cần loại; `process_records()` không nhận bảng truth.

### 3.4. Bằng chứng trước/sau và cơ chế kiểm thử

[CÓ BẰNG CHỨNG] Đầu vào là các pha quang và telemetry bị nhiễu/lỗi; sau xử lý có điện áp suy ra, mask, quyết định frame/cụm và tập sạch. [Kết quả demo](#ket-qua-frame) cho thấy cùng một đường xử lý phân biệt cụm ổn định, xung đơn, thay đổi kéo dài và sai lệch cố định.

[CÓ BẰNG CHỨNG] `test_simulation_repeatable_and_truth_never_consumed` và `test_labels_do_not_influence_output` trong [test_pipeline.py](../tests/test_pipeline.py) kiểm tái lập và sự độc lập với nhãn. `test_rows_are_schema_valid_repeatable_and_truth_free` trong [test_research.py](../tests/test_research.py) kiểm schema, tái lập và tách truth ở simulator mở rộng.

[CÓ BẰNG CHỨNG] `test_noise_models_unit_variance_and_correlation` kiểm đặc trưng thống kê trong phạm vi test; `test_real_change_only_moves_truth_when_requested` kiểm định nghĩa tín hiệu thật khi đổi mục tiêu thí nghiệm. Đây là FIXTURE_TEST, không phải đặc trưng nhiễu đã đo trên thiết bị.

### 3.5. Giới hạn, cải tiến và câu hỏi khó

[CÓ BẰNG CHỨNG] Benchmark trong bộ nhớ chưa kiểm toàn bộ logger, CSV và capture. Demo CSV cùng test parser/runner bổ sung một lớp bằng chứng khác; không thay thế nhau chỉ vì cuối cùng đều tạo điện áp.

[CẦN XÁC MINH] Mô phỏng chưa xác nhận phổ rung tay, phân bố ánh sáng lạc, ảnh hưởng nhiệt hoặc đáp ứng glucose thật. Cần thu dark/stable trên nhiều lần/ngày, đặc trưng noise và đối chiếu mô hình trước khi gọi nó là đại diện thiết bị.

**Hỏi: Mô phỏng có phải tự tạo đáp án rồi chứng minh mình đúng?**

[CÓ BẰNG CHỨNG] Truth đúng là do mô hình quy định; vì vậy kết luận chỉ có hiệu lực dưới mô hình. Tách truth, công bố giả định, dùng đối chứng và giữ trường hợp thất bại giúp kiểm logic và đánh đổi, không biến dữ liệu giả thành thực nghiệm.

**Hỏi: Có cột concentration thì đã có dataset glucose chưa?**

[CÓ BẰNG CHỨNG] Không. Cột đó là metadata; simulator không có đường đáp ứng glucose đã hiệu chuẩn và phần xử lý không dự đoán nồng độ. Dataset in-vitro và EDA của Đề cương vẫn **CHƯA TRIỂN KHAI**.

<a id="yeu-cau-3"></a>

## 4. Yêu cầu 3 — Dùng Python lọc nhiễu và xử lý tín hiệu

### 4.1. Bản chất và cơ sở lý thuyết

[CÓ BẰNG CHỨNG] Chuỗi hiện có phân công trừ nền, gate, phát hiện xung, làm mượt trên đoạn hợp lệ và QC cụm. Mỗi bước xử lý một vấn đề riêng; không bước nào được xem là phép khử mọi nhiễu.

[GIẢ THUYẾT] Trừ nền có thể giảm thành phần cộng, nhưng không tự sửa suy giảm nhân, clipping hoặc hình học quang thay đổi. Điều kiện toán và các giả định về pha đo nằm tại [trừ nền](PROJECT_TUTORIAL.md#tru-nen), [Hampel](PROJECT_TUTORIAL.md#hampel), [lọc thời gian](PROJECT_TUTORIAL.md#loc-thoi-gian).

[CÓ BẰNG CHỨNG] QC độ ổn định dùng dữ liệu chưa làm mượt; đường sau lọc phẳng hơn không tự cứu cụm có xu thế hoặc biến thiên quá mức. Quyết định cuối vẫn phụ thuộc lượng hỗ trợ lọc, nên không nói QC hoàn toàn độc lập cấu hình bộ lọc.

### 4.2. Phương án và lý do giữ thiết kế hiện tại

- [CÓ BẰNG CHỨNG] Hampel hiện đánh mask, không thay giá trị bằng median. Lựa chọn này giữ dữ liệu nguồn và lý do loại; nhược điểm là mất điểm và làm giảm hỗ trợ lọc lân cận.
- [CÓ BẰNG CHỨNG] Không nối qua frame loại hoặc gap giúp đầu ra có ngữ cảnh xác định. Nội suy chưa có mô hình sai số được xác nhận nên chưa là đường vận hành hiện tại.
- [CÓ BẰNG CHỨNG] Baseline làm mượt đơn giản giúp truy nguyên kết quả. Việc nâng sang ứng viên nghiên cứu phải kiểm lại đầu ra, biên và QC, không chỉ so một RMSE.
- [CẦN XÁC MINH] Một giải pháp streaming nhân quả cần đặc tả khác về độ trễ và thời điểm chấp nhận. Pipeline hiện xử lý theo lô, có cửa sổ sử dụng quan sát phía sau và quyết định cả cụm.

[CÓ BẰNG CHỨNG] Tham số cửa sổ mô tả lượng ngữ cảnh; hệ số Hampel mô tả độ nhạy với độ lệch; noise floor tránh quyết định không hợp lý khi phân tán cục bộ rất nhỏ. Giá trị, công thức và dấu so sánh được giữ duy nhất tại [Tutorial](PROJECT_TUTORIAL.md#nguong-qc).

### 4.3. Triển khai và bằng chứng

[CÓ BẰNG CHỨNG] [signal_processing.py](../signal_processing.py) gọi `run()` trong [runner.py](../nir_pipeline/runner.py); `process_records()` trong [core.py](../nir_pipeline/core.py) điều phối gate, phát hiện và tổng hợp. `contiguous_segments()`, `hampel_mask()`, `filter_segments()` và `robust_slope()` nằm trong [signals.py](../nir_pipeline/signals.py).

[CÓ BẰNG CHỨNG] Raw được giữ; các đại lượng sau trừ nền, đầu vào lọc, bù nhiệt và sau lọc có trường riêng. Các điểm không đủ hỗ trợ được giữ thiếu và có trạng thái giải thích; chúng không được đổi thành điện áp bằng không.

[CÓ BẰNG CHỨNG] `test_single_channel_spike_rejects_vector_without_replacement`, `test_temporal_filter_uses_each_channel_and_complete_window` và `test_rejection_and_time_order_source_gaps_split_filters` kiểm mask vector, trục lọc và phân đoạn. `test_motion_and_drift_cannot_be_rescued_by_smoothing` cùng `test_sd_and_cv_use_unsmoothed_values` kiểm rằng làm mượt không che điều kiện QC.

[CÓ BẰNG CHỨNG] Đối chiếu trước/sau trong [ablation](#ket-qua-ablation) cho thấy vai trò các bước nhưng cũng có trường hợp còn lỗi lớn. `test_ablation_dark_subtraction_helps_and_gates_remove_frames` trong [test_research.py](../tests/test_research.py) kiểm một phần cơ chế; ablation chưa áp dụng toàn bộ quy tắc xuất tập sạch.

### 4.4. Các nhánh có điều kiện

[CÓ BẰNG CHỨNG] [models.py](../nir_pipeline/models.py) có `characterize()` để fit model nhiệt hoặc baseline quang từ dữ liệu có điều kiện kiểm soát. Bù nhiệt và đối chứng quang mặc định tắt; bật chúng cần profile và dữ liệu phù hợp theo [nhiệt độ](PROJECT_TUTORIAL.md#nhiet-do) và [đối chứng quang](PROJECT_TUTORIAL.md#doi-chung-quang).

[GIẢ THUYẾT] Mẫu, nồng độ, cuvette, dòng phát và hình học phải tương ứng khi fit/áp dụng model. Metadata và cam kết của người vận hành giúp kiểm hợp đồng nhưng chưa quan sát được đầy đủ việc các điều kiện vật lý đó thật sự bất biến.

[CÓ BẰNG CHỨNG] `harmonic_filter()` trong [mains.py](../nir_pipeline/mains.py) xử lý CSV burst riêng để trừ thành phần tuần hoàn trong mô hình, giữ mức nền và xu thế. Burst thiếu telemetry cần cho QC frame; [Tutorial về burst](PROJECT_TUTORIAL.md#burst) nêu điều kiện lấy mẫu, nhận dạng và giới hạn.

[CÓ BẰNG CHỨNG] `test_temperature_inverse_model_preserves_raw`, `test_constant_attenuation_needs_clean_reference` và `test_trial_models_cannot_be_used_as_real_calibration` kiểm các ràng buộc model. Các test burst như `test_removes_three_harmonics_preserves_dc_and_linear_trend` và `test_unmodelled_frequency_residual_requires_recapture` kiểm giữ tín hiệu và từ chối trường hợp ngoài mô hình trong [test_mapping.py](../tests/test_mapping.py).

### 4.5. Thất bại, cải tiến và câu hỏi khó

[CÓ BẰNG CHỨNG] Hampel có thể bỏ sót lỗi kéo dài khi ngữ cảnh cục bộ cùng lệch; MA có thể tăng sai số với biến thiên thật. Sai lệch cố định có thể vượt QC ổn định khi chưa có baseline quang; bằng chứng ở [demo](#ket-qua-frame), [benchmark](#ket-qua-benchmark) và [ablation](#ket-qua-ablation).

[CẦN XÁC MINH] Hướng cải tiến là kiểm trên nhiễu đo được, đánh giá biến dạng và độ trễ theo mục tiêu sử dụng, rồi tích hợp phương án đã chọn. Không thêm độ phức tạp chỉ vì tên thuật toán mạnh hơn hoặc vì một đường vẽ đẹp hơn.

**Hỏi: Bộ lọc có làm mất thông tin thật không?**

[CÓ BẰNG CHỨNG] Có khả năng đó; các ứng viên được chấm riêng trên biến thiên thật trong benchmark mở rộng. Raw và hỗ trợ được giữ để kiểm tra; chưa có bằng chứng về ảnh hưởng lên sai số nồng độ vì chưa có mô hình nồng độ.

**Hỏi: Vì sao không dùng nhánh burst để tuyên bố frame đã sạch điện lưới?**

[CÓ BẰNG CHỨNG] Burst và frame có tốc độ, schema và phạm vi QC khác nhau. Xử lý được một thành phần trong burst không khôi phục thông tin đã alias ở frame, cũng không xác nhận nguồn nhiễu thực tế.

<a id="yeu-cau-4"></a>

## 5. Yêu cầu 4 — Thiết lập điều kiện chất lượng và loại bỏ

### 5.1. Bản chất và ba tầng quyết định

[CÓ BẰNG CHỨNG] Cần tách dòng không đúng hợp đồng, frame đọc được nhưng không đạt điều kiện và cụm không đủ chất lượng. Lọc chỉ ước lượng được trong miền có thông tin; dữ liệu clipping, quá yếu hoặc thiếu ngữ cảnh không được hợp thức hóa bằng đầu ra mượt.

[CÓ BẰNG CHỨNG] Parser cách ly dòng sai; gate/Hampel ghi lý do loại frame; QC cụm quyết định ACCEPTED hoặc REMEASURE. Một frame KEEP còn phải đủ đầu ra lọc và thuộc cụm ACCEPTED mới được đưa vào tập sạch; chi tiết ở [gate](PROJECT_TUTORIAL.md#gate) và [QC cụm](PROJECT_TUTORIAL.md#qc-cum).

[GIẢ THUYẾT] Các ngưỡng hiện tại là chính sách kỹ thuật nhằm cân bằng dữ liệu đủ, ổn định và độ nhạy lỗi. Trạng thái PROVISIONAL phản ánh rằng chúng chưa phải giới hạn được hiệu chuẩn trên thiết bị.

### 5.2. Phương án và ý nghĩa tham số

- [CÓ BẰNG CHỨNG] Gate điện áp kiểm đại lượng quang; telemetry kiểm trạng thái/điều kiện phụ trợ. Các đơn vị khác nhau không được trừ trực tiếp cho nhau hoặc gọi chung là một ngưỡng ánh sáng.
- [CÓ BẰNG CHỨNG] Số frame tối thiểu, tỷ lệ loại, coverage phát hiện và hỗ trợ lọc kiểm các khía cạnh đủ dữ liệu khác nhau. Qua một tiêu chí chưa đồng nghĩa qua quyết định tổng hợp.
- [CÓ BẰNG CHỨNG] CV kiểm độ phân tán tương đối, có xét noise floor; trend kiểm thay đổi kéo dài; baseline quang kiểm mức lệch so tham chiếu tương ứng. Một chỉ số đẹp không thay được các chỉ số còn lại.
- [GIẢ THUYẾT] Nới ngưỡng có thể giảm loại nhầm nhưng tăng bỏ sót; siết ngưỡng có thể gây hiệu ứng ngược. Do mask và hỗ trợ tương tác, không giả định mọi chỉ số tổng đều đơn điệu theo từng tham số.

[CÓ BẰNG CHỨNG] Dấu so sánh, đại lượng trước/sau trừ nền và ngưỡng đúng phiên bản được giải thích tại [bảng ngưỡng QC](PROJECT_TUTORIAL.md#nguong-qc). Không diễn giải ngưỡng yếu điện áp như LOQ nồng độ hoặc ngưỡng bão hòa cấu hình như giới hạn tuyến tính OPT101 đã đo.

### 5.3. Triển khai và kiểm chứng

[CÓ BẰNG CHỨNG] `physical_gate()`, `detect_group()` và `summarize_group()` thực thi chính sách trong [core.py](../nir_pipeline/core.py); [calibration_config.json](../calibration_config.json) giữ tham số và [qc_registry.json](../schemas/qc_registry.json) giữ tên cờ. [Map: yêu cầu 4](Map.md#yeu-cau-4) truy vết từng lớp tới test.

[CÓ BẰNG CHỨNG] `test_zero_negative_and_min_boundary`, `test_saturation_at_cutoff_in_any_raw_phase`, `test_ambient_threshold_equal` và `test_rejection_fraction_boundary` kiểm các biên quan trọng. `test_minimum_group_length_and_filter_support` và `test_invalid_records_count_and_missing_metadata_fail_closed` kiểm thiếu dữ liệu và bản ghi cách ly.

[CÓ BẰNG CHỨNG] `fault_sweep()` và `threshold_sweep()` trong [research.py](../nir_pipeline/research.py) khảo sát phát hiện/bỏ sót theo quyết định đã định nghĩa. Với spike, câu hỏi là frame chèn xung có bị loại; với lỗi cấp cụm, câu hỏi là cụm có REMEASURE, chưa phải nhận dạng đúng nguyên nhân vật lý.

### 5.4. Trước/sau và đọc TPR/FPR

[CÓ BẰNG CHỨNG] Sau QC, dữ liệu không dùng được vẫn có trong bảng truy vết và nhật ký. `rejected_log.csv` bao gồm cả frame KEEP thiếu hỗ trợ hoặc thuộc cụm REMEASURE, nên không được đồng nhất số dòng của nó với số frame REJECT.

[CÓ BẰNG CHỨNG] TPR và FPR của panel là chỉ số cấp cụm; tỷ lệ loại frame âm trả lời câu hỏi khác. Các kết quả cùng bỏ sót được giữ tại [kết quả QC](#ket-qua-qc); không gọi chúng là độ nhạy/độ đặc hiệu lâm sàng.

[CẦN XÁC MINH] Khoảng Wilson do code trả mô tả bất định của tỷ lệ, nhưng panel gộp nhiều loại lỗi dùng chung seed có phụ thuộc và xác suất khác nhau. Chưa có bằng chứng coverage danh định cho toàn bộ thiết kế hỗn hợp; không dùng khoảng đó như chứng nhận thống kê tổng quát.

### 5.5. Ngưỡng riêng kênh và công việc còn thiếu

[CÓ BẰNG CHỨNG] `estimate_channel_thresholds()` ước lượng tham số kênh từ một cụm và từ chối tín hiệu quá yếu theo heuristic hiện có. Đầu ra là đề xuất PROVISIONAL_ESTIMATE_NOT_VALIDATED, không tự sửa config gốc.

[CÓ BẰNG CHỨNG] Nhánh `channel-thresholds` hiện chưa kiểm danh sách dòng lỗi, chưa tự xác nhận QC/capture và chưa ghi đầy đủ provenance như các lệnh nghiên cứu khác. Vì vậy chức năng này là **MỘT PHẦN**; hướng dẫn yêu cầu kiểm dữ liệu trước trong [Instruct](Instruct.md#nghien-cuu).

[CẦN XÁC MINH] Cần đo dark/noise/tuyến tính và ảnh hưởng môi trường, chọn ngưỡng trên tập phát triển, rồi giữ config để xác nhận trên tập độc lập. Quét ngưỡng hiện chưa tự chọn tối ưu hoặc tách validation; không hạ ngưỡng chỉ để một mẫu bất lợi được chấp nhận.

**Hỏi: Vì sao mẫu này bị loại?**

[CÓ BẰNG CHỨNG] Trả lời bằng record nguồn, cờ frame, cờ cụm và hỗ trợ thực tế; đối chiếu đại lượng với config đúng phiên bản. Không suy nguyên nhân vật lý duy nhất chỉ từ tên cờ.

**Hỏi: Đạt QC có nghĩa điện áp đúng không?**

[CÓ BẰNG CHỨNG] Đạt QC nghĩa là vượt các điều kiện đang áp dụng. Sai lệch cố định hoặc ảnh hưởng nhiệt chưa bù có thể vẫn qua kiểm ổn định; cần chuẩn/đối chứng tương ứng để đánh giá bias.

<a id="ket-qua-kiem-chung"></a>

## 6. Kết quả kiểm chứng

### 6.1. Hồ sơ chung và nguồn số liệu

[CÓ BẰNG CHỨNG] Mọi số kết quả trong mục này được đọc từ lần chạy thực ngày **2026-10-23**, không chép số định lượng từ tài liệu cũ. Hồ sơ A ở `/tmp/project-ce-audit-CmQiK4`; đây là nơi tạm của lượt kiểm, không phải dữ liệu được phát hành cùng bản clone.

[CÓ BẰNG CHỨNG] Môi trường A: Python **3.11.7**, NumPy **1.26.4**, SciPy **1.11.4**, Matplotlib **3.9.4**, pyserial **3.5**, g++ **15.2.0**. HEAD lúc chạy: `d509d52ca3e5a51e3c82a659113dc40617663e73`; working tree tài liệu được ghi riêng trong hồ sơ bảo toàn.

[CÓ BẰNG CHỨNG] Ký hiệu **C0** trong mọi tiểu mục dưới là SHA-256 config gốc `4dbbbc637789ac8fbd6c34aacbc0397dde6e397f25c0195bebbba1e1af33d09f`. Ngày, seed, config và nguồn kết quả của từng nhóm được ghi cùng nhau; các hash metrics chỉ xác nhận nội dung, không xác nhận mô hình vật lý.

[CÓ BẰNG CHỨNG] `smoke-commands.json` trong hồ sơ A lưu argv thực tế và mã thoát của từng lệnh; các tên lượt dưới khớp trường `name` của hồ sơ đó. [Instruct](Instruct.md) là nơi chứa cú pháp tái lập; tên đường dẫn tạm có thể đổi nhưng không được đổi seed/config/thiết kế rồi coi là cùng thí nghiệm.

[CẦN XÁC MINH] Lượt A dùng **3 seed cho mỗi tập**, chưa tái chạy nghiên cứu đầy đủ **20 seed** của hồ sơ cũ. Bảng dưới đủ chứng minh các nhánh chạy được và bộc lộ giới hạn trong mẫu nhỏ; không sử dụng các số cũ để bù cho phần chưa tái chạy.

### 6.2. Kiểm thử cơ sở A

[CÓ BẰNG CHỨNG] Ngày **2026-10-23**, lệnh tại [Instruct: kiểm thử](Instruct.md#test), config **C0**, seed suite **không áp dụng** vì từng fixture khai báo seed riêng: **87 test**, **0 skip**, **0 failure**, **0 error**, kết thúc OK. Unittest báo **4.905 s**; đây là thời gian của unittest, không phải toàn bộ thời gian cài môi trường.

[CÓ BẰNG CHỨNG] Fresh venv đã cài dependencies và `pip check` đạt. Có g++ nên **2 test native** chạy; chúng dùng phần cứng giả và không chạy đường I2C/GPIO thực. Nguồn đối chiếu là `baseline-meta.json`, `unittest-baseline.log` và `pip-check.log` trong hồ sơ A.

<a id="ket-qua-frame"></a>

### 6.3. Demo frame và quyết định xuất

[CÓ BẰNG CHỨNG] Ngày **2026-10-23**, seed **42**, config **C0**, lượt `generate` và `pipeline`, theo [tạo dữ liệu](Instruct.md#du-lieu-mo-phong) và [pipeline](Instruct.md#pipeline): **570 frame**, **19 cụm**, **7 cụm ACCEPTED**, **184 frame sạch**. Có **354 KEEP**, **216 REJECT**, **386 dòng rejected_log**, **0 invalid**.

[CÓ BẰNG CHỨNG] Nguồn là `pipeline/manifest.json`, `pipeline/sample_summary.csv` và `pipeline/processed_signal.csv` dưới thư mục hồ sơ A. SHA-256 raw: `168245f0489206baf709b4da95a880b086b5651bc14ccf0f12add5b49890b9d1`; hash này xác định đầu vào của toàn bộ ví dụ cùng nhóm dưới.

- [CÓ BẰNG CHỨNG] `stable`: **30 valid**, **28 filtered**, ACCEPTED. Mất hỗ trợ ở biên không có nghĩa frame biên bị gate loại.
- [CÓ BẰNG CHỨNG] `spike_one`: **29 valid**, **25 filtered**, ACCEPTED sau loại frame xung. Lượng dữ liệu sạch giảm cả do xung và hỗ trợ quanh chỗ chia đoạn.
- [CÓ BẰNG CHỨNG] `step_motion` và `led_drift`: mỗi cụm **30 valid**, **28 filtered**, REMEASURE bởi UNSTABLE_GROUP/TREND; đầu ra lọc có thể tồn tại nhưng không vào tập sạch.
- [CÓ BẰNG CHỨNG] `temp_trend`: **30 valid**, **28 filtered**, REMEASURE bởi TEMP_TREND.
- [CÓ BẰNG CHỨNG] Các tình huống `ambient_constant`, `dark_drift`, `weak`, `saturation`, `ambient_light`, `temperature_high`, `sensor_stale` có **0 valid**, **0 filtered**, REMEASURE.
- [CÓ BẰNG CHỨNG] `bubble_step`: **29 valid**, **25 filtered**, REMEASURE; `bubble_transient`: **29 valid**, **26 filtered**, REMEASURE.
- [CÓ BẰNG CHỨNG] `dirty_cuvette` và `temperature_shift`: mỗi cụm **30 valid**, **28 filtered**, vẫn ACCEPTED khi baseline quang và bù nhiệt tắt. Đây là trường hợp còn bias dù qua QC ổn định.

[CẦN XÁC MINH] Những kết quả này là SIMULATION_ONLY theo các dạng chèn đã định nghĩa. Tỷ lệ cụm chấp nhận của demo không phải tỷ lệ phát hiện lỗi ngoài thực địa.

<a id="ket-qua-benchmark"></a>

### 6.4. Benchmark cơ bản và nghiên cứu mở rộng

[CÓ BẰNG CHỨNG] Benchmark cơ bản ngày **2026-10-23**, config **C0**, development seed **1000–1002**, validation **2000–2002**, **30 frame/kịch bản**; lượt `compare` theo [Instruct: benchmark](Instruct.md#benchmark) tạo **342 dòng metrics**. Nguồn `comparison/summary.json`; SHA-256 metrics: `6bb481110ef2e13733495450b0a57f496d0a61baee8216b1ba3007854b1459a9`.

- [CÓ BẰNG CHỨNG] RMSE stable development, đơn vị mV: none **0.480328**, moving_average **0.258446**, savgol **0.310981**.
- [CÓ BẰNG CHỨNG] Lựa chọn development là moving_average; validation giữ lựa chọn này. RMSE stable validation: none **0.519351**, moving_average **0.312427**, savgol **0.370080 mV**.

[CÓ BẰNG CHỨNG] Nghiên cứu mở rộng cùng ngày/config/seed hai tập, **60 frame/kịch bản**, lượt `research-filters` theo [Instruct: nghiên cứu](Instruct.md#nghien-cuu), tạo **378 dòng metrics**. Nguồn `research-filters/summary.json`; hash metrics: `720fa790360c0950da350ec557b9ccde2dfa7abcc323ba0b6ee606b7ff8922e0`.

- [CÓ BẰNG CHỨNG] Development chọn median5: sai số dừng tương đối **0.587594**, động **0.682404**, hỗ trợ **0.922006**. Đây là tỷ số/chỉ phần hỗ trợ, không phải RMSE mV.
- [CÓ BẰNG CHỨNG] Validation của median5 đã cố định: dừng **0.689506**, động **1.072050**, hỗ trợ **0.874718**, chỉ số vùng giữa cụm **0.822728**.
- [CÓ BẰNG CHỨNG] Median5 xếp **7** theo riêng sai số dừng validation; thứ hạng đó chưa xét ràng buộc của quy tắc chọn.
- [CÓ BẰNG CHỨNG] MA3 development có lỗi động tương đối **1.660493**; Kalman `kalman_q0p01` có lỗi dừng **0.315057** nhưng động **12.132106**. Vì vậy ít lỗi dừng hơn chưa đủ bảo vệ một lựa chọn đa mục tiêu.

[CẦN XÁC MINH] Hai benchmark dùng hỗ trợ chung riêng của từng thiết kế; không so trực tiếp trị số giữa chúng để tuyên bố đổi bộ lọc đã cải thiện vận hành. Chưa có khoảng tin cậy RMSE hoặc pass/fail khoa học tự động, và median5 chưa được tích hợp runner.

<a id="ket-qua-qc"></a>

### 6.5. Phát hiện lỗi, bỏ sót và loại nhầm

[CÓ BẰNG CHỨNG] Fault sweep ngày **2026-10-23**, seed **1000–1002**, config **C0**, **30 frame/cụm**, lượt `research-fault-sweep` theo [Instruct: nghiên cứu](Instruct.md#nghien-cuu): **243 dòng metrics**. Nguồn `research-fault-sweep/summary.json`; hash metrics: `9d4ee4b34a07b4a3d3d19c2a15248ba6a428bc30554106fd24eac86ad88e63b8`.

- [CÓ BẰNG CHỨNG] Spike **3 mV** phát hiện **2/3**, bỏ sót **1/3**; spike **5 mV** phát hiện **3/3**, nhưng khoảng Wilson mã trả chỉ khoảng **[0.438494; 1]**.
- [CÓ BẰNG CHỨNG] Step biên độ **0.02** phát hiện **3/3** theo quyết định cụm. Kết quả chưa chỉ ra một cơ chế riêng đã nhận dạng đúng nguyên nhân.
- [CÓ BẰNG CHỨNG] `weak_1050` tại mức tín hiệu **10 mV** có **1/3** cụm REMEASURE; đây là quyết định tổng hợp, không phải phép đọc ngưỡng weak từ crossing.
- [CÓ BẰNG CHỨNG] Combined thang **1** phát hiện **2/3**, thang **2** phát hiện **3/3**. Lỗi kết hợp mặc định vẫn có bỏ sót trong lượt nhỏ này.

[CÓ BẰNG CHỨNG] Threshold sweep cùng ngày/seed/config/cỡ cụm, lượt `research-threshold-sweep` theo [Instruct: nghiên cứu](Instruct.md#nghien-cuu), có **42 cụm** gồm **33 dương**, **9 âm**; tạo **42 dòng metrics** theo lưới. Hash metrics: `454b05820afd85d140f2cd87351ff54289fedfb7576960d3ea33e30a11c4d27a`.

[CÓ BẰNG CHỨNG] Tại các dòng `is_current=True` của `research-threshold-sweep/metrics.csv`, TPR là **26/33 = 0.787879**, FPR **0/9 = 0**. Có **1/270 frame âm** bị loại, tỷ lệ **0.003704**; FPR cấp cụm bằng không vẫn có thể đi kèm loại frame âm.

[CÓ BẰNG CHỨNG] TPR theo từng lỗi cấp cụm, cùng hồ sơ trên; mỗi lỗi có **3 trial**:

- [CÓ BẰNG CHỨNG] `step`: **3/3** phát hiện, **0/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `drift`: **3/3** phát hiện, **0/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `random_walk`: **2/3** phát hiện, **1/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `tremor_sine`: **3/3** phát hiện, **0/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `tremor_burst`: **1/3** phát hiện, **2/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `ambient_flicker`: **0/3** phát hiện, **3/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `lid_open`: **3/3** phát hiện, **0/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `dark_offset`: **3/3** phát hiện, **0/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `weak_1050`: **3/3** phát hiện, **0/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `temp_ramp`: **3/3** phát hiện, **0/3** bỏ sót.
- [CÓ BẰNG CHỨNG] `combined`: **2/3** phát hiện, **1/3** bỏ sót.

[CẦN XÁC MINH] Khoảng Wilson mã trả cho TPR gộp là **[0.622480; 0.893241]**, FPR **[0; 0.299153]**. Không diễn giải FPR quan sát bằng không thành không bao giờ loại nhầm; không diễn giải mọi trial mạnh được phát hiện thành xác suất phát hiện thật tuyệt đối.

<a id="ket-qua-ablation"></a>

### 6.6. Ablation và sai số còn lại

[CÓ BẰNG CHỨNG] Ngày **2026-10-23**, seed **1000–1002**, config **C0**, **30 frame/cụm**, lượt `research-ablation` theo [Instruct: nghiên cứu](Instruct.md#nghien-cuu), có **42 dòng gộp**. Nguồn `research-ablation/metrics.csv`; hash metrics: `c3a2e21aff83453a36d4711a6ada9f7ccd387b8097e388d8c23604490b810266`.

- [CÓ BẰNG CHỨNG] Stable: RMSE ON thô **7.511066 mV**, sau trừ trung bình dark **0.461836 mV**, sau Hampel **0.456828 mV**, sau MA3 **0.275517 mV**; tỷ lệ giữ ở bước cuối **0.900000**.
- [CÓ BẰNG CHỨNG] Spike: RMSE sau trừ dark **3.200167 mV**, sau Hampel **0.458248 mV**, sau MA3 **0.268928 mV**; tỷ lệ giữ cuối **0.800000**.
- [CÓ BẰNG CHỨNG] Random walk: RMSE cuối **5.160579 mV**, tỷ lệ giữ **0.788889**, tỷ lệ nhiễm trong điểm giữ theo chỉ tiêu ablation **0.492958**.
- [CÓ BẰNG CHỨNG] Combined: RMSE cuối **4.540369 mV**, tỷ lệ giữ **0.577778**, tỷ lệ nhiễm trong điểm giữ **0.480769**.

[CÓ BẰNG CHỨNG] Các bước dùng hỗ trợ riêng và chưa qua toàn bộ quyết định cụm; giảm RMSE không được đọc tách khỏi lượng dữ liệu mất. Đầu ra ablation còn nhiễm không đồng nghĩa các điểm ấy được pipeline vận hành đưa vào tập sạch; chỉ tiêu nhiễm được định nghĩa tại [Tutorial](PROJECT_TUTORIAL.md#nghien-cuu).

### 6.7. Nhiệt, đối chứng quang, burst và ngưỡng kênh

[CÓ BẰNG CHỨNG] Nhánh nhiệt ngày **2026-10-23**, seed sinh **42**, config thu **C0**, các lượt `generate-temp`, `characterize-temp`, `pipeline-temp` theo [Instruct: nhiệt độ](Instruct.md#nhiet-do): **150 frame**, **5 cụm đạt**, **140 điểm sạch**. Config fit SHA-256: `c9980301ae77c41f55ea2df06d27de87ccfda309d11cfd65d7c67f1f7a0f8d3a`.

[CÓ BẰNG CHỨNG] Trong `temp-config.fit.json`, alpha fit cho 850/940/1050 lần lượt **0.003005754 / 0.003992680 / 0.005019986 mỗi °C**. Raw nhiệt hash `2fb23afe3ec2be3290157ce57d7c9f19afff5e3443c0ab66a5a5824c4d13de9d`; kết quả chỉ kiểm fit/áp dụng trên fixture sinh theo cùng mô hình, profile vẫn TRIAL.

[CÓ BẰNG CHỨNG] Đối chứng quang cùng ngày, seed **42**, khởi đầu config **C0**, lượt `generate-clean`, `characterize-optics`, `generate-dirty`, `pipeline-optics` theo [Instruct: đối chứng quang](Instruct.md#doi-chung-quang). Config quang SHA-256: `09fdb1f4372eecefb660606955dfaa2493084b5e1d9106dc015757c4bf3300ba`.

[CÓ BẰNG CHỨNG] Trong `optical-pipeline/sample_summary.csv`, stable có **29 valid/25 filtered**, ACCEPTED; dirty có **30 valid/28 filtered**, REMEASURE do OPTICAL_BASELINE_DEVIATION cả ba kênh. Cả lượt có **60 frame**, **25 điểm sạch**; raw hash `f3fb5c42638986472de7b169e722fa347d8bb317d459e5e10af736e04966ce05`.

[CẦN XÁC MINH] Demo frame trước đó và demo quang dùng thiết kế sinh khác nhau; không gọi đây là đối chứng bật/tắt trên cùng raw. Kết quả chứng minh nhánh baseline quang hoạt động trong fixture này, chưa xác nhận đặc hiệu nguyên nhân cuvette bẩn.

[CÓ BẰNG CHỨNG] Burst ngày **2026-10-23**, seed **42**, config **C0**, lượt `burst` theo [Instruct: burst](Instruct.md#burst): **9 burst**, **4500 điểm**, nhịp mô phỏng **500 Hz**. Raw hash `9340968e43a022071a4315bd508443cddfc2fe9177ff7371ffe0564f8a29d442`; nguồn là `burst/manifest.json` và `burst/burst_summary.csv`.

[CÓ BẰNG CHỨNG] ON kênh 940 còn **499/500** điểm qua mask; biên độ fit 50/100/150 Hz khoảng **1.998018 / 0.999026 / 0.499053 mV**, residual RMS **0.050874 mV**, quyết định FILTERED. Kết quả là chẩn đoán ADC mô phỏng, không thay QC frame hoặc bằng chứng nguồn nhiễu trên bo.

[CÓ BẰNG CHỨNG] Ngưỡng kênh ngày **2026-10-23**, input clean seed **42**, config **C0**, lượt `channel-thresholds` theo [Instruct: nghiên cứu](Instruct.md#nghien-cuu): ước lượng từ **30 frame**; config đề xuất hash `add4f64cac1cc235bf91be8ee00ed6ecd0ee047d4f653a8c76898a4a9cfae3c2`. Các seed nghiên cứu **1000–1002** được CLI ghi nhưng không điều khiển phép ước lượng từ CSV.

[CẦN XÁC MINH] Trạng thái ngưỡng kênh vẫn PROVISIONAL_ESTIMATE_NOT_VALIDATED. Giá trị đề xuất không được áp ngược vào config mặc định hoặc dùng như bằng chứng xác nhận ngưỡng độc lập.

<a id="sau-tinh-gon"></a>

### 6.8. Kiểm tra sau tinh gọn và clone sạch

[CÓ BẰNG CHỨNG] Sau tinh gọn ngày **2026-10-23**, config **C0**, cùng lệnh [kiểm thử](Instruct.md#test), seed do từng fixture quy định: **87 test, 0 skip, 0 failure, 0 error**, unittest **4.137 s**. Cơ sở A cũng **87 test, 0 skip, 0 failure, 0 error**; không suy giảm kết quả. Nguồn: `b/post-prune-tests.log` và `b/post-prune-tests.json` trong hồ sơ A.

[CÓ BẰNG CHỨNG] Đã chạy nguyên **12 khối Bash** của [Instruct từ clone sạch](Instruct.md#clone-sach), gồm clone/apply bản chụp tài liệu chưa commit, venv mới, cài requirements, pip check, test, tạo raw, pipeline, benchmark, nhiệt/quang, burst, nghiên cứu và trợ giúp CLI. Clone tạm ở `/tmp/project-ce-reproduce-0hWsWS/Project_CE`; dữ liệu ở `/tmp/project-ce-reproduce-0hWsWS/run-FnBzqg`, không tạo data/output trong repo. Tất cả khối lệnh thành công.

[CÓ BẰNG CHỨNG] Test trên clone cùng ngày/config **C0**, seed từng fixture: **87 test, 0 skip, 0 failure, 0 error**, unittest **4.047 s**; có g++ nên cả **2 test native** chạy. Nguồn: `b/03-test.log`; khối cài đặt xác nhận pip check đạt, môi trường được lưu riêng trong clone tạm.

[CÓ BẰNG CHỨNG] Các lượt B giữ seed và thiết kế như mục 6.3–6.7. Đối chiếu **37 file** raw/truth/CSV kết quả/config giữa A và clone B cho kết quả giống từng byte; mã nguồn và mọi file không phải Markdown giữ nguyên hash so với A. Nguồn: `b/verification.json`, argv được chụp trong `b/instruction-blocks.json`, log từng khối ở `b/` trong hồ sơ A. Hồ sơ source ban đầu ghi trong `initial-state.json`; không dùng HEAD một mình để đại diện tài liệu chưa commit.

[CÓ BẰNG CHỨNG] Checker tạm `check_docs.py` trong hồ sơ A kiểm đủ năm tài liệu trên repo nguồn và clone đã đồng bộ bản cuối: link/anchor nội bộ, đường dẫn source, tên hàm/class, test và cờ CLI đối chiếu trợ giúp đều đạt. Báo cáo ở `b/document-check-root.json` không có lỗi tham chiếu. Output và hậu tố tên sidecar được phân biệt với đường dẫn source rồi đối chiếu hợp đồng cùng sản phẩm đã sinh; không đòi dữ liệu chạy có sẵn trong checkout.

[CÓ BẰNG CHỨNG] Rà soát chéo bằng source bổ sung cho checker: công thức, ngưỡng và lưới nghiên cứu thuộc Tutorial; lệnh chi tiết thuộc Instruct; số kết quả thuộc mục này. Checker dùng AST Python và kiểm từ vựng cho C++/vị trí nội dung, nên không thay việc đọc ý nghĩa thuật toán. Các khối Bash của Instruct cuối cùng khớp nguyên văn bản đã thực thi; chỉnh sửa diễn giải tài liệu sau chạy không thay source hoặc thiết kế thí nghiệm.

[CẦN XÁC MINH] Build firmware đầy đủ, thu thiết bị và dataset glucose chưa tái chạy hoặc chưa triển khai như phạm vi mục 7; việc chạy trợ giúp CLI không thay cho thu thật.

<a id="gioi-han"></a>

## 7. Giới hạn và công việc tiếp theo

### 7.1. Kết quả đã chứng minh và chưa chứng minh

[CÓ BẰNG CHỨNG] Mã/test/lần chạy xác nhận đường phần mềm hiện có cho mô phỏng, CSV, lọc và quyết định QC trong phạm vi đã nêu. Kết quả giảm sai số là bằng chứng mô phỏng; test giao thức là bằng chứng hợp đồng phần mềm.

[CẦN XÁC MINH] Phần cứng, đường quang và dòng LED vẫn UNVERIFIED; các ngưỡng vẫn PROVISIONAL. Firmware build, upload, ACK, native test, thu thật và phép đo có đối chứng là những lớp bằng chứng khác nhau.

[CẦN XÁC MINH] Không có căn cứ từ hồ sơ này để khẳng định định lượng glucose, độ chính xác thiết bị, tính hợp lệ lâm sàng hoặc hiệu quả trên mọi rung tay/ánh sáng/nhiệt. Các tên scenario chỉ định danh phép chèn mô phỏng.

### 7.2. Phần mềm cần hoàn thiện

- [CẦN XÁC MINH] Tích hợp median5 nếu dùng làm lựa chọn vận hành; kiểm lại hỗ trợ, cờ, đầu ra và hành vi QC rồi đánh giá trên dữ liệu độc lập.
- [CẦN XÁC MINH] Hoàn thiện kiểm QC/capture và provenance cho ngưỡng kênh; bổ sung kiểm tham số và tình huống mất hỗ trợ ở nghiên cứu mở rộng.
- [CẦN XÁC MINH] Tăng độ phủ mô hình, số lần thử và phân tích bất định; dùng tập xác nhận mới sau mọi thay đổi tiêu chí/ngưỡng.
- [CẦN XÁC MINH] Định nghĩa trước tiêu chí nghiệp vụ của hỗ trợ, bám động và loại nhầm; ghi nhận quyết định để tránh lựa chọn hậu nghiệm.

### 7.3. Khi có phần cứng

[CẦN XÁC MINH] Cần xác nhận board/GPIO/nguồn/driver, địa chỉ và độ sẵn sàng cảm biến; đo timing các pha, clock và chuyển đổi ADC thực. Config dòng LED là giá trị kỳ vọng, chưa chứng minh firmware điều khiển được dòng ấy trên mạch.

[CẦN XÁC MINH] Cần đo dark, phổ noise/correlation, tuyến tính/clipping, ảnh hưởng nhiệt/ambient và kiểm các ngày/lần đo độc lập. Giữ raw, wire, manifest và trạng thái STOP theo [quy trình thu thật](Instruct.md#thu-that).

[CẦN XÁC MINH] Để chuyển sang nồng độ, bổ sung mẫu chuẩn, phương pháp tham chiếu, dataset có thiết kế và đánh giá ảnh hưởng tiền xử lý lên bias, độ chụm và dự đoán. EDA mô phỏng hoặc metadata nồng độ chưa đáp ứng phần thực nghiệm của Đề cương.

### 7.4. Tái lập và lưu bằng chứng

[CÓ BẰNG CHỨNG] Hash giúp đối chiếu raw/config/kết quả/mã; HEAD đơn lẻ chưa nhận diện toàn bộ working tree. Các báo cáo nghiên cứu không tự lưu mọi raw/truth/config, còn nhánh ngưỡng kênh có ngoại lệ provenance đã nêu.

[CẦN XÁC MINH] Thư mục tạm có thể được dọn. Muốn dùng kết quả làm bằng chứng bảo vệ lâu dài, cần lưu cả lệnh, seed, raw/truth, sidecar, config, môi trường, source và báo cáo của đúng lượt; không chỉ giữ một con số chép vào tài liệu.

<a id="phan-bien"></a>

## 8. Câu hỏi phản biện xuyên suốt

### 8.1. Vì sao lại dùng nhiều bước thay vì một bộ lọc mạnh?

[CÓ BẰNG CHỨNG] Các bước trả lời những câu hỏi khác nhau: điện áp có nằm trong miền dùng được, có xung thưa, có đủ ngữ cảnh, cụm có ổn định và đầu ra có được phép xuất. Một bộ làm mượt không phục hồi dữ liệu clipping hoặc xác nhận điều kiện thu.

### 8.2. Làm sao biết một thay đổi là tín hiệu thật hay nhiễu?

[CẦN XÁC MINH] Chỉ một chuỗi điện áp có thể không phân biệt được hai nguyên nhân cho cùng dạng thay đổi. Mô phỏng biết nhãn do thiết kế; dữ liệu thật cần giả thuyết đo, telemetry và đối chứng. Cờ QC không phải chẩn đoán nguyên nhân duy nhất.

### 8.3. Ngưỡng dựa vào đâu và vì sao có thể bảo vệ?

[CÓ BẰNG CHỨNG] Source/config xác định chính sách đang áp dụng; test biên kiểm thực thi; sweep đo phản ứng trước lỗi và loại nhầm trong mô hình. Đó là căn cứ cho ngưỡng thử nghiệm có phiên bản, không phải căn cứ gọi nó là giới hạn thiết bị đã hiệu chuẩn.

### 8.4. Vì sao cả vector bị loại khi chỉ một kênh lỗi?

[CÓ BẰNG CHỨNG] Chính sách hiện dùng vector ba kênh của cùng frame. Giữ hai kênh rồi ghép kênh còn lại từ lần khác sẽ đổi ý nghĩa dữ liệu; mô hình hỗ trợ thiếu kênh cần được thiết kế và xác nhận riêng.

### 8.5. Tập sạch có thể rỗng dù chương trình thành công không?

[CÓ BẰNG CHỨNG] Có. Mã thoát phản ánh xử lý/đầu vào ở mức CLI, còn việc được đưa vào phân tích phụ thuộc quyết định QC và hỗ trợ. Cần xem bảng cụm và lý do; không sửa dữ liệu để ép xuất điểm sạch.

### 8.6. CV thấp có đủ chứng minh phép đo đúng không?

[CÓ BẰNG CHỨNG] CV đo phân tán, chưa đo bias so chuẩn. Sai lệch cố định có thể rất ổn định; cần baseline hoặc phép đo tham chiếu tương ứng để đánh giá độ đúng mức.

### 8.7. Vì sao kết quả validation không dùng để chọn lại?

[CÓ BẰNG CHỨNG] Dùng validation để chỉnh ứng viên sẽ đưa nó vào quá trình phát triển. Có thể tiếp tục cải tiến, nhưng phải ghi nhận việc đó và giữ một tập xác nhận mới; không nâng mức bằng chứng bằng cách đổi tên tập dữ liệu.

### 8.8. Kiểm thử đạt đã đủ nghiệm thu bốn yêu cầu chưa?

[CÓ BẰNG CHỨNG] Test đạt xác nhận các hành vi được viết và chạy, còn nghiệm thu cần cả đường CLI tái lập, truy vết và giới hạn đúng phạm vi. [Map.md](Map.md) giữ trạng thái từng yêu cầu; yêu cầu lựa chọn thuật toán còn MỘT PHẦN vì khoảng cách tích hợp median5.

[CẦN XÁC MINH] Quyết định công nhận học phần còn phụ thuộc tiêu chí đã thống nhất với người hướng dẫn. Hồ sơ này cung cấp chứng cứ kiểm tra được và phần còn thiếu; không dùng cách diễn đạt để thay công việc thực nghiệm.
