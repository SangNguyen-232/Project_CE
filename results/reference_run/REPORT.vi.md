# Báo cáo thực thi nghiên cứu glucose

## Kết luận và mức bằng chứng

Thuật toán được lựa chọn và **được áp dụng nguyên vẹn ở bước ước lượng cuối cùng** là **pls**, tham số `{'n_components': 3}`. Trạng thái: **đề xuất tạm thời trên dữ liệu tham chiếu**. Quyết định dựa trên sai số, Bias, độ ổn định nhóm trên tune và chi phí lưu mô hình; không sử dụng test để lựa chọn. Không có thiết bị thực tế được vận hành trong nghiên cứu này.

Mô hình có RMSE test thấp hơn baseline hằng.

Nguồn mẫu: [Fuglerud, DataverseNO V2.1, DOI 10.18710/NSHFAK](https://doi.org/10.18710/NSHFAK), CC0. Đây là phổ đo thực nghiệm bên ngoài trên dung dịch glucose cùng các chất gây nhiễu trong PBS, không phải dữ liệu đo của linh kiện Proposal và không phải đường huyết người. Ba giá trị tại 850/940/1050 nm được trích trực tiếp; không tạo phổ hoặc nồng độ giả. Phép đổi nhãn: `mg/dL = mmol/L × 18.0156`.

## Tách dữ liệu và quyết định

fit: 197 dòng/42 nhóm, tune: 76 dòng/14 nhóm, test: 120 dòng/35 nhóm. Các lần lặp cùng bộ năm nồng độ tham chiếu luôn nằm cùng nhóm; nhóm giữa ba phần không giao nhau. Tập test nguồn được pha riêng, đo ngày 5; fit/tune từ ngày 2–4. Các ngày fit/tune có thể trùng nên tune không phải đánh giá độc lập theo ngày. ID cuvette là dụng cụ tái sử dụng, không được xem như ID mẫu pha độc lập.

Chuẩn hóa chỉ fit trên fit. Grid cố định và chính sách nằm ở `selection_policy.json`; danh sách mọi cấu hình nằm ở `all_tuning_candidates.csv`. Không refit trên tune sau lựa chọn. `selected_model.json` và SHA256 đóng băng trước khi tính dự đoán test; tất cả dòng kết quả mang cùng mã mô hình `5c6eaf875665abaa4d014ccea35422bf24d1878b1c212678a7f7ddae1841ea39`.

`Q=(RMSE+MAE+|Bias|+P90(RMSE nhóm))/4`; trong vùng Q không quá 5% tốt nhất, ưu tiên payload float32 nhỏ hơn, tiếp theo Q và tên. Đây là quy ước đánh đổi kỹ thuật, không phải chuẩn y khoa. Độ nhạy quy tắc 0%/5%/10% nằm ở `decision.json`; không dùng để chọn lại từ test.

| Ứng viên | Tham số | MAE mg/dL | RMSE mg/dL | Bias mg/dL | P90 nhóm mg/dL | Q mg/dL | Payload byte |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ols | `{}` | 281.2220 | 310.5999 | 30.9758 | 437.8730 | 265.1677 | 16 |
| ridge | `{"alpha": 0.001}` | 281.2713 | 310.6180 | 30.9643 | 437.9435 | 265.1993 | 16 |
| pls | `{"n_components": 3}` | 281.2220 | 310.5999 | 30.9758 | 437.8730 | 265.1677 | 16 |
| svr_rbf | `{"C": 10.0, "epsilon": 10.0, "gamma": 0.1}` | 317.8485 | 339.8132 | 40.0465 | 471.9043 | 292.4031 | 3120 |

Ứng viên đủ điều kiện gần tốt nhất: `['ols:{}', 'ridge:{"alpha": 0.001}', 'pls:{"n_components": 3}']`. Baseline dự đoán mean(fit)=416.827943 mg/dL, Q tune=290.278664 mg/dL. So sánh với baseline là chẩn đoán thông tin glucose; không thay baseline thành kết quả đo.

![So sánh trên tune](comparison.png)

## Giá trị glucose trên test độc lập

Áp dụng chính mô hình đã đóng băng cho 120 dòng test, lưu đầy đủ trong `glucose_estimates.csv` và `.json`. Không có bước cắt giá trị âm hoặc bỏ mẫu sai số lớn. MAE = **227.365972 mg/dL**; RMSE = **275.488551 mg/dL**; Bias (`ước lượng−tham chiếu`) = **90.208310 mg/dL**. MARD = **48.892311%**, chỉ trên 87 tham chiếu dương; 33 tham chiếu bằng 0 không có sai số tương đối. Có 0 giá trị dự đoán âm, được giữ để đánh giá giới hạn mô hình.

Baseline test: MAE=232.604719, RMSE=288.386562, Bias=63.433930 mg/dL. MARD có thể bị chi phối bởi mẫu nồng độ thấp, không đọc riêng lẻ. Không diễn giải chỉ số là đạt chuẩn đo đường huyết.

Với cấu hình công bố, PLS giữ đủ ba thành phần và OLS có sai số tune gần như trùng nhau (chênh Q cỡ sai số số thực). Tên PLS được giữ theo quy tắc đã chạy; không có bằng chứng PLS ưu việt hơn OLS. `calibration_diagnostics.json` lưu hạng, trị riêng suy biến, tương quan và chênh dự đoán OLS–PLS trên tune. RMSE test giảm khoảng `4.47%` so với baseline, trong khi Bias và MARD của mô hình công bố còn lớn hơn baseline. Xu hướng trên biểu đồ là dự đoán bị kéo về vùng giữa: quá cao ở nồng độ thấp, quá thấp ở nồng độ cao. Mức cải thiện hiện tại còn hạn chế và chưa hỗ trợ ứng dụng đo thực tế.

`test_composition_metrics.csv` và `test_condition_metrics.csv` ghi sai số theo thành phần, ngày, cuvette, chất gây nhiễu và dải nồng độ có thật. Chỉ có một ngày test nên chưa kiểm chứng độ trôi nhiều ngày. `uncertainty.json` chứa khoảng percentile 95% từ 1.000 lần bootstrap toàn nhóm thành phần với seed cố định: chỉ mô tả biến thiên lấy mẫu trong ngày test và mô hình đã cố định, chưa bao gồm bất định pha mẫu, lựa chọn mô hình hoặc chuyển phần cứng. Không có chứng nhận bất định glucose cho từng mẫu.

![Ước lượng và phần dư trên test](glucose_test.png)

## Ví dụ tính từng bước — dòng test đầu tiên

Mẫu `test-0001`, `ValidationData.txt`, dòng nguồn 2 (đánh số gồm header). Mẫu được chọn theo thứ tự nguồn, không dựa vào sai số.

1. Đọc đầu vào AU theo thứ tự `[850,940,1050] nm`: `[0.019665002822876, 0.0270817577838898, 0.0243116617202759]`. Giữ quy ước logarithm nguồn chưa xác định cơ số; không chuyển thành điện áp.
2. Hệ số theo đúng thứ tự đầu vào: `[-519899.4158648426, -701897.0959287923, 1262786.0037778006]`; intercept = `-975.444686966` mg/dL.
3. Tích từng kênh: `[-10223.823480593714, -19008.607141159217, 30700.42614894493]` mg/dL; tổng = `1467.99552719` mg/dL.
4. `g_hat = intercept + tổng tích = 492.550840226` mg/dL.
5. Tham chiếu `25 mmol/L × 18.0156 = 450.39 mg/dL`. Sai số có dấu `42.1608402257`, sai số tuyệt đối `42.1608402257` mg/dL.

Các hệ số và phép tính đầy đủ có thể đọc máy trong `selected_model.json` và `worked_example.json`; cùng hàm `predict_export` tạo mọi giá trị trong tập kết quả.

## Ràng buộc datasheet và khả năng triển khai

Xem [phân tích phần cứng](../../docs/HARDWARE.md), [thuật toán](../../docs/ALGORITHMS.md), [nguồn dữ liệu](../../docs/DATASET.md). ADS1115 ở PGA ±2.048 V có `q=2×2.048/65536=62.5 µV`. Với giả định riêng `A10=log10(Vblank/Vsample)` và lượng tử hóa độc lập ±q/2, `σA=q/√12/ln(10)×√(1/Vblank²+1/Vsample²)`; `σg=√(JΣAJᵀ)`. Bảng `quantization_scenario.csv` là tính toán điều kiện tại điện áp giả định, **không phải điện áp đo của dataset**. Chưa xác minh cơ số logarithm nguồn nên biểu đồ chỉ áp dụng nếu Jacobian dùng cùng đơn vị hấp thụ thập phân. Không suy ra giới hạn phát hiện glucose của thiết bị từ biểu đồ này.

![Kịch bản độ nhạy lượng tử hóa](quantization_scenario.png)

Payload toán học float32 của mô hình đã chọn: **16 byte**; độ phức tạp suy luận `O(3) multiply-add; 3 multiplications + 3 additions`. Sai khác lớn nhất giữa phép tính float32 và float64 trên test: `0.00499191269` mg/dL. Đây không phải số RAM/Flash toàn firmware. `host_timings.csv` đo Python theo lô trên máy chủ, chưa đo độ trễ MCU hay năng lượng. ESP32-S3 có khả năng số học phù hợp, nhưng phải port, đo chu kỳ, RAM stack/heap và năng lượng trên board cụ thể trước kết luận.

Các thông số phụ thuộc phần cứng gồm phổ phát/độ rộng dải của LED, đáp ứng OPT101 theo bước sóng, độ lợi/offset/headroom analog, LSB/PGA ADC, nhiệt độ mẫu, hình học và chiều dài cuvette. LED≈1050 nm cùng MOSFET chưa chốt mã; không thể tạo datasheet giả. VSLY5850 có góc nửa cường độ ±3° theo datasheet, khác Proposal; giới hạn swing OPT101 không phải ngưỡng bão hòa cứng 2.0 V. TMP117/TSL2591 cung cấp điều kiện, không cung cấp nồng độ glucose.

## Điều kiện còn thiếu và kết luận ứng dụng

Nghiên cứu đã tạo được các giá trị ước lượng mg/dL từ dữ liệu tham chiếu bằng mô hình đã chọn; các giá trị là đầu ra mô hình có kiểm chứng sai số, không phải phép đo glucose mới bằng phần cứng. Chưa có hiệu chuẩn chuyển thiết bị, phổ LED/detector đầy đủ, đo lặp nhiều ngày trên board, mẫu chuẩn có bất định định lượng hoặc dữ liệu người. Ba điểm phổ không tương đương tích phân phổ của ba LED; hệ số này không được áp thẳng lên ADC count/điện áp. Cần hiệu chuẩn lại và đánh giá độc lập trên phần cứng trước ứng dụng.

Các bước xác minh được liệt kê ở [HARDWARE_READINESS.md](../../docs/HARDWARE_READINESS.md). Quy trình chạy lại và kiểm chứng ở [REPRODUCIBILITY.md](../../docs/REPRODUCIBILITY.md). Pipeline thu nhận/mô phỏng tín hiệu, bộ lọc nhiễu và quy tắc loại mẫu không thuộc bản triển khai này.
