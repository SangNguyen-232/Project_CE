# Project_CE: từ phép đo NIR đến xử lý tín hiệu và QC

Tài liệu này giải thích nền tảng, hợp đồng dữ liệu, công thức, ngưỡng và các đường xử lý đang được triển khai trong repository.
Các mô tả hành vi phải được đối chiếu với source/config của đúng phiên bản; các điều kiện vật lý chưa có thí nghiệm xác nhận được ghi là giả định hoặc việc cần làm tiếp.
Lệnh cài đặt/chạy nằm trong [USER_MANUAL](USER_MANUAL.md); [kiểm chứng công khai](#kiem-thu) và [ma trận truy vết](#truy-vet) nêu phạm vi bằng chứng. Quay về [PROJECT_OVERVIEW](../PROJECT_OVERVIEW.md) để xem tổng quan.
Ví dụ số dưới đây là **ví dụ tính tay do người viết đặt ra**, không phải số đo hoặc kết quả chạy phần mềm.

Lộ trình đọc: [phạm vi](#pham-vi) → [NIR và cuvette](#nir-va-cuvette) → [yêu cầu](#yeu-cau) → [kiến trúc](#kien-truc) → [dữ liệu](#du-lieu) → [thuật toán](#thuat-toan) → [nghiên cứu](#nghien-cuu) → [kiểm thử](#kiem-thu) → [stage gates](#stage-gates).
Khi đọc source, dùng [bản đồ file](#cau-truc-file); khi giải thích một lần đo bị loại, dùng [bảng ngưỡng QC](#nguong-qc) rồi [quy tắc QC cụm](#qc-cum).

<a id="pham-vi"></a>

## 1. Bài toán và giới hạn của sản phẩm hiện tại

Phạm vi đợt này được xác định từ **bốn yêu cầu người dùng nêu trực tiếp**: tìm hiểu/chốt thuật toán phù hợp; mô phỏng dữ liệu sau thu nhận bằng Python; lọc nhiễu bằng Python; đặt điều kiện giữ/loại dữ liệu.
Source dùng ba kênh NIR 850/940/1050 nm và có metadata mẫu/cuvette/nồng độ. Tài liệu trước đây còn nhắc mục tiêu đo dung dịch glucose và xây dataset/EDA, nhưng repository không có Proposal gốc để xác minh nội dung hoặc phân chia giai đoạn. Phần quang học và cuvette dưới đây là bối cảnh lý thuyết; không dùng nó làm bằng chứng đã đáp ứng một đề cương được xác minh.

Nhánh hiện tại thực hiện **Simulation-First**: tạo quan sát điện áp có kiểm soát, xử lý nhiễu và quyết định chất lượng bằng Python.
Firmware và logger chuẩn bị hợp đồng cho giai đoạn thu thật.
Trong repository và hồ sơ được dẫn chưa có bằng chứng dataset glucose đo thật hoặc EDA trên dataset đó; source hiện không triển khai mô hình dự đoán nồng độ.
Muốn mở rộng sang định lượng glucose phải bổ sung dữ liệu và đánh giá thực nghiệm phù hợp; đổi nhãn một tệp mô phỏng thành dữ liệu thật không cung cấp bằng chứng đó.

Đầu vào của pipeline là các điện áp, telemetry và metadata; đầu ra là điện áp suy ra/đã lọc cùng quyết định frame và cụm.
Cột `concentration` giữ nhãn mẫu và giúp kiểm tra sự nhất quán metadata; nó không làm đáp án cho bộ lọc và không được pipeline dự đoán lại.
Một cụm `ACCEPTED` chỉ đạt chính sách QC đang cấu hình, không tự bảo đảm điện áp đúng tuyệt đối hoặc nồng độ đúng.

Các trạng thái chức năng dùng trong hệ tài liệu:

- **Đã triển khai và đã kiểm chứng:** có mã và kiểm thử thực thi trong phạm vi được ghi rõ; không đồng nghĩa đã validation vật lý.
- **Đã triển khai nhưng chưa kiểm chứng đầy đủ:** có mã, còn thiếu ca thử hoặc bằng chứng cần thiết.
- **Đã mô phỏng/thử nghiệm sơ bộ:** đã chạy, nhưng phạm vi mô hình/dữ liệu còn giới hạn.
- **Đang phát triển:** thành phần chưa hoàn chỉnh.
- **Đề xuất/kế hoạch:** chưa triển khai.
- **Định hướng tích hợp phần cứng:** giai đoạn tiếp theo, chưa được coi là kết quả trên thiết bị.
- **Chưa xác định/không đủ bằng chứng:** chưa có cơ sở để kết luận.

Nhãn nguồn bằng chứng là trục khác: `SIMULATION_ONLY` là dữ liệu tổng hợp; `FIXTURE_TEST` là dữ liệu/cổng/phần cứng giả để kiểm phần mềm; `REAL_UNVALIDATED` chỉ dữ liệu thu thật chưa xác nhận đo lường nếu được cung cấp. Hiện chưa có bằng chứng dataset đo thật đã xác nhận. Một hàm có thể đã kiểm chứng bằng fixture trong khi độ đúng vật lý vẫn chưa đủ bằng chứng.
`PROVISIONAL` là trạng thái ngưỡng thử nghiệm; `UNVERIFIED` và `verified=false` là trạng thái phần cứng trong [cấu hình](../calibration_config.json).

<a id="thuat-ngu"></a>

### 1.1. Từ vựng và lộ trình học cho người mới

Một **tín hiệu** là dãy giá trị thay đổi theo thời gian. Trong dự án, mỗi giá trị là điện áp từ một kênh quang; **nhiễu** là biến động/sai lệch không thuộc đại lượng muốn giữ. Trước khi lọc phải nói rõ cái gì là biến thiên thật, cái gì được giả định là lỗi: làm phẳng mọi thay đổi có thể xóa thông tin cần đo.

| Thuật ngữ | Hiểu trực giác và vai trò trong dự án |
|---|---|
| Kênh λ, nm | Một đường đo ở bước sóng danh định λ; nm là nanomet. Ba kênh 850/940/1050 được giữ riêng |
| mV, ADC, PGA | mV là millivolt; ADC đổi điện áp thành số; PGA cấu hình thang đo một phía, mặc định 2048 mV |
| Pha ON / DARK_PRE / DARK_POST | Bật LED để đọc; tắt LED đọc nền trước/sau. Dark không mặc nhiên bằng 0 |
| Frame / cụm | Frame chứa chín điện áp ba pha, telemetry và metadata; cụm là một đoạn liên tiếp cùng session/boot/sample |
| Raw / tiền xử lý / lọc | Raw là quan sát nguồn bất biến; trừ nền tạo đại lượng dẫn xuất; lọc thời gian kết hợp nhiều frame để giảm biến động |
| Telemetry / metadata | Telemetry là nhiệt/ánh sáng/trạng thái cảm biến; metadata là ID, phiên bản, nhãn mẫu và điều kiện thu |
| Hz / SPS / cadence | Hz là chu kỳ mỗi giây; SPS là phép chuyển đổi mỗi giây; cadence là khoảng frame. ADC 128 SPS không đồng nghĩa frame 128 Hz |
| Gate / QC / mask | Gate kiểm điều kiện; QC kiểm chất lượng; mask ghi điểm được dùng/loại. Mask không sửa số raw |
| Mean / SD / CV | Trung bình; độ lệch chuẩn có đơn vị mV; CV=100×SD/\|mean\| là tỷ lệ phần trăm |
| Median / MAD | Trung vị; trung vị độ lệch tuyệt đối, giúp phát hiện điểm xa số đông mà ít bị spike kéo lệch |
| Seed / truth / hỗ trợ | Seed điều khiển sinh ngẫu nhiên; truth là đáp án tổng hợp tách riêng; hỗ trợ là vị trí có đủ quan sát để tính đầu ra hợp lệ |
| Bias / RMSE | Bias là sai lệch trung bình; RMSE là căn trung bình bình phương sai số so truth, cùng đơn vị mV |
| Verification / Validation | Kiểm triển khai đúng đặc tả / đánh giá giải pháp đáp ứng mục tiêu trong miền dữ liệu đã công bố |

Nên học theo thứ tự: phân biệt raw–I–filtered ở [mục 9](#thuat-toan), đọc hợp đồng ở [mục 6](#du-lieu), theo một frame ở [mục 7](#luong-xu-ly), rồi mới xét [so sánh thuật toán](#nghien-cuu). Chưa cần hiểu firmware để chạy mô phỏng Python.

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

Ở đây $c$ là nồng độ, $l$ là chiều dài đường quang, còn $\varepsilon_\lambda$ là hệ số hấp thụ theo bước sóng; các đơn vị phải tương thích. Trong ví dụ đơn vị thường dùng, $c$ tính bằng mol/L và $l$ bằng cm thì $\varepsilon_\lambda$ có đơn vị L·mol⁻¹·cm⁻¹; $T_\lambda$ và $A_\lambda$ không có đơn vị. Đây là ký hiệu lý thuyết, không gán đơn vị nồng độ cho cột `concentration` của CSV: hợp đồng hiện chỉ lưu một số không âm, chưa quy định đơn vị nồng độ.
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

Bốn yêu cầu cốt lõi được giữ nguyên:

1. **Yêu cầu cốt lõi là phải tìm hiểu và chốt được thuật toán phù hợp**
2. **Sau khi thu được tín hiệu thì sẽ dùng Python để mô phỏng và xử lý tín hiệu. Ví dụ: sau khi đi qua firmware thu => có dữ liệu ban đầu nhiễu, rung tay, mẫu đo yếu, nhiễu sáng nhiệt,...**
3. **Dùng Python để lọc nhiễu**
4. **Set điều kiện: vd: biên độ quá nhỏ thì loại,...**

Ở hiện trạng, yêu cầu 2 được tái hiện bằng dữ liệu tổng hợp theo hợp đồng đầu ra thu nhận; chưa có bằng chứng đã thu mẫu vật lý. Các mô hình rung, ambient và nhiệt ở [mục 8](#mo-phong) là giả định thử có giới hạn, không là đặc tuyến đã đo.

Yêu cầu phi chức năng đi kèm:

- Không sửa raw để khiến một lần đo bất lợi trở thành hợp lệ.
- Không sắp xếp, bù mẫu hoặc nội suy để che lỗi thứ tự và khoảng mất dữ liệu.
- Không cho pipeline nhìn đáp án truth khi quyết định gate, mask hoặc QC.
- Không báo sai số bằng không khi không có điểm đủ hỗ trợ để tính.
- Ghi được cấu hình, nguồn, mã, môi trường và dấu vân tay nội dung cho đường chạy hỗ trợ provenance.
- Không gộp kết quả FIXTURE_TEST/SIMULATION_ONLY thành xác nhận phần cứng hoặc định lượng glucose.

Yêu cầu 1 mới được hỗ trợ bằng lựa chọn baseline có phạm vi: MA3 cho chuỗi gần dừng trong benchmark cơ bản; chưa chốt thuật toán cuối cho tín hiệu thực. Yêu cầu 2–4 có mã và đã kiểm chứng trong mô phỏng/fixture theo [mục 17](#kiem-thu); mô hình, ngưỡng và độ đúng trên thiết bị chưa được validation. Median/EMA/Kalman mới ở nhánh đánh giá, không tự thay cấu hình vận hành.

<a id="truy-vet"></a>

### 3.1. Ma trận truy vết và tiêu chí chấp nhận

Tiêu chí dưới là đặc tả phần mềm hoặc tiêu chí thiết kế nghiên cứu, không là chuẩn đo lường đã xác nhận. Mỗi lần thay cấu hình cần kiểm lại bằng chứng.

| Yêu cầu | Tiêu chí chấp nhận | Giải pháp/thuật toán | Module/mã nguồn | Kiểm thử | Bằng chứng thực thi | Trạng thái | Việc còn thiếu |
|---|---|---|---|---|---|---|---|
| 1 — tìm hiểu và chốt thuật toán | So cùng dữ liệu, mask và hỗ trợ; chọn trên development, đóng băng trước validation; nêu mục tiêu/bias/hỗ trợ/biến dạng | Baseline none/MA3/SG5; mở rộng 14 ứng viên và Pareto | [`compare_study()`](../scripts/compare_filters.py), [`filter_study()`](../nir_pipeline/research.py), [`FILTERS`](../nir_pipeline/filters_ext.py) | `IntegrationTests.test_compare_common_support_and_reduces_stationary_noise`, `test_validation_cannot_reselect_development_candidate`; `ResearchTests` | Benchmark 3+3 seed và nghiên cứu mở rộng chọn median5 theo tiêu chí thử nghiệm, [mục 17](#kiem-thu); test chống chọn lại trên validation | **Đã triển khai nhưng chưa kiểm chứng đầy đủ**; chưa chốt cuối | Chốt mục tiêu/tiêu chí; giữ MA3 hoặc tích hợp ứng viên được chọn; kiểm hồi quy và validation độc lập; chưa có lựa chọn cuối trên thiết bị |
| 2 — Python mô phỏng/xử lý sau thu | Cùng thiết kế/seed tái tạo quan sát; đúng schema v2; truth tách khỏi core; khai báo nguồn | Simulator gốc, mở rộng và burst; parser/runner | [`simulate()`](../nir_pipeline/simulation.py), [`simulate_ext()`](../nir_pipeline/simulation_ext.py), [`read_csv()`](../nir_pipeline/schema.py), [`run()`](../nir_pipeline/runner.py) | `test_simulation_repeatable_and_truth_never_consumed`, `ExtSimTests.test_rows_are_schema_valid_repeatable_and_truth_free`, native contract | Demo seed42/n30: 570 frame, 19 cụm, 0 invalid; [USER_MANUAL](USER_MANUAL.md#du-lieu-mo-phong) | **Đã triển khai và đã kiểm chứng** trong mô phỏng/fixture | Dữ liệu thu thật, phân bố/timing/nhiễu đo được và kiểm tính đại diện |
| 3 — Python lọc nhiễu | Trừ nền đúng; mỗi kênh riêng; không lọc xuyên gap/reject; không bù biên giả; RMSE chấm trên giao hỗ trợ | Trừ dark, Hampel mask, MA/SG; hồi quy hài cho burst riêng | [`physical_gate()`](../nir_pipeline/core.py), [`filter_segments()`](../nir_pipeline/signals.py), [`harmonic_filter()`](../nir_pipeline/mains.py) | `test_temporal_filter_uses_each_channel_and_complete_window`, `test_rejection_and_time_order_source_gaps_split_filters`, `MainsTests` | 87 test đạt; MA stable RMSE development 0.25845 mV so none 0.48033 mV trong thiết kế [mục 17](#kiem-thu) | **Đã triển khai và đã kiểm chứng** trong mô phỏng/fixture | Sai số/biến dạng trên dữ liệu thật; nhiễu ngoài mô hình; hiệu năng thời gian thực chưa đo |
| 4 — điều kiện loại mẫu | Kiểm dưới/bằng/trên các biên đã nêu; không cho smoothing cứu cụm lỗi; lưu lý do và raw; rỗng/lỗi không tạo tập sạch giả | Gate điện áp/telemetry, Hampel, QC cụm G/V/F, quarantine | [`core.py`](../nir_pipeline/core.py), [`schema.py`](../nir_pipeline/schema.py), [`calibration_config.json`](../calibration_config.json), [`qc_registry.json`](../schemas/qc_registry.json) | `GateTests`, `test_rejection_fraction_boundary`, `test_all_rejected_and_empty_output_headers`, `test_invalid_records_count_and_missing_metadata_fail_closed` | 87 test đạt; demo 7/19 cụm ACCEPTED, 184 điểm sạch; bảng biên ở [mục 17](#kiem-thu) | **Đã triển khai và đã kiểm chứng** hành vi; ngưỡng **PROVISIONAL** | Đo noise floor/linearity, khảo sát loại nhầm–bỏ sót và xác nhận ngưỡng độc lập; chưa phủ mọi biên tổ hợp |

Các phép thử chứng minh hành vi tương ứng, không chứng minh bốn yêu cầu đã hoàn tất trong mọi điều kiện. Một tên test chỉ là địa chỉ kiểm chứng; cần đọc log chạy thật và phạm vi đầu vào.

<a id="kien-truc"></a>

## 4. Kiến trúc: quan sát, xử lý và đánh giá

```mermaid
flowchart TD
    S["Python simulator: quan sát tổng hợp"] --> R["Raw CSV frame v2"]
    F["Firmware và logger: hướng thu thật"] --> R
    R --> P["Schema và capture evidence"]
    P --> Q["Quarantine: dòng sai hợp đồng"]
    P --> D["Trừ dark và gate điện áp / telemetry"]
    D --> T["Bù nhiệt khi profile bật và hợp lệ"]
    T --> H["Hampel: mask spike từng kênh"]
    H --> L["Lọc thời gian trên đoạn KEEP liên tục"]
    T --> G["QC trên quan sát chưa làm mượt: G / V"]
    L --> G
    G --> O["Bảng frame, cụm, tập sạch, log loại, manifest"]
    S --> X["Truth riêng: chỉ dùng đánh giá sau xử lý"]
    O --> E["Benchmark / kiểm chứng"]
    X --> E
```

Mũi tên firmware thể hiện giao diện mã nguồn hiện có và hướng tích hợp; không phải bằng chứng đã thu trên thiết bị. Truth không có đường vào gate/mask/lọc. Nhánh burst là pipeline độc lập ở [mục 12](#burst).

Luồng frame mô phỏng: [bộ sinh](../generate_fake_data.py) ghi CSV v2 trực tiếp; luồng frame thu thật: firmware MEAS → [logger](../serial_logger.py) → CSV v2.
Hai nguồn CSV cùng đi qua [CLI xử lý](../signal_processing.py) → [runner](../nir_pipeline/runner.py) → parser/capture verification → core/signals → bảng kết quả.
Luồng đánh giá dùng simulator và truth riêng để chấm phương án sau khi xử lý.
Hai benchmark xử lý trong bộ nhớ; chúng không thay việc kiểm CSV/capture của runner.

Luồng burst thu thật: firmware BURST → [thu burst](../scripts/capture_mains.py) → CSV burst → [CLI burst](../scripts/process_mains.py).
Luồng burst mô phỏng do chính CLI burst tạo quan sát; cả hai cùng dùng [mains](../nir_pipeline/mains.py) để tạo kết quả từng burst/chẩn đoán pha.
Frame và burst là hai hợp đồng riêng, có clock và telemetry khác nhau.
Luồng characterization là CSV có kiểm soát → [CLI characterization](../scripts/characterize_signal.py) → [models](../nir_pipeline/models.py) → config mới và fit report.

Ở mức source, lớp Sensors điều khiển GPIO LED, đọc ADS1115/TMP117/TSL2591 qua I2C và xuất dữ liệu qua controller/Serial. TMP117 cung cấp nhiệt độ, TSL2591 cung cấp telemetry ánh sáng môi trường.
Chuỗi LED/driver → mẫu/cuvette → OPT101 → ADS1115 → ESP32 → Serial → máy tính là kiến trúc phần cứng dự kiến trong tài liệu; source firmware không xác minh mạch analog OPT101, đường quang hoặc sơ đồ đấu nối thực tế. Cần đối chiếu thiết kế mạch và nghiệm thu phần cứng trước khi khẳng định chuỗi đó đã được tích hợp.

Pipeline frame hiện là **xử lý batch sau khi có CSV**.
Hampel và các bộ lọc cửa sổ dùng điểm phía sau; QC còn cần thống kê cả cụm.
Logger thu liên tục không có nghĩa bộ lọc đã streaming trên bo hoặc trả quyết định tức thời.
Các bước triển khai nằm tại [USER_MANUAL — pipeline](USER_MANUAL.md#pipeline) và [thu thật](USER_MANUAL.md#thu-that).

<a id="cau-truc-file"></a>

## 5. Bản đồ source và quan hệ phụ thuộc

Mỗi nhóm dưới nối vai trò → đầu vào → xử lý/hàm → đầu ra → kiểm chứng.
Tên test chỉ mô tả hành vi được kiểm, không thay cho kết quả chạy mới.
Hướng dẫn vận hành và giải thích lỗi tập trung tại [USER_MANUAL](USER_MANUAL.md).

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
Các JSON này mô tả hợp đồng/tham số/cờ; chúng không tự thực thi thuật toán. Parser CSV dùng các hằng và phép kiểm viết trong `schema.py`, không tự nạp `raw_v2.schema.json` để xác nhận từng row. `load_config()` có đọc version registry, còn core tạo cờ theo source; vì vậy các bản mô tả JSON và các hằng triển khai vẫn phải được giữ đồng bộ.
Khi đổi cột/cờ/config trong tương lai phải đối chiếu cả firmware, logger, test và tài liệu.

### 5.3. Xử lý và điều phối

[`nir_pipeline/core.py`](../nir_pipeline/core.py) chứa `physical_gate()`, `detect_group()`, `summarize_group()`, `process_records()`.
Nó nhận record/config/invalid, tính tín hiệu, đánh cờ và trả bảng frame/cụm; không nhận truth. `process_records()` giả định record đã có kiểu/trường cần thiết; nó không thay `read_csv()`/`RecordValidator` khi caller đưa trực tiếp dict vào API.
Khi gọi API trực tiếp, caller còn phải kiểm cấu hình và tính hữu hạn của dữ liệu; core và các helper số trong `signals.py`/`filters_ext.py` không tự chạy toàn bộ parser hoặc validator. Chẳng hạn `filter_series(..., "none")` giữ nguyên cả NaN nếu caller đưa NaN vào; đó không phải cơ chế quarantine. Các CLI vận hành, characterization và nghiên cứu dùng core để chung logic xử lý.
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
Không có sidecar thì hàm trả rỗng; chế độ real không tự chứng nhận đã có hồ sơ thu. Việc kiểm hiện bao gồm prefix raw, hash/path/count của sidecar invalid và trạng thái COMPLETE/STOP; nó không tự đối chiếu nội dung wire log với `wire_sha256` dù logger có ghi hash đó trong manifest.
Kiểm các tình huống capture trong [`tests/test_logger.py`](../tests/test_logger.py).

[`nir_pipeline/output_schema.py`](../nir_pipeline/output_schema.py) giữ `FRAME`, `GROUP`, `COLUMNS` và `table_columns()`.
Nó nhận tên bảng/các row, giữ header chuẩn kể cả bảng rỗng rồi nối trường phát sinh.
Runner phụ thuộc module để công cụ đọc sau đó không phải đoán cấu trúc theo dữ liệu còn lại.
Kiểm header rỗng bằng `IntegrationTests.test_all_rejected_and_empty_output_headers` trong [`tests/test_pipeline.py`](../tests/test_pipeline.py).

[`nir_pipeline/provenance.py`](../nir_pipeline/provenance.py) cung cấp `sha256()`, `write_csv()`, `write_json()`, `environment()`, `code_identity()`, `utc_now()`.
Đầu vào là nội dung/đường tệp; đầu ra là tệp, hash và metadata môi trường/mã/giờ.
CLI/logger/runner dùng nó để truy vết; phụ thuộc thư viện chuẩn và Git đọc nhận diện commit khi có.
`write_csv()` dùng header được truyền vào, hoặc lấy key của row đầu tiên khi caller không chỉ định; bảng rỗng mặc định chỉ có header `status`. Các key ngoài header bị bỏ bởi `extrasaction="ignore"`, nên caller phải chủ động giữ đủ cột khi các row khác cấu trúc. Runner làm việc đó bằng `table_columns()`; không giả định mọi CLI khác cũng dùng cùng cơ chế.
`write_csv()` mã hóa giá trị list/dict bằng JSON trong từng ô; scalar/tuple đi qua CSV writer theo biểu diễn của Python. `write_json()` đặt `allow_nan=False`, nên từ chối NaN/Infinity khi ghi JSON. Bộ ghi CSV chung không tự chặn mọi scalar NaN; việc giữ giá trị thiếu hợp lệ còn phụ thuộc parser và thuật toán gọi nó.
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
`ablation()` so các stage tiền xử lý được bổ sung theo thứ tự; đây chưa phải thí nghiệm bỏ riêng từng thành phần khỏi cùng một pipeline đầy đủ. `estimate_channel_thresholds()` đề xuất tham số từ một nhóm.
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
Các caveat của CLI ở [nghiên cứu](#nghien-cuu); lệnh cụ thể ở [USER_MANUAL](USER_MANUAL.md#nghien-cuu).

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
Các hàm `beginFrame()`/`pollFrame()` thu từng bước; `beginBurst()`/`startBurstConversion()`/`pollBurstConversion()`/`endBurst()` phục vụ burst. `Sensors::pollFrame()` thu kênh theo thứ tự 940 → 850 → 1050, mỗi kênh DARK_PRE → ON → DARK_POST, rồi xuất đúng thứ tự cột CSV 850/940/1050. Ba kênh cùng frame không phải ba lần chuyển đổi ADC đồng thời; sai khác thời gian giữa kênh/pha chưa được ghi riêng trong frame CSV hoặc mô phỏng đầy đủ.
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
Với frame v2, `session_id`, `batch_id`, `sample_id`, `cuvette_id`, `boot_id` phải có độ dài 1–96, chỉ chữ/số ASCII và `_.-`; dấu colon không thuộc các ID này vì được dùng phân tách group ID. Parser frame không áp cùng regex cho `config_version` hoặc `fw_version`; giao thức thu thật có kiểm token riêng khi nhận settings.
Sample ID không được dùng lại với metadata thu khác trong cùng luồng kiểm tra. `repetition_id` chỉ phải là số nguyên ≥1; validator hiện không bắt nó liên tiếp hoặc không trùng. Kiểm thứ tự chuỗi dựa trên `run_order` và `dev_ts_ms`.
Các trường trạng thái cảm biến được parser giữ dưới dạng chuỗi không rỗng; parser không đối chiếu một enum trạng thái và không xác minh tính nhất quán giữa sentinel với status. Sau đó gate đòi cả TMP/TSL status bằng `OK`, kiểm tuổi nhiệt/lux và các điều kiện tín hiệu.

### 6.2. Clock nào dùng cho việc gì?

`dev_ts_ms` dùng phân đoạn và tính dốc frame; `run_order` dùng kiểm thứ tự/mất mẫu. Trong firmware hiện tại, `Controller::tick()` gán `frameTime_` khi bắt đầu frame và `frame()` xuất giá trị này thành `dev_ts_ms`; nó không phải timestamp riêng của từng chuyển đổi trong chín pha.
`boot_id` phân biệt clock reset khi bo khởi động, không reset mỗi START/STOP.
Timestamp ISO của firmware là placeholder `1970-01-...` dựng từ elapsed boot time với ngày lặp modulo 28, không phải ánh xạ UTC đơn điệu vô hạn và không chứng minh có RTC. Parser chỉ kiểm timestamp đó đọc được theo ISO; kiểm thứ tự frame dùng clock số `dev_ts_ms`, không dùng placeholder này.
Host UTC là thời điểm máy tính nhận dòng theo đồng hồ hệ điều hành, không bảo đảm đồng bộ với thời điểm ADC đo.
Không sắp xếp lại quan sát bằng host time để sửa một clock thiết bị không hợp lệ.

Burst có chín cột: `session_id`, `boot_id`, `sample_id`, `channel`, `phase`, `dev_ts_us`, `value_mv`, `pga_mv`, `config_version`.
`phase` thuộc DARK_PRE/ON/DARK_POST; `dev_ts_us` là clock phần mềm tính bằng µs. Trong firmware, `BurstController::tick(nowUs)` ghi `nowUs` của lượt tick mà `pollBurstConversion()` báo có kết quả, không đo trực tiếp thời điểm lấy mẫu analog bên trong ADC. Vì vậy timestamp này hỗ trợ kiểm nhịp đọc của phần mềm, chưa tự xác nhận thời điểm lấy mẫu vật lý hoặc độ trễ I2C.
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
Thực hành theo [USER_MANUAL — pipeline](USER_MANUAL.md#pipeline), sau đó đọc [output](#output) để phân biệt chạy thành công và đo đạt.

<a id="mo-phong"></a>

## 8. Mô phỏng quan sát mà không lộ truth

### 8.1. Bộ sinh gốc

`simulate()` trong [`simulation.py`](../nir_pipeline/simulation.py) tạo một cụm cho mỗi scenario.
Mức danh định ba kênh là 300/310/320 mV. Mỗi scenario mặc định nhận một hệ số Uniform trong [0.65,1.1) chung cho ba kênh; tiếp theo nhân hệ số refill `1+N(0,0.0005)` cố định trong cụm. SD 0.0005 là tỷ phần, không phải mV.
`fixed_optics` giữ cùng mức danh định giữa các cụm, không xóa nhiễu/refill.
Truth phân biệt mức nominal trước refill và mức true sau refill; đáp án không nằm trong record quan sát.

Với mức thật của kênh $L_c$, nhiễu cường độ được tạo theo:

$$\sigma_c=\sqrt{\sigma_{0,c}^2+(\rho_c L_c)^2},\qquad n_{c,i}=k\sigma_c\left(\sqrt r\,z_i+\sqrt{1-r}\,z_{c,i}\right).$$

$z_i,z_{c,i}$ là Gaussian chuẩn độc lập; $k$ là noise scale, $r$ là hệ số trộn tương quan giữa kênh. $L_c$, $\sigma_c$, $\sigma_{0,c}$ và $n_{c,i}$ có đơn vị mV; $\rho_c$, $k$, $r$ và các biến $z$ không có đơn vị. Chỉ số $i$ là frame, $c$ là kênh; hệ số $\rho_c$ ở đây khác ký hiệu $c$ chỉ nồng độ trong mục Beer–Lambert.
`noise_rho` là hệ số nhiễu phụ thuộc mức tín hiệu, khác `correlation` giữa kênh và khác tương quan thời gian.
Mặc định $\sigma_0=0.5$ mV, $\rho=0$, $k=1$, $r=0.3$; đây là giả định mô phỏng.
Đổi noise scale không đổi mọi nguồn nhiễu khác như jitter dark, telemetry, lượng tử hóa hoặc biên độ lỗi.

Dark có jitter riêng; source đặt `ON = intensity + (PRE + POST)/2`, rồi các pha được giới hạn/lượng tử hóa theo bước `PGA/32768`.
Với PGA mặc định, bước lượng tử là 0.0625 mV; bước lượng tử không đồng nghĩa RMS nhiễu toàn hệ thống.
Không coi mô hình clip/round này là mô tả đầy đủ đáp ứng analog/ADC thật.

Do cách dựng ON, trước clipping/lượng tử hóa, phép trừ trung bình dark thu lại đúng `intensity` theo cấu trúc mô hình, kể cả khi chèn lệch vào POST.
Nhánh gốc kiểm được gate dark drift và các hành vi phần mềm, nhưng chưa chứng minh trung bình hai lần dark ước lượng đúng nền ON trên thiết bị.
Kết quả từ nhánh này cần được đọc dưới giả định nền thuận lợi đã nêu, thay vì coi hiệu quả trừ nền là một xác nhận vật lý độc lập.

Danh sách scenario gốc gồm `stable`, `spike_one`, `spike_three`, `common_mode`, `ratio_change`, `step_motion`, `led_drift`, `ambient_constant`, `dark_drift`, `weak`, `saturation`, `temp_trend`, `ambient_light`, `temperature_high`, `sensor_stale`, `bubble_step`, `bubble_transient`, `dirty_cuvette`, `temperature_shift`.
Các phép chèn gốc dưới đây dùng chỉ số rep bắt đầu từ 0, `mid=n//2`; các thay đổi điện áp diễn ra trước clip/round. Đây là định nghĩa simulator, chưa phải đại lượng đo trên thiết bị:

| Scenario | Phép chèn trong source |
|---|---|
| `stable` | Giữ mức true của cụm, thêm nhiễu theo công thức trên |
| `spike_one`, `spike_three` | Tại rep=mid, cộng 30 mV vào intensity của 940 hoặc cả ba kênh |
| `common_mode`, `ratio_change` | Tại rep=mid, nhân intensity hiện có với 1.1 ở cả ba kênh hoặc riêng 850 |
| `step_motion`, `bubble_step` | Từ rep≥mid, nhân intensity với 0.90 |
| `bubble_transient` | Rep từ mid−1 tới mid+2 trong miền cụm nhân intensity với 0.75 |
| `dirty_cuvette` | Mọi frame nhân intensity với 0.85 |
| `led_drift` | Nhân intensity với `1−0.08×rep/(n−1)` |
| `ambient_constant`, `dark_drift` | Cộng 8 mV vào PRE và POST, hoặc cộng 5 mV vào POST; ON vẫn được dựng từ trung bình hai dark sau chèn |
| `weak` | Đặt intensity=1 mV ở mọi kênh |
| `saturation` | Đặt ON của 850=2000 mV |
| `temp_trend`, `temperature_shift` | Đặt nhiệt `25+0.08×(rep−(n−1)/2)×cadence_ms/1000` °C hoặc 25.6 °C; intensity nhận mô hình `group_level×(1+alpha×(T−25))+noise` |
| `ambient_light` | Đặt CH0=200 counts và lux=1; không tự chèn một đáp ứng quang mới vào intensity |
| `temperature_high`, `sensor_stale` | Đặt telemetry T=28 °C hoặc age=2000 ms; các scenario này không dùng mô hình nhân nhiệt của temp_trend |

Các tên mô tả cách dựng disturbance, chưa xác nhận duy nhất nguyên nhân vật lý. Một số phép nhân áp vào intensity đã có nhiễu nên cũng nhân thành phần nhiễu tại frame đó.
Truth có nhãn lỗi frame, bất ổn cụm và yêu cầu baseline; chèn sai lệch không luôn đồng nghĩa phải loại từng frame. Nhãn này phục vụ mục tiêu kiểm thử, không phải phép nhận dạng nguyên nhân của pipeline.
Thay danh sách/thứ tự scenario hoặc độ dài cụm có thể đổi chuỗi số ngẫu nhiên dù giữ seed; khi tái lập phải giữ cả thiết kế.

### 8.2. Fixture nhiệt và sidecar

`simulate_temperature_calibration()` trong [`simulation.py`](../nir_pipeline/simulation.py) dùng năm nhóm ổn định ở 24.2/24.6/25/25.4/25.8 °C.
Hệ số nhiệt giả định lần lượt 0.003/0.004/0.005 mỗi °C; fixture ghi đè ON bằng trung bình dark cộng mức theo nhiệt và Gaussian SD 0.1 mV để thử fit/phép nghịch đảo. ON ghi đè không được lượng tử hóa lại trong nhánh này, nên fixture không mô phỏng đầy đủ ADC.
Fixture gán lại `run_order` và `dev_ts_ms` liên tục giữa các nhóm, còn `timestamp`/`host_received_at_utc` giữ giá trị từ các lần gọi simulator riêng nên có thể lặp giữa nhóm; parser chỉ dùng clock số để kiểm thứ tự.
Đây là mô hình **trôi mức tín hiệu theo nhiệt**, chưa phải mô hình nhiễu nhiệt Johnson hoặc shot noise, cũng chưa sử dụng hệ số nhiệt được đo trên thiết bị.
Nhánh này không áp các lựa chọn scenario/noise scale/correlation của chế độ sinh thông thường, dù simulation manifest vẫn ghi đối số CLI.
Đọc trường `temperature_calibration` và thiết kế fixture; không mô tả đối số bị bỏ qua như một phép stress đã áp dụng.

[`generate_fake_data.py`](../generate_fake_data.py) ghi raw, `.truth.csv`, `.simulation.json` riêng và chặn ghi đè các đường đã tồn tại.
Simulation manifest có seed/giả định/hash/môi trường; cần giữ cùng code và config để tái lập.
Thao tác sinh/đọc/chạy được hướng dẫn tại [USER_MANUAL — dữ liệu mô phỏng](USER_MANUAL.md#du-lieu-mo-phong).

### 8.3. Bộ sinh mở rộng

`unit_series()` và `simulate_ext()` trong [`simulation_ext.py`](../nir_pipeline/simulation_ext.py) bổ sung white, AR1, pink, Student-t.
AR1 có tham số tương quan thời gian; pink được chuẩn hóa trên chính chuỗi hữu hạn; Student-t tạo đuôi nặng.
Trong `unit_series()`, AR1 dùng truy hồi $x_i=\phi x_{i-1}+e_i$ khởi tạo 0, bỏ 50 điểm đầu rồi nhân $\sqrt{1-\phi^2}$ theo phương sai dừng lý thuyết. Đây không phải chuẩn hóa phương sai của chính mẫu hữu hạn; với |phi| rất gần 1, bỏ 50 điểm chưa bảo đảm đã gần phân bố dừng. Pink lấy FFT chuỗi dài gấp đôi, chia biên độ theo căn tần số, IFFT rồi lấy/chuẩn hóa đoạn đầu; không coi một chuỗi hữu hạn là phổ thiết bị đã xác nhận. Student-t dùng bậc tự do 3 và chia $\sqrt3$ để có phương sai đơn vị về lý thuyết.
Các fault gồm stable, spike, step, drift, random walk, tremor sine/burst, ambient flicker, lid open, dark offset, weak1050, temp ramp và combined.
Biên độ/đơn vị mặc định nằm trong `FAULTS`; các cơ chế cụ thể là:

- `spike`: cộng M mV vào kênh 940 tại frame giữa; mặc định 30 mV.
- `step`/`drift`: giảm tỷ phần từ giữa cụm/tuyến tính toàn cụm, mặc định 0.10/0.08. `random_walk` cộng dồn bước Gaussian SD tỷ phần M, mặc định 0.004 mỗi frame.
- `tremor_sine`: hệ số nhân chung `1+M sin(2π×0.37×t+pha ngẫu nhiên)`, mặc định M=0.05. `tremor_burst` chọn độ dài đợt 3–5 frame (đợt cuối có thể bị cắt ngắn ở biên cụm), hệ số nhân chung mỗi frame chọn đều trong [1−M,1+M], mặc định M=0.05.
- `ambient_flicker`: xác suất bật 1/3 mỗi frame, các pha nhận thêm mức Uniform(0,M) riêng; mặc định M=4 mV. `lid_open` cộng M=40 mV vào cả ba pha trong phần ba giữa cụm; `dark_offset` cộng M=8 mV vào cả ba pha toàn cụm.
- `weak_1050`: đặt mức kênh 1050=M, mặc định 4 mV. Sigma nhiễu được tính từ base_levels 300/310/320 trước thay đổi này, chưa phải mô hình nhiễu quang phụ thuộc mức thấp đã hiệu chuẩn.
- `temp_ramp`: thêm dốc nhiệt M °C/s quanh giữa cụm, mặc định 0.08, và bật hệ số nhiệt fixture.
- `combined`: phối hợp random walk 0.003, tremor burst 0.03, spike 20 mV, temp ramp 0.03 °C/s, flicker 2 mV, cùng nhân thang M mặc định 1.

Ánh xạ telemetry là CH0=`12+round(8×ambient_max)`, CH1=`4+round(3×ambient_max)`, lux=`0.0025+0.02×ambient_max`, trong đó ambient_max lấy lớn nhất giữa ba pha tại frame. Đây là ánh xạ giả định, không phải đặc tuyến TSL đã đo. Burst/rung/flicker tổng hợp không chứng minh nguyên nhân thực ngoài thiết bị.

Khác nhánh gốc, nhánh mở rộng dựng nền ON/PRE/POST riêng: PRE và POST nhận jitter riêng, còn `ambient_flicker` có mức ambient riêng từng pha.
Sau trừ nền còn có dư $a_{on}-(a_{pre}+a_{post})/2$ và sai số các lần dark; mô hình không ép triệt tiêu nền như nhánh gốc.
Cả hai nhánh vẫn chưa gắn động học nền với timestamp thực tế của từng pha.
Để kiểm tính đại diện cần thêm nền tương quan theo thời gian, flicker ngẫu pha, drift phi tuyến, khoảng cách pha bất đối xứng và thời gian chờ LED/ADC, rồi xác nhận tham số bằng thu thật.

`real_change=False` coi step/drift/random walk là disturbance của mức sạch cố định.
`real_change=True` đưa chúng vào truth, biến bài toán thành bám tín hiệu thật thay vì làm phẳng nó.
Cùng một đường cong có thể có hai ý nghĩa; thực nghiệm cần thiết kế/đối chứng để biết ý nghĩa đúng.
Rung sin hiện dùng 0.37 Hz tại nhịp frame khoảng 2 Hz; đó là phép chèn dao động thấp tần, chưa xác nhận phổ rung tay thật.
Các mức rung và flicker tổng hợp chưa đại diện một phổ nhiễu thiết bị đã đo.
Timestamp trong raw mô phỏng là thời gian tổng hợp, không phải thời điểm đã thực hiện phép đo vật lý.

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
Nếu nền tuyến tính theo thời gian, trung bình hai dark ước lượng đúng nền ON khi ON ở **trung điểm thời gian** của hai phép đo dark; chỉ nằm đâu đó giữa hai thời điểm chưa đủ. Nếu thời gian bất đối xứng, nội suy tuyến tính cần trọng số theo thời gian, nhưng source hiện dùng trung bình không trọng số.
Frame CSV chưa có timestamp từng pha để tự chứng minh tính đối xứng đó trên bo.

Nếu nhiễu ba pha độc lập thì:

$$\operatorname{Var}(I_{raw})=\sigma_{on}^2+\frac{\sigma_{pre}^2+\sigma_{post}^2}{4}.$$

Vì vậy trừ nền không mặc nhiên giảm phương sai ngẫu nhiên; công dụng chính là giảm sai lệch nền cộng.
Nếu các pha tương quan thì phải tính cả hiệp phương sai, không áp máy móc công thức độc lập.
Sàn nhiễu dùng cho Hampel cần phù hợp đại lượng sau trừ nền.
Nhà sản xuất cảm biến cũng phân biệt giảm offset với loại shot noise khi giải thích dark subtraction; đây là nguyên lý tham khảo, chưa phải validation cho bo NIR của dự án. [Hamamatsu — Image sensors product selection](https://hub.hamamatsu.com/us/en/technical-notes/image-sensors/image-sensors-product-selection.html).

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

Với mặc định W=5, điểm đủ cửa sổ 5 có `FULL_CONTEXT`; khi đổi W, trạng thái này theo W đã cấu hình.
Biên có thể xét bằng cửa sổ đối xứng nhỏ hơn; điểm đầu/cuối đoạn dài ít nhất 3 dùng median/MAD của toàn đoạn. Đoạn chỉ dài 1–2 không có kiểm spike hữu ích bằng nhánh fallback này.
Các điểm không đủ W vẫn là `INSUFFICIENT_CONTEXT`; một kết quả không bị mask ở đó chưa có nghĩa đã được kiểm bằng đầy đủ cửa sổ.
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
Mã dùng SciPy để tính rồi bỏ các biên chịu ảnh hưởng nội suy/ngoại suy, chỉ xuất cửa sổ đủ dữ liệu. `polyorder < window_length` và cách tính biên `mode="interp"` được mô tả trong [SciPy 1.11.4 — savgol_filter](https://docs.scipy.org/doc/scipy-1.11.4/reference/generated/scipy.signal.savgol_filter.html).
`none` giữ giá trị tại frame hợp lệ, nghĩa là không làm mượt sau trừ nền/gate/Hampel; nó không phải ON thô.

MA có gain DC bằng một, nhưng có thể làm mờ bước thay đổi hoặc giảm biên độ biến thiên nhanh.
Trong giả thiết nhiễu độc lập cùng phương sai, trung bình ba điểm làm phương sai nhiễu bằng một phần ba; có tương quan thì lợi ích khác.
Độ mượt không tự chứng minh gần truth hơn; phải báo cả sai số và hỗ trợ.

Cửa sổ đối xứng hiện được xử lý offline. Riêng MA3 cần một frame tương lai, tương đương 0.5 s tại nhịp danh định; Hampel W=5 cần hai frame tương lai để có ngữ cảnh đầy đủ.
Quyết định QC còn phải chờ cả cụm, mask Hampel có thể ảnh hưởng cửa sổ MA lân cận, và fallback tại đầu/cuối đoạn còn dùng median/MAD của toàn đoạn khi dài ít nhất 3.
Các con số trên mô tả nhu cầu nhìn trước của từng bước, chưa phải độ trễ tổng của pipeline hoặc benchmark thời gian thực.

`robust_slope()` ở [`signals.py`](../nir_pipeline/signals.py) dùng Theil–Sen: median các độ dốc cặp quan sát theo thời gian giây. Đây là định nghĩa của hàm được gọi, [SciPy 1.11.4 — theilslopes](https://docs.scipy.org/doc/scipy-1.11.4/reference/generated/scipy.stats.theilslopes.html).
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
Các ca phần mềm tương ứng được nối với mã và test tại [ma trận truy vết](#truy-vet); phạm vi thực thi và những biên còn thiếu ở [mục kiểm chứng](#kiem-thu).

<a id="nhiet-do"></a>

## 10. Nhiệt độ: gate và bù có điều kiện

Gate nhiệt/age/slope từ chối điều kiện ngoài phạm vi, không tự hiệu chỉnh ảnh hưởng nhiệt của LED, đầu thu và mẫu.
`characterize()` trong [`models.py`](../nir_pipeline/models.py) có mode nhiệt cho setup quang/nồng độ cố định.
Nó yêu cầu dữ liệu chưa bù, mọi nhóm ACCEPTED, ít nhất ba nhóm có nhiệt độ trung bình trên KEEP phân biệt sau khi làm tròn 3 chữ số thập phân, khoảng trải ≥0.5 °C và min(T)<Tref<max(T).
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
CLI characterization kiểm CSV invalid và gọi core để yêu cầu nhóm ACCEPTED, nhưng **không gọi `capture_evidence()`**: nó chưa tự đưa lỗi logger quarantine, trạng thái STOP hoặc hash sidecar thu nhận vào quyết định fit. Người thực hiện phải kiểm hồ sơ thu và QC độc lập trước khi dùng raw thật.
Fit trúng fixture chưa thay kiểm tra thực nghiệm độc lập; thực hành tại [USER_MANUAL — nhiệt độ](USER_MANUAL.md#nhiet-do).

<a id="doi-chung-quang"></a>

## 11. Baseline quang: phát hiện sai lệch ổn định

Một sai lệch cố định như cuvette bẩn có thể không làm CV/trend tăng.
Khi baseline tắt, hệ thống chỉ cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED`, không tự loại mọi sai lệch đó.
Mode optical-reference của `characterize()` trong [`models.py`](../nir_pipeline/models.py) yêu cầu đúng một nhóm ACCEPTED và metadata nhất quán. Người vận hành còn phải xác nhận đó là tham chiếu sạch, cùng điều kiện mẫu/quang; mã không tự chứng minh độ sạch vật lý từ một nhóm điện áp ổn định.
Baseline mỗi kênh là median `I_input` trên KEEP.

Khi bật, `summarize_group()` ở [`core.py`](../nir_pipeline/core.py) kiểm trên V:

$$d_\lambda=\left|\frac{\operatorname{median}_{i\in V}(I_{\lambda,input,i})}{baseline_\lambda}-1\right|.$$

Với cấu hình mặc định, nếu d>0.02 và không `np.isclose(d,0.02,rtol=1e-12,atol=1e-12)` thì gán `OPTICAL_BASELINE_DEVIATION:λ`; dung sai bảo vệ biên khỏi sai số dấu phẩy động. Khi đổi config, giá trị so sánh là `max_deviation_fraction` đã cấu hình.
Tham chiếu phải cùng mẫu/nồng độ/cuvette/LED/hình học phù hợp; không dùng baseline một nồng độ để loại đáp ứng thật của nồng độ khác.
Cờ lệch baseline không tự phân biệt vết bẩn, nguồn LED đổi và thay hình học.

Nếu fit cả nhiệt lẫn quang, fit nhiệt trước để baseline và số đo được so trong cùng không gian cường độ.
Mã từ chối fit nhiệt khi baseline đã bật nhằm tránh trộn hai không gian.
Profile TRIAL chỉ phục vụ simulation; quy trình tại [USER_MANUAL — đối chứng quang](USER_MANUAL.md#doi-chung-quang).

<a id="burst"></a>

## 12. Nhánh burst cho các thành phần 50/100/150 Hz

Frame mặc định cách 500 ms tương ứng 2 Hz, Nyquist 1 Hz; không đủ xác định riêng các hài điện lưới cao hơn.
Trong lấy mẫu lý tưởng đúng nhịp, một số hài có thể alias về DC; lệch tần số/jitter cho biểu hiện khác.
Không chẩn đoán nguyên nhân 50 Hz chỉ từ dao động chậm của frame.

Firmware burst cấu hình ADS1115 ở 860 SPS, nhưng yêu cầu đọc mỗi 2000–3000 µs chỉ tương ứng danh định khoảng 333–500 quan sát/s.
Đó là tốc độ đọc trả dữ liệu, không phải cam kết 860 điểm CSV mỗi giây hoặc thời điểm lấy mẫu analog chính xác.
`harmonic_filter()` trong [`mains.py`](../nir_pipeline/mains.py) kiểm timestamp tăng, đủ mẫu/chu kỳ, jitter/gap và điều kiện bảo thủ:

$$\frac1{\max(\Delta t)}>2\times150\ \mathrm{Hz}.$$

Hàm yêu cầu ít nhất 12 mẫu hữu hạn, timestamp tăng nghiêm ngặt và mảng giá trị cùng kích thước. Mặc định khoảng thời gian burst phải trải ít nhất 10 chu kỳ fundamental; max(|Δt/median(Δt)−1|) không vượt 0.2. Không resample để che khoảng mất mẫu.
Model là DC + xu thế tuyến tính + các sin/cos theo frequency cấu hình:

$$y(t)=a_0+a_1\frac{t-\bar t}{\Delta T}+\sum_{m=1}^3\left[u_m\sin(2\pi mf_0t)+v_m\cos(2\pi mf_0t)\right],\quad f_0=50\ \mathrm{Hz}.$$

Trong biểu thức trên, $t$ là thời gian giây tính từ mẫu đầu burst, $\bar t$ là trung bình các thời điểm đó và $\Delta T$ là khoảng từ mẫu đầu tới mẫu cuối. $a_0$, $a_1$, $u_m$, $v_m$ có đơn vị mV vì trục xu thế được chuẩn hóa bằng $\Delta T$; $f_0$ tính bằng Hz. Code trừ timestamp đầu trước khi dựng sin/cos để tránh dùng clock tuyệt đối lớn. Đây là mô hình thành phần theo timestamp được cung cấp; chưa chứng minh tín hiệu vật lý thực sự là các hài ấy.

Mã fit least squares, yêu cầu ma trận đủ hạng và tỷ số singular value lớn nhất/nhỏ nhất không quá 1e6; sau đó hợp mask Hampel residual cục bộ với kiểm median/MAD toàn residual, kiểm tỷ lệ spike không vượt `group_qc.max_reject_fraction` rồi refit một lần. Noise floor của nhánh burst là **giá trị nhỏ nhất trong ba cấu hình kênh**, không phải floor riêng của kênh burst.
Chỉ trừ thành phần tuần hoàn, giữ DC và xu thế; điểm spike vẫn bị loại, không sửa raw.
Periodic relative RMS>0.02 tạo `LIGHT_NOISE`; bản thân cờ này chưa buộc REMEASURE nếu thành phần đã được xử lý và phần còn lại đạt.
Trend quá ngưỡng hoặc residual RMS lớn hơn max(|baseline|×0.02,noise floor) tạo REMEASURE.
Mẫu âm/bão hòa bị từ chối trước, vì lọc không khôi phục clipping.

`summarize_phase_triplets()` ở [`mains.py`](../nir_pipeline/mains.py) để I_before/I_after trống khi thiếu một trong DARK_PRE/ON/DARK_POST. Khi đủ ba pha, nó tính hiệu ON trừ trung bình dark từ mean_before/mean_after và kiểm thứ tự `pre.end<on.start`, `on.end<post.start`; thứ tự sai vẫn có giá trị chẩn đoán nhưng gán `PHASE_ORDER_INVALID` và yêu cầu đo lại.
Nó kiểm I_after dưới ngưỡng yếu, chênh dark, dark cao và quyết định REMEASURE của từng pha. Nhánh này không kiểm dark thấp bất thường giống gate frame và không có TMP/TSL, nên chỉ tạo chẩn đoán ADC.
`ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC` không đồng nghĩa đạt QC frame.
Nhiễu lệch khỏi các hài cấu hình, chống alias analog và đáp ứng thực ADC vẫn cần nghiên cứu/đo thật.
Nhánh này không phục hồi thông tin đã alias trong frame; thực hành tại [USER_MANUAL — burst](USER_MANUAL.md#burst).

<a id="nghien-cuu"></a>

## 13. Thiết kế nghiên cứu: so sánh, chọn và kiểm tra

### 13.0. Vì sao chọn từng nhóm thuật toán?

Bài toán vận hành hiện tại là giữ mức điện áp của một cụm gần dừng, phát hiện điều kiện không đáng tin và làm mượt phần còn lại. Đó không phải bài toán nhận dạng nồng độ, và cũng khác bài toán bám tín hiệu thật biến thiên nhanh. Vì vậy cần so **cả** sai số điện áp, bias, hỗ trợ còn lại, lỗi tại chuyển tiếp, loại nhầm/bỏ sót và nhu cầu nhìn trước; một chỉ số mượt hơn không đủ để chốt.

| Phương án | Đầu vào → đầu ra; giả định | Điểm phù hợp | Đánh đổi và trạng thái |
|---|---|---|---|
| Trừ trung bình hai dark | Ba pha mV → I mV; nền ON ước lượng được từ hai dark | Giảm offset cộng khi mô hình nền đúng; giữ pha nguồn để kiểm | Có thể tăng phương sai; nền biến đổi/bất đối xứng thời gian gây sai lệch. **Đã triển khai và đã kiểm chứng** bằng fixture, chưa validation vật lý |
| Gate + Hampel mask | I/telemetry và đoạn gần dừng → lý do loại/mask/context | Tách quan sát sai điều kiện và spike; không thay raw bằng median | Có thể loại nhầm biến thiên thật hoặc bỏ sót lỗi kéo dài; cần QC cụm và đo FPR/TPR. **Đã triển khai và đã kiểm chứng** bằng mô phỏng/fixture |
| None sau tiền xử lý | I_input trên KEEP → chính I_input | Đối chứng để biết lọc có giúp hay làm méo | Giữ toàn biến động, không giảm nhiễu thời gian; vẫn có gate/Hampel. **Đã triển khai và đã kiểm chứng** |
| Moving average | Cửa sổ cùng kênh → trung bình; mục tiêu gần dừng | Dễ giải thích; giảm nhiễu không tương quan; MA3 là baseline mặc định | Mờ bước/giảm biên độ nhanh; mất biên và cần điểm tương lai ở bản đối xứng. **Đã triển khai và đã kiểm chứng** trong mô phỏng; lựa chọn có phạm vi |
| Savitzky–Golay | Cửa sổ cùng kênh → giá trị đa thức cục bộ ở tâm | Cân nhắc khi cần giữ dạng thay đổi trơn | Bậc/cửa sổ cần đúng miền; spike chưa loại và chuyển tiếp gắt có thể gây méo. **Đã triển khai và đã kiểm chứng** hành vi, chưa chứng minh tốt nhất |
| Median3/5 | Cửa sổ → trung vị; đa số điểm gần mức sạch | Bền hơn MA trước một số spike sót | Phi tuyến, có thể làm bậc thang/mất chi tiết; đã thử ở `filters_ext`, chưa tích hợp runner. **Đã mô phỏng/thử nghiệm sơ bộ** |
| EMA | I_input và trạng thái trước → ước lượng nhân quả | Có thể phát triển streaming, trạng thái nhỏ | Độ trễ phụ thuộc alpha, khởi tạo và reset ảnh hưởng; hiện chỉ nghiên cứu offline theo đoạn. **Đã mô phỏng/thử nghiệm sơ bộ** |
| Kalman vô hướng | Quan sát, Q/R, trạng thái → ước lượng và covariance | Đưa giả định biến thiên/nhiễu vào phép cập nhật | Sai mô hình Q/R gây trễ hoặc theo nhiễu; R hiện lấy floor², chưa fit thiết bị. **Đã mô phỏng/thử nghiệm sơ bộ** |
| Hồi quy hài burst | Timestamp đủ nhanh và điện áp → phần bỏ hài/mask/chẩn đoán | Dùng timestamp từng mẫu để fit hài 50/100/150 Hz đã cấu hình | Không áp cho frame 2 Hz; không cứu alias/clipping; chỉ loại các thành phần model. **Đã triển khai và đã kiểm chứng** bằng mô phỏng/fixture |

Chưa có bằng chứng cần bộ lọc thông thấp hoặc notch mới trên frame chậm: trước tiên phải xác định phổ nhiễu, dải tín hiệu cần giữ và nhịp thực. Đề xuất một notch 50 Hz cho chuỗi frame 2 Hz vi phạm điều kiện nhận dạng trong [mục burst](#burst); không thể tạo thông tin đã thiếu bằng chọn tham số phần mềm.

Ở mức thuật toán lý thuyết, trung bình/trung vị cửa sổ W cần đọc W điểm mỗi vị trí ở cách tính trực tiếp; EMA và Kalman vô hướng chỉ cập nhật vài biến mỗi điểm. Chi phí thực của NumPy/SciPy, bộ nhớ batch, vẽ hình và I/O chưa được benchmark, nên chưa có kết luận thời gian thực. Chuỗi hiện còn Theil–Sen và QC cả cụm; việc một ứng viên nhân quả không làm toàn runner thành streaming.

**Quyết định hiện tại:** giữ MA3 làm baseline vận hành cho giả định gần dừng; không đổi sang median/EMA/Kalman chỉ vì một bảng nghiên cứu khuyến nghị. Muốn chốt phương án cuối, cần xác định trước sai số chấp nhận của phép đo, mức mất dữ liệu cho phép, đặc trưng cần bảo toàn và độ trễ có ích; chọn trên development, đóng băng, rồi đánh giá dữ liệu độc lập. Các mức support≥0.85 và dynamic relative RMSE≤1.5 của nhánh nghiên cứu ở dưới là tiêu chí thử do mã đặt, chưa là yêu cầu khoa học đã được giảng viên phê duyệt.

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
Quy trình lệnh tại [USER_MANUAL — benchmark](USER_MANUAL.md#benchmark).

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
Tỷ lệ này không phải số điểm vào tập sạch chia toàn bộ raw; điều kiện cụm và lượng dữ liệu bị gate/Hampel loại trả lời những câu hỏi khác. Mã dùng `max(1,tổng KEEP)` ở mẫu số nên khi không có KEEP tỷ lệ trả là 0; các chỉ số sai số vẫn có thể thiếu.
Theo đường dữ liệu mặc định có đủ hỗ trợ, khuyến nghị tối thiểu hóa sai số dừng trong các ứng viên đủ hỗ trợ và không vượt dynamic limit đã đặt. Mã hiện dùng `(dynamic_rel_rmse or 0)` trong phép kiểm, nên một giá trị động thiếu (`None`) có thể được coi như 0 thay vì tự loại ứng viên. Hàm Pareto cũng chưa xử lý mọi trường hợp chỉ số thiếu; khi đổi thiết kế phải kiểm đủ số điểm/chỉ số trước khi diễn giải khuyến nghị.
Mặc định ràng buộc là support_fraction≥0.85 và dynamic_rel_rmse≤1.5. Đây là tiêu chí nghiên cứu thử nghiệm, không phải ngưỡng thiết bị. Các tỷ số RMSE theo scenario được gộp bằng trung bình nhân, nên không đánh đồng với RMSE mV gộp của benchmark cơ bản. Chỉ số vùng chuyển tiếp và thứ hạng riêng sai số dừng được báo cáo nhưng không thay hai ràng buộc lựa chọn.

`filter_study()` cùng file dùng white/AR1 nhẹ và step/drift thật ở development; validation đổi sang AR1 mạnh hơn, pink, đuôi nặng, step nhiễu pink và random walk thật.
Các ứng viên được chấm trên frame KEEP và hỗ trợ lọc, không đòi cả cụm `ACCEPTED`.
Vì QC vận hành đang dùng giả định gần dừng, một cụm biến thiên thật vẫn có thể `REMEASURE`; kết quả bám động của benchmark là chẩn đoán riêng bộ lọc, chưa chứng minh toàn pipeline đã chấp nhận phép đo động.
Vẫn là cùng họ simulator tổng hợp, chưa phải dữ liệu thiết bị độc lập.
Đọc lựa chọn development và metrics của chính lựa chọn đó trên validation; khuyến nghị mô tả riêng validation không thay quyết định ban đầu.
Ứng viên nghiên cứu được đề xuất không tự ghi lại cấu hình vận hành.
Median/EMA/Kalman chưa có trong `filter.method`: chúng **đã mô phỏng/thử nghiệm sơ bộ** ở nhánh nghiên cứu; tích hợp vào runner là **đề xuất/kế hoạch**.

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
`threshold_sweep()` đổi một đường config mỗi lần, kiểm config rồi đánh giá panel; dòng INVALID_CONFIG không là TPR/FPR bằng không. Khi xuất một bảng có cả dòng lỗi và dòng hợp lệ, CLI hiện lấy header từ row đầu; nếu row đầu INVALID_CONFIG, các cột metrics chỉ xuất hiện ở row sau có thể bị bộ ghi CSV bỏ. Cần đối chiếu kết quả API và header/summary khi đổi lưới, không coi thiếu cột là tỷ lệ bằng không.
Wildcard channels đổi cả ba kênh; `is_current` chỉ đối chiếu kênh đầu, cần thận trọng với config bất đối xứng.
CLI chưa tự tính AUC/chọn ngưỡng/validation; phải thiết kế tập xác nhận riêng.
Panel mặc định có ba đối chứng stable white/AR1/pink và các lỗi được đánh nhãn dương cấp cụm; spike đơn không nằm trong dương tính cấp cụm.
Panel gộp nhiều loại lỗi dùng chung seed nên khoảng Wilson mã trả là khoảng tham khảo; chưa chứng minh độ bao phủ 95% cho toàn thiết kế hỗn hợp có phụ thuộc.
`THRESHOLD_GRIDS` khảo sát từng tham số sau, giữ nguyên các tham số khác:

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

`ablation()` trong [`research.py`](../nir_pipeline/research.py) chấm các stage cộng dồn ON → trừ PRE → trừ trung bình dark → thêm gate → thêm Hampel → thêm moving average. So sánh này cho biết thay đổi dọc chuỗi; chưa cô lập đóng góp nhân quả của từng khâu bằng cách bỏ riêng khâu đó khỏi cùng một pipeline đầy đủ.
Nó báo RMSE, phần frame còn hỗ trợ và phần giữ có ít nhất một kênh sai số >3 mV theo mặc định.
Mỗi stage dùng hỗ trợ riêng; RMSE giảm sau loại nhiều dữ liệu không tự chứng minh hơn ở mọi mặt.
Chưa áp toàn bộ QC cụm; tên S5_ma3 chỉ đúng nếu ma_window giữ 3, và bù nhiệt bật có thể đổi không gian I ở stage cuối.

`estimate_channel_thresholds()` trong [`research.py`](../nir_pipeline/research.py) yêu cầu ≥10 record cùng tuple session/boot/sample và khai báo nguồn.
Nó đề xuất floor=max(SD(I),LSB), weak=10×floor, dark baseline=median(D), dark excess/drift theo 3×SD cùng sàn 5LSB.
Nếu mean(I)<3×weak thì dừng, yêu cầu sửa quang/driver thay vì dùng bộ lọc để che kênh yếu.
Đây là heuristic điện áp PROVISIONAL, không là LOQ nồng độ.
Nhánh CLI hiện bỏ qua biến invalid, không gọi capture/QC, chưa lưu hash input/config/môi trường/mã như các lệnh nghiên cứu khác.
Cần kiểm input/QC độc lập trước; chức năng đề xuất ngưỡng **đã triển khai nhưng chưa kiểm chứng đầy đủ** đối với hồ sơ thu thật và provenance.

[`scripts/research_study.py`](../scripts/research_study.py) ép filters ít nhất 60 frame nhưng report giữ n CLI nhập; thiết kế chạy phải khai báo n đúng với thực tế.
Các bảng có dict/tuple được `_flat()` đổi sang chuỗi biểu diễn Python, khác JSON trong ô do bộ ghi chung tạo.
Không giả định mọi ô lồng đều đưa thẳng vào JSON parser được.
Thực hành, điều kiện chạy và cách giữ kết quả ở [USER_MANUAL — nghiên cứu](USER_MANUAL.md#nghien-cuu); số liệu trong mỗi `summary.json` phải được đọc cùng thiết kế và giới hạn trên.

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
`validate_config()` bắt `schema_version=2` và `status=PROVISIONAL`; `load_config()` còn đối chiếu `qc_registry_version` với registry trong repository. `config_version` là chuỗi không rỗng dùng đối chiếu cấu hình thu/phân tích, không bị buộc bằng phiên bản mặc định hoặc một định dạng semantic-version trong validator này.
Một JSON parse được chưa đủ để sử dụng; phải qua đúng validator và các kiểm tra riêng của đường gọi. `verified=true` hoặc profile mang nhãn EMPIRICAL cũng không tự tạo hồ sơ xác nhận phần cứng/đo lường.

Weak mặc định bằng mười lần floor đang đặt, chưa là floor đã đo hoặc giới hạn định lượng glucose.
Saturation là cổng phòng ngừa dưới PGA, chưa xác nhận điểm phi tuyến OPT101.
CV/trend/age/ambient và các tỷ lệ tối thiểu cần được khảo sát theo mục tiêu sai số rồi xác nhận độc lập.
Không nới ngưỡng chỉ để một mẫu bất lợi thành ACCEPTED.

`code_identity()` trong [`provenance.py`](../nir_pipeline/provenance.py) giữ HEAD/hash source và hợp đồng; working tree vẫn có thể khác HEAD.
Nó không hash mọi tài liệu/test/workflow, nên hồ sơ tái lập cần giữ thêm các tệp liên quan.
SHA-256 phát hiện khác biệt với bản kê, không xác nhận đúng vật lý.
Cách dùng config và reanalysis ở [USER_MANUAL — pipeline](USER_MANUAL.md#pipeline).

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
| `signals.png` | Hình tùy chọn theo run_order: đường I chưa lọc, đường lọc với NaN ở điểm không hỗ trợ, dấu frame REJECT và vùng tô cụm REMEASURE; mỗi cụm được vẽ riêng |

Đọc sample summary trước, rồi lần về frame và raw/sidecar tại vùng gây cờ.
Mean raw và filtered mean có thể dùng tập điểm khác; không coi chênh hai mean là bias thuần do bộ lọc. Trục hình là `run_order`, không phải trục thời gian đều qua các gap. Đường I chưa lọc vẫn nối các quan sát trong cùng cụm; khoảng đứt đường lọc phản ánh điểm NaN/không hỗ trợ, không phải một chứng nhận riêng về mọi khoảng mất thời gian.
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
Lệnh và bản ghi kiểm chứng cục bộ ở [USER_MANUAL — test](USER_MANUAL.md#test); tái lập bằng checkout và thư mục đầu ra mới trước khi dựa vào một kết quả cho phiên bản khác.

### 17.1. Bản ghi kiểm chứng cục bộ ngày 26/10/2026

Đã chạy trên Linux, Python **3.11.7** trong `.venv`, với các phiên bản ghim ở [`requirements.txt`](../requirements.txt); `pip check` không phát hiện dependency lỗi. `python -m unittest discover -s tests -v` có **87 test đạt, không skip**, gồm hai test C++ native bằng g++. Đây là thực thi cục bộ, chưa xác minh CI từ xa và chưa chạy kiểm thử trên bo.

Demo gốc với seed=42, n=30 và toàn bộ 19 scenario ghi **570 frame, 19 cụm, 0 invalid, 7 cụm ACCEPTED, 184 điểm sạch**. Tỷ lệ 7/19 không phải độ chính xác: thiết kế chủ động trộn nhóm lỗi và nhóm đối chứng. Bộ dữ liệu không phải phép lấy mẫu đại diện từ thế giới thật.

Benchmark cơ bản dùng development seed **1000–1002**, validation **2000–2002**, n=30/scenario, noise_scale=1, correlation=0.3. RMSE trên stable, tính trên hỗ trợ chung, là **0.48033 mV (none), 0.25845 mV (MA), 0.31098 mV (SG)** ở development; lựa chọn MA được giữ nguyên và có **0.31243 mV** ở validation. Những con số này không chứng minh MA tốt nhất cho các tín hiệu động, mọi mô hình nhiễu hoặc phần cứng. Chưa có SNR hay sai số nồng độ được xác nhận. Lệnh tái tạo và tên sản phẩm ở [USER_MANUAL — benchmark](USER_MANUAL.md#benchmark); log/đầu ra phải được lưu cùng lượt chạy, không phải dữ liệu đóng gói sẵn trong clone. Hồ sơ tái chạy hiện còn tại `output/documentation-final-2026-10-26/` (bị Git ignore); lượt mới sau khi thư mục tạm cũ mất được ghi trong [USER_MANUAL — kết quả](USER_MANUAL.md#ket-qua).

Nghiên cứu mở rộng chọn median5 trong miền tiêu chí thử nghiệm hỗ trợ ≥0,85 và lỗi động tương đối ≤1,5; ứng viên này chưa được config/runner vận hành chấp nhận. Chưa chốt yêu cầu 1 xuyên suốt vì còn phải thống nhất mục tiêu/tiêu chí và kiểm phương án cuối trong pipeline; nếu giữ MA3 sau quyết định đó thì không bắt buộc tích hợp median5.

Các nhánh fixture nhiệt, optical-reference, burst và nghiên cứu mở rộng cũng đã được chạy; chúng xác nhận đường CLI có thể thực hiện trong môi trường trên. Profile fit từ dữ liệu tổng hợp vẫn mang `TRIAL`. Chi tiết quy trình/đầu ra ở [USER_MANUAL](USER_MANUAL.md), không suy ra xác nhận nhiệt/quang trên thiết bị từ việc CLI thoát thành công.

### 17.2. Kiểm biên và cách diễn giải phần chưa phủ

| Điều kiện | Các ca đã có bằng chứng | Nguồn kiểm chứng và giới hạn |
|---|---|---|
| Tín hiệu yếu | 0, âm, dưới/bằng/trên 5 mV; thêm ca sát 4.999/5/5.001 | `GateTests.test_zero_negative_and_min_boundary`; kiểm API bổ sung cục bộ. Đúng 5 không bị cờ yếu, vẫn phải qua các QC khác |
| Bão hòa | ON dưới/bằng/trên 1900 mV; ngưỡng ở mọi pha/kênh | `GateTests.test_saturation_is_on_before_dark`, `MappingTests.test_saturation_at_cutoff_in_any_raw_phase`; đúng 1900 bị loại |
| Dark drift/ambient | Chênh dark bằng 3 và trên 3 mV; CH0 bằng 92 và trên 92; lux bằng 0.2 | `test_dark_drift_vs_absolute_excess`, `test_ambient_threshold_equal`; chưa có sweep mọi tổ hợp ambient/pha/thời gian |
| Hampel | MAD=0, độ dài 3/5/10/30, spike ở giữa và đầu/cuối; bổ sung lệch 1.499/1.5/1.501 mV với floor=0.5,k=3 | `AlgorithmTests` và kiểm API bổ sung. Tại lệch đúng 1.5 chưa bị mask; chưa chứng minh một k vẫn tối ưu với mọi nhiễu màu |
| Nhiệt/tuổi | Ngoài miền, status lỗi; bổ sung 25.999/26/26.001 °C và 999/1000/1001 ms | `test_temperature_stale_out_of_range_and_metadata` và kiểm API bổ sung. Các biên đúng 26 và 1000 chưa kích hoạt riêng cờ tương ứng |
| Số điểm/tỷ lệ loại | Nhóm quá ngắn; 6/30=0.20 so 7/30; bổ sung nhóm hằng n=7/8/9 | `test_minimum_group_length_and_filter_support`, `test_rejection_fraction_boundary` và kiểm API bổ sung: n7 REMEASURE, n8/n9 ACCEPTED trong fixture hợp lệ |
| Gap, mất thứ tự, sai hợp đồng | Gap order/time/source/reject ngắt lọc; duplicate/reverse clock cách ly; NaN/Inf, header sai | `SchemaTests`, `test_rejection_and_time_order_source_gaps_split_filters`, các test invalid. Không có tự nội suy để làm mất dấu lỗi |
| Rỗng/toàn lỗi | File chỉ header và mọi frame bị loại vẫn có header output; API rỗng trả hai danh sách rỗng | `test_all_rejected_and_empty_output_headers`; kiểm API bổ sung. Tệp không có header vẫn lỗi hợp đồng, khác tệp có header nhưng không record |
| Lỗi nền ổn định/mô hình | Nhiệt, baseline, mô hình bật/tắt, burst thiếu/không đủ nhịp có test | [`test_mapping.py`](../tests/test_mapping.py); fixture chưa chứng minh quan hệ vật lý hoặc hở sáng là nguyên nhân duy nhất |

Đợt kiểm bổ sung là **19 trường hợp assertion API tạm thời**, không thêm test vào repository và không cộng thành 106 unittest. Chúng hỗ trợ các biên vừa nêu trong cấu hình hiện tại; chưa thay một bộ hồi quy được duy trì. Các biên model, mọi cờ QC và mọi tổ hợp tham số chưa được chứng minh bao phủ hoàn toàn. Muốn mở rộng kiểm chứng phải định nghĩa thêm ca độc lập, lưu thiết kế và chạy lại trước khi tuyên bố đủ phủ.

Verification ở đây hỏi “công thức, thứ tự, mask và đầu ra có đúng đặc tả không?”. Validation hỏi “pipeline này giữ đúng tín hiệu có ích và loại mẫu xấu đủ tốt cho mục tiêu đo không?”. RMSE thấp trên truth tổng hợp chỉ trả lời phần thứ hai dưới giả định mô hình; chưa có sai số mục tiêu thực hoặc ngân sách bất định được chốt.

<a id="tai-lap"></a>

## 18. Tái lập mà không ghi đè bằng chứng

Giữ cùng raw/sidecar, config, source, môi trường, lệnh và seed thì mới có đủ điều kiện đối chiếu một nghiên cứu.
Seed mới là lần rút nhiễu khác dưới giả thiết đã đặt, không tự là một hệ vật lý mới.
Benchmark không tự sao chép mọi quan sát/truth/config/mã; cần lưu hồ sơ thiết kế riêng khi dùng kết quả để báo cáo.
Channel-thresholds còn thiếu provenance tự động, nên không áp dụng giả định provenance chung cho nó.

`data/` và `output/` được Git bỏ qua; bản clone sạch không có dữ liệu chạy mẫu.
Phải tái tạo đầu vào theo [USER_MANUAL — clone sạch](USER_MANUAL.md#clone-sach) và [dữ liệu mô phỏng](USER_MANUAL.md#du-lieu-mo-phong).
Dùng thư mục chạy mới trong vùng `output/` đã ignore hoặc một thư mục cục bộ ngoài checkout cho hồ sơ kiểm chứng; không xóa bằng chứng cũ chỉ để tránh lỗi output tồn tại. Trước khi coi là bằng chứng nghiệm thu, phải đối chiếu tiêu chí đã thống nhất và lưu hồ sơ đủ bền vững.
Hướng dẫn môi trường ở [USER_MANUAL — cài đặt](USER_MANUAL.md#cai-dat); chẩn đoán lỗi ở [USER_MANUAL — xử lý lỗi](USER_MANUAL.md#xu-ly-loi).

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
Làm theo [USER_MANUAL — thu thật](USER_MANUAL.md#thu-that) khi đủ điều kiện phần cứng; đổi data source không thay các phép xác nhận đó.

**Mục tiêu glucose nếu tiếp tục:** cần xác nhận yêu cầu thực nghiệm, thu cuvette/nồng độ thật, xây dataset có provenance, thực hiện EDA và thiết kế bài toán hiệu chuẩn/đánh giá tương ứng; repository chưa có Proposal gốc để xác nhận phân chia giai đoạn.
**Tích hợp:** đánh giá ứng viên nghiên cứu với tiêu chí đã chốt trước khi mở rộng filter.method; không tự thay MA chỉ vì một bảng khuyến nghị.
**Dữ liệu:** tăng đa dạng mô hình và thử dữ liệu độc lập; công bố cả bỏ sót/loại nhầm, hỗ trợ, biến dạng và điều kiện thất bại.

Người đọc nên tự lần được: record đến từ đâu, I được tính ở đâu, mask ngắt cửa sổ thế nào, thống kê lấy tập nào và vì sao cụm cần đo lại.
[Ma trận truy vết](#truy-vet), [kiểm chứng](#kiem-thu) và [điều kiện chuyển giai đoạn](#stage-gates) nối các câu hỏi đó với mã/test, trạng thái và phần còn thiếu. Quy trình thao tác đầy đủ ở [USER_MANUAL](USER_MANUAL.md).


<a id="stage-gates"></a>

## 20. Lộ trình Simulation → Verification → Validation → Hardware Integration

“Chuyển giai đoạn” là quyết định dựa trên hồ sơ, không phải đổi nhãn sau khi một lệnh chạy được. Không có ngưỡng chất lượng đo lường mới được tự đặt trong bảng này; những yêu cầu chưa chốt phải được ghi thành quyết định cần hoàn thiện.

| Cổng chuyển | Đầu vào và đầu ra cần có | Tiêu chí đo/kiểm được | Bằng chứng tối thiểu, trạng thái hiện tại | Không đạt thì làm gì? |
|---|---|---|---|---|
| Simulation → Verification | Mô hình/tập scenario/seed/config → raw đúng schema, truth riêng và thiết kế thử | Cùng seed/thiết kế tái tạo; record không có truth; biết đơn vị/cadence/nhãn disturbance | Simulator và test tái lập hiện có; demo có 0 invalid. **Đã triển khai và đã kiểm chứng** phần hợp đồng trong phạm vi mô hình | Nếu mô hình/đơn vị/nhãn không rõ, sửa đặc tả mô phỏng trước; không lấy raw sai làm dữ liệu đánh giá |
| Verification → Validation | Mã/đặc tả, ca biên/âm, log → phiên bản có hành vi xác định và hồ sơ thiếu sót | Test cần thiết đạt hoặc skip/blocker giải thích; raw không đổi, gap không bị lấp, output/manifest truy vết; các biên quan trọng được đối chiếu | 87 test đạt và demo/CLI chạy; những giới hạn provenance/coverage ở trên còn được ghi rõ. **Đã triển khai và đã kiểm chứng** phần đã thử, chưa tuyên bố đủ phủ | Cô lập lỗi/đặc tả mâu thuẫn; bổ sung ca tái hiện và chạy lại kiểm chứng sau khi sửa ở một nhiệm vụ mã nguồn riêng |
| Validation mô phỏng → chuẩn bị phần cứng | Mục tiêu đo, tập development/validation tách biệt, lựa chọn đóng băng → quyết định giải pháp và miền áp dụng | Đo RMSE/bias/support/biến dạng và loại nhầm–bỏ sót; tiêu chí sai số/độ trễ chấp nhận phải được chốt trước đánh giá cuối | Benchmark cơ bản và mở rộng có; lựa chọn MA chỉ cho miền gần dừng. **Đã mô phỏng/thử nghiệm sơ bộ**; chưa có tiêu chí đo thực và dữ liệu đại diện đủ | Chưa chốt thuật toán cuối; bổ sung thiết kế thử, mục tiêu sai số và dữ liệu độc lập. Không nới ngưỡng theo tập validation để được kết quả đẹp |
| Chuẩn bị → Hardware Integration | Thuật toán có miền tin cậy, sơ đồ/pin/dòng/nguồn/timing được kiểm → kế hoạch thu và chạy firmware trên bo | Build target thực đạt; pin/điện áp/dòng/ADC/I2C đúng thiết kế; logger ACK/STOP/clock; thu dark/đối chứng có kiểm soát và không clipping | Source/fixture native có; hardware mặc định UNVERIFIED, chưa có hồ sơ đo bo trong đợt này. **Định hướng tích hợp phần cứng** | Dừng thu đánh giá nếu an toàn điện/hợp đồng sai; xác minh thiết kế/driver/timing rồi thu lại theo hồ sơ. Build thành công chưa thay phép kiểm vật lý |
| Sau tích hợp → Validation thực | Raw thật + provenance/đối chứng/điều kiện lặp → đánh giá ngoài mô hình và hiệu chỉnh được kiểm độc lập | So độ đúng/độ lặp/false reject/miss/ảnh hưởng nhiệt–ánh sáng với tiêu chí đã thống nhất; tách dữ liệu hiệu chỉnh khỏi xác nhận | **Đề xuất/kế hoạch**; chưa có dataset đo thật được xác nhận, chưa có ước lượng sai số nồng độ | Điều tra sai khác mô phỏng–thật; hiệu chỉnh trên tập phát triển, đóng băng và xác nhận lại; giữ cả mẫu không đạt và lý do |

Đề xuất kế tiếp trong Python: đo độ nhạy theo noise_scale/correlation/cadence; kiểm nhiễu ngoài mô hình và tín hiệu biến thiên thật; xác định ngưỡng theo noise floor/linearity thay vì chỉ chọn để nhiều cụm ACCEPTED. Sau đó mới dùng thu dark/chuẩn thật để đánh giá tính đại diện và cập nhật mô hình. Firmware đã có mã giúp chuẩn bị giao diện, nhưng không làm cổng validation thực tự đạt.

## Hồ sơ tái lập tổng hợp và phạm vi quyết định vận hành

[verify_progress_report.py](../scripts/verify_progress_report.py) là entry point tái lập các phép thử đã mô tả, không thay implementation core hoặc ngưỡng. Xem [cách chạy](USER_MANUAL.md#ho-so-tong-hop). Lượt 27/10/2026 xác nhận 87 unittest không skip,33 fixture/API riêng,67 hash và22 lệnh; nguồn số chi tiết là report_evidence.json của đúng output. Các hình benchmark/bias được tính từ artifact, không vẽ số minh họa.

Trong phạm vi mô phỏng gần dừng, phương án vận hành được giữ là DARK→gate→Hampel W5/k3→MA3; benchmark cơ bản chọn MA3 trên development và đánh giá cố định trên validation. “Tối ưu” chỉ áp dụng tập ứng viên/hàm mục tiêu đã công bố, không là lựa chọn tối ưu thiết bị. Median5 được gợi ý trong thiết kế dừng/động khác, chưa tích hợp runner. Sau khi đã đọc validation, vòng điều chỉnh tiếp cần một tập xác nhận mới.
