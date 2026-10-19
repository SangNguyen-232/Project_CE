# Ánh xạ yêu cầu và quy tắc xử lý tín hiệu

<a id="map-1"></a>

## 1. Phạm vi và quy ước

Đối chiếu working tree ngày **19/10/2026**, gồm các sửa đổi chưa commit: phần mềm Python `3.1.0`, firmware `nir-stage1-3.1.0`, config `3.1.0-mapping-trial`, QC registry `3.1.0`; frame/protocol v2 và burst protocol 1 là hai hợp đồng riêng. Tài liệu này tập trung **năm yêu cầu, thuật toán, ngưỡng/biên, source/test và giới hạn áp dụng**. Lệnh vận hành nằm trong [Instruct.md](Instruct.md); thay đổi từ 09b0351 và số liệu benchmark nằm trong [Compare.md](Compare.md); vị trí từng file nằm trong [Struct.md](Struct.md).

“Đã triển khai” là có logic và kiểm thử phần mềm, không đồng nghĩa đã xác nhận trên board thật. Config vẫn PROVISIONAL, hardware UNVERIFIED; bù nhiệt/đối chứng mặc định chưa bật. I0/A, thí nghiệm nồng độ đầy đủ, AI và clinical metrics ngoài core hiện tại.

[Anh_xa_proposal.md](Anh_xa_proposal.md) vẫn được giữ làm bản đối chiếu bảy tình huống với đề cương; mục 6–9 dưới đây là mô tả kỹ thuật chi tiết của source hiện tại. Repository không có bản Proposal gốc để xác minh lại số mục hoặc trích dẫn, nên các liên hệ Proposal chỉ là dấu vết từ tài liệu ánh xạ được cung cấp. Không xem chúng là chứng cứ đã kiểm tra đề cương gốc. Tên cũ `S_MAX_CUTOFF` tương ứng `channels.<λ>.saturation_mv`; “AMBIENT_EXCESS=3 mV” trong mô tả OPT101 tương ứng `channels.<λ>.dark_excess_mv`. Ngưỡng ambient TSL có đơn vị counts/lux, không phải mV.

Project firmware có gốc riêng tại `firmware/` với `platformio.ini`; workspace hiện có tại [Project_CE.code-workspace](Project_CE.code-workspace) mở cả repository và firmware. Đây là tổ chức môi trường phát triển, không thay thứ tự gate/lọc/QC. Hướng dẫn mở đúng folder, chạy lệnh và sửa chẩn đoán includePath được tập trung tại [Instruct, mục 8.1](Instruct.md#instruct-8-1); quan hệ các thư mục ở [Struct, mục 4.1](Struct.md#struct-4-1).

<a id="map-2"></a>

## 2. Yêu cầu 1 — Chọn thuật toán phù hợp

Với mức đo gần ổn định, đã chốt: **dark correction → gate → bù nhiệt khi đủ điều kiện → Hampel mask 5/k3 → MA3 trên từng đoạn liên tục**. QC nhóm dùng quan sát chưa làm mượt; kết quả mượt không cứu nhóm không đạt. SG5/bậc 2 và `none` là lựa chọn đối chiếu. Với burst đủ tốc độ, chọn hồi quy hài theo timestamp ở mục 8.1.

MA3 phù hợp mục tiêu lấy mức gần hằng trong nhiễu ngẫu nhiên; Hampel phát hiện xung trước khi trung bình. SG phù hợp hơn khi cần giữ hình dạng biến thiên, nhưng không mặc nhiên tốt hơn với mức gần hằng. `scripts/compare_filters.py::compare` dùng chung gate/mask/vị trí hỗ trợ, so với latent truth riêng và gộp tổng bình phương lỗi trước lấy căn. RMSE không có hỗ trợ là null. Hai dải 20 seed độc lập cùng ưu tiên MA3 trong simulator; số liệu tại [Compare, mục 10.1](Compare.md#compare-10-1). Không lấy độ gần chính raw nhiễu làm thước đo độ chính xác lọc.

**Source/test:** `core.py`, `signals.py`, `scripts/compare_filters.py`; `IntegrationTests.test_compare_common_support_and_reduces_stationary_noise`, các test `AlgorithmTests` về spike, cửa sổ, gap và ranh giới nhóm. Đây là lựa chọn cho mục tiêu/simulator hiện tại, còn cần đánh giá bias, loại nhầm/bỏ sót và hiệu năng trên dữ liệu thật.

<a id="map-3"></a>

## 3. Yêu cầu 2 — Mô phỏng và xử lý dữ liệu sau firmware bằng Python

Nguồn thật đi qua `firmware/src/main.cpp`/`protocol.h` → `serial_logger.py::capture` → raw frame v2. `schema.py` kiểm CSV/metadata/order; `runner.py::run` xử lý cùng hợp đồng cho real/simulation, kiểm capture sidecar nếu có. Firmware gửi 33 cột, host thêm UTC nhận thành 34 cột; thời gian thiết bị và host không bị ghi đè lẫn nhau.

`generate_fake_data.py` gọi `simulation.py::simulate` để tạo Gaussian, nhiễu chung giữa kênh, offset cố định từng nhóm, dark jitter, lượng tử ADC theo PGA/32768 và lỗi có kịch bản. `noise_sigma0_mv`, `noise_rho`, `--noise-scale`, `--correlation` điều khiển nhiễu; không phải profile đã đo trên board. Mức quang không cài sẵn quan hệ glucose. Các scenario gồm:

- `stable`: mức gần hằng có nhiễu.
- `spike_one`, `spike_three`: xung cộng 30 mV ở 940 hoặc cả ba kênh; `common_mode`, `ratio_change`: xung nhân chung hoặc thay tỷ lệ 850.
- `step_motion`, `led_drift`: giảm mức 10% từ giữa nhóm hoặc trôi dần 8%, đại diện thay đổi điều kiện đo/nguồn phát.
- `ambient_constant`, `dark_drift`, `ambient_light`: nền cao, pre/post lệch hoặc counts/lux cao.
- `weak`, `saturation`: I≈1 mV hoặc ON850=2000 mV.
- `temp_trend`, `temperature_shift`: biến thiên có alpha tổng hợp; `temperature_high`, `sensor_stale`: lỗi nhiệt/tuổi dữ liệu.
- `bubble_step`, `bubble_transient`, `dirty_cuvette`: sụt kéo dài, bốn frame sụt mạnh hoặc giảm 15% ổn định cả nhóm.

Có 19 scenario; `simulate_temperature_calibration` thêm fixture năm plateau cùng optics. `mains.py::simulate_bursts` sinh burst riêng có ba hài/Gaussian/xung. Raw, truth và simulation metadata được tách; runner không đọc truth. Test `IntegrationTests.test_simulation_repeatable_and_truth_never_consumed` kiểm tính tái lập và độc lập này.

Trong simulator frame chung, mức danh định là 300/310/320 mV; nếu không bật fixed-optics thì nhân hệ số Uniform(0,65;1,1) mỗi nhóm. Cả khi fixed-optics, mỗi nhóm vẫn có refill offset tương đối Gaussian σ=0,0005, cố định trong nhóm và được đưa vào latent truth. Nhiễu kênh có `sigma=hypot(noise_sigma0_mv, noise_rho×group_level)×noise_scale`, trộn Gaussian chung/riêng bằng căn của correlation và 1−correlation. Default sigma0=0,5 mV, rho=0, correlation=0,3. Dark có jitter σ=0,015 mV chung pre/post và jitter riêng σ=0,015 mV từng pha. Sau chèn lỗi, raw được clip về [−PGA,PGA−LSB] và lượng tử LSB=PGA/32768 (0,0625 mV khi PGA=2048). Latent truth giữ mức mục tiêu trước lỗi/nhiễu, không phải raw đã lọc.

Tên scenario chỉ là cách tạo dữ liệu kiểm, không xác định nguyên nhân vật lý duy nhất. Simulator chưa tái hiện toàn bộ shot noise, nhiễu màu, động học nhiệt/cơ hay lỗi USB/I²C. N frame trên cùng cuvette không phải N mẫu vật lý độc lập.

<a id="map-4"></a>

## 4. Yêu cầu 3 — Lọc nhiễu bằng Python

Công thức trừ nền nằm tại mục 6.1; Hampel mask và giới hạn detector tại mục 8.2. Luồng frame dùng `signals.py::filter_segments` cho MA/SG/none, riêng từng kênh, trên đoạn KEEP liên tục. Tách đoạn tại frame loại, source-line gap, order gap hoặc thời gian ngoài 500±50 ms ở mặc định; không xuyên session/boot/lượt nhóm. Chỉ giữ kết quả bộ lọc đủ cửa sổ thật, không nội suy/điền 0. Cửa sổ Hampel chuẩn cần hai frame tương lai, MA3 cần một; mask của láng giềng còn phụ thuộc cửa sổ Hampel riêng. Kiểm biên bằng median cả đoạn và QC nhóm cần biết đoạn/nhóm hoàn chỉnh: đây là xử lý offline, không cam kết độ trễ chỉ một hay hai frame.

Mean/SD/CV dùng I raw của frame còn hợp lệ sau gate/Hampel; mean lọc ghi riêng. Trend quang và nhiệt dùng frame qua gate, trước mask Hampel. Trong mã, `summarize_group` tạo ứng viên lọc rồi gắn quyết định nhóm theo thống kê chưa làm mượt. Khi bật bù, detector/lọc/đối chứng dùng I_input đã bù; raw và thống kê raw vẫn giữ riêng.

Harmonic regression chỉ chạy trên burst đủ điều kiện ở mục 8.1, không trên frame 2 Hz. Firmware giữ từng phép đo raw; xử lý lọc nằm ở Python. `output_schema.py` giữ header cả khi rỗng/toàn bộ bị loại; ý nghĩa từng output và mã thoát CLI nằm trong [Instruct, mục 4](Instruct.md#instruct-4).

<a id="map-5"></a>

## 5. Yêu cầu 4 và 5 — Điều kiện loại và độ phủ nội dung

<a id="map-5-1"></a>

### 5.1. Điều kiện chung ngoài bảy tình huống

**Record:** header sai khiến từ chối file; dòng thiếu/thừa trường, NaN/Inf, integer/UTC/ID không hợp lệ, duplicate, clock đảo hoặc metadata sample thay đổi được quarantine. Không sửa/sắp xếp lại quan sát. Gap order tạo cảnh báo và tách đoạn lọc.

**Cấu hình/cảm biến:** PGA/config version hoặc TSL gain/integration không khớp → CONFIG_MISMATCH; status TMP/TSL khác OK hoặc lux âm → SENSOR_FAULT; CH0 hoặc CH1≥36863 counts → SATURATION. Config thiếu/khóa lạ/sai kiểu/sai cửa sổ hoặc mẫu số bù không dương bị từ chối. Các gate quang, nhiệt, ambient, spike nằm tại mục 6–8.

**Nhóm:** valid<8, reject_fraction>20%, Hampel coverage<50%, filtered<3, **CV>2% đồng thời SD>noise_floor_mv của kênh**, trend quang>2%, độ lớn dốc nhiệt>0,05 °C/s, lệch đối chứng>2% khi bật, hoặc invalid liên quan → REMEASURE. Sàn SD mặc định 0,5 mV tránh loại nhóm tín hiệu thấp chỉ vì CV tương đối lớn. Coverage là tỷ lệ frame đủ cửa sổ Hampel đầy đủ trên số frame qua gate, trước loại spike. Invalid không gán được nhóm làm mọi nhóm của lượt cần xem lại. Đúng 20% loại chưa vượt max_reject_fraction; đúng 2% CV hoặc SD đúng sàn chưa tạo UNSTABLE_GROUP.

**Tập cuối:** frame KEEP chưa đủ; `accepted_for_analysis=true` đòi nhóm ACCEPTED và điểm lọc đủ hỗ trợ. `clean_dataset.csv` chỉ lấy các điểm đó; `rejected_log.csv` chứa các frame parse được nhưng không vào tập cuối; record không parse được nằm riêng trong `invalid_records.csv`.

**Source/test:** `config.py::validate_config`, `schema.py::RecordValidator`, `core.py`, `signals.py`; `ConfigTests`, `SchemaTests`, `GateTests`, `AlgorithmTests`, `MappingTests`. Mọi default ở `calibration_config.json` vẫn là ngưỡng thử, không phải tiêu chuẩn phổ quát. Qua một điều kiện biên không có nghĩa đã qua mọi QC.

<a id="map-5-2"></a>

### 5.2. Yêu cầu 5: giữ đầy đủ nội dung ánh xạ cũ

Bảy tình huống được giữ thành các mục có công thức/điều kiện, liên hệ Proposal, source, simulator, test và giới hạn:

1. Yếu/đứt dây: mục 6.1.
2. Bão hòa: mục 6.2.
3. Rò sáng và bằng chứng đúng đơn vị: mục 6.3.
4. Bọt/vết bẩn, trend và đối chứng sạch: mục 7.1.
5. Nhiệt, model và điều kiện fit/áp dụng: mục 7.2.
6. 50/100/150 Hz, burst/capture và hồi quy hài: mục 8.1.
7. Xung, mask/context và residual burst: mục 8.2.

<a id="map-5-3"></a>

### 5.3. Công thức QC nhóm và quy tắc gán dòng lỗi

Source thực thi: [core.py](nir_pipeline/core.py), [signals.py](nir_pipeline/signals.py). Nhóm là một lượt liên tiếp của `(session_id, boot_id, sample_id)`, có `group_id=session:boot:sample:order_đầu`. Cùng sample quay lại sau nhóm khác tạo lượt mới; không gộp theo nồng độ/lặp và không sắp xếp lại input.

- `n_raw = số frame parse được trong lượt + số invalid gán được cho lượt`; `n_valid` đếm frame còn KEEP sau gate/Hampel; `reject_fraction=(n_raw−n_valid)/n_raw`. `n_filtered` đếm frame có kết quả hữu hạn ở cả ba kênh, **kể cả khi nhóm cuối cùng REMEASURE**.
- Mean/SD/CV dùng `Iλ_mv` của frame KEEP, SD mẫu `ddof=1`, `CV=100×SD/|mean|`. Khi không đủ dữ liệu thì ô thống kê tương ứng trống. Đây là thống kê chưa bù/chưa làm mượt, dù detector và bộ lọc có thể dùng I đã bù.
- Trend quang dùng `x=Iλ_input_mv` của frame qua gate **trước Hampel**, `scale=max(|median(x)|, weak_min_mv)`, `b=max(1,floor(N_gate/3))`. Giá trị báo cáo là `max(|TheilSen(x,t)|×span_s, |median(x[-b:])−median(x[:b])|)/scale`. Chỉ tính khi có ít nhất ba frame qua gate; vượt `max_trend_fraction` mới chặn nhóm. Trend dùng toàn lượt qua gate, không chỉ riêng các đoạn đủ cửa sổ lọc.
- Dốc nhiệt là Theil–Sen của TMP117 theo `dev_ts_ms/1000` trên cùng các frame qua gate; kiểm trị tuyệt đối. Bù nhiệt không thay đổi phép kiểm dốc nhiệt này.
- Đối chứng so `|median(I_input của frame KEEP)/baseline−1|` với `max_deviation_fraction`. Mã dùng `np.isclose(rtol=1e-12, atol=1e-12)` tại biên để tránh báo vượt chỉ do sai số dấu phẩy động.
- Invalid có đủ hint session/boot/sample được gán cho lượt khớp gần `source_line` nhất; có invalid gán được thì thêm `INVALID_RECORDS_IN_GROUP`. Invalid không tìm được lượt khớp tạo `INVALID_RECORDS_UNASSIGNED` cho mọi nhóm. Lỗi quarantine từ logger được nhập thêm vào danh sách lỗi của parser khi runner kiểm sidecar.

`INSUFFICIENT_CONTEXT` của Hampel không tự loại frame: frame biên có thể KEEP và được MA hỗ trợ nếu các điều kiện khác đạt. Quyết định cuối dựa cả coverage của nhóm và cửa sổ bộ lọc. `filter.method=none` vẫn chạy gate/Hampel/QC; chỉ bỏ bước làm mượt và hỗ trợ từng điểm KEEP.

<a id="map-5-4"></a>

### 5.4. Hợp đồng config và giới hạn kiểm tra metadata

[calibration_config.json](calibration_config.json) là cấu hình mặc định vận hành, [config.py](nir_pipeline/config.py) chứa template và validator; source không tự hợp nhất config thiếu khóa với mặc định. Mọi cấp dict phải có đúng tập khóa; kiểu bool/int/string được kiểm riêng, số phải hữu hạn. `schema_version=2`, `status=PROVISIONAL`; `load_config()` đối chiếu `qc_registry_version` với [qc_registry.json](schemas/qc_registry.json). `config_version` là chuỗi định danh do người vận hành quản lý, không phải phép so sánh version ngữ nghĩa tự động.

Validator cho PGA 2048/4096 mV, ADC rate 8/16/32/64/128/250/475/860 SPS, gain TSL 1X/25X_MED/428X_HIGH/9876X_MAX và integration 100–600 ms theo bước 100 ms. **Firmware đi kèm chỉ thu frame ở 128 SPS, 25X_MED/100 ms; burst dùng 860 SPS.** Config hợp lệ về kiểu không có nghĩa firmware có lệnh đổi mọi giá trị này. Logger kiểm các capability ADC/TSL nếu HELLO có khai báo; CSV frame không có cột ADC rate hoặc dòng LED để kiểm lại từng record. Trường hardware revision/verified và dòng LED là metadata khai báo.

Các ràng buộc chính khác: `0<weak<saturation<PGA`; baseline dark≥0; noise floor/sigma0, dark excess/drift dương, noise_rho≥0; model phải bao quanh T_ref và mẫu số bù dương ở hai đầu khoảng. Profile EMPIRICAL cần SHA-256 nguồn 64 ký tự hex chữ thường. Cửa sổ Hampel/MA/SG lẻ≥3, k>0, `0≤sg_polyorder<sg_window`; `min_valid≥2`, `min_filtered≥1`, tỷ lệ loại trong [0,1), coverage trong [0,1], tolerance cadence trong [0,1). Mains bắt buộc ba hài, `min_cycles≥5`; giá trị mặc định là 10 chu kỳ, fundamental 50 Hz.

CSV parser là hợp đồng vận hành, không phải JSON Schema đơn lẻ. `timestamp` cần parse được ISO nhưng không buộc UTC; `host_received_at_utc` phải có offset bằng 0. Integer là chữ số ASCII không dấu, không `1.0`, không âm, tối đa int64; `repetition_id≥1`, concentration≥0. Năm trường session/batch/sample/cuvette/boot dùng regex ID 1–96 ký tự; parser frame không áp regex đó lên fw/config version, trong khi request firmware và parser burst có kiểm token config. Status cảm biến là chuỗi không rỗng; giá trị khác OK được gate xử lý, không tự quarantine chỉ vì status lỗi. Tuy nhiên status lỗi không miễn kiểm kiểu/số: counts=-1 vẫn bị quarantine, kể cả status I2C_ERR. Đặc điểm này cũng áp dụng khi validate dữ liệu v1 lịch sử.

`RecordValidator` kiểm order/clock tăng theo session+boot, không cho trở lại boot đã đóng trong cùng session. Metadata cố định theo sample_id gồm session, boot, batch, sample_type, cuvette, PGA, fw/config version, TSL gain/integration và concentration. Nó không buộc repetition_id liên tiếp và không dùng timestamp ISO/giờ host để thay device clock. Header frame phải đúng 34 cột theo thứ tự ở [columns.json](schemas/columns.json); mỗi dòng vật lý là một record, không hỗ trợ field chứa newline.

<a id="map-6"></a>

## 6. Nhóm 1: tín hiệu không còn đủ điều kiện sử dụng

<a id="map-6-1"></a>

### 6.1. Đứt dây hoặc tín hiệu yếu — WEAK_SIGNAL

**Liên hệ Proposal:** mục 3.1/3.11 về driver LED và time multiplexing; mục 2.1.2 về cường độ truyền qua dương. LED không sáng, lỏng dây hoặc vật cản có thể làm ON gần dark; phần mềm không phân biệt chắc chắn các nguyên nhân này.

**Triển khai:** với từng kênh 850/940/1050:

```text
Dλ = (dark_pre,λ + dark_post,λ)/2
Iλ = ONλ − Dλ
loại nếu Iλ <= 0 hoặc Iλ < weak_min_mv
```

Mặc định `weak_min_mv=5,0 mV`: 4,99 mV bị loại, 5 mV qua điều kiện này. Ngưỡng áp lên **I sau trừ nền**, không phải riêng ON. Một kênh lỗi loại toàn bộ frame; không khuếch đại hoặc bù nhiệt để cứu tín hiệu yếu. Điều kiện được chạy trước mọi bộ lọc. Không tính logarit/độ hấp thụ trong phạm vi core hiện tại.

**Source:** `nir_pipeline/core.py::physical_gate`. **Mô phỏng:** `weak`. **Test:** `GateTests.test_zero_negative_and_min_boundary`, `MappingTests.test_temperature_model_boundaries_and_hard_gate`.

<a id="map-6-2"></a>

### 6.2. Bão hòa — SATURATION

**Liên hệ Proposal:** mục 3.9 yêu cầu headroom cho OPT101 và ADC. Điện áp output-high của datasheet không phải phép đo điểm clipping thực của mạch đang lắp.1900 mV là cutoff thử có headroom, không phải mức kịch trần chắc chắn của mọi OPT101.

**Triển khai:** loại nếu **bất kỳ pha ON/dark_pre/dark_post >=1900 mV**, hoặc đạt/vượt PGA. Kiểm điện áp raw trước trừ nền; không để ON bão hòa nhưng trừ dark lớn rồi được coi là hợp lệ. Đúng 1900 mV bị loại,1899,99 mV chưa bị loại bởi cutoff này. Ngưỡng ở `channels.<λ>.saturation_mv`; PGA mặc định 2048 mV.

Burst ADC cũng bị từ chối khi có điểm clipping hoặc điện áp âm; harmonic regression không được dùng để phục hồi thông tin đã mất do clipping. Trong luồng frame, dark âm hoặc `dark_baseline_mv−Dλ>dark_excess_mv` bị `INVALID_OPTICAL:λ`. Mặc định D<4,5 mV bị loại, D=4,5 mV qua điều kiện nền thấp này; ON âm bị kiểm tín hiệu yếu.

**Source:** `core.py::physical_gate`, `mains.py::process_bursts`. **Mô phỏng:** `saturation`. **Test:** `MappingTests.test_saturation_at_cutoff_in_any_raw_phase`, `MainsTests.test_saturation_cannot_be_repaired_by_harmonic_filter`.

<a id="map-6-3"></a>

### 6.3. Rò ánh sáng — AMBIENT_LEAK, có bằng chứng kèm theo

**Liên hệ Proposal:** mục 5.1.2 về hộp che sáng; mục 3.9 về hai phép đo bổ sung: OPT101 LED-tắt dùng trừ nền; TSL2591 giám sát môi trường. Offset 7,5 mV là giá trị điển hình tham khảo, **không luôn cố định** ở mọi thiết bị. Baseline phải đo trong hộp kín.

**Triển khai:**

- `Dλ − dark_baseline_mv > dark_excess_mv` → `DARK_EXCESS:λ` và `AMBIENT_LEAK:λ`. Mặc định baseline 7,5 mV, mức vượt 3 mV; đúng mức vượt 3 mV chưa bị loại.
- `|dark_post−dark_pre| >3mV` → `DARK_DRIFT:λ`, nhận biết nền biến động giữa các pha. Không mặc nhiên gọi mọi dark drift là hở nắp.
- TSL CH0−12>80 counts, CH1−4>50 counts hoặc lux>0,2 → `AMBIENT_EXCESS` và `AMBIENT_LEAK`. Kiểm bão hòa/status của TSL riêng.

Cờ rò sáng là điều kiện nghi ngờ qua phép đo, chưa phải chẩn đoán duy nhất: offset hoặc nguồn sáng khác cũng có thể làm nền cao. Không lấy lux trừ khỏi mV của detector. Mọi frame không đạt bị loại trước lọc.

**Source:** `core.py::physical_gate`. **Mô phỏng:** `ambient_constant`, `dark_drift`, `ambient_light`. **Test:** `MappingTests.test_ambient_leak_keeps_dimensional_evidence`, `GateTests.test_dark_drift_vs_absolute_excess`, `test_ambient_threshold_equal`.

<a id="map-7"></a>

## 7. Nhóm 2: sai lệch mức đo và độ ổn định

<a id="map-7-1"></a>

### 7.1. Bọt khí hoặc vết bẩn — TREND và đối chứng sạch

**Liên hệ Proposal:** mục 5.1.2 yêu cầu loại bọt và vệ sinh cuvette; mục 2.1.3 đo truyền qua. Phần mềm bổ sung kiểm tra, không thay thế thao tác chuẩn bị mẫu.

**Biến thiên trong nhóm:** trend dùng I_input chưa làm mượt, tính tỷ lệ lớn hơn giữa xu thế Theil–Sen trên toàn khoảng và chênh median phần đầu/cuối. Vượt 2% → `TREND:λ`; CV raw>2% đồng thời SD raw>0,5 mV mặc định → `UNSTABLE_GROUP:λ`; nhóm `REMEASURE`. Công thức đầy đủ ở mục 5.3. Có bước dịch chuyển hoặc đoạn sụt kéo dài vẫn không được cứu bằng đường lọc mượt.

**Suy giảm ổn định:** trend không nhận ra vết bẩn đã có từ đầu nhóm. Có thêm profile `optical_reference`: baseline sạch theo từng kênh, reference_id, source SHA-256 và giới hạn tương đối 2%. Khi được bật, so median I đầu vào bộ lọc với baseline; lệch>2% → `OPTICAL_BASELINE_DEVIATION:λ`, đo lại nhóm. Đây là kiểm lệch so với đối chứng, không xác định chắc chắn vết bẩn. Không dùng một baseline nước cất cho mọi dung dịch rồi coi mọi thay đổi truyền qua là lỗi.

Baseline phải có **cùng mẫu/nồng độ, cuvette, geometry, LED drive và trạng thái bù nhiệt**. Công cụ `scripts/characterize_signal.py --mode optical-reference --same-optical-sample` tạo profile từ một nhóm sạch đạt QC; metadata phải nhất quán. Khi chưa cấu hình baseline, xuất cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED`, không tuyên bố đã loại hết vết bẩn ổn định.

**Source:** `core.py::summarize_group`, `models.py::characterize`. **Mô phỏng:** `bubble_step`, `bubble_transient`, `step_motion`, `dirty_cuvette`; dùng `--fixed-optics` để tạo đối chứng cùng mức danh định. **Test:** `MappingTests.test_constant_attenuation_needs_clean_reference`, `test_new_bubble_and_dirty_simulations`, `test_optical_baseline_characterization`.

<a id="map-7-2"></a>

### 7.2. Nhiệt độ — gate, TEMP_TREND và bù có hệ số

**Liên hệ Proposal:** mục 3.8: nhiệt ảnh hưởng nguồn phát, detector và mẫu; **hệ số bù phải xác định thực nghiệm**. Không chuyển trực tiếp hệ số ở bước sóng khác sang 850/940/1050 nm. TMP117 tại giá đỡ cũng không đo trực tiếp mọi thành phần nhiệt của hệ.

**Kiểm bắt buộc:** TMP117 status khác OK, age>1000 ms, ngoài 15–40 °C hoặc lệch T_ref=25 °C hơn 1 °C → loại frame. Độ lớn xu thế nhiệt>0,05 °C/s → đo lại nhóm, áp dụng cả tăng và giảm nhiệt. Bù nhiệt không vượt các gate này.

**Mô hình đã triển khai:**

```text
I_measured,λ(T) = I_ref,λ × (1 + alpha_λ × (T−T_ref))
I_corrected,λ   = I_measured,λ / (1 + alpha_λ × (T−T_ref))
```

`alpha_per_c` có đơn vị 1/°C và riêng từng kênh. `ALPHA_TRIAL` trong simulator là fixture tổng hợp 0,003/0,004/0,005 cho 850/940/1050, **không phải hệ số đo thật**. Profile có status `UNAVAILABLE`, `TRIAL` hoặc `EMPIRICAL`, khoảng min/maxC và source SHA-256. Chỉ áp dụng trong khoảng model; ngoài khoảng → `TEMP_MODEL_OUT_OF_RANGE`. Mẫu số phải dương; config sai bị từ chối. Status trong output cho biết disabled, applied hoặc không áp do input đã bị loại.

Công cụ `--mode temperature` fit từ ít nhất 3 nhóm ACCEPTED ở 3 nhiệt độ khác nhau (đếm sau làm tròn mean nhiệt đến 0,001 °C), span mean nhiệt≥0,5 °C, bao quanh T_ref và cùng điều kiện quang học. Fit least squares mean I raw theo mean nhiệt của mỗi nhóm, mỗi nhóm một quan sát; `alpha=slope/intercept`, intercept phải dương. Relative fit RMSE chia cho intercept phải≤`max_cv_percent/100` (mặc định 0,02). Khoảng model lấy min/max nhiệt của các frame KEEP, không ngoại suy. File `.fit.json` báo alpha, mean nhiệt từng nhóm, relative RMSE và nguồn; min/max model nằm trong config mới, không tự công bố model đã được kiểm chứng ngoài tập fit.

Luồng mặc định không bù khi chưa có model. Với model bật, Hampel/MA dùng I_corrected; raw ON/dark/I và thống kê độ lặp raw vẫn giữ riêng. Model `TRIAL` chỉ dùng khi `--data-source simulation`; chạy dữ liệu thật đòi profile `EMPIRICAL` có source hash. EMPIRICAL nghĩa là fit từ dữ liệu người chạy khai báo thật, không phải xác nhận độc lập hoặc chứng nhận độ chính xác.

**Source:** `core.py::physical_gate`, `config.py::validate_config`, `models.py::characterize`, `runner.py`. **Mô phỏng:** `temp_trend`, `temperature_high`, `sensor_stale`, `temperature_shift`; `--temperature-calibration` tạo 5 plateau cùng optics. **Test:** nhóm test `MappingTests.test_temperature_*`, `test_trial_models_cannot_be_used_as_real_calibration`, `test_characterization_rejects_uncontrolled_or_unidentifiable_data`.

<a id="map-8"></a>

## 8. Nhóm 3: nhiễu tuần hoàn và xung

<a id="map-8-1"></a>

### 8.1. Nhiễu 50/100/150 Hz — LIGHT_NOISE, nhánh ADC burst

**Liên hệ Proposal:** mục 3.9 giám sát nền và TaskT7 lọc nhiễu. Phải có dữ liệu thời gian phù hợp để xử lý thành phần tần số này.

**Frame CSV bình thường:** cadence 500 ms cho khoảng 2 Hz mỗi kênh. Không thể phân biệt và loại riêng 50/100/150 Hz đã alias từ chuỗi này. Source ghi `MAINS_NOT_IDENTIFIABLE_FROM_FRAME_CSV`/`NOT_IDENTIFIABLE_FROM_FRAME_CSV` thay vì tuyên bố MA3 đã khử điện lưới.

**Thu dữ liệu phù hợp:** firmware 3.1 có lệnh riêng:

```text
REQ <seq> BURST <850|940|1050> <DARK_PRE|ON|DARK_POST> <N> <period_us> <pga_mv> <session> <sample> <config_version>
```

N=128–2000; period=2000–3000 µs; ADC single-shot 860 SPS, giá trị raw theo từng conversion, không average/lọc hài trong firmware. Trước mẫu đầu có chờ 12 ms để chuyển cấu hình ADC/ổn định LED; mỗi kết quả kiểm lại PGA/rate qua register. Tốc độ xuất danh định 500 Hz tại period=2000 µs; Python kiểm **timestamp đọc thực**, không dùng danh định để bỏ qua jitter. Header 9 cột được khai báo trong `mains.py::BURST_COLUMNS`. Chỉ LED được chọn bật trong ON; LED giữ bật suốt burst ON, các pha dark tắt LED. STOP, lỗi ADC/timing, dòng lệnh hỏng/quá dài và USB disconnect có đường xử lý tắt LED; không cho burst chạy cùng MODE MEAS đang thu. Request không hợp lệ về tham số bị trả ACK ERROR; khi burst đang chạy, lệnh khác STOP thường bị trả BURST_BUSY_STOP_FIRST.

`scripts/capture_mains.py` kiểm ACK/capability, metadata, boot/clock, count, header; lưu raw/wire/capture manifest và kiểm STOP. Native USB CDC được ưu tiên; UART chậm bị từ chối. Firmware phải được kiểm timing, ADC và trạng thái LED trên mạch thật; build/native test chưa chứng minh cadence trên board.

**Lọc Python:** fit least squares `DC + linear trend + sin/cos` ở 50/100/150 Hz mặc định trên timestamp tương đối (`fundamental_hz×1,2,3` nếu đổi config). Chỉ trừ phần sin/cos, giữ DC và linear trend. Phát hiện xung trên residual, mask một lượt rồi refit; điểm xung giữ raw, output filtered để trống. Cần ít nhất 12 điểm hữu hạn, clock tăng, `max(dt)<1/(2×f_hài_cao_nhất)`, `max(|dt/median(dt)−1|)≤0,2`, span×50≥10 chu kỳ ở mặc định, thiết kế đủ hạng và condition number≤10^6. Tỷ lệ spike>20% bị từ chối. Sai điều kiện → từ chối, không nội suy để làm đẹp dữ liệu.

Báo amplitudes từng hài, periodic RMS, residual RMS, số điểm và trend trên điểm không mask. Gọi B là mean sau trừ hài, F là noise_floor nhỏ nhất ba kênh: `LIGHT_NOISE` khi `periodic_RMS/max(|B|,1 mV)>0,02`; cờ này riêng lẻ vẫn cho `FILTERED`. `LIGHT_NOISE_RESIDUAL` khi `residual_RMS>max(|B|×0,02, F)` (F mặc định 0,5 mV), hoặc `TREND` khi `|TheilSen|×span/max(|B|,1 mV)>0,02` → `REMEASURE`. Các hệ số lấy từ config tương ứng. Sàn residual giúp pha dark mức thấp không bị loại chỉ vì tỷ lệ nhiễu tương đối lớn. Tần số nguồn thực lệch hoặc biến thiên có thể còn residual; không gọi mọi thành phần sin/cos là do đèn điện.

Output: `filtered_burst.csv`, `burst_summary.csv`, `phase_intensity_summary.csv`, manifest và plot tùy chọn. Đủ bộ dark-pre/ON/post thì tính `I=mean_ON−(mean_PRE+mean_POST)/2` trước/sau lọc; cả hai mean dùng cùng các điểm không mask trong mỗi pha. Thiếu bộ pha tạo `INCOMPLETE_PHASE_SET`; không thỏa pre.end<ON.start và ON.end<post.start tạo `PHASE_ORDER_INVALID`. Có thêm kiểm I_after yếu, chênh dark, dark cao và `PHASE_REMEASURE` nếu bất kỳ pha REMEASURE. Bộ kiểm pha này không chạy toàn bộ gate frame (ví dụ không có kiểm dark thấp như frame). **Burst 9 cột không có TMP117/TSL telemetry**, nên summary ghi `ADC_PHASE_DIAGNOSTIC_ONLY_NO_TEMPERATURE_TSL_QC`; nó không được đưa vào clean dataset đã đạt toàn bộ QC của luồng frame. Hai phép thu có mục đích khác nhau nhưng đều phục vụ nghiên cứu/lọc tín hiệu Python.

**Source:** `firmware/include/burst_protocol.h`, `firmware/src/main.cpp`, `scripts/capture_mains.py`, `nir_pipeline/mains.py`, `scripts/process_mains.py`. **Mô phỏng:** `process_mains.py --simulate`, có ba hài, Gaussian noise và xung tùy chọn, truth riêng. **Test:** `MainsTests`, `BurstLoggerTests`, `firmware/test/native/burst_test.cpp`; kiểm loại hài, giữ DC/trend, spike mask, từ chối 2/128/300 Hz, gap/NaN/clip, STOP/boot/hash và đường lỗi.

<a id="map-8-2"></a>

### 8.2. Xung nhiễu — SPIKE_CH

**Liên hệ Proposal:** TaskT7 làm sạch outlier. Lỏng dây, ADC hoặc tĩnh điện có thể tạo xung; chỉ nhìn waveform không xác nhận được nguyên nhân. Phần mềm không bảo vệ mạch khỏi hư hỏng ESD.

Luồng frame dùng Hampel 5 điểm/k3, `scale=max(1.4826×MAD, noise_floor_mv)`; noise floor mặc định 0,5 mV. Chạy một lượt, riêng từng kênh trên đoạn liên tục đã qua gate; spike khi độ lệch khỏi median **>k×scale**, bằng ngưỡng chưa bị loại. Một kênh bị `SPIKE_CH:λ` → loại cả frame, giữ nguyên raw.

Điểm đủ cửa sổ năm mẫu có `FULL_CONTEXT`. Ở biên thiếu cửa sổ chuẩn, source vẫn kiểm bằng cửa sổ đối xứng nhỏ hơn nếu còn ít nhất một láng giềng mỗi phía; tại hai đầu đoạn, nếu đoạn có ít nhất ba điểm, dùng median/MAD của cả đoạn. Với đoạn dưới ba điểm không có phép kiểm dự phòng. Các điểm thiếu cửa sổ chuẩn vẫn mang `INSUFFICIENT_CONTEXT`, **kể cả khi phép kiểm dự phòng đã phát hiện spike**; chúng không tăng detection_coverage. Gate fail mang `NOT_EVALUATED`. MA3 sau đó chỉ làm mượt các đoạn KEEP đủ cửa sổ, không thay median hoặc nối qua điểm loại. Test `AlgorithmTests.test_boundary_spikes_are_detected_and_rejected` kiểm xung ở vị trí 0/1/28/29 của nhóm 30 frame.

Nhánh burst phát hiện xung trên residual của mô hình hài để tránh coi hình sin hợp lệ là xung; có kiểm residual toàn burst cho biên trong giả định pha ổn định. Không khẳng định detector bắt mọi burst nhiễu dài hoặc mọi xung ở biên của frame CSV.

**Source:** `signals.py::hampel_mask`, `core.py::detect_group`, `mains.py::harmonic_filter`. **Mô phỏng:** `spike_one`, `spike_three`, `common_mode`, `ratio_change`, `process_mains.py --spike`. **Test:** `AlgorithmTests.test_single_channel_spike_rejects_vector_without_replacement`, `MainsTests.test_spikes_are_masked_without_replacing_raw`.

<a id="map-9"></a>

## 9. Giới hạn áp dụng và kiểm chứng

Các test và luồng mô phỏng đã xác minh được tổng hợp trong [Compare, mục 10](Compare.md#compare-10); lệnh tái tạo và kiểm CI nằm trong Instruct. CI có job unittest/smoke flows và build firmware; kết quả local không chứng minh workflow trên GitHub đã chạy. Native test kiểm logic/hợp đồng qua hardware giả; build chưa xác nhận board/timing/USB/LED thật.

Cảnh báo editor `#include errors detected` gắn tại `#pragma once` không phải mã QC tín hiệu, lỗi cảm biến hoặc bằng chứng firmware đã thất bại khi build. Nó cần được kiểm bằng cấu hình workspace/compiler/include của IntelliSense và kết quả compiler thực. Việc `platformio.ini` nằm trong `firmware/` là hợp lệ; cần chọn đúng project con. Cấu hình `firmware/.vscode/` đã được sinh trên working tree hiện tại nhưng bị ignore và có đường dẫn theo máy, nên không mặc định tồn tại hoặc dùng được trên bản clone khác.

Các điểm cần hồ sơ hoặc thực nghiệm:

- Baseline7,5 mV, cutoff 1900 mV, noise floor 0,5 mV, dòng LED50 mA và các ngưỡng nhóm chưa được xác nhận cho mạch thật. Cần đo dark/noise, kiểm sensor/geometry/timing và đánh giá loại nhầm/bỏ sót trước khi công bố hiệu quả. TMP117 tại giá đỡ không thay mọi nhiệt độ LED/detector/dung dịch.
- Raw frame không có tuổi TSL riêng. Firmware thực hiện integration mới mỗi frame, nhưng độ tươi của CSV nhập ngoài không thể tự chứng thực bằng một cột không tồn tại.
- `--data-source real` và điều kiện cùng mẫu/geometry/drive do người chạy khai báo. CSV không có sidecar vẫn xử lý được; `--validate-only` chỉ kiểm schema/order. Characterization hiện chưa gọi `capture_evidence` như runner, nên cần kiểm hồ sơ capture thật trước fit. SHA-256 không chống sửa đồng thời cả raw và manifest, không chứng minh nguồn vật lý.
- Policy trong `schemas/qc_registry.json` mô tả bù nhiệt có điều kiện bằng model đã characterization; simulation cho TRIAL, real đòi EMPIRICAL. Registry là danh mục cờ/version, không thay điều kiện thực thi trong Python.
- Capture frame kiểm raw-prefix và hash quarantine khi sidecar có mặt; runner không kiểm lại wire hash/byte range. Burst processor kiểm raw hash/status/STOP của `.capture.json` nếu có, không kiểm wire hash. Không có sidecar thì cả hai luồng vẫn có thể xử lý CSV; không có cơ chế bắt buộc provenance toàn bộ file.
- Characterization kiểm metadata cùng điều kiện trong tập fit và lời xác nhận của người chạy; profile không lưu đủ metadata để tự đối chiếu mẫu/geometry/drive của mọi lần áp dụng sau. Các điều kiện cùng mẫu và cùng trạng thái bù phải được quản lý trong quy trình thí nghiệm.
- `simulate_temperature_calibration()` thay ON theo mô hình nhiệt và nhiễu 0,1 mV sau bước sinh chung, không lượng tử ON lần nữa; nó cũng không tính lại timestamp ISO/host sau khi đổi order/device time. Vì vậy không dùng fixture này để chứng minh lượng tử ADC hoặc tương quan giờ thiết bị–host.
- Lọc hữu hạn context không bắt mọi xung/burst dài hoặc mọi nguyên nhân suy giảm. Cờ QC là điều kiện đáng xem xét theo mô hình, không phải chẩn đoán duy nhất nguyên nhân, không phải chứng nhận độ chính xác glucose hoặc lâm sàng.

Các kết luận triển khai trong tài liệu này dựa trên source/test của repository. Nhánh hiện tại dùng hồi quy hài trong `mains.py`, không gọi `scipy.signal.iirnotch`; thông số điện/đáp ứng cảm biến vẫn cần đối chiếu datasheet đúng linh kiện và phép đo mạch thật trước khi chốt phần cứng.
