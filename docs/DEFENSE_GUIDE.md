# Cẩm nang bảo vệ bốn yêu cầu cốt lõi — Project_CE

<a id="simulation-first"></a>

**Phạm vi hiện tại: Simulation-First.** Dự án nghiên cứu, lựa chọn và kiểm chứng xử lý tín hiệu NIR bằng Python trước khi tích hợp phần cứng thật. Bốn yêu cầu được đánh giá bằng mã, dữ liệu mô phỏng có truth riêng, kiểm thử và thí nghiệm tái lập. Firmware/logger là hợp đồng cho giai đoạn sau; chưa có bo/cảm biến không chặn nghiên cứu này.

Tài liệu được hợp nhất theo chuỗi **bài toán → lựa chọn → cơ chế → điều kiện → bằng chứng → giới hạn**, thay các phụ lục cập nhật chồng lên nhau. Đối chiếu ngày **22/10/2026** với working tree tại HEAD `517a8bc`: **87 kiểm thử đạt, không skip**; các số liệu dưới đã được chạy lại trong thư mục tạm, không tạo lại `data/` hoặc `output/` trong dự án. HEAD cần đọc cùng hash mã/config, vì không đại diện đầy đủ working tree.

Ba kết luận phải phân biệt ngay từ đầu:

- **Đã triển khai trong pipeline:** trừ nền ba pha → cổng vật lý → bù nhiệt nếu đủ điều kiện → Hampel → MA3 trên đoạn liên tục → QC cụm.
- **Lựa chọn từ nghiên cứu mở rộng:** `median5` được chọn trong 14 cấu hình theo tiêu chí sai số dừng, sai số động và hỗ trợ đã khai báo. Nó chạy được trong nhánh benchmark, **chưa là `filter.method` được pipeline vận hành chấp nhận**.
- **Trạng thái đo lường:** cấu hình `PROVISIONAL`, phần cứng `UNVERIFIED`, bù nhiệt/đối chứng quang mặc định tắt. Kết quả là `SIMULATION_ONLY`; chưa chứng minh độ chính xác thiết bị hoặc định lượng glucose.

## Mục lục

1. [Bài toán, đại lượng và phạm vi](#pham-vi)
2. [Yêu cầu 1 — Tìm hiểu và chốt thuật toán phù hợp](#yeu-cau-1)
3. [Yêu cầu 2 — Mô phỏng và xử lý tín hiệu sau firmware](#yeu-cau-2)
4. [Yêu cầu 3 — Dùng Python để lọc nhiễu](#yeu-cau-3)
5. [Yêu cầu 4 — Điều kiện loại/chấp nhận và QC](#yeu-cau-4)
6. [Câu hỏi phản biện và cách trả lời](#phan-bien)
7. [Tái lập, lưu bằng chứng và đọc đầu ra](#tai-lap)
8. [Ánh xạ bốn yêu cầu tới mã và kiểm thử](#doi-chieu)
9. [Bảy nguyên tắc lập luận và nguồn tham khảo](#giai-thich-sua-doi)
10. [Tiêu chí công nhận và phần còn thiếu](#source-mapping)
11. [Kết quả kiểm chứng, điều kiện và hash](#extended-research-update)
12. [Phạm vi nghiệm thu Simulation-First](#simulation-first-four-requirements)

<a id="pham-vi"></a>

## 1. Bài toán, đại lượng và phạm vi

### 1.1. Cần ước lượng cái gì?

Mỗi frame có ba pha `dark_pre`, `on`, `dark_post` cho từng kênh **850, 940, 1050 nm**, cùng nhiệt độ, ánh sáng môi trường, cấu hình và clock. Đại lượng xử lý là **điện áp mV** của chuỗi cảm biến–ADC sau trừ nền, chưa phải công suất quang tuyệt đối hoặc nồng độ.

Trong một cụm đo giữ nguyên mẫu, hình học quang và nguồn phát, mục tiêu vận hành là ước lượng mức quang **gần dừng**. Xung thưa có thể loại ở cấp frame; biến động kéo dài hoặc điều kiện đo không đạt dẫn tới đo lại cả cụm. Vì vậy, “lọc thành đường phẳng” không phải mục tiêu nghiệm thu: phải giảm sai số mà không che điều kiện đo xấu.

Mỗi bước sóng là một chuỗi theo thời gian. Không dùng ba bước sóng làm cửa sổ ba điểm; điều đó sẽ trộn các đại lượng khác nhau. Cụm được xác định bằng các lần xuất hiện liên tiếp của `(session_id, boot_id, sample_id)` và có `group_id=session:boot:sample:first_run_order`; không gom lại các lần đo cách xa nhau.

### 1.2. Nhiễu cộng, nhiễu nhân và biến cố

Mô hình khái niệm của pha ON:

$$S_{\lambda,on}(t)=G_\lambda(t)I_{\lambda,true}(t)+D_\lambda(t)+\eta_\lambda(t)+\xi_\lambda(t).$$

- `D`: nền cộng do offset, dòng tối và ánh sáng nền thu được. Trừ dark nhằm giảm sai lệch này.
- `G`: hệ số nguồn phát/độ nhạy/hình học hiệu dụng. Suy giảm cố định, bẩn cuvette hoặc đổi nhiệt có thể tác động qua đây; trừ dark không tự sửa được.
- `η`: nhiễu ngẫu nhiên. Làm mượt có thể giảm nó trong điều kiện thích hợp.
- `ξ`: xung hoặc biến cố. Cần phát hiện/đánh mask hoặc yêu cầu đo lại, không mặc nhiên coi là nhiễu nhỏ để lấy trung bình.

Các tên “rung tay”, “bọt khí”, “hở sáng” là giả thuyết nguyên nhân; mã chỉ quan sát được biến đổi điện áp/telemetry. Một cờ QC không đủ để chẩn đoán duy nhất nguyên nhân vật lý.

### 1.3. Beer–Lambert đặt bối cảnh, chưa phải đầu ra hiện tại

Trong các giả thiết của phép đo hấp thụ phù hợp:

$$A_{10,\lambda}=-\log_{10}(I_\lambda/I_{0,\lambda})=\varepsilon_\lambda c l.$$

Quy ước thập phân và điều kiện băng phổ hẹp được nêu tại [IUPAC — Beer–Lambert](https://goldbook.iupac.org/terms/view/B00626). Dùng tỷ số điện áp thay tỷ số cường độ còn đòi tuyến tính, trừ nền đúng, nguồn/gain/hình học tương ứng; LED hữu hạn băng phổ, tán xạ và ánh sáng lạc cần được đánh giá riêng. Với logarithm tự nhiên, absorbance và hệ số tương ứng đổi theo `ln(10)`.

Repository hiện không tính nồng độ, fit đường glucose hoặc suy ra LOQ từ dữ liệu mô phỏng. Không lấy R² cao của một mô hình gán sẵn đáp ứng theo nồng độ làm bằng chứng cảm biến đo được glucose. Bốn yêu cầu hiện tại thuộc **thuật toán tín hiệu và QC**, chưa phải xác nhận phép phân tích nồng độ.

<a id="yeu-cau-1"></a>

## 2. Yêu cầu 1 — Tìm hiểu và chốt thuật toán phù hợp

### 2.1. “Phù hợp” phải có bài toán và tiêu chí

Một thuật toán chỉ được chọn có ý nghĩa khi chỉ rõ: đại lượng cần giữ, dạng nhiễu, phạm vi tín hiệu, phương án đối chứng, tiêu chí chọn và tập đánh giá chưa dùng để chọn. Không thể chứng minh “tối ưu” chỉ bằng một đồ thị đẹp hoặc một giá trị RMSE trên chính dữ liệu đã chỉnh tham số.

Dự án có **hai thiết kế khác nhau**:

1. **Benchmark baseline:** tín hiệu `stable`, ba cấu hình `none`, MA3, SG5; chọn RMSE gộp thấp nhất. Nó trả lời bộ làm mượt nào tốt hơn trong tập đối chứng hạn chế trên mô hình gần dừng.
2. **Benchmark mở rộng:** 14 cấu hình, gồm nhiễu theo thời gian và biến thiên thật; chọn giảm nhiễu dừng nhưng ràng buộc khả năng bám động và lượng hỗ trợ. Nó kiểm tra đánh đổi mà bài toán baseline chưa xét.

Trong vận hành hiện tại, step/drift kéo dài thường là lỗi đo khiến QC yêu cầu đo lại. Trong benchmark mở rộng, một số step/drift được khai báo là **tín hiệu thật cần giữ**. Đây là thay đổi mục tiêu thí nghiệm có chủ đích; không dùng kết quả bám động để tự cho phép cụm không ổn định vào tập sạch.

### 2.2. Vì sao chia thành nhiều bước thay vì một bộ lọc duy nhất?

- Trừ nền giải quyết offset cộng, không phát hiện mọi rung/chuyển động.
- Gate kiểm tra phép đo còn có ý nghĩa trong miền đang cấu hình; dữ liệu clipping hoặc quá yếu không thể được một bộ làm mượt khôi phục đáng tin cậy.
- Hampel phát hiện xung thưa bằng thống kê bền vững; nó không thay kiểm tra bước nhảy/trôi dài.
- Bộ làm mượt giảm nhiễu trên những đoạn còn hợp lệ; phải công bố số điểm mất hỗ trợ.
- QC cụm kiểm tra giả thiết gần dừng và mức đủ dữ liệu trên tín hiệu chưa làm mượt, tránh dùng đường đã làm phẳng để “cứu” cụm xấu.

Do đó, phần được chốt là **một chuỗi có phân công nhiệm vụ**, không phải tên một bộ lọc được kỳ vọng xử lý mọi nguồn nhiễu.

### 2.3. Những phương án đã tìm hiểu và đánh đổi

**Hampel:** median và MAD cục bộ ít bị một xung đơn kéo lệch hơn mean/SD. Hệ số 1,4826 có ý nghĩa nhất quán Gaussian, không bảo đảm ước lượng SD chính xác từ năm điểm. Dự án dùng mask, không thay ngoại lai bằng median; khác lựa chọn thay số của [MathWorks Hampel](https://www.mathworks.com/help/signal/ref/hampel.html). Cửa sổ có ngoại lai chiếm đa số vẫn có thể dịch median theo lỗi.

**MA3/5/7:** dễ kiểm tra, gain DC bằng 1. Nếu `x=μ+e`, nhiễu độc lập, mean 0, phương sai `σ²`, trung bình W điểm có kỳ vọng μ và phương sai `σ²/W`. Với tương quan:

$$\operatorname{Var}(y_i)=\frac{1}{W^2}\sum_j\sum_k\operatorname{Cov}(e_{i+j},e_{i+k}).$$

Vì vậy, không tự suy ra SD giảm `sqrt(W)` cho AR1/pink. Cửa sổ lớn giảm nhiễu dừng nhưng mất nhiều điểm biên và có thể làm nhòe bước nhảy. Phải đánh giá cả hai mặt. Công thức phương sai là mô hình lý tưởng; mask phụ thuộc dữ liệu có thể làm đổi phân phối đầu vào, nên hiệu quả toàn chuỗi vẫn cần đo bằng benchmark.

**Median3/5:** bộ làm mượt phi tuyến, thường giữ hai mức của một bước nhảy sắc tốt hơn trung bình qua ranh giới. Nó có thể loại cả biến thiên thật ngắn; không bảo toàn mọi dạng tín hiệu. Median sau Hampel vẫn có vai trò vì mặt nạ Hampel chưa loại mọi sai số còn lại.

**SG:** khớp đa thức cục bộ; phù hợp khi cần giữ biến thiên trơn theo mô hình đó. SG5 bậc 2 có hệ số trung tâm `(-3,12,17,12,-3)/35`; tổng bình phương bằng `17/35`, lớn hơn `1/3` của MA3 trong mô hình nhiễu trắng/tín hiệu hằng. Đây là giải thích phương sai, chưa phải phủ định SG trong bài toán khác. Mã dùng `mode='interp'` nhưng không xuất các điểm biên thiếu cửa sổ, theo cách triển khai riêng; xem [SciPy 1.11.4](https://docs.scipy.org/doc/scipy-1.11.4/reference/generated/scipy.signal.savgol_filter.html).

**EMA:** `y[0]=x[0]`, `y[i]=a*x[i]+(1-a)*y[i-1]`, khảo sát a=0,5/0,3/0,2. Làm mượt mạnh hơn có thể gây trễ khi mức thật đổi. Đây là ba cấu hình lọc truy hồi, chưa đại diện mọi IIR.

**Kalman vô hướng:** trạng thái random-walk, `R=noise_floor_mv²`, `Q=q_ratio*R`, với Q/R=0,01/0,1; khởi tạo `xhat=x[0]`, `P=R`. Từng bước dự báo `P←P+Q`, cập nhật `K=P/(P+R)`, `xhat←xhat+K*(x-xhat)`, `P←(1-K)P`. Nó có thể rất tốt trên mức hằng nhưng chậm với biến đổi mà Q/R không mô tả được. Hai cấu hình chưa đủ kết luận về cả họ Kalman.

Toàn bộ ứng viên ở [filters_ext.py](../nir_pipeline/filters_ext.py): `none`, `ma3`, `ma5`, `ma7`, `median3`, `median5`, `sg5_2`, `sg7_2`, `sg7_3`, `ema_0p5`, `ema_0p3`, `ema_0p2`, `kalman_q0p01`, `kalman_q0p1`. Đây là **14 cấu hình**, không phải 14 họ phương pháp độc lập.

<a id="benchmark-results"></a>

### 2.4. So sánh công bằng và chống chọn lại bằng validation

Trên mỗi seed/kịch bản, pipeline tạo mặt nạ `KEEP` một lần. Mọi ứng viên dùng cùng mặt nạ. Với seed a và kịch bản s, gọi `C_{a,s}` là giao các điểm đủ đầu ra hữu hạn ở ba kênh và mọi ứng viên trong **cùng một benchmark**:

$$RMSE_{f,s}=\sqrt{\frac{\sum_a\sum_{i\in C_{a,s}}\sum_\lambda(\widehat I_{f,\lambda,a,s,i}-I_{true,\lambda,a,s,i})^2}{\sum_a3|C_{a,s}|}}.$$

Các I trong tổng thuộc đúng seed a, kịch bản s và điểm i. Phải cộng SSE rồi chia số giá trị trước khi căn; không lấy trung bình tùy ý các RMSE. Giao ba phương án khác giao 14 phương án, nên không trộn trị số trực tiếp giữa hai thiết kế. Thiếu hỗ trợ phải đọc cùng số đếm, không coi ô trống là sai số bằng 0.

Benchmark mở rộng tính `r(f,s)=RMSE(f,s)/RMSE(none,s)`, rồi trung bình nhân theo các kịch bản dừng/động để có `stationary_rel_rmse`/`dynamic_rel_rmse`. Đề xuất là:

$$f^*=\arg\min_f r_{stationary}(f),\quad support(f)\ge0.85,\quad r_{dynamic}(f)\le1.5.$$

`support_fraction` chia số điểm có hỗ trợ riêng ứng viên cho số `KEEP`, gộp mọi seed/kịch bản; không chia tổng raw. Sai số chuyển tiếp xét tối đa bảy điểm giữa mỗi kịch bản, kể cả dừng, là chỉ số bổ sung chưa tham gia chọn. Pareto front tối thiểu hóa sai số dừng, sai số động, `1-support`.

[filter_study()](../nir_pipeline/research.py) giữ lựa chọn development trước khi gọi validation. Trường có ý nghĩa đánh giá là `validation.selected_from_development` và `selected_metrics`; `validation.summary.recommended` chỉ mô tả riêng validation. Tương tự, [compare_study()](../scripts/compare_filters.py) giữ `selected_method_from_development`. Không chỉnh tiêu chí sau khi xem validation để cứu lựa chọn mình thích; nếu tiếp tục phát triển phải dùng tập xác nhận mới.

Kết quả số của [benchmark baseline](#baseline-results) và [benchmark mở rộng](#extended-research-results) được tập trung tại mục 11 để đối chiếu cùng điều kiện, seed và hash.

<a id="validation-results"></a>

### 2.5. Kết luận cần chốt và phần chưa được đồng nhất

**Chốt cho cấu hình phần mềm đang vận hành:** chuỗi gate/Hampel/MA3/QC đã được triển khai và kiểm thử. MA3 tốt nhất theo RMSE `stable` trong ba cấu hình đối chứng tại [mục 11.1](#baseline-results). Gọi đúng là **baseline có bằng chứng trong phạm vi đó**.

**Chốt bộ làm mượt từ nghiên cứu đa mục tiêu:** với 14 cấu hình, mô hình và ràng buộc ở trên, **median5 là lựa chọn development**, được giữ nguyên để đánh giá validation. Kết quả chi tiết tại [mục 11.2](#extended-research-results). MA3 vượt giới hạn động 1,5 trong thiết kế này; không thể tiếp tục gọi MA3 là phương án tốt nhất theo chính tiêu chí mở rộng.

**Phần triển khai còn thiếu:** `config.py`/`signals.py` mới chấp nhận `none`, `moving_average`, `savgol`. `median5` hiện chạy ở nhánh nghiên cứu, chưa chạy qua toàn bộ runner và QC như cấu hình vận hành. Nếu yêu cầu nghiệm thu đòi một lựa chọn duy nhất xuyên suốt bốn yêu cầu, cần tích hợp median5, kiểm thử hỗ trợ/QC/đầu ra và đánh giá lại trước khi tuyên bố đã hoàn tất chuỗi đó. Bằng chứng tích hợp cần có thay đổi mã và kiểm thử tương ứng.

**Cách bảo vệ:** “Chúng em đã tìm hiểu và chọn bằng tiêu chí định trước. MA3 là baseline đã tích hợp; nghiên cứu mở rộng chọn median5 cho đánh đổi dừng/động. Chúng em phân biệt kết luận lựa chọn với mức hoàn thiện tích hợp, công bố số liệu và bước kiểm chứng còn thiếu.”

<a id="yeu-cau-2"></a>

## 3. Yêu cầu 2 — Mô phỏng và xử lý tín hiệu sau firmware

### 3.1. Hiểu đúng thứ tự công việc

Ở giai đoạn hiện tại, Python **sinh dữ liệu giả lập đầu ra sau firmware** rồi xử lý bằng cùng pipeline dự kiến dùng cho dữ liệu thật. Ở giai đoạn tích hợp, firmware thu → logger lưu raw → Python xử lý raw. Mô phỏng phục vụ phát triển/đánh giá, không được mô tả như những lần đo đã có trên bo.

Firmware [main.cpp](../firmware/src/main.cpp) đọc OPT101 qua ADS1115 AIN0 single-ended, single-shot 128 SPS ở chế độ frame; thứ tự LED **940 → 850 → 1050**, mỗi kênh `dark_pre → ON → dark_post`. Có TMP117/TSL2591, trạng thái, tuổi dữ liệu, raw counts/lux và cấu hình. Frame mặc định hoàn tất mỗi 500 ms: **128 SPS ADC khác 2 Hz frame**. Firmware không thêm bộ làm mượt theo thời gian; ADS1115 vẫn có bộ lọc nội tại của ADC, theo [TI datasheet, mục 7](https://www.ti.com/lit/ds/symlink/ads1115.pdf).

[protocol.h](../firmware/include/protocol.h) gửi 33 cột; [serial_logger.py](../serial_logger.py) thêm `host_received_at_utc` thành 34. Clock thiết bị dùng cho thứ tự/phân đoạn/dốc; timestamp host chỉ ghi thời gian nhận theo hệ điều hành. Không tuyên bố có RTC/đồng bộ nguyên tử từ định dạng ISO. Giao thức REQ/ACK, wire và manifest phục vụ phát hiện lỗi thu, không chứng minh đường quang đúng.

### 3.2. Hợp đồng đầu vào và dữ liệu thật ngầm định

Nguồn hợp đồng: [columns.json](../schemas/columns.json), [schema.py](../nir_pipeline/schema.py), [raw_v2.schema.json](../schemas/raw_v2.schema.json). Mọi frame có ID, pha quang, nhiệt/ánh sáng, config/firmware/PGA, `run_order`, `dev_ts_ms`, `boot_id`, thời gian host. Parser giữ điện áp có dấu để gate quyết định, không tự sửa số.

Hai simulator trả **`rows` và `truth` tách biệt**. Bản ghi đo không chứa đáp án hoặc nhãn kịch bản; `process_records()` không đọc truth. Script đánh giá chỉ ghép lại sau xử lý để tính sai số/phát hiện. Simulator gốc dùng `I<λ>_true_mv`, bản mở rộng dùng `I<λ>_signal_mv`; không nhầm hai schema truth. Trường `concentration` là metadata cũ, không dùng để chọn lọc/QC.

Truth là tín hiệu được **quy định bởi mô hình**, chưa phải chuẩn đo ngoài đời. Tách truth ngăn rò rỉ đáp án trong phần mềm, chưa xác nhận simulator đại diện vật lý. Benchmark trong bộ nhớ cũng chưa kiểm tra toàn bộ đường logger/CSV/capture; demo CSV và test hợp đồng đảm nhiệm phần đó.

### 3.3. Nhiễu nền và tương quan được mô phỏng thế nào?

Trước khi chèn lỗi:

$$\sigma_\lambda=k\sqrt{\sigma_{0,\lambda}^2+(\beta_\lambda L_\lambda)^2},\quad e_{\lambda,i}=\sigma_\lambda(\sqrt r\,z_i+\sqrt{1-r}\,z_{\lambda,i}).$$

`σ0=noise_sigma0_mv`, `β=noise_rho`, `k=noise_scale`, `r=correlation`. `noise_rho` phụ thuộc mức quang, khác tương quan giữa kênh. Mặc định σ0=0,5 mV, β=0, k=1, r=0,3. Thành phần z chung tạo tương quan kênh; tăng r chưa tạo tương quan thời gian.

Trong [simulate()](../nir_pipeline/simulation.py), z Gaussian độc lập qua frame. Mức danh định 300/310/320 mV nhân hệ số đều `[0,65;1,1)` theo cụm nếu không bật `fixed_optics`, rồi nhân sai lệch nạp lại có SD 0,0005. Trong [simulate_ext()](../nir_pipeline/simulation_ext.py), mức danh định cố định, sigma tính trước biến đổi lỗi; có white, AR1 (bỏ 50 điểm đầu, phi kiểm soát thời gian), pink qua FFT/chuẩn hóa từng chuỗi và Student-t ba bậc tự do chia `sqrt(3)`.

Cả hai có nền jitter 0,015 mV và lượng tử hóa PGA/32768. `noise_scale` không đồng thời nhân jitter dark, telemetry, biên độ lỗi hoặc ngưỡng Hampel. Fixture `temperature-calibration` dùng năm mức nhiệt và nhiễu riêng, không áp dụng các tùy chọn stress như nhánh thường dù manifest vẫn ghi đối số CLI. Chi tiết triển khai/lưới ở [RESEARCH.md](RESEARCH.md#simulation-noise).

### 3.4. Mười chín kịch bản gốc và ý nghĩa kiểm tra

Mỗi tên tương ứng phép chèn cụ thể trong `SCENARIOS`, chưa phải mô hình vật lý đầy đủ của nguyên nhân được đặt tên:

- `stable`: mức gần hằng có nhiễu, dark và lượng tử hóa.
- `spike_one`/`spike_three`: cộng 30 mV ở một frame vào kênh 940/cả ba kênh.
- `common_mode`/`ratio_change`: tăng một frame 10% ở mọi kênh/riêng 850.
- `step_motion`/`bubble_step`: giảm 10% từ giữa đến hết cụm.
- `led_drift`: giảm tuyến tính đến 8% cuối cụm.
- `ambient_constant`: tăng dark-pre/post 8 mV; ON được tạo theo nền mới. Gate vẫn phát hiện nền cao dù hiệu sau trừ nền có thể gần đúng.
- `dark_drift`: tăng dark-post 5 mV, kiểm tra biến động giữa hai pha.
- `weak`: cường độ khoảng 1 mV; `saturation`: ON kênh 850 bằng 2000 mV.
- `temp_trend`: dốc nhiệt 0,08 °C/s và hệ số ảnh hưởng quang thử nghiệm; `temperature_shift`: cố định 25,6 °C kèm sai lệch quang do hệ số đó.
- `ambient_light`: ch0=200 counts, lux=1; `temperature_high`: 28 °C; `sensor_stale`: tuổi nhiệt 2000 ms.
- `bubble_transient`: giảm 25% trong bốn frame giữa; `dirty_cuvette`: giảm cố định 15% toàn cụm.

Hai kịch bản có thể dùng cùng dạng số, như step_motion/bubble_step. Phần được kiểm chứng là phản ứng trước biến đổi đó; không khái quát thành phát hiện mọi bọt khí/rung tay. Kết quả 570 frame ở [mục 11.3](#simulation-results) chỉ rõ cả hai trường hợp có sai lệch nhưng vẫn được chấp nhận.

<a id="extended-research-models"></a>

### 3.5. Mười ba kịch bản mở rộng và biến thiên thật

`EXT_SCENARIOS` là bộ riêng: stable, spike, step, drift, random_walk, tremor_sine, tremor_burst, ambient_flicker, lid_open, dark_offset, weak_1050, temp_ramp, combined. Không cộng thành “32 mô hình vật lý độc lập”.

Biên độ mặc định: spike 30 mV riêng 940; step 10%; drift tổng 8%; random-walk SD bước tỷ phần 0,004; rung sin/burst 5%; flicker tối đa 4 mV ở các frame xác suất 1/3; mở nắp 40 mV trong một phần ba giữa; offset nền 8 mV; riêng 1050 hạ còn 4 mV; nhiệt 0,08 °C/s. Combined dùng thang riêng: random-walk 0,003, burst 3%, spike 20 mV, nhiệt 0,03 °C/s, flicker 2 mV, không phải cộng mọi mức mặc định độc lập.

Flicker cộng riêng từng pha; `dark_offset` cộng cả ba pha. TSL giả lấy mức môi trường lớn nhất giữa các pha, quy đổi bằng `ch0=12+round(8M)`, `ch1=4+round(3M)`, `lux=0,0025+0,02M`; đây là giả định, không phải hệ số cảm biến đã hiệu chuẩn.

`real_change=False`: step/drift/random-walk là nhiễu lệch quan sát, truth giữ mức hằng. `True`: đưa ba biến đổi vào truth để kiểm tra bám tín hiệu. Rung sin giả định **0,37 Hz**, dưới Nyquist 1 Hz khi lấy mẫu 2 Hz; không phải phép thử khôi phục alias hoặc mô tả đủ rung tay thực tế. Các giới hạn này giải thích vì sao cần kiểm chứng phần cứng ở giai đoạn sau mà vẫn có thể đánh giá thuật toán hiện tại.

<a id="yeu-cau-3"></a>

## 4. Yêu cầu 3 — Dùng Python để lọc nhiễu

### 4.1. Luồng thực thi và nguyên tắc giữ nguồn

[runner.py](../nir_pipeline/runner.py) đọc/kiểm tra CSV và capture → [core.py](../nir_pipeline/core.py) tính đại lượng, gate, Hampel, tổng hợp cụm → [signals.py](../nir_pipeline/signals.py) làm mượt đúng đoạn → xuất bảng, cấu hình, manifest và đồ thị. Pipeline không sửa file raw. Các pha nguồn, `I_raw`, `I_input`, giá trị bù và giá trị lọc nằm ở trường riêng.

```text
Bản ghi hợp lệ → Gate → G → Hampel → V → Lọc đoạn → F
                       |             |             |
                 Nhiệt/Trend    Raw SD/CV      Lượng hỗ trợ
                       +-------------+-------------+
                                     |
                                  QC cụm
                                     |
                     Cụm ACCEPTED và điểm thuộc F → tập sạch
```

Thứ tự có ý nghĩa: loại đầu vào vật lý không đạt trước Hampel; chạy Hampel một lượt trên đoạn qua gate; dùng mask chung ba kênh để chia lại đoạn; chỉ xuất cửa sổ đủ. QC được tổng hợp cùng bước lọc nhưng chỉ tiêu ổn định dùng dữ liệu **chưa làm mượt**. Đây là sự độc lập về đại lượng, không phải tuyên bố mọi phép QC được gọi trước mọi phép convolution trong mã.

### 4.2. Trừ nền ba pha làm được gì?

$$D_\lambda=(S_{\lambda,pre}+S_{\lambda,post})/2,\qquad I_{\lambda,raw}=S_{\lambda,on}-D_\lambda.$$

Ví dụ pre=7,4; post=7,6; ON=107,5 mV cho D=7,5 và I=100 mV. Hai dark giúp ước lượng nền quanh ON; không dùng lux trừ trực tiếp điện áp vì khác đơn vị và đường đáp ứng.

Với nền tuyến tính `D(t)=a+bt`, trung bình hai dark bằng nền tại ON khi `t_on=(t_pre+t_post)/2`. Nếu thời điểm không đối xứng hoặc nền phi tuyến còn sai số dư. Frame hiện thiếu timestamp riêng từng pha, nên đây là giả thiết phải xác nhận ở giai đoạn phần cứng, chưa phải bảo đảm đã khử mọi trôi nền.

Nếu nhiễu các pha độc lập:

$$\operatorname{Var}(I_{raw})=\sigma_{on}^2+(\sigma_{pre}^2+\sigma_{post}^2)/4.$$

Có tương quan, thêm `−Cov(on,pre)−Cov(on,post)+0,5Cov(pre,post)`. Trừ nền chủ yếu giảm bias cộng; phương sai ngẫu nhiên không mặc nhiên giảm. Nó cũng không sửa sai lệch nhân G, clipping hoặc tín hiệu dưới sàn hữu ích.

### 4.3. Hampel phát hiện xung và xử lý biên

Trong một đoạn qua gate, dùng `x_i=I<λ>_input_mv`, mặc định W=5, k=3:

$$m_i=\operatorname{median}_{j\in\mathcal W_i}x_j,\quad MAD_i=\operatorname{median}_{j\in\mathcal W_i}|x_j-m_i|,$$
$$s_i=\max(1.4826MAD_i,noise\_floor_\lambda),\quad |x_i-m_i|>k s_i\Rightarrow SPIKE\_CH:\lambda.$$

Ví dụ `[100,100,130,100,100]`: median=100, MAD=0; sàn 0,5 mV tạo ngưỡng 1,5 mV. Điểm 130 bị loại, không được thay thành 100. Đúng bằng ngưỡng chưa bị riêng phép so sánh `>` loại. Một kênh lỗi loại cả vector frame, tránh ghép các bước sóng ở những lần đo khác nhau.

Các điểm đủ cửa sổ được `FULL_CONTEXT`. Điểm thiếu cửa sổ vẫn có thể được kiểm tra bằng cửa sổ đối xứng nhỏ hơn; đầu/cuối đoạn dài ít nhất ba dùng median/MAD của đoạn, nhưng vẫn `INSUFFICIENT_CONTEXT`. Đầu vào đã rớt gate là `NOT_EVALUATED`. Thiếu context không được giả thành đã kiểm tra đầy đủ.

Mặt nạ được tính một lượt, không thay xong rồi phát hiện lặp. Ba điểm liên tiếp cùng lệch có thể chiếm đa số cửa sổ và thoát Hampel; vì vậy cần QC cụm. Nhiễu Student-t/AR1 có thể làm sai điều kiện Gaussian độc lập; tỷ lệ loại phải đo bằng mô phỏng, không suy trực tiếp một tỷ lệ loại lý thuyết từ “3 sigma”.

### 4.4. MA3, median5 và hỗ trợ lọc

MA3 vận hành:

$$y_i=(x_{i-1}+x_i+x_{i+1})/3.$$

Đoạn bị tách tại frame bị loại, `run_order` không tăng đúng 1, `source_line` có mặt nhưng không tăng đúng 1, hoặc `|Δt−500 ms|>50 ms` theo config mặc định. Không lọc qua ranh giới cụm hoặc nối hai phía điểm mất. Một gap có thể chỉ là cảnh báo/tách đoạn, không tự suy ra số frame vật lý đã mất.

Đoạn dài L có `max(0,L−2)` điểm MA3; đầu/cuối thiếu hỗ trợ, nội bộ NaN và khi xuất là ô trống, không phải 0. `[100,100.3,99.7]` cho một giá trị trung tâm 100. Đối với median5 nghiên cứu, `y_i=median(x[i−2:i+3])`, đoạn có `max(0,L−4)` điểm. EMA/Kalman khởi tạo lại theo đoạn, bỏ hai điểm đầu; đó là warm-up cố định, chưa chứng minh đã hội tụ cho mọi Q/R.

MA3 cần một điểm tương lai, Hampel W5 và median5 đối xứng cần hai điểm tương lai cho riêng từng bước. Độ trễ toàn chuỗi còn phụ thuộc mặt nạ, các bước nối tiếp và chờ quyết định cụm. Hệ thống hiện xử lý sau thu, chưa phải luồng nhân quả cho kết quả chấp nhận tức thời.

### 4.5. Nhiệt độ: kiểm tra điều kiện khác bù ảnh hưởng

Cổng nhiệt và `TEMP_TREND` có thể từ chối điều kiện không đạt, không tự hiệu chỉnh đáp ứng LED/cảm biến/mẫu. Khi mô hình đủ điều kiện được bật:

$$I_{corrected,\lambda}=I_{raw,\lambda}/[1+\alpha_\lambda(T-T_{ref})].$$

`I_input=I_corrected` chỉ khi đầu vào đạt và T trong miền mô hình; mặc định `I_input=I_raw`, giá trị raw không ghi đè. Ngoài miền mô hình bị `TEMP_MODEL_OUT_OF_RANGE`; không ngoại suy.

[characterize()](../nir_pipeline/models.py) yêu cầu metadata cùng bố trí quang/nồng độ, chỉ nhóm ổn định được chấp nhận; fit nhiệt tối thiểu ba mức khác nhau, trải ≥0,5 °C và bao quanh T_ref. Dữ liệu simulation tạo `TRIAL`; [runner](../nir_pipeline/runner.py) với `--data-source real` đòi mô hình bật là `EMPIRICAL`. Kiểm tra metadata/xác nhận của người vận hành chưa đo được việc quang học ngoài đời có thật sự giữ nguyên.

Fixture năm mức nhiệt kiểm tra được chương trình fit/bù theo mô hình đã chèn; hệ số fit gần hệ số sinh là điều cần mong đợi, chưa là xác nhận ảnh hưởng nhiệt thật. Kết quả và giới hạn ở [mục 11.6](#model-results).

### 4.6. Ánh sáng, suy giảm cố định và đối chứng quang

Nếu nền cao/dao động, gate dark và telemetry có thể phát hiện. Nhưng suy giảm nhân cố định 15% vẫn có CV nhỏ/Trend gần 0. Mặc định chỉ cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED`, không tự phát hiện loại sai lệch đó.

Khi có baseline sạch **cùng mẫu/nồng độ/điều kiện quang**, so median `I_input` của tập V với baseline:

$$d_\lambda=|\operatorname{median}_{i\in V}(I_{\lambda,input,i})/baseline_\lambda-1|.$$

`d>0,02` và không gần ngưỡng theo `np.isclose(rtol=atol=1e−12)` tạo `OPTICAL_BASELINE_DEVIATION:λ`. Baseline phải cùng miền tín hiệu, kể cả trạng thái bù nhiệt. Cờ này chưa phân biệt bẩn cuvette, LED đổi hay hình học đổi; baseline của nồng độ khác có thể loại nhầm đáp ứng cần đo. Demo đối chứng ở mục 11.6 cho thấy sự khác nhau giữa QC ổn định và kiểm tra sai lệch hệ thống.

### 4.7. Nhánh 50/100/150 Hz có phạm vi riêng

Frame 2 Hz có Nyquist 1 Hz, không chứa đủ thông tin để nhận dạng riêng các hài điện lưới. Với lấy mẫu lý tưởng đúng 2 Hz, 50/100/150 Hz còn có thể alias về DC; jitter/lệch tần số làm biểu hiện khác. Nhiễu chậm trong frame chưa đủ chứng cứ kết luận nguồn điện lưới.

[mains.py](../nir_pipeline/mains.py) dùng burst riêng từng kênh/pha, ADC cấu hình 860 SPS nhưng chu kỳ yêu cầu 2000–3000 µs cho nhịp danh định khoảng 333–500 điểm/s. `dev_ts_us` là thời điểm đọc trả dữ liệu, chưa xác nhận thời điểm lấy mẫu analog. Mã yêu cầu timestamp tăng, gap/jitter ≤20%, đủ ít nhất 10 chu kỳ mặc định và:

$$1/\max(\Delta t)>2\times150\ \mathrm{Hz}.$$

Fit DC + xu thế tuyến tính + ba cặp sin/cos:

$$y(t)=a_0+a_1(t-\bar t)/\Delta T+\sum_{m=1}^{3}[c_m\cos(2\pi m50t)+s_m\sin(2\pi m50t)].$$

Mã đánh mask xung trên residual, fit lại một lần rồi trừ **chỉ thành phần tuần hoàn**, giữ DC/xu thế. Không nhận dạng được, timing sai, quá nhiều xung hoặc raw bão hòa thì từ chối. Residual RMS cao hoặc Trend quá lớn dẫn tới `REMEASURE`; riêng `LIGHT_NOISE` do thành phần tuần hoàn lớn có thể là cảnh báo dù khử được và quyết định vẫn `FILTERED`.

Đây chưa khôi phục dữ liệu đã alias trong frame 2 Hz. Bộ lọc ADC và chống alias analog vẫn cần được xem xét riêng; [TI ADS1115, mục 9.2.2.6](https://www.ti.com/lit/ds/symlink/ads1115.pdf) giải thích khả năng alias ngoài băng. Burst thiếu TMP/TSL để thay QC frame; bộ ba pha đạt chỉ được `ADC_PHASES_ACCEPTED_NOT_FULL_FRAME_QC`.

<a id="yeu-cau-4"></a>

## 5. Yêu cầu 4 — Điều kiện loại/chấp nhận và QC

### 5.1. Ba mức quyết định cần tách rõ

1. **Cách ly bản ghi:** header sai làm từ chối file; thiếu/thừa trường, NaN/Inf, sai kiểu/metadata, trùng thứ tự, clock đảo được cách ly. Không tự sắp lại, điền khuyết hoặc đoán metadata.
2. **Loại frame:** gate/Hampel thấy lỗi quang hoặc telemetry; frame giữ raw và lý do, không vào tính toán như một phép đo hợp lệ.
3. **Yêu cầu đo lại cụm:** dù một số frame còn tốt, cụm có thể thiếu dữ liệu, biến thiên dài, lệch baseline hoặc lỗi thu. Không xuất điểm của cụm đó vào tập sạch.

[acquisition.py](../nir_pipeline/acquisition.py) kiểm tra manifest/sidecar khi có, gồm prefix hash của raw và trạng thái STOP. **Không có manifest chưa tự gây lỗi trong runner hiện tại**; bởi vậy CSV đọc được chưa đồng nghĩa đã có đầy đủ bằng chứng thu thật. Hash kiểm tra nội dung so với bản kê, không xác nhận cảm biến đo đúng.

### 5.2. Gate từng frame: đúng đại lượng, đơn vị và dấu so sánh

Nguồn là [physical_gate()](../nir_pipeline/core.py) và [calibration_config.json](../calibration_config.json). Chỉ một lý do ở một kênh/telemetry chung cũng khiến frame không qua gate; một frame có thể có nhiều cờ.

| Cờ | Điều kiện mặc định trong mã | Diễn giải tại biên |
| :--- | :--- | :--- |
| `CONFIG_MISMATCH` | PGA, config version, gain/tích phân TSL không khớp | Dữ liệu phải được diễn giải bằng đúng cấu hình thu hoặc config phân tích lại được khai báo |
| `WEAK_SIGNAL:λ` | I_raw≤0 hoặc I_raw<5 mV | Đúng 5 mV không bị riêng cờ này |
| `SATURATION:λ` | Một pha ON/pre/post ≥1900 mV hoặc ≥PGA | Đúng 1900 mV bị loại, kể cả hiệu ON−dark nhỏ |
| `INVALID_OPTICAL:λ` | Dark-pre/post âm, hoặc 7,5−D>3 mV | D<4,5 mV không phù hợp baseline mặc định |
| `DARK_DRIFT:λ` | \|post−pre\|>3 mV | Đúng 3 mV chưa kích hoạt |
| `DARK_EXCESS:λ`, `AMBIENT_LEAK:λ` | D−7,5>3 mV | Nền cao quá ngưỡng; chưa khẳng định nguyên nhân duy nhất |
| `SENSOR_FAULT` | TMP/TSL khác `OK`, hoặc lux âm | Không dùng telemetry lỗi |
| `TEMP_STALE` | Tuổi nhiệt >1000 ms | Đúng 1000 ms chưa kích hoạt |
| `TEMP_OUT_OF_RANGE` | Ngoài [15,40] °C hoặc lệch 25 °C quá 1 °C | Giao hai điều kiện cho miền thực tế [24,26] °C |
| `SATURATION` | TSL ch0 hoặc ch1 ≥36863 counts | Bão hòa telemetry ánh sáng |
| `AMBIENT_EXCESS`, `AMBIENT_LEAK` | ch0−12>80 counts, ch1−4>50 counts, hoặc lux>0,2 | Counts/lux khác mV; đúng từng ngưỡng chưa bị phép `>` này loại |
| `TEMP_MODEL_OUT_OF_RANGE` | Bù nhiệt bật nhưng ngoài miền mô hình | Không ngoại suy mô hình |

Không rút gọn thành “I nằm trong [5,1900]”: 5 áp dụng cho hiệu sau trừ nền, 1900 cho từng pha trước trừ nền. Có frame ở I=5 vẫn bị loại do dark, nhiệt, Hampel hoặc QC cụm; đạt một tiêu chí không có nghĩa đạt toàn bộ.

### 5.3. Ngưỡng lấy từ đâu, có thể bảo vệ đến mức nào?

**5 mV và 0,5 mV:** hiện là ngưỡng/sàn thử nghiệm. Tỷ số 5/0,5=10 chỉ là tỷ số biên độ trên tham số nhiễu đang đặt, chưa chứng minh SD hệ thống thật là 0,5 mV. Heuristic 10×SD nhằm tránh dùng tín hiệu quá thấp so với nhiễu, chưa suy ra được LOQ nồng độ. [ICH Q2(R2), mục 3.2.3](https://database.ich.org/sites/default/files/ICH_Q2%28R2%29_Guideline_2023_1130_ErrorCorrection_2025.pdf) phân biệt ước lượng giới hạn định lượng với kiểm chứng độ đúng/độ chụm và độ nhạy của phép phân tích; tài liệu đó không tự xác nhận ngưỡng mV của dự án.

**1900 mV:** cổng phòng ngừa bằng khoảng 92,8% PGA một phía 2048 mV. LSB quy đổi là `2048/32768=0,0625 mV`, khác RMS nhiễu toàn hệ thống. Mức 1900 chưa phải ngưỡng phi tuyến OPT101 đã đo; giới hạn đầu ra phụ thuộc nguồn/tải, theo [TI OPT101, mục 6](https://www.ti.com/lit/ds/symlink/opt101.pdf). PGA cũng khác giới hạn điện áp tuyệt đối cho phép trên chân ADC.

**2% CV/Trend, 20% loại, 50% context, tối thiểu 8 frame và 3 điểm lọc:** tiêu chí kỹ thuật có phiên bản để cân bằng ổn định/đủ dữ liệu. Chúng chưa phải hằng số vật lý. Trong Simulation-First, bảo vệ bằng tác động có thể đo qua sweep, false positive, false negative và các trường hợp thất bại; khi tích hợp sau mới đo noise/dark/tuyến tính và xác nhận lại trên dữ liệu độc lập.

Đề xuất ngưỡng riêng kênh dùng SD mẫu (`ddof=1`), `q=PGA/32768`:

- `floor=max(SD(I_raw),q)`, gán đồng thời `noise_floor_mv` và `noise_sigma0_mv`.
- `weak_min=10*floor`; nếu `mean(I_raw)<3*weak_min` thì dừng để kiểm tra quang/driver, không hạ ngưỡng chỉ để vượt lỗi.
- `dark_baseline=median(D)`, `dark_excess=max(3*SD(D),5q)`, `dark_drift=max(3*SD(post−pre),5q)`.

[estimate_channel_thresholds()](../nir_pipeline/research.py) chỉ yêu cầu ≥10 bản ghi và một tuple session/boot/sample; CLI hiện bỏ qua danh sách CSV lỗi, không xác nhận nhóm ổn định/capture và thiếu hash/môi trường/mã trong báo cáo. Vì vậy phải kiểm tra trước bằng runner; đầu ra vẫn `PROVISIONAL_ESTIMATE_NOT_VALIDATED`, kể cả `data_source=real`. Không gọi đây là hiệu chuẩn tự động đã được xác nhận.

### 5.4. Các tập điểm QC và điều kiện cụm

Gọi G là frame qua gate; V⊆G là frame sau cả gate/Hampel; F⊆V là điểm có đủ kết quả lọc ba kênh. `n_valid=|V|`, **không phải |G|**; `n_filtered=|F|`. `n_raw` là số bản ghi đọc được của cụm cộng lỗi gán vào cụm, không tái dựng mọi mẫu vật lý chưa được ghi nhận.

`detection_coverage` là số frame có đủ cửa sổ Hampel chia |G|, xác định trước mask Hampel; G rỗng cho 0. [summarize_group()](../nir_pipeline/core.py) chỉ `ACCEPTED` khi không có cờ:

1. `n_valid<8` → `LOW_N_VALID`.
2. `(n_raw−n_valid)/n_raw>0,20` → `HIGH_REJECT_RATE`, gồm cả loại do Hampel và bản ghi lỗi được gán.
3. Coverage<0,50 → `LOW_DETECTION_COVERAGE`; n_filtered<3 → `LOW_FILTER_SUPPORT`.
4. Có lỗi gán vào cụm → `INVALID_RECORDS_IN_GROUP`; lỗi không gán được khiến mọi cụm bị `INVALID_RECORDS_UNASSIGNED`.
5. Dốc nhiệt tuyệt đối trên G>0,05 °C/s → `TEMP_TREND`.
6. Một kênh vượt điều kiện SD/CV hoặc Trend ở dưới; baseline bật mà lệch ngưỡng cũng yêu cầu đo lại.

**SD/CV:** dùng I_raw trên V, chưa làm mượt:

$$\bar I_\lambda=|V|^{-1}\sum_{i\in V}I_{raw,\lambda,i},\qquad CV_\lambda=100SD_\lambda/|\bar I_\lambda|.$$

`UNSTABLE_GROUP:λ` khi **CV>2% và SD>noise_floor_mv** (mặc định 0,5 mV). Đạt riêng tiêu chí này khi CV≤2% **hoặc** SD≤0,5 mV. Nó cho phép nhiễu tuyệt đối nhỏ ở mức thấp, chưa bảo đảm sai số tương đối ≤2% cho mọi mẫu.

**Trend:** dùng I_input trên G trước mask Hampel. Với s là dốc Theil–Sen theo giây, Δt là khoảng đầu–cuối G, `b=max(1,floor(|G|/3))`, `q=max(|median_G(I_input)|,weak_min)`:

$$Trend_\lambda=\max\{|s_\lambda|\Delta t,|\operatorname{median}(x_{cuối\ b})-\operatorname{median}(x_{đầu\ b})|\}/q_\lambda.$$

Trend>0,02 tạo `TREND:λ`. Thành phần đầu–cuối bổ sung cho độ dốc, tránh một bước nhảy dài bị che bằng việc bỏ vài điểm. Dốc nhiệt cũng dùng G và clock thiết bị. Mã không dùng CV/Trend sau MA3 để làm ổn định giả, nhưng quyết định cuối vẫn phụ thuộc n_filtered: **QC không hoàn toàn độc lập cấu hình bộ lọc**.

### 5.5. Ví dụ kiểm tra biên và quyền xuất dữ liệu

- Với N_raw=30, loại 6 frame cho tỷ lệ 20%: đạt riêng tiêu chí tỷ lệ; loại 7 cho 23,33%: không đạt. Sáu frame rải rác vẫn có thể làm hỗ trợ lọc quá ít, nên chưa đủ kết luận cụm đạt.
- Cụm 30 frame ổn định liên tục có n_valid=30, MA3 cho tối đa 28 điểm, coverage đầy đủ 26/30. Hai đầu thiếu hỗ trợ vẫn giữ trong truy vết.
- Một spike giữa cụm bị loại có thể tách thành hai đoạn, còn 25 điểm MA3. Không nối xuyên spike để lấy thêm kết quả.
- Nhiệt cố định 25,6 °C có thể qua gate và TEMP_TREND; ảnh hưởng quang do nhiệt chưa được bù khi mặc định tắt.
- Cuvette giảm cố định 15% có thể qua QC ổn định; baseline tương ứng mới kiểm tra được loại sai lệch đó.

Điều kiện xuất:

$$accepted\_for\_analysis=KEEP\ \land\ ACCEPTED\ \land\ đủ\ hỗ\ trợ\ ba\ kênh.$$

`REMEASURE` là quyết định không đưa cụm vào phân tích, không phải xóa bằng chứng. Giữ `processed_signal.csv`, `sample_summary.csv`, `rejected_log.csv`, `invalid_records.csv` và raw để giải thích lý do. Ngưỡng hỗ trợ ≥85% của benchmark là tiêu chí chọn nghiên cứu, **khác** điều kiện n_filtered≥3 của QC vận hành.

### 5.6. Tỷ lệ phát hiện/loại nhầm được đánh giá ra sao?

`fault_sweep()` quét 12 lỗi, 81 mức cộng dồn; spike được chấm bằng REJECT tại frame chèn, các lỗi khác bằng REMEASURE ở cụm. Đây là phát hiện theo quyết định tổng hợp, chưa chứng minh một cờ cụ thể đã nhận dạng đúng nguyên nhân. Mốc đầu đạt 50%/95% là phần tử đầu trên lưới có **tỷ lệ điểm** đạt, không nội suy, không yêu cầu cận dưới tin cậy đạt mức đó; weak_1050 quét mức tín hiệu giảm dần.

`threshold_sweep()` đổi một ngưỡng tại một thời điểm. Panel có ba nhóm âm/seed (white, AR1, pink) và 11 lỗi dương cấp cụm; spike không phải lỗi bắt buộc loại cả cụm. TPR=TP/số cụm dương, FPR=FP/số cụm âm; thêm tỷ lệ loại frame âm. Wildcard đổi cùng giá trị cho ba kênh, chưa tự tìm ngưỡng tối ưu hay validation/AUC.

Khoảng Wilson do `wilson()` tính với z=1,96 mô tả bất định của tỷ lệ, theo cơ sở [NIST — confidence intervals for proportions](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm). Với một mức lỗi và 20 seed, 19/20 chưa đủ kết luận xác suất thật ≥95%. Với panel gộp nhiều loại lỗi dùng chung seed, các kết quả có thể phụ thuộc và khác xác suất; khoảng Wilson gộp **chưa có bằng chứng coverage 95% cho thiết kế hỗn hợp này**, không dùng như chứng nhận thống kê tổng quát. Số liệu và bỏ sót ở mục 11.4.

<a id="phan-bien"></a>

## 6. Câu hỏi phản biện và cách trả lời

### 6.1. “Cuối cùng em chốt MA3 hay median5?”

Chúng em tách **cấu hình đã tích hợp** và **kết luận lựa chọn nghiên cứu**. MA3 là baseline runner đang dùng, tốt hơn none/SG5 trong benchmark dừng. Với bài toán mở rộng và ràng buộc đã định, median5 được chọn; MA3 không đạt ràng buộc động ở development. Chúng em chốt median5 cho kết luận so sánh đó, chưa tuyên bố đã tích hợp nó vào toàn bộ pipeline. Nếu yêu cầu một cấu hình cuối cùng xuyên suốt, bước còn thiếu là tích hợp và đánh giá lại QC/hỗ trợ của median5, không phải đổi tên MA3 trong tài liệu.

### 6.2. “Sao không chọn Kalman có sai số dừng thấp hơn?”

Sai số dừng thấp nhất chưa đủ tiêu chí. Kalman Q/R=0,01 có tỷ số sai số dừng development 0,310110 nhưng động 10,867738, vượt giới hạn 1,5. Nó là một điểm đánh đổi có thể hữu ích cho bài toán mức hằng khác, không phải phương án đủ điều kiện của nghiên cứu này. Chúng em chưa tối ưu Q/R, mô hình trạng thái hoặc mọi phương pháp nhân quả.

### 6.3. “Ngưỡng 85% và 1,5 có phải chọn để median5 thắng?”

Chúng là tham số tiêu chí được đặt trong mã trước lượt đánh giá và lựa chọn được cố định trước validation. Tuy vậy, repository chưa có biên bản nghiệp vụ chứng minh 85%/1,5 là giới hạn duy nhất đúng. Vì vậy kết luận phải ghi **điều kiện theo tiêu chí này**, không tuyên bố tối ưu chung. Nếu thay tiêu chí sau khi xem validation, phải coi là phát triển tiếp và dùng tập xác nhận mới; không dùng chính validation cũ để hợp thức hóa thay đổi.

### 6.4. “Tín hiệu đổi thật thì sao lại loại cả cụm?”

QC vận hành hiện giả định mẫu/điều kiện quang ổn định trong cụm. Thay đổi dài phá giả thiết nên yêu cầu đo lại. Benchmark bám động là stress test bộ làm mượt với truth cố ý đổi; việc tính được sai số chưa làm QC đổi chính sách. Nếu ứng dụng tương lai cần đo động thật, phải đổi định nghĩa bài toán và tiêu chí QC, không bỏ cờ Trend tùy tiện cho một kết quả đẹp.

### 6.5. “Mô phỏng có phải chỉ tự tạo đáp án rồi chứng minh mình đúng?”

Truth đúng là do mô hình sinh, nên chỉ kiểm chứng thuật toán dưới mô hình đó. Chúng em giảm suy diễn bằng tách truth khỏi pipeline, công bố phép chèn, so cùng hỗ trợ, dùng seed độc lập và đổi mô hình nhiễu ở validation mở rộng, đồng thời công bố thất bại. Những bước đó không biến mô phỏng thành đo thật; chúng cho phép kiểm tra logic/đánh đổi trước khi đầu tư tích hợp thiết bị.

### 6.6. “Đã loại được rung tay, ánh sáng, nhiệt hoàn toàn chưa?”

Chưa. Đã đo phản ứng trước các dạng xung, bước nhảy, drift, rung/flicker có tham số cụ thể. Một số lỗi kết hợp/random-walk còn bị bỏ sót; sai lệch cố định cần baseline tương ứng; bù nhiệt mặc định tắt. Chúng em mô tả khả năng theo dạng biến đổi và điều kiện kiểm chứng, không đồng nhất tên kịch bản với năng lực phát hiện mọi nguyên nhân thật.

### 6.7. “Vì sao chỉ yếu một kênh cũng loại cả frame?”

Một frame là vector ba kênh đồng bộ dùng cho phân tích tiếp. Giữ hai kênh nhưng lấy kênh thứ ba từ lần khác sẽ đổi ý nghĩa phép đo. Chính sách hiện là vector đầy đủ; nếu cần mô hình dữ liệu thiếu kênh phải thiết kế và xác nhận riêng, không tự ghép/nội suy trong pipeline này.

### 6.8. “CV đẹp và 87 test đạt đã đủ chứng minh đo đúng chưa?”

CV đo độ phân tán, chưa đo bias so với chuẩn. Dirty cuvette có thể CV thấp mà giảm mức 15%; test dùng phần cứng giả kiểm tra đúng hành vi đã viết, chưa xác nhận mạch thật. `scientifically_validated=false` trong manifest giữ đúng giới hạn này. Số test không thay kết quả định lượng trên truth hoặc đối chứng thiết bị ở giai đoạn sau.

### 6.9. “Tại sao không nội suy điểm bị loại?”

Đây là lựa chọn truy nguyên: mỗi giá trị dùng phân tích phải có nguồn và ngữ cảnh lọc xác định. Chưa có mô hình/độ không chắc chắn được xác nhận cho khoảng mất do biến cố quang, nên dự án giữ thiếu và có thể yêu cầu đo lại. Nội suy không bị phủ định trong mọi nghiên cứu; nó chỉ chưa được cho phép trong hợp đồng hiện tại.

### 6.10. “19/20 lỗi phát hiện được có nghĩa độ nhạy 95% không?”

Đó là tỷ lệ quan sát tại một mức lỗi, 20 seed và một mô hình. Cận Wilson thấp hơn 95%; hơn nữa spike và lỗi cụm được chấm khác nhau. Không trộn nó thành độ nhạy chung cho mọi mức hoặc mọi nguyên nhân. Panel tổng hợp cũng có nhãn/thiết kế riêng và cần đọc phụ thuộc giữa các lần thử.

### 6.11. “Lọc có làm sai nồng độ hoặc mất thông tin cần đo không?”

Mọi bộ làm mượt đều có thể làm đổi biến thiên; chúng em đo sai số trên truth và giữ raw để truy vết. Pipeline hiện chưa có mô hình nồng độ, nên chưa chứng minh được sai số nồng độ. Muốn mở rộng phải có mẫu chuẩn, phương pháp tham chiếu, mô hình hiệu chuẩn và đánh giá độc lập ảnh hưởng của tiền xử lý lên bias/độ chụm/dự đoán. Trung bình thô/lọc trong bảng cụm có thể dùng tập điểm khác nhau, không tự coi chênh lệch của chúng là bias của bộ lọc.

### 6.12. “Có thể khử điện lưới từ frame 2 Hz hoặc kết luận đã tích hợp thiết bị chưa?”

Không nhận dạng riêng các hài cao từ chuỗi 2 Hz; dùng burst riêng với timestamp và điều kiện lấy mẫu. Build, ACK giao tiếp, native test hay burst mô phỏng chỉ xác nhận từng lớp tương ứng, chưa phải xác nhận bo/cảm biến/đường quang thật. Giai đoạn hiện tại vẫn là Simulation-First.

<a id="tai-lap"></a>

## 7. Tái lập, lưu bằng chứng và đọc đầu ra

### 7.1. Môi trường, test, demo và benchmark baseline

Chạy từ gốc repository với Python 3.11 và dependencies trong [requirements.txt](../requirements.txt), cùng shell cho các khối lệnh sau. Cần `g++` C++17 để native test không bị skip. Ví dụ tạo kết quả ở thư mục tạm mới, giữ dự án không có dữ liệu sinh:

```bash
RUN_DIR="$(mktemp -d /tmp/project_ce_defense.XXXXXX)"
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$RUN_DIR/mpl"

.venv/bin/python -B -m unittest discover -s tests -v
.venv/bin/python -B generate_fake_data.py --config calibration_config.json \
  --output "$RUN_DIR/raw.csv" --seed 42 --n 30
.venv/bin/python -B signal_processing.py --input "$RUN_DIR/raw.csv" \
  --config calibration_config.json --output "$RUN_DIR/frame" --data-source simulation --plots

.venv/bin/python -B scripts/compare_filters.py --config calibration_config.json \
  --output "$RUN_DIR/baseline" --seed 1000 --trials 20 --n 60 \
  --validation-seed 2000 --validation-trials 20 --noise-scale 1 --correlation 0.3
.venv/bin/python -B scripts/compare_filters.py --config calibration_config.json \
  --output "$RUN_DIR/stress" --seed 3000 --trials 20 --n 60 \
  --validation-seed 4000 --validation-trials 20 --noise-scale 2 --correlation 0.8
```

Đối chiếu test kết thúc `OK` và số skip thực tế; thông báo lỗi của bài giả lập STOP/ghi đè phải đi kèm `ok`. Đọc bảng cụm và `accepted_for_analysis`, không lấy exit code làm điều kiện QC. `--validation-seed` bật split ở CLI cũ; riêng `--validation-trials` không bật validation. Seed hai tập không được giao.

<a id="reproduce-study"></a>
<a id="extended-research-reproduce"></a>

### 7.2. Nghiên cứu mở rộng và ngưỡng kênh

Đối số chung đứng **trước** tên lệnh con; CLI mở rộng không có `--plots`, `--noise-model` hoặc `--validation-trials`:

```bash
.venv/bin/python -B scripts/research_study.py --config calibration_config.json \
  --output "$RUN_DIR/filters" --seed 1000 --trials 20 --n 60 \
  filters --validation-seed 2000 --min-support 0.85 --dynamic-limit 1.5
.venv/bin/python -B scripts/research_study.py --config calibration_config.json \
  --output "$RUN_DIR/fault-sweep" --seed 1000 --trials 20 --n 30 fault-sweep
.venv/bin/python -B scripts/research_study.py --config calibration_config.json \
  --output "$RUN_DIR/threshold-sweep" --seed 1000 --trials 20 --n 30 threshold-sweep
.venv/bin/python -B scripts/research_study.py --config calibration_config.json \
  --output "$RUN_DIR/ablation" --seed 1000 --trials 20 --n 30 ablation

.venv/bin/python -B generate_fake_data.py --config calibration_config.json \
  --output "$RUN_DIR/stable.csv" --seed 42 --n 30 --fixed-optics --scenarios stable
.venv/bin/python -B signal_processing.py --input "$RUN_DIR/stable.csv" \
  --config calibration_config.json --output "$RUN_DIR/stable-qc" --data-source simulation --plots
```

Kiểm tra stable-qc không có bản ghi lỗi, cụm ổn định `ACCEPTED`, rồi mới ước lượng:

```bash
.venv/bin/python -B scripts/research_study.py --config calibration_config.json \
  --output "$RUN_DIR/channel-thresholds" channel-thresholds \
  --input "$RUN_DIR/stable.csv" --sample SIM_01_S_00_stable --data-source simulation
.venv/bin/python -B signal_processing.py --input "$RUN_DIR/stable.csv" \
  --config "$RUN_DIR/channel-thresholds/config_proposed.json" \
  --acquisition-config calibration_config.json --output "$RUN_DIR/channel-run" --data-source simulation
```

`filters` dùng `max(n,60)` nhưng báo cáo n yêu cầu; truyền rõ 60. Số trial validation bằng development. API/CLI chưa kiểm tra tổng quát mọi thiết kế mất hỗ trợ, seed validation âm hoặc miền/hữu hạn của các ràng buộc; dùng giá trị hợp lệ như ví dụ. Cần chạy seed mới để xác nhận sau khi chọn ngưỡng; sweep không tự tạo validation hoặc AUC.

### 7.3. Mô hình nhiệt, đối chứng quang và burst

```bash
.venv/bin/python -B generate_fake_data.py --temperature-calibration --output "$RUN_DIR/temp.csv"
.venv/bin/python -B scripts/characterize_signal.py --input "$RUN_DIR/temp.csv" \
  --mode temperature --data-source simulation --same-optical-sample --output "$RUN_DIR/temp-config.json"
.venv/bin/python -B signal_processing.py --input "$RUN_DIR/temp.csv" --config "$RUN_DIR/temp-config.json" \
  --acquisition-config calibration_config.json --output "$RUN_DIR/temp-run" --data-source simulation

.venv/bin/python -B scripts/characterize_signal.py --input "$RUN_DIR/stable.csv" \
  --mode optical-reference --data-source simulation --same-optical-sample --output "$RUN_DIR/optical-config.json"
.venv/bin/python -B generate_fake_data.py --fixed-optics --config "$RUN_DIR/optical-config.json" \
  --scenarios stable dirty_cuvette --output "$RUN_DIR/optical.csv"
.venv/bin/python -B signal_processing.py --input "$RUN_DIR/optical.csv" --config "$RUN_DIR/optical-config.json" \
  --output "$RUN_DIR/optical-run" --data-source simulation
.venv/bin/python -B scripts/process_mains.py --simulate --data-source simulation --spike \
  --output "$RUN_DIR/mains" --plots
```

Khi phân tích lại raw bằng config đổi version, `--acquisition-config` khai báo đúng config lúc thu và phần cứng phải giống hệt. Mô hình `TRIAL` chỉ dùng mô phỏng; chuyển `--data-source` không biến fixture thành dữ liệu thật. Quy trình build/thu Serial dành cho giai đoạn sau nằm tại [MANUAL.md mục 5](MANUAL.md#instruct-5).

### 7.4. Tệp nào trả lời câu hỏi nào?

- `processed_signal.csv`: pha nguồn, raw suy ra, input/bù/lọc, mask/cờ/quyết định từng frame.
- `sample_summary.csv`: n_raw/n_valid/n_filtered, coverage, mean/SD/CV/Trend và quyết định cụm.
- `clean_dataset.csv`: từng frame đủ điều kiện, không phải bảng trung bình; `rejected_log.csv`: mọi điểm không vào tập sạch; `invalid_records.csv`: bản ghi cách ly.
- `signals.png`: quan sát trước/sau/mask/cụm trên trục run_order; trục này không thay timestamp đều qua gap. Đồ thị pipeline chưa so sánh đủ 14 ứng viên và chưa là bằng chứng định lượng độc lập.
- `config_used.json`, `manifest.json`, raw/sidecar: cấu hình, nguồn, môi trường, hash, số lượng và trạng thái khoa học.
- Hai benchmark/sweep/ablation: `metrics.csv`, `summary.json`; ngưỡng kênh: `config_proposed.json`, `summary.json`. Không tự sao raw/truth/config/đồ thị vào báo cáo nghiên cứu. Nhánh ngưỡng kênh còn thiếu hash/môi trường/mã.

Giữ lệnh, config, working tree, môi trường, seed, raw/truth, kết quả và hash nếu muốn bảo vệ một lần chạy. `source_sha256`/`contract_sha256` không bao gồm toàn bộ docs/test/workflow; HEAD và phiên bản package `3.1.0` chưa đủ nhận dạng nghiên cứu. Thư mục tạm có thể bị dọn; đường dẫn trong tài liệu không thay cho tệp còn tồn tại. CSV lồng của CLI mở rộng dùng chuỗi biểu diễn Python cho dict/tuple, không mặc nhiên là JSON.

<a id="doi-chieu"></a>
<a id="extended-research-mapping"></a>

## 8. Ánh xạ bốn yêu cầu tới mã và kiểm thử

### 8.1. Yêu cầu 1 — Lựa chọn có đối chứng

Mã: `compare()`/`compare_study()` trong [compare_filters.py](../scripts/compare_filters.py); `FILTERS`, `filter_series()`, `filter_frames()` trong [filters_ext.py](../nir_pipeline/filters_ext.py); `filter_benchmark()`, `summarize_filters()`, `filter_study()` trong [research.py](../nir_pipeline/research.py).

Kiểm thử [test_pipeline.py](../tests/test_pipeline.py): `test_compare_common_support_and_reduces_stationary_noise`, `test_validation_cannot_reselect_development_candidate`, `test_simulation_study_cli_records_independent_splits_and_conditions`, `test_simulation_study_rejects_overlap_and_invalid_noise_without_output`. [test_research.py](../tests/test_research.py): `test_constant_and_support`, `test_median_removes_isolated_spike_ma_does_not`, `test_filter_study_freezes_choice_and_rejects_overlap`.

Bằng chứng định lượng: mục 11.1–11.2. Giới hạn: tập tham số cố định, chưa tích hợp median5 vào QC vận hành và chưa xác nhận thứ hạng trên thiết bị.

### 8.2. Yêu cầu 2 — Simulator và hợp đồng sau firmware

Mã: `simulate()`/`simulate_temperature_calibration()` trong [simulation.py](../nir_pipeline/simulation.py); `unit_series()`, `_apply()`, `simulate_ext()` trong [simulation_ext.py](../nir_pipeline/simulation_ext.py); parser/validator trong [schema.py](../nir_pipeline/schema.py), `capture_evidence()` trong [acquisition.py](../nir_pipeline/acquisition.py), [protocol.h](../firmware/include/protocol.h), [serial_logger.py](../serial_logger.py).

Kiểm thử: `test_simulation_repeatable_and_truth_never_consumed`, `test_labels_do_not_influence_output`, `test_each_scripted_fault_is_rejected_at_the_right_scope`, `test_bad_header_and_quarantine`, `test_sample_boot_and_session_boundaries_never_mix`. Bốn bài simulator mở rộng: `test_noise_models_unit_variance_and_correlation`, `test_rows_are_schema_valid_repeatable_and_truth_free`, `test_real_change_only_moves_truth_when_requested`, `test_stable_is_accepted_and_ambient_leaks_are_rejected`.

Bằng chứng CSV/nhãn/QC: mục 11.3. Giới hạn: dạng lỗi/telemetry là giả định; nhãn không chứng minh nguyên nhân vật lý và benchmark bộ nhớ chưa thay thử đường thu thật.

### 8.3. Yêu cầu 3 — Lọc, bảo toàn dữ liệu và các nhánh có điều kiện

Mã: `physical_gate()`, `detect_group()`, `summarize_group()` trong [core.py](../nir_pipeline/core.py); `hampel_mask()`, `contiguous_segments()`, `filter_segments()`, `robust_slope()` trong [signals.py](../nir_pipeline/signals.py); `characterize()` trong [models.py](../nir_pipeline/models.py); `harmonic_filter()`/`summarize_phase_triplets()` trong [mains.py](../nir_pipeline/mains.py); `ablation()` trong research.

Kiểm thử: `test_single_channel_spike_rejects_vector_without_replacement`, `test_temporal_filter_uses_each_channel_and_complete_window`, `test_rejection_and_time_order_source_gaps_split_filters`, `test_motion_and_drift_cannot_be_rescued_by_smoothing`, `test_sd_and_cv_use_unsmoothed_values`. Bổ sung `test_ablation_dark_subtraction_helps_and_gates_remove_frames`, `test_temperature_inverse_model_preserves_raw`, `test_temperature_characterization_matches_fixture`, `test_constant_attenuation_needs_clean_reference`, `test_trial_models_cannot_be_used_as_real_calibration`.

Nhánh burst được kiểm tra riêng bằng `test_frame_csv_cannot_claim_mains_removal`, `test_low_rate_nyquist_and_short_bursts_are_rejected`, `test_removes_three_harmonics_preserves_dc_and_linear_trend`, `test_spikes_are_masked_without_replacing_raw`, `test_unmodelled_frequency_residual_requires_recapture`. Bằng chứng ở mục 11.5–11.6; chưa khôi phục alias hoặc khẳng định mọi sai lệch đã được sửa.

### 8.4. Yêu cầu 4 — Gate, QC và khảo sát ngưỡng

Mã: config/validator, [qc_registry.json](../schemas/qc_registry.json), gate/tổng hợp cụm; `SWEEP_GRIDS`, `THRESHOLD_GRIDS`, `_detected()`, `fault_sweep()`, `summarize_sweep()`, `wilson()`, `build_panel()`, `evaluate_panel()`, `set_path()`, `get_path()`, `threshold_sweep()`, `estimate_channel_thresholds()` trong research; CLI ở [research_study.py](../scripts/research_study.py).

Kiểm thử: `test_zero_negative_and_min_boundary`, `test_saturation_at_cutoff_in_any_raw_phase`, `test_dark_drift_vs_absolute_excess`, `test_ambient_threshold_equal`, `test_rejection_fraction_boundary`, `test_minimum_group_length_and_filter_support`, `test_invalid_records_count_and_missing_metadata_fail_closed`, `test_ambient_leak_keeps_dimensional_evidence`.

Các bài nghiên cứu còn lại: `test_fault_sweep_endpoints`, `test_threshold_sweep_and_invalid_config`, `test_channel_thresholds_and_weak_1050`, `test_cli_refuses_overwrite`. Kết hợp các mục trên đã ánh xạ đủ 12 bài mới của `test_research.py`. Bằng chứng ở mục 11.4/11.6; các ngưỡng vẫn thử nghiệm, bài từ chối ghi đè chưa kiểm tra toàn bộ nhánh CLI.

<a id="giai-thich-sua-doi"></a>

## 9. Bảy nguyên tắc lập luận và nguồn tham khảo

1. **Chọn có tiêu chí và phạm vi:** giữ cùng hỗ trợ, công bố đối chứng, tách development/validation; MA3 baseline và median5 nghiên cứu có trạng thái khác nhau. Không đổi tiêu chí sau validation để giữ kết luận cũ.
2. **Ngưỡng thử nghiệm khác ngưỡng xác nhận:** 0,5/5/1900 mV và các tỷ lệ là config hiện hành, không tự thành sàn nhiễu, giới hạn tuyến tính hay LOQ đã đo. Xác nhận ngưỡng thiết bị thuộc giai đoạn tích hợp sau.
3. **Mỗi bước có nhiệm vụ và giới hạn:** trừ nền giảm offset cộng; Hampel mask xung; làm mượt cần đoạn đủ hỗ trợ; đối chứng/bù nhiệt cần mô hình phù hợp. Không có bước “lọc triệt để mọi nhiễu”.
4. **Công thức phải khớp mã:** giữ dấu > hay ≥, pha trước/sau trừ nền, G/V/F, mẫu số hỗ trợ và dữ liệu dùng tính CV/Trend. Điều kiện đơn lẻ không thay quyết định tổng hợp.
5. **Bằng chứng gồm cả thất bại:** công bố kịch bản lọt gate, bỏ sót, thiếu hỗ trợ, ô trống và sai lệch cố định; không chỉ liệt kê tên kịch bản hoặc số test đạt.
6. **Burst đúng phạm vi:** timestamp thực, điều kiện Nyquist/gap/độ dài, giữ DC/xu thế; không khôi phục hài đã alias trong frame 2 Hz và không thay QC có telemetry.
7. **Mức kết luận tương ứng mức bằng chứng:** kiểm thử phần mềm, giảm sai số mô phỏng, xác nhận thiết bị và định lượng nồng độ là các mức khác nhau. Không dùng kết quả của mức trước làm chứng nhận cho mức sau.

Các nguồn chính đã đối chiếu: [IUPAC về Beer–Lambert](https://goldbook.iupac.org/terms/view/B00626), [MathWorks về Hampel/MAD](https://www.mathworks.com/help/signal/ref/hampel.html), [SciPy 1.11.4 về SG](https://docs.scipy.org/doc/scipy-1.11.4/reference/generated/scipy.signal.savgol_filter.html), [TI ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf), [TI OPT101](https://www.ti.com/lit/ds/symlink/opt101.pdf), [NIST về khoảng tỷ lệ](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm), [ICH Q2(R2)](https://database.ich.org/sites/default/files/ICH_Q2%28R2%29_Guideline_2023_1130_ErrorCorrection_2025.pdf). Chúng hỗ trợ nguyên lý/đặc tính/thực hành thống kê; không tự xác nhận mô hình hoặc ngưỡng của dự án.

<a id="source-mapping"></a>

## 10. Tiêu chí công nhận và phần còn thiếu

Một hồ sơ đủ sức đánh giá cần trả lời được bốn câu hỏi bằng chứng:

- **Thuật toán:** chọn gì, cho mục tiêu nào, tốt hơn đối chứng nào, theo tiêu chí nào, đã cố định trước validation chưa? Kết quả lựa chọn nghiên cứu đã có; tích hợp median5 vào chuỗi vận hành còn thiếu nếu yêu cầu cấu hình cuối cùng thống nhất.
- **Dữ liệu/mô phỏng:** bản ghi có tương thích hợp đồng, giữ thứ tự/clock và tách truth không? Đã có mã/test/demo; tính đại diện với nhiễu ngoài đời chưa được xác nhận.
- **Lọc:** sai số giảm bao nhiêu trên cùng hỗ trợ, mất bao nhiêu dữ liệu, dạng nào còn sai và nguồn có giữ lại không? Benchmark/ablation cho bằng chứng trong mô hình; đồ thị không thay sai số, ablation khác hỗ trợ phải đọc kèm tỷ lệ giữ.
- **Điều kiện:** kiểm tra biên và quyết định cuối ở đâu, false reject/bỏ sót ra sao? Gate/QC/sweep đã triển khai; ngưỡng chưa có validation tự động độc lập và chưa là ngưỡng đo thật.

Trước khi tuyên bố đã khép kín lựa chọn cuối cùng trong Simulation-First, cần: thống nhất mục tiêu dừng/động với người hướng dẫn; ghi nhận tiêu chí chấp nhận; tích hợp phương án nghiên cứu được chọn nếu dùng làm mặc định; chạy lại QC/đầu ra và đánh giá trên seed mới. Đây là công việc phần mềm/mô phỏng, chưa đòi hỏi bo thật.

Giai đoạn phần cứng tiếp theo mới xác nhận board/GPIO/nguồn/địa chỉ, timing các pha, phổ noise/correlation, tuyến tính/clipping, dark theo kênh, ảnh hưởng nhiệt/ánh sáng và hiệu quả trên ngày/lần đo độc lập. Nếu mở sang nồng độ còn cần mẫu chuẩn, phương pháp tham chiếu và mô hình hiệu chuẩn. Những bước này không phải điều kiện chạy mô phỏng, nhưng là điều kiện để nâng mức kết luận sang đo thật.

<a id="extended-research-update"></a>

## 11. Kết quả kiểm chứng, điều kiện và hash

Số dưới chạy lại ngày **22/10/2026** với Python 3.11.7, NumPy 1.26.4, SciPy 1.11.4, Matplotlib 3.9.4, pyserial 3.5. Config mặc định SHA-256:

`4dbbbc637789ac8fbd6c34aacbc0397dde6e397f25c0195bebbba1e1af33d09f`.

Các lệnh ở mục 7 tái tạo cùng metrics trong môi trường tham chiếu. Nơi kiểm tra lần này là `/tmp/project-ce-defense-rewrite-q7h79izl/`; tên thư mục tạm không phải kho bằng chứng lâu dài. Kết quả `data/`/`output/` cũ đã được dọn theo yêu cầu. Không đổi dữ liệu mô phỏng thành nhãn đo thật để bổ sung bằng chứng còn thiếu.

<a id="baseline-results"></a>

### 11.1. Benchmark ba phương án: hai điều kiện, seed tách biệt

Mỗi điều kiện dùng 20 seed development, 20 validation, 60 frame/kịch bản, 19 kịch bản; **2280 dòng metrics**. Bảng chỉ là RMSE gộp trên `stable`, đơn vị **mV**:

| Điều kiện | Split / seed | None | MA3 | SG5 bậc 2 |
| :--- | :--- | ---: | ---: | ---: |
| k=1; r=0,3 | Development 1000–1019 | 0,496744 | 0,292110 | 0,350438 |
| Như trên | Validation 2000–2019 | 0,506095 | 0,294416 | 0,355415 |
| k=2; r=0,8 | Development 3000–3019 | 0,914272 | 0,562855 | 0,667337 |
| Như trên | Validation 4000–4019 | 0,951474 | 0,575064 | 0,689231 |

MA3 được chọn trên development cả hai điều kiện. Bỏ validation ở điều kiện đầu giữ nguyên số development, không tạo thêm bằng chứng độc lập. Thay đồng thời k/r/seed chưa tách được ảnh hưởng riêng từng yếu tố.

`n_common` là giao hỗ trợ, `n_error_values=3*n_common`; không phải n_filtered của MA3 riêng. `group_decision` được lặp lại từ pipeline đang cấu hình, chưa phải ba lần QC độc lập. Các bộ đếm nhãn phát hiện so với `expected_frame_fault`, không phải mọi biến cố hoặc sai lệch nhân; cụm REMEASURE vẫn có thể được chấm RMSE để chẩn đoán nhưng không được xuất vào tập sạch.

SHA-256 metrics: baseline `74e1b6a10031308540e7c85231e04cd08ad0343370983a5a1b79487ae07f39cc`; stress `c879268cc0001104aa6b3661a79942ed0042aeae0d460ab600043e99e63395d2`.

<a id="extended-research-results"></a>

### 11.2. Benchmark 14 cấu hình: đủ dữ liệu để giải thích quyết định

Development 1000–1019: white/AR1(0,3) dừng, step/drift thật động. Validation 2000–2019: AR1(0,7)/pink/Student-t dừng, step thật trong pink/random-walk thật động. Mỗi kịch bản **60 frame**; **2520 dòng metrics** = 20×4×14 + 20×5×14.

Bảng development dưới dùng **tỷ số RMSE**, không có đơn vị mV; cột hỗ trợ chia số KEEP. Điều kiện chọn là hỗ trợ≥0,85 và sai số động≤1,5:

| Cấu hình | Sai số dừng tương đối | Sai số động tương đối | Hỗ trợ | Đủ điều kiện chọn |
| :--- | ---: | ---: | ---: | :--- |
| none | 1,000000 | 1,000000 | 1,000000 | Có |
| ma3 | 0,639353 | 1,549209 | 0,960293 | Không |
| ma5 | 0,506731 | 1,573036 | 0,921003 | Không |
| ma7 | 0,430778 | 1,573304 | 0,882968 | Không |
| median3 | 0,716179 | 0,716645 | 0,960293 | Có |
| **median5** | **0,584572** | **0,629181** | **0,921003** | **Có, sai số dừng thấp nhất trong nhóm đủ điều kiện** |
| sg5_2 | 0,755184 | 1,537368 | 0,921003 | Không |
| sg7_2 | 0,645622 | 1,589238 | 0,882968 | Không |
| sg7_3 | 0,645622 | 1,589238 | 0,882968 | Không |
| ema_0p5 | 0,625968 | 2,231788 | 0,960293 | Không |
| ema_0p3 | 0,476126 | 4,042444 | 0,960293 | Không |
| ema_0p2 | 0,404712 | 6,057424 | 0,960293 | Không |
| kalman_q0p01 | 0,310110 | 10,867738 | 0,960293 | Không |
| kalman_q0p1 | 0,451602 | 4,485798 | 0,960293 | Không |

Lựa chọn median5 được giữ trước validation. Validation của lựa chọn: dừng **0,655003**, động **1,059386**, hỗ trợ **0,877966**, giữa cụm **0,817180**. Các trị số điểm vẫn trong ràng buộc mặc định; chưa có khoảng tin cậy RMSE hoặc phép pass/fail khoa học tự động. MA3 validation có dừng **0,742755**, động **2,274083**.

Median5 xếp **7/14** nếu chỉ xét sai số dừng validation, chưa xét ràng buộc. Đó không phải lý do chọn lại, cũng không phải mâu thuẫn với quy tắc đa mục tiêu. Pareto front tính trên mọi ứng viên trước ràng buộc; thành viên front chưa tự là ứng viên đủ điều kiện. Những kết quả này giải thích lựa chọn trong bộ tham số đã thử, không chứng minh median5 tốt nhất trong mọi điều kiện.

Công cụ chạy mask một lần, chưa chạy 14 bộ QC cụm độc lập. Kịch bản động có thể bị QC yêu cầu đo lại nhưng vẫn được chấm khả năng bám. Đây là giới hạn cần giải quyết khi tích hợp phương án cuối cùng. SHA-256 metrics: `31675771990ef103d056473ee71825d837ac29c6836717746f2f0929c561edf0`.

<a id="simulation-results"></a>

### 11.3. Demo CSV 570 frame: kết quả theo đúng phạm vi quyết định

Config mặc định, seed=42, 30 frame mỗi kịch bản. Có 570 bản ghi hợp lệ schema, **354 frame KEEP, 216 frame REJECT; 7/19 cụm ACCEPTED; 184 điểm vào tập sạch**. Các ví dụ:

| Kịch bản | n_valid / n_raw | n_filtered | Quyết định và lý do |
| :--- | :--- | ---: | :--- |
| stable | 30/30 | 28 | ACCEPTED |
| spike_one, spike_three, common_mode, ratio_change | 29/30 mỗi cụm | 25 mỗi cụm | ACCEPTED sau loại xung; giữ đúng hỗ trợ |
| step_motion, led_drift | 30/30 mỗi cụm | 28 mỗi cụm | REMEASURE do UNSTABLE_GROUP/TREND |
| temp_trend | 30/30 | 28 | REMEASURE do TEMP_TREND |
| ambient_constant, dark_drift, weak, saturation, ambient_light, temperature_high, sensor_stale | 0/30 mỗi cụm | 0 | REMEASURE do gate và thiếu hỗ trợ |
| bubble_step | 29/30 | 25 | REMEASURE do biến thiên/xu thế |
| bubble_transient | 29/30 | 26 | REMEASURE do UNSTABLE_GROUP |
| dirty_cuvette | 30/30 | 28 | ACCEPTED nhưng suy giảm cố định chưa có đối chứng |
| temperature_shift | 30/30 | 28 | ACCEPTED nhưng bù nhiệt đang tắt |

Cờ chi tiết từng frame ở processed_signal, cờ cụm ở sample_summary. **184 điểm “đủ QC” chưa có nghĩa 184 điểm đều không bias**, vì hai kịch bản cuối là ví dụ giới hạn. 7/19 không phải độ nhạy/độ đặc hiệu: panel có biên độ/nhãn và các trường hợp cho phép sửa ở cấp frame khác nhau.

### 11.4. Sweep biên độ và sweep ngưỡng: có cả trường hợp bỏ sót

Fault-sweep dùng seed 1000–1019, n=30, 12 lỗi/81 mức cộng dồn, **1620 dòng**. Ví dụ:

- Spike 2/3/5 mV: **9/20, 16/20, 19/20**; 10 mV: **20/20**. Mốc tỷ lệ điểm≥95% là 5 mV, nhưng Wilson của 19/20 khoảng **[0,7639;0,9911]**.
- Step 1%: **0/20**, step 2%: **20/20**, khoảng score của 20/20 khoảng **[0,8389;1]**. Đây là quyết định tổng hợp, chưa chỉ riêng cổng Trend.
- Weak_1050 ở 20/6/5 mV: **10/20, 19/20, 20/20** cụm yêu cầu đo lại; không gọi 6 mV là ngưỡng yếu thực của gate.
- Random-walk chưa đạt 95% tỷ lệ điểm trên lưới đến 0,008; crossing là null. Combined thang 1: **5/20**, thang 2: **20/20**. Nghiên cứu hiện chưa xử lý tốt mọi lỗi kết hợp ở mức mặc định.

Threshold-sweep dùng cùng 20 seed, n=30, **280 cụm** (60 âm + 220 dương), bảy tham số/42 giá trị. Các tham số là weak_min, CV, Trend, Hampel k, tỷ lệ loại, dark_excess và dốc nhiệt; lưới chính xác tại [RESEARCH.md](RESEARCH.md#threshold-sweep). Ở config hiện tại:

- TPR **156/220 = 0,709091**, FPR **0/60 = 0**; tỷ lệ loại frame âm **0,003889**.
- Khoảng Wilson mà mã trả là **[0,645895;0,765110]** và **[0;0,060174]**; cần đọc giới hạn panel phụ thuộc/hỗn hợp tại mục 5.6. FPR quan sát bằng 0 không khẳng định xác suất loại nhầm thật bằng 0.
- TPR theo random_walk/tremor_burst/ambient_flicker/combined lần lượt **0,30 / 0,15 / 0,10 / 0,25**. Các số này ngăn việc tuyên bố đã giải quyết mọi rung/nhiễu chỉ vì một số lỗi mạnh được phát hiện hết.

Chưa chọn config ngưỡng mới và chưa có tập xác nhận ngưỡng riêng trong lần này. SHA-256 metrics fault-sweep: `44af471dd9c7d6ba0fce44b8cb01a7d7bd5f4eb86331e577694ebde99f0de079`; threshold-sweep: `9acc1d862a4723f7c67c705c19d6d311ab802a27075b93f880989db3cef4e343`.

### 11.5. Ablation sáu bước: lợi ích và dữ liệu mất phải đọc cùng nhau

20 seed, n=30, bảy kịch bản × sáu bước = **42 dòng tổng hợp**. S0 raw ON; S1 ON−dark-pre; S2 ON−mean(dark); S3 mask gate; S4 mask Hampel; S5 moving average. Tên `S5_ma3` cố định nhưng cửa sổ lấy từ config `ma_window`; các số dưới dùng W=3.

Stable: RMSE S0 **7,499328 mV**, S2 **0,494637**, S5 **0,288609**; tỷ lệ giữ S5 **0,913333**. Spike: trước Hampel **3,185723**, sau Hampel **0,490914**, S5 **0,286049 mV**, tỷ lệ giữ **0,815**. Đây là bằng chứng từng bước có tác dụng trong mô hình, không chỉ đường vẽ mượt hơn.

Mỗi bước dùng hỗ trợ riêng, chưa phải so cùng giao hoặc áp dụng toàn bộ QC cụm. `dark_offset` bị gate loại hết nên RMSE S3–S5 trống, không bằng 0. Ở S5, combined vẫn có **0,404624**, random_walk **0,473348** số frame giữ lại có ít nhất một kênh sai số tuyệt đối >3 mV. Không gọi mọi đầu ra ablation là tập sạch. Khi bật bù nhiệt các bước còn có thể khác miền tín hiệu; tái lập giữ config mặc định. SHA-256 metrics: `33c3c3d4733285d917909ac5de35bdb3ff9ee989e1ce5a136cc33b680e0e0032`.

<a id="model-results"></a>

### 11.6. Các nhánh có điều kiện và ngưỡng kênh

**Nhiệt:** fixture 24,2/24,6/25/25,4/25,8 °C, mỗi nhóm 30 frame. Fit alpha 850/940/1050 lần lượt **0,003005754 / 0,003992680 / 0,005019986 mỗi °C**, gần hệ số sinh 0,003/0,004/0,005. Pipeline với config fit có 5 cụm đạt, 140/150 điểm xuất. Đây là fit/kiểm tra trên fixture sinh theo cùng mô hình, chưa là validation nhiệt độc lập hoặc thực nghiệm thiết bị; profile vẫn TRIAL.

**Đối chứng quang:** fit từ stable fixed-optics seed 42, sau đó sinh stable/dirty bằng config đó. Stable có 29 frame KEEP, 25 điểm sạch; dirty có 30 KEEP/28 điểm lọc nhưng REMEASURE do lệch baseline cả ba kênh, nên 0 điểm sạch. Điều này minh họa QC cụm và hỗ trợ lọc là hai điều kiện khác nhau; dữ liệu vẫn tổng hợp trong cùng giả thiết quang.

**Burst:** 9 burst ba kênh/ba pha, 500 điểm/burst, 500 Hz, chèn một xung/burst. Ví dụ ON 940 có 499/500 điểm qua mask, biên độ fit 50/100/150 Hz khoảng **1,998018 / 0,999026 / 0,499053 mV**, gần biên độ sinh 2/1/0,5; residual RMS **0,050874 mV**, quyết định FILTERED. Ba bộ pha chỉ đạt nhãn chẩn đoán ADC, không phải QC frame có TMP/TSL hoặc bằng chứng nguồn nhiễu thực tế.

**Ngưỡng kênh:** stable.csv seed 42, n=30, fixed-optics; QC trước ước lượng đạt một cụm, 25 điểm sạch. Sàn 850/940/1050: **0,457395 / 0,512768 / 0,522444 mV**; ngưỡng yếu đề xuất **4,573948 / 5,127680 / 5,224443 mV**; baseline dark 7,5 mV; dark_excess/drift 0,3125 mV. Config version nối `-chan`, phân tích lại với config lúc thu vẫn một cụm/25 điểm sạch. Không có bằng chứng rằng điều đó tự cải thiện ngưỡng trên mẫu độc lập; trạng thái vẫn thử nghiệm và CLI chưa lưu đầy đủ provenance.

<a id="extended-research-evidence"></a>

### 11.7. Kiểm thử, CI và mức xác nhận thực sự

Lượt kiểm tra kết thúc **`Ran 87 tests ... OK`**, không skip, gồm hai bài C++ native dùng phần cứng giả và đủ 12 bài nghiên cứu đã ánh xạ ở mục 8. Các mốc 72/75 ở hồ sơ lịch sử là những lần đối chiếu trước, không phải số kiểm thử hiện hành.

[tests.yml](../.github/workflows/tests.yml) chạy discovery và các demo frame/benchmark cũ/nhiệt/quang/burst; chưa có smoke CLI riêng cho năm lệnh mở rộng. Năm CLI mở rộng và các demo nêu trên đã chạy **cục bộ**; không suy ra một lượt CI từ xa thành công. Firmware compile chỉ bật qua workflow thủ công `build_firmware=true`, chưa nạp/đo bo trong lần kiểm chứng này.

Báo cáo ghi `git_commit`, `source_sha256`, `contract_sha256`, `config_sha256` và môi trường, ngoại trừ nhánh ngưỡng kênh trả sớm. Dù mọi test đạt, vẫn chưa có kiểm chứng bao phủ mọi tham số, mọi trường hợp mất hỗ trợ/Pareto thiếu chỉ số, sai số nồng độ hoặc phần cứng. Các hạn chế đó được nêu để kết luận có thể kiểm tra và không mâu thuẫn với source.

<a id="simulation-first-four-requirements"></a>

## 12. Phạm vi nghiệm thu Simulation-First

1. **Tìm hiểu và chốt thuật toán phù hợp:** bảo vệ được quy trình so sánh, lựa chọn median5 trong nghiên cứu đa mục tiêu và MA3 baseline đã tích hợp; phải công bố khoảng cách tích hợp nếu yêu cầu cấu hình cuối cùng duy nhất.
2. **Mô phỏng và xử lý dữ liệu sau firmware:** đã có simulator theo hợp đồng, truth tách riêng, đường CSV và pipeline Python; thu từ bo thật thuộc giai đoạn tiếp theo.
3. **Dùng Python lọc nhiễu:** đã có cơ chế, mã, sai số, hỗ trợ và kiểm chứng các nhánh; không tuyên bố lọc triệt để hay xác nhận nồng độ.
4. **Set điều kiện:** đã có gate/QC với dấu biên, lý do loại và khảo sát phát hiện/bỏ sót; ngưỡng vẫn là tiêu chí thử nghiệm cần được xác nhận theo mục tiêu sử dụng.

Việc giảng viên công nhận phụ thuộc tiêu chí nghiệm thu đã thống nhất. Hồ sơ này cung cấp lập luận và bằng chứng có thể kiểm tra, không dùng diễn đạt để thay công việc còn thiếu. Các bước phần mềm cần khép kín ở mục 10 vẫn thuộc Simulation-First; tích hợp, hiệu chuẩn và xác nhận trên phần cứng là giai đoạn tiếp theo.
