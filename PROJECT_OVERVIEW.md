# Project_CE — Xử lý tín hiệu NIR theo hướng Simulation-First

Project_CE nghiên cứu **lọc nhiễu và kiểm soát chất lượng (QC) điện áp NIR ba kênh 850/940/1050 nm bằng Python**. Dự án phát triển theo lộ trình **Simulation → Verification → Validation → Hardware Integration**: mô phỏng và kiểm chứng phần mềm trước, xác nhận trên thiết bị sau. Đầu ra hiện tại là điện áp có truy vết và quyết định chất lượng; chưa phải nồng độ glucose.

## Bài toán, mục tiêu và phạm vi

Sau thu nhận, tín hiệu có thể chứa nền tối, xung bất thường, biến động mức, ảnh hưởng ánh sáng/nhiệt hoặc thiếu dữ liệu. Mục tiêu là xây chuỗi xử lý tái lập được, biết lúc nào có thể giữ dữ liệu và lúc nào cần đo lại, thay vì chỉ tạo một đường tín hiệu trông mượt hơn.

Phạm vi đã có bằng chứng là **phần mềm mô phỏng điện áp, xử lý CSV, so sánh bộ lọc và QC**. Simulator tạo các dạng nhiễu có kiểm soát; truth (giá trị sạch do mô hình quy định) được lưu riêng và không đưa vào pipeline xử lý. Firmware/logger có mã và kiểm thử hợp đồng với phần cứng giả; chưa có xác nhận GPIO, đường quang, timing hoặc phép đo trên bo thật.

<a id="khoang-cach-de-cuong"></a>

Repository chưa cung cấp dataset NIR–glucose đo thật, EDA trên dataset đó hay mô hình suy nồng độ. `concentration` trong CSV mô phỏng là metadata, không chứng minh quan hệ điện áp–glucose. Đề cương/Proposal gốc cũng chưa có để đối chiếu tiêu chí học phần. Giả định hiện tại là mức quang gần dừng trong một cụm; tín hiệu biến thiên nhanh cần mục tiêu và chính sách đánh giá khác. [Giải thích phạm vi](docs/TECHNICAL_TUTORIAL.md#pham-vi).

<a id="bon-yeu-cau"></a>

## Bốn yêu cầu cốt lõi

1. **Yêu cầu cốt lõi là phải tìm hiểu và chốt được thuật toán phù hợp**
2. **Sau khi thu được tín hiệu thì sẽ dùng Python để mô phỏng và xử lý tín hiệu. Ví dụ: sau khi đi qua firmware thu => có dữ liệu ban đầu nhiễu, rung tay, mẫu đo yếu, nhiễu sáng nhiệt,...**
3. **Dùng Python để lọc nhiễu**
4. **Set điều kiện: vd: biên độ quá nhỏ thì loại,...**

Python hiện tái hiện dữ liệu sau thu nhận bằng hợp đồng CSV mà firmware/logger hướng tới. Các tên rung, ánh sáng, nhiệt chỉ chỉ định phép chèn trong mô hình, chưa xác nhận tính đại diện với thiết bị. [Ma trận yêu cầu → tiêu chí → mã → kiểm thử → bằng chứng → phần còn thiếu](docs/TECHNICAL_TUTORIAL.md#truy-vet).

## Kiến trúc và đường đi tín hiệu

```mermaid
flowchart LR
    S[Python simulator] --> R[CSV v2 quan sát]
    H[Firmware và logger: hướng tích hợp] --> R
    R --> V[Kiểm schema và hồ sơ thu]
    V --> D[Trừ nền tối]
    D --> G[Gate và bù nhiệt có điều kiện]
    G --> P[Hampel: đánh mask xung]
    P --> F[Lọc từng kênh trên đoạn liên tục]
    F --> Q[QC cụm và hỗ trợ đầu ra]
    Q --> O[Bảng điện áp, lý do loại, manifest]
```

Một kênh lỗi làm cả vector ba kênh của frame bị loại. Lọc không nối qua điểm loại/gap; điểm thiếu cửa sổ không được thay bằng 0. QC ổn định dùng dữ liệu **chưa làm mượt**, còn việc xuất tập sạch yêu cầu cả hỗ trợ lọc và cụm `ACCEPTED`. Nhãn này chỉ nghĩa là đạt cấu hình QC hiện hành. Nhánh burst phân tích nhiễu tuần hoàn trên ADC lấy mẫu nhanh là chẩn đoán riêng, không thay QC frame. [Cơ chế chi tiết](docs/TECHNICAL_TUTORIAL.md#thuat-toan).

## Thành phần và trạng thái thực tế

| Thành phần | Trạng thái trong phạm vi khảo sát | Giới hạn |
| --- | --- | --- |
| Simulator, parser CSV, trừ nền, gate, Hampel, MA/SG, xuất truy vết | Đã triển khai và đã kiểm chứng bằng mô phỏng/fixture | Chưa xác nhận đại diện dữ liệu thật |
| So sánh và lựa chọn thuật toán | Đã triển khai nhưng chưa kiểm chứng đầy đủ; chưa chốt cuối | MA3 là baseline vận hành; nghiên cứu mở rộng chọn median5 nhưng chưa tích hợp runner |
| Điều kiện loại frame và QC cụm | Đã triển khai và đã kiểm chứng hành vi phần mềm | Ngưỡng `PROVISIONAL`; còn trường hợp bỏ sót |
| Bù nhiệt, tham chiếu quang, burst | Đã kiểm chứng trong mô hình/fixture | Nhiệt/quang mặc định tắt; chưa có profile thiết bị được xác nhận |
| Ước lượng ngưỡng theo kênh | Đã triển khai nhưng chưa kiểm chứng đầy đủ | Còn thiếu kiểm đầu vào/hồ sơ thu và xác nhận độc lập |
| Firmware/logger trên thiết bị thật | Định hướng tích hợp phần cứng | Source/native test không xác nhận phép đo vật lý |
| Dataset glucose thật, EDA và dự đoán nồng độ | Đề xuất/kế hoạch; chưa triển khai trong repo | Cần thiết kế thí nghiệm và dữ liệu tham chiếu |

MA3 phù hợp làm baseline đơn giản cho phép thử gần dừng đã chạy; chưa có cơ sở gọi nó hoặc median5 là tốt nhất cho thiết bị. [Cơ sở lựa chọn và đánh đổi](docs/TECHNICAL_TUTORIAL.md#nghien-cuu).

## Công nghệ và cấu trúc repository

Môi trường đã xác minh: **Linux, Python 3.11.7**, NumPy **1.26.4**, SciPy **1.11.4**, Matplotlib **3.9.4**, pyserial **3.5** theo [requirements.txt](requirements.txt). Bộ kiểm thử dùng `unittest`; hai bài native cần `g++`. Firmware dùng C++/Arduino và [PlatformIO](firmware/platformio.ini), với target compile `esp32-s3-devkitc-1`; cấu hình target chưa xác nhận bo thực tế. Không cần phần cứng hoặc PlatformIO để chạy mô phỏng Python.

| Vị trí | Vai trò |
| --- | --- |
| [generate_fake_data.py](generate_fake_data.py), [signal_processing.py](signal_processing.py) | Sinh dữ liệu và chạy pipeline CSV |
| [nir_pipeline/](nir_pipeline/) | Schema, mô phỏng, lọc, QC, nghiên cứu và provenance |
| [scripts/](scripts/) | So sánh, characterization, nghiên cứu và burst |
| [serial_logger.py](serial_logger.py), [firmware/](firmware/) | Giao thức và hướng thu nhận thiết bị |
| [schemas/](schemas/), [calibration_config.json](calibration_config.json) | Hợp đồng dữ liệu, registry cờ và tham số có phiên bản |
| [tests/](tests/), [.github/workflows/](.github/workflows/) | Kiểm thử phần mềm/native và cấu hình CI |
| [docs/TECHNICAL_TUTORIAL.md](docs/TECHNICAL_TUTORIAL.md), [docs/USER_MANUAL.md](docs/USER_MANUAL.md) | Kiến thức nền và hướng dẫn thực hành công khai |

`data/` và `output/` bị Git bỏ qua; bản clone không kèm dữ liệu/kết quả cục bộ. Các lệnh mô phỏng tự sinh đầu vào, không cần dataset riêng.

## Bắt đầu nhanh

Chạy trong **root repository**, bằng Bash trên Linux đã có Python 3.11 và Git. Hướng dẫn clone, chuẩn bị công cụ và các hệ điều hành khác nằm tại [USER_MANUAL](docs/USER_MANUAL.md#clone-sach). Lệnh cài đặt dưới đây theo manifest; lượt kiểm chứng ngày 26/10/2026 dùng venv sẵn có, chưa xác minh tải/cài lại từ môi trường trống.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
RUN_DIR="$(mktemp -d)"
python generate_fake_data.py --output "$RUN_DIR/raw.csv" --seed 42 --n 30
python signal_processing.py --input "$RUN_DIR/raw.csv" --output "$RUN_DIR/core" --data-source simulation --plots
python -m unittest discover -s tests -v
```

Demo đã tái chạy ngày **26/10/2026**: **570 frame, 19 cụm, 7 cụm `ACCEPTED`, 184 điểm đạt QC, 0 dòng sai schema**. Kiểm tra `core/manifest.json`, `sample_summary.csv`, `clean_dataset.csv`, `rejected_log.csv` và `signals.png` dưới `$RUN_DIR`. Đây là kết quả mô phỏng seed 42/config mặc định, không phải mục tiêu tỷ lệ chấp nhận cho mọi dữ liệu. Dùng thư mục đầu ra mới cho mỗi lần chạy; CLI từ chối ghi đè. [Cách đọc đầu ra và xử lý lỗi](docs/USER_MANUAL.md#pipeline).

## Kiểm chứng và giới hạn

Lượt kiểm thử tại máy ngày **26/10/2026** đạt **87 test, 0 lỗi, 0 thất bại, 0 bỏ qua**; gồm hai test C++ với phần cứng giả. `pip check` đạt. Đã chạy demo CSV, so bộ lọc, nhiệt/quang, burst và các nhánh nghiên cứu; không đồng nghĩa CI từ xa hoặc firmware trên bo đã được kiểm tra. [Lệnh và phạm vi kiểm chứng](docs/USER_MANUAL.md#test).

Benchmark cơ bản với development seed 1000–1002, validation 2000–2002, 30 frame/kịch bản chọn MA3. RMSE stable validation của MA3 là **0,312427 mV**, đối chứng `none` **0,519351 mV**, SG5 **0,370080 mV**, trên hỗ trợ chung của phép thử. Kết quả chỉ áp dụng mô hình gần dừng đó. Bộ ngưỡng có thể bỏ sót sai lệch cố định hoặc nhiễu ngoài mô hình; `scientifically_validated` trong manifest vẫn là `false`. [Chỉ số, lỗi còn bỏ sót và giới hạn](docs/TECHNICAL_TUTORIAL.md#gioi-han).

## Roadmap và điều kiện chuyển giai đoạn

1. **Simulation — đã có mô phỏng/thử nghiệm:** giữ seed, raw/truth riêng, cấu hình, mô hình và trường hợp thất bại.
2. **Verification — đã kiểm chứng các hành vi được test:** còn phải chốt mục tiêu, tiêu chí và phương án vận hành; tích hợp nếu đổi ứng viên, xử lý khoảng trống đầu vào/nghiên cứu và kiểm hồi quy trước khi đóng yêu cầu 1.
3. **Validation — mới đánh giá trong mô hình:** cần thống nhất mục tiêu sai số, hỗ trợ, bỏ sót/loại nhầm; đánh giá lựa chọn cố định trên dữ liệu độc lập. Chưa có ngưỡng nghiệm thu vật lý được xác nhận.
4. **Hardware Integration — giai đoạn tiếp theo:** chỉ chuyển sau khi chốt tiêu chí, có bằng chứng phần mềm phù hợp và kế hoạch kiểm bo/timing/dark/noise/tuyến tính. Mô phỏng đạt chưa bảo đảm tích hợp thành công. [Stage gates chi tiết](docs/TECHNICAL_TUTORIAL.md#stage-gates).

## Hồ sơ kiểm chứng tổng hợp ngày 27/10/2026

Đã thêm [script tái lập hồ sơ](scripts/verify_progress_report.py), chạy trong root bằng `.venv/bin/python scripts/verify_progress_report.py --output output/progress-report-new-run` với đường đích chưa tồn tại. Lượt xác nhận cục bộ chạy 22 lệnh thành công,87 unittest đạt không skip,33 kiểm API/fixture riêng và67 đối chiếu hash đạt; demo chính vẫn570 frame/19 cụm/7 cụm ACCEPTED/184 dòng đủ điều kiện. `report_evidence.json`, `commands.json`, `boundary_checks.json`, `logs/` và `READY.json` ghi phạm vi/lệnh/kết quả; output bị Git ignore, không kèm bản clone. READY chỉ xác nhận rehearsal phần mềm trong mô hình, chưa xác nhận phần cứng hoặc bao phủ mọi trường hợp.

Quyết định vận hành là giữ MA3 cho mô phỏng gần dừng theo benchmark cơ bản. Điều đó chưa đóng lựa chọn theo mục tiêu ứng dụng/thiết bị; median5 vẫn thuộc nghiên cứu mở rộng và chưa được runner chấp nhận. Các nhánh nhiệt/quang/burst, sai lệch ổn định lọt QC và khảo sát còn bỏ sót cũng được lưu, không chỉ các ca đạt.

## Đọc tiếp

- [TECHNICAL_TUTORIAL](docs/TECHNICAL_TUTORIAL.md): kiến thức từ cơ bản, cơ chế, công thức, thuật toán và ngưỡng.
- [USER_MANUAL](docs/USER_MANUAL.md): clone, cài đặt, chạy từng nhánh, kiểm tra đầu ra và troubleshooting.
