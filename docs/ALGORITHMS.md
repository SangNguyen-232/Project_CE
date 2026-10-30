# Phân tích bốn phương pháp ước lượng glucose

Tài liệu này mô tả phương pháp thực thi hiện hành và các giới hạn diễn giải. Các bổ sung đã được thiết kế sau khi test từng được xem, nên nghiên cứu mang phạm vi hồi cứu/thăm dò, không phải đăng ký trước. Các giá trị đo tham chiếu là phổ dung dịch từ thiết bị của tác giả bộ dữ liệu, không phải dữ liệu đo bằng Yolo UNO/OPT101. Mục tiêu là kiểm tra năng lực dự đoán từ ba đặc trưng tại 850, 940 và 1050 nm, sau đó đánh giá điều kiện chuyển sang phần cứng trong Proposal.

## 1. Bài toán và cơ sở hiệu chuẩn

Đặt `x = [A850, A940, A1050]` và `y` là nồng độ glucose tham chiếu, đơn vị mg/dL. Phổ nguồn được giữ nguyên theo quy ước độ hấp thụ của kho dữ liệu; không giả định các số này là điện áp của OPT101. Phép đổi đơn vị dùng `y_mg_dL = 18.0156 × y_mmol_L`. Ba đặc trưng là giá trị ở các cột bước sóng có thật; không nội suy nhãn và không tạo phổ giả để làm đẹp độ chính xác.

Với phép đo quang đơn sắc lý tưởng, độ hấp thụ thập phân `A10 = log10(I0/I) = εcl`. Quan hệ này giải thích vì sao hiệu chuẩn tuyến tính là ứng viên có cơ sở, nhưng không cung cấp sẵn hệ số glucose tại ba bước sóng. Trong hỗn hợp, gần đúng `Aλ = l Σk ελk ck + nềnλ`; nước, chất gây nhiễu, nhiệt độ và cơ cấu quang đều có thể thay đổi quan hệ. Ba số đo không xác định duy nhất glucose cùng nhiều chất chưa biết. Vì vậy bốn phương pháp dưới đây đều cần dữ liệu ghép cặp quang–nồng độ để học hiệu chuẩn; đây là mô hình thực nghiệm, không phải phép đảo Beer–Lambert đã biết `ε`.

Đối với LED có phổ phát hữu hạn, detector đo xấp xỉ tích phân `Sλ = ∫ Eλ(ν) R(ν) T(ν) dν`, trong đó `Eλ` là phổ LED, `R` là đáp ứng detector, `T` là độ truyền qua. Giá trị hấp thụ tại một bước sóng của máy quang phổ không đồng nhất với `−log10(Smẫu/Strắng)` của LED băng rộng. Chưa đủ hàm truyền để chuyển bộ dữ liệu thành dữ liệu phần cứng Proposal.

Nguồn định nghĩa: [IUPAC, Beer–Lambert law](https://goldbook.iupac.org/terms/view/B00626). Datasheet là ràng buộc phần cứng, không phải hệ số hấp thụ glucose.

## 2. OLS đa biến — hiệu chuẩn affine

Mô hình `ŷ = b + xᵀw`; hiệu chuẩn tối thiểu hóa `Σi(yi − b − xiᵀw)²`. Với ma trận thiết kế `D=[1,X]`, nghiệm tổng quát là `θ=D⁺y`; dùng phân rã số ổn định thay vì tính trực tiếp nghịch đảo. Trong triển khai, đặc trưng có thể được chuẩn hóa từ tập fit rồi quy đổi hệ số về tọa độ đầu vào ban đầu. OLS không có siêu tham số điều chuẩn.

Ưu điểm là mô hình minh bạch, cung cấp trực tiếp mg/dL, rất gọn, phù hợp MCU. Nhược điểm là hệ số dễ biến động khi các kênh gần đồng tuyến; giả thuyết tuyến tính có thể không đủ với hỗn hợp và nhiệt độ. Cần đủ mẫu chuẩn độc lập bao phủ dải nồng độ và điều kiện dự định sử dụng. Hiệu chuẩn đạt sai số thấp trong một ngày không đảm bảo áp dụng ngày khác.

Với `n` mẫu, `p=3`, chi phí fit dense thông thường ở mức `O(np²+p³)`; suy luận affine `O(p)`, gồm ba phép nhân và ba phép cộng khi khởi tạo tích lũy bằng `b`. Payload hệ số float32 là `(p+1)×4=16 byte`; chưa tính mã chương trình, stack, bộ chuyển đổi đặc trưng và hệ thống vận hành. Không cần chạy huấn luyện trên ESP32-S3.

Nguồn triển khai: [LinearRegression 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.linear_model.LinearRegression.html), phần objective, `fit_intercept`, `coef_`, `rank_`, `singular_` và Notes. Đây là tài liệu phương pháp, không phải bằng chứng hiệu năng glucose.

## 3. Ridge — hiệu chuẩn affine có điều chuẩn L2

Đặt `zij=(xij−μj)/sj`, trong đó `μ,s` chỉ ước lượng từ tập fit. Ridge tối thiểu hóa `||y−b−Zw||²₂ + α||w||²₂`; intercept không bị phạt. `α>0` hạn chế hệ số lớn. Tăng `α` có thể giảm độ nhạy đối với nhiễu đặc trưng nhưng tăng Bias; không có bảo đảm luôn chính xác hơn OLS. Cùng `α` nhưng thay quy mô đặc trưng hoặc số mẫu sẽ thay ý nghĩa điều chuẩn, do đó phải lưu toàn bộ cách chuẩn hóa và phiên bản thư viện.

Ridge phù hợp khi ba kênh có quan hệ gần đồng tuyến và dữ liệu hạn chế. Đổi lại, mức điều chuẩn cần được chọn trên tune; các yếu tố quang mới hoặc ngoài miền hiệu chuẩn vẫn có thể gây sai lệch lớn. Nghiệm trên dữ liệu đã tâm hóa có dạng `(ZᵀZ+αI)⁻¹Zᵀy`; mã dùng solver SVD để tránh diễn giải đây là phép nghịch đảo thực thi bắt buộc.

Độ phức tạp fit tương tự OLS với `p` nhỏ. Khi gộp `μ,s` vào hệ số, `w_raw,j=w_j/sj`, `b_raw=b−Σj(w_j μj/sj)`, suy luận và payload bằng OLS: 16 byte hệ số float32. Điều chuẩn được thực hiện lúc fit, không tạo thêm phép toán trong suy luận affine cuối cùng. Tiết kiệm năng lượng chỉ có thể suy luận tương đối từ lượng phép toán; chưa có số mJ hoặc thời gian MCU đo thật.

Nguồn: [Ridge 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.linear_model.Ridge.html), objective và solver; [StandardScaler 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.preprocessing.StandardScaler.html), thống kê chỉ học trên tập huấn luyện.

## 4. PLS1 — hồi quy bình phương tối thiểu riêng phần

PLS tìm các hướng tiềm ẩn liên hệ với glucose thay vì chỉ giữ phương sai lớn của `X`. Với `Xc` đã tâm hóa/chuẩn hóa và một nhãn glucose, phép chiếu có thể biểu diễn `T=Xc R`; mô hình cuối cùng `ŷ=ȳ+Tq = ȳ+Xc Rq`. Các thành phần được trích xuất và deflate tuần tự. Triển khai dùng `StandardScaler` học trên fit rồi `PLSRegression(scale=False)`: chuẩn hóa `X` bên ngoài, tâm hóa nội bộ và không chuẩn hóa `Y` về phương sai 1. Giữ ít thành phần tạo một dạng hạn chế mô hình và có thể giảm ảnh hưởng đồng tuyến, nhưng cũng có thể bỏ mất tín hiệu yếu liên quan glucose.

Đây là **PLS1 vì chỉ có một biến đích**, kể cả khi chọn hai hoặc ba thành phần; PLS2 là trường hợp nhiều biến đích. Số thành phần được đánh giá trên tune và không vượt hạng dữ liệu. Với chỉ ba kênh, không giả định giảm chiều luôn có lợi; giữ đủ hạng có thể gần nghiệm OLS. Hiệu chuẩn vẫn cần chuẩn nồng độ, cùng ma trận dung dịch và điều kiện quang thích hợp.

Chi phí fit NIPALS phụ thuộc số thành phần `h` và số vòng lặp `k`, xấp xỉ `O(knph)` cho trường hợp một đích; bộ nhớ fit giữ dữ liệu và các ma trận chiếu. Sau khi gộp phép biến đổi, mô hình là affine với payload 16 byte và suy luận `O(p)`. Khi xuất hệ số phải giữ đúng centering/scaling của toàn chuỗi biến đổi. Kiểm chứng xuất mô hình bằng so sánh dự đoán với thư viện, không chỉ so hình dạng `coef_`.

Nguồn: [PLSRegression 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.cross_decomposition.PLSRegression.html), `scale`, trọng số, phép quay và số vòng lặp; [Cross decomposition](https://scikit-learn.org/1.2/modules/cross_decomposition.html), quan hệ hiệp phương sai và dự đoán.

## 5. RBF-SVR — hồi quy phi tuyến có vùng ε

Chuẩn hóa đầu vào theo tập fit rồi dùng `K(z,zi)=exp(−γ||z−zi||²)`. Hàm ước lượng là `ŷ=b+Σs ds K(z,zs)`, với `ds=αs−αs*` và tổng chạy trên các support vector. Bài toán tối ưu phạt độ lớn hàm và sai số vượt vùng `ε`: `½||w||²+CΣi(ξi+ξi*)`, dưới ràng buộc sai lệch hai phía nằm trong `ε` cộng biến slack. `C`, `ε` và `γ` phải được lưu cùng các support vector.

SVR có thể mô tả phi tuyến trong miền đã quan sát và giảm tác động của sai số nằm trong vùng `ε`; không tự biết vật lý quang học hoặc độ đúng của nhãn. Nó nhạy với quy mô đặc trưng và siêu tham số. Ngoại suy RBF có thể quay về gần intercept; giá trị dương có vẻ hợp lý vẫn có thể chỉ gần trung bình tập fit. Cần so sánh với baseline luôn dự đoán trung bình.

Chi phí fit LIBSVM tăng hơn bậc hai theo `n` theo tài liệu thư viện. Suy luận cần `O(mp)` phép toán và `m` hàm mũ, với `m` là số support vector. Payload float32 trực tiếp, kể cả scaler, là `4[m(p+1)+2p+2] byte` (support vectors, hệ số đối ngẫu, mean, scale, gamma, intercept). Đây là ước tính dữ liệu mô hình, không phải RAM/Flash toàn chương trình. Cần port hàm suy luận và đo MCU; Python/scikit-learn không được coi là firmware.

Nguồn: [SVR 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.svm.SVR.html), support vectors, `gamma`, `C`, `epsilon`, chi phí fit; [SVM User Guide, SVR](https://scikit-learn.org/1.2/modules/svm.html#svr), công thức primal/dual.

## 6. Thiết kế so sánh có thể kiểm tra

Bốn ứng viên chính dùng cùng ba đầu vào và cùng nhãn. Nồng độ các chất gây nhiễu không được làm predictor. OLS có nhiệt độ là ứng viên bổ sung thăm dò, dùng cùng split và nhãn; median nhiệt độ thiếu chỉ học từ fit. PLS toàn phổ là đối chứng riêng và không tham gia lựa chọn bốn họ ba kênh. Chuẩn hóa đặc trưng là một phần hiệu chuẩn số học, không phải bộ lọc tín hiệu hoặc quy tắc loại mẫu.

Tập nguồn calibration được chia theo **nhóm thành phần** thành fit và tune; các phép đo lặp cùng hỗn hợp được giữ trong cùng nhóm. Tập nguồn validation dành riêng làm test; kiểm tra và ghi lại giao nhóm với calibration. Nếu các thành phần giống nhau giữa hai tệp, cần mô tả đây là đánh giá lặp/ngày khác chứ không được gọi thành phần chưa từng thấy. Tách theo cuvette đơn thuần không đủ vì cuvette được tái sử dụng cho nhiều hỗn hợp. Nguồn phương pháp: [scikit-learn, cross-validation với dữ liệu có nhóm](https://scikit-learn.org/1.2/modules/cross_validation.html#group-shuffle-split).

Trình tự trong mỗi lần chạy: đọc cấu hình → fit từng ứng viên → chọn siêu tham số/đại diện bằng tune → đóng băng các mô hình và mã băm → tính ước lượng test → báo cáo. Các mô hình không học nhãn test; việc này không đồng nghĩa tập test chưa từng được nhà nghiên cứu xem trước các sửa đổi. Lần thực thi này giữ nguyên mô hình học từ **fit**: không refit trên tune hoặc test. Không dùng kết quả test để chọn lại ứng viên. Một tập tune nhỏ không thay thế xác thực nhiều ngày.

Grid cố định trong `config/study.json`: OLS không grid; Ridge `α∈{0.001,0.01,0.1,1,10,100,1000}`; PLS `h∈{1,2,3}` trong hạng cho phép; RBF-SVR `C∈{10,100,1000}`, `ε∈{1,10}` mg/dL, `γ∈{scale,0.1,1}`. Với `gamma=scale`, thư viện dùng `1/(p × Var(Z))` trên dữ liệu fit sau chuẩn hóa. Đây là lựa chọn thăm dò có giới hạn, không phải tối ưu toàn cục hoặc giá trị sinh học.

Quy tắc hiện hành được lưu trong `config/study.json`; dung sai hòa là sửa đổi sau phản biện khi test đã từng được xem, không phải bằng chứng đăng ký trước. Với mỗi nhóm thành phần `g` trong tune, tính `RMSE_g`; lấy phân vị 90% giữa các nhóm (mỗi nhóm một giá trị). Đặt

`Q = (RMSE + MAE + |Bias| + percentile90_g(RMSE_g))/4`.

Trong mỗi họ, chọn siêu tham số có `Q` nhỏ nhất; sau đó lấy ứng viên tốt nhất của mỗi họ. Tạo tập gần tốt nhất `Q ≤ 1.05 × min(Q)` với dung sai nhỏ theo cấu hình; ưu tiên payload float32 nhỏ nhất. Trong nhóm cùng payload, xem Q là hòa khi chênh lệch không quá `atol + rtol×|Qmin|`, rồi ưu tiên ít siêu tham số và tên. Giá trị hiện hành là `atol=1e-8 mg/dL`, `rtol=1e-10`. Nhờ đó OLS và PLS3 được nhìn nhận như hòa số học; OLS là triển khai đại diện gọn của họ affine. Quy tắc luôn có ít nhất một ứng viên hữu hạn. `Q` dùng cùng đơn vị mg/dL, kết hợp sai số tổng, sai lệch có hướng và điều kiện nhóm khó hơn. Bốn trọng số bằng nhau và biên 5% là **quy ước đánh đổi kỹ thuật**, không phải chuẩn xác nhận khoa học hay lâm sàng. Payload affine chỉ tính các hệ số gộp; payload SVR tính cả scaler và support vectors. RAM/Flash toàn chương trình, điều kiện hiệu chuẩn và chuyển miền được đánh giá trong báo cáo khả thi, không được giả lập thành số đo để đưa vào điểm.

Baseline dự đoán hằng `mean(y_fit)` được tính các chỉ số test và dùng cho so cặp bootstrap; baseline không thuộc bốn ứng viên. Nếu mô hình được chọn không vượt baseline trên test, quyết định vẫn được giữ để tránh dùng test chọn lại nhưng kết luận phải nêu rõ bằng chứng dự đoán còn yếu. Không dùng kết quả test để đổi biên gần tốt nhất, dung sai hoặc cấu hình; thay đổi phương pháp cần được ghi rõ là thăm dò mới. Mô hình chỉ được đề xuất tạm thời nếu chưa vượt baseline trên đánh giá độc lập hoặc chưa có dữ liệu phần cứng tương ứng. Không dùng runtime Python trên máy tính để suy thời gian ESP32-S3; không suy số năng lượng từ MHz.

## 7. Chỉ số, độ bất định và trường hợp không hợp lý

Với `ei=ŷi−yi`, `MAE=mean(|e|)`, `RMSE=sqrt(mean(e²))`, `Bias=mean(e)`. `MARD=100 mean(|ei|/yi)` chỉ tính trên `yi>0`; xuất cả số mẫu hợp lệ và số mẫu có tham chiếu 0. Không thay 0 bằng epsilon để làm MARD có vẻ xác định. MARD ở nồng độ rất thấp có thể tăng mạnh, cần đọc cùng MAE/RMSE và phạm vi nồng độ. Các chỉ số này mô tả tập tham chiếu; không chứng minh độ chính xác lâm sàng.

Không cắt dự đoán âm về 0 và không loại mẫu sai số lớn sau khi nhìn nhãn. Lưu dự đoán thô, báo số dự đoán âm và ngoài phạm vi hiệu chuẩn như giới hạn mô hình. Trạng thái diễn giải đầu ra không phải pipeline kiểm soát chất lượng tín hiệu đã bị loại khỏi phạm vi.

Đánh giá ổn định bằng sai số theo nhóm thành phần/ngày/điều kiện có thật; không tạo số đo nhiệt độ giả. Trong ứng viên nhiệt độ, giá trị thay thế median fit được ghi rõ bằng cờ imputation, không được mô tả là nhiệt độ đã đo. Khoảng tin cậy bootstrap nên lấy lại **nhóm** cùng các lần lặp thay vì lấy độc lập từng dòng. Khoảng percentile 95% mô tả bất định lấy mẫu có điều kiện trên mô hình đã đóng băng và số nhóm của dataset; không bao gồm độ bất định pha mẫu, chuyển thiết bị, chọn mô hình, nhiệt độ chưa đo hay độ bất định trên người. Một ngày test không cung cấp ước lượng tin cậy độ trôi giữa nhiều ngày.

## 8. Điều kiện đưa lên phần cứng

Mô hình tuyến tính là mục tiêu port đơn giản nhất vì gộp được còn ba hệ số và intercept; SVR đòi hỏi lưu toàn bộ support vectors và tính hàm mũ. Cả bốn cần hiệu chuẩn lại với tín hiệu của ba LED thực, đáp ứng OPT101, ADS1115, chiều dài cuvette, mẫu chuẩn và điều kiện nhiệt/ánh sáng đã ghi nhận. TMP117 và TSL2591 không trực tiếp đo glucose và không thay thế nhãn tham chiếu.

Đầu vào từ phần cứng chỉ được dùng sau khi định nghĩa và kiểm chứng cùng biểu diễn quang như hiệu chuẩn. Không dùng trực tiếp hệ số học từ AU của máy quang phổ lên ADC count hoặc điện áp. LED thứ ba và MOSFET chưa có mã linh kiện nên chưa thể khẳng định BOM hoàn chỉnh; độ phân giải 16 bit không quy đổi thành mg/dL khi chưa biết độ nhạy hệ thống. Đề xuất thuật toán trong nghiên cứu này là quyết định phần mềm trên dữ liệu tham chiếu, không xác nhận thiết bị đo đường huyết.

## 9. Quyết định và đánh giá hiện hành

Lần thực thi hiện hành chọn **OLS làm đại diện họ affine ba kênh**, với dung sai hòa đã ghi trong cấu hình. PLS1 đủ ba thành phần gần tương đương OLS; chênh số lẻ không phải bằng chứng PLS tốt hơn. Các cấu hình tốt nhất từng họ đều được đóng băng rồi xuất đủ 120 dự đoán test, sai số, bootstrap nhóm và ví dụ tính trong [results/run](../results/run/REPORT.vi.md). Không cần kết quả hoặc mô hình lịch sử để chạy.

So cặp dùng cùng các nhóm bootstrap cho mô hình và baseline, với `Δ=metric(model)−metric(baseline)`; giá trị âm ưu tiên mô hình. Khoảng ΔRMSE của PLS hiện chứa 0, nên cải thiện RMSE khoảng 4.47% chưa xác lập ích lợi theo so sánh có điều kiện này. Không suy kiểm định từ việc khoảng RMSE biên riêng lẻ trùm một giá trị baseline. Nhiều phép so sánh và chọn mô hình chưa được bao gồm trong khoảng này.

## 10. Hai phân tích bổ sung

**OLS_temperature** dùng `[a850,a940,a1050,temperature_c]`. SimpleImputer(median), StandardScaler và OLS chỉ học fit; đầu vào quang phải hữu hạn và chỉ nhiệt độ thiếu được điền bằng median fit. Cờ imputation và ô nguồn được giữ trong CSV. Năm hệ số affine float32 cần 20 byte; thêm median cần 4 byte, tổng payload 24 byte. Nhiệt độ là metadata của nguồn, chưa phải TMP117; nguồn không có dữ liệu TSL2591 hoặc LED-off để thêm vào mô hình. [SimpleImputer 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.impute.SimpleImputer.html).

**PLS toàn phổ** dùng 4200 cột 400–2499.5 nm và cùng split, scaler học fit. Grid số thành phần được chọn bằng tune Q, sau đó freeze trước tính test. Đây chỉ là đối chứng thông tin phổ rộng; không tham gia lựa chọn bốn ứng viên ba kênh và không thay linh kiện. Bài báo gốc dùng giảm trọng số các vùng phổ và CV khác, nên phép kiểm hiện tại không phải tái lập nguyên phương pháp hoặc sai số bài báo. Kết quả và giới hạn được lưu trong [full_spectrum/summary.json](../results/run/full_spectrum/summary.json).

Cả hai được yêu cầu sau khi test đã được xem; các khoảng và kết quả là hồi cứu/thăm dò. Sai số còn lớn, dải 70–180 mg/dL chỉ có 3 dòng/1 nhóm, chưa có dữ liệu hiệu chuẩn trên phần cứng. Chưa có bằng chứng đủ rằng ba kênh tạo dự đoán glucose hữu ích; cũng chưa chứng minh các kênh hoàn toàn không có thông tin glucose. Khi dữ liệu hoặc cấu hình thay đổi phải chạy lại và đọc kết luận của chính bộ kết quả mới.
