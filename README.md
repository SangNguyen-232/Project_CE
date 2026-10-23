# Project_CE — Xử lý tín hiệu NIR theo hướng Simulation-First

Project_CE nghiên cứu xử lý nhiễu và kiểm soát chất lượng tín hiệu NIR ở các kênh **850/940/1050 nm** bằng Python, trước khi tích hợp và xác nhận thiết bị. Đầu ra hiện tại là tín hiệu điện áp có truy vết và quyết định QC; chưa phải nồng độ glucose.

## Vấn đề và mục tiêu

Tín hiệu sau thu nhận có thể bị nền tối, xung bất thường, biến động mức, ánh sáng môi trường, nhiệt độ hoặc thiếu dữ liệu. Dự án mô phỏng các tình huống trong phạm vi mô hình hiện có, so sánh phương án xử lý và kiểm tra khi nào nên giữ frame hoặc yêu cầu đo lại cụm.

Mục tiêu là một chuỗi phần mềm tái lập được: quan sát đầu vào được giữ nguyên, truth mô phỏng được tách riêng, mỗi quyết định có lý do và mỗi lần chạy có cấu hình cùng provenance. `ACCEPTED` chỉ nghĩa là đạt cấu hình QC đang áp dụng.

<a id="khoang-cach-de-cuong"></a>

## Khoảng cách giữa Đề cương và repo hiện tại

Bối cảnh Đề cương **do người dùng cung cấp** mô tả Giai đoạn 1: phần cứng NIR ba bước sóng, đo cuvette chứa glucose pha trong nước cất ở nhiều nồng độ, xây dataset NIR–glucose in-vitro và phân tích EDA. Repository không chứa Proposal gốc để xác minh nguyên văn hoặc số mục/Bảng/Task.

Repo hiện là nhánh **Simulation-First xử lý tín hiệu và QC**. Chưa có đo cuvette thật, dataset glucose thật, EDA trên dataset đó hoặc mô hình suy nồng độ. Simulator dùng mức điện áp giả định và lỗi có kịch bản; trường `concentration` trong dữ liệu mô phỏng không chứng minh quan hệ quang–glucose. [Nền tảng và giới hạn](docs/PROJECT_TUTORIAL.md#nir-va-cuvette).

<a id="bon-yeu-cau"></a>

## Bốn yêu cầu hiện tại

1. Tìm hiểu, so sánh và lựa chọn thuật toán xử lý tín hiệu phù hợp.
2. Dùng Python mô phỏng dữ liệu sau thu nhận: nhiễu, rung/biến động, tín hiệu yếu, ánh sáng và nhiệt độ trong phạm vi mô hình.
3. Dùng Python lọc nhiễu và xử lý tín hiệu.
4. Thiết lập điều kiện đánh giá chất lượng, loại frame và yêu cầu đo lại khi thiếu dữ liệu hợp lệ hoặc có bất thường.

Nguồn của bốn yêu cầu là mục tương ứng trong README trước khi xây dựng lại tài liệu, không phải trích dẫn Proposal đã xác minh. [Map yêu cầu → code → test → bằng chứng](docs/Map.md#truy-vet).

## Kiến trúc và luồng dữ liệu

```text
generate_fake_data.py ────────────────────→ CSV v2
firmware MEAS → serial_logger.py ─────────→ CSV v2
CSV v2 → schema/provenance → trừ nền → gate → bù nhiệt có điều kiện
  → Hampel → lọc trên đoạn liên tục → QC cụm → bảng kết quả/manifest

Nghiên cứu: compare_filters.py hoặc research_study.py → benchmark/sweep/ablation
Burst mô phỏng: process_mains.py tự sinh và xử lý CSV burst
Burst thu nhận: firmware BURST → capture_mains.py → CSV burst → process_mains.py
Hai nhánh burst xuất chẩn đoán ADC; không thay QC frame
```

Hampel đánh mask bất thường; MA/SG làm mượt riêng từng kênh trên các đoạn đủ dữ liệu. QC đánh giá độ ổn định từ đại lượng chưa làm mượt và kiểm cả lượng hỗ trợ lọc. [Giải thích thuật toán](docs/PROJECT_TUTORIAL.md#thuat-toan).

## Công nghệ và cấu trúc

Runtime tham chiếu: Python **3.11.7**. [requirements.txt](requirements.txt) ghim NumPy **1.26.4**, SciPy **1.11.4**, Matplotlib **3.9.4**, pyserial **3.5**. Firmware dùng C++/Arduino với cấu hình [PlatformIO](firmware/platformio.ini); `g++` phục vụ native test và PlatformIO phục vụ compile firmware đều tùy chọn.

| Vị trí | Vai trò |
|---|---|
| [nir_pipeline/](nir_pipeline/) | Hợp đồng dữ liệu, xử lý, QC, mô phỏng, nghiên cứu và provenance |
| [scripts/](scripts/) | CLI benchmark, characterization, nghiên cứu và burst |
| [firmware/](firmware/) | Driver, giao thức, cấu hình bo và native test |
| [schemas/](schemas/) | Cột dữ liệu, JSON Schema và registry cờ QC |
| [tests/](tests/) | Unit/integration test, fixture trong bộ nhớ và giả lập thu nhận |
| [calibration_config.json](calibration_config.json) | Tham số vận hành có phiên bản, trạng thái `PROVISIONAL` |
| [docs/](docs/) | Hướng dẫn, truy vết, lập luận và bài học hệ thống |
| [Project_CE.code-workspace](Project_CE.code-workspace) | Workspace root Python và firmware |

`data/` và `output/` bị [.gitignore](.gitignore) loại; bản clone không kèm dữ liệu. Tái tạo mọi đầu vào/kết quả trong thư mục tạm theo [Instruct](docs/Instruct.md#clone-sach).

## Chức năng và mức độ đáp ứng

Các nhãn dùng đúng [định nghĩa nghiệm thu](docs/Map.md#dinh-nghia), áp dụng trong phạm vi ghi ở từng dòng.

| Thành phần | Trạng thái | Phạm vi/giới hạn |
|---|---|---|
| Mô phỏng dữ liệu sau thu nhận | **HOÀN THÀNH** | Phần mềm `SIMULATION_ONLY`; không đại diện dataset glucose |
| Trừ nền, gate, Hampel, MA/SG và xuất có truy vết | **HOÀN THÀNH** | Phần mềm mô phỏng và fixture, có test cùng lệnh tái lập |
| Cơ chế QC frame/cụm | **HOÀN THÀNH** | Đúng hành vi cấu hình; ngưỡng vật lý chưa được xác nhận |
| So sánh/lựa chọn xuyên tới ứng viên mở rộng | **MỘT PHẦN** | Benchmark chạy được; median/EMA/Kalman chưa tích hợp vào config vận hành |
| Ước lượng ngưỡng kênh | **MỘT PHẦN** | Chưa kiểm đầy đủ QC/capture/provenance đầu vào |
| Bù nhiệt, đối chứng quang và burst cho thiết bị thật | **MỘT PHẦN** | Đường phần mềm có kiểm chứng mô phỏng; chưa xác nhận mô hình/thiết bị thật |
| Firmware/logger trên phần cứng | **MỘT PHẦN** | Có source và test phần cứng giả; phần cứng `UNVERIFIED` |
| Đo cuvette thật, dataset NIR–glucose, EDA và suy nồng độ | **CHƯA TRIỂN KHAI** | Chưa có bằng chứng thực nghiệm trong repo |

## Kiểm chứng, kết quả và hạn chế

Quy trình kiểm chứng gồm môi trường sạch, unit/native test, tái tạo CSV, chạy pipeline và các tình huống mở rộng, rồi đối chiếu manifest cùng hash. [Lệnh và cách xác minh](docs/Instruct.md#clone-sach).

Số liệu hiện hành chỉ được ghi tại [Kết quả kiểm chứng](docs/DEFENSE_GUIDE.md#ket-qua-kiem-chung), kèm ngày, seed, cấu hình và nguồn lệnh. Không suy từ test phần mềm hoặc RMSE mô phỏng sang độ chính xác thiết bị hay khả năng định lượng glucose.

Dữ liệu được phân biệt thành `SIMULATION_ONLY`, `FIXTURE_TEST`, `REAL_UNVALIDATED`; hiện chưa có dữ liệu thật đã xác nhận. Mô hình nhiệt/quang mặc định chưa sẵn sàng và đang tắt; ngưỡng `PROVISIONAL` có thể bỏ sót lỗi. [Giới hạn và các trường hợp thất bại](docs/DEFENSE_GUIDE.md#gioi-han).

## Định hướng

Ưu tiên tiếp theo là xác nhận bo/GPIO/driver/timing, đo dark/noise và tuyến tính, thiết kế thí nghiệm cuvette có kiểm soát, thu dataset độc lập và hiệu chuẩn ngưỡng. Việc tích hợp ứng viên lọc mở rộng cần một thay đổi source/test riêng; đợt xây dựng tài liệu này giữ nguyên hành vi xử lý.

## Thứ tự đọc

- [Instruct](docs/Instruct.md): cài đặt, lệnh chạy, kiểm thử và xử lý lỗi.
- [Map](docs/Map.md): yêu cầu, hàm/class, test và mức độ đáp ứng.
- [DEFENSE_GUIDE](docs/DEFENSE_GUIDE.md): lập luận, phản biện, kết quả và mức bằng chứng.
- [PROJECT_TUTORIAL](docs/PROJECT_TUTORIAL.md): nền tảng, kiến trúc, công thức, thuật toán và ngưỡng QC.
