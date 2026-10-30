# Kiến thức sử dụng trong bốn thuật toán ước lượng glucose

Tài liệu này giải thích các kiến thức thực sự tham gia bản triển khai hiện tại, từ ý nghĩa phép đo đến hiệu chuẩn, lựa chọn và kiểm chứng mô hình. Các ví dụ số bên dưới được tính lại từ dữ liệu tham chiếu của dự án; không có ví dụ giả được mô tả như phép đo phần cứng.

Bốn ứng viên là **OLS đa biến, Ridge, PLS1 và RBF-SVR**. Lần chạy tham chiếu giữ **PLS1 với ba thành phần** làm mô hình được áp dụng cuối cùng. PLS giữ đủ ba thành phần và OLS gần như tương đương trên dữ liệu này; tên PLS được giữ theo quy tắc đã thực thi, không phải bằng chứng PLS ưu việt hơn OLS.

Điểm phải phân biệt xuyên suốt: **datasheet mô tả linh kiện; dataset cung cấp các cặp phép đo–nồng độ để học hiệu chuẩn**. Các hệ số hồi quy không được lấy từ datasheet. Tài liệu nguồn đầy đủ ở [SOURCES.md](SOURCES.md), phân tích phương pháp ở [ALGORITHMS.md](ALGORITHMS.md); mọi số liệu tái dựng PLS nằm trong [worked_pls_trace.json](../results/explanation/worked_pls_trace.json).

## 1. Kiến thức quang học: phép đo nào có liên hệ với glucose?

### 1.1. Truyền qua và độ hấp thụ

Với một phép đo lý tưởng tại bước sóng λ, gọi `I0` là cường độ tham chiếu và `I` là cường độ sau mẫu. Độ truyền qua là `T = I/I0`. Nếu sử dụng logarithm thập phân, độ hấp thụ là:

`A10 = −log10(T) = log10(I0/I)`.

`A10` là đại lượng không thứ nguyên, thường ghi AU. AU không phải volt hoặc ADC count. Dataset hiện tại đã cung cấp absorbance nhưng nguồn không xác định rõ cơ số logarithm; vì vậy mô hình học trực tiếp trên AU nguồn, không diễn giải ngược các giá trị đó thành điện áp.

### 1.2. Beer–Lambert và giới hạn của phép đảo vật lý

Trong điều kiện đơn sắc, đường quang xác định và mẫu thỏa giả thiết của định luật:

`A10 = ε(λ) × c × l`.

Ở đây `ε` là hệ số hấp thụ mol ở bước sóng và điều kiện đang xét; `c` là nồng độ, chẳng hạn mol/L; `l` là chiều dài đường quang theo đơn vị phù hợp với ε. Nếu biết đúng ε, l và hấp thụ riêng của glucose, về nguyên tắc có thể tính `c = A10/(εl)`. Dự án **chưa có đủ các đại lượng này cho hệ ba LED thực**, nên không sử dụng phép chia này để tạo số glucose.

Trong dung dịch nhiều thành phần, gần đúng `Aλ ≈ l Σk ελ,k ck + nềnλ`. Nước, glucose, lactate, ethanol và các yếu tố khác cùng ảnh hưởng. Ba giá trị quang không tự xác định duy nhất nhiều nồng độ chưa biết. Mô hình hồi quy chỉ học quan hệ thực nghiệm trong miền hiệu chuẩn và có thể học cả tương quan không đặc hiệu.

LED còn có bề rộng phổ. Tín hiệu detector gần với tích phân `S = ∫ E(λ) R(λ) T(λ) dλ`, gồm phổ nguồn E, đáp ứng detector R và truyền qua T. Một cột phổ hẹp của máy quang phổ không đồng nhất với tích phân của LED rộng và OPT101. Đây là lý do cần hiệu chuẩn lại trên phần cứng thay vì dùng trực tiếp hệ số hiện tại.

Nguồn định nghĩa: [IUPAC, Beer–Lambert law](https://goldbook.iupac.org/terms/view/B00626). Điều kiện nguồn đo cụ thể ở [DATASET.md](DATASET.md).

## 2. Kiến thức đo lường, datasheet và điện tử

Chuỗi phần cứng dự kiến là LED → cuvette → OPT101 → ADS1115 → ESP32-S3. Photodiode đổi quang thành dòng; TIA trong OPT101 đổi dòng thành điện áp; ADC số hóa điện áp. TMP117 và TSL2591 mô tả nhiệt độ/ánh sáng môi trường, không cung cấp nhãn glucose.

Các kiến thức cần dùng là đáp ứng quang theo bước sóng, dòng và phổ LED theo nhiệt độ, độ lợi/offset/headroom của tầng analog, dải ADC, bước lượng tử, tốc độ chuyển đổi, bộ nhớ và phép toán MCU. Datasheet được dùng để đánh giá các ràng buộc này, không được dùng như tập mẫu huấn luyện glucose.

Ví dụ giải tích có căn cứ: ADS1115 ở PGA ±2.048 V có khoảng toàn dải signed 4.096 V và 65536 mức danh định, nên `q = 4.096/65536 = 62.5 µV`. Điều này **không cho biết một LSB tương ứng bao nhiêu mg/dL** nếu chưa biết độ nhạy quang–glucose và nhiễu toàn hệ. Chi tiết linh kiện, điều kiện thông số và những mục chưa chốt mã ở [HARDWARE.md](HARDWARE.md).

Để khảo sát độ nhạy có điều kiện, nếu giả sử riêng `A10=log10(Vblank/Vsample)`, hai sai số lượng tử hóa độc lập và đều ±q/2, thì:

`σA = q/(√12 ln 10) × √(1/Vblank² + 1/Vsample²)`.

Với `J=∂ŷ/∂A`, phép truyền bất định bậc một là `σg = √(J ΣA Jᵀ)`. Đây là phép tính giải tích với điện áp giả định; chưa xác minh cơ số log nguồn và chưa có điện áp đo thật nên không phải kết quả độ phân giải glucose của thiết bị. Các giả thiết nằm rõ trong [quantization_scenario.csv](../results/reference_run/quantization_scenario.csv).

## 3. Dữ liệu đầu vào, biến đích, đơn vị và hiệu chuẩn

Với mẫu i, vector đầu vào là:

`xi = [Ai,850, Ai,940, Ai,1050]`.

Nồng độ glucose tham chiếu là `yi`; kết quả mô hình là `ŷi`. Ma trận X ghép từng vector thành một hàng; ma trận fit hiện tại có kích thước **197×3**, còn y là vector 197 giá trị. Các nồng độ chất gây nhiễu, nhiệt độ, ngày đo và cuvette không được đưa vào ba biến dự đoán; chúng chỉ dùng để truy vết, chia nhóm và phân tích điều kiện.

Hiệu chuẩn ở đây là tìm một hàm `f` từ nhiều cặp `(xi, yi)` đã biết để sau đó tính `ŷnew = f(xnew)`. Biết glucose tham chiếu trong lúc hiệu chuẩn là điều bắt buộc. Khi dự đoán một mẫu mới, chỉ truyền ba đầu vào vào mô hình; không truyền glucose tham chiếu của mẫu đó. Tham chiếu test chỉ được dùng sau dự đoán để tính sai số.

Dataset nguồn ghi mmol/L. Với khối lượng mol glucose 180.156 g/mol:

`1 mmol/L = 180.156 mg/L = 18.0156 mg/dL`.

Do đó `y_mg/dL = y_mmol/L × 18.0156`. Ví dụ nguồn có 25 mmol/L tương ứng 450.39 mg/dL. Khối lượng mol và phép đổi đơn vị không cung cấp giá trị absorbance dự kiến của mẫu. Nguồn đơn vị: [NIST SP260-253, mục 4](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.260-253.pdf).

Hệ số của mô hình đầu ra có đơn vị phù hợp với **mg/dL**, vì y dùng để hiệu chuẩn đã được đổi sang mg/dL. Không có bước máy tính tự nhận biết glucose từ tên linh kiện.

## 4. Thống kê và chuẩn hóa

### 4.1. Trung bình, tâm hóa và độ lệch chuẩn

Với cột đầu vào j và n mẫu fit:

`μj = (1/n) Σi xij`; `sj = √[(1/n) Σi(xij−μj)²]`; `zij = (xij−μj)/sj`.

`StandardScaler` đang dùng mẫu số n, tức `ddof=0`. Chỉ fit dữ liệu hiệu chuẩn để lấy μ,s; lưu lại các số này và dùng nguyên cho tune/test. Chuẩn hóa là biến đổi tọa độ trong hiệu chuẩn, không phải bộ lọc nhiễu quang học hay quy tắc loại mẫu. Tâm hóa y là trừ `ȳ`; PLS trong dự án không chia y cho độ lệch chuẩn.

Ví dụ thật: mean fit của A850 là `0.021123336051321277`, scale là `0.0016656260246562596`. Mẫu `test-0001` có `A850=0.019665002822876`, nên:

`z850 = (0.019665002822876−0.021123336051321277)/0.0016656260246562596 ≈ −0.8755466154212117`.

Số âm này chỉ nói mẫu thấp hơn trung bình cột fit; không có nghĩa nồng độ glucose âm. Nguồn phương pháp: [StandardScaler 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.preprocessing.StandardScaler.html).

### 4.2. Hiệp phương sai, tương quan và đồng tuyến

Hiệp phương sai mô tả hai đại lượng cùng thay đổi ra sao. Tương quan chuẩn hóa mức liên hệ tuyến tính về khoảng −1…1. PLS sử dụng liên hệ giữa đầu vào và y; quan hệ tương quan không tự chứng minh quan hệ nhân quả hoặc độ chọn lọc glucose.

Trong tập fit, tương quan từng cặp kênh khoảng 0.9979–0.9983. Ba kênh vì vậy chứa nhiều biến thiên chung. Khi các cột gần đồng tuyến, nhiều tổ hợp hệ số có thể tạo dự đoán gần nhau, trong khi hệ số riêng và độ nhạy với thay đổi đầu vào có thể lớn. Ridge/PLS là các ứng viên có lý do để khảo sát trong điều kiện này; không có bảo đảm chúng luôn cải thiện test.

## 5. Đại số tuyến tính, hạng và SVD

Phép hồi quy affine dùng tích vô hướng `xᵀw = Σj xjwj`, cộng intercept b. `Xᵀ` là ma trận chuyển vị; `||v||²=Σj vj²` là bình phương chuẩn Euclid. Hạng ma trận mô tả số hướng tuyến tính độc lập; ba cột không đồng nghĩa có ba thông tin glucose độc lập.

Phân rã SVD viết `X = UΣVᵀ`. Các singular value trong Σ giúp nhận biết hướng dữ liệu mạnh/yếu và tính nghiệm bình phương tối thiểu ổn định hơn việc tự nghịch đảo `XᵀX`. Giả nghịch đảo `X⁺` cho nghiệm ngay cả trong một số trường hợp không có nghịch đảo thông thường; ký hiệu công thức không có nghĩa mã bắt buộc tạo ma trận nghịch đảo.

Ma trận fit sau chuẩn hóa có hạng 3; singular values xấp xỉ `24.29458, 0.65537, 0.58628`, số điều kiện khoảng `41.44`. Đây là chẩn đoán hình học dữ liệu, không phải chỉ số độ chính xác glucose. Số liệu đầy đủ ở [calibration_diagnostics.json](../results/reference_run/calibration_diagnostics.json).

Khi PLS giữ đủ ba hướng độc lập, mô hình tuyến tính của nó có thể gần như trùng OLS. Chênh dự đoán hai ứng viên trên tune hiện tại chỉ khoảng `3×10⁻¹² mg/dL`; chênh nhỏ này không có ý nghĩa thực nghiệm.

## 6. Hồi quy có giám sát và thuật toán OLS

### 6.1. Huấn luyện và suy luận

Huấn luyện dùng nhiều cặp `(x,y)` để tìm hệ số. Suy luận giữ hệ số cố định rồi thay đầu vào của một mẫu. Thuật toán không cần biết nhãn của mẫu mới để tính dự đoán. Dự đoán có thể sai dù phép tính chương trình hoàn toàn đúng; vì vậy phải kiểm tra cả toán học lẫn độ chính xác theo nhãn độc lập.

### 6.2. OLS đa biến

Mô hình là `ŷi = b + Σj xijwj`. OLS tìm b,w làm nhỏ nhất:

`L = Σi[yi−(b+xiᵀw)]²`.

Với `D=[1,X]`, cách mô tả gọn là `θ=D⁺y`, trong đó θ chứa intercept và ba trọng số. Bản triển khai chuẩn hóa X trong pipeline rồi quy mô hình trở lại tọa độ AU nguồn để suy luận.

OLS minh bạch và gọn, nhưng dễ có hệ số lớn khi các cột gần đồng tuyến; không tự khử tác động của chất gây nhiễu chưa hiệu chuẩn. Không có α, C, gamma hoặc số thành phần cần chọn. Nguồn: [LinearRegression 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.linear_model.LinearRegression.html).

Ví dụ thật trên mẫu tune `cal-0001`: ba AU là `[0.0199048519134521, 0.0274149477481842, 0.0245300531387329]`; OLS đã fit trên 197 dòng cho `409.76999638127245 mg/dL`, trong khi tham chiếu là `180.156 mg/dL`. Phép tính có giá trị đầu ra rõ ràng nhưng sai số lớn. Không dùng một đầu ra dương để kết luận đo đúng.

## 7. Điều chuẩn L2 và thuật toán Ridge

Ridge vẫn là hồi quy affine nhưng bổ sung chi phí cho hệ số lớn:

`min(b,w) ||y−b−Zw||² + α||w||²`, `α≥0`.

Intercept không bị phạt. Với X đã tâm hóa, công thức nghiệm lý thuyết là `(ZᵀZ+αI)⁻¹Zᵀyc`; mã sử dụng solver SVD. Phạt L2 có thể giảm độ nhạy hệ số, đổi lại tăng Bias. Đây là điều chuẩn của mô hình thống kê, không phải bộ lọc tín hiệu.

Grid α của dự án là `0.001,0.01,0.1,1,10,100,1000`; tốt nhất trên Q tune là **0.001**. Cùng đơn vị đầu vào là điều cần thiết để so độ lớn các trọng số, đó là lý do chuẩn hóa trước Ridge. Nguồn: [Ridge 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.linear_model.Ridge.html).

Trên cùng `cal-0001`, Ridge α=0.001 cho `409.83499614572725 mg/dL`. Khác OLS khoảng 0.065 mg/dL trên mẫu này, không làm sai số lớn biến mất. Tham số α không phải hệ số hấp thụ glucose của linh kiện.

## 8. Thành phần tiềm ẩn, NIPALS và thuật toán PLS1

### 8.1. Ý nghĩa

PLS tìm các tổ hợp có trọng số của ba đầu vào để biểu diễn quan hệ với y. Một thành phần tiềm ẩn có dạng `t=Zw`. Khác phép chiếu chỉ quan tâm biến thiên của X, PLS sử dụng y khi tìm hướng liên hệ. Vì chỉ có một đích glucose nên đây là **PLS1**, kể cả khi giữ ba thành phần. Ba thành phần không biến bài toán thành PLS2.

### 8.2. Quy trình NIPALS cho một đích

Trong pipeline hiện tại, StandardScaler chuẩn hóa X; `PLSRegression(scale=False)` tâm hóa bên trong nhưng không chuẩn hóa phương sai y. Đặt `E0=Z−mean(Z)` và `f0=y−ȳ`. Ở mỗi thành phần k, dạng một đích có thể trình bày như sau:

1. Tìm hướng đầu vào liên hệ với phần y còn lại: `wk = normalize(Ekᵀfk)`.
2. Tính điểm thành phần cho các mẫu: `tk = Ekwk`.
3. Tính tải đầu vào `pk = Ekᵀtk/(tkᵀtk)` và tải đích `qk = fkᵀtk/(tkᵀtk)`.
4. Trừ phần đã biểu diễn, gọi là deflation: `Ek+1 = Ek−tkpkᵀ`; `fk+1 = fk−tkqk`.
5. Lặp đến số thành phần yêu cầu hoặc khi không còn hướng thông tin khả dụng.

Đây là công thức giải thích của specialization một đích; triển khai còn xử lý dấu hướng, sai số máy và trường hợp suy biến. Các vector có thể đổi dấu đồng thời mà không làm đổi dự đoán. Trong lần fit được chọn, ba vòng thành phần đều thực hiện một vòng power-method cho đích đơn.

Ghép các cột wk thành W, pk thành P, các qk thành q. Ma trận quay là `R=W(PᵀW)⁺`; với mẫu mới, `t=(z−mean(Z))R`, rồi `ŷ=ȳ+tq`. Ở đây W,P,R có kích thước 3×h, t có h phần tử và q có h phần tử; h là số thành phần.

Nguồn đúng phiên bản: [Cross decomposition, phần PLSRegression](https://scikit-learn.org/1.2/modules/cross_decomposition.html#plsregression) và [PLSRegression 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.cross_decomposition.PLSRegression.html). Giới hạn số thành phần của PLSRegression liên quan hạng đầu vào; việc chỉ có một đích không giới hạn mô hình này ở một thành phần.

### 8.3. Thành phần được chọn và ví dụ thật

Dự án so h=1,2,3 và giữ **h=3**. Trên `cal-0001`, PLS3 cho `409.76999638127205 mg/dL`, gần như cùng OLS. Điều đó phù hợp với việc giữ đủ hạng, không chứng minh có khả năng tách riêng glucose khỏi mọi chất gây nhiễu.

Với mẫu test `test-0001`, tính lại từ mô hình fit cho:

- `z ≈ [−0.8755466154, −0.8579089363, −0.8371430624]`.
- `t ≈ [−1.4734169580, 0.0234949667, −0.0130736355]`.
- `q ≈ [−13.2933429289, 2432.9823916511, 78.5229279072]`.
- Các tích `tkqk ≈ [19.5866369004, 57.1628403143, −1.0265801362] mg/dL`.
- `ȳ=416.8279431472 mg/dL`.
- `ŷ=416.8279431472+19.5866369004+57.1628403143−1.0265801362 ≈ 492.5508402257 mg/dL`.

Các số μ,s,R,q đến từ **197 mẫu fit có nhãn**, không từ datasheet. Cách tính đầy đủ đến từng phần tử được lưu ở [worked_pls_trace.json](../results/explanation/worked_pls_trace.json); tham chiếu test 450.39 mg/dL chỉ được dùng sau phép dự đoán để kiểm tra sai số.

### 8.4. Vì sao có thể gộp thành ba hệ số?

Chuẩn hóa, phép chiếu và hồi quy PLS đều tuyến tính/affine sau khi đã học tham số. Vì vậy toàn chuỗi gộp được thành:

`ŷ = b_raw + w850 A850 + w940 A940 + w1050 A1050`.

Nếu `βZ=Rq` thì `wraw,j=βZ,j/sj`; intercept tính từ ymean và toàn bộ các phép tâm hóa, gồm phần mean(Z) nội bộ gần 0 do làm tròn. Mã xuất b bằng `pipeline.predict(0)` và mỗi wj bằng `pipeline.predict(ej)−b`, rồi đối chiếu dự đoán với thư viện. Đây là cách lấy hệ số của một hàm affine đã học, không phải tạo mẫu glucose đo tại vector zero hoặc vector cơ sở.

## 9. Khoảng cách, kernel và thuật toán RBF-SVR

Với đầu vào đã chuẩn hóa z và support vector zi, kernel RBF là:

`K(z,zi)=exp(−γ||z−zi||²)`.

Kernel gần 1 khi hai điểm gần nhau và giảm khi khoảng cách tăng. Dự đoán là `ŷ=b+Σi diK(z,zi)`, trong đó di là hệ số đối ngẫu đã học. Support vectors là các điểm fit cần giữ để biểu diễn hàm dự đoán, không phải toàn bộ datasheet hoặc nhãn của mẫu test.

SVR tối ưu đồng thời độ phức tạp hàm và sai số vượt vùng ε, có dạng `½||w||²+CΣi(ξi+ξi*)` trong không gian kernel, với các ràng buộc phần dư hai phía. Hiểu ba tham số:

- **ε**: vùng sai số không bị phạt theo loss epsilon-insensitive, cùng đơn vị y. Không phải sai số đo được bảo đảm.
- **C**: mức đánh đổi phạt sai số so độ phức tạp; C lớn không bảo đảm test tốt hơn.
- **γ**: độ hẹp kernel trong không gian đầu vào đã chuẩn hóa; γ quá lớn có thể tạo hàm nhạy theo vùng hẹp.

Cấu hình tốt nhất của grid là **C=10, ε=10 mg/dL, γ=0.1**. Trên `cal-0001`, dự đoán là `423.37762524834045 mg/dL`, vẫn xa nhãn 180.156 mg/dL. Kernel phi tuyến không tự cung cấp tính chọn lọc hóa học. Khi ra xa dữ liệu, RBF có thể trở về gần intercept. Nguồn: [SVR 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.svm.SVR.html) và [SVM User Guide, SVR](https://scikit-learn.org/1.2/modules/svm.html#svr).

## 10. Thiết kế thực nghiệm số: chia tập, rò rỉ và lựa chọn mô hình

### 10.1. Ba vai trò dữ liệu

- **Fit:** 197 dòng, 42 nhóm thành phần; học scaler và hệ số.
- **Tune:** 76 dòng, 14 nhóm; so siêu tham số và thuật toán.
- **Test:** 120 dòng, 35 nhóm, tác giả nguồn pha riêng và đo ngày 5; đánh giá sau đóng băng.

Nguồn calibration tổng cộng 273 dòng/56 nhóm. `GroupShuffleSplit` với seed 20261030 chọn 25% số nhóm làm tune, không phải chính xác 25% số dòng. Các lần lặp cùng bộ năm nồng độ tham chiếu giữ cùng nhóm; giữa ba tập không có exact composition group giao nhau. Dùng nhãn thành phần để nhận diện nhóm không có nghĩa đưa nhãn đó thành biến dự đoán. Các ID nhóm mô tả sự giống thành phần theo file nguồn, không cung cấp thêm định danh độc lập của mọi lần pha.

Rò rỉ dữ liệu xảy ra nếu một mẫu lặp hoặc thông tin từ test tham gia hiệu chuẩn/lựa chọn. Ví dụ, chuẩn hóa bằng mean toàn bộ 393 dòng sẽ đưa thông tin test vào quá trình học; pipeline hiện tại chỉ lấy mean/scale từ fit. Fit/tune có thể cùng ngày 2–4, nên tune theo nhóm không tự trở thành kiểm định độc lập theo ngày. Nguồn phương pháp: [Grouped cross-validation 1.2.2](https://scikit-learn.org/1.2/modules/cross_validation.html#group-shuffle-split).

### 10.2. Siêu tham số và quy tắc quyết định

Hệ số hồi quy được học trong fit; siêu tham số như α, h, C, ε, γ được thử theo grid đã khai báo. Có 29 cấu hình: 1 OLS, 7 Ridge, 3 PLS và 18 SVR. Mọi cấu hình dùng cùng đầu vào, fit và tune. Chọn tốt nhất mỗi họ theo:

`Q = [RMSE + MAE + |Bias| + P90g(RMSEg)]/4`.

`RMSEg` là RMSE của từng nhóm thành phần tune; phân vị 90% lấy trên các giá trị nhóm, mỗi nhóm một giá trị. Q kết hợp độ lớn sai số, lệch có hướng và điều kiện nhóm khó hơn. Bốn trọng số bằng nhau là quy ước kỹ thuật của nghiên cứu, không được gọi tiêu chuẩn lâm sàng.

Trong các ứng viên có `Q≤1.05×Qmin`, ưu tiên payload float32 nhỏ nhất; tiếp theo Q và tên nếu còn hòa. PLS3 và OLS cùng payload 16 byte, Q chỉ khác khoảng `6×10⁻¹⁴ mg/dL`. Tên PLS được giữ theo phép so đã chạy; mức chênh này chỉ là làm tròn. Không đổi lựa chọn sau khi biết test để tạo câu chuyện thuật toán tốt hơn.

Sau lựa chọn, mô hình fit được giữ nguyên, không fit lại trên tune. `selected_model.json` và hash được ghi trước tính dự đoán test. Quy tắc và grid nằm ở [config/study.json](../config/study.json), tất cả điểm số ở [algorithm_comparison.csv](../results/reference_run/algorithm_comparison.csv).

### 10.3. Ví dụ chung cho bốn thuật toán

Mẫu tune `cal-0001` có đầu vào `[0.0199048519134521,0.0274149477481842,0.0245300531387329]`, nhãn `10 mmol/L=180.156 mg/dL`:

| Phương pháp | Tham số tốt nhất trong grid | Ước lượng mg/dL |
| --- | --- | ---: |
| OLS | Không có siêu tham số điều chuẩn | 409.76999638127245 |
| Ridge | α=0.001 | 409.83499614572725 |
| PLS1 | 3 thành phần | 409.76999638127205 |
| RBF-SVR | C=10, ε=10 mg/dL, γ=0.1 | 423.37762524834045 |

Ví dụ này được chọn theo thứ tự nguồn, thể hiện cả lỗi lớn, không dựa vào một mẫu dự đoán đẹp. Nó thuộc **tune**, không phải bằng chứng test độc lập. Toàn bộ phép tái tính và thông tin nguồn mẫu có ở [worked_pls_trace.json](../results/explanation/worked_pls_trace.json).

## 11. Chỉ số sai số, baseline và độ bất định

Đặt `ei=ŷi−yi`. MAE là `mean(|e|)`, RMSE là `sqrt(mean(e²))`, Bias là `mean(e)`. MAE mô tả độ lớn sai lệch trung bình; RMSE nhạy hơn với lỗi lớn; Bias cho biết xu hướng dự đoán cao/thấp. Bias gần 0 vẫn có thể đi kèm MAE lớn vì lỗi trái dấu triệt tiêu.

MARD là `100×mean(|ei|/yi)` **chỉ với yi>0**. Không chia cho nhãn 0, không thay 0 bằng epsilon. Có 33 mẫu test glucose=0 nên MARD dùng 87 mẫu dương, còn MAE/RMSE/Bias dùng đủ 120 mẫu.

Ví dụ thật `test-0001`: `ŷ=492.550840225668`, `y=450.39 mg/dL`. Sai số có dấu và tuyệt đối cùng bằng `42.16084022566804 mg/dL`; sai số tương đối bằng `9.360962771302212%`. Một mẫu này không đại diện độ chính xác toàn tập. Trên cả test, MAE≈227.37 mg/dL, RMSE≈275.49 mg/dL, Bias≈90.21 mg/dL và MARD≈48.89%.

Baseline luôn dự đoán `mean(yfit)=416.82794314720815 mg/dL`, không xem ba AU. Baseline giúp kiểm tra mô hình có thêm thông tin hữu ích so việc chỉ đoán trung bình hay không. Mô hình được chọn giảm RMSE test khoảng 4.47%, nhưng Bias và MARD xấu hơn baseline. Do đó chưa có bằng chứng đủ mạnh để sử dụng đo glucose thực tế. Các số chính xác ở [test_metrics.json](../results/reference_run/test_metrics.json).

Để khảo sát bất định lấy mẫu, bootstrap lấy lại **35 nhóm test với hoàn lại**, giữ nguyên mọi dòng lặp trong nhóm; tính lại chỉ số 1000 lần và lấy các phân vị 2.5%/97.5%. Khoảng này là khoảng có điều kiện trên mô hình đã cố định, hỗn hợp mẫu quan sát và một ngày test. Nó không bao gồm mọi bất định pha mẫu, lựa chọn mô hình, chuyển thiết bị, tương lai nhiều ngày hoặc người bệnh; không phải khoảng dự đoán cho từng mẫu. Kết quả ở [uncertainty.json](../results/reference_run/uncertainty.json).

## 12. Số học máy tính, tài nguyên, tái lập và phạm vi ứng dụng

### 12.1. Độ chính xác số học và độ chính xác dự đoán

Float64 và float32 biểu diễn số thực hữu hạn nên thứ tự nhân–cộng có thể tạo khác biệt làm tròn. PLS theo latent scores cho `492.55084022567576 mg/dL`, còn affine xuất cho `492.550840225668 mg/dL` ở cùng mẫu; chênh khoảng `8×10⁻¹² mg/dL`. Đó là sai khác tính toán rất nhỏ, hoàn toàn khác sai số dự đoán 42.16 mg/dL so nhãn của mẫu.

Trên toàn test, sai khác lớn nhất khi đổi phép suy luận affine float64 sang float32 khoảng `0.004992 mg/dL`. Giá trị này không làm sai số mô hình hàng trăm mg/dL biến mất và cũng chưa chứng minh kết quả giống trên mọi toolchain MCU. Cần kiểm tra port trên thiết bị.

### 12.2. Bộ nhớ và phép toán

OLS/Ridge/PLS sau khi gộp chỉ lưu ba trọng số và một intercept: `4 số×4 byte=16 byte` ở float32. Suy luận cần ba phép nhân, ba phép cộng; đây là payload tham số toán học, không phải Flash/RAM toàn chương trình. Còn phải tính mã, stack/heap, bộ đệm, giao tiếp và hàm biến đổi đầu vào.

SVR cần giữ support vectors, hệ số đối ngẫu, scaler, gamma và intercept. Với p=3, m support vectors, payload là `4[m(p+1)+2p+2] byte`; cấu hình tốt nhất có m=193 nên là 3120 byte. Suy luận còn cần khoảng cách và m hàm mũ. Không suy số mJ hoặc thời gian MCU trực tiếp từ lượng byte/MHz. [resources.json](../results/reference_run/resources.json) ghi payload và sai khác float32; [host_timings.csv](../results/reference_run/host_timings.csv) chỉ đo Python trên máy tính theo lô.

### 12.3. Khả năng tái lập

Seed cố định làm phép chia nhóm/bootstrapping có thể thực hiện lại. Phiên bản thư viện, thứ tự ba đặc trưng, đơn vị, ID fit, hệ số, SHA256 dữ liệu và mô hình cho biết chính xác phép tính đã sử dụng. Hash kiểm tra tính toàn vẹn tệp, không chứng nhận mô hình đúng về mặt hóa học. Kiểm thử đối chiếu thư viện, Jacobian và thay nhãn test không đổi lựa chọn giúp phát hiện lỗi triển khai hoặc rò rỉ, không thay kiểm chứng thực nghiệm.

Do Q PLS/OLS gần bằng nhau tới mức làm tròn, khác BLAS/CPU có thể đổi thứ tự tên dù dự đoán tương đương. Giữ nguyên artifact đóng băng của lần nghiên cứu; không gán ý nghĩa khoa học cho sự đảo thứ tự này. Hướng dẫn đầy đủ ở [REPRODUCIBILITY.md](REPRODUCIBILITY.md).

### 12.4. Điều kiện để nồng độ ước lượng có ý nghĩa thực tế

Phải có đầu vào đo hợp lệ theo cùng biểu diễn/thiết bị hiệu chuẩn, cặp mẫu chuẩn có nhãn và bất định rõ ràng, miền nồng độ/điều kiện bao phủ mục tiêu sử dụng, cùng test độc lập phù hợp. Chưa có các điều kiện chuyển thiết bị này, các số mg/dL hiện tại chỉ là đầu ra mô hình tham chiếu có thể kiểm chứng sai số.

Không thể thay ba AU trong công thức bằng volt hoặc ADC count rồi vẫn gọi kết quả là glucose đã hiệu chuẩn. Những việc cần thực hiện khi có thiết bị nằm ở [HARDWARE_READINESS.md](HARDWARE_READINESS.md). Bản triển khai không quay lại xây pipeline thu nhận giả lập, lọc nhiễu hoặc ngưỡng loại mẫu đã được loại khỏi phạm vi.
