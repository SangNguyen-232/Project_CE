# Hướng dẫn thực thi, kiểm chứng và đọc kết quả

## 1. Môi trường

Lần thực thi tham chiếu dùng Python 3.11.7, NumPy 1.26.4, SciPy 1.11.4, scikit-learn 1.2.2, matplotlib 3.8.0 và pytest 7.4.0. Môi trường chính xác được ghi trong `manifest.json`. `requirements.lock.txt` ghim các thư viện trực tiếp; đây không phải lock chứa hash toàn bộ gói phụ thuộc. Cài trong môi trường ảo riêng, không sửa thư viện toàn hệ thống. Giới hạn BLAS một luồng để giảm biến thiên số học/benchmark:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock.txt
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m glucose_ce run --out results/reproduced
```

Không cần mạng cho lệnh nghiên cứu vì CSV đo tham chiếu đã kèm. Đầu ra phải là thư mục mới/rỗng; lệnh từ chối ghi đè để không trộn sản phẩm. Dùng `--out` khác khi chạy nhiều lần. Có thể cài package bằng `python -m pip install --no-deps -e .` rồi dùng lệnh `glucose-ce`, nhưng không bắt buộc.

## 2. Tái tạo dữ liệu nguồn

```bash
python scripts/fetch_reference.py --output /tmp/project-ce-reference-check
```

Tải khoảng 67 MB vào `data/raw/` (bỏ qua Git); từng file được kiểm byte length, MD5 kho và SHA256 đã ghim trước trích xuất. Script dùng thư viện chuẩn Python. Dùng `--cache /duong/dan/raw --offline` khi đã có file gốc. SHA256 của `samples.csv` mới phải là `a372411aff6fc88d7f43c1a4f31ed7095ae2ebb41083550e074d78285e74d579`; đối chiếu metadata tương ứng. Dataset V2.1 đã phát hành được giữ cố định dù kho có phiên bản mới.

`repository_metadata.json` là snapshot API nguồn, `source_readme.txt` là README tác giả; mọi file gốc có ID/hash ở metadata. Không coi bước kiểm header/hữu hạn là loại mẫu theo chất lượng: sai cấu trúc làm dừng toàn bộ thực thi, không âm thầm bỏ dòng. Xem DATASET.md về các điểm không nhất quán của nhãn xuất so bài báo.

## 3. Quy trình chọn và áp dụng

273 dòng calibration được tách theo 56 nhóm thành phần bằng `GroupShuffleSplit(seed=20261030,tune=25% nhóm)`: 197 dòng/42 nhóm fit và 76 dòng/14 nhóm tune. 120 dòng/35 nhóm ngày 5 là test. Tổng 393 dòng được giữ; các tập không giao nhóm. StandardScaler và các mô hình học trên fit; không fit từ test hoặc tune. Đánh giá 29 cấu hình của bốn họ trên cùng tune bằng Q; chọn và đóng băng `selected_model.json`/`decision.json` trước khi tính test. Không refit tune. Không đổi thuật toán khi thấy sai số test.

Sau đóng băng, chính `predict_export` dùng các tham số lưu trong mô hình để sinh mọi đầu ra mg/dL trên test. Mô hình affine gộp scaler và PLS về ba trọng số/intercept, đối chiếu với thư viện; SVR lưu scaler, support vectors, dual, gamma và intercept. Các đại lượng đầu vào vẫn là AU của nguồn, không giả lập chuỗi đo analog.

## 4. Kiểm chứng tự động

```bash
python -m pytest -q
python scripts/verify_results.py --receipt results/verification.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/check_reproducibility.py --receipt results/reproducibility.json
```

`verify_results.py` đối chiếu hash của dữ liệu/Proposal/cấu hình/mã/sản phẩm, tái lập split và quy tắc quyết định, fit lại độc lập mô hình được chọn từ fit rồi so dự đoán, kiểm tra CSV/JSON, sai số và ví dụ tính. Các `assert` yêu cầu chạy Python thông thường, không dùng `python -O`.

`check_reproducibility.py` chạy lại toàn bộ nghiên cứu vào thư mục tạm và yêu cầu SHA256 bằng nhau cho mọi JSON/CSV/văn bản mang số liệu cố định. Loại khỏi so byte: benchmark thời gian, manifest chứa môi trường và PNG phụ thuộc font/rasterizer. Mỗi lần chạy vẫn kiểm hash sản phẩm của chính nó. Dùng môi trường ghim để so byte; khi đổi nền tảng/thư viện có thể cần đánh giá sai khác số học có giải thích, không sửa baseline chuẩn âm thầm.

Riêng PLS3 và OLS có Q chênh khoảng `6×10⁻¹⁴ mg/dL`. Cùng số phiên bản thư viện nhưng khác CPU/BLAS vẫn có thể đổi thứ tự nhãn trong phép so số thực, dù dự đoán tương đương về toán học. Bản mô hình PLS đã đóng băng được giữ nguyên, không đổi theo kết quả test. Kiểm tra tái lập theo byte áp dụng trong cùng môi trường; workflow CI xác minh bản công bố rồi tạo một run mới trên môi trường CI và chạy lại chính run đó, thay vì đòi mọi nền tảng chọn cùng nhãn do chênh làm tròn. Một nghiên cứu tiếp theo nên đăng ký trước dung sai hòa số học, không điều chỉnh quy tắc sau khi đã xem test.

Kiểm thử bao gồm công thức/đơn vị và glucose=0; xuất mô hình so thư viện; Jacobian so sai phân hữu hạn; bootstrap nguyên nhóm; hash dữ liệu; không thất thoát dòng; chống rò rỉ nhóm; thay nhãn test không thay lựa chọn/hệ số; tích hợp sinh đủ tập kết quả. Kiểm thử toán học dùng các vector tổng hợp có seed, không phải dataset glucose thực thi hoặc bằng chứng thiết bị. Test raw nguồn là tùy chọn khi có cache:

```bash
PROJECT_CE_RAW_CACHE=/duong/dan/raw python -m pytest tests/test_data_sources.py -q
```

`results/pytest.xml`, `results/source_extraction.json`, `results/verification.json` và `results/reproducibility.json` là bằng chứng lần kiểm chứng đã thực hiện, nằm ngoài thư mục sản phẩm tham chiếu để không làm vòng phụ thuộc hash.

## 5. Đọc sản phẩm

- `algorithm_comparison.csv`: cấu hình tốt nhất mỗi họ trên tune; `all_tuning_candidates.csv`: toàn bộ grid. Q dùng nhiều thành phần nhưng trọng số là quy ước kỹ thuật.
- `decision.json`, `selected_model.json`: quyết định, hệ số, ID fit, hash và phạm vi áp dụng. PLS3 và OLS gần như hòa; không có xác nhận ưu thế phương pháp.
- `glucose_estimates.csv/.json`: 120 dòng test với nguồn/điều kiện/đầu vào/thuật toán/phiên bản/model hash/sai số/trạng thái. Hệ số tham chiếu bằng `calibration_parameters_file` và hash chung.
- `worked_example.json`, `REPORT.vi.md`: ít nhất một phép tính từng bước từ AU đến mg/dL.
- `test_metrics.json`, `test_composition_metrics.csv`, `test_condition_metrics.csv`: sai số và ổn định theo điều kiện. MARD bỏ đúng tham chiếu 0, không bỏ MAE/RMSE/Bias.
- `uncertainty.json`: bootstrap 1.000 lần theo nhóm, chỉ có điều kiện trên ngày test/mô hình cố định. Không phải khoảng tin cậy dự đoán từng mẫu hoặc độ bất định thiết bị.
- `resources.json`, `host_timings.csv`, `quantization_scenario.csv`: payload toán học, timing máy tính và phân tích giải tích có điều kiện; không phải RAM toàn firmware, thời gian MCU hoặc phép đo phần cứng.
- `calibration_diagnostics.json`: hạng/đồng tuyến và gần tương đương OLS–PLS; không dùng để điều chỉnh sau test.
- `manifest.json`: môi trường, hash mã, cấu hình, dữ liệu và từng sản phẩm. Đồ thị phải được đọc cùng nguồn và giới hạn trên chú thích.
