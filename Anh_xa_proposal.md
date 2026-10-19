# Ánh xạ bảy tình huống của đề cương với source hiện tại

Đối chiếu working tree ngày **19/10/2026**. Phần mềm Python `3.1.0`, firmware `nir-stage1-3.1.0`, config mặc định `3.1.0-mapping-trial`; các ngưỡng vẫn **PROVISIONAL**, phần cứng **UNVERIFIED**. Tài liệu giữ nội dung liên hệ đề cương của bản ánh xạ trước, đồng thời sửa tên tham số, điều kiện biên và phạm vi kết luận theo mã đang có.

Repository không chứa bản Proposal gốc. Các số mục/Bảng/Task dưới đây được giữ từ bản ánh xạ được cung cấp, **chưa được xác minh độc lập với đề cương gốc**; không trình bày chúng như trích dẫn nguyên văn đã kiểm chứng. Hành vi phần mềm được đối chiếu trực tiếp với source và test. Quy tắc đầy đủ xem [Map.md](Map.md), cách chạy xem [Instruct.md](Instruct.md), kết quả kiểm thử xem [Compare.md](Compare.md#compare-10-2), cây source xem [Struct.md](Struct.md).

Tên tình huống gợi ý nguyên nhân có thể xảy ra. Cờ QC chỉ xác định điều kiện tín hiệu không đạt, không chứng minh duy nhất nguyên nhân là đứt dây, bọt, vết bẩn hay tĩnh điện. Một kênh lỗi vật lý hoặc spike sẽ loại toàn bộ vector frame ba kênh.

Về môi trường phát triển, [Project_CE.code-workspace](Project_CE.code-workspace) hiện khai báo cả gốc repository và project con `firmware/`, nơi chứa `platformio.ini`. Chẩn đoán includePath ở dòng `#pragma once` của editor thuộc cấu hình IntelliSense, không phải một trong bảy lỗi tín hiệu dưới đây. Cách mở workspace/rebuild index được hướng dẫn tại [Instruct, mục 8.1](Instruct.md#instruct-8-1); không cần chuyển file INI để thực hiện ánh xạ hoặc chạy pipeline hiện tại.

## Nhóm 1: tín hiệu không đủ điều kiện sử dụng

### 1. Đứt dây hoặc tín hiệu quá yếu — `WEAK_SIGNAL:λ`

**Liên hệ đề cương được lưu:** Bảng 1/mục 3.1 và Bảng 9/mục 3.11 về driver LED bật/tắt tuần tự; mục 2.1.2 về cường độ truyền qua dương trong mô hình Beer–Lambert.

**Triển khai hiện tại:** [core.py::physical_gate](nir_pipeline/core.py) tính theo từng kênh:

```text
Dλ = (Sλ_dark_pre + Sλ_dark_post)/2
Iλ = Sλ_on − Dλ
WEAK_SIGNAL nếu Iλ <= 0 hoặc Iλ < channels.λ.weak_min_mv
```

Mặc định `weak_min_mv=5,0 mV`: I=4,99 mV bị loại, I=5 mV qua điều kiện yếu. Đây là điện áp sau trừ nền, không phải riêng điện áp ON. Gate chạy trước bù nhiệt/Hampel/MA; không tăng hoặc thay số để cứu tín hiệu yếu.

GPIO LED mặc định trong [board_config.h](firmware/include/board_config.h): 850 nm→47, 940 nm→21, 1050 nm→48; SDA/SCL→11/12. Đây là gán chân đề xuất chưa được xác minh trên Yolo UNO. GPIO điều khiển driver, không cấp dòng LED trực tiếp. Mất LED/dây/ánh sáng có thể làm I thấp, nhưng phần mềm không phân biệt được các nguyên nhân này chỉ bằng cờ.

**Mô phỏng/kiểm thử:** scenario `weak`; `GateTests.test_zero_negative_and_min_boundary` và `MappingTests.test_temperature_model_boundaries_and_hard_gate`. Core hiện không tính logarit, I0 hoặc độ hấp thụ Beer–Lambert; công thức quang học là bối cảnh của đề cương.

### 2. Bão hòa — `SATURATION:λ` hoặc `SATURATION`

**Liên hệ đề cương được lưu:** mục 3.9 về headroom đầu ra OPT101 và ngưỡng phần mềm dưới vùng clipping. Không dùng số điện áp output-high tham khảo làm kết quả đo clipping của mạch thực.

**Triển khai hiện tại:** `physical_gate()` kiểm mọi pha ON/dark-pre/dark-post. Bất kỳ pha nào ≥`channels.λ.saturation_mv` hoặc ≥`pga_mv` đều loại frame. Mặc định cutoff 1900 mV, PGA một phía 2048 mV (dải ±2048 mV). Đúng 1900 mV bị loại; 1899,99 mV chưa vượt gate này. Tên tham số thực là `saturation_mv`, không có biến `S_MAX_CUTOFF` trong core hiện tại.

TSL CH0 hoặc CH1≥36863 counts cũng tạo `SATURATION` không hậu tố kênh NIR. Gate không dùng tín hiệu sau trừ nền để che một pha raw đã bão hòa. Dark âm hoặc D thấp hơn baseline quá 3 mV tạo `INVALID_OPTICAL:λ` riêng; với baseline 7,5 mV, D<4,5 mV bị loại.

Nhánh ADC burst từ chối điện áp âm hoặc raw≥min(PGA, cutoff kênh), không phục hồi clipping bằng hồi quy hài.

**Mô phỏng/kiểm thử:** `saturation`; `MappingTests.test_saturation_at_cutoff_in_any_raw_phase`, `GateTests.test_abnormally_low_dark_is_rejected`, `MainsTests.test_saturation_cannot_be_repaired_by_harmonic_filter`. Chi tiết [Map, mục 6.2](Map.md#map-6-2).

### 3. Rò ánh sáng môi trường — `AMBIENT_LEAK`, có bằng chứng riêng

**Liên hệ đề cương được lưu:** mục 5.1.2 về hộp che sáng và mục 3.9 về phép đo LED tắt của OPT101, phối hợp TSL2591 giám sát môi trường.

**Triển khai hiện tại:** ba điều kiện khác nhau được giữ rõ đơn vị:

- `Dλ−dark_baseline_mv>dark_excess_mv`: tạo `DARK_EXCESS:λ` và `AMBIENT_LEAK:λ`. Mặc định baseline 7,5 mV, mức vượt 3 mV; D=10,5 mV chưa vượt, D>10,5 mV vượt.
- `|dark_post−dark_pre|>dark_drift_mv` (mặc định 3 mV): tạo `DARK_DRIFT:λ`. Đây là nền biến động giữa pha, không tự đồng nghĩa hở nắp.
- `TSL_CH0−12>80 counts`, `TSL_CH1−4>50 counts` hoặc `lux>0,2`: tạo `AMBIENT_EXCESS` và `AMBIENT_LEAK`. Đúng các ngưỡng chưa vượt; status/lux âm/bão hòa được kiểm riêng.

7,5 mV là baseline thử trong config, không phải offset cố định của mọi OPT101. Không lấy lux trừ mV. Một nguồn offset khác cũng có thể tạo cờ nghi rò sáng. Tên cũ “AMBIENT_EXCESS=3 mV” phải hiểu là `channels.λ.dark_excess_mv`; `AMBIENT_EXCESS` hiện tại là cờ của TSL với counts/lux.

**Mô phỏng/kiểm thử:** `ambient_constant`, `dark_drift`, `ambient_light`; `MappingTests.test_ambient_leak_keeps_dimensional_evidence`, `GateTests.test_dark_drift_vs_absolute_excess`, `test_ambient_threshold_equal`. Chi tiết [Map, mục 6.3](Map.md#map-6-3).

## Nhóm 2: sai lệch mức đo và độ ổn định

### 4. Bọt khí hoặc vết bẩn — `TREND:λ`, QC nhóm và đối chứng sạch

**Liên hệ đề cương được lưu:** mục 5.1.2 yêu cầu loại bọt và vệ sinh cuvette; mục 2.1.3 về phép đo truyền qua. Các kiểm tra phần mềm bổ sung cho thao tác chuẩn bị mẫu.

**Biến thiên trong nhóm:** [core.py::summarize_group](nir_pipeline/core.py) dùng I_input chưa làm mượt, trên frame qua gate trước Hampel. Trend là giá trị lớn hơn giữa độ dịch chuyển theo Theil–Sen và chênh median một phần ba đầu/cuối, chia scale mức tín hiệu. Vượt 2% tạo `TREND:λ`, đo lại nhóm. `UNSTABLE_GROUP:λ` chỉ xuất khi **CV raw>2% đồng thời SD raw>noise_floor_mv**, mặc định 0,5 mV. Mean/SD/CV luôn dùng I raw của frame KEEP, kể cả khi detector/lọc dùng I đã bù nhiệt.

**Suy giảm đã ổn định từ đầu:** trend/CV không đủ phát hiện mọi vết bẩn. Khi `optical_reference.enabled=true`, so median I_input của frame KEEP với baseline sạch theo kênh. Lệch tương đối>2% tạo `OPTICAL_BASELINE_DEVIATION:λ`, nhóm `REMEASURE`; code có dung sai `np.isclose` rất nhỏ tại biên. Mặc định chưa bật, frame có cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED`.

Baseline phải cùng mẫu/nồng độ/cuvette/geometry/LED drive/trạng thái bù nhiệt. CLI [characterize_signal.py](scripts/characterize_signal.py) với `--mode optical-reference --same-optical-sample` tạo baseline từ **một** nhóm sạch ACCEPTED. Mã kiểm metadata tập fit và lời khai của người vận hành; không tự xác thực điều kiện vật lý hay metadata của mọi lần áp dụng sau.

**Mô phỏng/kiểm thử:** `step_motion`, `led_drift`, `bubble_step`, `bubble_transient`, `dirty_cuvette`; `--fixed-optics` giữ mức danh định để đối chiếu. `MappingTests.test_constant_attenuation_needs_clean_reference`, `test_new_bubble_and_dirty_simulations`, `test_optical_baseline_characterization`. Chi tiết công thức [Map, mục 5.3](Map.md#map-5-3) và [7.1](Map.md#map-7-1).

### 5. Lệch/trôi nhiệt độ — gate, `TEMP_TREND` và model bù

**Liên hệ đề cương được lưu:** mục 3.8 về TMP117 và tác động nhiệt lên LED/detector/mẫu; các tham khảo [7]/[8] trong bản ánh xạ cũ đề cập bù nhiệt nhưng chưa có tài liệu gốc trong repository để kiểm chứng. Không suy ra hệ số thực nghiệm từ các số tham khảo đó.

**Gate bắt buộc:** TMP status khác OK→`SENSOR_FAULT`; age>1000 ms→`TEMP_STALE`; ngoài 15–40 °C hoặc lệch 25 °C hơn 1 °C→`TEMP_OUT_OF_RANGE`. Với default, 24–26 °C qua gate nhiệt; đúng tuổi 1000 ms chưa stale. Độ lớn dốc Theil–Sen nhiệt>0,05 °C/s trên frame qua gate→`TEMP_TREND`, nhóm REMEASURE.

**Bù có điều kiện:**

```text
I_corrected,λ = I_raw,λ / (1 + alpha_λ × (T−T_ref))
```

Mặc định tắt, alpha config bằng 0 và model UNAVAILABLE. Khi bật, model phải được characterization, mẫu số dương và T trong khoảng model; ngoài khoảng tạo `TEMP_MODEL_OUT_OF_RANGE`. Không dùng bù để cứu input đã fail gate. I raw vẫn giữ nguyên; detector/trend quang/lọc/đối chứng dùng I_input đã bù nếu áp dụng thành công.

Fit nhiệt cần ≥3 nhóm ACCEPTED ở ≥3 nhiệt độ khác nhau, span≥0,5 °C, bao quanh T_ref và cùng optics/nồng độ; CLI yêu cầu `--same-optical-sample`. Fit nhiệt trước đối chứng quang. Fixture `ALPHA_TRIAL` trong [simulation.py](nir_pipeline/simulation.py) là 0,003/0,004/0,005 1/°C cho 850/940/1050, chỉ là số tổng hợp kiểm thuật toán. Chạy real khi model bật đòi EMPIRICAL có hash nguồn; TRIAL chỉ dùng cho simulation. EMPIRICAL là trạng thái fit từ dữ liệu được người chạy khai báo real, chưa phải kiểm định độc lập.

**Mô phỏng/kiểm thử:** `temp_trend`, `temperature_shift`, `temperature_high`, `sensor_stale`, fixture `--temperature-calibration`; các test `MappingTests.test_temperature_*` và `test_trial_models_cannot_be_used_as_real_calibration`. Chi tiết [Map, mục 7.2](Map.md#map-7-2).

## Nhóm 3: nhiễu tuần hoàn và xung

### 6. Nhiễu 50/100/150 Hz — nhánh ADC burst, `LIGHT_NOISE`

**Liên hệ đề cương được lưu:** mục 3.9 giám sát ánh sáng nền và Task T7/Bảng 12 về xử lý/lọc tín hiệu. Đây là mục tiêu xử lý, không phải bằng chứng mọi thành phần tuần hoàn đều đến từ đèn điện.

**Giới hạn frame thường:** cadence 500 ms (~2 Hz/kênh) không đủ nhận dạng riêng các thành phần 50/100/150 Hz. Frame luôn có cảnh báo `MAINS_NOT_IDENTIFIABLE_FROM_FRAME_CSV`; MA3 không được công bố là đã loại riêng nhiễu điện lưới từ CSV này.

**Nhánh đã triển khai:** [burst_protocol.h](firmware/include/burst_protocol.h) và [capture_mains.py](scripts/capture_mains.py) thu từng conversion ADS1115 860 SPS, N=128–2000/pha, period yêu cầu 2000–3000 µs. CSV burst có 9 cột và timestamp đọc thực `dev_ts_us`; firmware không lọc/average. Python [mains.py](nir_pipeline/mains.py) fit DC+trend tuyến tính+sin/cos ở fundamental và hai hài, mặc định 50/100/150 Hz, rồi chỉ trừ phần tuần hoàn. Có mask spike residual và refit một lần.

Dữ liệu phải qua kiểm Nyquist theo max(dt), jitter/gap≤20%, đủ 10 chu kỳ mặc định, clock/hạng mô hình/clipping. `LIGHT_NOISE` khi periodic RMS/max(|mean sau lọc|,1 mV)>2%; cờ này riêng lẻ vẫn cho FILTERED. Residual RMS>max(2%×|mean sau lọc|, noise_floor nhỏ nhất ba kênh) hoặc trend>2% yêu cầu thu lại. Điều kiện số đầy đủ ở [Map, mục 8.1](Map.md#map-8-1).

Burst thiếu TMP117/TSL telemetry, chỉ là chẩn đoán pha ADC. Bộ dark-pre/ON/post đầy đủ và đúng thứ tự mới có I trước/sau lọc và kiểm pha; quyết định `ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC` không phải kết quả đạt toàn bộ QC frame. Các cờ LIGHT_NOISE/residual/pha thuộc nhánh burst, không phải toàn bộ danh mục frame trong QC registry.

**Mô phỏng/kiểm thử:** `process_mains.py --simulate --spike`; `MainsTests`, `BurstLoggerTests`, native `burst_test.cpp`. Build/native test chưa xác minh cadence, USB hoặc trạng thái LED trên board thật.

### 7. Xung bất thường — `SPIKE_CH:λ`

**Liên hệ đề cương được lưu:** Task T7 xử lý outlier trước phân tích tiếp theo. Lỏng dây, nhiễu ADC hoặc tĩnh điện chỉ là các nguyên nhân có thể; phần mềm không chẩn đoán hay bảo vệ mạch khỏi ESD.

**Triển khai frame:** [signals.py::hampel_mask](nir_pipeline/signals.py) dùng median/MAD, `scale=max(1.4826×MAD, noise_floor_mv)` với default noise floor 0,5 mV, cửa sổ 5, k=3. Chỉ flag khi độ lệch>k×scale, kiểm từng kênh trên đoạn liên tục qua gate, một lượt không thay raw. Một kênh spike loại cả frame; MA3 chạy sau đó trên đoạn KEEP đủ cửa sổ, không nội suy qua chỗ loại.

Biên thiếu cửa sổ 5 vẫn được kiểm dự phòng: cửa sổ đối xứng nhỏ hơn nếu có thể, hoặc median/MAD cả đoạn tại hai đầu khi đoạn≥3 điểm. Điểm đó vẫn `INSUFFICIENT_CONTEXT` và không tăng coverage đủ cửa sổ; đoạn<3 không được kiểm dự phòng. Không đồng nhất thiếu full context với hoàn toàn chưa kiểm spike. QC nhóm yêu cầu coverage≥50% mặc định; không phải mọi frame biên đều tự bị loại.

Nhánh burst cũng kiểm residual toàn burst để hỗ trợ phát hiện xung ở biên trong giả định pha gần ổn định. Mask chỉ để loại điểm khỏi fit/output, không biến giá trị median thành quan sát thật.

**Mô phỏng/kiểm thử:** `spike_one`, `spike_three`, `common_mode`, `ratio_change`, burst `--spike`; `AlgorithmTests.test_single_channel_spike_rejects_vector_without_replacement`, `test_boundary_spikes_are_detected_and_rejected`, `MainsTests.test_spikes_are_masked_without_replacing_raw`. Giới hạn [Map, mục 8.2](Map.md#map-8-2).

## Điều kiện sử dụng kết quả

`frame_decision=KEEP` chưa đủ để vào `clean_dataset.csv`: frame phải có kết quả lọc ở cả ba kênh và nhóm ACCEPTED. Nhóm còn kiểm số valid/filtered, tỷ lệ loại, coverage, invalid record, CV/trend/nhiệt và đối chứng nếu bật. Không có kiểm phần mềm nào ở đây chứng nhận độ chính xác glucose, hiệu quả lâm sàng hoặc phần cứng đã hiệu chuẩn.

Bản đối chiếu chi tiết về schema, config, công thức QC, provenance và các giới hạn thực thi được tập trung tại [Map.md](Map.md). Mọi thay đổi source sau ngày rà soát cần chạy lại test và cập nhật đồng thời các tài liệu liên quan.
