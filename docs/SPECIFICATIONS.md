# Đặc tả thuật toán, điều kiện biên và QC

Đây là nơi duy trì công thức và hành vi thực thi của pipeline. [DEFENSE_GUIDE.md](DEFENSE_GUIDE.md) giải thích lý do lựa chọn và bằng chứng; [MANUAL.md](MANUAL.md) chứa lệnh chạy; [ARCHITECTURE.md](ARCHITECTURE.md) định nghĩa luồng và đầu ra. Nguồn quyết định cuối cùng là mã và cấu hình có phiên bản.

<a id="simulation-first"></a>

## Định hướng nghiên cứu: Simulation-First

Ưu tiên mô phỏng bằng Python để nghiên cứu thuật toán trước khi tích hợp phần cứng. Firmware và schema thu thật là hợp đồng cho giai đoạn sau; chưa có cảm biến không chặn việc sinh dữ liệu, xử lý, so sánh và kiểm chứng mô phỏng.

Quy trình nghiên cứu:

1. **Xác định bài toán và giả thiết:** mức quang gần dừng theo thời gian; công bố mô hình nhiễu, mức tín hiệu và các biến cố. Phân biệt nhiễu ngẫu nhiên, ngoại lai, xu thế và sai lệch cố định.
2. **Thiết lập baseline và phương án đối chứng:** mặc định MA3, so với `none` và SG5 trên cùng mặt nạ và cùng tập điểm hỗ trợ. Nếu khảo sát cửa sổ/tham số khác, lưu config riêng và ghi phiên bản; chưa có so sánh Kalman/IIR trong công cụ hiện tại.
3. **Phát triển/chọn phương án:** dùng tập seed development; xem RMSE, bias, số điểm giữ lại và phản ứng QC theo kịch bản. Công cụ hiện đề xuất phương án theo RMSE của nhóm `stable`; đây là tiêu chí hạn hẹp, không thay thế đánh giá các biến cố khác.
4. **Cố định phương án rồi kiểm chứng:** đánh giá trên dải seed validation không giao với development, cùng điều kiện đã công bố. Không dùng validation để chọn lại phương án hoặc chỉnh ngưỡng; nếu tiếp tục phát triển sau khi xem kết quả, cần một tập đánh giá cuối mới. Seed riêng kiểm tra các lần rút mẫu khác trong cùng mô hình, chưa chứng minh khả năng khái quát sang mô hình nhiễu khác hay thiết bị thật.
5. **Khảo sát độ bền và kết luận:** thay đổi mức nhiễu, tương quan kênh, chiều dài cụm và cấu hình trong các thí nghiệm có kế hoạch; công bố cả thất bại, thiếu hỗ trợ và sai lệch cố định không nhận biết được. Chỉ chốt thuật toán theo tiêu chí/điều kiện đã khảo sát.
6. **Tích hợp phần cứng sau:** kiểm tra bo, cảm biến, timing, sàn nhiễu và tuyến tính, rồi đánh giá lại thuật toán/ngưỡng trên dữ liệu đo thật. Kết quả mô phỏng không tự chuyển thành kết luận đo lường.

[`compare_filters.py`](../scripts/compare_filters.py) hỗ trợ `--noise-scale`, `--correlation`, `--validation-seed` và `--validation-trials`. `correlation` là tương quan **giữa các kênh**, không phải nhiễu có tương quan theo thời gian. Khi có validation, `metrics.csv` thêm cột `split`; `summary.json` giữ đề xuất development và ghi kết quả validation riêng. Công cụ không tự ghi đè phương án trong config và không tuyên bố validation đạt một ngưỡng sai số chưa được định trước. Lệnh tại [MANUAL.md](MANUAL.md#simulation-study).

Các khảo sát thêm dạng nhiễu, biên độ/thời lượng lỗi, dải mức tín hiệu, cửa sổ và ngưỡng là công việc nghiên cứu tiếp theo; không suy diễn rằng các tùy chọn CLI hiện đã bao phủ toàn bộ các trục đó. Trước khi kết thúc giai đoạn mô phỏng cần có cấu hình tái lập, đề xuất có phạm vi, kết quả validation, đồ thị trước/sau lọc và hồ sơ các trường hợp chưa xử lý được.

<a id="simulation-noise"></a>

### Mô hình nhiễu đang được khảo sát

Trong [`simulate()`](../nir_pipeline/simulation.py), trước các biến cố được chèn, nhiễu cường độ kênh $c$ tại frame $i$ có dạng:

$$\sigma_c=k\sqrt{\sigma_{0,c}^2+(\beta_cL_c)^2},\qquad e_{c,i}=\sigma_c\left(\sqrt r\,z_i+\sqrt{1-r}\,z_{c,i}\right).$$

$L_c$ là mức thật của cụm, đã gồm hệ số biến thiên khi nạp lại mẫu; $z_i$ và $z_{c,i}$ là các lần rút Gaussian chuẩn độc lập. $k$ là `--noise-scale`, $r$ là `--correlation`; $\sigma_{0,c}$ và $\beta_c$ lần lượt là `noise_sigma0_mv` và `noise_rho` trong cấu hình. **`noise_rho` là hệ số phụ thuộc mức tín hiệu, khác tham số tương quan giữa kênh.** Giá trị mặc định $\sigma_0=0.5$ mV, $\beta=0$, $k=1$, $r=0.3$. Các lần rút nhiễu ở những frame khác nhau độc lập theo thời gian; tăng $r$ không tạo drift hoặc nhiễu màu theo thời gian.

`noise-scale` chỉ thay thang nhiễu cường độ trong biểu thức này. Nó không đồng thời thay jitter dark 0,015 mV, lượng tử hóa ADC, độ dao động telemetry, biên độ/thời lượng biến cố hoặc sàn quyết định Hampel `noise_floor_mv`. Tương quan quan sát sau trừ nền, lượng tử hóa và chèn lỗi không nhất thiết đúng bằng $r$. Mức danh định ba kênh là 300/310/320 mV, cùng hệ số ngẫu nhiên đều trong [0,65; 1,1) cho mỗi cụm nếu không bật `--fixed-optics`, rồi thêm hệ số nạp lại mẫu Gaussian SD 0,0005. Đây là giả thiết mô phỏng, không phải phân phối đã đo trên thiết bị.

CLI `generate_fake_data.py` hỗ trợ chọn `--scenarios`, `--fixed-optics`, mức nhiễu và tương quan ở chế độ sinh frame thông thường. Nhánh riêng `--temperature-calibration` gọi fixture năm mức nhiệt với nhiễu cố định của fixture; nó không sử dụng các tùy chọn `--scenarios`, `--noise-scale`, `--correlation` để thay mô hình, dù simulation manifest hiện vẫn ghi các đối số CLI. Khi dùng nhánh nhiệt, giữ mặc định các tùy chọn đó và đọc `temperature_calibration=true`, không suy diễn chúng là một phép stress đã được áp dụng.

<a id="comparison-contract"></a>

### Hợp đồng công cụ chọn và kiểm chứng bộ lọc

Nguồn: [`scripts/compare_filters.py`](../scripts/compare_filters.py). Đây là hợp đồng CLI hiện tại, không phải danh sách tất cả khảo sát có thể thực hiện bằng cách mở rộng mã.

| Tùy chọn | Mặc định | Điều kiện và tác dụng |
| :--- | :--- | :--- |
| `--config` | `calibration_config.json` | Cấu hình được kiểm tra; cửa sổ MA/SG lấy từ config, mặc định MA3/SG5 bậc 2 |
| `--output` | Bắt buộc | Thư mục chưa tồn tại; ghi `metrics.csv`, `summary.json` |
| `--seed`, `--trials` | 1000, 20 | Seed đầu ≥ 0; số seed nguyên từ 1 đến 1000; dải liên tiếp bắt đầu tại seed đầu |
| `--n` | 60 | Số frame mỗi kịch bản, nguyên ≥ 10; không phải tổng số frame của cả nghiên cứu |
| `--noise-scale` | 1,0 | Số hữu hạn > 0; nhân thang nhiễu cường độ |
| `--correlation` | 0,3 | Số hữu hạn trong [0,1); tương quan giữa kênh trước các biến đổi tiếp theo |
| `--validation-seed` | Không bật | Nếu có: seed đầu ≥ 0, bật validation; dải seed không được giao development |
| `--validation-trials` | 20 | Số seed nguyên 1–1000 khi bật validation; đứng riêng không bật validation |

Công cụ luôn so sánh `none`, `moving_average`, `savgol` và toàn bộ 19 kịch bản. Nó không có CLI để chọn kịch bản, quét cửa sổ, thêm Kalman/IIR hoặc tự tối ưu ngưỡng. Chạy riêng với config khác là thí nghiệm khác; không tự gộp kết quả các lượt đó thành một bảng chọn phương án.

Trên mỗi seed, `process_records()` chạy một lần với bộ lọc đang cấu hình; các phương án làm mượt được tính lại trên cùng mask `KEEP`. Đặt $C$ là giao các điểm có đầu ra hữu hạn ở cả ba kênh của cả ba phương án. `n_common=|C|`, `n_error_values=3|C|`; với config mặc định, SG5 thường giới hạn giao này. Đây không phải số điểm MA3 riêng (`n_filtered` của pipeline). RMSE `stable` được gộp như sau:

$$RMSE_m=\sqrt{\frac{\sum_{s\in stable}\sum_{i\in C_s}\sum_c(\widehat I_{m,c,i}-I_{true,c,i})^2}{\sum_{s\in stable}3|C_s|}}.$$

Tổng chỉ gồm các dòng `stable` có hỗ trợ, gộp kênh và seed. Đề xuất là phương án có RMSE này thấp nhất; không có hỗ trợ thì RMSE và đề xuất là `null`. Chưa có tiêu chí tự động kết hợp RMSE với loại nhầm, bias hoặc độ bền ở các kịch bản khác. Đổi `filter.method` trong config chỉ thay phương án pipeline đang dùng; công cụ vẫn tính cả ba ứng viên, không tự ghi đè config bằng đề xuất.

Điều kiện tính sai số không yêu cầu `group_decision=ACCEPTED`: một cụm có điểm lọc nhưng bị `REMEASURE` vẫn có thể có RMSE trong bảng. Báo cáo sai số nhằm chẩn đoán hành vi; nó không cho phép xuất các điểm đó vào tập sạch. Khi đọc đề xuất cũng cần kiểm tra trạng thái QC và lượng hỗ trợ của những cụm `stable` đã đóng góp.

`metrics.csv` lưu `seed`, `scenario`, `method`, `n_raw`, `n_common`, `n_frame_keep`, `expected_faults`, `detected_faults`, `false_rejects`, `group_decision`, `expected_group_unstable`, `sum_squared_error_mv2`, `n_error_values`, `rmse_mv`, `bias_mv`; thêm `split` khi bật validation. Bias ở đây cũng gộp ba kênh trên $C$, không thay cho đánh giá bias riêng từng kênh. Các bộ đếm phát hiện so với nhãn `expected_frame_fault`, không so với mọi `injected_error`: sai lệch cố định và một số lỗi cấp cụm không được nhãn đó coi là lỗi phải loại từng frame. `group_decision` là quyết định của pipeline với bộ lọc đang cấu hình, được lặp lại cho các ứng viên; không dùng các dòng này để tuyên bố đã so sánh ba quyết định QC cụm độc lập.

`summary.json` giữ kết quả development ở `seeds`, `stable_rmse_mv`, `recommended_for_stationary_simulation`, kèm `configured_method`, `n_per_group`, `noise_scale`, `interchannel_correlation`, `scenarios`, phạm vi và ghi chú. Nếu bật validation, mục `validation` có `role=EVALUATION_ONLY_NO_RESELECTION`, seed riêng, RMSE các phương án, `selected_method_from_development` và `selected_method_rmse_mv`. Chọn được cố định trước khi xem validation; công cụ không tự quyết định validation đạt/trượt, không có khoảng tin cậy và không tạo đồ thị. Báo cáo còn lưu `status=SIMULATION_ONLY`, hash cấu hình/metrics, môi trường, `git_commit`, `source_sha256`, `contract_sha256`; cần lưu riêng config và mã vì công cụ không sao chép chúng vào thư mục kết quả.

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

```text
Raw CSV v2 và bằng chứng thu nhận
        |
        v
Kiểm tra schema, thứ tự, thời gian và metadata
        |
        v
Tính D, I_raw và cổng vật lý từng frame
        |
        v
I_input = I_raw; hoặc giá trị bù nhiệt nếu đủ điều kiện
        |
        v
Hampel theo kênh trên các đoạn qua cổng vật lý
        |
        v
Loại frame có ngoại lai ở bất kỳ kênh nào; chia lại đoạn
        |
        v
MA3 chỉ tại điểm đủ cửa sổ; tính QC cụm trên dữ liệu chưa làm mượt
        |
        v
ACCEPTED + đủ hỗ trợ lọc -> clean_dataset.csv
REMEASURE hoặc thiếu hỗ trợ -> giữ trong các tệp truy vết
```

Nguồn triển khai: [core.py](../nir_pipeline/core.py), [signals.py](../nir_pipeline/signals.py), [runner.py](../nir_pipeline/runner.py). Cụm được tạo từ các lần xuất hiện liên tiếp của cùng `session_id`, `boot_id`, `sample_id`, không gom lại các lần đo cách xa nhau.

<a id="filters"></a>
<a id="spec-4"></a>
<a id="map-4"></a>

## 3. Các bước lọc và hiệu chỉnh

### 3.1. Trừ nền ba pha và điều kiện có hiệu lực

$$D_\lambda=\frac{S_{\lambda,dark\_pre}+S_{\lambda,dark\_post}}{2},\qquad I_{\lambda,raw}=S_{\lambda,on}-D_\lambda.$$

Ví dụ: dark-pre = 7,4 mV, dark-post = 7,6 mV, ON = 107,5 mV thì $D=7,5$ mV và $I_{raw}=100,0$ mV. Các pha nguồn vẫn được giữ.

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

Với cửa sổ `[100, 100, 130, 100, 100]` mV, median = 100 mV, MAD = 0, sàn 0,5 mV tạo ngưỡng 1,5 mV. Điểm 130 mV bị gắn cờ; không thay bằng 100 mV. Nếu một kênh bị gắn cờ thì loại cả frame đa kênh, nhằm giữ tính đồng bộ vector đo.

**Xử lý biên đúng theo mã:** các điểm có đủ cửa sổ 5 được đánh `FULL_CONTEXT`. Các điểm thiếu cửa sổ đầy đủ vẫn có thể được kiểm tra bằng cửa sổ đối xứng nhỏ hơn; điểm đầu/cuối của đoạn dài ít nhất 3 dùng median/MAD của đoạn. Chúng vẫn mang `INSUFFICIENT_CONTEXT`, không được tính như có đủ ngữ cảnh 5 điểm. Không tạo điểm đệm hoặc điểm nội suy.

Hampel chạy một lượt trên các đoạn qua cổng vật lý. Sau khi có mask của cả ba kênh, mới chia lại đoạn cho MA3. Không mô tả đây là phát hiện lặp cho đến khi loại hết mọi ngoại lai.

### 3.3. MA3 và phân đoạn liên tục

$$y_i=\frac{x_{i-1}+x_i+x_{i+1}}{3},\qquad x_i=I_{\lambda,input,i}.$$

Đoạn bị ngắt nếu frame không sử dụng được, `run_order` không tăng đúng 1, `source_line` có mặt nhưng không tăng đúng 1, hoặc:

$$|\Delta t-500\ \mathrm{ms}|>50\ \mathrm{ms}.$$

Không lọc xuyên ranh giới cụm, qua frame bị loại hoặc qua khoảng mất dữ liệu. Đoạn dài $L$ có tối đa $\max(0,L-2)$ điểm MA3; đoạn ngắn hơn 3 không tạo được điểm lọc. Hai đầu đoạn không có kết quả lọc hợp lệ: nội bộ là `NaN`, khi xuất bản ghi là `None` và thành ô trống CSV.

Ví dụ, `[100, 100.3, 99.7]` mV tạo giá trị trung tâm 100,0 mV; hai đầu thiếu hỗ trợ. MA3 có gain bằng 1 ở DC nhưng làm thay đổi các thành phần biến thiên theo thời gian. Không bảo đảm bảo toàn mọi biên độ hoặc dạng xung.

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

**Ngưỡng 5 mV và sàn 0,5 mV.** Hiện 0,5 mV là tham số thử nghiệm, chưa có hồ sơ trong tài liệu này chứng minh đó là SD nhiễu của thiết bị thật. Nếu thực nghiệm xác nhận SD của đại lượng phù hợp là 0,5 mV thì 5 mV tương ứng tỷ số biên độ/SD bằng 10. Điều đó chưa tự xác lập LOQ nồng độ. Định lượng chất cần đường hiệu chuẩn, độ nhạy đáp ứng và kiểm tra độ chính xác/độ chụm tại mức cần định lượng; xem [ICH Q2(R2)](https://database.ich.org/sites/default/files/ICH_Q2%28R2%29_Guideline_2023_1130_ErrorCorrection_2025.pdf).

Ở PGA ±2,048 V, một LSB ADS1115 tương ứng 0,0625 mV theo thang quy đổi. LSB khác với RMS nhiễu toàn hệ thống; không suy ra trực tiếp sàn 0,5 mV từ số bit hoặc LSB. Sàn dưới của thang đo Hampel cũng cần kiểm tra xem có phù hợp SD thực của từng kênh hay không.

**Ngưỡng 1900 mV.** Đây là mức phòng ngừa bằng khoảng 92,8% giá trị PGA một phía 2048 mV. Tỷ lệ này chưa chứng minh OPT101 bắt đầu phi tuyến tại 1900 mV. Giới hạn đầu ra OPT101 phụ thuộc nguồn cấp và điều kiện tải, còn giới hạn ADC phụ thuộc PGA và miền điện áp đầu vào cho phép. Cần kiểm tra tuyến tính và clipping trên mạch thật trước khi chốt; xem [OPT101](https://www.ti.com/lit/ds/symlink/opt101.pdf) và [ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf).

**Các ngưỡng 2%, 20%, 50%, 8 mẫu và dung sai nhiệt/ánh sáng.** Đây là tiêu chí kỹ thuật ban đầu nhằm kiểm tra độ ổn định và mức hỗ trợ dữ liệu, chưa phải hằng số suy ra từ định luật vật lý. Phải chọn theo mục tiêu sai số, tỷ lệ loại nhầm/bỏ sót chấp nhận được và kết quả khảo sát độc lập.

Quy trình xác lập tiếp theo: đo dark lặp lại theo kênh ở các điều kiện nguồn/nhiệt thích hợp; đo mẫu trắng và mẫu ổn định; khảo sát tuyến tính khi thay mức quang; chèn hoặc tạo biến cố có kiểm soát; chọn ngưỡng trên dữ liệu phát triển rồi đánh giá trên lần đo/ngày đo khác. Ghi số mẫu, điều kiện, thống kê, hash nguồn và phiên bản cấu hình. Không chỉnh ngưỡng chỉ để một lần đo bất lợi trở thành đạt.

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

### 5.4. Ví dụ quyết định tại biên và đầu ra

- Giữ các điều kiện khác hợp lệ: $I_{raw}=4.99$ mV bị `WEAK_SIGNAL`, đúng 5,00 mV không bị riêng cờ này. Một pha raw đúng 1900 mV bị `SATURATION` dù hiệu sau trừ nền nhỏ.
- Cụm 30 frame có 6 frame bị loại: tỷ lệ 20%, đạt riêng tiêu chí tỷ lệ. Có 7 frame bị loại: 23,33%, `HIGH_REJECT_RATE`.
- Cụm 30 frame ổn định liên tục có thể có `n_valid=30`, `n_filtered=28`. Hai điểm biên được giữ trong dữ liệu truy vết nhưng không vào tập sạch.
- Nếu loại một spike ở giữa cụm 30 frame, MA3 có thể còn 25 điểm do đoạn bị tách. Không nối hai phía của spike để tạo thêm giá trị lọc.
- `REMEASURE` nghĩa là không xuất điểm của cụm vào tập sạch. Dữ liệu nguồn, frame đã xử lý và thống kê vẫn được giữ để điều tra; không “hủy” hoặc xóa bằng chứng cụm đo.

Điểm được xuất khi `frame_decision=KEEP`, `group_decision=ACCEPTED` và có kết quả lọc hữu hạn ở cả ba kênh, tương ứng `accepted_for_analysis=true`. Bảng đầu ra cụ thể xem [ARCHITECTURE.md](ARCHITECTURE.md#outputs). Các alias `spec-*`/`map-*` được giữ để liên kết tài liệu cũ tiếp tục sử dụng được; chúng không xác nhận số mục của Proposal.
