# Quy chuẩn kỹ thuật, thuật toán và ánh xạ đề cương (Technical Specifications & Mapping)

<a id="spec-1"></a>
<a id="map-1"></a>

## 1. Phạm vi, phiên bản và quy ước

Tài liệu này là quy chuẩn kỹ thuật toàn diện của dự án **Project_CE** (cập nhật theo working tree ngày **19/10/2026**). Tài liệu hợp nhất các yêu cầu kỹ thuật, thuật toán xử lý tín hiệu, công thức toán học, ngưỡng biên, và đối chiếu 7 tình huống lỗi vật lý với đề cương nghiên cứu (Proposal).

- **Phiên bản hệ thống:** Phần mềm Python `3.1.0`, Firmware `nir-stage1-3.1.0`, Cấu hình mặc định `3.1.0-mapping-trial`, QC Registry `3.1.0`.
- **Hợp đồng dữ liệu:** Giao thức frame CSV `v2` (33 cột firmware + 1 cột host = 34 cột) và giao thức ADC Burst `1` (9 cột) là hai luồng tách biệt.
- **Trạng thái kỹ thuật:** Cấu hình mang trạng thái **`PROVISIONAL`** (ngưỡng thử nghiệm), phần cứng mang nhãn **`UNVERIFIED`** (chưa kiểm định độc lập). Bù nhiệt và đối chứng quang mặc định tắt.
- **Tài liệu liên quan:**
  - Cẩm nang cài đặt và vận hành: [MANUAL.md](MANUAL.md)
  - Kiến trúc mã nguồn và hợp đồng: [ARCHITECTURE.md](ARCHITECTURE.md)
  - Báo cáo kiểm toán lịch sử: [archive/AUDIT_09b0351.md](archive/AUDIT_09b0351.md)

> [!NOTE]
> Repository không chứa văn bản Proposal gốc. Các số mục/Bảng/Task được lưu lại từ tài liệu đối chiếu nội bộ nhằm phục vụ việc kiểm thử và nghiệm thu khoa học, không xem là trích dẫn nguyên văn đã công chứng. Tên cũ `S_MAX_CUTOFF` tương ứng với `channels.<λ>.saturation_mv`; `AMBIENT_EXCESS=3 mV` tương ứng `channels.<λ>.dark_excess_mv`.

---

<a id="spec-2"></a>
<a id="map-2"></a>

## 2. Yêu cầu 1 — Lựa chọn thuật toán xử lý tín hiệu

Đối với bài toán đo mức quang học gần ổn định theo thời gian (quasi-stationary signal):
- **Chu trình bắt buộc:** `Trừ nền tối (Dark Subtraction) -> Cổng vật lý (Physical Gate) -> Bù nhiệt (nếu đủ điều kiện) -> Mặt nạ ngoại lai (Hampel Mask 5, k=3) -> Lọc làm mượt (MA3 trên từng đoạn liên tục)`.
- **Đánh giá cụm (Group QC):** Luôn sử dụng dữ liệu chưa làm mượt; việc làm mượt không cứu được các nhóm vi phạm chỉ số ổn định.
- **So sánh bộ lọc:** Savitzky–Golay (SG5 bậc 2) và `none` được duy trì để đối chứng bằng CLI [scripts/compare_filters.py](../scripts/compare_filters.py). Trên tín hiệu mô phỏng có nhiễu dừng, MA3 đạt RMSE tối ưu so với latent truth (xem số liệu tại [AUDIT_09b0351.md](archive/AUDIT_09b0351.md)).
- **Nhiễu tần số cao (Mains noise):** Xử lý bằng hồi quy điều hòa (Harmonic Regression) trên tập dữ liệu ADC Burst tốc độ cao, không dùng bộ lọc IIR notch trên chuỗi frame 2 Hz.

**Mã nguồn & Kiểm thử:** [core.py](../nir_pipeline/core.py), [signals.py](../nir_pipeline/signals.py), [scripts/compare_filters.py](../scripts/compare_filters.py); `IntegrationTests.test_compare_common_support_and_reduces_stationary_noise`.

---

<a id="spec-3"></a>
<a id="map-3"></a>

## 3. Yêu cầu 2 — Mô phỏng và xử lý dữ liệu sau firmware

Pipeline Python xử lý dữ liệu theo cùng một hợp đồng thống nhất cho cả dữ liệu thật và dữ liệu mô phỏng:
- **Dữ liệu thật:** Thu từ `firmware/src/main.cpp` qua `serial_logger.py` tạo frame v2 (34 cột, gồm timestamp UTC của host).
- **Dữ liệu mô phỏng:** Tạo bởi [generate_fake_data.py](../generate_fake_data.py) gọi [simulation.py](../nir_pipeline/simulation.py). Dữ liệu thật ngầm định (latent truth) được lưu tách biệt; pipeline runner tuyệt đối không đọc latent truth để đưa ra quyết định QC (`IntegrationTests.test_simulation_repeatable_and_truth_never_consumed`).
- **19 Kịch bản mô phỏng lỗi vật lý:**
  1. `stable`: Mức gần hằng có nhiễu Gaussian dừng.
  2. `spike_one`, `spike_three`: Xung đột biến 30 mV tại kênh 940 nm hoặc cả 3 kênh.
  3. `common_mode`, `ratio_change`: Nhiễu xung đồng pha hoặc đổi tỷ lệ kênh 850 nm.
  4. `step_motion`, `led_drift`: Bước nhảy mức 10% hoặc trôi nguồn phát 8%.
  5. `ambient_constant`, `dark_drift`, `ambient_light`: Nền cao, trôi giữa các pha, hoặc cảm biến TSL vượt ngưỡng counts/lux.
  6. `weak`, `saturation`: Tín hiệu yếu (I ≈ 1 mV) hoặc bão hòa quang (ON ≥ 1900 mV).
  7. `temp_trend`, `temperature_shift`: Trôi dốc nhiệt độ hoặc dịch chuyển nhiệt.
  8. `temperature_high`, `sensor_stale`: Lỗi ngoài dải nhiệt hoặc cảm biến TMP117 quá hạn (age > 1000 ms).
  9. `bubble_step`, `bubble_transient`, `dirty_cuvette`: Sụt mức do bọt khí tạm thời hoặc vết bẩn cuvette cố định (-15%).
  10. `--temperature-calibration`: Fixture 5 bậc nhiệt độ ổn định để phục vụ characterization.

---

<a id="spec-4"></a>
<a id="map-4"></a>

## 4. Yêu cầu 3 — Lọc nhiễu và bảo tồn tính toàn vẹn dữ liệu

- **Nguyên tắc phân đoạn liên tục:** Hàm `signals.py::filter_segments` chia chuỗi dữ liệu thành các đoạn liên tục. Điểm chia xuất hiện khi: có frame bị loại, có bước nhảy chỉ số dòng (source-line gap), có bước nhảy số thứ tự (order gap), hoặc khoảng cách thời gian vượt ngoài khoảng $500 \pm 50$ ms. Tuyệt đối không lọc xuyên phiên đo (session), chu kỳ khởi động (boot), hoặc ranh giới nhóm mẫu.
- **Bảo tồn dữ liệu thô:** Bộ lọc MA/SG chỉ áp dụng trên các đoạn có đủ độ dài cửa sổ thật. Không thực hiện nội suy (interpolation) hoặc điền số 0 vào các vị trí thiếu dữ liệu.
- **Thống kê độc lập:** Mean/SD/CV luôn tính trên giá trị $I_{raw}$ của các frame `KEEP`; giá trị trung bình sau lọc được ghi vào cột riêng.

---

<a id="spec-5"></a>
<a id="map-5"></a>

## 5. Yêu cầu 4 & 5 — Điều kiện loại bỏ và tiêu chuẩn kiểm soát chất lượng (QC)

<a id="map-5-1"></a>

### 5.1. Kiểm tra mức bản ghi (Record Level) & Cảm biến
- **Cấu trúc CSV:** Sai header khiến từ chối toàn bộ file; dòng thiếu/thừa trường, chứa NaN/Inf, sai kiểu integer/UTC/ID, trùng lặp ID, hoặc đảo chiều đồng hồ thiết bị đều bị đưa vào khu vực cách ly (`invalid_records.csv`).
- **Cấu hình phần cứng:** Sai lệch PGA, version config, hoặc thông số TSL $\rightarrow$ `CONFIG_MISMATCH`.
- **Trạng thái cảm biến:** TMP117/TSL2591 trả mã khác OK hoặc lux âm $\rightarrow$ `SENSOR_FAULT`. Cảm biến TSL có kênh CH0 hoặc CH1 $\ge 36863$ counts $\rightarrow$ `SATURATION`.

<a id="map-5-3"></a>

### 5.2. Công thức kiểm soát chất lượng cụm đo (Group QC)
Một nhóm đo liên tiếp được định danh bởi `group_id = session:boot:sample:first_order`. Nhóm được gán quyết định `ACCEPTED` chỉ khi thỏa mãn đồng thời:
1. **Số lượng mẫu hợp lệ:** Số frame hợp lệ $n_{valid} \ge 8$ (mặc định) và số frame lọc được $n_{filtered} \ge 3$.
2. **Tỷ lệ loại bỏ:** $reject\_fraction = (n_{raw} - n_{valid}) / n_{raw} \le 20\%$.
3. **Độ bao phủ cửa sổ Hampel:** $coverage \ge 50\%$ (tỷ lệ frame có đủ ngữ cảnh cửa sổ 5 điểm).
4. **Độ ổn định phương sai:** Hệ số biến thiên $CV \le 2.0\%$ **HOẶC** độ lệch chuẩn $SD \le noise\_floor$ (mặc định 0.5 mV). Quy tắc kép này giúp tránh loại nhầm nhóm có tín hiệu thấp khi $SD$ đã nằm sát sàn nhiễu.
5. **Xu thế quang học (Optical Trend):** Trên các frame qua gate trước khi mask Hampel:
   $$\text{Trend} = \frac{\max\left(|\text{TheilSen}(x, t)| \cdot \Delta t, \; |\text{median}(x_{cuối}) - \text{median}(x_{đầu})|\right)}{\max(|\text{median}(x)|, \; weak\_min\_mv)} \le 2.0\%$$
6. **Độ trôi dốc nhiệt độ:** $|\text{TheilSen}(T, t)| \le 0.05 \text{ }^\circ\text{C/s}$.
7. **Lệch đối chứng quang (khi bật):** $|\text{median}(I_{input}) / \text{baseline} - 1| \le 2.0\%$.

Nếu bất kỳ điều kiện nào bị vi phạm, cả nhóm chuyển sang trạng thái `REMEASURE` và không được đưa vào `clean_dataset.csv`.

---

<a id="spec-6"></a>
<a id="map-6"></a>

## 6. Nhóm 1: Tín hiệu không đủ điều kiện sử dụng (Tình huống 1 - 3)

<a id="map-6-1"></a>

### 6.1. Tình huống 1: Đứt dây hoặc tín hiệu quá yếu — `WEAK_SIGNAL:λ`
- **Liên hệ đề cương:** Bảng 1/Mục 3.1 & Bảng 9/Mục 3.11 về driver LED bật/tắt tuần tự; Mục 2.1.2 về cường độ truyền qua dương trong mô hình Beer–Lambert.
- **Công thức tính toán:** Với từng bước sóng $\lambda \in \{850, 940, 1050\}$ nm:
  $$D_\lambda = \frac{S_{\lambda, dark\_pre} + S_{\lambda, dark\_post}}{2}$$
  $$I_\lambda = S_{\lambda, on} - D_\lambda$$
  $$\text{Loại frame nếu } I_\lambda \le 0 \quad \text{hoặc} \quad I_\lambda < weak\_min\_mv \text{ (mặc định } 5.0\text{ mV)}$$
- **Nguyên tắc:** Ngưỡng áp dụng trên điện áp sau trừ nền $I_\lambda$, không phải trên điện áp thô $S_{on}$. Một kênh vi phạm sẽ loại bỏ toàn bộ vector frame 3 kênh. Cổng vật lý chạy trước mọi bộ lọc; không tăng số để "cứu" tín hiệu yếu.
- **Mã nguồn & Test:** `core.py::physical_gate`; scenario `weak`; test `GateTests.test_zero_negative_and_min_boundary`.

<a id="map-6-2"></a>

### 6.2. Tình huống 2: Bão hòa tín hiệu — `SATURATION:λ` hoặc `SATURATION`
- **Liên hệ đề cương:** Mục 3.9 về headroom đầu ra của OPT101 và ADC.
- **Quy tắc kiểm tra:**
  - Bất kỳ pha thô nào ($S_{on}, S_{dark\_pre}, S_{dark\_post}$) $\ge saturation\_mv$ (mặc định $1900.0$ mV) hoặc $\ge pga\_mv$ ($2048$ mV) $\rightarrow$ Loại frame ngay lập tức.
  - Cảm biến TSL2591 có kênh CH0 hoặc CH1 $\ge 36863$ counts $\rightarrow$ Gán cờ `SATURATION`.
  - Giá trị dark âm hoặc thấp hơn baseline quá mức ($D_\lambda < dark\_baseline\_mv - dark\_excess\_mv$, mặc định $7.5 - 3.0 = 4.5$ mV) $\rightarrow$ Gán `INVALID_OPTICAL:λ`.
- **Nguyên tắc:** Kiểm tra điện áp thô trước khi trừ nền. Không che giấu hiện tượng clipping bằng phép trừ nền.
- **Mã nguồn & Test:** `core.py::physical_gate`, `mains.py::process_bursts`; scenario `saturation`; test `MappingTests.test_saturation_at_cutoff_in_any_raw_phase`.

<a id="map-6-3"></a>

### 6.3. Tình huống 3: Rò ánh sáng môi trường — `AMBIENT_LEAK`
- **Liên hệ đề cương:** Mục 5.1.2 về buồng đo che sáng; Mục 3.9 về kết hợp phép đo OPT101 LED-tắt và cảm biến TSL2591.
- **Ba điều kiện nhận diện độc lập (giữ nguyên đơn vị vật lý):**
  1. $D_\lambda - dark\_baseline\_mv > dark\_excess\_mv$ (mặc định $7.5 + 3.0 = 10.5$ mV) $\rightarrow$ Gán cờ `DARK_EXCESS:λ` và `AMBIENT_LEAK:λ`.
  2. $|S_{dark\_post} - S_{dark\_pre}| > dark\_drift\_mv$ (mặc định $3.0$ mV) $\rightarrow$ Gán cờ `DARK_DRIFT:λ` (nền biến động giữa 2 pha).
  3. Cảm biến môi trường TSL: $(\text{CH0} - 12 > 80 \text{ counts})$ hoặc $(\text{CH1} - 4 > 50 \text{ counts})$ hoặc $(\text{lux} > 0.2)$ $\rightarrow$ Gán `AMBIENT_EXCESS` và `AMBIENT_LEAK`.
- **Nguyên tắc:** Giữ riêng đơn vị, không lấy lux trừ mV. Cờ rò sáng biểu thị nghi ngờ điều kiện môi trường vi phạm, loại frame trước khi lọc.
- **Mã nguồn & Test:** `core.py::physical_gate`; scenario `ambient_constant`, `dark_drift`, `ambient_light`; test `GateTests.test_dark_drift_vs_absolute_excess`.

---

<a id="spec-7"></a>
<a id="map-7"></a>

## 7. Nhóm 2: Sai lệch mức đo và độ ổn định (Tình huống 4 - 5)

<a id="map-7-1"></a>

### 7.1. Tình huống 4: Bọt khí hoặc vết bẩn cuvette — `TREND:λ` và Đối chứng quang
- **Liên hệ đề cương:** Mục 5.1.2 về chuẩn bị mẫu, loại bọt và vệ sinh cuvette; Mục 2.1.3 về phép đo truyền qua.
- **Phát hiện biến thiên trong cụm (Bọt khí di chuyển/nổi lên):**
  - Sử dụng chuỗi $I_{input}$ chưa làm mượt.
  - Nếu Trend $> 2.0\%$ hoặc $(CV > 2.0\% \text{ và } SD > 0.5\text{ mV}) \rightarrow$ Gán `TREND:λ` hoặc `UNSTABLE_GROUP:λ`, đánh dấu cụm đo cần đo lại (`REMEASURE`).
- **Phát hiện suy giảm ổn định ngay từ đầu (Vết bẩn cuvette cố định):**
  - Hiện tượng vết bẩn cố định không tạo ra trend biến thiên. Do đó, kích hoạt profile đối chứng quang (`optical_reference.enabled = true`).
  - So sánh giá trị trung vị $\text{median}(I_{input})$ của cụm với baseline sạch đã chuẩn hóa theo kênh. Nếu độ lệch tương đối $> 2.0\% \rightarrow$ Gán cờ `OPTICAL_BASELINE_DEVIATION:λ`.
- **Tạo baseline:** Dùng lệnh `scripts/characterize_signal.py --mode optical-reference --same-optical-sample` trên một cụm mẫu sạch đạt `ACCEPTED`.
- **Mã nguồn & Test:** `core.py::summarize_group`, `models.py::characterize`; scenario `bubble_step`, `bubble_transient`, `dirty_cuvette`; test `MappingTests.test_constant_attenuation_needs_clean_reference`.

<a id="map-7-2"></a>

### 7.2. Tình huống 5: Lệch/Trôi nhiệt độ — Cổng cứng & Mô hình bù nhiệt
- **Liên hệ đề cương:** Mục 3.8 về cảm biến TMP117 và ảnh hưởng nhiệt độ lên LED/photodiode/mẫu.
- **Cổng cứng bắt buộc (Hard Gate):**
  - Trạng thái TMP117 $\neq$ OK $\rightarrow$ `SENSOR_FAULT`.
  - Tuổi dữ liệu nhiệt $> 1000$ ms $\rightarrow$ `TEMP_STALE`.
  - Nhiệt độ nằm ngoài dải $[15.0, 40.0] \text{ }^\circ\text{C}$ hoặc $|T - 25.0 \text{ }^\circ\text{C}| > 1.0 \text{ }^\circ\text{C} \rightarrow$ `TEMP_OUT_OF_RANGE`.
  - Độ dốc nhiệt $|\text{TheilSen}(T, t)| > 0.05 \text{ }^\circ\text{C/s} \rightarrow$ Gán `TEMP_TREND`, chuyển cụm sang `REMEASURE`.
- **Mô hình bù nhiệt có điều kiện:**
  $$I_{corrected,\lambda} = \frac{I_{raw,\lambda}}{1 + \alpha_\lambda \cdot (T - T_{ref})}$$
  - Mặc định tắt ($\alpha = 0$, status `UNAVAILABLE`).
  - Khi bật, mô hình phải được characterization thực nghiệm từ $\ge 3$ cụm đo ở $\ge 3$ nhiệt độ khác nhau (span $\ge 0.5 \text{ }^\circ\text{C}$). Dữ liệu thật bắt buộc dùng profile `EMPIRICAL` kèm mã SHA-256 nguồn; profile `TRIAL` chỉ dùng cho simulation.
  - Bù nhiệt không dùng để cứu các frame đã vi phạm cổng cứng.
- **Mã nguồn & Test:** `core.py::physical_gate`, `models.py::characterize`; scenario `temp_trend`, `temperature_high`; test `MappingTests.test_temperature_*`.

---

<a id="spec-8"></a>
<a id="map-8"></a>

## 8. Nhóm 3: Nhiễu tuần hoàn và xung đột biến (Tình huống 6 - 7)

<a id="map-8-1"></a>

### 8.1. Tình huống 6: Nhiễu điện lưới 50/100/150 Hz — Nhánh ADC Burst
- **Liên hệ đề cương:** Mục 3.9 và Task T7/Bảng 12 về lọc nhiễu nền và thành phần tuần hoàn.
- **Giới hạn chuỗi frame thường:** Tốc độ lấy mẫu frame thông thường là 500 ms (~2 Hz/kênh), không thỏa định lý Nyquist cho 50 Hz. Dữ liệu frame luôn mang cảnh báo `MAINS_NOT_IDENTIFIABLE_FROM_FRAME_CSV`.
- **Triển khai nhánh ADC Burst tốc độ cao:**
  - Firmware hỗ trợ lệnh: `REQ <seq> BURST <850|940|1050> <DARK_PRE|ON|DARK_POST> <N> <period_us> ...`
  - Thu $N = 128 \dots 2000$ mẫu ADC ADS1115 ở tốc độ 860 SPS (chu kỳ $2000 \dots 3000 \text{ }\mu\text{s}$). Xuất CSV 9 cột mang timestamp thiết bị thực `dev_ts_us`.
- **Thuật toán hồi quy điều hòa (Harmonic Regression) trên Python:**
  - Khớp mô hình bình phương tối thiểu:
    $$y(t) = c_0 + c_1 t + \sum_{k=1}^3 \left( a_k \cos(2\pi \cdot k \cdot 50 \cdot t) + b_k \sin(2\pi \cdot k \cdot 50 \cdot t) \right)$$
  - Chỉ trừ bỏ thành phần tuần hoàn ($\sin/\cos$), giữ lại thành phần $DC$ và xu thế tuyến tính.
  - Đánh giá: Gán cờ `LIGHT_NOISE` nếu tỷ lệ biên độ tuần hoàn RMS $> 2.0\%$; gán `LIGHT_NOISE_RESIDUAL` và yêu cầu thu lại nếu sai số dư RMS $> \max(2\% \cdot |\text{mean}|, noise\_floor)$.
- **Mã nguồn & Test:** [burst_protocol.h](../firmware/include/burst_protocol.h), [mains.py](../nir_pipeline/mains.py), [scripts/capture_mains.py](../scripts/capture_mains.py), [scripts/process_mains.py](../scripts/process_mains.py); test `MainsTests`, `BurstLoggerTests`.

<a id="map-8-2"></a>

### 8.2. Tình huống 7: Xung bất thường — `SPIKE_CH:λ`
- **Liên hệ đề cương:** Task T7 về làm sạch ngoại lai (outlier) trước khi phân tích tiếp theo.
- **Thuật toán Hampel Filter:**
  - Cửa sổ trượt 5 mẫu, hệ số $k=3$, độ tản mạn dựa trên độ lệch tuyệt đối trung vị (MAD):
    $$\text{scale} = \max(1.4826 \cdot \text{MAD}, \; noise\_floor\_mv) \quad (\text{mặc định } 0.5\text{ mV})$$
  - Một mẫu bị coi là xung nếu: $|x_i - \text{median}| > k \cdot \text{scale}$.
- **Nguyên tắc bảo toàn dữ liệu:**
  - Điểm xung chỉ bị đánh mask để loại bỏ khỏi chuỗi tính toán lọc, **tuyệt đối không thay thế bằng giá trị median hay nội suy**.
  - Một kênh bị dính xung (`SPIKE_CH:λ`) $\rightarrow$ Toàn bộ vector 3 kênh của frame đó bị loại (`frame_decision = REJECT`).
  - Kiểm tra dự phòng ở biên: Với các frame biên không đủ 5 mẫu nhưng chuỗi liên tục $\ge 3$ điểm, thuật toán sử dụng cửa sổ nhỏ hơn hoặc MAD toàn đoạn để kiểm soát xung; tuy nhiên frame này vẫn mang nhãn `INSUFFICIENT_CONTEXT` để đảm bảo tính minh bạch.
- **Mã nguồn & Test:** `signals.py::hampel_mask`, `core.py::detect_group`; scenario `spike_one`, `spike_three`, `common_mode`; test `AlgorithmTests.test_single_channel_spike_rejects_vector_without_replacement`.

---

<a id="spec-9"></a>
<a id="map-9"></a>

## 9. Điều kiện xuất dữ liệu sạch và các giới hạn áp dụng

1. **Điều kiện ghi vào `clean_dataset.csv`:**
   - Cụm đo phải đạt `group_decision = ACCEPTED`.
   - Frame phải đạt `frame_decision = KEEP`.
   - Điểm đo phải có đầy đủ kết quả lọc hợp lệ ở cả 3 bước sóng 850, 940, 1050 nm.
2. **Các giới hạn khoa học & pháp lý:**
   - Không có bất kỳ thuật toán phần mềm nào trong kho mã nguồn này chứng nhận độ chính xác đo nồng độ glucose hay hiệu quả y tế lâm sàng.
   - Các ngưỡng điện áp (5 mV, 1900 mV, 2%) là các thông số thử nghiệm ban đầu nhằm hoàn thiện giải thuật tiền xử lý tín hiệu, cần được đo đạc lại trên phần cứng thực tế.
