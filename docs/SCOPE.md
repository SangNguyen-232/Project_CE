# Phạm vi mới và biên bản xây dựng lại

## 1. Quyền ưu tiên tài liệu

Yêu cầu hiện hành là [REQUIREMENTS.vi.md](REQUIREMENTS.vi.md), được sao nguyên từ bản người dùng cung cấp ngày 30/10/2026. [Proposal.md](Proposal.md) giữ nguyên nội dung gốc để xác định đối tượng cuvette, nguyên lý truyền qua và cấu hình linh kiện. SHA256 Proposal: `ba2c538c71d47b677b8e500891654c25f53865d87344fb1641919f3254d4a74b`.

Proposal mô tả Giai đoạn 1 chủ yếu xây phần cứng, firmware, lọc/chuẩn hóa và EDA chưa dự đoán; các mục 1.2–1.3, 4–8 cùng nhiệm vụ T3/T7/T8 phản ánh phạm vi đó. Trong bản triển khai mới, yêu cầu của người dùng thay thế các sản phẩm này bằng nghiên cứu, so sánh và ứng dụng mô hình ước lượng. Các đoạn lịch sử trong Proposal không phải yêu cầu phải tiếp tục triển khai firmware hoặc bộ lọc. Không sửa âm thầm tài liệu gốc để che khác biệt; tài liệu hiện hành đều theo phạm vi ở đây.

Đối tượng nghiên cứu vẫn là dung dịch in-vitro, không chuyển thành đo người. TMP117/TSL2591, ba kênh LED, OPT101, ADS1115 và MCU vẫn được phân tích. Chưa chốt LED≈1050 nm/MOSFET trong Proposal được giữ là vấn đề mở. Hiệu chỉnh thông số datasheet được giải thích tại HARDWARE.md, không thay mã linh kiện.

## 2. Hạng mục thực hiện

1. Xác minh nguồn datasheet và dữ liệu thực nghiệm tham chiếu.
2. Triển khai OLS, Ridge, PLS1 và RBF-SVR như bốn mô hình trực tiếp ước lượng glucose.
3. Dùng cùng ba đặc trưng và cùng split cho mọi mô hình. Fit/tune tách nhóm thành phần; test nguồn dành riêng sau khi đóng băng quyết định.
4. Chọn bằng sai số tổng, sai lệch, ổn định theo nhóm và payload; ghi rõ đây là quy ước kỹ thuật, không phải chuẩn xác nhận lâm sàng.
5. Dùng nguyên mô hình được chọn xuất mg/dL, tham số, nguồn, sai số, trạng thái, biểu đồ và ví dụ tính từng bước.
6. Kiểm chứng nguồn, công thức, mô hình xuất, sự độc lập test và khả năng chạy lại.

## 3. Hạng mục đã loại khỏi dự án mới

Không triển khai mô phỏng quá trình thu nhận từ firmware, xử lý tín hiệu sau firmware, bộ lọc nhiễu hoặc các ngưỡng/quy tắc loại mẫu. Không có mô-đun acquisition/filter/QC, cổng serial, firmware hoặc dữ liệu tín hiệu giả. Chuẩn hóa số học `StandardScaler` nằm trong mô hình hiệu chuẩn; kiểm tra CSV hữu hạn/ngăn chia tập sai là kiểm tra tính hợp lệ của phép tính, không phải cơ chế lọc chất lượng mẫu đo. Nhãn trạng thái đầu ra chỉ diễn giải kết quả; không dùng để loại dòng hoặc làm đẹp sai số.

Phân tích ADS1115 lượng tử hóa là phép tính giải tích có điều kiện, không phải pipeline giả lập điện áp/ADC. Chỉ số bootstrap mô tả bất định tập dữ liệu, không tạo tín hiệu hoặc nhãn glucose mới.

## 4. Biên bản xóa và tạo lại

Theo yêu cầu trực tiếp của người dùng, toàn bộ nội dung mã nguồn, tài liệu nghiên cứu cũ, dữ liệu, kết quả, kiểm thử, workflow và môi trường ảo trong thư mục dự án đã được xóa trước khi tạo cấu trúc mới. Danh sách mục đầu thư mục đã xóa nằm trong [cleanup.json](../data/provenance/cleanup.json). Không tái sử dụng mô hình hoặc kết quả tính cũ.

Các thư mục `.git`, `.agents`, `.codex`, `.aws` là metadata được hệ thống bảo vệ chỉ đọc nên không bị xóa. Proposal được tạm giữ bên ngoài rồi đưa lại nguyên byte; bản yêu cầu mới cũng được đưa vào làm cơ sở kiểm chứng. Dataset mới được tải lại từ kho chính thức và kiểm checksum, không sao từ CSV cũ. Các kết quả hiện hành sinh từ mã nguồn mới trong `src/glucose_ce/`.

## 5. Mức hoàn thành khoa học

Đã thực thi được chuỗi nghiên cứu → so sánh → chọn → ước lượng → kiểm chứng. Thuật toán được đề xuất tạm thời vì độ chính xác tham chiếu còn hạn chế và không có dữ liệu hiệu chuẩn trên thiết bị dự kiến. Việc hoàn thành phần mềm không đồng nghĩa hoàn thành xác nhận thiết bị. Những công việc cần đo thật nằm trong HARDWARE_READINESS.md, không được báo là đã thực hiện.
