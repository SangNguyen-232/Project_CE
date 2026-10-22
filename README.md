# Project_CE — Nghiên cứu xử lý tín hiệu NIR theo hướng Simulation-First

[![Python 3.11](https://img.shields.io/badge/Python-3.11.7-blue.svg)](requirements.txt)
[![Tests](https://img.shields.io/badge/Unit%20Tests-87%20PASS-brightgreen.svg)](tests/)
[![Pipeline](https://img.shields.io/badge/Pipeline-v3.1.0-blueviolet.svg)](nir_pipeline/)

Dự án nghiên cứu tín hiệu NIR 850/940/1050 nm bằng **mô phỏng Python trước khi tích hợp phần cứng thực tế**. Cấu hình `PROVISIONAL`, phần cứng `UNVERIFIED`; bù nhiệt và đối chứng quang mặc định tắt. Kết quả hiện có thuộc phạm vi `SIMULATION_ONLY`.

<a id="bon-yeu-cau"></a>

## Bốn yêu cầu hiện tại

1. Nghiên cứu, so sánh, lựa chọn và kiểm chứng thuật toán phù hợp.
2. Mô phỏng dữ liệu theo đầu ra sau firmware, xử lý bằng Python, giữ truth riêng.
3. Triển khai và đánh giá lọc nhiễu bằng sai số, đồ thị và lượng dữ liệu hỗ trợ.
4. Xây dựng, kiểm tra điều kiện loại/chấp nhận frame và QC cụm.

Có thể thực hiện cả bốn yêu cầu khi chưa có bo/cảm biến. Ánh xạ và phạm vi nghiệm thu tại [DEFENSE_GUIDE.md mục 12](docs/DEFENSE_GUIDE.md#simulation-first-four-requirements).

## Bắt đầu và tra cứu

- [MANUAL.md](docs/MANUAL.md): cài đặt → kiểm thử → demo frame → benchmark → các khảo sát mở rộng; phần thu thật dành cho giai đoạn sau.
- [SPECIFICATIONS.md](docs/SPECIFICATIONS.md): công thức, ngưỡng, phân đoạn, hiệu chỉnh và quyết định QC vận hành.
- [RESEARCH.md](docs/RESEARCH.md): mô hình nhiễu, hai thiết kế benchmark, ứng viên, lưới quét, tiêu chí và hợp đồng báo cáo.
- [ARCHITECTURE.md](docs/ARCHITECTURE.md): vai trò module, giao thức, đầu vào/đầu ra, provenance và CI.
- [DEFENSE_GUIDE.md](docs/DEFENSE_GUIDE.md): bản giải trình đầy đủ, kết quả tham chiếu, phản biện và ánh xạ mã/kiểm thử.
- [Hồ sơ lịch sử](docs/archive/AUDIT_09b0351.md): chuyển đổi từ mã ban đầu; không dùng làm đặc tả hiện hành.

Pipeline mặc định là trừ nền → cổng vật lý → bù nhiệt có điều kiện → Hampel → MA3 trên đoạn liên tục → QC cụm. Nhánh nghiên cứu so sánh 14 cấu hình; đề xuất không tự thay [config](calibration_config.json). Số liệu và giới hạn của từng nghiên cứu được giữ tại [cẩm nang bảo vệ](docs/DEFENSE_GUIDE.md#extended-research-results).

Dữ liệu, báo cáo và cache cục bộ đã được dọn; chạy lệnh trong manual để tái tạo. `ACCEPTED` chỉ có nghĩa đạt cấu hình QC đang áp dụng. Tích hợp, hiệu chuẩn và xác nhận thiết bị thuộc giai đoạn tiếp theo.
