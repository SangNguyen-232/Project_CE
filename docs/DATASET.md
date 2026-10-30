# Dữ liệu tham chiếu và cách tái lập

## Lựa chọn nguồn

Nguồn thực thi là **Aqueous glucose measured by NIR spectroscopy**, Silje Skeide
Fuglerud, DataverseNO/NTNU, DOI [10.18710/NSHFAK](https://doi.org/10.18710/NSHFAK),
phiên bản **2.1**, giấy phép **CC0-1.0**. API kho dữ liệu và checksum đã được đối
chiếu khi tải ngày 30/10/2026. Đây là dữ liệu **đo thực nghiệm của nhóm tác giả bên
ngoài**, không phải số đo trên linh kiện của Proposal hoặc dữ liệu mô phỏng.

[Bài báo gốc](https://onlinelibrary.wiley.com/doi/full/10.1002/jbio.202000450),
Fuglerud và cộng sự, Journal of Biophotonics (2021), mô tả dung dịch glucose cùng
lactate, ethanol, acetaminophen và caffeine trong PBS; thiết bị NIR Systems XDS,
cuvette 1 mm, bước lấy phổ 0.5 nm và băng thông thiết bị 8.75 nm. Dữ liệu xuất là
`−log(I/I0)` với đơn vị AU; cơ số log không được nguồn chỉ rõ. Phạm vi phổ xuất
thực tế là 400–2499.5 nm, gồm 4200 điểm. Chỉ lấy đúng các cột **850, 940, 1050 nm**
để so sánh bốn mô hình chính của cấu hình ba kênh. Đối chứng PLS riêng sử dụng toàn 4200 cột nguồn, không tham gia lựa chọn mô hình phần cứng.

Hai nguồn khác đã kiểm tra metadata nhưng chưa đưa số liệu vào thử nghiệm:

- [Lancaster, DOI 10.17635/lancaster/researchdata/666](https://research.lancaster-university.uk/en/datasets/development-and-optimisation-of-a-near-infrared-spectroscopic-sys/):
  dữ liệu NIR dung dịch/intralipid, công bố 03/05/2024; ba file Origin `.opju`,
  giấy phép CC BY theo kho. Có giá trị để đối chiếu hệ quang nhưng chưa giải mã
  cấu trúc số, bước sóng và nhãn từng mẫu trong lần triển khai này. Không khẳng
  định dataset này không phù hợp; chưa đủ kiểm chứng để ghép vào benchmark.
- [Cambridge, DOI 10.17863/CAM.110905](https://www.repository.cam.ac.uk/items/8e00a93c-0bee-4a5a-8fd7-d12397c627da):
  workbook về **absorptance**, nồng độ 0.1–40%, giấy phép CC BY 4.0. Cần xác minh
  cơ sở phần trăm, dải bước sóng và phép đổi absorptance sang absorbance trước
  khi sử dụng. Chưa tải/đọc workbook; không tự quy đổi nhãn phần trăm sang mg/dL.

Nguồn được chọn có phổ số công khai, đúng ba cột bước sóng cần khảo sát và nhãn
nồng độ theo mmol/L, đồng thời có tập đo độc lập do tác giả chuẩn bị. Chưa tìm
thấy bằng chứng trong các nguồn đã kiểm tra về một dataset được thu bằng đầy đủ
TSAL6200/VSLY5850/LED≈1050 nm + OPT101 + ADS1115 + TMP117 + TSL2591.

## Phân loại và khoảng cách với phần cứng

Datasheet cung cấp giới hạn kỹ thuật; **không cung cấp nhãn glucose** cho tập
này. Ba giá trị AU là đầu vào cho mô hình hồi quy đã hiệu chuẩn. Không được
đồng nhất một cột phổ hẹp 8.75 nm với tích phân đáp ứng LED rộng, detector OPT101
và đường quang thật. PBS có chất gây nhiễu khác dung dịch nước cất dự kiến;
chiều dài cuvette của Proposal chưa chốt. Nhiệt độ nguồn có thể thiếu; TMP117
và TSL2591 không được đo bằng các cảm biến đó trong dataset này. Không tạo các
cột TMP117/TSL2591 giả để bù dữ liệu thiếu.

Giá trị đích được đổi đơn vị bằng
`glucose_mg_dl = glucose_mmol_l × 18.0156`, từ khối lượng mol 180.156 g/mol tại
[NIST SP 260-253, mục 4](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.260-253.pdf).
NIST chỉ hỗ trợ đổi đơn vị; mẫu huyết thanh NIST không phải mẫu thực thi của dự án.

## Trích xuất không sửa nhãn và không loại mẫu

[`scripts/fetch_reference.py`](../scripts/fetch_reference.py) xác minh độ dài,
MD5 theo kho và SHA256 đã ghim của từng file. File phổ là UTF-16, phân tách tab.
Chín cột đầu được kiểm tra tên và thứ tự; toàn bộ lưới bước sóng cũng được kiểm
tra. Calibration có 12175 cột thừa `Column1`…`Column12175`, chỉ chứa ô rỗng;
script xác minh chúng rỗng trước khi bỏ. Không nội suy, lọc, chuẩn hóa phổ hoặc
loại dòng. `source_row` là số dòng từ 1, kể cả header; dòng đo đầu tiên là 2.

Xuất 393 dòng vào `data/reference/samples.csv`: 273 calibration và 120 test.
File calibration do nguồn phát hành đã là tập 273 dòng được mô tả sau bước loại
86 phổ đầu của tác giả; dự án không tự tải đủ 359 phổ rồi loại theo tiêu chí mới.

`group_id` là SHA256 rút gọn từ đúng bộ năm nồng độ tham chiếu (glucose, lactate,
acetaminophen, caffeine, ethanol). Mọi phổ có cùng thành phần được giữ cùng
nhóm dù khác ngày, run hoặc cuvette. Mã nhóm không chứa tiền tố partition, nên
kiểm tra giao nhóm giữa calibration và test không bị che khuất. Có **56 nhóm
calibration**, **35 nhóm test**, **0 nhóm trùng**. Số nhóm xuất khác mô tả 42 hỗn
hợp thiết kế trong bài báo; giữ đúng nhãn file, không sửa để khớp số trong bài.
Một số cực trị chất gây nhiễu trong file cũng vượt khoảng tổng quát bài báo;
metadata ghi rõ giới hạn này. `source_run` được lưu nguyên dạng metadata nguồn,
không giả định rằng riêng run/cuvette định danh một lần pha độc lập.

Calibration có ngày 2/3/4; test có ngày 5, run 4 và do tác giả chuẩn bị riêng.
Tách nội bộ calibration theo `group_id` cho hiệu chuẩn/lựa chọn; mô hình được đóng băng trước tính bảng test. Tập test đã từng được xem trước các bổ sung nên kết quả hiện hành mang phạm vi hồi cứu/thăm dò. Không dùng glucose hoặc chất gây nhiễu làm
biến đầu vào. Nhãn chỉ dùng làm đích và để chống rò rỉ giữa các phổ lặp.

Có 21 dòng calibration và 6 dòng test thiếu nhiệt độ; ô thiếu được xuất rỗng,
không sửa giá trị nguồn. Ứng viên OLS_temperature điền riêng đầu vào nhiệt độ thiếu bằng median fit và ghi cờ; đó là imputation được khai báo, không phải số đo mới. Các đặc trưng quang đều hữu hạn. Glucose tham chiếu bằng
0 vẫn được giữ cho MAE/RMSE/Bias; không xác định sai số tương đối tại mẫu này.
Miền glucose toàn nguồn là 0–50 mmol/L = 0–900.78 mg/dL, gồm nhiều mức ngoài miền
sinh lý; kết quả trên toàn miền không chứng minh độ chính xác trong miền sinh lý.

## Chạy lại

Nghiên cứu sử dụng CSV gọn và archive toàn phổ đã kèm dự án, không cần Internet sau khi cài thư viện. Để kiểm chứng độc lập
từ file gốc (khoảng 67 MB):

```bash
python scripts/fetch_reference.py
```

File gốc được cache tại `data/raw/`. Khi đã có cache:

```bash
python scripts/fetch_reference.py --offline
```

Đổi vị trí cache bằng `--cache /duong/dan/raw`; đổi thư mục xuất bằng `--output`.
Hash CSV kỳ vọng và toàn bộ hash nguồn nằm trong `data/reference/metadata.json`.
`data/reference/metadata.json` và snapshot API `repository_metadata.json` ghi nguồn, giấy phép, hash và điều kiện/giới hạn. Không diễn giải test một ngày là đánh giá khả năng tổng quát qua
nhiều ngày, nhiều thiết bị hoặc nhiều người. Nhãn pha chuẩn của nguồn không có
độ bất định từng mẫu hay xét nghiệm glucose độc lập; bootstrap sai số dự đoán
không thay thế những đại lượng còn thiếu đó.

## Archive toàn phổ và biến nhiệt độ

[full_spectra.npz](../data/reference/full_spectra.npz) chứa 393×4200 giá trị đo cùng ID, lưới bước sóng và nhãn; [full_spectra_metadata.json](../data/reference/full_spectra_metadata.json) có hash file/mảng, checksum raw và ánh xạ với ba anchor 850/940/1050 nm. Mã kiểm tra khớp ID/nhãn/anchor trước fit. Có thể trích lại bằng `PYTHONPATH=src python -m glucose_ce.spectrum_diagnostic extract --cache data/raw --output /tmp/project-ce-full-check` sau khi tải raw nguồn.

Đối chứng dùng StandardScaler fit-only và PLS(scale=False), chưa tái lập giảm trọng số vùng phổ/CV của bài báo. Nó được ghi `diagnostic_only`, không xem là dữ liệu ba LED hoặc kết quả phần cứng. Chọn số thành phần ở biên grid được báo trong JSON, không mở grid lại từ test.

Trong split hiện hành, thiếu nhiệt độ ở 18 dòng fit, 3 dòng tune và 6 dòng test. Median và scaler của ứng viên nhiệt độ chỉ học fit; mọi dòng được giữ. Metadata nhiệt này không phải đọc từ TMP117, và dataset không cung cấp TSL2591/lux/LED-off. Bảng sai số theo tình trạng thiếu nhiệt và dải nồng độ nằm ở [test_condition_comparison.csv](../results/run/test_condition_comparison.csv).
