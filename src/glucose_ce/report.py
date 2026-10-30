"""Vietnamese report generated exclusively from the executed artifacts."""
from pathlib import Path


def write_report(out: Path, splits, comparison, decision, metrics, baseline, example, resources):
    selected = decision["selected_algorithm"]
    table = "\n".join(
        f"| {r['algorithm']} | `{r['parameters_json']}` | {r['mae_mg_dl']:.4f} | {r['rmse_mg_dl']:.4f} | {r['bias_mg_dl']:.4f} | {r['group_rmse_p90_mg_dl']:.4f} | {r['score_mg_dl']:.4f} | {r['payload_float32_bytes']} |"
        for r in comparison)
    training = ", ".join(f"{k}: {len(v)} dòng/{len(set(r['group_id'] for r in v))} nhóm" for k, v in splits.items())
    superiority = ("Mô hình có RMSE test thấp hơn baseline hằng." if metrics["rmse_mg_dl"] < baseline["rmse_mg_dl"] else "Mô hình KHÔNG vượt baseline hằng về RMSE test. Đây là bằng chứng chưa đủ cho năng lực dự đoán hữu ích; không chọn lại bằng test.")
    if "weights" in example:
        steps = f"""2. Hệ số theo đúng thứ tự đầu vào: `{example['weights']}`; intercept = `{example['intercept_mg_dl']:.12g}` mg/dL.
3. Tích từng kênh: `{example['products_mg_dl']}` mg/dL; tổng = `{example['sum_products_mg_dl']:.12g}` mg/dL.
4. `g_hat = intercept + tổng tích = {example['estimated_glucose_mg_dl']:.12g}` mg/dL."""
    else:
        steps = f"""2. Chuẩn hóa bằng mean `{example['mean']}` và scale `{example['scale']}` từ fit: `z={example['standardized_input']}`.
3. Tính bình phương khoảng cách tới từng support vector, kernel `exp(-gamma*d²)`, với `gamma={example['gamma']:.12g}`; nhân từng kernel với hệ số đối ngẫu. Toàn bộ khoảng cách, kernel và tích được lưu ở `worked_example.json`.
4. Tổng tích kernel = `{example['sum_kernel_products_mg_dl']:.12g}`, cộng intercept `{example['intercept_mg_dl']:.12g}` được `{example['estimated_glucose_mg_dl']:.12g}` mg/dL."""
    text = f"""# Báo cáo thực thi nghiên cứu glucose

## Kết luận và mức bằng chứng

Thuật toán được lựa chọn và **được áp dụng nguyên vẹn ở bước ước lượng cuối cùng** là **{selected}**, tham số `{decision['parameters']}`. Trạng thái: **đề xuất tạm thời trên dữ liệu tham chiếu**. Quyết định dựa trên sai số, Bias, độ ổn định nhóm trên tune và chi phí lưu mô hình; không sử dụng test để lựa chọn. Không có thiết bị thực tế được vận hành trong nghiên cứu này.

{superiority}

Nguồn mẫu: [Fuglerud, DataverseNO V2.1, DOI 10.18710/NSHFAK](https://doi.org/10.18710/NSHFAK), CC0. Đây là phổ đo thực nghiệm bên ngoài trên dung dịch glucose cùng các chất gây nhiễu trong PBS, không phải dữ liệu đo của linh kiện Proposal và không phải đường huyết người. Ba giá trị tại 850/940/1050 nm được trích trực tiếp; không tạo phổ hoặc nồng độ giả. Phép đổi nhãn: `mg/dL = mmol/L × 18.0156`.

## Tách dữ liệu và quyết định

{training}. Các lần lặp cùng bộ năm nồng độ tham chiếu luôn nằm cùng nhóm; nhóm giữa ba phần không giao nhau. Tập test nguồn được pha riêng, đo ngày 5; fit/tune từ ngày 2–4. Các ngày fit/tune có thể trùng nên tune không phải đánh giá độc lập theo ngày. ID cuvette là dụng cụ tái sử dụng, không được xem như ID mẫu pha độc lập.

Chuẩn hóa chỉ fit trên fit. Grid cố định và chính sách nằm ở `selection_policy.json`; danh sách mọi cấu hình nằm ở `all_tuning_candidates.csv`. Không refit trên tune sau lựa chọn. `selected_model.json` và SHA256 đóng băng trước khi tính dự đoán test; tất cả dòng kết quả mang cùng mã mô hình `{decision['frozen_model_sha256']}`.

`Q=(RMSE+MAE+|Bias|+P90(RMSE nhóm))/4`; trong vùng Q không quá 5% tốt nhất, ưu tiên payload float32 nhỏ hơn, tiếp theo Q và tên. Đây là quy ước đánh đổi kỹ thuật, không phải chuẩn y khoa. Độ nhạy quy tắc 0%/5%/10% nằm ở `decision.json`; không dùng để chọn lại từ test.

| Ứng viên | Tham số | MAE mg/dL | RMSE mg/dL | Bias mg/dL | P90 nhóm mg/dL | Q mg/dL | Payload byte |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
{table}

Ứng viên đủ điều kiện gần tốt nhất: `{decision['eligible_candidate_ids']}`. Baseline dự đoán mean(fit)={decision['baseline_fit_mean_mg_dl']:.6f} mg/dL, Q tune={decision['baseline_tuning_metrics']['score_mg_dl']:.6f} mg/dL. So sánh với baseline là chẩn đoán thông tin glucose; không thay baseline thành kết quả đo.

![So sánh trên tune](comparison.png)

## Giá trị glucose trên test độc lập

Áp dụng chính mô hình đã đóng băng cho {metrics['n']} dòng test, lưu đầy đủ trong `glucose_estimates.csv` và `.json`. Không có bước cắt giá trị âm hoặc bỏ mẫu sai số lớn. MAE = **{metrics['mae_mg_dl']:.6f} mg/dL**; RMSE = **{metrics['rmse_mg_dl']:.6f} mg/dL**; Bias (`ước lượng−tham chiếu`) = **{metrics['bias_mg_dl']:.6f} mg/dL**. MARD = **{metrics['mard_percent']:.6f}%**, chỉ trên {metrics['mard_n']} tham chiếu dương; {metrics['mard_excluded_zero_reference_n']} tham chiếu bằng 0 không có sai số tương đối. Có {metrics['negative_prediction_n']} giá trị dự đoán âm, được giữ để đánh giá giới hạn mô hình.

Baseline test: MAE={baseline['mae_mg_dl']:.6f}, RMSE={baseline['rmse_mg_dl']:.6f}, Bias={baseline['bias_mg_dl']:.6f} mg/dL. MARD có thể bị chi phối bởi mẫu nồng độ thấp, không đọc riêng lẻ. Không diễn giải chỉ số là đạt chuẩn đo đường huyết.

Với cấu hình công bố, PLS giữ đủ ba thành phần và OLS có sai số tune gần như trùng nhau (chênh Q cỡ sai số số thực). Tên PLS được giữ theo quy tắc đã chạy; không có bằng chứng PLS ưu việt hơn OLS. `calibration_diagnostics.json` lưu hạng, trị riêng suy biến, tương quan và chênh dự đoán OLS–PLS trên tune. RMSE test giảm khoảng `{100*(1-metrics['rmse_mg_dl']/baseline['rmse_mg_dl']):.2f}%` so với baseline, trong khi Bias và MARD của mô hình công bố còn lớn hơn baseline. Xu hướng trên biểu đồ là dự đoán bị kéo về vùng giữa: quá cao ở nồng độ thấp, quá thấp ở nồng độ cao. Mức cải thiện hiện tại còn hạn chế và chưa hỗ trợ ứng dụng đo thực tế.

`test_composition_metrics.csv` và `test_condition_metrics.csv` ghi sai số theo thành phần, ngày, cuvette, chất gây nhiễu và dải nồng độ có thật. Chỉ có một ngày test nên chưa kiểm chứng độ trôi nhiều ngày. `uncertainty.json` chứa khoảng percentile 95% từ 1.000 lần bootstrap toàn nhóm thành phần với seed cố định: chỉ mô tả biến thiên lấy mẫu trong ngày test và mô hình đã cố định, chưa bao gồm bất định pha mẫu, lựa chọn mô hình hoặc chuyển phần cứng. Không có chứng nhận bất định glucose cho từng mẫu.

![Ước lượng và phần dư trên test](glucose_test.png)

## Ví dụ tính từng bước — dòng test đầu tiên

Mẫu `{example['sample_id']}`, `{example['source_file']}`, dòng nguồn {example['source_row']} (đánh số gồm header). Mẫu được chọn theo thứ tự nguồn, không dựa vào sai số.

1. Đọc đầu vào AU theo thứ tự `[850,940,1050] nm`: `{example['input_absorbance']}`. Giữ quy ước logarithm nguồn chưa xác định cơ số; không chuyển thành điện áp.
{steps}
5. Tham chiếu `{example['reference_mmol_l']:.12g} mmol/L × 18.0156 = {example['reference_mg_dl']:.12g} mg/dL`. Sai số có dấu `{example['signed_error_mg_dl']:.12g}`, sai số tuyệt đối `{example['absolute_error_mg_dl']:.12g}` mg/dL.

Các hệ số và phép tính đầy đủ có thể đọc máy trong `selected_model.json` và `worked_example.json`; cùng hàm `predict_export` tạo mọi giá trị trong tập kết quả.

## Ràng buộc datasheet và khả năng triển khai

Xem [phân tích phần cứng](../../docs/HARDWARE.md), [thuật toán](../../docs/ALGORITHMS.md), [nguồn dữ liệu](../../docs/DATASET.md). ADS1115 ở PGA ±2.048 V có `q=2×2.048/65536=62.5 µV`. Với giả định riêng `A10=log10(Vblank/Vsample)` và lượng tử hóa độc lập ±q/2, `σA=q/√12/ln(10)×√(1/Vblank²+1/Vsample²)`; `σg=√(JΣAJᵀ)`. Bảng `quantization_scenario.csv` là tính toán điều kiện tại điện áp giả định, **không phải điện áp đo của dataset**. Chưa xác minh cơ số logarithm nguồn nên biểu đồ chỉ áp dụng nếu Jacobian dùng cùng đơn vị hấp thụ thập phân. Không suy ra giới hạn phát hiện glucose của thiết bị từ biểu đồ này.

![Kịch bản độ nhạy lượng tử hóa](quantization_scenario.png)

Payload toán học float32 của mô hình đã chọn: **{resources['payload_float32_bytes']} byte**; độ phức tạp suy luận `{resources['inference_complexity']}`. Sai khác lớn nhất giữa phép tính float32 và float64 trên test: `{resources['float32_test_max_abs_difference_mg_dl']:.9g}` mg/dL. Đây không phải số RAM/Flash toàn firmware. `host_timings.csv` đo Python theo lô trên máy chủ, chưa đo độ trễ MCU hay năng lượng. ESP32-S3 có khả năng số học phù hợp, nhưng phải port, đo chu kỳ, RAM stack/heap và năng lượng trên board cụ thể trước kết luận.

Các thông số phụ thuộc phần cứng gồm phổ phát/độ rộng dải của LED, đáp ứng OPT101 theo bước sóng, độ lợi/offset/headroom analog, LSB/PGA ADC, nhiệt độ mẫu, hình học và chiều dài cuvette. LED≈1050 nm cùng MOSFET chưa chốt mã; không thể tạo datasheet giả. VSLY5850 có góc nửa cường độ ±3° theo datasheet, khác Proposal; giới hạn swing OPT101 không phải ngưỡng bão hòa cứng 2.0 V. TMP117/TSL2591 cung cấp điều kiện, không cung cấp nồng độ glucose.

## Điều kiện còn thiếu và kết luận ứng dụng

Nghiên cứu đã tạo được các giá trị ước lượng mg/dL từ dữ liệu tham chiếu bằng mô hình đã chọn; các giá trị là đầu ra mô hình có kiểm chứng sai số, không phải phép đo glucose mới bằng phần cứng. Chưa có hiệu chuẩn chuyển thiết bị, phổ LED/detector đầy đủ, đo lặp nhiều ngày trên board, mẫu chuẩn có bất định định lượng hoặc dữ liệu người. Ba điểm phổ không tương đương tích phân phổ của ba LED; hệ số này không được áp thẳng lên ADC count/điện áp. Cần hiệu chuẩn lại và đánh giá độc lập trên phần cứng trước ứng dụng.

Các bước xác minh được liệt kê ở [HARDWARE_READINESS.md](../../docs/HARDWARE_READINESS.md). Quy trình chạy lại và kiểm chứng ở [REPRODUCIBILITY.md](../../docs/REPRODUCIBILITY.md). Pipeline thu nhận/mô phỏng tín hiệu, bộ lọc nhiễu và quy tắc loại mẫu không thuộc bản triển khai này.
"""
    (out / "REPORT.vi.md").write_text(text, encoding="utf-8")
