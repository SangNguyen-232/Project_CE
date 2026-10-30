# Phạm vi và cấu trúc hiện hành

## 1. Tài liệu nền tảng và cấu hình thực thi

[Proposal.md](Proposal.md) và [REQUIREMENTS.vi.md](REQUIREMENTS.vi.md) được giữ nguyên nội dung làm tài liệu nền tảng/lịch sử yêu cầu. Các mô tả firmware, lọc tín hiệu và EDA chưa dự đoán trong Proposal không phải các bước đang chạy của bản phần mềm hiện tại. [config/study.json](../config/study.json), mã nguồn và bộ [results/run](../results/run/REPORT.vi.md) xác định phương pháp thực thi hiện hành.

Đối tượng vẫn là dung dịch in-vitro trong cuvette, nguyên lý truyền qua và ba kênh gần 850/940/1050 nm. BOM dự kiến gồm TSAL6200, VSLY5850, LED≈1050 nm chưa chốt mã, OPT101, ADS1115, ESP32-S3/Yolo UNO, TMP117, TSL2591 và ba MOSFET chưa chốt mã. Phần thông số/nguồn đã chuyển vào cấu hình; sai khác với Proposal được giải thích ở [HARDWARE.md](HARDWARE.md).

## 2. Công việc được thực hiện

1. Dùng dữ liệu đo bên ngoài có provenance/checksum; giữ toàn bộ 393 dòng và phân biệt thông số hãng với mẫu glucose.
2. So sánh 29 cấu hình của OLS/Ridge/PLS1/RBF-SVR trên cùng fit/tune; scaler chỉ học fit và các phép lặp cùng thành phần giữ chung nhóm.
3. Chọn cách triển khai đại diện trên tune, dùng dung sai hòa và payload; hiện là OLS của họ affine, gần tương đương PLS3. Đây là đề xuất kỹ thuật, chưa xác nhận khả năng đo glucose hữu ích.
4. Đóng băng và xuất 120 ước lượng test, sai số, bootstrap nhóm, so cặp baseline và worked example cho từng phương pháp.
5. Thử thêm OLS có nhiệt độ nguồn với median fit-only và đối chứng PLS toàn phổ. Chúng là thăm dò, không được đưa vào lựa chọn bốn họ ba kênh.
6. Chạy nghiên cứu một lượt và pytest một lượt bằng [run_once.py](../scripts/run_once.py); giữ một bộ kết quả, test XML và receipt kiểm chứng trong `results/run/`.

## 3. Phần không thuộc triển khai

Không có firmware, serial acquisition, pipeline mô phỏng thu nhận, bộ lọc nhiễu hoặc quy tắc loại mẫu quang học. StandardScaler và median nhiệt độ là các bước trong hiệu chuẩn thống kê; kiểm tra cấu trúc/hữu hạn làm dừng phép tính sai, không âm thầm loại dòng để giảm sai số. Phân tích datasheet/độ lượng tử hóa là giải tích có điều kiện, không phải dữ liệu phần cứng giả.

Nhiệt độ metadata nguồn không phải số đọc TMP117. Dataset không chứa TSL2591, lux hay điện áp LED-off; không tự tạo các đại lượng này. Đối chứng 4200 bước sóng chỉ khảo sát thông tin trong dữ liệu nguồn, không thay BOM hoặc tái triển khai weighting/CV của bài báo.

## 4. Trạng thái kết luận

Bản hiện hành không phụ thuộc receipt, mã hoặc kết quả lịch sử để thực thi; tất cả mô hình được học từ dữ liệu đầu vào trong lần chạy hiện tại. Giữ một bộ kết quả không làm mất thực tế rằng test này đã được xem trước khi thiết kế các bổ sung: kết luận nhiệt độ/toàn phổ là hồi cứu và thăm dò.

Chưa có số đo từ board hoặc kiểm chứng năng lượng. PBS+các chất gây nhiễu, cuvette 1 mm và máy quang phổ nguồn khác nước cất/chiều dài chưa chốt của Proposal và tích phân phổ ba LED. Những việc cần làm trên thiết bị thật nằm ở [HARDWARE_READINESS.md](HARDWARE_READINESS.md). Không xem việc mã chạy đúng là bằng chứng độ chính xác thiết bị hoặc đo người.
