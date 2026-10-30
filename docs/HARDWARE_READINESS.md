# Các vấn đề phải xác minh trước ứng dụng phần cứng

## 1. Mức sẵn sàng hiện tại

Mô hình đã tạo được giá trị mg/dL từ AU của dataset đo bên ngoài, có đối chiếu nhãn tham chiếu và mã kiểm thử. Chưa có phép đo từ board Proposal. Quyết định hiện hành chọn OLS làm đại diện họ hiệu chuẩn affine với dung sai hòa; PLS3 gần tương đương trên dữ liệu này. Đề xuất này dựa trên tính gọn, chưa xác nhận độ chính xác đo glucose. Sai số độc lập còn lớn, không thể dùng đầu ra cho quyết định sức khỏe hoặc khẳng định thiết bị đo đã hoạt động.

## 2. Phần cứng và đường quang

- Chốt mã LED≈1050 nm; lấy datasheet đúng mã/lô và đo đủ tín hiệu trong vùng đáp ứng yếu của silicon. Không suy từ đáp ứng OPT101 0.45 A/W tại 650 nm sang 1050 nm.
- Xác nhận phổ phát thực tế, công suất theo dòng/nhiệt, hình học VSLY5850 góc ±3° và bố trí ba LED qua cùng chiều dài cuvette. Đo phổ tích phân và hiệu ứng tái đặt cuvette; ba cột phổ máy nghiên cứu không thay phép đo này.
- Chốt MOSFET logic ở VGS=3.3 V và điện trở mỗi nhánh theo VF riêng, nhiệt và công suất; giá trị 75 Ω không tự đảm bảo đúng dòng cho cả ba LED. Đánh giá dòng 50 mA là lựa chọn thiết kế, không thông số đo đã xác minh.
- Xác minh điện áp nguồn, offset/độ lợi và swing OPT101 theo tải; `VS−1.3 V` là điều kiện thông số, không ngưỡng bão hòa cứng cho mọi board.
- Xác nhận PGA, cấu hình single-ended, dải analog và nhiễu thực tế ADS1115. LSB 62.5 µV ở ±2.048 V không đồng nghĩa độ chính xác 16 bit hoặc một độ phân giải mg/dL xác định.
- Xác định revision Yolo UNO, Flash/PSRAM thực, chân GPIO47/48, chân I2C và tải nguồn; trang board có thông tin Flash chưa nhất quán. Không suy toàn bộ RAM khả dụng từ dung lượng SRAM của chip.
- Mặc dù đã có ứng viên dùng nhiệt độ metadata nguồn, chưa xác nhận phép đo TMP117: cần đo vị trí cảm biến có phản ánh nhiệt dung dịch hay không. Kiểm tra đáp ứng TSL2591 với ánh sáng lọt, vị trí che chắn và độ trễ tích phân. Không dùng lux hoặc nhiệt độ như glucose tham chiếu.

## 3. Dữ liệu cần thu và hiệu chuẩn lại

Chuẩn bị dung dịch glucose nước cất theo phạm vi Proposal, ghi khối lượng/thể tích/dung sai, chiều dài cuvette, nhiệt độ và thành phần. Cần nhãn nồng độ có bất định rõ ràng; nếu chuyển sang mẫu sinh học phải có thiết kế, chuẩn tham chiếu và phê duyệt phù hợp riêng. Không lấy dữ liệu in-vitro PBS để tuyên bố nồng độ đường huyết người.

Thu nhiều lần pha độc lập, nhiều ngày, nhiều cuvette và điều kiện dự định dùng; thứ tự đo cần tránh nồng độ trùng với trôi nhiệt/thời gian. Cần bao phủ dải ứng dụng thực, đặc biệt vùng nồng độ thấp nơi mô hình hiện tại lệch lớn. Giữ ID lần pha và ngày đo để tách calibration/tune/test theo đơn vị độc lập, không chia ngẫu nhiên từng phép lặp.

Định nghĩa đầu vào quang học và cơ số logarithm một cách kiểm chứng. Học lại hệ số từ đặc trưng phần cứng thực; chưa có cơ sở chuyển thẳng hệ số AU sang ADC count/volt. Đánh giá lại cả bốn ứng viên bằng một test phần cứng mới, chỉ sau khi quy tắc và mô hình đã đóng băng. Không quay lại dùng test tham chiếu hiện tại để tinh chỉnh nhằm công bố cải thiện độc lập.

## 4. Triển khai và tiêu chí xác minh tiếp theo

Port hàm toán học đã hiệu chuẩn vào MCU, kiểm tra tương đương float32 trên vector chuẩn, đo Flash, stack/heap, thời gian một suy luận và năng lượng theo chế độ LED/ADC/MCU thực. Payload hệ số không bao gồm mã chương trình hay bộ đệm; benchmark Python không phải thời gian trên ESP32-S3. Đo cả độ trôi dài hạn và ảnh hưởng nguồn/nhiệt/quang, không chỉ tốc độ CPU.

Thực hiện đánh giá độc lập nhiều ngày và báo cáo MAE/RMSE/Bias/MARD với số mẫu và bất định phù hợp. Tiêu chí chấp nhận độ chính xác cần thống nhất cho mục tiêu nghiên cứu in-vitro trước đo; nghiên cứu hiện tại chưa đưa ra chuẩn lâm sàng hoặc tiêu chí đạt thiết bị. Nếu không cải thiện rõ so baseline và chưa chứng minh độ chọn lọc glucose, cần xem lại khả năng nhận dạng của ba kênh trước khi tuyên bố tính khả thi đo thực tế.

Đây là danh sách xác minh tương lai, không phải các hạng mục thu nhận/lọc/QC đã được triển khai trong dự án mới.

Bằng chứng hiện hành và bootstrap so cặp nằm trong [báo cáo](../results/run/REPORT.vi.md). Đối chứng toàn phổ có đầu vào rộng hơn phần cứng dự kiến, chưa phải bằng chứng ba LED hoặc detector của Proposal đủ chọn lọc glucose.
