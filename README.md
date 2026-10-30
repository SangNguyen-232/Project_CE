# PROJECT_CE — Nghiên cứu và ứng dụng thuật toán ước lượng glucose

Dự án được xây dựng lại từ đầu theo [yêu cầu mới](docs/REQUIREMENTS.vi.md): nghiên cứu bốn phương pháp → so sánh → đóng băng quyết định → áp dụng chính mô hình được chọn để xuất glucose ước lượng → kiểm chứng trên dữ liệu độc lập. Python phục vụ tính toán và kiểm chứng. Không có pipeline mô phỏng thu nhận, firmware, lọc nhiễu hoặc quy tắc loại mẫu.

**Kết quả hiện tại:** chọn tạm thời **PLS1 với 3 thành phần**, xuất mô hình affine và 120 giá trị glucose trên tập test đo bên ngoài. PLS đủ hạng gần như tương đương OLS; chưa có bằng chứng PLS ưu việt hơn OLS. Sai số còn lớn, chưa hỗ trợ đo glucose thực tế. Xem số liệu, baseline, biểu đồ và ví dụ từng bước trong **[báo cáo thực thi](results/reference_run/REPORT.vi.md)**.

## 1. Nền tảng và phạm vi

[Proposal.md](docs/Proposal.md) được giữ nguyên byte làm tài liệu gốc: dung dịch trong cuvette, truyền qua 850/940/≈1050 nm; TSAL6200, VSLY5850, LED3 chưa chốt mã, OPT101, ADS1115, ESP32-S3/Yolo UNO, TMP117, TSL2591, ba driver MOSFET chưa chốt mã. [SCOPE.md](docs/SCOPE.md) ghi rõ yêu cầu hiện hành thay thế các hạng mục triển khai firmware/lọc/EDA đơn thuần trong Proposal; không tự thay mục tiêu quang học hoặc BOM.

Dataset thực thi: **Fuglerud, DataverseNO V2.1**, DOI [10.18710/NSHFAK](https://doi.org/10.18710/NSHFAK), CC0. Gồm 393 phổ dung dịch PBS có glucose/chất gây nhiễu; lấy đúng ba cột 850/940/1050 nm, nhãn mmol/L được đổi thành mg/dL. Tập test 120 phổ được tác giả pha riêng và đo ngày khác. Đây là dữ liệu đo thật bằng **máy quang phổ bên ngoài**, chưa phải phép thử phần cứng Proposal hay đo đường huyết người. Không tạo dữ liệu glucose giả.

## 2. Chạy nhanh

Python 3.11; các phiên bản thư viện nằm trong `requirements.lock.txt`. Trong terminal tại thư mục dự án:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock.txt
PYTHONPATH=src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m glucose_ce run --out results/reproduced
python scripts/verify_results.py
python scripts/check_reproducibility.py
python -m pytest -q
```

Sau khi cài thư viện, lệnh `run` không cần Internet. Lệnh yêu cầu thư mục đầu ra mới/rỗng để không trộn kết quả từ các cấu hình. Bản tham chiếu đã thực thi nằm ở `results/reference_run/`; không cần huấn luyện lại để đọc hoặc áp dụng mô hình đó. Nếu `results/reproduced/` đã có nội dung, dùng đường dẫn đầu ra mới. Các receipt kiểm chứng đã chạy nằm ở `results/verification.json`, `results/reproducibility.json`, `results/pytest.xml` và `results/source_extraction.json`.

Áp dụng mô hình đã đóng băng cho CSV chứa đúng các cột `a850,a940,a1050` (AU theo **cùng máy/quy ước hiệu chuẩn**):

```bash
PYTHONPATH=src python -m glucose_ce predict \
  --model results/reference_run/selected_model.json \
  --input data/reference/samples.csv \
  --out results/prediction_demo.csv
```

Lệnh minh họa suy luận cả 393 dòng, gồm cả fit/tune nên **không dùng file này để báo cáo đánh giá độc lập**. Kết quả đánh giá độc lập chính thức chỉ là 120 dòng `glucose_estimates.csv` do lệnh `run` tạo. Không nhập trực tiếp ADC count, điện áp hoặc phổ từ thiết bị khác vào mô hình AU này.

## 3. Tài liệu và sản phẩm

- [Giải thích chi tiết thuật toán, datasheet và một mẫu tính từng bước](docs/WORKED_EXAMPLE.vi.md).
- [Báo cáo thực thi, lựa chọn, kết quả và ví dụ tính](results/reference_run/REPORT.vi.md).
- [Phạm vi và biên bản làm lại](docs/SCOPE.md), [đối chiếu 12 sản phẩm](docs/DELIVERABLES.md).
- [Datasheet và khả thi phần cứng](docs/HARDWARE.md), [dữ liệu và đánh giá các nguồn](docs/DATASET.md).
- [Bốn thuật toán và phương pháp so sánh](docs/ALGORITHMS.md), [danh mục nguồn](docs/SOURCES.md).
- [Hướng dẫn tái lập/kiểm chứng](docs/REPRODUCIBILITY.md), [điều kiện chuyển sang phần cứng](docs/HARDWARE_READINESS.md).
- [Nồng độ glucose test CSV](results/reference_run/glucose_estimates.csv), [JSON](results/reference_run/glucose_estimates.json), [mô hình đóng băng](results/reference_run/selected_model.json), [quyết định](results/reference_run/decision.json).

## 4. Cấu trúc triển khai

```text
config/study.json               seed, grid, quy tắc lựa chọn trước thực thi
src/glucose_ce/                 dữ liệu, 4 mô hình, sai số, suy luận, báo cáo
scripts/fetch_reference.py      tải nguồn ghim checksum và trích 3 bước sóng
scripts/verify_results.py       đối chiếu hash, split, mô hình, kết quả
scripts/check_reproducibility.py chạy lại độc lập và so mọi số liệu cố định
data/reference/                CSV gọn, metadata nguồn, README tác giả
data/provenance/               datasheet, nguồn khoa học, biên bản xóa
results/reference_run/         sản phẩm tự sinh từ một lần thực thi
tests/                         kiểm chứng công thức, nguồn và chống rò rỉ
docs/                          Proposal gốc, phạm vi mới và nghiên cứu
```

Chỉ ba đặc trưng quang học được dùng dự đoán; nhiệt độ, ngày, cuvette và nồng độ các chất còn lại phục vụ truy vết/phân nhóm/phân tích sai số. Không giả mạo dữ liệu TMP117/TSL2591 còn thiếu. Datasheet chỉ cung cấp ràng buộc kỹ thuật; không cung cấp quan hệ glucose đã hiệu chuẩn.
