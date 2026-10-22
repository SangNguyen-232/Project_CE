# Đặc tả thuật toán và QC vận hành

Nguồn quyết định là [config](../calibration_config.json), [core.py](../nir_pipeline/core.py), [signals.py](../nir_pipeline/signals.py) và [mains.py](../nir_pipeline/mains.py). Tài liệu này giữ công thức, dấu so sánh và quyết định pipeline; mô hình/benchmark tại [RESEARCH.md](RESEARCH.md), lệnh tại [MANUAL.md](MANUAL.md), đầu ra tại [ARCHITECTURE.md](ARCHITECTURE.md#outputs).

<a id="simulation-first"></a>
<a id="simulation-first-four-requirements"></a>

## Phạm vi Simulation-First

[Bốn yêu cầu](../README.md#bon-yeu-cau) được thực hiện bằng mô phỏng trước khi tích hợp phần cứng. Firmware/logger chuẩn bị hợp đồng thu thật cho giai đoạn sau; chưa có thiết bị không chặn nghiên cứu hiện tại. [Quy trình development/validation](RESEARCH.md#research-scope) và [ánh xạ bảo vệ](DEFENSE_GUIDE.md#simulation-first-four-requirements) xác định phạm vi kết luận.

<a id="simulation-noise"></a>

### Mô hình mô phỏng

Công thức Gaussian, ý nghĩa `noise-scale`/`correlation`/`noise_rho` và ngoại lệ fixture nhiệt được duy trì tại [RESEARCH.md — mô hình gốc](RESEARCH.md#simulation-noise); nhiễu theo thời gian/kịch bản mới tại [mô hình mở rộng](RESEARCH.md#extended-simulator).

<a id="comparison-contract"></a>

### Hợp đồng benchmark

CLI, công thức RMSE, toàn bộ trường `metrics.csv`/`summary.json` và quy tắc cố định lựa chọn được hợp nhất tại [RESEARCH.md — benchmark ba phương án](RESEARCH.md#comparison-contract). Công cụ này khác [benchmark 14 cấu hình](RESEARCH.md#extended-filters); đề xuất nghiên cứu chưa tự thay config vận hành.

<a id="spec-1"></a>
<a id="map-1"></a>

## 1. Phạm vi và quy ước

- Package Python `3.1.0`, firmware `nir-stage1-3.1.0`, config mặc định `3.1.0-mapping-trial`, QC registry `3.1.0`. Runtime tham chiếu là Python 3.11.7; đây là đại lượng khác phiên bản package.
- [Cấu hình](../calibration_config.json) mang trạng thái `PROVISIONAL`; phần cứng `UNVERIFIED`, `verified=false`; bù nhiệt và đối chứng quang tắt. Các ngưỡng là tham số thử nghiệm, chưa phải giới hạn đo lường đã xác nhận.
- Kênh 850/940/1050 nm được lọc riêng theo thời gian. `S`, `D`, `I_raw`, `I_input` và giá trị lọc có đơn vị mV; tín hiệu đo điện áp khác với công suất quang tuyệt đối.
- Firmware hiện dùng ADS1115 AIN0 single-ended, single-shot 128 SPS; frame mặc định 500 ms. Thứ tự LED là 940 → 850 → 1050 nm, mỗi kênh có ba pha dark-pre → ON → dark-post. Tốc độ ADC khác nhịp hoàn tất frame.
- Frame v2 có 33 cột firmware + 1 cột host; burst protocol 1 có 9 cột. [Hợp đồng và sidecar](ARCHITECTURE.md#arch-3) quản lý hai luồng riêng.
- Bốn yêu cầu nghiệm thu được ánh xạ ở [cẩm nang bảo vệ](DEFENSE_GUIDE.md#doi-chieu). Repository không chứa Proposal gốc nên không dùng số mục/Bảng/Task của tài liệu cũ làm trích dẫn đã xác minh. Tên cũ `S_MAX_CUTOFF` tương ứng `channels.<λ>.saturation_mv`; ngưỡng nền 3 mV tương ứng `dark_excess_mv`, khác các ngưỡng TSL counts/lux.

<a id="record-validation"></a>

### Kiểm tra trước xử lý

Header sai khiến từ chối file. Bản ghi thiếu/thừa trường, sai kiểu, NaN/Inf, metadata không hợp lệ, trùng thứ tự hoặc clock đảo chiều được cách ly; không tự sửa, sắp xếp lại hoặc điền dữ liệu để hợp thức hóa. [schema.py](../nir_pipeline/schema.py) giữ điện áp có dấu cho cổng vật lý quyết định. [acquisition.py](../nir_pipeline/acquisition.py) kiểm tra manifest/sidecar nếu có; phiên thu không hoàn chỉnh hoặc STOP chưa xác nhận được phản ánh vào lỗi đầu vào.

<a id="spec-2"></a>
<a id="map-2"></a>
<a id="spec-3"></a>
<a id="map-3"></a>

## 2. Chuỗi xử lý mặc định

**Lựa chọn hiện tại:** trừ nền ba pha → cổng vật lý → bù nhiệt nếu đã có mô hình đủ điều kiện → phát hiện ngoại lai Hampel (`W=5`, `k=3`) → MA3 trên đoạn liên tục → quyết định QC cụm.

Nguồn triển khai: [core.py](../nir_pipeline/core.py), [signals.py](../nir_pipeline/signals.py), [runner.py](../nir_pipeline/runner.py). Cụm được tạo từ các lần xuất hiện liên tiếp của cùng `session_id`, `boot_id`, `sample_id`, không gom lại các lần đo cách xa nhau.

<a id="filters"></a>
<a id="spec-4"></a>
<a id="map-4"></a>

## 3. Các bước lọc và hiệu chỉnh

### 3.1. Trừ nền ba pha và điều kiện có hiệu lực

$$D_\lambda=\frac{S_{\lambda,dark\_pre}+S_{\lambda,dark\_post}}{2},\qquad I_{\lambda,raw}=S_{\lambda,on}-D_\lambda.$$

Nếu nền có dạng $D(t)=a+bt$, phép trung bình hai nền ước lượng đúng nền tại ON khi $t_{on}=(t_{pre}+t_{post})/2$. Khi thời điểm không đối xứng hoặc nền phi tuyến, còn sai số dư. Frame CSV hiện không chứa timestamp riêng của từng pha, nên cần đo timing thực tế để kiểm tra giả thiết này; không tuyên bố đã triệt tiêu mọi trôi nền.

Nếu nhiễu của ba pha độc lập thì:

$$\operatorname{Var}(I_{raw})=\sigma_{on}^2+\frac{\sigma_{pre}^2+\sigma_{post}^2}{4}.$$

Vì vậy, khử nền không mặc nhiên làm giảm phương sai ngẫu nhiên; nó chủ yếu giảm sai lệch nền cộng. Có tương quan giữa các pha thì phải tính thêm các hạng hiệp phương sai. `noise_floor_mv` cần được xác lập phù hợp với đại lượng sau trừ nền, không chỉ lấy một thông số ADC.

<a id="map-8-2"></a>

### 3.2. Hampel: phát hiện và đánh mask, không thay số

Trên mỗi đoạn qua cổng vật lý, với $\mathcal W_i=\{i-2,\ldots,i+2\}$:

$$\widetilde x_i=\operatorname{median}_{j\in\mathcal W_i}x_j,\qquad MAD_i=\operatorname{median}_{j\in\mathcal W_i}|x_j-\widetilde x_i|,$$
$$s_i=\max\left(1.4826MAD_i,\ noise\_floor_\lambda\right),$$
$$|x_i-\widetilde x_i|>3s_i\quad\Rightarrow\quad SPIKE\_CH:\lambda.$$

Hampel chỉ đánh mask, không thay giá trị bằng median. Ngoại lai ở một kênh loại cả frame đa kênh; các pha nguồn vẫn được giữ.

**Xử lý biên đúng theo mã:** các điểm có đủ cửa sổ 5 được đánh `FULL_CONTEXT`. Các điểm thiếu cửa sổ đầy đủ vẫn có thể được kiểm tra bằng cửa sổ đối xứng nhỏ hơn; điểm đầu/cuối của đoạn dài ít nhất 3 dùng median/MAD của đoạn. Chúng vẫn mang `INSUFFICIENT_CONTEXT`, không được tính như có đủ ngữ cảnh 5 điểm. Không tạo điểm đệm hoặc điểm nội suy.

Hampel chạy một lượt trên các đoạn qua cổng vật lý. Sau khi có mask của cả ba kênh, mới chia lại đoạn cho MA3. Không mô tả đây là phát hiện lặp cho đến khi loại hết mọi ngoại lai.

### 3.3. MA3 và phân đoạn liên tục

$$y_i=\frac{x_{i-1}+x_i+x_{i+1}}{3},\qquad x_i=I_{\lambda,input,i}.$$

Đoạn bị ngắt nếu frame không sử dụng được, `run_order` không tăng đúng 1, `source_line` có mặt nhưng không tăng đúng 1, hoặc:

$$|\Delta t-500\ \mathrm{ms}|>50\ \mathrm{ms}.$$

Không lọc xuyên ranh giới cụm, qua frame bị loại hoặc qua khoảng mất dữ liệu. Đoạn dài $L$ có tối đa $\max(0,L-2)$ điểm MA3; đoạn ngắn hơn 3 không tạo được điểm lọc. Hai đầu đoạn không có kết quả lọc hợp lệ: nội bộ là `NaN`, khi xuất bản ghi là `None` và thành ô trống CSV.

MA3 có gain DC bằng 1 nhưng có thể làm thay đổi biên độ/dạng biến thiên; ví dụ và lập luận thống kê ở [cẩm nang bảo vệ](DEFENSE_GUIDE.md#yeu-cau-1).

<a id="temperature"></a>
<a id="map-7-2"></a>

### 3.4. Nhiệt độ: kiểm tra điều kiện và bù có điều kiện

Cổng nhiệt độ và `TEMP_TREND` nhằm từ chối điều kiện ngoài phạm vi đang đặt. Chúng không tương đương với hiệu chỉnh ảnh hưởng nhiệt lên LED, cảm biến và mẫu.

Khi đã có mô hình đủ điều kiện, mã hỗ trợ:

$$I_{corrected,\lambda}=\frac{I_{raw,\lambda}}{1+\alpha_\lambda(T-T_{ref})}.$$

Mặc định tính năng tắt và $I_{input}=I_{raw}$. Khi bật và đầu vào đạt cổng, $I_{input}=I_{corrected}$, còn $I_{raw}$ không bị ghi đè. Ngoài miền nhiệt của mô hình, frame bị `TEMP_MODEL_OUT_OF_RANGE`.

[Quy trình characterization](../scripts/characterize_signal.py) yêu cầu cùng mẫu, nồng độ, cuvette, nguồn phát và hình học quang; tối thiểu ba nhóm ổn định ở ba nhiệt độ khác nhau, trải ít nhất 0,5 °C và bao quanh nhiệt độ tham chiếu. Profile `TRIAL` chỉ dùng cho simulation; khi chạy `--data-source real`, profile được bật phải là `EMPIRICAL`. Việc fit được hệ số chưa thay thế kiểm tra trên dữ liệu độc lập.

<a id="mains"></a>
<a id="spec-8"></a>
<a id="map-8"></a>
<a id="map-8-1"></a>

### 3.5. Nhánh riêng cho nhiễu điện lưới 50/100/150 Hz

Chuỗi frame 2 Hz có Nyquist 1 Hz, không đủ thông tin để xác định riêng các thành phần 50/100/150 Hz. Với lấy mẫu lý tưởng đúng 2 Hz, các hài đúng bội của 2 Hz còn có thể alias về DC; khi lệch tần số hoặc có jitter, biểu hiện có thể khác. Không suy ra nguyên nhân điện lưới chỉ từ dao động chậm trong CSV frame.

Nhánh [capture_mains.py](../scripts/capture_mains.py) thu dữ liệu ADC riêng từng kênh và pha. ADC được cấu hình 860 SPS, nhưng chu kỳ yêu cầu 2000–3000 µs tương ứng nhịp danh định khoảng **333–500 điểm/s**, khác với 860 điểm/s. Timestamp `dev_ts_us` là thời điểm đọc trả dữ liệu trên thiết bị, không phải UTC hoặc phép xác nhận chính xác thời điểm lấy mẫu analog.

[mains.py](../nir_pipeline/mains.py) kiểm tra timestamp tăng, jitter/gap, đủ số chu kỳ và điều kiện bảo thủ:

$$\frac{1}{\max(\Delta t)}>2\times150\ \mathrm{Hz}.$$

Mô hình được fit là:

$$y(t)=a_0+a_1\frac{t-\bar t}{\Delta T}+\sum_{m=1}^{3}\left[a_m^{(c)}\cos(2\pi m50t)+b_m^{(s)}\sin(2\pi m50t)\right].$$

Mã trừ **chỉ thành phần tuần hoàn**, giữ DC và xu thế; đánh mask ngoại lai trên residual rồi fit lại một lần. Burst có quá nhiều xung, timing không đạt hoặc mô hình không xác định được bị từ chối. Residual RMS cao hoặc xu thế quá lớn dẫn đến `REMEASURE` theo điều kiện trong mã.

Giới hạn phải công bố: đây là khử thành phần điều hòa được cấu hình trên dữ liệu burst riêng, không khôi phục thông tin đã alias trong file 2 Hz. Nhánh burst không có đầy đủ telemetry nhiệt/ánh sáng để thay thế QC frame thường; kết quả ghép ba pha được ghi rõ là chẩn đoán pha ADC. Tần số điện lưới thay đổi hoặc nhiễu không nằm trong mô hình có thể để lại residual; vẫn cần xem xét chống alias và đáp ứng analog/ADC. Xem [datasheet ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf).

<a id="physical-gate"></a>
<a id="spec-5"></a>
<a id="map-5"></a>
<a id="map-5-1"></a>
<a id="spec-6"></a>
<a id="map-6"></a>
<a id="map-6-1"></a>
<a id="map-6-2"></a>
<a id="map-6-3"></a>

## 4. Cổng từng frame và nguồn gốc ngưỡng

### 4.1. Cổng vật lý từng frame

Các giá trị dưới đây là **ngưỡng thiết kế thử nghiệm trong cấu hình hiện hành**. Các cờ mô tả điều kiện quan sát được và nghi ngờ lỗi, không khẳng định đã xác định duy nhất nguyên nhân vật lý.

| Cờ | Điều kiện kích hoạt trong mã mặc định | Ý nghĩa và lưu ý |
| :--- | :--- | :--- |
| `CONFIG_MISMATCH` | PGA, phiên bản cấu hình hoặc gain/thời gian tích phân TSL không khớp | Không phân tích dữ liệu dưới cấu hình thu nhận không phù hợp |
| `WEAK_SIGNAL:λ` | $I_{raw}\le0$ hoặc $I_{raw}<5$ mV | Biên độ sau trừ nền quá thấp theo ngưỡng đang đặt; đúng 5 mV không bị cờ này |
| `SATURATION:λ` | Bất kỳ pha `on`, `dark_pre`, `dark_post` ≥ 1900 mV hoặc ≥ PGA | Cổng phòng ngừa clipping/ra ngoài miền được chọn; đúng 1900 mV bị loại |
| `INVALID_OPTICAL:λ` | Một pha dark âm, hoặc $7.5-D>3$ mV | Đầu vào quang không phù hợp giả thiết baseline; mặc định $D<4.5$ mV bị loại |
| `DARK_DRIFT:λ` | Độ chênh tuyệt đối dark-post và dark-pre > 3 mV | Nền biến động giữa hai pha; đúng 3 mV chưa kích hoạt cờ |
| `DARK_EXCESS:λ`, `AMBIENT_LEAK:λ` | $D-7.5>3$ mV | Nền cao hơn baseline quá ngưỡng; chưa chứng minh duy nhất là hở sáng |
| `SENSOR_FAULT` | TMP117 hoặc TSL2591 khác `OK`, hoặc lux âm | Không sử dụng telemetry cảm biến lỗi |
| `TEMP_STALE` | Tuổi nhiệt độ > 1000 ms | Tuổi dữ liệu quá giới hạn; đúng 1000 ms chưa bị cờ này |
| `TEMP_OUT_OF_RANGE` | T ngoài [15, 40] °C hoặc lệch 25 °C quá 1 °C | Với cấu hình hiện tại, giao hai điều kiện cho miền chấp nhận thực tế [24, 26] °C |
| `SATURATION` | Ch0 hoặc ch1 TSL ≥ 36863 counts | Bão hòa cảm biến ánh sáng môi trường |
| `AMBIENT_EXCESS`, `AMBIENT_LEAK` | ch0 − 12 > 80 counts, ch1 − 4 > 50 counts, hoặc lux > 0,2 | Giữ riêng đơn vị counts, lux và mV; không dùng lux để trừ điện áp |
| `TEMP_MODEL_OUT_OF_RANGE` | Bù nhiệt được bật và T ngoài miền mô hình | Không ngoại suy mô hình bù nhiệt |

Nguồn quyết định: [physical_gate()](../nir_pipeline/core.py). Chỉ cần một lý do loại trên một kênh hoặc telemetry chung là frame không qua cổng. Một frame có thể mang nhiều cờ cùng lúc. Lỗi schema/bản ghi được xử lý trước cổng, không tự sửa số để biến thành frame hợp lệ.

Không rút gọn bảng này thành $I\in[5,1900]$ mV: ngưỡng yếu áp dụng cho **hiệu sau trừ nền**, ngưỡng bão hòa áp dụng cho **từng pha trước trừ nền** và dùng dấu ≥ ở biên trên.

<a id="threshold-basis"></a>

### 4.2. Cơ sở và tình trạng xác lập ngưỡng

Các ngưỡng là tham số thử nghiệm có phiên bản:

- `weak_min_mv=5` bằng 10 lần sàn đang đặt 0,5 mV; chưa phải sàn nhiễu đã đo hoặc LOQ nồng độ. Với PGA 2048 mV, LSB=0,0625 mV, khác RMS nhiễu hệ thống.
- `saturation_mv=1900` là cổng phòng ngừa dưới PGA, chưa xác nhận điểm phi tuyến OPT101. Ngưỡng CV/Trend, tỷ lệ loại, ngữ cảnh và nhiệt/ánh sáng cũng cần khảo sát theo mục tiêu sai số.
- Giai đoạn mô phỏng dùng [sweep và ngưỡng kênh](RESEARCH.md#threshold-sweep); giai đoạn phần cứng sau đo dark/noise/tuyến tính và xác nhận trên lần thu độc lập. Không điều chỉnh chỉ để một mẫu bất lợi được chấp nhận.

Lập luận đo lường và nguồn tham khảo được giữ tại [DEFENSE_GUIDE.md mục 5](DEFENSE_GUIDE.md#yeu-cau-4).

<a id="group-qc"></a>
<a id="map-5-3"></a>
<a id="spec-7"></a>
<a id="map-7"></a>
<a id="spec-9"></a>
<a id="map-9"></a>

## 5. QC cụm và điều kiện xuất tập sạch

### 5.1. Định nghĩa chính xác các tập điểm QC

Đặt $G$ là các frame qua cổng vật lý; $V$ là các frame còn lại sau cả cổng vật lý và Hampel; $F\subseteq V$ là các frame có đủ đầu ra lọc ở cả ba kênh. Khi đó:

- `n_raw`: số frame đọc được của cụm cộng bản ghi lỗi gán được vào cụm; không tự tính lại mọi frame vật lý chưa từng được ghi nhận.
- `n_valid` = số phần tử $V$, **không phải** số phần tử $G$.
- `n_filtered` = số phần tử $F$.
- `detection_coverage`: số frame được đánh có đủ cửa sổ Hampel 5 điểm chia cho số frame trong $G$; nếu không có frame qua cổng thì bằng 0. Ngữ cảnh được xác định trước khi áp dụng mask Hampel.

Nhóm có `group_id = session:boot:sample:first_run_order`. 30 frame là độ dài của lần chạy minh họa, không phải ràng buộc cố định trong `summarize_group()`.

### 5.2. Điều kiện chấp nhận cụm

Một cụm chỉ `ACCEPTED` khi không có cờ QC cụm. Các tiêu chí mặc định:

1. `n_valid ≥ 8`; nếu thiếu: `LOW_N_VALID`.
2. Tỷ lệ loại $(n_{raw}-n_{valid})/n_{raw}\le0.20$; nếu vượt: `HIGH_REJECT_RATE`. Tỷ lệ này gồm cả loại do Hampel, không chỉ cổng vật lý. Với `n_raw=30`, cần ít nhất 24 frame hợp lệ để đạt riêng tiêu chí này.
3. `detection_coverage ≥ 0.50`; nếu thiếu: `LOW_DETECTION_COVERAGE`.
4. `n_filtered ≥ 3`; nếu thiếu: `LOW_FILTER_SUPPORT`.
5. Không có bản ghi lỗi gán vào cụm (`INVALID_RECORDS_IN_GROUP`); đồng thời không có bản ghi lỗi chưa gán được vào cụm nào. Trường hợp chưa gán được khiến các cụm đều mang `INVALID_RECORDS_UNASSIGNED`.
6. Trị tuyệt đối độ dốc nhiệt trên tập $G$ không vượt 0,05 °C/s; nếu vượt: `TEMP_TREND`.
7. Từng kênh đạt độ ổn định CV/SD và xu thế quang như định nghĩa dưới đây.
8. Nếu đối chứng quang bật, độ lệch so với tham chiếu phải đạt ngưỡng ở mục 5.3.

**CV và SD:** tính trên $I_{raw}$ của tập $V$, với SD mẫu (`ddof=1`):

$$\bar I_\lambda=\frac{1}{|V|}\sum_{i\in V}I_{\lambda,raw,i},\qquad CV_\lambda=100\frac{SD_\lambda}{|\bar I_\lambda|}.$$

Kênh bị `UNSTABLE_GROUP:λ` khi **cả** $CV>2\%$ **và** $SD>0.5$ mV. Tiêu chí đạt tương đương $CV\le2\%$ **hoặc** $SD\le0.5$ mV. Nhánh SD cho phép một mức nhiễu tuyệt đối nhỏ khi tín hiệu thấp; nó không chứng minh độ chính xác tương đối 2% cho mọi mẫu.

**Xu thế quang:** tính trên $I_{input}$ của tập $G$ trước mask Hampel, nên không che bước nhảy dài bằng cách bỏ các điểm ngoại lai. Khi bù nhiệt tắt, $I_{input}=I_{raw}$; khi bật và đủ điều kiện, đây là tín hiệu đã bù nhiệt nhưng chưa làm mượt. Đặt:

$$q_\lambda=\max\left(|\operatorname{median}_{i\in G}(I_{\lambda,input,i})|,\ weak\_min_\lambda\right),\qquad b=\max(1,\lfloor |G|/3\rfloor).$$

Với $s_\lambda$ là hệ số góc Theil–Sen theo giây và $\Delta t$ là khoảng từ điểm đầu tới điểm cuối trong $G$:

$$Trend_\lambda=\frac{\max\left(|s_\lambda|\Delta t,\ |\operatorname{median}(x_{cuối\ b})-\operatorname{median}(x_{đầu\ b})|\right)}{q_\lambda}.$$

Nếu $Trend_\lambda>0.02$, gán `TREND:λ`. Độ dốc nhiệt cũng dùng Theil–Sen trên thời gian thiết bị và tập $G$. Nguồn: [summarize_group()](../nir_pipeline/core.py).

**Nguyên tắc đúng:** CV, SD và xu thế không được tính từ giá trị MA3. Tuy nhiên, quyết định cuối vẫn phụ thuộc `n_filtered`, nên không nói “toàn bộ quyết định hoàn toàn độc lập với bộ lọc”. Mã tính hỗ trợ lọc và thống kê trong cùng bước tổng hợp; sự độc lập cần bảo vệ là không dùng tín hiệu đã làm mượt để làm các chỉ tiêu ổn định trông tốt hơn.

<a id="optical-reference"></a>
<a id="map-7-1"></a>

### 5.3. Sai lệch cố định và đối chứng quang

Một cuvette bẩn làm giảm cố định 15% vẫn có thể có CV thấp và Trend gần 0. Khi `optical_reference.enabled=false`, hệ thống phát cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED` nhưng không tự loại kiểu sai lệch đó; [kết quả `dirty_cuvette`](DEFENSE_GUIDE.md#simulation-results) minh họa trực tiếp.

Khi có tham chiếu sạch **cùng mẫu/nồng độ và điều kiện quang**, mã so sánh median của $I_{input}$ trên tập $V$ với baseline theo kênh:

$$\left|\frac{\operatorname{median}_{i\in V}(I_{\lambda,input,i})}{baseline_\lambda}-1\right|>0.02\quad\Rightarrow\quad OPTICAL\_BASELINE\_DEVIATION:\lambda.$$

Mã dùng thêm `np.isclose` tại biên 2% để tránh loại chỉ do sai số dấu phẩy động. Tạo baseline bằng [characterize_signal.py](../scripts/characterize_signal.py), chế độ `optical-reference`, với xác nhận `--same-optical-sample`; dữ liệu thật cần profile `EMPIRICAL`. Không dùng tùy tiện baseline của một nồng độ để loại mẫu ở nồng độ khác, vì suy giảm quang có thể là đáp ứng cần đo. Cờ lệch baseline cũng không tự phân biệt vết bẩn, nguồn LED đổi hay thay hình học.

### 5.4. Điều kiện xuất tập sạch

`accepted_for_analysis=true` khi frame `KEEP`, cụm `ACCEPTED` và có đầu ra lọc hữu hạn ở cả ba kênh. Cụm `REMEASURE` không xuất điểm vào tập sạch; dữ liệu và lý do loại vẫn nằm trong [các tệp truy vết](ARCHITECTURE.md#outputs). Ví dụ biên và số hỗ trợ được giữ tại [DEFENSE_GUIDE.md mục 5](DEFENSE_GUIDE.md#yeu-cau-4).

Các alias `spec-*`/`map-*` được giữ để liên kết cũ hoạt động; repository không có Proposal gốc để xác nhận số mục của tài liệu đó.

<a id="extended-research-spec"></a>

## 6. Nhánh nghiên cứu mở rộng

Hợp đồng được tập trung tại [RESEARCH.md](RESEARCH.md): [14 bộ lọc và hỗ trợ](RESEARCH.md#extended-filters), [sweep lỗi](RESEARCH.md#fault-sweep), [sweep ngưỡng](RESEARCH.md#threshold-sweep), [ablation](RESEARCH.md#ablation), [ngưỡng kênh](RESEARCH.md#channel-thresholds), [CLI](RESEARCH.md#research-cli), [schema đầu ra](RESEARCH.md#research-outputs).

Phân biệt `filter_segments()` vận hành với `filter_frames()`/`filter_series()` nghiên cứu. `filter.method` chỉ nhận `none`, `moving_average`, `savgol`; MA3 vẫn là mặc định. Median/EMA/Kalman chưa được tích hợp vào config vận hành và mọi đề xuất vẫn cần được đánh giá trước khi áp dụng.
