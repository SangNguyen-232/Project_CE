# Project_CE — Nghiên cứu xử lý tín hiệu NIR theo hướng Simulation-First

[![Python 3.11](https://img.shields.io/badge/Python-3.11.7-blue.svg)](https://www.python.org/)
[![Firmware ESP32-S3](https://img.shields.io/badge/Firmware-ESP32--S3-orange.svg)](https://platformio.org/)
[![Tests](https://img.shields.io/badge/Unit%20Tests-75%20PASS-brightgreen.svg)](tests/)
[![Pipeline Version](https://img.shields.io/badge/Pipeline-v3.1.0-blueviolet.svg)](nir_pipeline/)

Mục tiêu hiện tại là **nghiên cứu, so sánh, lựa chọn và kiểm chứng thuật toán bằng mô phỏng Python trước khi tích hợp phần cứng**. Dữ liệu mô phỏng đại diện mức quang tại 850, 940 và 1050 nm, có tín hiệu thật ngầm định (latent truth) và các biến cố được chèn để đánh giá.

Pipeline tham chiếu: trừ nền → cổng vật lý → bù nhiệt có điều kiện → Hampel → MA3 trên đoạn liên tục → QC cụm. MA3 là baseline đang dùng; `none` và SG5 là các phương án đối chứng, lựa chọn cuối cùng cần gắn với điều kiện mô phỏng và tiêu chí đánh giá. Nhánh burst mô phỏng xử lý riêng các điều hòa 50/100/150 Hz.

**Trạng thái:** cấu hình `PROVISIONAL`, phần cứng `UNVERIFIED`; bù nhiệt và đối chứng quang mặc định tắt. Có thể thực hiện giai đoạn nghiên cứu hiện tại mà không cần bo, cảm biến hoặc nạp firmware. Tham số nằm trong [calibration_config.json](calibration_config.json); chưa xác nhận khả năng định lượng glucose.

## Bắt đầu

1. [Thiết lập Python 3.11 và dependencies](docs/MANUAL.md#instruct-1).
2. [Chạy kiểm thử](docs/MANUAL.md#instruct-3), rồi [demo mô phỏng 19 kịch bản](docs/MANUAL.md#demo-frame), không cần thiết bị.
3. [So sánh và kiểm chứng bằng seed độc lập](docs/MANUAL.md#simulation-study); khảo sát ảnh hưởng mức nhiễu và tương quan kênh. Quy trình chọn phương án: [đề cương Simulation-First](docs/SPECIFICATIONS.md#simulation-first).
4. Xem `sample_summary.csv`, `clean_dataset.csv`, `signals.png` và báo cáo benchmark. [Danh mục đầu ra](docs/ARCHITECTURE.md#outputs) giải thích các tệp.
5. Sau khi có kết luận mô phỏng và điều kiện phần cứng phù hợp, thực hiện [tích hợp Serial](docs/MANUAL.md#instruct-5). Mở [Project_CE.code-workspace](Project_CE.code-workspace) nếu dùng VS Code/PlatformIO.

## Đọc đúng tài liệu

| Tài liệu | Nội dung chịu trách nhiệm |
| :--- | :--- |
| [SPECIFICATIONS.md](docs/SPECIFICATIONS.md) | Công thức, điều kiện biên, bộ lọc, QC và giới hạn thực thi |
| [DEFENSE_GUIDE.md](docs/DEFENSE_GUIDE.md) | Lý do chọn phương án, kết quả mô phỏng và hỏi đáp bảo vệ bốn yêu cầu |
| [MANUAL.md](docs/MANUAL.md) | Cài đặt, lệnh demo/benchmark/thu thật, characterization và xử lý sự cố |
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Vai trò module, giao thức, tệp đầu ra và nơi cần đồng bộ khi đổi hợp đồng |
| [AUDIT_09b0351.md](docs/archive/AUDIT_09b0351.md) | Hồ sơ chuyển đổi từ mã ban đầu và lịch sử sửa lập luận; không dùng làm đặc tả hiện hành |

Các công thức và quy trình được duy trì tại tài liệu phụ trách; `DEFENSE_GUIDE.md` giữ bản giải trình đầy đủ để dùng độc lập khi bảo vệ và phải được đồng bộ khi hành vi thay đổi. Kết quả `ACCEPTED` chỉ có nghĩa đạt cấu hình QC đang áp dụng; dữ liệu nguồn và lý do loại vẫn được giữ để truy vết.

CI mặc định chạy kiểm thử và các quy trình mô phỏng. Build firmware là lựa chọn riêng khi chạy workflow thủ công, phục vụ giai đoạn tích hợp sau.

Đối chiếu mã và kết quả ngày **22/10/2026**: 75 kiểm thử đạt, gồm hai kiểm thử C++ native với phần cứng giả. Nghiên cứu hiện có hai điều kiện nhiễu, mỗi điều kiện dùng 20 seed development và 20 seed validation không trùng; MA3 được chọn trên development và có RMSE validation lần lượt 0,294416 và 0,575064 mV trên nhóm `stable`. Xem [điều kiện, số liệu và giới hạn](docs/DEFENSE_GUIDE.md#validation-results) trước khi sử dụng kết luận này; đây vẫn là bằng chứng mô phỏng trong ba cấu hình, chưa phải xác nhận trên thiết bị thật.
