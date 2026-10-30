"""Scientific figures and a self-contained report for one study execution."""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/project-ce-mpl")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def figures(out, y, predictions, baseline, paired, spectrum):
    """Render test predictions and conditional paired error intervals."""
    out = Path(out)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    all_pairs = {**paired, "full_spectrum_diagnostic": spectrum["paired_baseline"]}
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    for i, (name, result) in enumerate(all_pairs.items()):
        delta = result["observed_difference"]["rmse_mg_dl"]
        interval = result["intervals"]["rmse_mg_dl"]
        ax.errorbar(delta, i, xerr=[[delta - interval["low"]], [interval["high"] - delta]],
                    fmt="o", capsize=4, color="C0")
    ax.axvline(0, color="black", linestyle="--", label="No difference")
    ax.set(yticks=range(len(all_pairs)), yticklabels=list(all_pairs),
           xlabel="RMSE(model) − RMSE(fit-mean baseline), mg/dL", ylabel="Model / diagnostic",
           title="Paired composition-group bootstrap: 95% conditional intervals")
    ax.legend(loc="lower left", fontsize=8)
    example_pair = next(iter(all_pairs.values()))
    fig.supxlabel(
        f"Source: DataverseNO V2.1 test partition; {example_pair['n_groups']} groups; "
        f"{example_pair['repetitions']} paired draws; negative favors model; retrospective", fontsize=8)
    fig.savefig(out / "paired_baseline.png", dpi=180)
    plt.close(fig)

    with (out / "full_spectrum/glucose_estimates.csv").open(newline="") as stream:
        full_rows = list(csv.DictReader(stream))
    full_prediction = np.asarray([float(r["estimated_glucose_mg_dl"]) for r in full_rows])
    all_predictions = {**predictions, "full_spectrum_diagnostic": full_prediction}
    low = min(0, float(y.min()), float(min(p.min() for p in all_predictions.values())))
    high = max(float(y.max()), float(max(p.max() for p in all_predictions.values())))
    columns = min(3, len(all_predictions))
    rows = (len(all_predictions) + columns - 1) // columns
    fig, axes = plt.subplots(rows, columns, figsize=(4 * columns, 4 * rows),
                             layout="constrained", squeeze=False)
    for ax, (name, prediction) in zip(axes.flat, all_predictions.items()):
        ax.scatter(y, prediction, s=12, alpha=.7, label="Model estimates")
        ax.plot([low, high], [low, high], color="black", linestyle="--", label="Estimate = reference")
        ax.axhline(baseline[0], color="gray", linestyle=":", label="Fit-mean baseline")
        ax.set(xlabel="Reference glucose (mg/dL)", ylabel="Estimated glucose (mg/dL)", title=name)
    for ax in list(axes.flat)[len(all_predictions):]:
        ax.remove()
    axes.flat[0].legend(fontsize=7)
    fig.supxlabel("Measured external spectra; retrospective test reporting; temperature and full spectrum are exploratory", fontsize=8)
    fig.savefig(out / "all_test_predictions.png", dpi=180)
    plt.close(fig)


def _number(value):
    return "Không xác định" if value is None else f"{value:.4f}"


def write_report(out, decision, rows, paired, spectrum, missing, median, strata, baseline_value):
    """Write the report from artifacts generated during this same execution."""
    out = Path(out)
    metrics = {r["algorithm"]: r for r in rows}
    table = "\n".join(
        f"| {r['algorithm']} | {r['mae_mg_dl']:.4f} | {r['rmse_mg_dl']:.4f} | "
        f"{r['bias_mg_dl']:.4f} | {_number(r['mard_percent'])} | {r['negative_prediction_n']} | "
        f"{r['payload_float32_bytes']} |" for r in rows)
    full = spectrum["metrics"]
    table += (f"\n| PLS toàn phổ — đối chứng | {full['mae_mg_dl']:.4f} | {full['rmse_mg_dl']:.4f} | "
              f"{full['bias_mg_dl']:.4f} | {_number(full['mard_percent'])} | "
              f"{full['negative_prediction_n']} | Không thuộc cấu hình 3 LED |")
    all_pairs = {**paired, "full_spectrum_diagnostic": spectrum["paired_baseline"]}
    paired_table = "\n".join(
        f"| {name} | {v['observed_difference']['mae_mg_dl']:.4f} | "
        f"[{v['intervals']['mae_mg_dl']['low']:.4f}; {v['intervals']['mae_mg_dl']['high']:.4f}] | "
        f"{v['observed_difference']['rmse_mg_dl']:.4f} | "
        f"[{v['intervals']['rmse_mg_dl']['low']:.4f}; {v['intervals']['rmse_mg_dl']['high']:.4f}] |"
        for name, v in all_pairs.items())
    sparse = next(r for r in strata if r["algorithm"] == "pls" and r["value"] == "[70,180)")
    examples = []
    for name in ("ols", "ridge", "pls", "svr_rbf", "ols_temperature"):
        example = json.loads((out / f"worked_example_{name}.json").read_text())
        if "weights" in example:
            detail = (f"`b={example['intercept_mg_dl']:.12g}`, trọng số `{example['weights']}`; "
                      f"từng tích `{example['products_mg_dl']}`; "
                      f"`b+sum={example['estimated_glucose_mg_dl']:.12g}` mg/dL")
        else:
            count = len(example["kernel_products_mg_dl"])
            detail = (f"chuẩn hóa `z={example['standardized_input']}`; gamma={example['gamma']}; "
                      f"tổng {count} tích kernel={example['sum_kernel_products_mg_dl']:.12g}; "
                      f"intercept={example['intercept_mg_dl']:.12g}; "
                      f"kết quả={example['estimated_glucose_mg_dl']:.12g} mg/dL. "
                      "Toàn bộ support vector, khoảng cách, kernel, dual và tích nằm ở "
                      "[bảng kernel](worked_example_svr_rbf_kernel.csv)")
        examples.append(f"- **{name}:** {detail}. [Phép tính JSON](worked_example_{name}.json).")
    temp_vs_ols = json.loads((out / "paired_temperature_vs_ols.json").read_text())
    temp_delta = temp_vs_ols["observed_difference"]["rmse_mg_dl"]
    temp_ci = temp_vs_ols["intervals"]["rmse_mg_dl"]
    pls_pair = paired["pls"]
    pls_delta = pls_pair["observed_difference"]["rmse_mg_dl"]
    pls_ci = pls_pair["intervals"]["rmse_mg_dl"]
    relative_gain = 100 * (1 - metrics["pls"]["rmse_mg_dl"] / metrics["fit_mean_baseline"]["rmse_mg_dl"])
    payload_ratio = metrics["svr_rbf"]["payload_float32_bytes"] / metrics["ols"]["payload_float32_bytes"]
    sample_count = metrics["pls"]["n"]
    positive_count = metrics["pls"]["mard_n"]
    zero_count = metrics["pls"]["mard_excluded_zero_reference_n"]
    group_count = pls_pair["n_groups"]
    repetitions = pls_pair["repetitions"]
    configuration = json.loads((out / "protocol.json").read_text())["config"]
    hardware = configuration.get("hardware", {}).get("sources", [])
    hardware_lines = []
    for source in hardware:
        name = source["component"]
        link = f"[{name}]({source['url']})" if source.get("url") else f"{name} — mã linh kiện chưa chốt"
        parameters = json.dumps(source.get("parameters", {}), ensure_ascii=False, sort_keys=True)
        hardware_lines.append(f"- **{link}:** thông số `{parameters}`. {source.get('caveat', '')}")
    adc = next((source for source in hardware if source["component"] == "ADS1115"), None)
    hardware_text = "\n".join(hardware_lines)
    if adc:
        parameters = adc["parameters"]
        q = 2 * parameters["pga_half_range_V"] / 2**parameters["resolution_bits_signed"]
        hardware_text += (f"\n\nTừ cấu hình ADS1115, bước mã q=2×{parameters['pga_half_range_V']}/"
                          f"2^{parameters['resolution_bits_signed']}={q:.8g} V/code. "
                          "Đây là độ phân giải điện theo datasheet, chưa phải độ phân giải glucose. "
                          "Datasheet không cung cấp các hệ số hiệu chuẩn AU→mg/dL; các hệ số được học từ dữ liệu fit.")
    text = f"""# Báo cáo của một lần chạy nghiên cứu glucose

## Kết luận theo mức bằng chứng

Thuật toán đại diện theo quy tắc lựa chọn trên tune là **{decision['canonical_implementation']}**. Với dữ liệu hiện tại, giữ **họ hiệu chuẩn affine ba kênh** làm đề xuất kỹ thuật để port: OLS≈PLS đủ ba thành phần, payload 16 byte, ba phép nhân/ba phép cộng. Quy ước hòa có dung sai số học ưu tiên ít siêu tham số; không coi chênh lệch ở mức làm tròn là ưu thế dự đoán.

**Chưa có bằng chứng đủ rằng ba kênh 850/940/1050 nm cung cấp dự đoán glucose hữu ích trong điều kiện đã đánh giá.** PLS giảm RMSE {relative_gain:.2f}% so baseline, nhưng ΔRMSE={pls_delta:.4f} mg/dL có CI95% [{pls_ci['low']:.4f}; {pls_ci['high']:.4f}], chứa 0. Điều này không chứng minh các kênh hoàn toàn không có thông tin glucose. Rủi ro chính là khả năng nhận dạng từ bước sóng, đường quang, dữ liệu và chuyển thiết bị.

RBF-SVR cần payload lớn gấp {payload_ratio:g} lần OLS trong cấu hình được thử và có điểm tune kém hơn họ affine. Đây là kết luận trong grid/dữ liệu hiện tại, không phải tuyên bố mọi SVR đều kém. Chưa có số đo năng lượng để công bố mức tiết kiệm µJ/mẫu.

## Giao thức của lần thực thi

Nguồn mẫu là [Fuglerud, DataverseNO V2.1, DOI 10.18710/NSHFAK](https://doi.org/10.18710/NSHFAK), CC0. CSV gọn có ba đặc trưng AU; archive toàn phổ giữ cùng ID, nhãn và 4200 bước sóng. Các nhãn mmol/L đổi sang mg/dL bằng 18.0156. Đây là phổ đo bằng thiết bị nghiên cứu bên ngoài, chưa phải số đo của board dự kiến hoặc đường huyết người.

Chia theo nhóm thành phần: 197 dòng fit, 76 dòng tune và 120 dòng test/{group_count} nhóm; mọi phép lặp cùng thành phần ở cùng nhóm. Scaler và hệ số chỉ học fit. Thử 29 cấu hình của bốn họ trên cùng tune, chọn cấu hình tốt nhất từng họ bằng Q. Giữ các họ trong vùng Q không quá 5% tốt nhất, ưu tiên payload nhỏ, áp dung sai hòa rồi số siêu tham số/tên. `algorithm_comparison.csv`, `all_tuning_candidates.csv` và `decision.json` ghi đầy đủ bằng chứng lựa chọn.

Các mô hình và `protocol.json` được ghi trước khi sinh các bảng test. Không dùng test để chọn siêu tham số hoặc thuật toán. Tuy nhiên, tập test này đã được xem trong quá trình nghiên cứu trước khi thiết kế các bổ sung nhiệt độ/toàn phổ; vì vậy kết quả có phạm vi **hồi cứu và thăm dò**, không phải xác nhận đăng ký trước. Một lần thực thi hiện tại không làm tập test trở lại trạng thái chưa từng được xem.

## 1. Kết quả đủ bốn mô hình và ứng viên nhiệt độ

Mỗi mô hình có {sample_count} ước lượng trong `glucose_estimates_<algo>.csv`, hệ số ở `models/<algo>.json`, metric, bootstrap nhóm, so cặp baseline và ví dụ tính riêng. Không cắt dự đoán âm. MARD chỉ dùng {positive_count} tham chiếu dương; {zero_count} tham chiếu 0 vẫn dùng cho MAE/RMSE/Bias.

| Phương pháp | MAE mg/dL | RMSE mg/dL | Bias mg/dL | MARD % | Dự đoán âm | Payload float32 byte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
{table}

Các số chính xác nằm ở [test_comparison.csv](test_comparison.csv). OLS và PLS3 gần trùng dự đoán vì giữ cùng hạng tuyến tính; không xem OLS/Ridge/PLS đủ hạng như ba họ hàm hoàn toàn độc lập. Ridge thử mức điều chuẩn riêng; SVR thuộc họ phi tuyến. Nhiệt độ bổ sung thông tin đầu vào, chưa tạo tính chọn lọc glucose tự động.

![Toàn bộ dự đoán test](all_test_predictions.png)

## 2. So cặp với baseline

Baseline là hằng mean(y_fit)={baseline_value:.6f} mg/dL, không fit lại từ test hoặc mỗi bootstrap. Mỗi draw lấy {group_count} nhóm thành phần có hoàn lại, giữ mọi dòng trong nhóm và dùng **cùng chỉ số lấy mẫu** cho mô hình và baseline. Tính Δ=metric(model)−metric(baseline); Δ âm ưu tiên mô hình. Bảng ghi khoảng percentile 95% từ {repetitions} draws.

| Phương pháp | ΔMAE mg/dL | CI95% ΔMAE | ΔRMSE mg/dL | CI95% ΔRMSE |
| --- | ---: | --- | ---: | --- |
{paired_table}

Khoảng ΔRMSE và ΔMAE của OLS/PLS3 chứa 0, nên chưa xác lập giảm sai số theo so sánh có điều kiện này. Không xem việc khoảng RMSE riêng của mô hình phủ giá trị baseline là phép kiểm so cặp. Tần suất bootstrap Δ<0 chỉ là mô tả, không phải p-value. Các khoảng chỉ điều kiện trên mô hình đã cố định, các nhóm quan sát và một ngày test; chưa bao gồm chọn mô hình, chuyển thiết bị hay hiệu chỉnh nhiều phép so sánh.

![Khoảng so cặp baseline](paired_baseline.png)

Dải tham chiếu 70–180 mg/dL chỉ có **{sparse['n']} dòng/{sparse['n_groups']} nhóm**; PLS có MAE={sparse['mae_mg_dl']:.4f} mg/dL. Không đủ bao phủ dải này để suy độ chính xác trong miền ứng dụng. Xem [test_condition_comparison.csv](test_condition_comparison.csv); mọi mô hình dùng cùng các dòng.

## 3. Ứng viên có nhiệt độ và dữ liệu thiếu

OLS_temperature nhận `[a850,a940,a1050,temperature_c]`; median fit={median:.12g} °C, học trên cùng tập fit. Có {missing['fit']} dòng fit, {missing['tune']} dòng tune và {missing['test']} dòng test thiếu nhiệt độ. Chỉ điền nhiệt độ thiếu bằng median fit; không học từ tune/test, không loại dòng và không sửa CSV gốc. Cờ `temperature_imputed` ghi rõ dòng dùng median. Scaler và OLS cũng chỉ học fit. Payload 24 byte gồm 20 byte hệ số và 4 byte median, chưa tính chương trình.

So với OLS ba kênh, ΔRMSE nhiệt độ={temp_delta:.4f} mg/dL, CI95% [{temp_ci['low']:.4f}; {temp_ci['high']:.4f}]; xem [paired_temperature_vs_ols.json](paired_temperature_vs_ols.json). Các chỉ số của ứng viên nhiệt độ vẫn phải đọc cùng sai số tuyệt đối lớn và phạm vi thăm dò sau khi test đã được xem.

Đây là **nhiệt độ metadata của thiết bị nguồn, chưa phải số đọc TMP117**. Nó minh họa cách đưa biến nhiệt vào hiệu chuẩn, chưa xác nhận bù nhiệt vật lý trên board. Dataset không có TSL2591, lux, phổ LED thực hoặc điện áp LED-off; không tạo thêm những đại lượng đó.

## 4. Đối chứng toàn phổ nguồn

PLS diagnostic dùng đủ 4200 cột 400–2499.5 nm, cùng ID fit/tune/test và StandardScaler chỉ học fit. Grid cố định 1/2/3/5/8/10/15 thành phần, chọn bằng Q trên tune rồi đóng băng trước báo cáo test. Chọn {spectrum['n_components']} thành phần; trạng thái chọn tại biên trên grid được lưu trong JSON. Không mở rộng grid sau khi xem test. RMSE={full['rmse_mg_dl']:.4f} mg/dL, giữ {full['negative_prediction_n']} dự đoán âm. Mọi đầu ra nằm ở [full_spectrum/summary.json](full_spectrum/summary.json).

Đối chứng cho thấy phổ rộng nguồn có thông tin dự đoán tốt hơn baseline theo thiết kế này; chưa chứng minh tính đặc hiệu hóa học, nhân quả hoặc thông tin riêng tại ba kênh. Tương quan cao và các giá trị suy biến của ma trận không tự chứng minh thiếu tín hiệu glucose. Không có đỉnh hấp thụ mạnh tại một kênh cũng chưa đủ kết luận kênh đó không có thông tin gián tiếp.

**Không gọi đây là tái lập nguyên bài báo.** [Bài Fuglerud, mục 2.3](https://onlinelibrary.wiley.com/doi/full/10.1002/jbio.202000450) giảm trọng số các vùng nước/detector/fringe và dùng CV khác. Phép kiểm hiện tại dùng toàn phổ nguồn với chuẩn hóa fit-only, không triển khai weighting đó. Đối chứng không tham gia chọn mô hình ba kênh và không thay linh kiện. OPT101/ba LED dự kiến không cung cấp toàn 4200 kênh đến 2500 nm.

## 5. Ví dụ tính từng bước

Cùng mẫu `test-0001`, `ValidationData.txt` dòng 2: AU `[0.019665002822876,0.0270817577838898,0.0243116617202759]`, nhiệt độ nguồn 36.9000015258789 °C. Nhãn 25 mmol/L×18.0156=450.39 mg/dL chỉ dùng sau dự đoán để tính sai số.

{chr(10).join(examples)}

Với affine, mỗi JSON lưu đầu vào, từng tích và intercept. Với SVR, lưu mean/scale, khoảng cách bình phương tới từng support, gamma, kernel, dual, tích và tổng; bảng CSV đầy đủ có thể dùng để tính lại đầu ra. Hệ số và mã băm mô hình trong từng dòng ước lượng cho phép truy vết. Datasheet không trực tiếp tạo các hệ số hoặc nồng độ này.

## 6. Khả thi phần cứng và giới hạn

Giữ affine vì ít tham số/phép toán và dễ kiểm tra khi port sang ESP32-S3; **chưa có bằng chứng đo năng lượng**. Payload không bằng RAM/Flash toàn chương trình. Chưa đo chu kỳ CPU, stack/heap, công suất hoặc năng lượng. Timing máy tính và thông số danh định datasheet không đủ suy µJ/suy luận.

Dataset là PBS cùng các chất gây nhiễu, cuvette 1 mm, khác nước cất và chiều dài quang chưa chốt của thiết kế. Phổ thiết bị nguồn không tương đương tích phân ba LED, đáp ứng detector, hình học và nhiệt độ thực. Cần thu mẫu chuẩn trên chính hệ đo, kiểm tra độ chọn lọc/độ nhạy ba kênh qua nhiều lần pha/ngày, bao phủ đủ dải mục tiêu, hiệu chuẩn lại rồi đánh giá bằng một tập test mới. Chưa có cơ sở áp hệ số AU nguồn trực tiếp lên ADC count/volt hoặc gọi kết quả là đo đường huyết người.

## 7. Nguồn datasheet và ràng buộc cấu hình

Các thông số và URL dưới đây được lưu trong cấu hình đầu vào và in lại bởi chính lần thực thi này. Đây là thông số hãng, không phải dữ liệu glucose hoặc số đo trên phần cứng dự án.

{hardware_text}

## Chạy và kiểm chứng

Chạy `python scripts/run_once.py` từ thư mục dự án để tạo một bộ kết quả trong `results/run/` cùng kết quả kiểm thử. Dữ liệu, cấu hình và mã nguồn được ghi hash trong `manifest.json`; đầu ra mô hình, CSV/JSON, bảng kernel, biểu đồ và kết quả kiểm thử được giữ trong cùng bộ kết quả. Các file dữ liệu đầu vào/metadata là điều kiện để thực thi; không phải kết quả từ một lần nghiên cứu khác.
"""
    (out / "REPORT.vi.md").write_text(text, encoding="utf-8")
