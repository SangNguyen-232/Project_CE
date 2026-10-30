# YÊU CẦU TÁI CẤU TRÚC PROJECT_CE — NGHIÊN CỨU, LỰA CHỌN VÀ ỨNG DỤNG THUẬT TOÁN ƯỚC LƯỢNG GLUCOSE

Tiến hành kiểm tra, phân tích, sửa đổi, thay thế, loại bỏ hoặc triển khai lại toàn bộ những thành phần cần thiết trong dự án hiện tại để đáp ứng phạm vi nghiên cứu mới một cách chi tiết, đầy đủ, chính xác, khoa học, nhất quán và có khả năng kiểm chứng.

Sử dụng [Proposal.md](docs/Proposal.md) làm tài liệu nền tảng để xác định mục tiêu nghiên cứu, nguyên lý hoạt động, danh sách linh kiện và các yêu cầu kỹ thuật của đề tài.

## I. THAY ĐỔI PHẠM VI NGHIÊN CỨU

Dự án ban đầu được xây dựng theo bốn yêu cầu cốt lõi:

1. Nghiên cứu, so sánh và quyết định thuật toán phù hợp.
2. Sử dụng Python mô phỏng và xử lý tín hiệu sau quá trình thu nhận từ firmware.
3. Sử dụng Python để lọc nhiễu tín hiệu.
4. Thiết lập điều kiện, ngưỡng đánh giá và quy tắc loại bỏ mẫu tín hiệu.

**PHẠM VI MỚI: Chỉ giữ lại yêu cầu số 1. Loại bỏ yêu cầu số 2, 3 và 4 khỏi phạm vi nghiên cứu và các sản phẩm bắt buộc của dự án.**

Đồng thời, mở rộng yêu cầu số 1 bằng nhiệm vụ:

**Sau khi nghiên cứu, so sánh và quyết định thuật toán phù hợp nhất, phải sử dụng chính thuật toán được lựa chọn để tiến hành thử nghiệm trên tập dữ liệu tham chiếu phù hợp, có xét đến thông số từ datasheet của các linh kiện trong Proposal, nhằm tạo ra giá trị nồng độ glucose ước lượng.**

Không tiếp tục phát triển pipeline mô phỏng thu nhận tín hiệu, lọc nhiễu hoặc kiểm soát chất lượng mẫu theo kiến trúc cũ.

Tuy nhiên, vẫn được sử dụng Python để triển khai thuật toán, thực hiện tính toán, thử nghiệm, phân tích và kiểm chứng kết quả.

## II. MỤC TIÊU NGHIÊN CỨU

Trong điều kiện chưa có đầy đủ phần cứng và chưa thu thập được dữ liệu đo thực tế, dự án phải tập trung vào:

1. Nghiên cứu các cơ sở khoa học và thông số phần cứng liên quan.
2. Tìm kiếm, đánh giá và lựa chọn datasheet, dataset phù hợp với đề tài.
3. Tuyển chọn khoảng 3–4 thuật toán hoặc phương pháp tiềm năng.
4. Triển khai thử nghiệm và so sánh các thuật toán.
5. Quyết định thuật toán phù hợp nhất với hệ thống phần cứng dự kiến.
6. Sử dụng thuật toán đã quyết định để thực hiện thử nghiệm chuyên sâu trên tập dữ liệu phù hợp.
7. Tạo ra giá trị nồng độ glucose ước lượng, phân tích kết quả và kiểm chứng bằng chứng khoa học.

Kết quả phải làm rõ cả tính khả thi về mặt toán học, độ chính xác theo dữ liệu tham chiếu và khả năng triển khai trên các linh kiện trong Proposal.

## III. CÁC GIAI ĐOẠN TRIỂN KHAI

### GIAI ĐOẠN 1 — NGHIÊN CỨU DỰ ÁN, DATASHEET VÀ DATASET

1. Phân tích toàn bộ mã nguồn, tài liệu, kết quả nghiên cứu và cấu trúc dự án hiện tại.
2. Đọc kỹ `docs/Proposal.md` để xác định đầy đủ các linh kiện, bước sóng, nguyên lý đo, thông số cần thiết và mục tiêu ước lượng glucose.
3. Tìm kiếm datasheet chính thức tương ứng với các linh kiện.
4. Phân tích những thông số ảnh hưởng đến độ chính xác, độ ổn định, độ phân giải, tốc độ xử lý và tiêu thụ năng lượng.
5. Tìm kiếm các dataset hoặc công trình khoa học cung cấp dữ liệu phù hợp với nguyên lý đo và mô hình ước lượng glucose.
6. Đánh giá nguồn gốc, tính tin cậy, đơn vị đo, điều kiện thực nghiệm, khả năng sử dụng và mức độ tương thích của từng tập dữ liệu.

Phải xác định rõ dữ liệu nào là thông số kỹ thuật, dữ liệu đo thực nghiệm, dữ liệu tham chiếu hoặc dữ liệu mô phỏng.

Ưu tiên những nguồn chứa tín hiệu hoặc đặc trưng đo tương thích với phần cứng dự kiến và có giá trị glucose tham chiếu.

Nếu không tìm được dataset phù hợp, cần trình bày giới hạn và xây dựng bộ dữ liệu thử nghiệm lý thuyết có căn cứ, nhưng không được mô tả dữ liệu đó là dữ liệu đo thực tế.

### GIAI ĐOẠN 2 — TUYỂN CHỌN 3–4 THUẬT TOÁN

Dựa trên kết quả nghiên cứu, lựa chọn khoảng 3–4 thuật toán hoặc phương pháp có tiềm năng nhất cho bài toán ước lượng glucose.

Đối với từng thuật toán, phân tích đầy đủ:

- Nguyên lý hoạt động và công thức toán học.
- Thông số và dữ liệu đầu vào.
- Cách tính toán nồng độ glucose.
- Điều kiện hiệu chuẩn và các giả định.
- Độ chính xác và độ ổn định dự kiến.
- Độ phức tạp thuật toán và thời gian tính toán.
- Nhu cầu RAM, Flash và tài nguyên xử lý.
- Khả năng tiết kiệm năng lượng.
- Mức độ tương thích với các linh kiện trong Proposal.
- Ưu điểm, nhược điểm, giới hạn và khả năng triển khai thực tế.

Không giới hạn lựa chọn trong các thuật toán lọc nhiễu từng được sử dụng trong dự án cũ.

Các thuật toán được tuyển chọn phải phục vụ trực tiếp bài toán ước lượng glucose hoặc là thành phần cần thiết của một phương pháp ước lượng hoàn chỉnh.

### GIAI ĐOẠN 3 — TRIỂN KHAI KIỂM CHỨNG VÀ SO SÁNH

Triển khai thử nghiệm các phương pháp đã lựa chọn trong môi trường Python hoặc công cụ phù hợp.

Các thuật toán phải được đánh giá trong điều kiện nhất quán, sử dụng cùng những tập dữ liệu đánh giá hợp lệ và tiêu chí so sánh.

Nội dung bắt buộc:

1. Triển khai công thức và mã nguồn.
2. Thực hiện các phép tính thử nghiệm.
3. Kiểm tra tính đúng đắn của thuật toán.
4. Đánh giá kết quả bằng những chỉ số phù hợp như MAE, RMSE, Bias và MARD khi dữ liệu cho phép.
5. Phân tích độ ổn định, độ phức tạp và yêu cầu tài nguyên.
6. Đánh giá khả năng triển khai trên phần cứng dự kiến.
7. Trình bày bảng so sánh, biểu đồ và bằng chứng kiểm chứng.

Phân chia dữ liệu hiệu chuẩn, lựa chọn mô hình và đánh giá độc lập để hạn chế rò rỉ dữ liệu.

Không xem kết quả kiểm tra trên dữ liệu mô phỏng là bằng chứng xác nhận độ chính xác khi đo glucose thực tế.

### GIAI ĐOẠN 4 — QUYẾT ĐỊNH THUẬT TOÁN PHÙ HỢP NHẤT

Tổng hợp toàn bộ kết quả nghiên cứu, thử nghiệm và đánh giá để quyết định thuật toán cuối cùng.

Việc lựa chọn phải có căn cứ dựa trên:

1. Độ chính xác theo dữ liệu đánh giá.
2. Độ ổn định và độ tin cậy.
3. Mức độ phù hợp với nguyên lý ước lượng glucose.
4. Yêu cầu hiệu chuẩn.
5. Chi phí tính toán và bộ nhớ.
6. Khả năng tiết kiệm năng lượng.
7. Mức độ tương thích với phần cứng trong Proposal.
8. Khả năng ứng dụng và kiểm chứng thực tế.

Phải giải thích vì sao thuật toán được lựa chọn phù hợp hơn các ứng viên còn lại.

Không lựa chọn chỉ dựa trên một chỉ số đơn lẻ.

Nếu bằng chứng chưa đủ để đưa ra quyết định chắc chắn, phải nêu rõ thuật toán được lựa chọn ở mức đề xuất tạm thời và điều kiện cần xác minh thêm.

### GIAI ĐOẠN 5 — ÁP DỤNG THUẬT TOÁN ĐÃ CHỌN ĐỂ ƯỚC LƯỢNG NỒNG ĐỘ GLUCOSE

**ĐÂY LÀ GIAI ĐOẠN BẮT BUỘC MỚI, ĐƯỢC THỰC HIỆN SAU KHI QUYẾT ĐỊNH THUẬT TOÁN CUỐI CÙNG.**

#### 5.1. Chuẩn bị dữ liệu thử nghiệm

Sử dụng chính thuật toán hoặc phương pháp đã được quyết định ở Giai đoạn 4 để thực hiện thử nghiệm chuyên sâu.

Nguồn dữ liệu phải dựa trên:

- Datasheet chính thức của các linh kiện được liệt kê trong `docs/Proposal.md`.
- Dataset khoa học có thông số đo và điều kiện phù hợp với nguyên lý của đề tài.
- Các thông số tham chiếu, hệ số hiệu chuẩn hoặc mô hình toán học từ công trình nghiên cứu đáng tin cậy.
- Dữ liệu thử nghiệm lý thuyết nếu chưa có dữ liệu thực nghiệm đáp ứng yêu cầu.

Datasheet được dùng để xác định các thông số, điều kiện và giới hạn phần cứng; dataset được dùng để cung cấp mẫu dữ liệu cho thuật toán.

Không được coi thông số kỹ thuật của cảm biến là dữ liệu glucose nếu datasheet không cung cấp quan hệ đo tương ứng.

#### 5.2. Áp dụng thuật toán đã quyết định

Tiến hành thực thi đầy đủ thuật toán trên tập dữ liệu đã chuẩn bị.

Yêu cầu:

1. Xác định chính xác dữ liệu đầu vào cần thiết.
2. Trích xuất các thông số, hệ số và đặc trưng liên quan.
3. Xác lập phương trình, mô hình hoặc hàm ước lượng glucose.
4. Thực hiện hiệu chuẩn bằng dữ liệu hợp lệ nếu thuật toán yêu cầu.
5. Áp dụng thuật toán để tính toán trên từng mẫu dữ liệu thử nghiệm.
6. Sinh ra giá trị nồng độ glucose ước lượng cho các mẫu đủ điều kiện.
7. Chuẩn hóa và ghi rõ đơn vị của kết quả, ưu tiên mg/dL.
8. Lưu lại toàn bộ đầu vào, tham số, kết quả và thông tin nguồn để có thể tái lập.

Phải trình bày chi tiết quá trình tính toán từ dữ liệu ban đầu đến nồng độ glucose ước lượng, bao gồm tối thiểu một ví dụ tính toán từng bước.

Nếu dữ liệu không đủ để tạo giá trị glucose có cơ sở khoa học, phải nêu rõ các biến và điều kiện còn thiếu, không được tự tạo số liệu vô căn cứ.

#### 5.3. Xuất tập kết quả glucose

Xây dựng tập dữ liệu đầu ra ghi nhận tối thiểu:

- Mã định danh mẫu thử nghiệm.
- Nguồn dữ liệu và điều kiện thử nghiệm.
- Các đặc trưng hoặc đại lượng đầu vào cần thiết.
- Thuật toán và phiên bản được sử dụng.
- Các hệ số và tham số hiệu chuẩn.
- Nồng độ glucose ước lượng, kèm đơn vị.
- Giá trị glucose tham chiếu nếu có.
- Sai số tuyệt đối và sai số tương đối khi có giá trị tham chiếu phù hợp.
- Trạng thái kết quả và giới hạn cần lưu ý.

Có thể sử dụng CSV, JSON và các biểu đồ để trình bày kết quả.

#### 5.4. Kiểm chứng kết quả

Thực hiện kiểm chứng đối với các giá trị glucose ước lượng.

Nếu có giá trị glucose tham chiếu độc lập, cần:

1. So sánh giá trị dự đoán và giá trị tham chiếu.
2. Tính các chỉ số sai số phù hợp.
3. Phân tích xu hướng sai lệch.
4. Trực quan hóa bằng biểu đồ.
5. Đánh giá độ ổn định theo các điều kiện thử nghiệm có dữ liệu.
6. Kiểm tra những trường hợp dự đoán không hợp lý.
7. Xác định giới hạn áp dụng của mô hình.

Ưu tiên sử dụng tập kiểm tra độc lập chưa tham gia quá trình hiệu chuẩn hoặc lựa chọn thuật toán.

Nếu chỉ có dữ liệu mô phỏng, phải phân biệt rõ kết quả kiểm chứng toán học với khả năng đo thực tế.

#### 5.5. Kết luận khả năng ứng dụng

Sau thử nghiệm, phải trả lời được:

1. Thuật toán đã lựa chọn có thực sự tạo ra được giá trị glucose ước lượng hay không?
2. Những giá trị đó được tính từ dữ liệu nào?
3. Công thức hoặc mô hình nào tạo ra kết quả?
4. Kết quả có phù hợp với dữ liệu tham chiếu hay không?
5. Sai số và độ bất định được đánh giá như thế nào?
6. Những thông số nào phụ thuộc vào datasheet và phần cứng?
7. Những điều kiện nào còn thiếu để có thể áp dụng trên hệ thống thực tế?
8. Có cần hiệu chỉnh thuật toán trước khi chuyển sang phần cứng hay không?

Việc thử nghiệm bằng phần mềm dựa trên datasheet và dataset không được gọi là thử nghiệm phần cứng thực tế nếu chưa có thiết bị hoạt động và dữ liệu đo thật.

### GIAI ĐOẠN 6 — TÁI CẤU TRÚC VÀ ĐỒNG BỘ TOÀN BỘ DỰ ÁN

Tiến hành sửa đổi toàn bộ những thành phần liên quan nhằm đáp ứng phạm vi mới.

Yêu cầu:

1. Loại bỏ các thành phần chỉ phục vụ ba yêu cầu cốt lõi cũ đã bị hủy bỏ, sau khi kiểm tra sự phụ thuộc.
2. Giữ lại các thành phần còn cần thiết cho nghiên cứu và thử nghiệm thuật toán.
3. Xây dựng cấu trúc mã nguồn tập trung vào thuật toán và quá trình ước lượng glucose.
4. Đồng bộ dữ liệu, tài liệu, công thức và kết quả thực thi.
5. Bổ sung bộ kiểm thử tự động cần thiết.
6. Cập nhật README, hướng dẫn triển khai, tài liệu nghiên cứu và báo cáo.
7. Bảo đảm không tồn tại mâu thuẫn giữa mục tiêu mới và tài liệu dự án.
8. Không thay đổi mục tiêu khoa học hoặc linh kiện trong Proposal mà không có phân tích và giải thích rõ ràng.

## IV. SẢN PHẨM CUỐI CÙNG BẮT BUỘC

Sau khi triển khai, toàn bộ dự án phải cung cấp:

1. Báo cáo về phạm vi nghiên cứu mới và các thay đổi so với dự án cũ.
2. Danh mục datasheet và tài liệu khoa học có nguồn gốc rõ ràng.
3. Dataset tham chiếu hoặc mô hình dữ liệu có căn cứ phục vụ thử nghiệm.
4. Tài liệu phân tích chi tiết 3–4 thuật toán ứng viên.
5. Mã nguồn triển khai và kết quả kiểm chứng các thuật toán.
6. Bảng so sánh và bằng chứng lựa chọn thuật toán cuối cùng.
7. Mã nguồn áp dụng chính thuật toán được lựa chọn để ước lượng glucose.
8. Tập dữ liệu kết quả chứa nồng độ glucose ước lượng khi đủ dữ liệu.
9. Biểu đồ và báo cáo phân tích kết quả glucose.
10. Kết quả kiểm thử và bằng chứng có thể tái lập.
11. Báo cáo kết luận về thuật toán, kết quả ứng dụng và giới hạn.
12. Danh sách những vấn đề cần xác minh khi có phần cứng và dữ liệu đo thực tế.

## V. NGUYÊN TẮC BẮT BUỘC

- **Tập trung:** Không quay lại triển khai ba yêu cầu cốt lõi đã bị loại bỏ.
- **Khoa học:** Mọi công thức, dữ liệu và kết quả phải có cơ sở.
- **Nhất quán:** Thuật toán được chọn phải chính là thuật toán được áp dụng ở giai đoạn thử nghiệm glucose cuối cùng.
- **Khách quan:** Không thay đổi thuật toán hoặc dữ liệu nhằm cố tình tạo ra kết quả đẹp.
- **Minh bạch:** Phân biệt datasheet, dataset, dữ liệu mô phỏng và dữ liệu thực tế.
- **Có bằng chứng:** Cung cấp nguồn tham khảo, mã nguồn, dữ liệu và kết quả kiểm thử.
- **Có thể tái lập:** Mọi phép tính và kết quả phải có khả năng thực hiện lại.
- **Phù hợp thực tiễn:** Thuật toán phải hướng đến khả năng triển khai trên các linh kiện trong Proposal.
- **Không ngụy tạo:** Không tự tạo kết quả glucose, độ chính xác hay thử nghiệm phần cứng không có căn cứ.

## VI. YÊU CẦU CUỐI CÙNG

Trực tiếp thực hiện việc tái cấu trúc và triển khai các nội dung có thể thực hiện được trong dự án hiện tại, không chỉ dừng lại ở việc lập kế hoạch.

**MỤC TIÊU CUỐI CÙNG PHẢI ĐẠT ĐƯỢC:**

Nghiên cứu 3–4 thuật toán → Thử nghiệm và so sánh → Quyết định thuật toán phù hợp nhất → Sử dụng chính thuật toán được quyết định để thử nghiệm trên tập dữ liệu phù hợp với datasheet và cơ sở khoa học của đề tài → Sinh ra giá trị nồng độ glucose ước lượng khi có đủ dữ liệu → Kiểm chứng, phân tích sai số và kết luận.

Báo cáo cuối cùng phải xác định được thuật toán đã lựa chọn, cơ sở lựa chọn, dữ liệu được sử dụng, phương pháp tính toán, kết quả glucose ước lượng, bằng chứng kiểm chứng, những giới hạn còn tồn tại và mức độ sẵn sàng để chuyển sang triển khai phần cứng thực tế.