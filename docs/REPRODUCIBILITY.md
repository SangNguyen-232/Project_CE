# Chạy và kiểm chứng dự án

## 1. Môi trường và lệnh chính

Các phiên bản phụ thuộc trực tiếp nằm trong [pyproject.toml](../pyproject.toml); Python dùng trong CI được ghi ở [workflow](../.github/workflows/tests.yml). Tại thư mục dự án, cài vào môi trường ảo riêng:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
python scripts/run_once.py
```

`run_once.py` tự giới hạn BLAS/OpenMP một luồng, tắt bytecode/cache pytest, chạy nghiên cứu một lần, gọi pytest một lần, sau đó xác minh kết quả. Tích hợp kiểm thử dùng lại chính đầu ra nghiên cứu này qua `GLUCOSE_CE_RESULTS`; sản phẩm tạm của unit test nằm ngoài dự án. Mọi kết quả chính thức nằm trong **`results/run/`**. Khi chạy lại, lệnh thay thế bộ đầu ra hiện tại; không tạo bản lịch sử hoặc thư mục kết quả thứ hai. Đọc [mã runner](../scripts/run_once.py) để xem hành vi thay thế cụ thể.

Dữ liệu đầu vào đã kèm dự án nên sau khi cài phụ thuộc không cần Internet để nghiên cứu. Một môi trường mới có thể bỏ qua các test raw tùy chọn nếu chưa có cache gốc; báo cáo pytest ghi rõ `skipped`. Không suy số kiểm thử đã chạy từ một con số ghi cứng trong tài liệu.

## 2. Quy trình nghiên cứu

CSV nguồn có 393 dòng. `GroupShuffleSplit` với seed trong [cấu hình](../config/study.json) chia 273 dòng calibration thành 197 dòng/42 nhóm fit và 76 dòng/14 nhóm tune; 120 dòng/35 nhóm ngày 5 là test. Mọi nhóm cùng bộ năm nồng độ tham chiếu nằm trong cùng phần. Scaler, median nhiệt độ và hệ số chỉ học fit; không refit từ tune hoặc test.

Bốn họ OLS/Ridge/PLS1/RBF-SVR thử tổng 29 cấu hình trên tune. Điểm `Q=(RMSE+MAE+|Bias|+P90_RMSE_nhóm)/4` chọn cấu hình tốt nhất mỗi họ. Trong vùng Q không quá 5% tốt nhất, ưu tiên payload nhỏ; Q được xem là hòa trong `atol + rtol×|Qmin|`, sau đó ưu tiên ít siêu tham số và tên. Giá trị dung sai đọc từ cấu hình; OLS hiện là đại diện họ affine, gần tương đương PLS đủ ba thành phần. Đây là quy ước kỹ thuật, không phải chuẩn độ chính xác lâm sàng.

Năm mô hình gồm bốn ứng viên chính và OLS có nhiệt độ được ghi cùng [protocol.json](../results/run/protocol.json) trước khi tính các bảng test. Ứng viên nhiệt độ chỉ điền giá trị thiếu bằng median fit, không sửa CSV gốc. Đối chứng PLS toàn 4200 điểm có grid và freeze riêng; không tham gia lựa chọn mô hình ba kênh. Nhiệt độ nguồn chưa phải phép đo TMP117; nguồn không có TSL2591 hoặc LED-off để tạo thêm đặc trưng.

Tập test đã được xem trong quá trình nghiên cứu trước khi bổ sung các phân tích này. Vì thế phạm vi hiện hành là hồi cứu/thăm dò, không được gọi là xác nhận đăng ký trước. Một lần chạy mới không làm dữ liệu trở lại trạng thái chưa từng được xem.

## 3. Xác minh bộ đầu ra hiện có

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/verify_results.py
```

Verifier đọc `results/run/` mặc định; không chạy lại huấn luyện hoặc toàn pipeline. Nó kiểm hash mã/đầu vào/sản phẩm, grid và quy tắc chọn, split/ID fit, các giá trị từ mô hình đã cố định, sai số, bootstrap theo nhóm, so cặp baseline, median fit, bảng SVR và đối chứng toàn phổ. Lệnh yêu cầu Python thông thường, không dùng `python -O` nếu triển khai verifier có dùng `assert`.

[manifest.json](../results/run/manifest.json) ghi hash, môi trường và thông tin lượt chạy. [pytest.xml](../results/run/pytest.xml) ghi số test, lỗi, thất bại và bỏ qua. [verification.json](../results/run/verification.json) là receipt kiểm chứng; nó được loại khỏi vòng tự băm chính nó. Các tài liệu hướng dẫn không mặc nhiên là đầu vào đã được băm: phải đọc đúng các danh sách `input_sha256` và `code_sha256` trong manifest.

## 4. Tái trích xuất dữ liệu gốc

Các file nguồn DataverseNO V2.1 có byte length, MD5 và SHA256 ghim trong [metadata](../data/reference/metadata.json). Tải/trích riêng vào thư mục tạm để không thay đổi đầu vào đang kiểm:

```bash
python scripts/fetch_reference.py --output /tmp/project-ce-reference-check
PYTHONPATH=src python -m glucose_ce.spectrum_diagnostic extract --cache data/raw --output /tmp/project-ce-full-check
```

Lệnh thứ hai dùng raw cache đã xác minh. Thay `--cache` bằng vị trí khác nếu cần. `full_spectra.npz` chứa 393×4200 giá trị đo, ID, nhãn và bước sóng; [metadata toàn phổ](../data/reference/full_spectra_metadata.json) ghi hash archive/mảng, provenance và khác biệt với phương pháp bài báo. Trích xuất không loại dòng, đổi nhãn, lọc hoặc tạo dữ liệu cảm biến.

Khi có cache gốc, có thể kiểm tra ánh xạ độc lập:

```bash
PROJECT_CE_RAW_CACHE=/duong/dan/raw python -m pytest tests/test_data_sources.py tests/test_spectrum_diagnostic.py -q -p no:cacheprovider
```

## 5. Cách đọc kết quả

- [REPORT.vi.md](../results/run/REPORT.vi.md): kết luận, bảng số liệu, biểu đồ và ví dụ của cùng lần chạy.
- `algorithm_comparison.csv`, `all_tuning_candidates.csv`, `decision.json`: bằng chứng lựa chọn trên tune và dung sai hòa.
- `models/<algo>.json`: hệ số, thứ tự đầu vào, đơn vị và ID fit; `glucose_estimates_<algo>.csv`: 120 mẫu test của từng mô hình.
- `test_metrics_<algo>.json`, `uncertainty_<algo>.json`, `paired_baseline_<algo>.json`: chỉ số và bootstrap; Δ=model−baseline, âm ưu tiên mô hình. Tần suất dấu bootstrap không phải p-value.
- `worked_example_<algo>.json`, `worked_example_svr_rbf_kernel.csv`: từng phép nhân hoặc khoảng cách/kernel/dual/tích; không có script giải thích riêng cần chạy.
- `test_condition_comparison.csv`: số dòng/nhóm theo dải nồng độ và tình trạng thiếu nhiệt. Dải 70–180 mg/dL hiện chỉ có 3 dòng/1 nhóm.
- `full_spectrum/`: đối chứng toàn phổ có grid, mô hình, ước lượng, sai số và so cặp riêng; không phải tái lập nguyên weighting/CV bài báo hoặc mô hình của ba LED.

Các khoảng bootstrap chỉ điều kiện trên mô hình đã cố định, thành phần quan sát và một ngày test; chưa gồm chọn mô hình, hiệu chỉnh nhiều phép so sánh hoặc chuyển thiết bị. Payload byte không phải RAM/Flash toàn firmware hoặc số đo năng lượng.
