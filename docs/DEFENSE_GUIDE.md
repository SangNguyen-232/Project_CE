# CẨM NANG BẢO VỆ ĐỀ TÀI VÀ GIẢI TRÌNH 4 YÊU CẦU CỐT LÕI

## Hệ thống thu nhận và tiền xử lý tín hiệu NIR đa bước sóng — Project_CE

<a id="simulation-first"></a>

## Định hướng hiện tại: Simulation-First — cập nhật 22/10/2026

**Mục tiêu giai đoạn hiện tại là nghiên cứu, so sánh, lựa chọn và kiểm chứng thuật toán xử lý tín hiệu bằng Python trước khi tích hợp phần cứng thực tế.** Không cần bo hoặc cảm biến để hoàn thành các thí nghiệm mô phỏng. Nội dung chi tiết bên dưới được giữ đầy đủ để giải trình bốn yêu cầu, bao gồm cả hợp đồng và điều kiện cho giai đoạn thu thật sau này.

Các phát biểu chọn/chốt MA3 ở những mục mô tả hệ thống bên dưới được hiểu là **cấu hình tham chiếu đang triển khai**, không phải quyết định kết thúc nghiên cứu hoặc kết luận tối ưu. Công cụ hiện so sánh `none`, MA3 và SG5; việc mở rộng phương án/cửa sổ phải được đánh giá với cấu hình có phiên bản.

Lộ trình ưu tiên:

1. Xác định mô hình tín hiệu, nguồn nhiễu, biến cố và giới hạn của mô phỏng; giữ latent truth tách khỏi đầu vào pipeline.
2. Chạy các phương án trên cùng mặt nạ và cùng tập hỗ trợ; dùng tập **development** để khảo sát/chọn, xem RMSE, bias, lượng dữ liệu giữ lại và hành vi QC.
3. Cố định phương án và điều kiện, rồi kiểm chứng trên tập **validation có seed không trùng**. Công cụ báo cáo kết quả riêng và không chọn lại phương án từ validation. Đây là các lần rút mẫu khác của cùng mô hình mô phỏng, chưa chứng minh tính đúng trên mô hình vật lý khác hoặc phần cứng.
4. Công bố điều kiện phương án làm việc tốt, các trường hợp thất bại và những khảo sát chưa thực hiện. Khi điều chỉnh sau khi xem validation, cần một tập đánh giá cuối mới.
5. Sau khi có kết luận nghiên cứu trong phạm vi mô phỏng, mới tích hợp và hiệu chuẩn phần cứng, rồi đánh giá lại với dữ liệu thật.

Quy trình và tiêu chí được duy trì tại [SPECIFICATIONS.md](SPECIFICATIONS.md#simulation-first); lệnh chọn/kiểm chứng và stress test tại [MANUAL.md](MANUAL.md#simulation-study). Các số liệu benchmark, 570 frame và 72 kiểm thử ở các mục dưới ghi lại **baseline ngày 21/10/2026**; nghiên cứu mở rộng phải có báo cáo riêng với cấu hình, môi trường, seed và hash tương ứng. Kết quả mô phỏng tiếp tục mang trạng thái `SIMULATION_ONLY`, các ngưỡng là tham số nghiên cứu thử nghiệm.

**Đối chiếu mã mới ngày 22/10/2026:** bộ kiểm thử hiện có 75 bài đạt; số 72 bên dưới được giữ làm mốc lịch sử. Mục [2.5](#validation-results) bổ sung kết quả development/validation ở hai điều kiện, mục [7.3](#reproduce-study) bổ sung lệnh và kiểm thử mới, mục [10](#source-mapping) ánh xạ bốn yêu cầu và bảy luận điểm tới đúng hàm/kiểm thử. Toàn bộ mô hình, công thức, bảng QC, ví dụ, phản biện và bảy giải thích sửa đổi đã có vẫn được giữ đầy đủ.

---

Tài liệu giải thích lựa chọn thuật toán, luồng xử lý sau firmware, cơ chế lọc nhiễu bằng Python và điều kiện chấp nhận dữ liệu. Mỗi kết luận cần được đọc cùng giả thiết, mã triển khai và phạm vi kiểm chứng tương ứng.

**Phạm vi hiện tại:** thu nhận và tiền xử lý mức quang tại 850, 940 và 1050 nm. Cấu hình đang là `PROVISIONAL`; phần cứng là `UNVERIFIED`, `verified=false`; bù nhiệt và đối chứng quang mặc định tắt. Các kết quả số dưới đây là **kết quả phần mềm trên dữ liệu mô phỏng**, không phải chứng nhận độ chính xác phần cứng, khả năng định lượng glucose hoặc hiệu quả lâm sàng. Nguồn trạng thái: [calibration_config.json](../calibration_config.json).

Kết quả kiểm tra được ghi nhận ngày **21/10/2026**, với mã nguồn tại commit `aaecc9011a6ccaedd1e225cb58af8b9ea6241343`. Khi thay đổi mã, cấu hình hoặc mô phỏng, phải chạy lại các lệnh ở mục 7 trước khi sử dụng lại số liệu.

Mốc commit trên ghi lại HEAD của baseline. Với nghiên cứu mới, HEAD vẫn có thể giữ nguyên trong khi working tree đã đổi; danh tính thực thi phải đối chiếu thêm `source_sha256`, `contract_sha256` và `config_sha256` trong báo cáo. Không hiểu đoạn ghi baseline là tuyên bố rằng mọi tính năng development/validation mới đã có trong commit đó.

## Mục lục

1. [Bài toán, mô hình và phạm vi kết luận](#pham-vi)
2. [Yêu cầu 1: Lựa chọn và chốt thuật toán phù hợp](#yeu-cau-1)
3. [Yêu cầu 2: Mô phỏng và xử lý dữ liệu sau firmware](#yeu-cau-2)
4. [Yêu cầu 3: Lọc nhiễu bằng Python](#yeu-cau-3)
5. [Yêu cầu 4: Điều kiện loại frame và kiểm soát chất lượng cụm](#yeu-cau-4)
6. [Hỏi đáp phản biện](#phan-bien)
7. [Tái lập kết quả và bằng chứng cần bổ sung](#tai-lap)
8. [Ánh xạ bốn yêu cầu và tài liệu tham khảo](#doi-chieu)
9. [Giải thích các sửa đổi quan trọng](#giai-thich-sua-doi)
10. [Ánh xạ mã mới, bốn yêu cầu và bảy luận điểm](#source-mapping)

---

<a id="pham-vi"></a>

## 1. Bài toán, mô hình và phạm vi kết luận

### 1.1. Đại lượng cần xử lý

Mỗi frame chứa ba phép đọc `dark_pre`, `on`, `dark_post` cho từng kênh bước sóng, cùng thông tin nhiệt độ, ánh sáng môi trường, cấu hình và thời gian thiết bị. Giá trị quang dùng trong pipeline có đơn vị **mV**, là điện áp đầu ra của chuỗi cảm biến–ADC, không phải phép đo trực tiếp công suất quang tuyệt đối.

Với mẫu, hình học quang và nguồn phát ổn định trong một cụm lặp, mục tiêu là ước lượng mức điện áp quang gần như không đổi theo thời gian. Đây là giả thiết **gần dừng trong cụm đo**, cần được kiểm tra bằng dữ liệu; không phải kết luận mọi tín hiệu NIR đều là DC.

Lọc theo thời gian được thực hiện riêng cho mỗi kênh. Pipeline không coi ba bước sóng là một chuỗi thời gian và không áp dụng MA3 dọc theo trục bước sóng.

### 1.2. Vai trò và điều kiện của Beer–Lambert

Đối với môi trường đáp ứng các giả thiết của phép đo hấp thụ truyền qua, dạng thập phân là:

$$A_{10,\lambda}=-\log_{10}\left(\frac{I_\lambda}{I_{0,\lambda}}\right)=\varepsilon_\lambda c l.$$

Trong đó, $I_\lambda$ là cường độ truyền qua mẫu; $I_{0,\lambda}$ là cường độ qua mẫu trắng tương ứng; $\varepsilon_\lambda$ là hệ số hấp thụ mol thập phân; $c$ là nồng độ; $l$ là chiều dài đường quang. Nếu dùng logarithm tự nhiên thì $A_{e,\lambda}=\ln(10)A_{10,\lambda}$ và hệ số tương ứng cũng phải đổi theo quy ước. Xem [IUPAC: Beer–Lambert](https://goldbook.iupac.org/terms/view/B00626).

Để thay tỷ số cường độ bằng tỷ số điện áp đã trừ nền, cần có đáp ứng tuyến tính, cùng điều kiện khuếch đại, nguồn phát và hình học đo. Với LED có băng phổ hữu hạn, tán xạ, ánh sáng lạc hoặc nhiều chất hấp thụ, mô hình đơn chất trên có thể chỉ là xấp xỉ và phải kiểm tra bằng hiệu chuẩn.

**Pipeline hiện tại chưa tính nồng độ hoặc xác nhận mô hình Beer–Lambert thực nghiệm.** Mô hình này giúp đặt bối cảnh vật lý cho phép đo; kết quả tiền xử lý chỉ là đầu vào cho nghiên cứu hiệu chuẩn tiếp theo.

### 1.3. Mô hình nhiễu và nguyên tắc dữ liệu

Một mô hình khái niệm cho pha ON là:

$$S_{\lambda,on}(t)=G_\lambda(t)I_{\lambda,true}(t)+D_\lambda(t)+\eta_\lambda(t)+\xi_\lambda(t).$$

$D$ là nền cộng gồm offset điện, dòng tối và phần ánh sáng nền mà cảm biến thu được; $G$ biểu diễn độ nhạy/nguồn phát hiệu dụng có thể thay đổi theo nhiệt hoặc bố trí quang; $\eta$ là nhiễu ngẫu nhiên; $\xi$ mô tả biến cố đột ngột. Trừ nền xử lý thành phần cộng, không tự loại được sai lệch nhân $G$.

Nhiễu Gaussian trong mô phỏng là giả thiết thử nghiệm. Nhiễu shot, lượng tử hóa và nhiễu có tương quan không mặc nhiên đều là nhiễu trắng Gaussian độc lập, có phương sai không đổi trên phần cứng.

Các nguyên tắc triển khai:

- Firmware không bổ sung bộ làm mượt theo thời gian; vẫn có chuyển đổi ADC và quy đổi mã ADC sang mV. Đây không phải tuyên bố ADC không có bộ lọc nội tại.
- Giữ dữ liệu nguồn và các giá trị suy ra trong các trường riêng. Điểm lỗi được ghi lý do và loại khỏi phép tính thích hợp, không xóa dấu vết.
- Không điền khuyết và không xuất giá trị lọc cần đệm/ngoại suy biên. Việc không nội suy là lựa chọn phương pháp của dự án để dễ truy xuất nguồn dữ liệu; không phải phán quyết rằng mọi nội suy trong khoa học đều không hợp lệ.
- `ACCEPTED` nghĩa là đạt các điều kiện QC đang cấu hình. Một tín hiệu ổn định vẫn có thể mang sai lệch hệ thống chưa được đối chứng phát hiện.

---

<a id="yeu-cau-1"></a>

## 2. Yêu cầu 1: Lựa chọn và chốt thuật toán phù hợp

### 2.1. Chốt cấu hình trong một phạm vi xác định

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

### 2.2. Lý do dùng Hampel để phát hiện ngoại lai

Mean và SD có thể bị chính các ngoại lai kéo lệch, làm một số điểm lỗi khó bị phát hiện khi dùng Z-score. Hampel dùng median cục bộ và MAD nên thường bền vững hơn trước xung thưa trong nền gần ổn định.

Phân biệt hai đại lượng:

$$\operatorname{MAD}_i=\operatorname{median}_{j\in\mathcal W_i}|x_j-\widetilde x_i|,\qquad \widehat\sigma_i=1.4826\operatorname{MAD}_i.$$

Hệ số 1.4826 là hệ số nhất quán theo mô hình Gaussian, không bảo đảm cửa sổ 5 điểm ước lượng chính xác SD thật. Mã còn đặt sàn thang đo để tránh ngưỡng bằng 0 khi MAD bằng 0. Xem [mô tả Hampel của MathWorks](https://www.mathworks.com/help/signal/ref/hampel.html).

**Giới hạn:** khi nhiều điểm liên tiếp cùng lệch mức, median cửa sổ có thể dịch theo lỗi. Ví dụ, đoạn 100 mV có một cụm ba điểm liên tiếp 130 mV có thể không bị Hampel `W=5` phát hiện. Do đó cần kiểm tra CV và xu thế ở cấp cụm; ngay cả hai kiểm tra này cũng không xác định được mọi sai lệch cố định.

### 2.3. Lý do chọn MA3 và so sánh với phương án khác

Nếu $x_i=\mu+e_i$, với $e_i$ độc lập, trung bình 0 và phương sai $\sigma^2$, trung bình ba điểm có kỳ vọng $\mu$ và phương sai $\sigma^2/3$. Đây là cơ sở giảm nhiễu trong đoạn có mức thật không đổi. Với nhiễu tương quan:

$$\operatorname{Var}(y_i)=\frac{1}{9}\sum_{j=-1}^{1}\sum_{k=-1}^{1}\operatorname{Cov}(e_{i+j},e_{i+k}),$$

nên mức giảm nhiễu không còn mặc nhiên bằng $\sqrt{3}$ về SD.

Các hệ số trung tâm của SG5 bậc 2 là $(-3,12,17,12,-3)/35$. Theo cùng giả thiết nhiễu trắng, phương sai đầu ra là $17\sigma^2/35$, lớn hơn $\sigma^2/3$ của MA3. SG vẫn có lý do sử dụng khi cần bảo toàn biến thiên đa thức; phép so sánh trên chỉ giải thích ưu thế giảm phương sai ở tín hiệu hằng.

MA3 được chọn làm **cấu hình mặc định có phạm vi**, vì:

- Cửa sổ ngắn, dễ kiểm tra và chỉ mất hai điểm đầu–cuối trên mỗi đoạn đủ dài.
- Phù hợp mục tiêu ước lượng mức quang gần dừng sau khi loại ngoại lai.
- Có RMSE thấp hơn `none` và SG5 trong benchmark mô phỏng ở mục 2.4.

MA5/MA7 có thể giảm phương sai hơn trên tín hiệu hằng, nhưng mất nhiều điểm biên hơn và có thể làm mờ biến thiên ngắn. Chưa có khảo sát đủ rộng để kết luận MA3 tối ưu trên mọi cửa sổ, mức nhiễu và tiêu chí.

Kalman có thể dùng cho cả trạng thái gần hằng nếu xác lập được mô hình và tham số nhiễu. IIR cũng có thể dùng với quy tắc khởi tạo, pha và xử lý đoạn thiếu dữ liệu thích hợp. Dự án chưa benchmark các phương pháp này; lựa chọn MA3 dựa trên tính đơn giản, khả năng giải thích và kết quả đối chứng hiện có, không dựa trên việc phủ định chúng.

MA3 dạng đối xứng cần một điểm tương lai; Hampel đầy đủ cần hai điểm tương lai, tương ứng khoảng 0,5 s và 1 s ở nhịp 2 Hz, chưa tính chờ quyết định cụm. Triển khai đang phục vụ xử lý sau thu nhận, chưa phải bộ lọc nhân quả có đầu ra tức thời.

<a id="benchmark-results"></a>

### 2.4. Bằng chứng định lượng và giới hạn của bằng chứng

Chạy `scripts/compare_filters.py` với `--seed 1000 --trials 20 --n 60`, cấu hình mặc định, thu được RMSE gộp của các nhóm `stable`:

| Phương án | Tham số | RMSE so với latent truth (mV) |
| :--- | :--- | ---: |
| `none` | Không làm mượt sau cùng mặt nạ QC | 0.496744 |
| `moving_average` | W = 3 | 0.292110 |
| `savgol` | W = 5, bậc 2 | 0.350438 |

Nguồn: kết quả chạy ngày 21/10/2026; Python 3.11.7, NumPy 1.26.4, SciPy 1.11.4. SHA-256 cấu hình: `4dbbbc637789ac8fbd6c34aacbc0397dde6e397f25c0195bebbba1e1af33d09f`.

Mỗi phương án dùng cùng mặt nạ frame hợp lệ; sai số chỉ tính trên **giao các điểm đủ cửa sổ của cả ba phương án**. RMSE được tính bằng cách cộng bình phương sai số rồi gộp các kênh và seed, không lấy trung bình tùy ý các RMSE. Không còn điểm hỗ trợ thì RMSE là `null`, không phải 0.

**Kết luận được phép:** MA3 tốt nhất theo RMSE trong ba cấu hình đã thử trên các nhóm ổn định của mô phỏng này. Chưa có khoảng tin cậy trong báo cáo CLI, chưa chứng minh thứ hạng trên dữ liệu thật, và không dùng RMSE thấp để hợp thức hóa một nhóm đã bị `REMEASURE`. Các phương án dùng chung bộ phát hiện nên số phát hiện lỗi của chúng không phải bằng chứng so sánh riêng năng lực Hampel.

<a id="validation-results"></a>

### 2.5. Bổ sung theo mã mới: chọn trên development, đánh giá trên validation

[`compare_study()`](../scripts/compare_filters.py) chạy development trước, lưu phương án có RMSE `stable` thấp nhất, rồi mới chạy validation với dải seed không giao nhau. Đề xuất được cố định trước bước đánh giá; `validation.role=EVALUATION_ONLY_NO_RESELECTION`. Seed riêng tạo các lần rút nhiễu khác từ **cùng mô hình**, với cùng config, số frame và điều kiện nhiễu trong một nghiên cứu. Đây là kiểm chứng lặp lại trong mô phỏng, chưa phải kiểm chứng độc lập về mô hình vật lý.

Đối chiếu ngày 22/10/2026, mỗi điều kiện có 20 seed development và 20 seed validation, 60 frame/kịch bản, 19 kịch bản và ba phương án. Bảng dưới chỉ ghi RMSE gộp trên `stable`, không gộp các kịch bản lỗi vào tiêu chí chọn:

| Điều kiện | Tập seed | `none` (mV) | MA3 (mV) | SG5 bậc 2 (mV) |
| :--- | :--- | ---: | ---: | ---: |
| `noise-scale=1`, `correlation=0.3` | Development 1000–1019 | 0.496744 | 0.292110 | 0.350438 |
| Cùng điều kiện trên | Validation 2000–2019 | 0.506095 | 0.294416 | 0.355415 |
| `noise-scale=2`, `correlation=0.8` | Development 3000–3019 | 0.914272 | 0.562855 | 0.667337 |
| Cùng điều kiện trên | Validation 4000–4019 | 0.951474 | 0.575064 | 0.689231 |

Cả hai nghiên cứu chọn `moving_average` trên development. RMSE validation của phương án đã chọn lần lượt là **0,294416 mV** và **0,575064 mV**; không chọn lại từ bảng validation. Bảng development mặc định lặp lại số ở mục 2.4 vì giữ cùng simulator, config và seed, chứ không phải bằng chứng độc lập mới cho tập development đó.

Hồ sơ cục bộ: `output/research/baseline/{summary.json,metrics.csv}` và `output/research/noise2_corr08/{summary.json,metrics.csv}`. Mỗi CSV có 2280 dòng dữ liệu: 40 seed × 19 kịch bản × 3 phương án. Python 3.11.7, NumPy 1.26.4, SciPy 1.11.4; hash config trùng mục 2.4. SHA-256 `metrics.csv` lần lượt là `74e1b6a10031308540e7c85231e04cd08ad0343370983a5a1b79487ae07f39cc` và `c879268cc0001104aa6b3661a79942ed0042aeae0d460ab600043e99e63395d2`. Các đường dẫn `output/` không được Git lưu mặc định; phải giữ báo cáo hoặc tái lập bằng mục 7.3, không xem đường dẫn là bằng chứng thay cho tệp.

Cách đọc đúng báo cáo mới:

- `summary.json.stable_rmse_mv` và `recommended_for_stationary_simulation` thuộc development. `validation.selected_method_from_development` giữ lựa chọn đã cố định; `validation.selected_method_rmse_mv` là sai số đánh giá của lựa chọn đó. `configured_method` là phương án trong config, không tự được ghi đè bằng đề xuất.
- `n_frame_keep` là số frame sau cổng vật lý và Hampel. `n_common` là số điểm có đầu ra hữu hạn ở cả ba kênh **và cả ba phương án**; `n_error_values=3*n_common`. Nó khác `n_filtered` riêng của MA3 ở mục 3.4; không so trực tiếp lượng hỗ trợ giữa lần chạy 30 frame và nghiên cứu 60 frame.
- `expected_faults`, `detected_faults`, `false_rejects` đối chiếu với `expected_frame_fault`, không phải mọi biến cố đã chèn. Một số lỗi cấp cụm hoặc sai lệch cố định không được nhãn này yêu cầu loại từng frame. `group_decision` là quyết định của pipeline với bộ lọc đang cấu hình, được lặp lại ở ba dòng ứng viên; benchmark chưa chạy ba quyết định QC cụm độc lập.
- Có hỗ trợ thì mã vẫn có thể tính sai số cho cụm `REMEASURE`; tiêu chí RMSE `stable` cũng không tự lọc theo `ACCEPTED`. Vì vậy phải xem đồng thời quyết định cụm và lượng hỗ trợ, không lấy việc có RMSE hoặc có đề xuất làm điều kiện xuất tập sạch.
- Tăng `noise-scale` không tự tăng sàn Hampel hoặc ngưỡng QC. Hai điều kiện trên đồng thời đổi thang nhiễu, tương quan và dải seed, nên chưa tách được ảnh hưởng riêng từng yếu tố. Chưa có khảo sát nhiễu tương quan theo thời gian, khoảng tin cậy hoặc tiêu chí validation đạt/trượt tự động. Mã không tạo đồ thị benchmark hoặc tự kết luận giai đoạn nghiên cứu đã hoàn tất.

Kết quả mới củng cố lựa chọn MA3 **trong ba cấu hình và hai điều kiện đã chạy**. Chưa đủ để chốt tối ưu toàn cục hoặc xác nhận các ngưỡng vật lý. Hợp đồng CLI và toàn bộ trường kết quả được duy trì tại [SPECIFICATIONS.md](SPECIFICATIONS.md#comparison-contract).

---

<a id="yeu-cau-2"></a>

## 3. Yêu cầu 2: Mô phỏng và xử lý dữ liệu sau firmware

### 3.1. Luồng thu nhận thật

1. **Firmware:** điều khiển LED theo thứ tự 940 → 850 → 1050 nm, với mỗi kênh có chu trình `dark_pre → on → dark_post`. OPT101 được đọc qua ADS1115, hiện cấu hình **AIN0 single-ended**, single-shot 128 SPS ở chế độ frame thường. Chuyển đổi ADC 128 SPS khác với nhịp hoàn tất frame mặc định 2 Hz.
2. **Thông tin môi trường:** đọc TMP117 và TSL2591, giữ trạng thái cảm biến, tuổi dữ liệu nhiệt, raw counts, lux và thông số gain/tích phân. Giá trị lux trong firmware là đại lượng chẩn đoán; vị trí cảm biến nhiệt và hiệu chuẩn vẫn phải kiểm tra trên bố trí thật.
3. **Giao thức và logger:** chế độ `MEAS`, protocol 2, gửi 33 cột. [serial_logger.py](../serial_logger.py) thêm `host_received_at_utc` thành 34 cột. Đây là thời gian đồng hồ hệ điều hành ở UTC, không có bảo đảm đồng bộ nguyên tử. Phân đoạn và độ dốc dùng `dev_ts_ms` của thiết bị.
4. **Bằng chứng thu nhận:** giữ bytes nhận trong `.csv.wire.bin`; logger frame thường tạo tệp dạng `<raw.csv>.<token>.manifest.json` cùng sidecar lỗi và SHA-256. Tệp `.capture.json` thuộc nhánh burst, không phải tên manifest của logger frame thường.
5. **Python:** kiểm tra schema, dữ liệu hữu hạn, metadata, thứ tự và thời gian; cách ly bản ghi lỗi rồi chạy tiền xử lý. SHA-256 giúp phát hiện thay đổi so với bản kê, không chứng minh cảm biến đã đo đúng về vật lý.

Nguồn: [firmware](../firmware/src/main.cpp), [schema.py](../nir_pipeline/schema.py), [acquisition.py](../nir_pipeline/acquisition.py). Các chân và bố trí phần cứng vẫn mang trạng thái chưa kiểm định trong [board_config.h](../firmware/include/board_config.h).

### 3.2. Mô phỏng kiểm thử những gì?

[simulation.py](../nir_pipeline/simulation.py) tạo dữ liệu cùng schema để đi qua cùng pipeline. Đây là **19 kịch bản tín hiệu có lỗi được chèn theo quy tắc**, gồm cả trường hợp ổn định; không phải 19 mô hình vật lý đầy đủ đã được đối chiếu với thiết bị:

| Kịch bản | Biến đổi được chèn trong mô phỏng |
| :--- | :--- |
| `stable` | Mức gần hằng, nhiễu Gaussian, nền tối và lượng tử hóa ADC |
| `spike_one`, `spike_three` | Một frame tăng 30 mV ở kênh 940 hoặc cả ba kênh |
| `common_mode`, `ratio_change` | Một frame tăng 10% ở cả ba kênh hoặc riêng kênh 850 |
| `step_motion`, `bubble_step` | Giảm 10% từ giữa cụm đến hết cụm |
| `led_drift` | Giảm tuyến tính đến 8% ở cuối cụm |
| `ambient_constant` | Tăng cả hai pha dark thêm 8 mV |
| `dark_drift` | Tăng riêng dark-post thêm 5 mV |
| `weak`, `saturation` | Cường độ khoảng 1 mV; hoặc ON kênh 850 bằng 2000 mV |
| `temp_trend` | Nhiệt độ có độ dốc 0,08 °C/s, kèm hệ số ảnh hưởng quang giả lập |
| `temperature_shift` | Nhiệt độ cố định 25,6 °C, kèm hệ số ảnh hưởng quang giả lập |
| `ambient_light` | Raw counts ch0 = 200, lux = 1,0 |
| `temperature_high`, `sensor_stale` | Nhiệt độ 28 °C, vượt dung sai 25 ± 1 °C; hoặc tuổi dữ liệu 2000 ms |
| `bubble_transient` | Giảm 25% trên bốn frame giữa cụm |
| `dirty_cuvette` | Giảm cố định 15% trong cả cụm |

Tên như `step_motion` hoặc `bubble_step` là cách diễn giải một dạng biến đổi đã chọn; hai kịch bản có thể dùng cùng mô hình số. Chúng chưa chứng minh mọi rung tay, bọt khí hoặc vết bẩn đều sinh ra đúng dạng đó. Chế độ `--temperature-calibration` tạo riêng năm mức nhiệt cố định để thử quy trình ước lượng hệ số; không phải kịch bản lỗi thứ 20 hoặc dữ liệu hiệu chuẩn phần cứng.

### 3.3. Cách ly latent truth và mức độ kiểm chứng

File `.truth.csv` giữ mức không nhiễu, nhãn biến cố và thông tin phục vụ đánh giá. `process_records()` nhận các bản ghi đo cùng cấu hình, không đọc sidecar truth. Script so sánh dùng truth **sau khi xử lý** để tính sai số và đối chiếu nhãn.

Kiểm thử `test_simulation_repeatable_and_truth_never_consumed` kiểm tra tính lặp lại, sự tách biệt trường truth khỏi bản ghi và dữ liệu nồng độ mô phỏng; các kiểm thử khác kiểm tra nhãn không ảnh hưởng kết quả. Kết hợp với kiểm tra mã nguồn, đây là bằng chứng về thiết kế tách dữ liệu đánh giá khỏi quyết định. Nó không chứng minh độ trung thực vật lý của bộ mô phỏng hoặc độ chính xác của thiết bị thật.

<a id="simulation-results"></a>

### 3.4. Kết quả chạy mẫu và trường hợp chưa phát hiện được

Với cấu hình mặc định, `seed=42`, 30 frame cho mỗi kịch bản, tổng cộng 570 frame, kết quả tiêu biểu là:

| Kịch bản | n_valid / n_raw | n_filtered | Quyết định cụm và cách hiểu |
| :--- | :--- | ---: | :--- |
| `stable` | 30/30 | 28 | `ACCEPTED`: đủ độ ổn định và hỗ trợ lọc |
| `spike_one`, `spike_three`, `common_mode`, `ratio_change` | 29/30 mỗi cụm | 25 mỗi cụm | `ACCEPTED`: loại frame xung, giữ các điểm đủ ngữ cảnh |
| `step_motion`, `led_drift` | 30/30 mỗi cụm | 28 mỗi cụm | `REMEASURE`: `UNSTABLE_GROUP:λ`, `TREND:λ` |
| `temp_trend` | 30/30 | 28 | `REMEASURE`: `TEMP_TREND` |
| `ambient_constant`, `dark_drift`, `weak`, `saturation`, `ambient_light`, `temperature_high`, `sensor_stale` | 0/30 mỗi cụm | 0 | `REMEASURE`: các frame bị cổng vật lý loại |
| `bubble_step` | 29/30 | 25 | `REMEASURE`: độ biến thiên và xu thế quang vượt ngưỡng |
| `bubble_transient` | 29/30 | 26 | `REMEASURE`: `UNSTABLE_GROUP:λ` |
| `dirty_cuvette` | 30/30 | 28 | `ACCEPTED`: suy giảm cố định không bị QC ổn định phát hiện khi thiếu đối chứng quang |
| `temperature_shift` | 30/30 | 28 | `ACCEPTED`: nằm trong dung sai nhiệt; sai lệch quang do nhiệt chưa được bù |

Tổng: 7/19 cụm được chấp nhận, 12/19 cụm yêu cầu đo lại, 184 frame đủ điều kiện vào `clean_dataset.csv`. Đây không phải độ nhạy/độ đặc hiệu tổng quát: kịch bản và biên độ đã được chọn trước, số mẫu hữu hạn, và không phải mọi trường hợp chấp nhận đều chứng minh không có sai lệch. Lệnh và tệp đối chiếu ở mục 7.

### 3.5. Các tệp đầu ra phải dùng đúng

- `processed_signal.csv`: tất cả frame đã qua xử lý, gồm giá trị thô suy ra, giá trị lọc, cờ và quyết định.
- `sample_summary.csv`: thống kê theo cụm, gồm `I850_mean_mv`, `I850_filtered_mean_mv` và các trường tương tự ở hai kênh còn lại.
- `clean_dataset.csv`: **từng frame** có `accepted_for_analysis=true`, không phải bảng trung bình theo cụm.
- `rejected_log.csv`: điểm không vào tập sạch, gồm lỗi frame, cụm bị loại và điểm thiếu cửa sổ lọc.
- `invalid_records.csv`: bản ghi bị cách ly do lỗi đầu vào hoặc bằng chứng thu nhận.
- `config_used.json`, `manifest.json`: cấu hình, nguồn dữ liệu, hash và số lượng đầu ra; `scientifically_validated=false`.
- `signals.png`: biểu đồ tạo khi dùng `--plots`.

Giữ riêng khái niệm `frame_decision=KEEP`, `group_decision=ACCEPTED` và `accepted_for_analysis=true`: một frame không lỗi trong cụm đạt QC vẫn có thể thiếu láng giềng để xuất giá trị MA3.

### 3.6. Bổ sung ánh xạ mô hình nhiễu với tham số nghiên cứu

Trước biến cố được chèn, [`simulate()`](../nir_pipeline/simulation.py) tạo nhiễu cường độ:

$$\sigma_c=k\sqrt{\sigma_{0,c}^2+(\beta_cL_c)^2},\qquad e_{c,i}=\sigma_c\left(\sqrt r\,z_i+\sqrt{1-r}\,z_{c,i}\right).$$

$L_c$ là mức thật của cụm sau hệ số nạp lại mẫu; $\sigma_{0,c}$ là `noise_sigma0_mv`, $\beta_c$ là `noise_rho`, $k$ là `--noise-scale`, $r$ là `--correlation`. Các biến $z$ là Gaussian chuẩn; $z_i$ chung cho ba kênh cùng frame, các thành phần còn lại độc lập. `noise_rho` mô tả phụ thuộc mức tín hiệu, **khác** tương quan giữa kênh. Tại config hiện tại, $\sigma_0=0.5$ mV và $\beta=0$, nên $k=2$ cho thang nhiễu cường độ 1,0 mV trước các biến đổi tiếp theo.

Mỗi frame rút nhiễu mới, nên `correlation=0.8` không có nghĩa nhiễu tương quan theo thời gian 0,8. Tham số này cũng không phải hệ số quan sát được bắt buộc sau lượng tử hóa, trừ nền và chèn lỗi. `noise-scale` không thay jitter dark 0,015 mV, mức lượng tử hóa, telemetry hoặc biên độ/thời lượng biến cố; sàn phát hiện `noise_floor_mv=0.5` mV vẫn là một tham số riêng. Vì vậy không gọi điều kiện thứ hai là “mọi nguồn nhiễu đều tăng gấp đôi”.

Nhánh benchmark gọi trực tiếp `simulate()` → `process_records()` trong bộ nhớ, với truth chỉ dùng sau đó để chấm điểm. Demo tạo CSV rồi xử lý ở mục 7.1 còn kiểm tra luồng đọc schema và xuất tệp; benchmark không thay thế kiểm thử schema/logger. Mô phỏng nhiệt chuyên biệt `--temperature-calibration` dùng fixture riêng, không áp dụng các đối số stress `noise-scale/correlation` như nhánh frame thông thường; xem [đặc tả mô phỏng](SPECIFICATIONS.md#simulation-noise).

---

<a id="yeu-cau-3"></a>

## 4. Yêu cầu 3: Lọc nhiễu bằng Python

### 4.1. Trừ nền ba pha và điều kiện có hiệu lực

$$D_\lambda=\frac{S_{\lambda,dark\_pre}+S_{\lambda,dark\_post}}{2},\qquad I_{\lambda,raw}=S_{\lambda,on}-D_\lambda.$$

Ví dụ: dark-pre = 7,4 mV, dark-post = 7,6 mV, ON = 107,5 mV thì $D=7,5$ mV và $I_{raw}=100,0$ mV. Các pha nguồn vẫn được giữ.

Nếu nền có dạng $D(t)=a+bt$, phép trung bình hai nền ước lượng đúng nền tại ON khi $t_{on}=(t_{pre}+t_{post})/2$. Khi thời điểm không đối xứng hoặc nền phi tuyến, còn sai số dư. Frame CSV hiện không chứa timestamp riêng của từng pha, nên cần đo timing thực tế để kiểm tra giả thiết này; không tuyên bố đã triệt tiêu mọi trôi nền.

Nếu nhiễu của ba pha độc lập thì:

$$\operatorname{Var}(I_{raw})=\sigma_{on}^2+\frac{\sigma_{pre}^2+\sigma_{post}^2}{4}.$$

Vì vậy, khử nền không mặc nhiên làm giảm phương sai ngẫu nhiên; nó chủ yếu giảm sai lệch nền cộng. Có tương quan giữa các pha thì phải tính thêm các hạng hiệp phương sai. `noise_floor_mv` cần được xác lập phù hợp với đại lượng sau trừ nền, không chỉ lấy một thông số ADC.

### 4.2. Hampel: phát hiện và đánh mask, không thay số

Trên mỗi đoạn qua cổng vật lý, với $\mathcal W_i=\{i-2,\ldots,i+2\}$:

$$\widetilde x_i=\operatorname{median}_{j\in\mathcal W_i}x_j,$$
$$s_i=\max\left(1.4826\operatorname{median}_{j\in\mathcal W_i}|x_j-\widetilde x_i|,\ noise\_floor_\lambda\right),$$
$$|x_i-\widetilde x_i|>3s_i\quad\Rightarrow\quad SPIKE\_CH:\lambda.$$

Với cửa sổ `[100, 100, 130, 100, 100]` mV, median = 100 mV, MAD = 0, sàn 0,5 mV tạo ngưỡng 1,5 mV. Điểm 130 mV bị gắn cờ; không thay bằng 100 mV. Nếu một kênh bị gắn cờ thì loại cả frame đa kênh, nhằm giữ tính đồng bộ vector đo.

**Xử lý biên đúng theo mã:** các điểm có đủ cửa sổ 5 được đánh `FULL_CONTEXT`. Các điểm thiếu cửa sổ đầy đủ vẫn có thể được kiểm tra bằng cửa sổ đối xứng nhỏ hơn; điểm đầu/cuối của đoạn dài ít nhất 3 dùng median/MAD của đoạn. Chúng vẫn mang `INSUFFICIENT_CONTEXT`, không được tính như có đủ ngữ cảnh 5 điểm. Không tạo điểm đệm hoặc điểm nội suy.

Hampel chạy một lượt trên các đoạn qua cổng vật lý. Sau khi có mask của cả ba kênh, mới chia lại đoạn cho MA3. Không mô tả đây là phát hiện lặp cho đến khi loại hết mọi ngoại lai.

### 4.3. MA3 và phân đoạn liên tục

$$y_i=\frac{x_{i-1}+x_i+x_{i+1}}{3},\qquad x_i=I_{\lambda,input,i}.$$

Đoạn bị ngắt nếu frame không sử dụng được, `run_order` không tăng đúng 1, `source_line` có mặt nhưng không tăng đúng 1, hoặc:

$$|\Delta t-500\ \mathrm{ms}|>50\ \mathrm{ms}.$$

Không lọc xuyên ranh giới cụm, qua frame bị loại hoặc qua khoảng mất dữ liệu. Đoạn dài $L$ có tối đa $\max(0,L-2)$ điểm MA3; đoạn ngắn hơn 3 không tạo được điểm lọc. Hai đầu đoạn không có kết quả lọc hợp lệ: nội bộ là `NaN`, khi xuất bản ghi là `None` và thành ô trống CSV.

Ví dụ, `[100, 100.3, 99.7]` mV tạo giá trị trung tâm 100,0 mV; hai đầu thiếu hỗ trợ. MA3 có gain bằng 1 ở DC nhưng làm thay đổi các thành phần biến thiên theo thời gian. Không bảo đảm bảo toàn mọi biên độ hoặc dạng xung.

### 4.4. Nhiệt độ: kiểm tra điều kiện và bù có điều kiện

Cổng nhiệt độ và `TEMP_TREND` nhằm từ chối điều kiện ngoài phạm vi đang đặt. Chúng không tương đương với hiệu chỉnh ảnh hưởng nhiệt lên LED, cảm biến và mẫu.

Khi đã có mô hình đủ điều kiện, mã hỗ trợ:

$$I_{corrected,\lambda}=\frac{I_{raw,\lambda}}{1+\alpha_\lambda(T-T_{ref})}.$$

Mặc định tính năng tắt và $I_{input}=I_{raw}$. Khi bật và đầu vào đạt cổng, $I_{input}=I_{corrected}$, còn $I_{raw}$ không bị ghi đè. Ngoài miền nhiệt của mô hình, frame bị `TEMP_MODEL_OUT_OF_RANGE`.

[Quy trình characterization](../scripts/characterize_signal.py) yêu cầu cùng mẫu, nồng độ, cuvette, nguồn phát và hình học quang; tối thiểu ba nhóm ổn định ở ba nhiệt độ khác nhau, trải ít nhất 0,5 °C và bao quanh nhiệt độ tham chiếu. Profile `TRIAL` chỉ dùng cho simulation; khi chạy `--data-source real`, profile được bật phải là `EMPIRICAL`. Việc fit được hệ số chưa thay thế kiểm tra trên dữ liệu độc lập.

### 4.5. Nhánh riêng cho nhiễu điện lưới 50/100/150 Hz

Chuỗi frame 2 Hz có Nyquist 1 Hz, không đủ thông tin để xác định riêng các thành phần 50/100/150 Hz. Với lấy mẫu lý tưởng đúng 2 Hz, các hài đúng bội của 2 Hz còn có thể alias về DC; khi lệch tần số hoặc có jitter, biểu hiện có thể khác. Không suy ra nguyên nhân điện lưới chỉ từ dao động chậm trong CSV frame.

Nhánh [capture_mains.py](../scripts/capture_mains.py) thu dữ liệu ADC riêng từng kênh và pha. ADC được cấu hình 860 SPS, nhưng chu kỳ yêu cầu 2000–3000 µs tương ứng nhịp danh định khoảng **333–500 điểm/s**, khác với 860 điểm/s. Timestamp `dev_ts_us` là thời điểm đọc trả dữ liệu trên thiết bị, không phải UTC hoặc phép xác nhận chính xác thời điểm lấy mẫu analog.

[mains.py](../nir_pipeline/mains.py) kiểm tra timestamp tăng, jitter/gap, đủ số chu kỳ và điều kiện bảo thủ:

$$\frac{1}{\max(\Delta t)}>2\times150\ \mathrm{Hz}.$$

Mô hình được fit là:

$$y(t)=a_0+a_1\frac{t-\bar t}{\Delta T}+\sum_{m=1}^{3}\left[a_m^{(c)}\cos(2\pi m50t)+b_m^{(s)}\sin(2\pi m50t)\right].$$

Mã trừ **chỉ thành phần tuần hoàn**, giữ DC và xu thế; đánh mask ngoại lai trên residual rồi fit lại một lần. Burst có quá nhiều xung, timing không đạt hoặc mô hình không xác định được bị từ chối. Residual RMS cao hoặc xu thế quá lớn dẫn đến `REMEASURE` theo điều kiện trong mã.

Giới hạn phải công bố: đây là khử thành phần điều hòa được cấu hình trên dữ liệu burst riêng, không khôi phục thông tin đã alias trong file 2 Hz. Nhánh burst không có đầy đủ telemetry nhiệt/ánh sáng để thay thế QC frame thường; kết quả ghép ba pha được ghi rõ là chẩn đoán pha ADC. Tần số điện lưới thay đổi hoặc nhiễu không nằm trong mô hình có thể để lại residual; vẫn cần xem xét chống alias và đáp ứng analog/ADC. Xem [datasheet ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf).

---

<a id="yeu-cau-4"></a>

## 5. Yêu cầu 4: Điều kiện loại frame và kiểm soát chất lượng cụm

### 5.1. Cổng vật lý từng frame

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

### 5.2. Cơ sở và tình trạng xác lập ngưỡng

**Ngưỡng 5 mV và sàn 0,5 mV.** Hiện 0,5 mV là tham số thử nghiệm, chưa có hồ sơ trong tài liệu này chứng minh đó là SD nhiễu của thiết bị thật. Nếu thực nghiệm xác nhận SD của đại lượng phù hợp là 0,5 mV thì 5 mV tương ứng tỷ số biên độ/SD bằng 10. Điều đó chưa tự xác lập LOQ nồng độ. Định lượng chất cần đường hiệu chuẩn, độ nhạy đáp ứng và kiểm tra độ chính xác/độ chụm tại mức cần định lượng; xem [ICH Q2(R2)](https://database.ich.org/sites/default/files/ICH_Q2%28R2%29_Guideline_2023_1130_ErrorCorrection_2025.pdf).

Ở PGA ±2,048 V, một LSB ADS1115 tương ứng 0,0625 mV theo thang quy đổi. LSB khác với RMS nhiễu toàn hệ thống; không suy ra trực tiếp sàn 0,5 mV từ số bit hoặc LSB. Sàn dưới của thang đo Hampel cũng cần kiểm tra xem có phù hợp SD thực của từng kênh hay không.

**Ngưỡng 1900 mV.** Đây là mức phòng ngừa bằng khoảng 92,8% giá trị PGA một phía 2048 mV. Tỷ lệ này chưa chứng minh OPT101 bắt đầu phi tuyến tại 1900 mV. Giới hạn đầu ra OPT101 phụ thuộc nguồn cấp và điều kiện tải, còn giới hạn ADC phụ thuộc PGA và miền điện áp đầu vào cho phép. Cần kiểm tra tuyến tính và clipping trên mạch thật trước khi chốt; xem [OPT101](https://www.ti.com/lit/ds/symlink/opt101.pdf) và [ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf).

**Các ngưỡng 2%, 20%, 50%, 8 mẫu và dung sai nhiệt/ánh sáng.** Đây là tiêu chí kỹ thuật ban đầu nhằm kiểm tra độ ổn định và mức hỗ trợ dữ liệu, chưa phải hằng số suy ra từ định luật vật lý. Phải chọn theo mục tiêu sai số, tỷ lệ loại nhầm/bỏ sót chấp nhận được và kết quả khảo sát độc lập.

Quy trình xác lập tiếp theo: đo dark lặp lại theo kênh ở các điều kiện nguồn/nhiệt thích hợp; đo mẫu trắng và mẫu ổn định; khảo sát tuyến tính khi thay mức quang; chèn hoặc tạo biến cố có kiểm soát; chọn ngưỡng trên dữ liệu phát triển rồi đánh giá trên lần đo/ngày đo khác. Ghi số mẫu, điều kiện, thống kê, hash nguồn và phiên bản cấu hình. Không chỉnh ngưỡng chỉ để một lần đo bất lợi trở thành đạt.

### 5.3. Định nghĩa chính xác các tập điểm QC

Đặt $G$ là các frame qua cổng vật lý; $V$ là các frame còn lại sau cả cổng vật lý và Hampel; $F\subseteq V$ là các frame có đủ đầu ra lọc ở cả ba kênh. Khi đó:

- `n_raw`: số frame đọc được của cụm cộng bản ghi lỗi gán được vào cụm; không tự tính lại mọi frame vật lý chưa từng được ghi nhận.
- `n_valid` = số phần tử $V$, **không phải** số phần tử $G$.
- `n_filtered` = số phần tử $F$.
- `detection_coverage`: số frame được đánh có đủ cửa sổ Hampel 5 điểm chia cho số frame trong $G$; nếu không có frame qua cổng thì bằng 0. Ngữ cảnh được xác định trước khi áp dụng mask Hampel.

Nhóm có `group_id = session:boot:sample:first_run_order`. 30 frame là độ dài của lần chạy minh họa, không phải ràng buộc cố định trong `summarize_group()`.

### 5.4. Điều kiện chấp nhận cụm

Một cụm chỉ `ACCEPTED` khi không có cờ QC cụm. Các tiêu chí mặc định:

1. `n_valid ≥ 8`; nếu thiếu: `LOW_N_VALID`.
2. Tỷ lệ loại $(n_{raw}-n_{valid})/n_{raw}\le0.20$; nếu vượt: `HIGH_REJECT_RATE`. Tỷ lệ này gồm cả loại do Hampel, không chỉ cổng vật lý. Với `n_raw=30`, cần ít nhất 24 frame hợp lệ để đạt riêng tiêu chí này.
3. `detection_coverage ≥ 0.50`; nếu thiếu: `LOW_DETECTION_COVERAGE`.
4. `n_filtered ≥ 3`; nếu thiếu: `LOW_FILTER_SUPPORT`.
5. Không có bản ghi lỗi gán vào cụm (`INVALID_RECORDS_IN_GROUP`); đồng thời không có bản ghi lỗi chưa gán được vào cụm nào. Trường hợp chưa gán được khiến các cụm đều mang `INVALID_RECORDS_UNASSIGNED`.
6. Trị tuyệt đối độ dốc nhiệt trên tập $G$ không vượt 0,05 °C/s; nếu vượt: `TEMP_TREND`.
7. Từng kênh đạt độ ổn định CV/SD và xu thế quang như định nghĩa dưới đây.
8. Nếu đối chứng quang bật, độ lệch so với tham chiếu phải đạt ngưỡng ở mục 5.5.

**CV và SD:** tính trên $I_{raw}$ của tập $V$, với SD mẫu (`ddof=1`):

$$\bar I_\lambda=\frac{1}{|V|}\sum_{i\in V}I_{\lambda,raw,i},\qquad CV_\lambda=100\frac{SD_\lambda}{|\bar I_\lambda|}.$$

Kênh bị `UNSTABLE_GROUP:λ` khi **cả** $CV>2\%$ **và** $SD>0.5$ mV. Tiêu chí đạt tương đương $CV\le2\%$ **hoặc** $SD\le0.5$ mV. Nhánh SD cho phép một mức nhiễu tuyệt đối nhỏ khi tín hiệu thấp; nó không chứng minh độ chính xác tương đối 2% cho mọi mẫu.

**Xu thế quang:** tính trên $I_{input}$ của tập $G$ trước mask Hampel, nên không che bước nhảy dài bằng cách bỏ các điểm ngoại lai. Khi bù nhiệt tắt, $I_{input}=I_{raw}$; khi bật và đủ điều kiện, đây là tín hiệu đã bù nhiệt nhưng chưa làm mượt. Đặt:

$$q_\lambda=\max\left(|\operatorname{median}_{i\in G}(I_{\lambda,input,i})|,\ weak\_min_\lambda\right),\qquad b=\max(1,\lfloor |G|/3\rfloor).$$

Với $s_\lambda$ là hệ số góc Theil–Sen theo giây và $\Delta t$ là khoảng từ điểm đầu tới điểm cuối trong $G$:

$$Trend_\lambda=\frac{\max\left(|s_\lambda|\Delta t,\ |\operatorname{median}(x_{cuối\ b})-\operatorname{median}(x_{đầu\ b})|\right)}{q_\lambda}.$$

Nếu $Trend_\lambda>0.02$, gán `TREND:λ`. Độ dốc nhiệt cũng dùng Theil–Sen trên thời gian thiết bị và tập $G$. Nguồn: [summarize_group()](../nir_pipeline/core.py).

**Nguyên tắc đúng:** CV, SD và xu thế không được tính từ giá trị MA3. Tuy nhiên, quyết định cuối vẫn phụ thuộc `n_filtered`, nên không nói “toàn bộ quyết định hoàn toàn độc lập với bộ lọc”. Mã tính hỗ trợ lọc và thống kê trong cùng bước tổng hợp; sự độc lập cần bảo vệ là không dùng tín hiệu đã làm mượt để làm các chỉ tiêu ổn định trông tốt hơn.

### 5.5. Sai lệch cố định và đối chứng quang

Một cuvette bẩn làm giảm cố định 15% vẫn có thể có CV thấp và Trend gần 0. Khi `optical_reference.enabled=false`, hệ thống phát cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED` nhưng không tự loại kiểu sai lệch đó; kết quả `dirty_cuvette` ở mục 3.4 minh họa trực tiếp.

Khi có tham chiếu sạch **cùng mẫu/nồng độ và điều kiện quang**, mã so sánh median của $I_{input}$ trên tập $V$ với baseline theo kênh:

$$\left|\frac{\operatorname{median}_{i\in V}(I_{\lambda,input,i})}{baseline_\lambda}-1\right|>0.02\quad\Rightarrow\quad OPTICAL\_BASELINE\_DEVIATION:\lambda.$$

Mã dùng thêm `np.isclose` tại biên 2% để tránh loại chỉ do sai số dấu phẩy động. Tạo baseline bằng [characterize_signal.py](../scripts/characterize_signal.py), chế độ `optical-reference`, với xác nhận `--same-optical-sample`; dữ liệu thật cần profile `EMPIRICAL`. Không dùng tùy tiện baseline của một nồng độ để loại mẫu ở nồng độ khác, vì suy giảm quang có thể là đáp ứng cần đo. Cờ lệch baseline cũng không tự phân biệt vết bẩn, nguồn LED đổi hay thay hình học.

### 5.6. Ví dụ quyết định tại biên và đầu ra

- Giữ các điều kiện khác hợp lệ: $I_{raw}=4.99$ mV bị `WEAK_SIGNAL`, đúng 5,00 mV không bị riêng cờ này. Một pha raw đúng 1900 mV bị `SATURATION` dù hiệu sau trừ nền nhỏ.
- Cụm 30 frame có 6 frame bị loại: tỷ lệ 20%, đạt riêng tiêu chí tỷ lệ. Có 7 frame bị loại: 23,33%, `HIGH_REJECT_RATE`.
- Cụm 30 frame ổn định liên tục có thể có `n_valid=30`, `n_filtered=28`. Hai điểm biên được giữ trong dữ liệu truy vết nhưng không vào tập sạch.
- Nếu loại một spike ở giữa cụm 30 frame, MA3 có thể còn 25 điểm do đoạn bị tách. Không nối hai phía của spike để tạo thêm giá trị lọc.
- `REMEASURE` nghĩa là không xuất điểm của cụm vào tập sạch. Dữ liệu nguồn, frame đã xử lý và thống kê vẫn được giữ để điều tra; không “hủy” hoặc xóa bằng chứng cụm đo.

---

<a id="phan-bien"></a>

## 6. Hỏi đáp phản biện

### Câu 1. Vì sao chọn MA3 khi còn Kalman, SG và các cửa sổ lớn hơn?

> Chúng em xử lý mức quang gần dừng trong một cụm đo. MA3 đơn giản, có gain DC bằng 1 và mất ít điểm biên. Trong benchmark đã nêu rõ cấu hình và seed, MA3 có RMSE thấp hơn không làm mượt và SG5. Chúng em chốt nó làm mặc định trong phạm vi đó; chưa tuyên bố tối ưu toàn cục. Cửa sổ lớn hơn có thể giảm nhiễu hơn nhưng cần đánh đổi số điểm giữ lại và độ phân giải thời gian; Kalman hoặc IIR cần một nghiên cứu đối chứng riêng nếu đưa vào lựa chọn.

### Câu 2. Đã có mô phỏng rung tay thì có thể nói xử lý được rung tay thực tế chưa?

> Chưa thể khái quát như vậy. Chúng em đã kiểm tra được phản ứng của phần mềm trước xung, bước nhảy và suy giảm có quy tắc. Rung tay thực tế có thể kéo dài, có tương quan đa kênh và gây thay đổi hình học phức tạp hơn. Cần thu dữ liệu có/không có tác động cơ học được kiểm soát, gắn nhãn độc lập rồi đánh giá loại nhầm, bỏ sót và chất lượng sau xử lý.

### Câu 3. Vì sao không nội suy điểm bị loại?

> Trong phạm vi dự án, chúng em ưu tiên mỗi giá trị dùng phân tích có nguồn đo và ngữ cảnh lọc rõ ràng, nên không điền điểm mất. Điểm xung bị mask, giá trị nguồn vẫn được giữ; nếu quá thiếu dữ liệu hoặc cụm không ổn định thì yêu cầu đo lại. Nội suy là phương pháp ước lượng hợp lệ khi có mô hình và đánh giá độ không chắc chắn thích hợp, nhưng dự án chưa xác lập các điều kiện đó cho khoảng mất do biến cố quang.

### Câu 4. Các ngưỡng 5 mV, 1900 mV và CV 2% lấy từ đâu?

> Đây là các ngưỡng thử nghiệm có phiên bản trong cấu hình. Mức 5 mV được đặt tương ứng 10 lần tham số sàn 0,5 mV; 1900 mV là cổng phòng ngừa dưới PGA 2048 mV; CV 2% là mục tiêu ổn định ban đầu. Chúng em chưa coi chúng là sàn nhiễu đã đo, giới hạn phi tuyến đã xác nhận hoặc LOQ nồng độ. Trước khi dùng để kết luận thực nghiệm, cần đo noise và tuyến tính từng kênh, đánh giá tác động nhiệt/ánh sáng và xác nhận ngưỡng trên dữ liệu độc lập.

### Câu 5. Sau làm mượt, CV đẹp hơn có làm mẫu xấu được chấp nhận không?

> Không dùng CV sau MA3 để ra quyết định. CV/SD tính trên tín hiệu thô sau trừ nền của các frame còn lại sau Hampel; xu thế quang và nhiệt tính trên các frame qua cổng vật lý. Cụm bước nhảy hoặc trôi vẫn bị yêu cầu đo lại trong mô phỏng. Ngoài ra còn điều kiện đủ hỗ trợ lọc, nên quyết định không hoàn toàn độc lập với cấu hình bộ lọc. Một sai lệch cố định vẫn có thể được chấp nhận nếu chưa có đối chứng phù hợp.

### Câu 6. Làm sao chứng minh lọc không làm sai kết quả nồng độ?

> Hiện chúng em chứng minh được dữ liệu nguồn được giữ, đầu ra lọc truy xuất được, và sai số cường độ giảm trong mô phỏng có latent truth. Chúng em chưa có bằng chứng kết luận về sai số nồng độ. Muốn đưa ra kết luận đó cần mẫu chuẩn, phương pháp tham chiếu, mô hình hiệu chuẩn và đánh giá độc lập ảnh hưởng của tiền xử lý lên bias, độ chụm và sai số dự đoán. Khi so sánh trung bình thô và lọc cũng phải dùng cùng tập điểm hỗ trợ và cùng miền tín hiệu; các trung bình trong `sample_summary.csv` có thể dùng tập điểm khác nhau.

### Câu 7. Có khử được điện lưới từ file frame 2 Hz không?

> File frame 2 Hz không đủ để xác định riêng nhiễu 50/100/150 Hz; pipeline ghi cảnh báo này. Chúng em có nhánh burst riêng, kiểm tra timestamp thực và fit các thành phần điều hòa trước khi trừ chúng. Nhánh đó không khôi phục dữ liệu đã alias, cũng không tự thay thế bộ QC frame có nhiệt độ và ánh sáng môi trường.

### Câu 8. 72 kiểm thử đạt có chứng minh hệ thống đo đúng không?

> Chúng chứng minh các hành vi phần mềm và giao thức đã viết trong bộ kiểm thử đang đạt, gồm biên ngưỡng, phân đoạn, bảo toàn dữ liệu và các lỗi được mô phỏng. Kiểm thử native dùng giả lập phần cứng, không thay thế xác nhận mạch và thiết bị thật. Độ chính xác phép đo cần hồ sơ thực nghiệm riêng; manifest hiện vẫn ghi `scientifically_validated=false`.

**Cập nhật câu 8:** 72 là số kiểm thử của baseline 21/10; mã mới có **75 kiểm thử đạt**, với ba bài bổ sung về development/validation nêu ở mục 7.3. Diễn giải về phạm vi bằng chứng ở câu trả lời trên vẫn áp dụng cho cả 75 bài; tăng số test không tự xác nhận độ đúng phép đo.

---

<a id="tai-lap"></a>

## 7. Tái lập kết quả và bằng chứng cần bổ sung

### 7.1. Chạy lại trên máy tính

Chạy từ thư mục gốc dự án với Python 3.11 và các phiên bản trong [requirements.txt](../requirements.txt). Ví dụ dùng môi trường `.venv` đã cài dependencies. Mỗi lần chạy phải chọn đường dẫn mới; công cụ không ghi đè dữ liệu và thư mục đầu ra đã tồn tại.

```bash
.venv/bin/python -m unittest discover -s tests -v

.venv/bin/python generate_fake_data.py \
  --config calibration_config.json \
  --output data/defense_20261021/raw_demo.csv --seed 42 --n 30

.venv/bin/python signal_processing.py \
  --input data/defense_20261021/raw_demo.csv \
  --config calibration_config.json --output output/defense_20261021/demo \
  --data-source simulation --plots

.venv/bin/python scripts/compare_filters.py \
  --config calibration_config.json --output output/defense_20261021/filters \
  --seed 1000 --trials 20 --n 60
```

Kết quả kiểm tra ngày 21/10/2026: `Ran 72 tests ... OK`, bao gồm kiểm thử C++ native khi có `g++`. Đối chiếu bảng mục 3.4 bằng `sample_summary.csv`; truy nguyên cờ frame trong `processed_signal.csv`. Đối chiếu bảng RMSE bằng `filters/summary.json` và `filters/metrics.csv`. Sidecar `raw_demo.truth.csv` chỉ dùng cho đánh giá, không truyền vào pipeline.

Lưu cả `.simulation.json`, `.truth.csv`, cấu hình, môi trường, hash đầu vào/đầu ra và danh tính mã nguồn. Báo cáo so sánh có `status=SIMULATION_ONLY`. Không gán nhãn dữ liệu mô phỏng thành dữ liệu thật để làm bằng chứng đo lường.

### 7.2. Bổ sung thực nghiệm theo từng câu hỏi

1. **Chốt thuật toán:** thử nhiều mức tín hiệu/nhiễu, độ dài đoạn, mức tương quan và cửa sổ; báo cáo RMSE, bias, tỷ lệ giữ dữ liệu và độ biến thiên giữa các lần thử. Tách dữ liệu chọn tham số khỏi dữ liệu đánh giá.
2. **Mô phỏng có đại diện:** thu mẫu sạch và biến cố có kiểm soát; đối chiếu phân phối nhiễu, tương quan, biên độ và thời lượng biến cố với mô phỏng. Có nhãn độc lập để đánh giá loại nhầm/bỏ sót ở cả cấp frame và cụm.
3. **Lọc có ích:** trình đồ thị thô/lọc/mask cùng trục thời gian và đơn vị; tính sai số trên cùng tập hỗ trợ. Kiểm tra riêng sai lệch cố định, biến cố kéo dài và ảnh hưởng của nhiệt. Với burst, kiểm tra timing, điều hòa, residual và xu thế còn lại.
4. **Ngưỡng có cơ sở:** đo sàn nhiễu sau trừ nền theo kênh, baseline tối, tuyến tính và clipping; khảo sát độ nhạy khi thay đổi ngưỡng; ghi rõ ngưỡng thử nghiệm và ngưỡng đã được xác nhận trong điều kiện nào.

Nếu phạm vi nghiệm thu chỉ là phần mềm mô phỏng/tiền xử lý, có thể bảo vệ các kết quả trong đúng phạm vi đó. Nếu kết luận về thiết bị thật hoặc nồng độ chất, phải bổ sung phép đo và đối chứng tương ứng; văn phong tài liệu không thay thế phần bằng chứng còn thiếu.

<a id="reproduce-study"></a>

### 7.3. Tái lập nghiên cứu theo mã mới và đối chiếu 75 kiểm thử

Các lệnh ở mục 7.1 giữ lại cách tái lập baseline, chưa bật validation. Hai lệnh sau bổ sung nghiên cứu đã báo cáo ở mục 2.5; thư mục đầu ra phải chưa tồn tại, đổi hậu tố lần chạy nếu đã dùng:

```bash
.venv/bin/python scripts/compare_filters.py \
  --config calibration_config.json --output output/defense_20261022/baseline \
  --seed 1000 --trials 20 --n 60 \
  --validation-seed 2000 --validation-trials 20 \
  --noise-scale 1.0 --correlation 0.3

.venv/bin/python scripts/compare_filters.py \
  --config calibration_config.json --output output/defense_20261022/noise2_corr08 \
  --seed 3000 --trials 20 --n 60 \
  --validation-seed 4000 --validation-trials 20 \
  --noise-scale 2.0 --correlation 0.8
```

Nếu bỏ `--validation-seed`, công cụ chỉ chạy so sánh một tập; `--validation-trials` đứng riêng không bật validation. CLI yêu cầu seed không âm, `trials` từ 1 đến 1000, `n≥10`, thang nhiễu hữu hạn dương, tương quan hữu hạn trong [0,1), hai dải seed không giao nhau. Mỗi nghiên cứu chỉ xuất `metrics.csv` và `summary.json`; cần lưu riêng config, mã và báo cáo. Không có `config_used.json` hoặc raw/truth lưu tự động trong thư mục benchmark.

Bộ kiểm thử hiện tại đã chạy `Ran 75 tests ... OK`, có cả hai bài C++ native với `g++`, không có skip. Ba bài mới trong [`tests/test_pipeline.py`](../tests/test_pipeline.py):

1. `test_validation_cannot_reselect_development_candidate`: giả lập validation ưu tiên phương án khác và xác nhận lựa chọn development không đổi.
2. `test_simulation_study_cli_records_independent_splits_and_conditions`: chạy CLI nhỏ, kiểm tra split, dải seed, thang nhiễu/tương quan, lựa chọn đã cố định và hash config.
3. `test_simulation_study_rejects_overlap_and_invalid_noise_without_output`: từ chối dải seed chồng lấn, nhiễu bằng 0/NaN và tương quan bằng 1, không tạo thư mục đầu ra.

[`tests.yml`](../.github/workflows/tests.yml) mặc định chạy bộ kiểm thử và các demo mô phỏng; benchmark CI chỉ dùng 3 seed mỗi tập, 30 frame/kịch bản, để kiểm tra luồng thực thi. Job build firmware chỉ chạy thủ công với `build_firmware=true`, không phải điều kiện của nghiên cứu offline và không nạp/đo trên bo. Kết quả cục bộ không tự chứng minh một lượt CI từ xa thành công. Hướng dẫn môi trường, đồ thị, characterization và tích hợp sau được giữ tại [MANUAL.md](MANUAL.md).

---

<a id="doi-chieu"></a>

## 8. Ánh xạ bốn yêu cầu và tài liệu tham khảo

| Yêu cầu | Luận điểm bảo vệ | Bằng chứng hiện có | Giới hạn phải công bố |
| :--- | :--- | :--- | :--- |
| 1. Chốt thuật toán | Hampel + MA3 phù hợp cấu hình xử lý mức quang gần dừng đã chọn | Lý do thống kê, mã nguồn, benchmark ba cấu hình và lệnh tái lập | Chưa tối ưu toàn cục hoặc xác nhận thứ hạng trên thiết bị thật |
| 2. Python sau firmware và mô phỏng | Dữ liệu chung schema đi qua cùng pipeline; truth tách khỏi quyết định | Logger, simulator 19 kịch bản, kiểm thử, kết quả 570 frame | Mô hình lỗi có quy tắc chưa đại diện mọi biến cố vật lý |
| 3. Lọc nhiễu bằng Python | Giảm nền cộng, mask ngoại lai, làm mượt đoạn hợp lệ; burst xử lý điều hòa riêng | Công thức, phân đoạn, đầu ra giữ raw/lọc, RMSE mô phỏng | Không tự sửa sai lệch cố định, mọi ảnh hưởng nhiệt hoặc alias từ file 2 Hz |
| 4. Đặt điều kiện | Cổng frame + QC cụm, có biên và lý do loại truy xuất được | Cấu hình, `core.py`, kiểm thử biên, các ví dụ quyết định | Ngưỡng còn `PROVISIONAL`; `ACCEPTED` không bảo đảm độ đúng tuyệt đối |

Nguồn nội bộ cần đọc cùng tài liệu:

- [SPECIFICATIONS.md](SPECIFICATIONS.md): đặc tả chi tiết và điều kiện các nhánh xử lý.
- [ARCHITECTURE.md](ARCHITECTURE.md): cấu trúc mã và hợp đồng dữ liệu.
- [MANUAL.md](MANUAL.md): thu nhận, chạy pipeline và characterization.
- [calibration_config.json](../calibration_config.json), [core.py](../nir_pipeline/core.py), [signals.py](../nir_pipeline/signals.py), [output_schema.py](../nir_pipeline/output_schema.py): căn cứ cho tham số, công thức và đầu ra hiện hành.
- [compare_filters.py](../scripts/compare_filters.py), [test_pipeline.py](../tests/test_pipeline.py), [test_mapping.py](../tests/test_mapping.py), [test_logger.py](../tests/test_logger.py): benchmark và kiểm thử. Số liệu benchmark ở tài liệu lưu trữ có thể dùng điều kiện khác; không trộn với lần chạy mục 2.4 khi chưa đối chiếu cấu hình và seed.

Nguồn lý thuyết và phần cứng:

- [IUPAC — Beer–Lambert law](https://goldbook.iupac.org/terms/view/B00626): quy ước absorbance thập phân và hệ số hấp thụ.
- [MathWorks — Hampel](https://www.mathworks.com/help/signal/ref/hampel.html): median, MAD và hệ số nhất quán Gaussian; mã dự án dùng mask thay cho thay giá trị.
- [TI — ADS1115 datasheet](https://www.ti.com/lit/ds/symlink/ads1115.pdf): PGA, tốc độ chuyển đổi, LSB và đặc tính ADC.
- [TI — OPT101 datasheet](https://www.ti.com/lit/ds/symlink/opt101.pdf): đáp ứng và điều kiện giới hạn tầng quang.
- [ICH — Q2(R2)](https://database.ich.org/sites/default/files/ICH_Q2%28R2%29_Guideline_2023_1130_ErrorCorrection_2025.pdf): phương pháp đánh giá giới hạn định lượng; tham khảo để tránh đồng nhất một cổng mV với LOQ nồng độ.

---

<a id="giai-thich-sua-doi"></a>

## 9. Giải thích các sửa đổi quan trọng

### 9.1. Từ “nghiệm tối ưu toán học” sang lựa chọn có phạm vi và tiêu chí

Bản cũ suy rộng kết quả của một số cấu hình mô phỏng thành tối ưu toàn cục và phủ định quá mạnh Kalman/IIR. Bản mới nêu rõ ba phương án, tham số, seed, RMSE, cùng tập hỗ trợ và các đánh đổi của MA3. Lập luận mới có thể tái lập và trả lời được “tốt hơn phương án nào, theo tiêu chí gì, trong điều kiện nào”.

### 9.2. Từ ngưỡng “đã đo” sang tình trạng xác lập có bằng chứng

Bản cũ gọi 0,5 mV là sàn nhiễu thực đo, 1900 mV là biên phi tuyến bắt buộc và 5 mV là mức định lượng. Các kết luận đó không được trạng thái cấu hình hoặc hồ sơ thực nghiệm trong tài liệu hỗ trợ. Bản mới phân biệt tham số thử nghiệm, giới hạn ADC, đáp ứng OPT101 và LOQ của phép phân tích; bổ sung cách xác lập ngưỡng. Điều này loại mâu thuẫn với `PROVISIONAL`/`UNVERIFIED` và chỉ rõ thí nghiệm còn thiếu.

### 9.3. Từ “lọc triệt để” sang cơ chế và điều kiện có hiệu lực

Bản cũ dễ khiến người đọc hiểu trừ nền, Hampel và MA3 giải quyết mọi nhiễu. Bản mới chỉ ra giả thiết đối xứng thời gian, lan truyền phương sai, ngoại lai chiếm đa số, sai lệch cố định và bù nhiệt đang tắt. Việc công bố giới hạn giúp giải thích đúng trường hợp thất bại và tránh nhầm độ ổn định với độ đúng.

### 9.4. Từ mô tả QC tổng quát sang công thức khớp triển khai

Bản mới sửa tập điểm tính `n_valid`, kiểm tra bão hòa ở cả ba pha, mẫu số Trend, tên cờ, quy tắc biên Hampel, các tiêu chí hỗ trợ lọc và tên tệp đầu ra. Đồng thời phân biệt $G$, $V$, $F$ và giữ dấu so sánh tại ngưỡng. Người phản biện có thể đối chiếu trực tiếp từng công thức với mã thay vì gặp hai cách định nghĩa khác nhau.

### 9.5. Từ danh sách kịch bản sang kết quả có thể kiểm tra và giới hạn phát hiện

Bản cũ chủ yếu liệt kê 19 kịch bản và suy rộng kiểm thử cách ly truth thành tính đúng trên phần cứng. Bản mới bổ sung biến đổi được chèn, số frame hợp lệ/được lọc, quyết định cụm, lệnh tái lập và hai trường hợp vẫn được chấp nhận dù có sai lệch. Bằng chứng vì thế có cả kết quả đạt và giới hạn, đồng thời tách đúng kiểm chứng phần mềm khỏi xác nhận vật lý.

### 9.6. Từ “khử alias” sang nhánh burst có phạm vi riêng

Bản cũ dễ đồng nhất tốc độ ADC 860 SPS với tốc độ quan sát và gợi ý khử được alias của frame 2 Hz. Bản mới dùng nhịp thực theo timestamp, điều kiện cho hài cao nhất 150 Hz, mô hình có xu thế và giới hạn telemetry của burst. Lập luận tránh suy ra thông tin mà chuỗi frame chậm không chứa.

### 9.7. Từ bảo đảm nồng độ sang bằng chứng tiền xử lý thực sự có

Bản cũ dùng việc lưu raw/lọc và QC trên tín hiệu chưa làm mượt như chứng minh không sai nồng độ. Bản mới chỉ khẳng định khả năng truy xuất và kết quả cường độ trong mô phỏng, đồng thời nêu cách kiểm chứng nồng độ nếu phạm vi được mở rộng. Các sửa đổi về logarithm, chế độ ADC, đồng hồ host, tên sidecar và đường dẫn nguồn cũng làm tài liệu nhất quán, dễ kiểm tra hơn.

---

<a id="source-mapping"></a>

## 10. Ánh xạ mã mới, bốn yêu cầu và bảy luận điểm

### 10.1. Bốn yêu cầu có phần triển khai, bằng chứng và giới hạn riêng

| Yêu cầu | Ánh xạ mã hiện hành | Bằng chứng đối chiếu | Phần chưa thể kết luận |
| :--- | :--- | :--- | :--- |
| 1. Nghiên cứu và chốt thuật toán phù hợp | `compare()` / `compare_study()` trong [compare_filters.py](../scripts/compare_filters.py); `filter_segments()` trong [signals.py](../nir_pipeline/signals.py) | Mục 2.3–2.5; test cùng hỗ trợ, giảm nhiễu dừng và không chọn lại từ validation | Chỉ ba cấu hình, hai điều kiện; chưa quét cửa sổ, ngưỡng, nhiễu theo thời gian hoặc thuật toán khác |
| 2. Python mô phỏng/xử lý tín hiệu theo hợp đồng sau firmware | `simulate()` trong [simulation.py](../nir_pipeline/simulation.py), [generate_fake_data.py](../generate_fake_data.py); `run()` trong [runner.py](../nir_pipeline/runner.py), `process_records()` trong [core.py](../nir_pipeline/core.py) | Mục 3, 7.1, 7.3; `test_simulation_repeatable_and_truth_never_consumed`, `test_labels_do_not_influence_output`, demo 570 frame | Dữ liệu đang mô phỏng đầu ra thu nhận; chưa phải mẫu đo từ bo/cảm biến, chưa chứng minh đại diện mọi biến cố thật |
| 3. Python lọc nhiễu | `physical_gate()` trừ nền, `hampel_mask()`, `filter_segments()`, `harmonic_filter()` trong [mains.py](../nir_pipeline/mains.py) | Mục 4; test bảo toàn raw, đoạn liên tục/cửa sổ đủ, khử hài và giữ DC/xu thế; RMSE mục 2.5 | Không loại được mọi sai lệch nhân/cố định hoặc alias của frame 2 Hz; bù nhiệt mặc định tắt |
| 4. Đặt điều kiện loại/chấp nhận | `physical_gate()`, `detect_group()`, `summarize_group()`; [calibration_config.json](../calibration_config.json), [qc_registry.json](../schemas/qc_registry.json) | Mục 5; test biên yếu/bão hòa, tỷ lệ loại, hỗ trợ lọc, CV chưa làm mượt và đối chứng quang | Ngưỡng thử nghiệm chưa được xác lập thực nghiệm; đạt QC không đồng nghĩa không có sai lệch |

### 10.2. Bảy luận điểm được duy trì khi đồng bộ mã

| Luận điểm | Nội dung đầy đủ được giữ tại | Hàm, cấu hình hoặc kiểm thử dùng kiểm tra |
| :--- | :--- | :--- |
| 1. Chọn theo tiêu chí và bằng chứng có phạm vi | Mục 2, 7.3, 9.1 | `compare()` chọn RMSE `stable`, `compare_study()` cố định trước validation; `test_compare_common_support_and_reduces_stationary_noise`, `test_validation_cannot_reselect_development_candidate` |
| 2. Phân biệt ngưỡng thử nghiệm và ngưỡng đã xác nhận | Mục 5.2, câu 4, 9.2 | `status=PROVISIONAL`, `hardware.verified=false`, `noise_floor_mv`, `weak_min_mv`, `saturation_mv`; `test_trial_models_cannot_be_used_as_real_calibration` trong [test_mapping.py](../tests/test_mapping.py) kiểm tra thêm giới hạn profile |
| 3. Giải thích cơ chế và giới hạn từng bước | Mục 2.2–2.3, 4, 5.5, 9.3 | `hampel_mask()` một lượt, `filter_segments()` không xuất biên; `temperature.compensation_enabled=false`; `test_motion_and_drift_cannot_be_rescued_by_smoothing`, `test_constant_attenuation_needs_clean_reference` |
| 4. Công thức và QC khớp mã | Mục 3.5, 4.2–4.3, 5.1–5.6, 9.4 | `physical_gate()` kiểm tra ba pha; `summarize_group()` định nghĩa G/V/F và Trend; `test_saturation_at_cutoff_in_any_raw_phase`, `test_sd_and_cv_use_unsmoothed_values`; [output_schema.py](../nir_pipeline/output_schema.py) |
| 5. Kịch bản thành bằng chứng có thể kiểm tra | Mục 3.2–3.4, 3.6, 7, 9.5 | `SCENARIOS`, truth tách biệt; `test_each_scripted_fault_is_rejected_at_the_right_scope`, `test_new_bubble_and_dirty_simulations`; `metrics.csv` giữ cả hỗ trợ, nhãn và quyết định |
| 6. Nhánh điện lưới đúng phạm vi | Mục 4.5, câu 7, 9.6 | [main.cpp](../firmware/src/main.cpp), [burst_protocol.h](../firmware/include/burst_protocol.h), `harmonic_filter()`; `test_frame_csv_cannot_claim_mains_removal`, `test_low_rate_nyquist_and_short_bursts_are_rejected`, `test_removes_three_harmonics_preserves_dc_and_linear_trend` |
| 7. Lập luận học thuật và phản biện nhất quán | Mục 1.2–1.3, 3.1, 6, 9.7 | Mã không tính nồng độ; [schema.py](../nir_pipeline/schema.py) giữ clock thiết bị/host riêng, `filter_segments()` chỉ xuất cửa sổ đầy đủ; `test_ack_stop_and_preserved_device_time` trong [test_logger.py](../tests/test_logger.py) |

Các ánh xạ này chứng minh nội dung giải trình có căn cứ triển khai và kiểm thử tương ứng. Chúng không thay cho các nghiên cứu còn thiếu đã liệt kê: chỉ chốt kết luận trong phạm vi mô phỏng đã thực hiện, tiếp tục khảo sát thuật toán/ngưỡng có kế hoạch, rồi mới xác nhận lại trên phần cứng thực tế.
