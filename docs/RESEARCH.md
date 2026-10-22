# Nghiên cứu mô phỏng: mô hình, benchmark và hợp đồng đánh giá

Tài liệu phụ trách mô hình mô phỏng, ứng viên, tiêu chí, lưới khảo sát và schema báo cáo. Nguồn: [simulation.py](../nir_pipeline/simulation.py), [compare_filters.py](../scripts/compare_filters.py), [simulation_ext.py](../nir_pipeline/simulation_ext.py), [filters_ext.py](../nir_pipeline/filters_ext.py), [research.py](../nir_pipeline/research.py), [research_study.py](../scripts/research_study.py).

Lệnh chạy: [MANUAL.md](MANUAL.md). Thuật toán/QC vận hành: [SPECIFICATIONS.md](SPECIFICATIONS.md). Số liệu và giải trình: [DEFENSE_GUIDE.md](DEFENSE_GUIDE.md). Kết quả mô phỏng là `SIMULATION_ONLY`; đề xuất ngưỡng kênh là `PROVISIONAL_ESTIMATE_NOT_VALIDATED`, kể cả khi khai báo nguồn thật.

<a id="research-scope"></a>

## 1. Quy trình nghiên cứu và hai công cụ so sánh

Giai đoạn hiện tại thực hiện [bốn yêu cầu Simulation-First](../README.md#bon-yeu-cau):

1. Công bố mô hình tín hiệu/nhiễu, biến cố, cấu hình, tập ứng viên và tiêu chí trước khi đánh giá.
2. Khảo sát và chọn trên development; giữ truth tách khỏi đầu vào pipeline.
3. Cố định lựa chọn, đánh giá bằng seed không giao development; nếu chỉnh tiếp sau validation, dùng tập kiểm chứng mới.
4. Báo cáo sai số, hỗ trợ, QC, đồ thị và các trường hợp thất bại cùng mã/config/seed/hash để tái lập. Tích hợp và xác nhận phần cứng là giai đoạn sau.

Các khảo sát hiện có chưa bao phủ mọi mức quang, tần số/thời lượng lỗi hoặc tham số; hai CLI benchmark chưa tự tạo đồ thị.

- `scripts/compare_filters.py` dùng `simulation.py`, 19 kịch bản, ba phương án theo config và chọn bằng RMSE nhóm `stable`. Validation đổi seed trong cùng mô hình. Hợp đồng giữ tại [hợp đồng benchmark ba phương án](#comparison-contract).
- `scripts/research_study.py filters` dùng `simulation_ext.py`, 14 cấu hình cố định, tín hiệu dừng và động, tiêu chí đa mục tiêu; validation đổi cả seed và mô hình nhiễu/tín hiệu. Các lệnh con khác khảo sát lỗi, ngưỡng hoặc từng bước xử lý.

Hai simulator trả `(rows, truth)` riêng. Nhánh mở rộng có `I<λ>_signal_mv` trong truth, khác `I<λ>_true_mv` của simulator cũ. Các hàm đánh giá gọi pipeline trên `rows`, chỉ dùng truth sau xử lý để tính sai số/nhãn. Benchmark trong bộ nhớ không kiểm tra toàn bộ đường CSV, capture sidecar hoặc logger.

`filter.method` của pipeline vận hành vẫn chỉ nhận `none`, `moving_average`, `savgol`. Các tên `median5`, `ema_0p3`, `kalman_q0p01` là tên ứng viên nghiên cứu, không phải giá trị config hợp lệ. Thay phương án vận hành cần triển khai, kiểm thử và đồng bộ hợp đồng riêng.

<a id="comparison-contract"></a>

### 1.1. Benchmark ba phương án: CLI, tiêu chí và kết quả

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

## 2. Mô hình tín hiệu và nhiễu

<a id="simulation-noise"></a>

### 2.1. Simulator gốc và công thức nhiễu

Trong [`simulate()`](../nir_pipeline/simulation.py), trước các biến cố được chèn, nhiễu cường độ kênh $c$ tại frame $i$ có dạng:

$$\sigma_c=k\sqrt{\sigma_{0,c}^2+(\beta_cL_c)^2},\qquad e_{c,i}=\sigma_c\left(\sqrt r\,z_i+\sqrt{1-r}\,z_{c,i}\right).$$

$L_c$ là mức thật của cụm, đã gồm hệ số biến thiên khi nạp lại mẫu; $z_i$ và $z_{c,i}$ là các lần rút Gaussian chuẩn độc lập. $k$ là `--noise-scale`, $r$ là `--correlation`; $\sigma_{0,c}$ và $\beta_c$ lần lượt là `noise_sigma0_mv` và `noise_rho` trong cấu hình. **`noise_rho` là hệ số phụ thuộc mức tín hiệu, khác tham số tương quan giữa kênh.** Giá trị mặc định $\sigma_0=0.5$ mV, $\beta=0$, $k=1$, $r=0.3$. Các lần rút nhiễu ở những frame khác nhau độc lập theo thời gian; tăng $r$ không tạo drift hoặc nhiễu màu theo thời gian.

`noise-scale` chỉ thay thang nhiễu cường độ trong biểu thức này. Nó không đồng thời thay jitter dark 0,015 mV, lượng tử hóa ADC, độ dao động telemetry, biên độ/thời lượng biến cố hoặc sàn quyết định Hampel `noise_floor_mv`. Tương quan quan sát sau trừ nền, lượng tử hóa và chèn lỗi không nhất thiết đúng bằng $r$. Mức danh định ba kênh là 300/310/320 mV, cùng hệ số ngẫu nhiên đều trong [0,65; 1,1) cho mỗi cụm nếu không bật `--fixed-optics`, rồi thêm hệ số nạp lại mẫu Gaussian SD 0,0005. Đây là giả thiết mô phỏng, không phải phân phối đã đo trên thiết bị.

CLI `generate_fake_data.py` hỗ trợ chọn `--scenarios`, `--fixed-optics`, mức nhiễu và tương quan ở chế độ sinh frame thông thường. Nhánh riêng `--temperature-calibration` gọi fixture năm mức nhiệt với nhiễu cố định của fixture; nó không sử dụng các tùy chọn `--scenarios`, `--noise-scale`, `--correlation` để thay mô hình, dù simulation manifest hiện vẫn ghi các đối số CLI. Khi dùng nhánh nhiệt, giữ mặc định các tùy chọn đó và đọc `temperature_calibration=true`, không suy diễn chúng là một phép stress đã được áp dụng.

<a id="extended-simulator"></a>

### 2.2. Simulator mở rộng: API và kịch bản

`simulate_ext(config, seed=42, n=30, scenarios=("stable",), magnitude=None, noise_model="white", phi=0.3, noise_scale=1.0, correlation=0.3, real_change=False, session="EXT_01")` sinh một cụm cho mỗi kịch bản. Yêu cầu `n` nguyên ≥ 10, tên kịch bản hợp lệ và không trùng, `noise_scale` hữu hạn dương, `0≤correlation<1`, `-1<phi<1`. API hỗ trợ `magnitude` là số chung hoặc dict theo tên; CLI chỉ dùng lưới và kịch bản đã định trong mã.

Mức danh định cố định là **300/310/320 mV**, không có hệ số nạp lại mẫu như `simulate()`. Nhiễu ba kênh có cùng công thức trộn thành phần chung/riêng như [mô hình gốc](#simulation-noise), nhưng sigma được tính ở mức danh định trước khi áp dụng lỗi, kể cả khi `weak_1050` hạ tín hiệu. `correlation` là hệ số trộn giữa kênh; `phi` là tham số tương quan thời gian của AR1. Hai đại lượng không thay thế nhau.

`unit_series()` có bốn lựa chọn:

- `white`: Gaussian chuẩn độc lập.
- `ar1`: truy hồi `x[i]=phi*x[i-1]+e[i]`, bỏ 50 điểm đầu rồi nhân `sqrt(1-phi²)`; phương sai đơn vị là tính chất mục tiêu của mô hình, không ép SD từng chuỗi bằng 1.
- `pink`: tạo phổ FFT với biên độ chia cho `sqrt(f)`, lấy n điểm đầu của chuỗi dài 2n rồi chuẩn hóa chính chuỗi đó về mean 0, SD 1. Đây là fixture nhiễu màu hữu hạn.
- `student_t`: Student-t với 3 bậc tự do, chia `sqrt(3)` để có phương sai lý thuyết 1; đuôi nặng hơn Gaussian.

`FAULTS`/`EXT_SCENARIOS` gồm 13 kịch bản, 12 kịch bản lỗi. Biên độ mặc định và phép chèn:

- `stable`: không chèn lỗi.
- `spike`: cộng **30 mV** vào kênh 940 ở `n//2`; chỉ frame này có nhãn `expected_frame_fault=true`.
- `step`: giảm **10%** từ giữa cụm; `drift`: giảm tuyến tính đến **8%** ở cuối cụm.
- `random_walk`: cộng dồn bước Gaussian có SD **0,004** theo tỷ phần, tác động chung cả ba kênh.
- `tremor_sine`: nhân `1+0,05*sin(2π*0,37*t+pha_ngẫu_nhiên)`, với t theo giây từ cadence. `tremor_burst`: đoạn 3–5 frame nhân ngẫu nhiên trong **[0,95;1,05)**, giữa các đoạn có khoảng cách ngẫu nhiên.
- `ambient_flicker`: mỗi frame có xác suất 1/3 bật biến cố; cộng riêng từng pha một mức đều từ 0 đến **4 mV**. `lid_open`: cộng **40 mV** cho cả ba pha ở một phần ba giữa cụm. `dark_offset`: cộng **8 mV** cho cả ba pha trong toàn cụm.
- `weak_1050`: thay mức riêng 1050 nm bằng **4 mV**; hai kênh còn lại giữ mức danh định.
- `temp_ramp`: nhiệt tăng **0,08 °C/s** quanh 25 °C, đồng thời nhân cường độ bằng các hệ số `ALPHA_TRIAL` 0,003/0,004/0,005 mỗi °C.
- `combined`: với thang mặc định 1, kết hợp `random_walk=0,003`, `tremor_burst=0,03`, `spike=20 mV`, `temp_ramp=0,03 °C/s`, `ambient_flicker=2 mV`. Không phải tổng các biên độ mặc định độc lập phía trên.

Mặc định step/drift/random-walk là nhiễu làm lệch quan sát, truth giữ mức hằng. `real_change=True` đưa ba biến đổi này vào **tín hiệu thật**, phục vụ đo khả năng bám biến thiên. Các nhiễu khác vẫn là nhiễu; cờ này không chuyển toàn bộ lỗi thành truth. Nhãn `group_should_remeasure` là gợi ý từ loại kịch bản/biên độ, không phải kết quả QC thực tế hoặc nhãn xác lập thực nghiệm cho mọi mức quét.

Nền tối có nhiễu 0,015 mV; các pha được clip theo PGA và lượng tử hóa với `LSB=PGA/32768`. Telemetry giả dùng mức môi trường lớn nhất của ba pha: ch0 = `12+round(8*ambient_mv)`, ch1 = `4+round(3*ambient_mv)`, lux = `0,0025+0,02*ambient_mv`. Ánh xạ mV → counts/lux chỉ là giả thiết mô phỏng, khác đơn vị của từng cổng QC.

Ở cadence mặc định 500 ms, sin 0,37 Hz nằm dưới Nyquist 1 Hz; không phải phép thử khôi phục tín hiệu đã alias. Fixture này chưa đại diện phổ rung tay thật và không thay nhánh burst 50/100/150 Hz. CLI nghiên cứu chưa nhận `--noise-model`, `--phi`, `--correlation`, `--magnitude` hoặc `--real-change`; muốn thay các yếu tố này phải gọi API hoặc sửa thiết kế thí nghiệm có lưu mã.

<a id="extended-filters"></a>

## 3. Mười bốn cấu hình lọc và cách chọn

`FILTERS` khai báo đúng 14 tên:

- `none`; `ma3`, `ma5`, `ma7`: trung bình trượt đối xứng W=3/5/7.
- `median3`, `median5`: median trượt đối xứng W=3/5; đây là bộ làm mượt, khác Hampel đánh mask trước đó.
- `sg5_2`, `sg7_2`, `sg7_3`: Savitzky–Golay với (W,p) tương ứng (5,2), (7,2), (7,3).
- `ema_0p5`, `ema_0p3`, `ema_0p2`: `y[0]=x[0]`, `y[i]=a*x[i]+(1-a)*y[i-1]`.
- `kalman_q0p01`, `kalman_q0p1`: Kalman vô hướng cho trạng thái random-walk, `R=noise_floor_mv²`, `Q=q_ratio*R`, `xhat[0]=x[0]`, `P[0]=R`. Mỗi bước tăng P bằng Q, tính `K=P/(P+R)`, cập nhật xhat và `P=(1-K)*P`.

`filter_frames()` nhận `I<λ>_input_mv`, lọc riêng từng kênh trên đoạn `KEEP` do [contiguous_segments()](../nir_pipeline/signals.py) xác định. Cửa sổ đối xứng bỏ W//2 điểm mỗi đầu; đoạn ngắn hơn W không có đầu ra. EMA/Kalman khởi tạo lại theo từng đoạn và bỏ **hai điểm đầu**, đoạn ngắn hơn 3 không có hỗ trợ. Đây là quy tắc warm-up cố định, chưa chứng minh đã hội tụ cho mọi Q/R. `NaN` là không có hỗ trợ, không phải số 0.

Development (`DEV_SCENARIOS`) gồm `white`, `ar1_0.3` là dừng; `step_real`, `drift_real` là động. Validation (`VAL_SCENARIOS`) gồm `ar1_0.7`, `pink`, `student_t` là dừng; `step_real_pink`, `random_walk_real` là động. Cả hai dùng cùng simulator mở rộng và mặc định `noise_scale=1`, `correlation=0,3`; đổi mô hình chưa tạo được đối chứng vật lý độc lập.

Với từng seed/kịch bản, pipeline tạo mask một lần. Gọi `C` là giao hỗ trợ hữu hạn của **cả 14 ứng viên và cả ba kênh**. Với mỗi kịch bản s, gộp SSE rồi chia tổng số giá trị `3*|C|` trên các seed để lấy `RMSE(f,s)`. Tỷ số `r(f,s)=RMSE(f,s)/RMSE(none,s)` dùng làm đầu vào cho trung bình nhân qua các kịch bản:

- `stationary_rel_rmse`: trung bình nhân các tỷ số ở kịch bản dừng.
- `dynamic_rel_rmse`: trung bình nhân các tỷ số ở kịch bản động.
- `transition_rel_rmse`: trung bình nhân tỷ số chỉ trên `abs(i-n//2)≤3`, tối đa bảy điểm giữa **mỗi kịch bản, kể cả kịch bản dừng**; đây chưa phải độ trễ hoặc overshoot.
- `support_fraction`: tổng điểm có hỗ trợ riêng ứng viên chia tổng điểm `KEEP`, gộp mọi seed/kịch bản; không phải chia tổng frame raw.

Quy tắc mặc định: chọn ứng viên có `stationary_rel_rmse` nhỏ nhất với `support_fraction≥0,85` và `dynamic_rel_rmse≤1,5`. Không có ứng viên đủ điều kiện thì `recommended=null`. `transition_rel_rmse` chỉ được báo cáo, không nằm trong ràng buộc chọn. `pareto_front` tối thiểu hóa bộ ba sai số dừng, sai số động, `1-support_fraction`; nó không dùng sai số chuyển tiếp.

`filter_study()` cố định `development.recommended` trước khi chạy validation, lưu `validation.selected_from_development` và `selected_metrics`. `validation.summary.recommended` cũng được tính để mô tả validation, **không thay lựa chọn đã cố định**. `rank_by_stationary_rel_rmse` xếp theo sai số dừng của toàn bộ ứng viên validation, chưa lọc bằng hai ràng buộc. Thứ hạng này có thể thấp dù ứng viên đã chọn vẫn đáp ứng các ràng buộc.

Chỉ số không yêu cầu cụm `ACCEPTED`; tín hiệu động có thể bị QC dừng yêu cầu đo lại mà vẫn được chấm sai số bám. Kết quả này không cho phép đưa cụm đó vào `clean_dataset.csv`. Các trường SSE bằng 0 khi không hỗ trợ phải đọc cùng bộ đếm 0; `_pool()` trả `None` khi tổng số giá trị bằng 0. Hàm tổng hợp/Pareto hiện giả định bộ kịch bản mặc định có đủ chỉ số; chưa có xử lý tổng quát cho mọi thiết kế API thiếu loại dừng/động hoặc mất toàn bộ hỗ trợ.

<a id="fault-sweep"></a>

## 4. Quét biên độ lỗi và khoảng Wilson

`fault_sweep()` dùng cùng dải seed cho từng mức biên độ; `summarize_sweep()` gộp tỷ lệ phát hiện và khoảng Wilson với z=1,96 (xấp xỉ 95%). Với `spike`, phát hiện nghĩa là frame chèn lỗi bị `REJECT` bởi bất kỳ cơ chế nào; ở mức 0 dùng frame giữa làm đối chứng. Với mọi lỗi khác, phát hiện nghĩa là cụm có quyết định `REMEASURE`, không phân biệt cờ nguyên nhân.

`SWEEP_GRIDS` hiện có 81 mức cộng dồn cho 12 lỗi:

- `spike` (mV): 0, 1, 2, 3, 5, 10, 20, 30, 50.
- `step` (tỷ phần): 0; 0,005; 0,01; 0,02; 0,03; 0,05; 0,1.
- `drift` (tỷ phần tổng): 0; 0,005; 0,01; 0,02; 0,04; 0,08.
- `random_walk` (SD tỷ phần mỗi frame): 0; 0,001; 0,002; 0,004; 0,008.
- `tremor_sine`, `tremor_burst` (biên độ tỷ phần): 0; 0,005; 0,01; 0,02; 0,05; 0,1.
- `ambient_flicker` (mV): 0; 0,5; 1; 2; 4; 8. `lid_open` (mV): 0; 1; 2; 5; 10; 40.
- `dark_offset` (mV): 0; 1; 2; 3; 4; 6; 8.
- `weak_1050` (mức tín hiệu mV): **310, 50, 20, 10, 8, 6, 5, 4, 3, 2, 1**, giảm dần khi lỗi nặng hơn.
- `temp_ramp` (°C/s): 0; 0,01; 0,02; 0,04; 0,05; 0,06; 0,08.
- `combined` (thang chung): 0; 0,25; 0,5; 1; 2.

`first_magnitude_rate>=0.5/0.95` là **phần tử đầu tiên trong thứ tự lưới** đạt tỷ lệ điểm tương ứng; không nội suy, không ép đơn điệu và không yêu cầu cận dưới Wilson đạt 50%/95%. Với `weak_1050`, đây là mức tín hiệu giảm dần, không phải lỗi cộng tăng dần. `null` nghĩa là chưa gặp mức đạt trong lưới, không chứng minh bất khả phát hiện. Tỷ lệ phát hiện cụm có thể tăng do cờ khác lỗi chủ đích, cần đọc `group_flags`.

<a id="threshold-sweep"></a>

## 5. Quét ngưỡng QC và cách đọc TPR/FPR

`build_panel()` tạo **14 cụm/seed**: ba âm tính `stable_white`, `stable_ar1` (phi=0,3), `stable_pink`; 11 dương tính là các mục `FAULTS` có nhãn lỗi cụm. `spike` không thuộc dương tính cấp cụm vì một frame xung có thể được loại mà không yêu cầu đo lại cả cụm.

`THRESHOLD_GRIDS` có bảy tham số, tổng 42 giá trị:

- `channels.*.weak_min_mv`: 1, 2, 3, 5, 8, 10, 20 mV.
- `group_qc.max_cv_percent`: 0,5; 1; 1,5; 2; 3; 5; 10%.
- `group_qc.max_trend_fraction`: 0,005; 0,01; 0,02; 0,03; 0,05; 0,1.
- `hampel.k`: 2; 2,5; 3; 4; 5; 6.
- `group_qc.max_reject_fraction`: 0,05; 0,1; 0,2; 0,3; 0,5.
- `channels.*.dark_excess_mv`: 0,5; 1; 2; 3; 5; 8 mV.
- `temperature.max_slope_c_per_s`: 0,01; 0,02; 0,05; 0,1; 0,2 °C/s.

Mỗi lượt sao chép config, đổi **một** tham số rồi `validate_config()`; wildcard `*` đổi cùng giá trị cho cả ba kênh. Các giá trị khác giữ nguyên. `is_current` ở đường wildcard hiện so với kênh đầu tiên, nên không có nghĩa cả ba kênh đều bằng giá trị đó khi dùng config bất đối xứng. Config không hợp lệ được ghi dòng `INVALID_CONFIG: ...` thay vì cho ra TPR/FPR giả.

`TPR=TP/số_cụm_dương`, `FPR=FP/số_cụm_âm`, với positive prediction là `REMEASURE`. `tpr_ci`, `fpr_ci` là khoảng Wilson theo số cụm; `negative_frame_reject_rate` là tỷ lệ frame âm tính bị loại; `per_fault_tpr` tách theo loại lỗi. Đây là các điểm đánh đổi TPR/FPR trên panel mặc định, **chưa xuất AUC, ngưỡng tối ưu, đồ thị ROC hoặc validation tự động**. Nhãn dương là định nghĩa thí nghiệm, chưa phải nhãn lâm sàng hay bằng chứng mọi lỗi mặc định đều bị phát hiện. Chọn trên development rồi chạy lại bằng seed mới, không tối ưu tiếp trên tập xác nhận.

<a id="ablation"></a>

## 6. Ablation từng bước

`ablation()` so sáu giai đoạn: `S0_raw_on`; `S1_dark_pre_only=on-pre`; `S2_dark_mean=on-(pre+post)/2`; `S3_physical_gate` dùng tín hiệu S2 với mask cổng; `S4_hampel` dùng S2 sau mask Hampel; `S5_ma3` gọi `filter_segments(..., "moving_average")` trên đoạn còn lại.

Tên S5 là `ma3`, nhưng cửa sổ thực lấy từ **`config.filter.ma_window`**; chỉ là MA3 nếu config giữ W=3. Lệnh mặc định khảo sát bảy kịch bản: `stable`, `spike`, `ambient_flicker`, `dark_offset`, `tremor_burst`, `random_walk`, `combined`. API hỗ trợ đổi `noise_model` và ngưỡng sai số lớn `bad_mv` (mặc định 3 mV); CLI chưa cung cấp các tùy chọn này.

Sai số gộp kênh/seed **trên hỗ trợ riêng của mỗi bước**, khác phép so sánh cùng giao ở mục 3. `kept_fraction` chia số frame có đủ ba giá trị cho tổng raw; `contaminated_fraction_of_kept` là tỷ lệ trong số đó có ít nhất một kênh sai số tuyệt đối **>3 mV**. Không hỗ trợ thì RMSE/tỷ lệ nhiễm để trống trong CSV (`None`), không phải hoàn hảo bằng 0.

Ablation không thực hiện đầy đủ bước quyết định cụm hoặc điều kiện xuất tập sạch. Dù `physical_gate()` có thể tính giá trị bù nhiệt, các giá trị S2–S4 vẫn dùng hiệu raw; S5 có thể dùng `I_input` đã bù nếu bật mô hình. Vì vậy cần giữ bù nhiệt tắt như config mặc định khi diễn giải đây là ablation riêng trừ nền/gate/Hampel/MA. Không lấy RMSE giảm sau loại nhiều điểm làm bằng chứng duy nhất về lợi ích của một bước.

<a id="channel-thresholds"></a>

## 7. Ước lượng ngưỡng riêng từng kênh

`estimate_channel_thresholds(records, config, data_source, weak_factor=10, excess_factor=3, min_frames=10)` yêu cầu khai báo nguồn `real`/`simulation`, ≥10 bản ghi và duy nhất một tuple `(session_id, boot_id, sample_id)`. Đây là các kiểm tra cấu trúc; hàm **chưa xác nhận nhóm ổn định bằng QC**, cùng nồng độ/cuvette hoặc tính đầy đủ của capture sidecar.

Với mỗi kênh, đặt `D=(pre+post)/2`, `I=on-D`, `q=PGA/32768`, SD mẫu `ddof=1`:

1. `noise_floor_mv=max(SD(I),q)`; đồng thời gán `noise_sigma0_mv` bằng sàn vừa tính.
2. `weak_min_mv=10*noise_floor_mv`. Nếu `mean(I)<3*weak_min_mv`, dừng và yêu cầu sửa quang/driver trước, kể cả khi chỉ kênh 1050 yếu.
3. `dark_baseline_mv=median(D)`.
4. `dark_excess_mv=max(3*SD(D),5*q)`; `dark_drift_mv=max(3*SD(post-pre),5*q)`.
5. Nối `-chan` vào `config_version`, kiểm tra config mới, không tự sửa file cấu hình đầu vào.

Các hệ số 10 và 3 là mặc định API, chưa có đối số CLI; đây là heuristic điện áp, không phải LOQ nồng độ. Các ngưỡng bão hòa, `noise_rho`, telemetry, nhiệt và QC cụm giữ nguyên từ cấu hình gốc. `noise_sigma0_mv` mới tác động đến simulator nếu dùng config đề xuất để sinh dữ liệu sau đó.

CLI `channel-thresholds` lọc theo `--sample`. **Hiện `bad` từ `read_csv()` không được kiểm tra**, không gọi `capture_evidence()` hoặc `process_records()`, và không có `--acquisition-config`. Trước khi dùng cần chạy pipeline/validate riêng, kiểm tra bản ghi cách ly, tính ổn định, metadata, raw/sidecar và ghi nguồn. `--data-source real` chỉ là khai báo của người vận hành, không tạo profile `EMPIRICAL` hoặc xác nhận thống kê.

Đầu ra là `config_proposed.json` và `summary.json`, trạng thái `PROVISIONAL_ESTIMATE_NOT_VALIDATED`. Báo cáo chứa `data_source`, số frame và các ước lượng kênh, **chưa có hash input/config, môi trường hoặc danh tính mã**. Giữ riêng các bằng chứng đó. Khi phân tích lại raw cũ bằng config `-chan`, dùng `signal_processing.py --acquisition-config <config_lúc_thu>` nếu phần cứng giống hệt; nếu không, `config_version` khác sẽ bị `CONFIG_MISMATCH`.

<a id="research-cli"></a>

## 8. Đối số CLI và giới hạn cần biết

Cú pháp: `python scripts/research_study.py [đối_số_chung] <lệnh_con> [đối_số_lệnh_con]`. Các đối số chung phải đặt **trước** tên lệnh con: `--config` (mặc định `calibration_config.json`), `--output` (bắt buộc, chưa tồn tại), `--seed` (1000, không âm), `--trials` (20, nguyên 1–1000), `--n` (30, nguyên ≥10).

- `filters`: `--validation-seed` mặc định 2000; số seed validation bằng `--trials`; từ chối giao development. `--min-support=0.85`, `--dynamic-limit=1.5` đặt tiêu chí chọn. **Số frame thực là `max(n,60)`**, nhưng `summary.json.n` hiện vẫn lưu n đã truyền. Dùng `--n 60` để báo cáo không mơ hồ. Chưa có đối số `--validation-trials`; seed validation âm và miền/hữu hạn của hai ràng buộc chưa được CLI kiểm tra tường minh, cần dùng giá trị hợp lệ.
- `fault-sweep`: `--faults` chọn một hay nhiều tên trong 12 lỗi; mặc định tất cả; không nhận lưới biên độ tùy ý.
- `threshold-sweep`: `--params` chọn trong bảy đường tham số ở mục 5; mặc định tất cả; không tự chọn ngưỡng.
- `ablation`: `--faults` mặc định bảy kịch bản ở mục 6; argparse chưa đặt `choices`, tên không hợp lệ được simulator từ chối.
- `channel-thresholds`: bắt buộc `--input`, `--sample`, `--data-source`. Các đối số seed/trials/n chung vẫn được kiểm tra và ghi vào báo cáo, nhưng **không điều khiển phép ước lượng trên CSV**; số bản ghi thực nằm ở `n_frames`.

Không có `--plots` trong CLI này. Nên dùng danh sách kịch bản/tham số không trùng và lưu toàn bộ lệnh; một số API/tham số mở rộng chưa có kiểm tra phòng vệ như CLI benchmark cũ.

<a id="research-outputs"></a>

## 9. Hợp đồng tệp kết quả và khả năng truy nguyên

Bốn lệnh đầu ghi `metrics.csv`, `summary.json`. Báo cáo có `status=SIMULATION_ONLY`, `command`, `seeds`, `n`, hash cấu hình và metrics, `environment`, `git_commit`, `source_sha256`, `contract_sha256`; không tự sao chép config/mã, không lưu raw/truth hoặc đồ thị. Ngoại lệ `channel-thresholds` được nêu ở mục 7. Các trường đặc thù:

- `filters/metrics.csv`: `seed`, `scenario`, `kind`, `filter`, `n_keep`, `n_support`, `n_common`, `sse_common`, `n_common_values`, `bias_sum_common`, `sse_transition`, `n_transition_values`, `sse_own`, `n_own_values`, `split`. SSE gộp cả ba kênh; `bias_sum_common/n_common_values` mới là bias trung bình khi mẫu số >0. Báo cáo có `development`, `validation`, `validation_seeds`.
- `fault-sweep/metrics.csv`: `fault`, `magnitude`, `unit`, `seed`, `detected`, `n_accepted_frames`, `group_flags`. `summary.curve` có số phát hiện, tổng trial, tỷ lệ, `ci_lo`, `ci_hi`; `summary.crossings` chứa mốc đầu tiên đạt tỷ lệ.
- `threshold-sweep/metrics.csv`: `parameter`, `value`, `is_current`, `status`, `tpr`, `fpr`, `tpr_ci`, `fpr_ci`, `negative_frame_reject_rate`, `per_fault_tpr` nếu config hợp lệ. `summary.panel_size` là số cụm panel, không phải số frame.
- `ablation/metrics.csv`: `fault`, `stage`, `rmse_mv`, `kept_fraction`, `contaminated_fraction_of_kept`, `bad_threshold_mv`.

`_flat()` chuyển dict/tuple ở CSV thành **chuỗi biểu diễn Python**, chẳng hạn `per_fault_tpr` và các khoảng Wilson; đây không phải JSON để đưa thẳng vào `json.loads()`. Dữ liệu lồng trong `summary.json` vẫn là JSON chuẩn.

Thư mục kết quả phải mới. CLI ghi trực tiếp sau tính toán; chưa có staging/rollback nếu ghi lỗi. Hash chỉ xác nhận nội dung đối chiếu, không xác nhận mô hình vật lý. Commit HEAD có thể chưa bao gồm các file nghiên cứu mới; cần giữ cả working tree, config và danh sách hash. Kết quả trong `output/` bị `.gitignore` loại, nên phải lưu riêng hoặc tái lập trước khi dùng làm bằng chứng.

<a id="research-validation"></a>

## 10. Kiểm chứng hiện có và công việc còn lại

[test_research.py](../tests/test_research.py) có 12 bài: bốn simulator, hai filter, sáu research. Ánh xạ từng bài, kết quả năm CLI và các mốc kiểm chứng nằm tại [DEFENSE_GUIDE.md mục 11](DEFENSE_GUIDE.md#extended-research-evidence); [phạm vi CI](ARCHITECTURE.md#arch-4) phân biệt discovery với smoke CLI. Các test chưa bao phủ mọi lưới/tham số hoặc xác nhận thiết bị.

Kết quả định lượng được lưu duy nhất trong [cẩm nang bảo vệ](DEFENSE_GUIDE.md#extended-research-results): đề xuất `median5` thuộc thiết kế đa mục tiêu, MA3 vẫn là baseline vận hành. Các tệp kết quả cục bộ đã được dọn; muốn đối chiếu cần [tái lập](MANUAL.md#extended-research) và lưu riêng báo cáo.
