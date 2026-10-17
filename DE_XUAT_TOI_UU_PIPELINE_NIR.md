# ĐỀ XUẤT THỐNG NHẤT VỀ THIẾT KẾ, TRIỂN KHAI VÀ KIỂM CHỨNG PIPELINE XỬ LÝ TÍN HIỆU NIR

> **Tài liệu yêu cầu lịch sử trước triển khai v2.** Giữ nội dung đề xuất để truy xuất lý do thiết kế và các thử nghiệm E0–E4 còn phải làm; đây không phải đặc tả source hiện hành. Các tên tài liệu cũ trong mục 1.1 là nguồn được tham khảo ở thời điểm lập đề xuất, không phải dependency cần khôi phục. Schema 32/34 cột, lựa chọn nội suy, tên cờ, sản phẩm báo cáo và kế hoạch snapshot/golden v1 bên dưới là phương án lúc đề xuất; không coi tất cả đã được triển khai. Xem [thiết kế hiện hành](docs/THIET_KE_VA_TRIEN_KHAI.md), [hợp đồng firmware](docs/FIRMWARE_CONTRACT.md), [SAP-A](docs/SAP-A.md) và [phân tích thay đổi source](SOURCE_CODE_CHANGE_ANALYSIS.md). Source v1 được tra cứu bằng Git; không cần tạo lại bản sao source cũ.

**Dự án:** NIR–glucose *in-vitro*, LED 850 / 940 / ≈1050 nm, OPT101 + ADS1115 + ESP32-S3  
**Phiên bản tài liệu:** Proposal v1.0 — 17/10/2026  
**Trạng thái:** **Đề xuất kỹ thuật; chưa phải thuật toán đã hiệu chuẩn/kiểm chứng**  
**Phạm vi:** Giai đoạn 1 — thu nhận và xây dựng tập dữ liệu quang học đáng tin cậy, chưa đo trên người, chưa khẳng định khả năng ước lượng glucose thực nghiệm hay độ chính xác chẩn đoán.

## 1. Phạm vi bằng chứng và quyết định thiết kế

### 1.1. Tài liệu nền được đối chiếu

- `THIET_KE_VA_TRIEN_KHAI.md`: mục 1–11 mô tả *theo tài liệu* hành vi code trước đây; mục 12 là **thiết kế tương lai**. Mục 2–3 nêu phần cứng, giao thức và schema 24 cột; mục 4–7 nêu hành vi pipeline cũ; mục 9–10 nêu khoảng trống và chuyển sang dữ liệu thật.
- `Ke_hoach_trien_khai_thuat_toan_NIR.md`: kế hoạch 8 nhiệm vụ, schema v2, Hampel/QC, phát hiện ba kênh, V2–V4, SAP-A, benchmark và nghiệm thu.
- `Markdown đã dán (1)(2).md`: bản ghi yêu cầu tạo tài liệu, nội dung lập kế hoạch phần lớn trùng với tệp kế hoạch trên; không xem đây là kiểm chứng thực nghiệm độc lập.

**Giới hạn đánh giá:** Chỉ có các tài liệu này được cung cấp cho lần rà soát; chưa kiểm chứng trực tiếp firmware, `signal_processing.py`, `serial_logger.py`, `calibration_config.json`, `Proposal.pdf`, dữ liệu raw hoặc kết quả chạy thực trên phần cứng. Các nhận định về code hiện tại là đối chiếu theo mô tả trong tài liệu, không phải kết quả chạy code mới.

### 1.2. Quyết định kỹ thuật khuyến nghị

1. **Hướng xử lý chính P0:** kiểm tra đầu vào → Physical GATE và trừ dark → phát hiện xung nhiễu theo kênh và ba kênh → kiểm tra ổn định nhóm → **trung bình số học các frame gốc còn hợp lệ** → tính độ hấp thụ từ cường độ trung bình và mẫu nước cất tham chiếu.
2. **P1/P2 là đối chứng**, không mặc định thay P0: P1 = MA sau mặt nạ lỗi chung; P2 = SG sau mặt nạ lỗi chung. Chỉ chọn làm nhánh chính nếu thử nghiệm độc lập chứng minh lợi ích đúng mục tiêu và không gia tăng độ chệch, loại nhầm hoặc mất dữ liệu.
3. **Một kênh không hợp lệ → loại nguyên frame** cho phân tích dùng vector đồng bộ ba bước sóng; lưu danh sách nguyên nhân theo kênh và lý do cấp frame. Không dùng điểm nội suy/làm mượt thay thế làm phép đo hợp lệ.
4. **Nhóm không ổn định phải được đánh dấu đo lại**, không làm đẹp bằng lọc. Trạng thái `REMEASURE` giữ được dữ liệu thô và lịch sử quyết định, nhưng không đưa nhóm vào tập kết quả được chấp nhận.
5. **Không dùng `concentration` để đặt ngưỡng QC, tìm mẫu nước cất hay chọn filter.** Đây chỉ là nhãn tham chiếu để EDA/phân tích sau QC.
6. **Tách logic được chốt ngay và tham số chờ khóa.** Ngưỡng mV, cửa sổ, tỷ lệ loại, số frame tối thiểu và tiêu chí SAP phải có nguồn căn cứ từ pilot/hiệu chuẩn/validation; các số đề nghị là giả thuyết, không phải chuẩn bắt buộc.

## 2. Các sửa chữa bắt buộc trước khi đưa kế hoạch 8 bước vào triển khai

| Vấn đề tài liệu hiện có | Đề xuất sửa | Lý do |
|---|---|---|
| Yêu cầu schema v2 vẫn phải tạo chính xác **90 raw → 80 clean → 10 rejected** | Chỉ giữ số này làm **golden test của pipeline cũ** trên input và config cũ. Tạo golden test mới riêng cho v2. | QC và logic loại thay đổi thì số dòng sạch được phép thay đổi. Không thể đặt số cũ làm tiêu chí đúng đắn của thuật toán mới. |
| Nói thêm 8 cột ở cuối nhưng parser cũ `split(',')` và chấp nhận số cột `>=24` | Dùng validator **đúng schema version**, số cột chính xác theo version, header và dữ liệu khớp, dữ liệu kiểu/đơn vị hợp lệ. Không dựa vào parser cũ để tuyên bố tương thích. | Dễ lệch header, dịch cột hoặc chấp nhận bản ghi lỗi. |
| `dev_ts_ms` từ khi boot và `run_order` nhưng không có định danh lần boot | Thêm `boot_id` (hoặc tương đương), và thời gian host ISO 8601 có offset/UTC; khóa sắp xếp gồm `session_id`, `boot_id`, `run_order`. | `dev_ts_ms` có thể quay về 0 sau reset hoặc tràn nếu dùng bộ đếm hẹp. |
| `sample_type` được xem như trường firmware biết mặc định | Gán qua kế hoạch đo/điều khiển có ACK, gắn vào manifest phiên và frame, kiểm tra tính nhất quán; **không suy từ concentration**. | MCU không thể tự biết cuvette là nước cất chỉ từ tín hiệu. |
| `TEMP_DRIFT` vừa là loại cứng cấp frame vừa là trôi theo nhóm | Tách `TEMP_OUT_OF_RANGE`/`TEMP_STALE` (frame) khỏi `TEMP_TREND` (nhóm). | Trôi theo thời gian không phải thuộc tính xác định từ một frame đơn lẻ. |
| `INSUFFICIENT_CONTEXT` nằm ở cờ cấp nhóm trong khi Hampel thiếu ngữ cảnh ở biên **theo frame** | Có `frame_context_status`; dùng `LOW_DETECTION_COVERAGE` hoặc `REMEASURE` ở nhóm nếu tỷ lệ frame không đủ bằng chứng vượt giới hạn. | Tránh lẫn mức phát hiện với mức quyết định. |
| Dùng cùng hệ số để kiểm tra MAD toàn nhóm ở biên, tự coi là spike | Đặt cờ `GLOBAL_OUTLIER_CANDIDATE`; chỉ tự loại khi chính sách đã được kiểm chứng trên nhóm tĩnh, ổn định. Nhóm có trend/chuyển mức chuyển QC nhóm/đo lại. | Trung vị toàn nhóm có thể gắn nhầm tín hiệu trôi/chuyển mức thành xung nhiễu. |
| `COMMON_MODE` và `RATIO_ANOMALY` đều mặc định loại frame | Trước tiên tách **phát hiện** khỏi **hành động**; ứng viên common-mode/ratio chỉ được loại tự động khi đạt tiêu chí validation và mức báo nhầm đã khóa. | Thay đổi theo bước sóng có thể mang thông tin vật lý; tỷ số không phát hiện được hệ số nhân chung tuyệt đối. |
| SAP so sánh sai lệch **tương đối** với `σ_refill` **mV** | So sánh đại lượng **cùng đơn vị**: `|I_hat-I_true| [mV]` với `σ_refill [mV]`; hoặc `|I_hat-I_true|/I_true` với `σ_refill/I_true`. A dùng AU với `σ_refill,A` AU. | Tránh bất đẳng thức sai thứ nguyên. |
| Công thức SD/√n xem là sai số đầy đủ; I0 nội suy từ hai bracket | Ghi riêng `u_repeat` (ngẫu nhiên trong nhóm), `u_ref` (mẫu trắng), `u_refill`/`u_session`; kiểm tra tương quan và độ không đảm bảo do nội suy. | SE đơn giản chỉ đúng theo giả định độc lập và không phản ánh sai số chuẩn bị/lắp cuvette. |
| Mô hình `σ(I)² = σ0²+(ρI)²` nhưng floor dùng `max(σ0,ρI)` | Ước lượng độ lệch chuẩn nhiễu theo `sqrt(σ0²+(ρI)²)` nếu mô hình phù hợp; đặt **floor** chặn tối thiểu theo noise profile/độ phân giải, không đồng nhất floor với mô hình tổng phương sai. | Hai biểu thức khác nhau; cần phân biệt mô hình nhiễu với chặn số học. |
| P1/P2 dùng dữ liệu sạch sau loại nhưng có thể nén khoảng trống thành chuỗi đều | Chỉ lọc trên những đoạn gốc liên tiếp, đủ điểm, cadence được xác minh; so sánh cùng dữ liệu và cách xử lý biên, báo riêng phần không lọc được. | Không tạo ra khoảng thời gian quan sát giả. |
| Chưa phân biệt phiên bản PGA thực tế | Xác nhận firmware ADC và metadata per-run. Với ADS1115, PGA ±2.048 V → LSB 62.5 µV; ±4.096 V → 125 µV. | JSON ghi 4096 mV khác PGA ±2.048 V trong đề cương; ADC chưa được xác minh bằng code firmware thực. |

## 3. Hợp đồng dữ liệu đề xuất: Schema v2

### 3.1. Quy tắc tương thích

- **Giữ 24 trường raw v1 đúng thứ tự** để dễ đối chiếu; v2 thêm trường có kiểm soát, không cho trình đọc v1 im lặng nhận dữ liệu v2.
- **Các trường v2 bắt buộc thêm vào cuối:** `schema_version`, `config_version`, `fw_version`, `sample_type`, `cuvette_id`, `run_order`, `pga_mv`, `dev_ts_ms`.
- **Bổ sung được khuyến nghị để truy xuất chính xác:** `boot_id`, `host_received_at_utc`. Tổng đề xuất: **34 cột** nếu tất cả đều ở raw CSV, hoặc 32 cột + 2 trường trong sidecar/metadata có liên kết không mơ hồ tới từng frame. Không ghi nhận 34 cột như tình trạng code hiện tại.
- `sample_type ∈ {AIR, WATER_BRACKET, STANDARD}`; nếu có blank khác, phải mở enum có version. `AIR` không được trộn vào `WATER_BRACKET`.
- `run_order` tăng nghiêm ngặt trong một `session_id` + `boot_id` (khởi động lại thì ghi boot mới); có thể thêm `run_id` nếu một phiên gồm nhiều loạt đo độc lập.
- `dev_ts_ms` là thời gian đơn điệu tính từ boot; dùng số nguyên ít nhất 64-bit ở giao thức và kiểm tra tăng/độ lệch so với `run_order`; `host_received_at_utc` chỉ để đối chiếu, không thế chỗ thời điểm ADC.
- `timestamp` v1 đang độ phân giải 1 giây theo máy tính, có thể giữ như trường tương thích lịch sử nhưng **không** dùng làm thời gian khoa học chính cho v2. Nếu tái định nghĩa trường này thì phải cập nhật version và bộ chuyển đổi rõ ràng.
- Mỗi mẫu vật lý có một `sample_id` không tái sử dụng; `cuvette_id` nhận diện vật chứa có thể được rửa/tái sử dụng. `sample_id` không được đồng nhất với `cuvette_id`.
- Khai báo `pga_mv` theo nghĩa **biên độ một phía** của FSR (2048 hoặc 4096 mV) và ghi đúng cách quy đổi từ raw ADC; metadata thực tế của LED current, ADS rate, TSL2591 gain/integration và nhiệt độ phải lưu trong manifest từng phiên.
- Logger lưu dữ liệu raw **nguyên gốc**, kiểm tra schema và lưu sự kiện parser lỗi vào `invalid_records`, không lặng lẽ sửa dữ liệu raw. Chỉ bản đã parse hợp lệ mới vào pipeline.

### 3.2. Hợp đồng cờ / trạng thái

Lưu riêng: `frame_reject_reasons[]`, `channel_flags[850|940|1050][]`, `frame_warning_flags[]`, `frame_context_status`, `group_qc_flags[]`, `group_decision`; danh mục cờ có version và định nghĩa logic/đơn vị/nguồn hiệu chuẩn.

| Lớp | Cờ khuyến nghị | Hành động trước kiểm chứng / sau kiểm chứng |
|---|---|---|
| Record | `INVALID_RECORD`, `DUPLICATE_ORDER`, `CLOCK_INVALID` | Không xử lý bản ghi lỗi; giữ bằng chứng trong log |
| Hardware/frame | `SENSOR_FAULT`, `STALE_DATA`, `SATURATION`, `WEAK_SIGNAL`, `DARK_DRIFT`, `DARK_EXCESS`, `AMBIENT_EXCESS`, `TEMP_OUT_OF_RANGE` | Loại nguyên frame khi bất kỳ kênh/điều kiện bắt buộc không đạt, theo ngưỡng đã hiệu chuẩn |
| Detector/frame | `SPIKE_CH`, `COMMON_MODE_CANDIDATE`, `RATIO_ANOMALY_CANDIDATE` | Spike đã được xác nhận → loại; hai cờ ứng viên chỉ cảnh báo cho đến khi có validation cho chính sách loại |
| Context | `INSUFFICIENT_CONTEXT`, `GLOBAL_OUTLIER_CANDIDATE` | Gắn cờ đúng frame; không tự xem là lỗi cứng |
| Group | `TREND`, `TEMP_TREND`, `UNSTABLE_GROUP`, `LOW_N_VALID`, `HIGH_REJECT_RATE`, `LOW_DETECTION_COVERAGE`, `REMEASURE` | Nhóm không đủ tiêu chuẩn không vào phân tích được chấp nhận |
| Calculation | `A_INVALID`, `REFERENCE_MISSING`, `REFERENCE_UNSTABLE` | Không tính hoặc không công nhận A; báo cần đo lại tham chiếu |
| Display-only | `SPIKE_REPLACED_FOR_PLOT` | Không được tính vào `n_valid`, SD/CV, mean hoặc thống kê độc lập |

Không dùng cùng một cờ cho hai hiện tượng khác nhau; `DARK_DRIFT` là chênh dark pre–post, `DARK_EXCESS` là dark cao so với nền kín, `AMBIENT_EXCESS` là chỉ báo ánh sáng môi trường. Ngưỡng cho TSL2591 không thay thế phép kiểm `DARK_EXCESS` trên OPT101.

## 4. Thuật toán tham chiếu đề xuất

### 4.1. Đơn vị quan sát và sàng lọc

- Mỗi **frame** gồm ba cường độ quang hợp lệ đồng bộ, dark pre/post tương ứng, nhiệt độ và môi trường; mỗi **group** là một `sample_id` vật lý trong một loạt đo liên tục không tháo/lắp cuvette.
- Kiểm tra v2, trạng thái, NaN/Inf, thứ tự, phân đoạn reset, metadata PGA trước tiên. Đối với mỗi kênh: so bão hòa trên `S_on`, sau đó tính dark và cường độ:

\[
D_{\lambda,i} = \tfrac{D_{pre,\lambda,i}+D_{post,\lambda,i}}{2},\quad
I_{\lambda,i}=S_{on,\lambda,i}-D_{\lambda,i}.
\]

- So các giới hạn yếu, dark drift/excess, nền sáng và nhiệt trên **giá trị đo gốc**, không sau SG/MA. Khung đo đã bão hòa/không hợp lệ không thể được «cứu» bằng làm mượt.

### 4.2. Phát hiện spike theo kênh

Với cửa sổ lẻ `w`, bán kính `h=(w−1)/2`, chỉ áp Hampel đầy đủ khi `h ≤ i < N−h` trong đoạn liên tục **sau khi đã tách nhóm, kiểm tra thứ tự và mặt nạ lỗi cứng**:

\[
m_{\lambda,i}=\mathrm{median}(I_{\lambda,j}:j\in W_i),\qquad
s_{\lambda,i}=\max(1.4826\,\mathrm{MAD}(W_i),\sigma_{floor,\lambda}(I_{\lambda,i})).
\]
\[
\mathrm{SPIKE}_{\lambda,i}\quad\text{khi}\quad |I_{\lambda,i}-m_{\lambda,i}|>k_H s_{\lambda,i}.
\]

- Chỉ một lượt; không giả lập dữ liệu bằng padding và không lặp đến khi hết ngoại lai.
- Biên thiếu ngữ cảnh → `INSUFFICIENT_CONTEXT`, được **đánh giá bổ sung** bằng MAD toàn nhóm và ghi ứng viên; không tự động coi đó là spike nếu nhóm có drift/chuyển mức.
- `N=20–30` là ưu tiên **thu thập pilot**, không phải quy định tối thiểu đã được kiểm chứng. Khi `N=10, w=5`, chỉ 6/10 vị trí có cửa sổ đối xứng đầy đủ; cờ thiếu ngữ cảnh không đồng nghĩa loại 4 frame.

### 4.3. Phát hiện lỗi ba kênh

Chỉ tính log khi mọi `I>0` và frame đạt GATE. Với frame k:

\[
 c_k=\frac{1}{3}\sum_{\lambda}\left[\ln I_{\lambda k}-\operatorname{median}_{j}(\ln I_{\lambda j})\right],
\]
\[
 r_{1,k}=\ln\left(\frac{I_{850,k}}{I_{940,k}}\right),\qquad
 r_{2,k}=\ln\left(\frac{I_{1050,k}}{I_{940,k}}\right).
\]

- `c_k` giúp nhận ra **thay đổi nhân chung cục bộ so với nhóm**; tỷ số `r1/r2` giúp nhận ra khác biệt giữa kênh. Cả hai phải dùng giới hạn chuẩn hóa đã hiệu chuẩn, có xét tương quan giữa các kênh.
- Nếu tất cả frame dịch cùng hệ số từ đầu, `c_k` theo median nhóm có thể không phát hiện. Cần thử tham chiếu lịch sử **cùng cấu hình quang và sample_type phù hợp**, hoặc dùng QC mức nhóm; không mặc định so tỷ số `STANDARD` với `WATER_BRACKET` để loại vì mẫu glucose có thể thay đổi tỷ số thật.
- Nhiễu cộng (ánh sáng nền) cần ưu tiên dark pre/post, baseline kín và cảm biến TSL2591; tỷ số không đủ phân biệt nguyên nhân và phép trừ dark lý tưởng đã khử được phần nền cộng ổn định đúng thời điểm.
- **Chính sách v1:** `COMMON_MODE_CANDIDATE`/`RATIO_ANOMALY_CANDIDATE` là detector shadow-mode cho đến khi đo recall/FPR trên lỗi thực có nhãn. Khi xác nhận hiệu năng thì mới cân nhắc promote lên reject, có version và SAP.

### 4.4. QC mức nhóm và `n_valid`

Với `n_raw` là số frame thu trong nhóm, `n_valid` là số frame gốc đạt toàn bộ điều kiện reject đã được **khóa**:

\[
r_{reject} = \frac{n_{raw}-n_{valid}}{n_{raw}}.
\]

`REMEASURE` nếu `n_valid < n_min`, hoặc `r_reject > r_max`, hoặc nhóm không ổn định theo trend/temperature/điều kiện khác đã được khóa. `n_min`, `r_max` và tỷ lệ bao phủ kiểm tra spike phải chọn trên validation trước final test. Ở `n_valid=n_min` hoặc `r_reject=r_max`, giữ/loại đúng theo dấu so sánh đã công bố, không diễn giải tùy tình huống.

- SD, CV, median, MAD, mean của frame **gốc hợp lệ**; chỉ báo SD/CV trước khi làm mượt.
- Theil–Sen theo `dev_ts_ms` cùng `boot_id` trên đoạn có thời gian hợp lệ; `run_order` chỉ có thể dùng thay thời gian khi cadence đều đã được chứng minh. dT/dt có đơn vị °C/s.
- Không tự trừ trend để đổi trạng thái nhóm từ không ổn định thành hợp lệ.

### 4.5. Tính cường độ đại diện, tham chiếu và A

Với nhóm đạt QC:

\[
\overline I_\lambda=\frac{1}{n_{valid}}\sum_{i\in\mathrm{valid}} I_{\lambda,i}.
\]

- `I0_λ` được ước lượng từ các nhóm `sample_type=WATER_BRACKET` hợp lệ đo gần cùng mẫu, với **cùng cấu hình LED/PGA/đường quang**. Không dùng `concentration=0` để tìm tham chiếu.
- Ưu tiên thiết kế lấy bracket **trước–sau**. Chỉ nội suy giữa hai bracket khi đồng hồ/metadata hợp lệ, mức trôi trong ngưỡng thử nghiệm đã khóa và không có bằng chứng trôi đột ngột. Nếu thiếu hoặc mất ổn định, gắn `REFERENCE_MISSING`/`REFERENCE_UNSTABLE`.
- Mẫu tham chiếu dùng cùng công thức đại diện `mean(I_valid)`, không phối hợp mean sau lọc với I0 gốc.

\[
 A_\lambda=-\log_{10}\left(\frac{\overline I_\lambda}{I_{0,\lambda}}\right).
\]

Nếu `mean I ≤ 0`, `I0 ≤ 0` hoặc không có bracket hợp lệ: **không clip im lặng**, không tính A và ghi cờ. Giá trị A âm vẫn có thể tồn tại về mặt toán học nếu `mean I > I0`; ghi cờ/đánh giá nguyên nhân nếu vượt miền vật lý chấp nhận, không tự ép A=0.

**Độ không đảm bảo:** nếu sai số nhỏ và hai ước lượng độc lập:

\[
 u(A_\lambda)\approx\frac{1}{\ln 10}\sqrt{\left(\frac{u(\overline I_\lambda)}{\overline I_\lambda}\right)^2+\left(\frac{u(I_{0,\lambda})}{I_{0,\lambda}}\right)^2}.
\]

Nếu đo trắng chia sẻ nhiều mẫu, nội suy từ hai thời điểm, hoặc nhiễu liên quan giữa kênh/phiên, cần đưa thành phần hiệp phương sai và độ không đảm bảo mô hình tham chiếu vào đánh giá. `SD/√n` chỉ là ước lượng trong nhóm khi các frame gần độc lập; không đại diện cho sai số refill, cuvette, pha dung dịch hay giữa phiên. Phải báo riêng độ lặp trong frame, giữa lần đổ lại, giữa mẻ và giữa phiên.

## 5. Quy trình hiệu chuẩn thực tế trước mô phỏng chính thức

**Điều kiện chặn:** firmware/quy trình đo được kiểm tra trước: LED bật tuần tự, dark pre/ON/post bao quanh từng LED, ADC quy đổi sang mV đúng PGA, cấu hình gain/data rate thực, cảm biến TMP117/TSL2591 trả trạng thái/tuổi dữ liệu đáng tin, `STOP` có hiệu lực và schema v2 ra đúng định dạng.

| Thử nghiệm | Dữ liệu cần thu | Kết quả tối thiểu |
|---|---|---|
| E0 — Điện/ADC/ánh sáng kín | Dark theo kênh, ADC raw và mV, PGA, lặp nhiều frame, hộp kín/hở kiểm soát | Dark offset, biến thiên pre/post, mức bão hòa, giới hạn tín hiệu thấp |
| E1 — Nước cất ổn định | Pilot `N=10/20/30`, tối thiểu đề xuất **5 lần tháo/lắp hoặc đổ lại độc lập** (số tối thiểu cần rà lại bằng pilot), các phiên có nhiệt độ/cấu hình ghi đầy đủ | `σ_frame`, `σ_refill`, phân bố spike, auto-correlation và hiệu ứng N |
| E2 — Mức tín hiệu | Ít nhất 3 mức tín hiệu bằng điều kiện quang có ghi nhận (có thể thay đổi dòng LED nhưng phải tách cấu hình) | `σ(I)` cho từng λ và vùng hiệu lực mô hình |
| E3 — Trôi | Trước/sau warm-up, một chuỗi đủ dài, bracket xen kẽ và nhiệt độ | Trôi theo thời gian, mức biến thiên I0, quy tắc bracket |
| E4 — Gây lỗi pilot | Rung cuvette, lệch vị trí, mở nắp, bọt khí, LED yếu, sát ngưỡng ADC, nhiệt biến thiên; lưu nhãn ngoài tín hiệu | Phân bố lỗi nhân/cộng, miền lỗi detector có khả năng phát hiện, mức chồng lấp với tín hiệu ổn định |

`noise_profile.json` phải gồm: `hardware_rev`, mã firmware/config, `pga_mv`, ADC data-rate, LED current, TSL2591 gain/integration, nhiệt độ, điều kiện hộp/cuvette, số phiên/mẻ/refill, phương pháp ước lượng, số lượng và độ không đảm bảo của các thông số. Không dùng `offset danh định 7.5 mV` làm độ lệch chuẩn nhiễu. Không coi một cặp `dark_pre/post` là đủ để ước lượng phân bố nhiễu.

**Lưu ý ADC:** theo datasheet ADS1115, PGA ±2.048 V cho 62.5 µV/LSB; ±4.096 V cho 125 µV/LSB. Hai con số không thể dùng thay nhau trong mô phỏng mà không biết cấu hình thực. Ngưỡng `S_on > 1900 mV` trong tài liệu trước đây chỉ là cấu hình thử nghiệm, không phải chân lý về bão hòa của mọi biến thể quang/ADC.

## 6. Hiệu chuẩn tham số và SAP trước benchmark

### 6.1. Tham số phải khóa bằng dữ liệu

- `w` (Hampel), `k_H`, noise scale/floor theo từng kênh; mô hình `σ(I)` và mức sàn lượng tử hóa thực tế.
- `I_min_λ`, ngưỡng dark drift/excess, ambient, nhiệt độ, GATE LED-ON và điều kiện lỗi ba kênh.
- `n_min`, `r_max`, ngưỡng độ bao phủ spike, TREND, biến thiên I0 được phép nội suy.
- `k_c`, `k_r`, `n_min_detect` cho detector ba kênh; chính sách candidate → reject chỉ thay đổi khi có dữ liệu validation.
- Số lần đo N chính thức (10/20/30 hoặc chế độ thích ứng có điểm dừng tiền đăng ký), được chốt theo ngân sách thời gian/độ ổn định/độ lặp.

Nếu mô hình `σ²(I)=σ0²+(ρI)²` được dữ liệu xác nhận, dùng `σ_model(I)=sqrt(σ0²+(ρI)²)` khi ước lượng mức nhiễu. Noise floor trong Hampel là **rào tối thiểu thực nghiệm/độ phân giải** để tránh scale xấp xỉ 0; định nghĩa riêng và không tráo với `σ_model`. Nếu phần dư cho thấy phụ thuộc khác, không ép mô hình hai tham số này.

### 6.2. Statistical Analysis Plan — SAP-A

Lập tài liệu có version và commit hash **trước khi mở test độc lập**. SAP xác định, cho từng loại lỗi và từng mức tín hiệu:

1. **False rejection rate** trên frame sạch có nhãn thật; cả frame và từng kênh.
2. **Recall/precision** theo lỗi một kênh, nhân chung, nền sáng, bão hòa, thiếu/nhầm frame; báo riêng ca detector không thể phát hiện về nguyên lý.
3. **Sai lệch cường độ cùng đơn vị** `|Ī−I_true| [mV]` hoặc đại lượng tương đối được chuẩn hóa rõ; bias/RMSE/CI qua mẫu độc lập.
4. **Sai lệch A** `|Â−A_true| [AU]`, bao gồm độ không đảm bảo của I0; không ép có A_truth chính xác cho dữ liệu thật khi chưa có phép tham chiếu độc lập.
5. **Tỷ lệ đo lại**, `n_valid`, số mẫu/phiên độc lập; độ rộng CI và ngưỡng chấp nhận được định trước theo mục tiêu thực nghiệm.

Các mức đang nêu trong bản dự thảo (ví dụ false reject ≤5%, spike recall ≥95%, sai lệch ≤1/3 σ_refill) là **số ứng viên để thảo luận**, không phải mục tiêu đã được chứng minh. Quy tắc `≤1/3 σ_refill` chỉ có nghĩa khi so **mV với mV** hoặc AU với AU sau quy đổi có căn cứ; cần chứng minh tính hợp lý trước khi khóa. SAP phải nêu hành động nếu một chỉ tiêu thất bại, không tùy ý đổi tiêu chí sau xem test.

## 7. Benchmark công bằng và kiểm chứng cuối

### 7.1. Ba nhánh sử dụng cùng đầu vào hợp lệ

| Nhánh | Định nghĩa | Câu hỏi cần trả lời |
|---|---|---|
| **P0 — chính** | GATE + mặt nạ lỗi đã khóa + **mean raw hợp lệ**, không MA/SG | Tín hiệu ổn định cuvette tĩnh có cần thêm lọc thời gian không? |
| **P1** | Cùng GATE/mask + MA trên đoạn gốc liên tục, cadence phù hợp | Có giảm sai số ước lượng đại diện mà không đổi mean không? |
| **P2** | Cùng GATE/mask + SG trên đoạn gốc liên tục, cửa sổ lẻ đủ điểm, bậc nhỏ hơn cửa sổ | Có cải thiện thực sự ngoài độ mượt đồ thị không? |

Tukey, modified Z-score (3.5 là mốc gợi ý phát hiện **ngoại lai tiềm năng**, không phải chuẩn loại tự động) và median toàn nhóm làm **đối chứng**, không tự động xếp chồng sau Hampel. So sánh trên **cùng lần sinh nhiễu, cùng tập dữ liệu, cùng số quan sát hiệu dụng**; ghi số đoạn mà P1/P2 không đủ điều kiện chạy; không nội suy frame mất rồi giả làm dữ liệu quan sát thực. SG của SciPy ở chế độ `interp` vẫn nội suy đa thức vùng biên của **đoạn có thật**, khác với tạo frame giả giữa khoảng đứt đoạn.

### 7.2. Mô phỏng có kiểm soát

- Tạo `I_true` ổn định và các điều kiện thực nghiệm biến thiên, không chỉ một đường Beer–Lambert giả định.
- Chèn noise Gaussian/không Gaussian, heteroscedasticity, tương quan ba kênh, spike một/nhiều kênh, bước nhảy, trôi chậm, rò sáng ổn định/thay đổi, nhiệt, lượng tử hóa, saturation, drop/duplicate frames; nhãn lỗi lưu độc lập.
- Chạy grid/độ nhạy theo N ∈ {10,20,30}, seed độc lập, noise ± dải bất định đo từ E0–E4, tần suất lỗi, mức trôi và tương quan kênh; lưu khoảng tin cậy và điều kiện mô hình.
- Tách dữ liệu/pilot **calibration → validation → held-out test** theo phiên/mẻ/mẫu vật lý và kịch bản sinh nhiễu; không dùng cùng seed/bộ noise để chọn tham số rồi tuyên bố là test độc lập.
- Không bắt buộc xếp hạng P0/P1/P2 *luôn* giống nhau ở mọi giả định; nếu đổi thứ hạng, nêu miền điều kiện và quyết định mặc định an toàn theo SAP. Một mô hình mô phỏng không được gọi là bằng chứng tối ưu thực tế.

### 7.3. Kiểm chứng độc lập trên dữ liệu thật

- Dùng phiên/mẻ/refill khác dữ liệu đã dùng hiệu chuẩn và khóa thuật toán; ghi nhãn lỗi bởi quy trình gây lỗi/nhật ký thí nghiệm, không suy từ output detector.
- Báo false rejection, recall/precision, phân phối `n_valid`, tỷ lệ đo lại, bias/SD của I và A với tham chiếu hợp lệ, hiệu ứng session/refill/temperature. Không xem frame cùng cuvette như số mẫu độc lập trong thống kê kết luận.
- Chạy phiên bản đã khóa một lần cho bộ test; thất bại → ghi nhận, sửa ở version sau và đánh giá trên bộ độc lập mới. Không điều chỉnh sau khi đọc test rồi gọi kết quả cũ là xác nhận cuối.
- Phạm vi kết luận chỉ áp dụng cho phần cứng, cấu hình, mẫu, dải tín hiệu và điều kiện đo đã kiểm chứng. **Không** báo tuyên bố lâm sàng hay LOD/LOQ thực nghiệm từ dữ liệu mô phỏng.

## 8. Kế hoạch 8 đầu việc cuối cùng — thứ tự tối ưu

| # | Việc thực hiện | Có thể làm trước firmware? | Điều kiện hoàn thành (gate) | Sản phẩm |
|---|---|---|---|---|
| **1** | Chụp baseline v1 và thiết kế schema v2 + logger/firmware contract + enum cờ có version | Thiết kế: **có**; xác nhận logger thực: **không** | Golden test v1 chạy riêng; v2 parser kiểm đúng schema; thứ tự/clock/reset và nguồn sample_type rõ ràng | `schema_v2`, contract, QC registry, migration tests |
| **2** | Viết core P0: GATE, dark, Hampel ở biên, loại frame, QC group, công thức mean/I0/A; unit test | **Có** (mock firmware) | Test biên N, NaN, duplicates, giá trị bằng ngưỡng, A invalid, case không lỗi; chưa khóa tham số | Pipeline core có config, unit tests |
| **3** | Detector ba kênh (shadow-mode): common-mode, ratio và lỗi nền cộng; test có nhãn | **Có** | Ca 1-kênh, 3-kênh cùng hệ số, additive, drift kéo dài, no-error; không mặc định auto-reject ứng viên | Detector + shadow flags + metrics |
| **4** | Sẵn sàng phần cứng và E0–E4 pilot thật | **Không** | Đúng PGA/timing/đơn vị; có noise/refill/drift/mức tín hiệu và nhãn lỗi thử nghiệm | `noise_profile.json`, raw + lab log |
| **5** | Khớp noise model; chọn dải tham số và thresholds trên pilot/calibration | Chỉ giả định: **có**; khóa thực: **không** | Mỗi kênh có noise model với residual/điều kiện hiệu lực; biết nguồn ngưỡng, không lấy offset làm σ | Calibration report và config candidate |
| **6** | Định trước và khóa SAP-A với đơn vị đúng; xác định mẫu/phiên test độc lập | Bản thảo: **có** | Chỉ tiêu, CI, n, quyết định khi fail và quy tắc sửa phiên bản đã chốt **trước mở test** | `SAP-A.md`, version/commit |
| **7** | Benchmark P0/P1/P2 và quét độ nhạy; chọn config theo validation; kiểm tra held-out simulation | Có thể chạy **tạm** với noise giả định | Báo bias/RMSE/FPR/recall/re-measure, uncertainty và vùng hiệu lực; không tận dụng seed test để tune | `benchmark_report`, parameter set v1 |
| **8** | Final validation thực trên phiên/mẻ/refill độc lập và lỗi cố ý có nhãn | **Không** | Đạt SAP-A hoặc báo fail minh bạch; không tái dùng chính test để xác nhận phiên bản sửa | Final report, manifest, raw/QC/summary |

**Hai đường tiến hành:** Nhánh software **1→2→3** có thể làm sớm cùng nhánh hardware **1 (contract)→4→5**. Bản nháp SAP và simulation sơ bộ làm song song nhưng mang nhãn *provisional*. Khi đủ noise profile thật, hoàn thiện **6→7→8**. Không nên để mô phỏng bằng nhiễu giả định chặn tiến độ phần mềm; cũng không coi simulation sơ bộ là benchmark cuối.

## 9. Kiến trúc dữ liệu đầu ra và nghiệm thu tái lập

### 9.1. Sản phẩm theo một phiên

- `raw_v2.csv` (nguyên gốc); `manifest.json` (IDs, nguồn sample_type, hardware, config, firmware, giờ host, đơn vị, PGA).
- `invalid_records.csv` và `frame_qc.csv` (quyết định/cờ cấp frame, per-channel, detector candidates, nguyên nhân giữ/loại).
- `sample_summary.csv` (mean/median/MAD/SD/SE/CV các kênh, `n_raw`, `n_valid`, reject rate, thời gian, trend, trạng thái nhóm).
- `reference_summary.csv` (water bracket, I0 theo λ, phiên/dải thời gian, QC, sai số/độ không đảm bảo), `absorbance_summary.csv` (A, u(A), reference IDs, flags).
- `noise_profile.json`, `SAP-A.md`, `benchmark_report.md`, `validation_report.md` và checksums SHA-256 của dữ liệu, config/code, thông tin package/seed.

### 9.2. Test bắt buộc

1. Schema v1 và v2 đọc đúng version, header không lệch, reject sai số cột; raw bất biến.
2. `run_order` bị lặp/mất/tăng sai, `boot_id` thay, `dev_ts_ms` đảo/khởi động lại, timestamp host trùng giây.
3. Null/NaN/Inf/âm trên raw, đơn vị mV/PGA, cảm biến stale/error, ngưỡng đúng bằng giới hạn.
4. N=3/5/10/20/30; Hampel thiếu ngữ cảnh; xung ở biên; trend kéo dài; không spike nhưng nhiễu nhỏ.
5. Spike một kênh/ba kênh, nhân chung và cộng, lỗi kéo dài, thang log với I≤0; không nhân giả định độc lập giữa kênh.
6. Một kênh lỗi → loại frame toàn bộ đúng số `n_valid`; ngưỡng `n_min`/`r_max`; nhóm không đạt QC → `REMEASURE`.
7. Nước cất thiếu/không cùng phiên/lỗi, I0≤0, I≤0, hai bracket không ổn định, A âm hợp lý; không dùng nồng độ làm key tham chiếu.
8. Không thay dữ liệu đã loại bằng median cho thống kê; output trước/sau lọc phân biệt; P1/P2 không nối đoạn đứt.
9. SAP và test set được khóa trước; kết quả report đủ cả false alarm, bias, CI, nhóm độc lập và phiên bản.

## 10. Những quyết định **chưa thể chốt** và người chịu trách nhiệm

| Quyết định | Trạng thái hợp lý hiện tại | Bằng chứng cần để khóa |
|---|---|---|
| Số frame N chính thức | Ưu tiên pilot 20–30; so N=10/20/30 | Thời gian lấy mẫu, noise/refill, coverage Hampel, độ lặp |
| `w`, `k_H`, `sigma_floor`, `n_min`, `r_max` | Chỉ là miền tham số nghiên cứu | Calibration và validation, đo tỉ lệ false reject/recall |
| Detector common-mode/ratio có auto-reject? | Chưa; chỉ candidate | Nhãn lỗi gây chủ động, kiểm thử đúng mẫu ổn định, FPR/recall theo SAP |
| Dùng interpolation I0 bracket? | Có điều kiện, **không mặc định** | Trôi chậm thực tế và độ không đảm bảo, cấu hình đồng nhất |
| Tiêu chí SAP-A số | **Chờ thống nhất với người hướng dẫn** | Ngân sách sai số, thử pilot, số mẫu độc lập, khả năng đo thực tế |
| Chuyển P0 sang P1/P2 | **Không đổi mặc định trước benchmark** | Lợi ích trên validation + final holdout, không tăng bias |
| Hệ số nhiệt/bù nhiệt | **Tắt** khi chưa hiệu chuẩn | Nhiều phiên nhiệt có nhãn, alpha và kiểm chứng độc lập |
| LOD/LOQ, quan hệ glucose thực | **Chưa có kết luận thực nghiệm** | Mẫu pha độc lập, mẫu trắng/lặp/mẻ/phiên, quy trình tiêu chuẩn thích hợp |

## 11. Kết luận và khuyến nghị thực hiện đầu tiên

**Đề xuất chính:** Tập trung cho **chất lượng phép đo và suy luận ở cấp mẫu**, không cố tối ưu độ mượt của 10–30 frame. P0 đơn giản, minh bạch và dễ truy xuất là baseline phù hợp nhất để phát triển; quyền thay thế bằng P1/P2 hoặc auto-reject ba kênh phải dựa trên benchmark có ngưỡng và dữ liệu thật. Bản thiết kế mới không có nghĩa code/firmware hiện tại đã triển khai các chức năng đó.

**Việc làm ngay:** (1) khóa bản sao dữ liệu/config/code cũ để bảo vệ mốc kiểm chứng; (2) định nghĩa schema v2/QC registry và unit tests; (3) xác nhận hợp đồng firmware–logger, PGA, thời gian và chuẩn bị kế hoạch E0–E4. Sau khi có pilot thật mới khóa numerical thresholds và SAP cho final validation.

---

### Tài liệu đối chiếu

**Nguồn nội bộ:** `THIET_KE_VA_TRIEN_KHAI.md` (mục 1–12), `Ke_hoach_trien_khai_thuat_toan_NIR.md` (kế hoạch 8 việc), `Markdown đã dán (1)(2).md` (bản ghi đề xuất). Các tài liệu nội bộ là căn cứ thiết kế, không phải dữ liệu đo độc lập.

**Nguồn kỹ thuật xác minh thêm:**

- Texas Instruments, *ADS1113/ADS1114/ADS1115 datasheet*, bảng Full-Scale Range / LSB Size: https://www.ti.com/lit/ds/symlink/ads1115.pdf
- SciPy, `scipy.signal.savgol_filter`: https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.savgol_filter.html
- NIST/SEMATECH, *Detection of Outliers*, modified Z-score: https://itl.nist.gov/div898/handbook/eda/section3/eda35h.htm

**Giới hạn sử dụng:** Đây là đề xuất thiết kế dựa trên tài liệu được cung cấp và nguồn kỹ thuật liên quan; không thay cho phép đo hiệu chuẩn, hướng dẫn giảng viên hoặc kiểm định thực nghiệm trên thiết bị.
