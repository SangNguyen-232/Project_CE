# Giải thích từ dữ liệu đo đến glucose ước lượng

Tài liệu trả lời ba câu hỏi: thuật toán nào và kiến thức nào được dùng; nguồn datasheet có gì; một mẫu thực sự đã được tính như thế nào. Phần kiến thức đầy đủ nằm ở [KNOWLEDGE_GUIDE.vi.md](KNOWLEDGE_GUIDE.vi.md); từng datasheet và vai trò nằm ở [DATASHEET_GUIDE.vi.md](DATASHEET_GUIDE.vi.md). Ví dụ dưới đây có thể tính lại bằng `scripts/explain_selected.py`, không thay đổi quyết định đã công bố.

## 1. Ba loại thông tin phải phân biệt

**Datasheet:** thông số chính thức của LED, OPT101, ADC, cảm biến điều kiện và MCU: bước sóng, phổ phát, độ lợi, điện áp, độ phân giải, thời gian, nguồn, bộ nhớ… Bộ datasheet hiện có không cung cấp các cặp tín hiệu quang–nồng độ glucose hoặc phương trình hiệu chuẩn glucose cho tổ hợp thiết bị.

**Dataset:** các phổ đo bên ngoài của Fuglerud cùng nhãn nồng độ pha chuẩn. Đây là nguồn cung cấp `X` (ba AU) và `y` (glucose). Chỉ từ các cặp này thuật toán mới học được hệ số dự đoán. Nguồn [DataverseNO V2.1, DOI 10.18710/NSHFAK](https://doi.org/10.18710/NSHFAK), CC0; [bài báo thực nghiệm gốc](https://onlinelibrary.wiley.com/doi/full/10.1002/jbio.202000450).

**Mô hình đã hiệu chuẩn:** các hệ số, phép chuẩn hóa và phép chiếu học từ fit. Mô hình chuyển đầu vào cùng quy ước sang nồng độ ước lượng. Không được nhầm hệ số này với thông số nhà sản xuất.

Do đó không có phép tính hợp lệ “đưa datasheet vào PLS rồi thu được glucose”. Công việc đã làm là **chọn đặc trưng có xét bước sóng/phần cứng → hiệu chuẩn bằng dataset đo có nhãn → đánh giá mô hình → áp dụng cho phổ chưa dùng hiệu chuẩn**, sau đó phân tích giới hạn datasheet đối với khả năng chuyển sang thiết bị dự kiến.

## 2. Thuật toán cuối cùng

Bốn họ ứng viên là OLS, Ridge, PLS1 và RBF-SVR. Quy tắc đa tiêu chí đã chọn **PLS1 với ba thành phần**. PLS1 nghĩa là chỉ một biến đích glucose; ba là số thành phần, không phải ba biến đích. Đầu vào có ba đặc trưng và hạng 3, nên PLS đủ hạng gần như OLS. Chênh Q khoảng 6×10⁻¹⁴ mg/dL không chứng minh ưu thế PLS. Lựa chọn vẫn là tạm thời; không đổi mô hình sau khi xem test.

Mô hình đã đóng băng: [selected_model.json](../results/reference_run/selected_model.json), SHA256 `5c6eaf875665abaa4d014ccea35422bf24d1878b1c212678a7f7ddae1841ea39`. Hệ số này vẫn được giữ nguyên trong toàn bộ ví dụ.

## 3. Mẫu thực nghiệm được minh họa

Lấy **mẫu đầu tiên của tập test** theo thứ tự nguồn, không chọn theo sai số:

- ID `test-0001`; file `ValidationData.txt`, dòng 2 tính cả header.
- Ngày đo nguồn 5, run 4, cuvette 4; nhiệt độ metadata khoảng 36.9°C.
- Dung dịch PBS có glucose và chất gây nhiễu; không phải máu người và không phải phép đo từ board Proposal.
- Đầu vào AU: `A850=0.019665002822876`, `A940=0.0270817577838898`, `A1050=0.0243116617202759`.
- Glucose tham chiếu `25 mmol/L`; giá trị này **chỉ được mở để tính sai số**, không đưa vào hàm dự đoán mẫu test.

Nguồn dùng máy NIR Systems XDS và cuvette 1 mm, băng thông thiết bị 8.75 nm, bước lưới phổ 0.5 nm. Không giả rằng ba AU đó là điện áp OPT101. Nguồn chưa ghi rõ cơ số logarithm, nên giữ nguyên quy ước AU khi hiệu chuẩn; không suy ngược điện áp hoặc mã ADC.

## 4. Bước 1 — kiểm tra nguồn và trích đặc trưng

Tải ba file gốc từ API DataverseNO theo ID đã ghim trong `data/reference/metadata.json`. Kiểm byte length, MD5 của kho và SHA256; sau đó đọc UTF-16/tab, kiểm chín cột metadata và toàn bộ 4200 bước sóng 400–2499.5 nm. Lấy đúng các cột tiêu đề `850`, `940`, `1050`, không lấy glucose hoặc chất gây nhiễu làm predictor. Giữ nguyên mọi dòng nguồn; các cột export rỗng được kiểm tra trước khi bỏ.

`scripts/fetch_reference.py` thực hiện các bước này. CSV gọn có 393 dòng và SHA256 `a372411aff6fc88d7f43c1a4f31ed7095ae2ebb41083550e074d78285e74d579`. Ba giá trị của mẫu nêu trên có thể đối chiếu trong `data/reference/samples.csv`, `results/reference_run/glucose_estimates.csv` và bản trace mới.

## 5. Bước 2 — tạo biến đích mg/dL và chia tập

Khối lượng mol glucose 180.156 g/mol = 180.156 mg/mmol; 1 L = 10 dL. Vì vậy:

`y_mg/dL = y_mmol/L × 180.156 / 10 = y_mmol/L × 18.0156`.

Nguồn khối lượng mol: [NIST SP260-253, mục 4](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.260-253.pdf). NIST chỉ hỗ trợ đổi đơn vị, không cung cấp mẫu thực thi của ví dụ.

273 dòng calibration nguồn được chia theo nhóm cùng bộ năm nồng độ tham chiếu: **197 dòng/42 nhóm fit**, **76 dòng/14 nhóm tune**. Tập test nguồn **120 dòng/35 nhóm**, đo ngày 5 và pha riêng, được giữ để đánh giá sau đóng băng. Các nhóm không giao nhau; không chia riêng các phép lặp cùng thành phần vào fit và tune. Seed là 20261030.

Ma trận fit `X_fit` có kích thước `197×3`; vector nhãn `y_fit` có 197 số mg/dL. Học mô hình chỉ từ cặp dữ liệu này. `test-0001` không nằm trong 197 ID fit; tham chiếu 25 mmol/L của nó không tham gia học hoặc chọn mô hình.

## 6. Bước 3 — học phép chuẩn hóa từ fit

Với kênh j, tính `μj=mean(X_fit[:,j])`, `sj=sqrt(mean((X_fit[:,j]−μj)²))`. StandardScaler dùng mẫu số n, tức ddof=0. Đầu vào được đổi thành `zj=(Aj−μj)/sj`.

Giá trị đã tái tính từ đúng 197 dòng:

```text
μ = [0.021123336051321277,
     0.028489210732697230,
     0.025634412232994428]

s = [0.0016656260246562596,
     0.0016405621730249914,
     0.0015800770168172794]
```

Ví dụ kênh 850 nm:

`z850=(0.019665002822876−0.021123336051321277)/0.0016656260246562596 = −0.8755466154212117`.

Tương tự, mẫu test có:

`z=[−0.8755466154212117, −0.8579089363082543, −0.8371430624204135]`.

Đây là phép đổi tọa độ số học trong hồi quy, không phải lọc nhiễu tín hiệu. Tham số μ/s không được tính lại từ mẫu test.

## 7. Bước 4 — học ba thành phần PLS và hệ số từ fit

PLS tìm các tổ hợp tuyến tính của ba đặc trưng có liên hệ hiệp phương sai với nhãn glucose. Trung bình nhãn fit là `ȳ=416.82794314720815 mg/dL`. Pipeline hiện dùng `StandardScaler` ở X rồi `PLSRegression(n_components=3,scale=False)`: Y được tâm hóa, không chuẩn hóa về độ lệch chuẩn 1.

Với một biến đích, có thể mô tả lần lượt ba thành phần bằng:

```text
Khởi tạo E1 = Z_fit − mean(Z_fit), f1 = y_fit − ȳ.
Cho k = 1,2,3:
    wk = normalize(Ekᵀ fk)
    tk = Ek wk
    pk = Ekᵀ tk / (tkᵀ tk)
    qk = fkᵀ tk / (tkᵀ tk)
    Ek+1 = Ek − tk pkᵀ
    fk+1 = fk − tk qk
```

`normalize(v)=v/||v||₂`; dấu của hướng có thể được quy ước lại mà không đổi dự đoán. `wk` là hướng trọng số, `tk` là điểm thành phần trên các mẫu fit, `pk` là loading của X và `qk` là loading của glucose. Bước trừ phần đã biểu diễn gọi là deflation; thành phần sau học quan hệ còn lại. Nguồn phương pháp: [scikit-learn cross decomposition 1.2.2](https://scikit-learn.org/1.2/modules/cross_decomposition.html). Công thức này giải thích nguồn gốc các hệ số; không thực hiện các phép fit lại trên mẫu test.

Ghép W/P và dùng `R=W(PᵀW)⁺` để chiếu mẫu mới từ tọa độ Z ban đầu. Các ma trận W/P/R và q được xuất đầy đủ trong [worked_pls_trace.json](../results/explanation/worked_pls_trace.json). Với cấu hình này, ma trận R (in tròn) là:

```text
R = [[ 0.622810836517082, -0.375666334440043,  0.717125801228679],
     [ 0.632519870244136, -0.447334339345764, -0.697133334711650],
     [ 0.460462024125804,  0.823264958058129, -0.019980473733591]]

q = [-13.293342928854225,
      2432.9823916510827,
      78.52292790722541]
```

Mỗi cột R kết hợp **cả ba bước sóng**, không phải một thành phần tương ứng một LED. Trong tính toán, trung bình Z nội bộ còn dư khoảng 10⁻¹⁵ do số thực và được trừ đúng; không bỏ qua trong script.

## 8. Bước 5 — chọn cấu hình trên tune, đóng băng mô hình

Trong tổng 29 cấu hình của bốn họ, cùng tính MAE/RMSE/Bias và phân vị 90% RMSE giữa nhóm trên tune. Quy tắc `Q=(RMSE+MAE+|Bias|+P90_RMSE_nhóm)/4` cho PLS3:

`Q=(310.5998637240+281.2220498854+30.9757851697+437.8730412984)/4 = 265.1676850194 mg/dL`.

Giữ các họ có Q trong 5% tốt nhất rồi ưu tiên payload float32 ít byte; nếu bằng payload thì Q và tên. OLS, Ridge α=0.001 và PLS3 đều trong vùng này; PLS3 được ghi nhận theo chênh số thực rất nhỏ với OLS. Không có chứng cứ PLS hơn OLS và không dùng test để chọn lại. `decision.json` ghi quyết định và model SHA256; mô hình vẫn chỉ fit từ 197 dòng, không refit từ tune.

## 9. Bước 6 — suy luận qua ba thành phần cho mẫu mới

Đối với `test-0001`, tính `t=(z−mean_Z_fit)R`. Ví dụ thành phần thứ nhất (các số dưới được in tròn):

```text
t1 ≈ (−0.875546615421212)×0.622810836517082
    +(−0.857908936308254)×0.632519870244136
    +(−0.837143062420414)×0.460462024125804
   ≈ −1.4734169580401424
```

Toàn bộ ba thành phần:

`t=[−1.4734169580401424, 0.023494966716756382, −0.013073635479545908]`.

Nhân với q đã học từ fit:

```text
t1 q1 = 19.586636900416828 mg/dL
t2 q2 = 57.162840314296530 mg/dL
t3 q3 = −1.026580136245728 mg/dL
```

Cộng trung bình nhãn fit:

`g_hat=416.82794314720815+19.586636900416828+57.162840314296530−1.026580136245728 = 492.55084022567576 mg/dL`.

Lưu ý chưa dùng `25 mmol/L` của mẫu test vào bất kỳ phép dự đoán nào ở trên.

## 10. Bước 7 — cách tương đương để triển khai gọn

Toàn bộ biến đổi chuẩn hóa/chiếu/hồi quy là affine nên gộp được thành `g_hat=b+w850 A850+w940 A940+w1050 A1050`. Mã nguồn xuất hệ số bằng đánh giá toàn pipeline trên zero và các vector cơ sở, sau đó so kết quả với thư viện trên dữ liệu; không đọc nhầm `coef_` qua các lớp chuẩn hóa.

Hệ số đã đóng băng:

```text
b     = −975.4446869663327 mg/dL
w850  = −519899.4158648426 mg/dL trên một đơn vị AU nguồn
w940  = −701897.0959287923 mg/dL trên một đơn vị AU nguồn
w1050 = 1262786.0037778006 mg/dL trên một đơn vị AU nguồn
```

Từng phép nhân:

```text
(−519899.4158648426) × 0.019665002822876   = −10223.823480593714
(−701897.0959287923) × 0.0270817577838898  = −19008.607141159217
(1262786.0037778006) × 0.0243116617202759  =  30700.426148944930

Tổng ba tích                           =   1467.995527192001
Cộng intercept −975.4446869663327       =    492.550840225668 mg/dL
```

Cách tính thành phần và cách tính affine khác khoảng 8×10⁻¹² mg/dL do thứ tự phép tính số thực, không phải khác mô hình. Khi đã gộp, không chuẩn hóa thêm lần nữa trước nhân các hệ số raw. Dùng đúng thứ tự bước sóng; không đưa điện áp/ADC count vào chỗ AU.

## 11. Vì sao phép tính tạo được đơn vị nồng độ?

Trong hiệu chuẩn, mô hình được học để biến `X` thành `y` **đã có đơn vị mg/dL**. Loading đích và trọng số hồi quy do đó có thang đơn vị tương ứng; tích trọng số với đặc trưng và cộng intercept cho số mg/dL. Không phải một định luật cho rằng mọi tín hiệu quang đều xác định duy nhất glucose. Đây là hàm xấp xỉ đã học từ nồng độ chuẩn, cần được đánh giá bằng các nồng độ không tham gia học.

Các hệ số lớn, gồm dấu âm/dương, là hệ số hồi quy kết hợp các kênh rất tương quan, không phải hệ số hấp thụ mol ε của glucose. Dấu âm không chứng minh glucose hấp thụ âm. Tương quan fit giữa các kênh khoảng 0.998; mô hình dùng hiệu giữa những đại lượng gần nhau, nên thay đổi nhỏ có thể gây thay đổi lớn ở kết quả. Riêng tăng đầu vào A1050 thêm 0.0001 AU, giữ hai kênh còn lại, làm dự đoán tăng khoảng `1262786.0037778006×0.0001=126.27860037778 mg/dL`. Đây là độ nhạy toán học của mô hình, không phải số nhiễu đã đo.

## 12. Bước 8 — mở tham chiếu và kiểm chứng sai số

Sau dự đoán mới dùng nhãn test:

`g_ref=25×18.0156=450.39 mg/dL`.

```text
Sai số có dấu = 492.550840225668 − 450.39 = +42.160840225668 mg/dL
Sai số tuyệt đối = 42.160840225668 mg/dL
Sai số tương đối = 100×42.160840225668/450.39 = 9.3609627713%
```

Mẫu này có sai số tương đối khoảng 9.36%, nhưng không đại diện cho toàn bộ test. Trên 120 dòng, MAE=227.365972 mg/dL, RMSE=275.488551 mg/dL, Bias=+90.208310 mg/dL. MARD=48.892311% trên 87 tham chiếu dương; 33 tham chiếu bằng 0 vẫn tính MAE/RMSE/Bias nhưng không có sai số tương đối.

Baseline luôn dự đoán mean(fit) có RMSE=288.386562 mg/dL, Bias=+63.433930 mg/dL, MARD=44.777499%. Mô hình chỉ giảm RMSE khoảng 4.47%, trong khi Bias/MARD xấu hơn baseline. Tạo được số ước lượng không có nghĩa đạt độ chính xác hữu ích. Báo cáo/biểu đồ toàn tập nằm ở [REPORT.vi.md](../results/reference_run/REPORT.vi.md); bootstrap theo nhóm chưa tính bất định phần cứng hoặc độ bất định riêng từng mẫu.

## 13. Datasheet tham gia ví dụ ở đâu?

- Bước sóng LED và đáp ứng OPT101 giúp xác định ba kênh cần nghiên cứu; không tạo các giá trị AU của mẫu.
- Phổ LED rộng và đáp ứng detector cho thấy dataset máy quang phổ chưa đồng nhất đầu vào phần cứng, do đó chưa chuyển thẳng hệ số lên thiết bị.
- ADS1115/PGA cho LSB 62.5 µV để phân tích độ phân giải điện; không tạo hệ số mg/dL trên volt hoặc nhãn glucose.
- TMP117/TSL2591 mô tả điều kiện nhiệt/quang phải kiểm chứng; không được giả các phép đo cảm biến này trong dataset nguồn.
- ESP32-S3 giúp đánh giá khả năng thực hiện ba phép nhân/ba phép cộng và lưu bốn hệ số float32 16 byte; chưa đo được thời gian/năng lượng MCU từ ví dụ phần mềm.

Muốn lặp lại bằng thiết bị thật, cần đo đặc trưng quang của mẫu chuẩn trên chính ba LED/OPT101/ADS1115, ghép với nhãn glucose có căn cứ, học lại hiệu chuẩn và đánh giá độc lập. Ví dụ `ADC=16000 → 1 V` tại PGA±2.048 V chỉ là đổi mã sang điện áp, không đủ suy glucose. Không có điện áp đo hoặc mã ADC nào của `test-0001` trong nguồn hiện tại.

## 14. Tái tạo phép tính

Tại thư mục dự án với thư viện đã cài:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/explain_selected.py
```

Lệnh chỉ dùng các ID fit đã ghi, tái dựng đúng mô hình PLS đã chọn rồi kiểm tra dự đoán theo ba cách: thư viện, tọa độ thành phần và hệ số affine đã đóng băng. Xuất [worked_pls_trace.json](../results/explanation/worked_pls_trace.json) với mọi trung gian μ/s/W/P/R/q/z/t, đầu vào, tham chiếu và sai số. Không chọn lại mô hình hoặc fit trên test. Muốn chỉ định mẫu test khác dùng `--sample test-0002 --out /tmp/example-test-0002.json`.

Có thể kiểm riêng công thức đã gộp mà không cần fit lại:

```python
import json
from pathlib import Path
model = json.loads(Path("results/reference_run/selected_model.json").read_text())
x = [0.019665002822876, 0.0270817577838898, 0.0243116617202759]
g = model["intercept_mg_dl"] + sum(w * a for w, a in zip(model["weights"], x))
print(g)  # khoảng 492.550840225668 mg/dL, khác số lẻ cuối theo thứ tự cộng
```

Đây là minh họa tính toán trên một phép đo quang bên ngoài có thật, có thể truy vết. Chưa phải thí nghiệm đo glucose bằng phần cứng của Project_CE.
