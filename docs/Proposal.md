## ĐẠI HỌC QUỐC GIA THÀNH PHỐ HỒ CHÍ MINH KHOA KHOA HỌC VÀ KỸ THUẬT MÁY TÍNH TRƯỜNG ĐẠI HỌC BÁCH KHOA
 
## ĐỒ ÁN MÔN HỌC KỸ THUẬT MÁY TÍNH (CO4041)
 
## PHÁT TRIỂN HỆ THỐNG ƯỚC LƯỢNG NỒNG ĐỘ ĐƯỜNG HUYẾT KHÔNG XÂM LẤN SỬ DỤNG QUANG PHỔ CẬN HỒNG NGOẠI VÀ TRÍ TUỆ NHÂN TẠO
 
## Giảng viên hướng dẫn: ThS. Phạm Công Thái
 
| STT | Họ và tên | Mã số sinh viên |
| --- | --- | --- |
| 1 | Trần Thiện Huy | 2311254 |
| 2 Trương Phan Hoàng Vỹ |   | 2214062 |
| 3 | Nguyễn Văn Sang | 2212912 |
 
TP.Hồ Chí Minh, 10/2026
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM
 
## Mục lục
 
 
- [8 SẢN PHẨM BÀN GIAO 26](#page-0)
- [9 TÀI LIỆU THAM KHẢO 27](#page-0)
Trường Đại học Bách Khoa - ĐHQG-HCM
 
Khoa Khoa học và Kỹ thuật Máy tính
 
## DANH SÁCH HÌNH ẢNH
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM
 
## DANH SÁCH BẢNG
 
 
## 1 TỔNG QUAN ĐỀ TÀI
 
## 1.1 Đặt vấn đề và tính cấp thiết
 
## 1.2 Mục tiêu Giai đoạn 1
 
Mục tiêu của Giai đoạn 1 được giới hạn cụ thể như sau:
 
- 1. Nghiên cứu nguyên lý quang phổ cận hồng ngoại và cơ sở khoa học của việc ước lượng glucose qua tín hiệu NIR.
- 2. Thiết kế và thi công một hệ thống phần cứng có khả năng thu nhận tín hiệu quang học NIR từ dung dịch glucose pha trong nước cất (thực nghiệm in-vitro) với độ ổn định và chất lượng tín hiệu (SNR) đủ để phân tích.
- 3. Xây dựng quy trình thu thập dữ liệu thực nghiệm: pha các dung dịch glucose ở nhiều mức nồng độ đã biết trước (nồng độ pha là giá trị tham chiếu, xác định bằng cân định lượng/pha loãng chính xác, không thông qua đo trên người), đo tín hiệu NIR tương ứng với từng nồng độ.
- 4. Xử lý, chuẩn hóa và tổ chức dữ liệu thu được thành một bộ dataset NIR–glucose (in- vitro) có cấu trúc rõ ràng, sẵn sàng phục vụ cho việc xây dựng mô hình AI ở Giai đoạn 2 (Đồ án tốt nghiệp).
## 1.3 Phạm vi và giới hạn
 
## Phạm vi thực hiện trong Giai đoạn 1:
 
- Thiết kế và thi công phần cứng thu nhận tín hiệu NIR (nguồn phát, bộ thu, AFE, ADC, MCU, firmware).
- Thực nghiệm in-vitro trên dung dịch glucose pha trong nước cất: pha một dãy nồng độ glucose đã biết trước (bằng phương pháp cân/pha loãng định lượng), đo tín hiệu NIR tương ứng với từng nồng độ trong cuvette, trong điều kiện phòng thí nghiệm có kiểm soát (nhiệt độ ổn định, hộp che sáng).
- Tích hợp bắt buộc hai cảm biến vào phần cứng và firmware thu nhận dữ liệu: cảm biến nhiệt độ TMP117 và cảm biến ánh sáng TSL2591. Mọi khung đo đều phải kèm cả hai giá trị này.
- Phân tích thăm dò dữ liệu (EDA) ở mức trực quan hóa – quan sát xu hướng thay đổi tín hiệu theo nồng độ glucose đã biết trước, không xây dựng mô hình dự đoán.
Ghi chú thống nhất toàn tài liệu: mọi mô tả phần cứng, sơ đồ khối và quy trình thực nghiệm trình bày từ Phần III đến Phần VIII đều được hiệu chỉnh để khớp tuyệt đối với phạm vi trên – đối tượng mẫu đo trong Giai đoạn 1 luôn là cuvette chứa nước cất hoặc dung dịch glucose, không phải mô ngón tay người.
 
 
## 2 CƠ SỞ LÝ THUYẾT
 
## 2.1 Nguyên lý quang phổ cận hồng ngoại (NIR Spectroscopy)
 
## 2.1.1 Vùng phổ cận hồng ngoại và tương tác với mô sinh học
 
Vùng cận hồng ngoại (Near-Infrared, NIR) trải dài từ khoảng 700 nm đến 2500 nm, nằm giữa vùng ánh sáng khả kiến và vùng hồng ngoại trung. Khi ánh sáng NIR chiếu vào mô sinh học (ví dụ ngón tay), nó tương tác với các thành phần trong mô theo hai cơ chế chính: hấp thụ (absorption) và tán xạ (scattering).
 
Mỗi phân tử hóa học có cấu trúc liên kết đặc trưng (C–H, O–H, N–H...) hấp thụ ánh sáng mạnh nhất ở những bước sóng nhất định, tạo thành các "vân hấp thụ"(absorption bands) đặc trưng cho từng chất. Glucose có các đỉnh hấp thụ đặc trưng chủ yếu trong vùng NIR do liên kết O–H và C–H trong cấu trúc phân tử, tập trung quanh một số vùng bước sóng cụ thể (ví dụ lân cận 1450–1600 nm và một số vùng khác tùy tài liệu tham khảo). Tuy nhiên, các đỉnh hấp thụ này có cường độ rất yếu và chồng lấn với các đỉnh hấp thụ mạnh hơn nhiều của nước, mỡ, protein và hemoglobin vốn chiếm tỷ trọng lớn hơn nhiều trong mô – đây chính là thách thức kỹ thuật cốt lõi của toàn bộ hướng nghiên cứu này.
 
## 2.1.2 Định luật Beer–Lambert
 
Cơ sở toán học mô tả mối quan hệ giữa cường độ ánh sáng hấp thụ và nồng độ chất hấp thụ là định luật Beer–Lambert:
 
Trong đó:
 
- I0: cường độ ánh sáng tới
- I: cường độ ánh sáng sau khi truyền qua/phản xạ từ mẫu
- ε: hệ số hấp thụ mol đặc trưng của chất (tại một bước sóng cụ thể)
- c: nồng độ chất hấp thụ
- l: chiều dài đường truyền quang qua mẫu
Định luật này là nền tảng lý thuyết cho việc suy luận: nếu đo được sự thay đổi độ hấp thụ ánh sáng tại các bước sóng đặc trưng của glucose, về mặt lý thuyết có thể suy ra được sự thay đổi nồng độ glucose. Tuy nhiên, trong mô sinh học thực tế, định luật Beer–Lambert đơn giản không áp dụng hoàn toàn chính xác do hiện tượng tán xạ mạnh (mô là môi trường tán xạ không đồng nhất), nên các mô hình mở rộng như Modified Beer–Lambert Law thường được sử dụng trong thực nghiệm.
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM Khoa Khoa học và Kỹ thuật Máy tính
 
## 2.1.3 Phương thức đo Transmittance
 
Trong nghiên cứu này, hệ thống lựa chọn phương thức đo Transmittance (đo xuyên qua) làm nguyên lý quang học xuyên suốt cho toàn bộ đề tài (cả Giai đoạn 1 và Giai đoạn 2). Với phương thức này, nguồn phát ánh sáng và bộ thu quang được bố trí ở hai phía đối diện của mẫu đo, tạo thành cấu hình truyền qua.
 
Tầm nhìn dài hạn của hệ thống là đo xuyên qua mô ngón tay: khi ánh sáng NIR được phát vào một phía của ngón tay, một phần ánh sáng sẽ truyền qua các lớp mô và được bộ thu quang ở phía đối diện ghi nhận, từ đó cung cấp dữ liệu đầu vào cho quá trình xây dựng mô hình trí tuệ nhân tạo ở giai đoạn sau. Về mặt cơ khí cho hướng phát triển này, hệ thống có thể được thiết kế dưới dạng một đầu đo kẹp ngón tay, trong đó LED NIR được đặt ở một phía và photodiode ở phía đối diện, giúp cố định tương đối vị trí của nguồn sáng và bộ thu.
 
Trong phạm vi Giai đoạn 1 (xem mục 1.3 và Bảng 10), nguyên lý Transmittance nêu trên được áp dụng cho cấu hình đo qua cuvette chứa dung dịch (nước cất/dung dịch glucose pha sẵn) thay cho ngón tay, nhằm cô lập biến số cần khảo sát (nồng độ glucose) khỏi các yếu tố nhiễu của mô sinh học thật. Cấu hình cơ khí, lựa chọn nguồn phát, photodiode, mạch khuếch đại và các khối xử lý tín hiệu trình bày từ Phần III trở đi được thiết kế phù hợp với yêu cầu đo xuyên qua cuvette của Giai đoạn 1; việc mở rộng sang đầu đo kẹp ngón tay là định hướng của Giai đoạn 2. [URL 🔗](#page-0)
 
 
## 3 THÔNG SỐ PHẦN CỨNG
 
Hệ thống được thiết kế theo nguyên lý đo quang học truyền qua (transmission configuration), áp dụng xuyên suốt cho cả hai giai đoạn của đề tài. Trong phạm vi Giai đoạn 1, mẫu đo cụ thể là cuvette chứa nước cất hoặc dung dịch glucose pha sẵn (xem mục 1.3 và Bảng 10); cấu hình đo qua ngón tay chỉ là định hướng mở rộng cho Giai đoạn 2. Ánh sáng NIR được phát từ nguồn LED, truyền qua cuvette và được thu nhận bởi photodiode. Tín hiệu quang sau đó được chuyển đổi thành tín hiệu điện, số hóa bởi ADC và truyền về vi điều khiển để xử lý và lưu trữ. [URL 🔗](#page-0)
 
Cấu trúc phần cứng chính của hệ thống bao gồm:
 
- Nguồn phát ánh sáng NIR: 3 LED tại 3 bước sóng khảo sát (940nm, 850nm và ≈ 1050nm) – xem mục 3.1–3.3.
- Bộ thu quang: OPT101.
- Bộ chuyển đổi tương tự–số: ADS1115.
- Vi điều khiển: Yolo UNO sử dụng ESP32-S3.
- Mạch điều khiển dòng LED: 3 mạch driver N-MOSFET độc lập, mỗi mạch cho một LED, hoạt động theo cơ chế bật/tắt tuần tự (time-multiplexing). Mỗi chu kỳ đo tạo ra 1 vector gồm 3 giá trị Sλ tương ứng với 3 bước sóng.
- Cảm biến bắt buộc: cảm biến nhiệt độ TMP117 (I2C) và cảm biến ánh sáng TSL2591 (I2C). Firmware đọc cả hai trong mọi khung đo, nếu thiếu một trong hai thì không bắt đầu thu dữ liệu.
## 3.1 Nguồn phát ánh sáng NIR – TSAL6200
 
TSAL6200 được sử dụng làm LED thứ nhất (chính thức) trong 3 nguồn phát ánh sáng cận hồng ngoại (NIR) của hệ thống Giai đoạn 1. LED có bước sóng đỉnh khoảng 940nm, phù hợp với vùng bước sóng được khảo sát trong hệ thống đo quang học truyền qua. [URL 🔗](https://www.thegioiic.com/tsal6200-led-phat-hong-ngoai-5mm-940nm)
 
*Bảng 1: Thông số chính của LED TSAL6200*
 
| Thông số | Giá trị |
| --- | --- |
| Loại linh kiện | LED hồng ngoại công suất cao |
| Bước sóng đỉnh λp | 940nm |
| Dòng thuận tối đa IF | 100mA |
| Dòng thuận thiết kế ban đầu | ≈ 50mA |
| Điện áp thuận điển hình VF | ≈ 1.35V |
| Góc phát nửa cường độ | ±17◦ |
| Công suất bức xạ điển hình | ≈ 40mW |
| Cường độ bức xạ điển hình | ≈ 72mW/sr |
| Kiểu vỏ | T-13 4 , ∅5mm |
 
TSAL6200 được lựa chọn do có bước sóng đỉnh 940nm, công suất bức xạ phù hợp cho nguyên
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM Khoa Khoa học và Kỹ thuật Máy tính
 
mẫu và dạng linh kiện phổ biến, thuận tiện cho việc chế tạo mạch thử nghiệm. Ngoài ra, bước sóng này nằm trong vùng đáp ứng của photodiode silicon được tích hợp trong OPT101. Tuy nhiên, độ nhạy của detector thay đổi theo bước sóng nên mức tín hiệu thực tế tại 940nm sẽ được đánh giá bằng thực nghiệm.
 
Thông tin kỹ thuật của linh kiện được tham khảo từ trang sản phẩm chính thức của Vishay. [URL 🔗](https://www.vishay.com/en/product/81010/)
 
## 3.2 Nguồn phát ánh sáng NIR 850 nm
 
Bên cạnh LED 940 nm, hệ thống được bổ sung LED thứ hai (chính thức) tại bước sóng khoảng 850nm nhằm mở rộng phạm vi khảo sát phổ. Linh kiện được sử dụng là VSLY5850 của Vishay, thuộc nhóm LED hồng ngoại có bước sóng đỉnh khoảng 850nm và dạng vỏ T-13 4 . [URL 🔗](https://www.vishay.com/en/product/83160/)
 
*Bảng 2: Thông số tham khảo của nguồn phát NIR 850 nm*
 
| Thông số | Giá trị |
| --- | --- |
| Loại linh kiện | LED hồng ngoại |
| Bước sóng đỉnh | ≈ 850nm |
| Kiểu vỏ | T-13 |
|   | 4 |
| Đường kính | 5mm |
| Góc phát | ≈ ±18◦ |
| Dòng thuận tối đa | 100mA |
| Dòng thiết kế ban đầu | ≈ 50mA |
 
Việc bổ sung nguồn phát 850nm cho phép hệ thống thu nhận tín hiệu tại một bước sóng khác so với nguồn 940nm. Dữ liệu từ hai bước sóng có thể được sử dụng để so sánh đặc tính tín hiệu và khảo sát khả năng kết hợp nhiều đặc trưng quang học trong các bước xử lý dữ liệu và xây dựng mô hình học máy.
 
Thông tin kỹ thuật của VSLY5850 được tham khảo từ datasheet chính thức của Vishay. [URL 🔗](https://www.vishay.com/docs/83160/vsly5850.pdf)
 
## 3.3 Nguồn phát ánh sáng NIR tại bước sóng khảo sát thứ ba
 
Để mở rộng số lượng đặc trưng phổ, hệ thống sử dụng LED thứ ba (chính thức) tại bước sóng khoảng 1050nm. Việc lựa chọn mã linh kiện cụ thể sẽ được thực hiện dựa trên khả năng cung cấp linh kiện thực tế, công suất phát, góc phát, điện áp thuận và đặc biệt là mức đáp ứng của bộ thu OPT101 tại bước sóng này.
 
*Bảng 3: Yêu cầu đối với nguồn phát NIR bước sóng thứ ba*
 
| Thông số | Giá trị mục tiêu |
| --- | --- |
| Bước sóng đỉnh | ≈ 1050nm |
| Loại linh kiện | LED NIR |
| Dòng thiết kế ban đầu | ≈ 50mA |
| Phương pháp điều khiển | MOSFET |
| Chế độ hoạt động | Bật/tắt tuần tự |
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM Khoa Khoa học và Kỹ thuật Máy tính
 
Mã linh kiện cụ thể cho bước sóng 1050nm hiện chưa được chốt tại thời điểm lập kế hoạch. Do đáp ứng phổ của photodiode silicon trong OPT101 thay đổi theo bước sóng, tín hiệu thu được tại 1050nm cần được kiểm tra thực nghiệm trước khi đưa vào hệ thống chính thức. Linh kiện cụ thể cho bước sóng này sẽ được lựa chọn sau khi hoàn thành đánh giá thực nghiệm đối với đáp ứng quang học của hệ thống.
 
Lưu ý về phạm vi: mặc dù mã linh kiện cụ thể chưa được chốt, kênh điều khiển và vị trí quang học cho LED thứ ba vẫn được đưa vào cấu hình phần cứng chính thức của Giai đoạn 1 (xem Bảng 9), nhằm tránh phải thay đổi thiết kế mạch và firmware khi linh kiện được chốt sau này. Mặc dù mã linh kiện cụ thể cho bước sóng ≈ 1050nm chưa được chốt tại thời điểm lập kế hoạch, kênh điều khiển và vị trí quang học cho LED thứ ba vẫn được đưa vào cấu hình phần cứng chính thức của Giai đoạn 1, nhằm tránh phải thay đổi thiết kế mạch/firmware khi linh kiện được chốt sau này. Việc lựa chọn mã hàng cụ thể cho LED3 sẽ hoàn tất sau bước đánh giá thực nghiệm sơ bộ về đáp ứng phổ của OPT101 tại vùng bước sóng này, trước khi tiến hành thu thập dataset chính thức (Task T6). [URL 🔗](#page-0)
 
## 3.4 Bộ thu tín hiệu quang – OPT101
 
OPT101 được sử dụng làm bộ thu quang của hệ thống. OPT101 tích hợp photodiode silicon và bộ khuếch đại chuyển đổi dòng–áp (Transimpedance Amplifier – TIA) trong cùng một IC. Cấu trúc này giúp giảm số lượng linh kiện analog bên ngoài và đơn giản hóa quá trình thiết kế mạch thu nhận tín hiệu. [URL 🔗](https://www.thegioiic.com/opt101-cam-bien-anh-sang)
 
*Bảng 4: Thông số chính của OPT101*
 
| Thông số | Giá trị |
| --- | --- |
| Loại linh kiện | Photodiode + TIA tích hợp |
| Diện tích vùng cảm quang | 2.29 × 2.29mm |
| Điện trở phản hồi nội | 1MΩ |
| Băng thông | ≈ 14kHz |
| Điện áp cấp nguồn | 2.7 − 36V |
| Điện áp sử dụng trong thiết kế | 3.3V |
| Ngõ ra | Điện áp analog |
 
OPT101 được lựa chọn làm bộ thu quang trong giai đoạn xây dựng nguyên mẫu ban đầu do đã tích hợp sẵn photodiode và mạch khuếch đại dòng–điện áp (TIA). Việc sử dụng một linh kiện tích hợp giúp rút ngắn thời gian thiết kế và triển khai phần mạch analog, đồng thời tạo điều kiện để tập trung trước vào việc xây dựng hệ thống thu nhận tín hiệu, đánh giá chất lượng tín hiệu NIR và xây dựng mô hình ước lượng đường huyết.
 
Trong giai đoạn đầu, việc tự thiết kế một mạch TIA sử dụng op-amp và điện trở phản hồi chưa được ưu tiên do cần có thêm thời gian để lựa chọn linh kiện, xác định độ lợi phù hợp và tối ưu các đặc tính như nhiễu, băng thông và dải tín hiệu đầu ra. Do đó, OPT101 được sử dụng như một giải pháp phần cứng ban đầu để kiểm chứng tính khả thi của hệ thống.
 
Sau khi thu thập và phân tích dữ liệu thực nghiệm, các đặc tính của tín hiệu thu được tại các
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM Khoa Khoa học và Kỹ thuật Máy tính
 
bước sóng 850nm, 940nm và bước sóng NIR thứ ba sẽ được đánh giá. Nếu độ lợi cố định của OPT101 hoặc các đặc tính của mạch tích hợp không đáp ứng được yêu cầu về dải tín hiệu, nhiễu hoặc độ phân giải của hệ thống, mạch TIA rời có thể được nghiên cứu và thiết kế thay thế ở các giai đoạn tiếp theo. Khi đó, độ lợi và băng thông của tầng khuếch đại có thể được chủ động điều chỉnh để phù hợp hơn với tín hiệu quang thu được.
 
Thông tin kỹ thuật chi tiết của OPT101 được tham khảo từ datasheet chính thức của Texas Instruments. [URL 🔗](https://www.ti.com/lit/ds/symlink/opt101.pdf)
 
## 3.5 Bộ chuyển đổi tương tự–số – ADS1115
 
Tín hiệu điện áp từ ngõ ra OPT101 được đưa vào ADS1115 để chuyển đổi sang dữ liệu số. ADS1115 là ADC độ phân giải 16-bit, giao tiếp với ESP32-S3 thông qua bus I2C. [URL 🔗](https://www.ti.com/product/ADS1115)
 
*Bảng 5: Thông số chính của ADS1115*
 
| Thông số | Giá trị |
| --- | --- |
| Độ phân giải | 16-bit |
| Số kênh | 4 single-ended |
| Giao tiếp | I2C |
| Tốc độ lấy mẫu | 8 − 860SPS |
| PGA | ±0.256 đến ±6.144V |
| Điện áp cấp nguồn | 2.0 − 5.5V |
| Điện áp sử dụng | 3.3V |
| Kênh sử dụng | AIN0 |
 
ADS1115 được lựa chọn do cung cấp độ phân giải danh định 16-bit, cho phép thu nhận những biến thiên nhỏ của tín hiệu điện áp sau quá trình chuyển đổi quang–điện. ADC được kết nối với ESP32-S3 thông qua giao tiếp I2C, giúp giảm số lượng chân GPIO cần sử dụng.
 
Cần lưu ý rằng độ phân giải danh định 16-bit không đồng nghĩa với độ chính xác thực tế đạt 16-bit. Chất lượng tín hiệu cuối cùng còn phụ thuộc vào nhiễu của nguồn sáng, photodiode, mạch analog, ADC và môi trường đo.
 
Thông tin kỹ thuật của ADS1115 được tham khảo từ datasheet chính thức của Texas Instruments. [URL 🔗](https://www.ti.com/lit/ds/symlink/ads1115.pdf)
 
## 3.6 Vi điều khiển – Yolo UNO sử dụng ESP32-S3
 
YoLo UNO được sử dụng làm nền tảng vi điều khiển trung tâm của hệ thống. Board sử dụng ESP32-S3, đảm nhiệm việc điều khiển tuần tự 3 nguồn sáng NIR, đọc dữ liệu từ ADS1115, xử lý tín hiệu và truyền dữ liệu sang máy tính hoặc các hệ thống xử lý dữ liệu ở các giai đoạn tiếp theo. [URL 🔗](https://ohstem.vn/product/yolo-uno/)
 
 
*Bảng 6: Thông số chính của ESP32-S3 trên Yolo UNO*
 
| Thông số | Giá trị |
| --- | --- |
| Chip xử lý | ESP32-S3 |
| CPU | Dual-core Xtensa LX7 |
| Xung nhịp tối đa | 240MHz |
| SRAM nội | ≈ 512KB |
| ADC tích hợp | 12-bit |
| Kết nối không dây | Wi-Fi, Bluetooth LE |
| Điện áp logic GPIO | 3.3V |
 
ESP32-S3 được lựa chọn làm bộ điều khiển trung tâm nhờ khả năng xử lý cao, hỗ trợ Wi-Fi và Bluetooth LE, đồng thời cung cấp nền tảng phù hợp cho việc mở rộng hệ thống sang các chức năng xử lý và suy luận AI nhúng. Việc sử dụng ESP32-S3 ngay từ giai đoạn thu nhận dữ liệu giúp hạn chế việc phải thay đổi nền tảng phần cứng khi triển khai các giai đoạn xử lý dữ liệu và AI về sau. ESP32-S3 (không phải STM32) là vi điều khiển duy nhất được sử dụng xuyên suốt hệ thống, thống nhất với mọi sơ đồ khối trình bày trong tài liệu này.
 
Thông tin kỹ thuật của ESP32-S3 được tham khảo từ trang sản phẩm chính thức của Espressif. [URL 🔗](https://www.espressif.com/en/products/socs/esp32-s3)
 
## 3.7 Mạch điều khiển nguồn sáng
 
Do GPIO của ESP32-S3 không được sử dụng để cấp trực tiếp dòng lớn cho LED NIR, mỗi nguồn sáng được điều khiển thông qua một mạch MOSFET riêng. ESP32-S3 chỉ tạo tín hiệu
 
điều khiển tại chân GPIO tương ứng, trong khi dòng cấp cho LED được lấy từ nguồn
 
Cấu hình điều khiển cho mỗi LED được đề xuất như sau:
 
5V.
 
Chân điều khiển MOSFET được kết nối với GPIO của ESP32-S3 thông qua một điện trở nhỏ khoảng 100Ω. Một điện trở kéo xuống khoảng 100kΩ được sử dụng tại cổng MOSFET nhằm đảm bảo MOSFET ở trạng thái tắt khi GPIO chưa được cấu hình.
 
Đối với phiên bản nguyên mẫu, MOSFET kênh N loại logic-level được ưu tiên để có thể được điều khiển trực tiếp từ mức logic 3.3V của ESP32-S3. Việc lựa chọn mã linh kiện cụ thể sẽ dựa trên dòng LED, điện áp điều khiển cổng và tổn hao công suất thực tế.
 
Vì hệ thống Giai đoạn 1 sử dụng chính thức 3 nguồn LED (940nm, 850nm và ≈ 1050nm, xem Bảng 9), cấu hình mạch điều khiển ở công thức (2) được nhân bản thành 3 mạch driver N-MOSFET độc lập, mỗi mạch gắn với một GPIO riêng của ESP32-S3: [URL 🔗](#page-0)
 
- GPIO21 → LED Driver 1 → LED1 (940nm, TSAL6200)
- GPIO47 → LED Driver 2 → LED2 (850nm, VSLY5850)
- GPIO48 → LED Driver 3 → LED3 (≈ 1050nm, mã chờ chốt)
## Trường Đại học Bách Khoa - ĐHQG-HCM Khoa Khoa học và Kỹ thuật Máy tính
 
Lưu ý: GPIO47 và GPIO48 là đề xuất kỹ thuật; cần đối chiếu với sơ đồ chân (pinout) chính thức của Yolo UNO khi thực hiện thiết kế schematic chi tiết (Task T2) để tránh trùng với các chức năng mặc định khác (USB, Boot mode, Flash SPI...).
 
MCU điều khiển bật/tắt ba driver này theo trình tự riêng biệt, quét lần lượt từng LED theo kỹ thuật time-multiplexing (xem mục 4.2), không bật đồng thời quá một LED tại một thời điểm. Cần lưu ý thêm thời gian ổn định (settling time) giữa các lần chuyển đổi LED khi quét tuần tự 3 kênh – số lượng LED tăng lên 3 sẽ kéo dài thời gian mỗi chu kỳ đo; cần đánh giá lại tổng thời gian một khung đo hoàn chỉnh (frame) có còn phù hợp với tốc độ lấy mẫu mong muốn hay không.
 
## 3.8 Cảm biến nhiệt độ – TMP117
 
Nhiệt độ tác động đồng thời lên ba thành phần của hệ đo: (i) LED NIR (công suất bức xạ và bước sóng đỉnh), (ii) OPT101 (điện áp offset đầu ra và dòng tối; datasheet ghi dòng tối tăng gấp đôi sau mỗi 7◦C và hệ số nhiệt điện áp đầu ra 100ppm/◦C [9]) và (iii) chính mẫu đo, vì hấp thụ của nước phụ thuộc nhiệt độ. Một nghiên cứu trên dung dịch glucose ghi nhận độ hấp thụ thay đổi 0.3447% tại 1160nm khi nhiệt độ lệch 1◦C quanh 30◦C [8]. Con số này không áp dụng trực tiếp cho 850/940/1050nm; nó chỉ cho thấy cần đo nhiệt độ cuvette/dung dịch chứ không chỉ nhiệt độ không khí trong hộp và hệ số bù phải được xác định bằng thực nghiệm. [URL 🔗](#page-0)
 
*Bảng 7: So sánh các phương án cảm biến nhiệt độ*
 
| Tiêu chí | TMP117 [11] MCP9808 [12] DS18B20 [17] NTC + ADS1115 |   |   |   |
| --- | --- | --- | --- | --- |
| Độ chính xác | ±0.1◦C | ±0.25◦C typ; | ±0.5◦C | Tùy linh kiện và |
|   | (−20 đến 50◦C) | ±0.5◦C max | (−10 đến 85◦C) | hiệu chuẩn (chưa có |
|   |   | (−20 đến 100◦C) |   | số liệu chung) |
| Độ phân giải | 0.0078◦C | 0.0625◦C | 9–12 bit (12-bit | Giới hạn bởi ADC |
|   | (16-bit) |   | = 0.0625◦C) |   |
| Giao tiếp | I2C/SMBus | I2C/SMBus | 1-Wire | Analog (chiếm |
|   |   |   |   | một kênh ADS1115) |
| Tốc độ | Chưa xác minh | 250ms ở 0.0625◦C 750ms (max, 12- |   | Theo ADS1115 |
|   |   |   | bit) |   |
| Tương thích | Có; cấp | Có; cấp 2.7–5.5V; | Có, cần thư viện | Có, nhưng tự hiệu |
| ESP32-S3 | 1.8–5.5V; tối | địa chỉ 0x18–0x1F | 1-Wire và trở | chuẩn |
| (3.3V) | đa 4 chip/bus |   | kéo lên 4.7kΩ |   |
 
Lựa chọn: TMP117. Sai số ±0.1◦C chỉ chiếm một phần nhỏ dung sai nhiệt độ buồng đo dự kiến (±1.0◦C), trong khi MCP9808 và DS18B20 (tối đa ±0.5◦C) sẽ tiêu tốn một nửa ngân sách đó. TMP117 dùng chung bus I2C hiện có (SDA = GPIO11, SCL = GPIO12), tiêu thụ điển hình 3.5µA nên tự gia nhiệt không đáng kể. Cảm biến ở gói WSON nhỏ, nên dùng module breakout.
 
Lưu ý triển khai: (i) gắn cảm biến vào thành giá đỡ cuvette (tiếp xúc nhiệt tốt), tránh đặt sát LED hoặc ESP32; (ii) TMP117 (0x49) và ADS1115 (0x48) cùng dải 0x48–0x4B.
 
 
## 3.9 Cảm biến ánh sáng và đo ánh sáng nền (ambient)
 
Ánh sáng nền lọt vào OPT101 qua khe hở buồng đo hoặc khi mở nắp sẽ làm sai lệch tín hiệu NIR. Cảm biến được đọc ở mọi khung đo và là thành phần cố định của firmware thu nhận dữ liệu (mục 4.3). Ánh sáng nền được theo dõi bằng hai phép đo bổ sung cho nhau: [URL 🔗](#page-0)
 
- TSL2591 (cảm biến ánh sáng chính): giám sát độc lập điều kiện ánh sáng trong buồng đo, ghi ba đại lượng, ví dụ như kênh toàn phổ, kênh hồng ngoại và giá trị quy đổi. Dữ liệu này tham gia trực tiếp vào quyết định loại dữ liệu và giúp xác định nguyên nhân khi một phép đo bị loại (hở nắp, rò sáng).
- Phép đo LED tắt của OPT101: là phép đo ánh sáng nền tại đúng detector và đúng vùng phổ cần quan tâm, nên được dùng để trừ nền cho từng kênh bước sóng. TSL2591 đặt tại khe hở hoặc nắp hộp, cách xa OPT101, nên không dùng để trừ nền trực tiếp.
Hai điểm kỹ thuật cần lưu ý đối với phép đo LED tắt của OPT101:
 
- Datasheet OPT101 ghi điện áp offset đầu ra 5–10mV (điển hình 7.5mV) [9]. Do đó VOFF luôn chứa offset này và không thể dùng một ngưỡng tuyệt đối thấp để phát hiện ánh sáng nền. Ngưỡng phải đặt theo mức vượt so với baseline đo trong hộp kín. [URL 🔗](#page-0)
- Nền tối được đo trước và sau mỗi xung LED rồi lấy trung bình; kỹ thuật tương tự được dùng trong máy đo oxy xung để bù ánh sáng nền biến thiên chậm [15]. Hiệu hai giá trị (dark jitter) cũng là một chỉ số chất lượng. [URL 🔗](#page-0)
*Bảng 8: So sánh các phương án đo ánh sáng nền*
 
| Phương án Đặc điểm (theo | Giao tiếp | Phù hợp NIR Đánh giá |
| --- | --- | --- |
| datasheet/nhà |   |   |
| bán) |   |   |
| TSL2591 [13] Có cả photodiode | I2C, địa chỉ 0x29 | Cần kiểm tra Chọn (chính, |
| toàn phổ và hồng | cố định | đáp ứng phổ ở bắt buộc): |
| ngoại; 188µlux |   | 850–1050nm giám sát rò |
| đến 88,000 lux |   | sáng, gate loại |
|   |   | dữ liệu |
| OPT101 khi LSB ADS1115 | ADS1115 AIN0 | Đúng detector Chọn: đo nền |
| LED tắt 62.5µV ở FSR | (đã có) | tại detector, |
| ±2.048V [10] |   | dùng để trừ |
|   |   | nền |
| VEML7700 16-bit; 0–120 | I2C | Đáp ứng theo Dự phòng |
| [18] klux; 0.0036 lx/ct |   | mắt người, |
|   |   | chưa xác minh |
|   |   | phần NIR |
| OPT3001 Lọc phổ theo mắt | I2C | Không (gần Loại |
| [14] người, loại bỏ trên |   | như "mù" |
| 99% (điển hình) |   | với NIR) |
| hồng ngoại |   |   |
 
 
Lý do chọn TSL2591 làm cảm biến ánh sáng chính: cảm biến có thêm kênh hồng ngoại nên cho thông tin về ánh sáng lọt vào tốt hơn các cảm biến chỉ đáp ứng theo mắt người. Ba yêu cầu khi triển khai: (i) kiểm tra đáp ứng phổ của kênh IR ở 850–1050nm theo datasheet và bằng thử nhanh (rọi lần lượt từng LED NIR vào cảm biến); (ii) đặt cảm biến gần khe hở hoặc nắp hộp, cách xa 3 LED NIR và có che chắn để không đọc ánh sáng của chính hệ thống; (iii) ghi log riêng giá trị các kênh vì lux quy đổi dựa trên đáp ứng mắt người và có thể che mất thành phần NIR.
 
Lưu ý về dải tín hiệu. Datasheet OPT101 cho biết điện áp đầu ra cao tối thiểu là VS−1.3V [9]. Với VS = 3.3V, đầu ra bão hòa quanh 2.0V. Vì vậy PGA của ADS1115 đặt ±2.048V và ngưỡng bão hòa phần mềm phải nằm dưới mức này. Chỉ dùng kênh AIN0 cho OPT101; AIN1–AIN3 còn trống. [URL 🔗](#page-0)
 
## 3.10 Kết nối giữa các khối phần cứng
 
Các khối chính của hệ thống được kết nối theo kiến trúc sau, áp dụng đúng cho phạm vi thực nghiệm Giai đoạn 1 (mẫu đo là cuvette chứa nước cất/dung dịch glucose, 3 kênh LED điều khiển tuần tự):
 
*Hình 1: Kiến trúc kết nối phần cứng*
 
Trong cấu hình đo truyền qua của Giai đoạn 1, mỗi LED NIR lần lượt được bố trí ở một phía của cuvette và OPT101 được bố trí ở phía đối diện. Ánh sáng phát ra từ LED truyền qua dung dịch trong cuvette và được photodiode thu nhận.
 
ESP32-S3 điều khiển lần lượt từng nguồn sáng (LED1 → LED2 → LED3). Sau mỗi lần bật
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM Khoa Khoa học và Kỹ thuật Máy tính
 
một LED, ADS1115 thực hiện thu nhận tín hiệu từ OPT101. Khi LED tắt, hệ thống tiếp tục lấy mẫu tín hiệu nền. Tín hiệu quang tại từng bước sóng có thể được tính theo:
 
Trong đó Sλ là tín hiệu quang tại bước sóng λ (940, 850 hoặc ≈ 1050nm), VLED ON,λ là điện áp thu được khi LED tại bước sóng tương ứng được bật và VLED OFF là tín hiệu nền khi LED tắt. Mỗi chu kỳ đo hoàn chỉnh tạo ra một vector gồm 3 giá trị Sλ tương ứng với 3 bước sóng.
 
Phương pháp lấy mẫu này cho phép giảm ảnh hưởng của thành phần ánh sáng môi trường và offset nền trong tín hiệu đo. Trong quá trình thực nghiệm, cả tín hiệu khi LED bật và tín hiệu nền khi LED tắt sẽ được lưu trữ để phục vụ cho các bước tiền xử lý và đánh giá chất lượng tín
 
hiệu.
 
 
## 3.11 Bảng tổng hợp cấu hình phần cứng
 
*Bảng 9: Cấu hình phần cứng chính thức của hệ thống – Giai đoạn 1*
 
| Khối | Linh kiện | Thông số chính/Trạng thái |
| --- | --- | --- |
| MCU | ESP32-S3 (Yolo UNO) | Dual-core Xtensa LX7, tối đa |
|   |   | 240MHz – CHÍNH THỨC |
| NIR LED 1 | TSAL6200 | 940nm – CHÍNH THỨC, GPIO21 |
| NIR LED 2 | VSLY5850 | 850nm – CHÍNH THỨC, GPIO47 |
|   |   | (đề xuất, cần xác nhận ở T2) |
| NIR LED 3 | Chưa chốt mã linh kiện | ≈ 1050nm – CHÍNH THỨC về kênh |
|   |   | điều khiển, GPIO48 (đề xuất). Mã |
|   |   | linh kiện cụ thể chờ chốt sau đánh |
|   |   | giá thực nghiệm sơ bộ đáp ứng phổ |
|   |   | OPT101 (mục 3.3) |
| Detector | OPT101 | Photodiode + TIA tích hợp, 1MΩ |
| ADC | ADS1115 | 16-bit, tối đa 860SPS, kênh AIN0 |
| LED Driver | N-MOSFET × 3 | Mỗi LED có 1 mạch driver |
|   |   | N-MOSFET độc lập |
|   |   | (LED1 – 940nm, LED2 – 850nm, |
|   |   | LED3 – ≈ 1050nm) |
| R hạn dòng | 75Ω × 3 | Một điện trở hạn dòng 75Ω, 4W 1 cho |
|   |   | mỗi nhánh LED |
| Cấu hình quang | Transmission | LED → CUVETTE (nước |
|   |   | cất/dung dịch glucose) → OPT101 |
| Giao tiếp ADC | I2C | SDA = GPIO11, SCL = GPIO12 |
| Cảm biến nhiệt độ TMP117 (I2C) |   | ±0.1◦C, 16-bit; gắn thành giá |
|   |   | cuvette; địa chỉ I2C 0x49 khác |
|   |   | ADS1115 |
| Cảm biến ánh sáng TSL2591 (I2C, 0x29) |   | Ghi log riêng giá trị các kênh; ánh |
|   |   | sáng nền chính vẫn đo bằng OPT101 |
| Điều khiển LED | GPIO (time-multiplexing) GPIO21 (LED1, 940nm) + GPIO47 |   |
|   |   | (LED2, 850nm) + GPIO48 (LED3, |
|   |   | ≈ 1050nm) – điều khiển tuần tự, |
|   |   | không bật đồng thời quá một LED |
 
 
## 4 THIẾT KẾ HỆ THỐNG PHẦN CỨNG THU NHẬN TÍN HIỆU
 
## 4.1 Chiến lược thực nghiệm theo giai đoạn (Experimental Roadmap)
 
Trước khi trình bày kiến trúc phần cứng, cần xác định rõ hệ thống được kiểm chứng theo một lộ trình thực nghiệm tăng dần độ phức tạp. Phạm vi thực nghiệm của Giai đoạn 1 giới hạn ở các bước 1–3 (in-vitro, dung dịch glucose pha trong nước cất); các bước 4–5 chỉ được liệt kê để thể hiện định hướng phát triển tiếp theo, không thuộc nội dung thực hiện của Giai đoạn 1:
 
*Bảng 10: Lộ trình thực nghiệm của hệ thống NIR*
 
| Giai đoạn thực | Mẫu đo | Mục đích | Phạm vi |
| --- | --- | --- | --- |
| nghiệm |   |   |   |
| 1. Kiểm tra hệ | Không mẫu (không | Xác nhận toàn bộ chuỗi tín hiệu | Giai đoạn |
| thống | khí) | hoạt động đúng và xác định mức | 1 |
|   |   | baseline của hệ thống. |   |
| 2. Đo môi trường | Nước cất (cuvette) Đo phổ hấp thụ nền của nước và |   | Giai đoạn |
| trong suốt |   | kiểm chứng mối quan hệ | 1 |
|   |   | Beer–Lambert trong môi trường ít |   |
|   |   | tán xạ. |   |
| 3. Đo dung dịch | Dung dịch glucose | Kiểm chứng độ nhạy của hệ thống | Giai đoạn |
| glucose in-vitro | pha trong nước cất | đối với sự thay đổi nồng độ glucose | 1 |
|   | với nhiều mức nồng | trong điều kiện chưa có các yếu tố |   |
|   | độ đã biết trước | tán xạ sinh học. |   |
| 4. Đo mô giả | Tissue phantom | Bổ sung yếu tố tán xạ gần với mô | Định |
|   | (dung dịch có hạt | sinh học thật để đánh giá ảnh | hướng |
|   | tán xạ, ví dụ | hưởng của tán xạ đến tín hiệu NIR. | tương lai |
|   | Intralipid) |   |   |
| 5. Đo trên mô sinh | Ngón tay người | Thu thập dữ liệu thực tế trên mô | Định |
| học thật | (in-vivo) | sinh học để hướng tới xây dựng | hướng |
|   |   | dataset NIR–glucose in-vivo. | tương lai |
 
## 4.2 Kiến trúc tổng thể hệ thống
 
Hệ thống thu nhận tín hiệu được thiết kế theo chuỗi tín hiệu (signal chain) như sau:
 
 
Trường Đại học Bách Khoa - ĐHQG-HCM
 
Khoa Khoa học và Kỹ thuật Máy tính
 
*Hình 2: Kiến trúc tổng thể hệ thống thu nhận tín hiệu NIR*
 
Trong đó, nguồn sáng NIR chiếu qua mẫu đo (cuvette, đối với Giai đoạn 1) và tín hiệu ánh sáng sau khi tương tác với mẫu được thu nhận bởi photodiode. Tín hiệu quang được chuyển đổi thành tín hiệu điện, sau đó đi qua tầng khuếch đại tích hợp trong OPT101 (đóng vai trò TIA). Tín hiệu analog sau xử lý được số hóa bởi ADS1115 và đưa vào MCU ESP32-S3 để xử
 
lý, đóng gói và truyền dữ liệu đến máy tính.
 
Đối với hệ thống sử dụng 3 LED có các bước sóng khác nhau, MCU đồng thời đảm nhiệm việc điều khiển bật/tắt tuần tự từng nguồn sáng. Cách điều khiển này cho phép thu nhận riêng tín hiệu tương ứng với từng bước sóng và hình thành một vector dữ liệu NIR gồm 3 giá trị cho
 
mỗi lần đo.
 
Điểm cần nhấn mạnh trong kiến trúc: có một vòng điều khiển ngược từ MCU về khối nguồn sáng, dùng để bật/tắt tuần tự từng LED bước sóng theo kỹ thuật time-multiplexing – đây là cơ chế bắt buộc khi hệ thống dùng nhiều LED đơn sắc (3 kênh GPIO độc lập) thay vì một
 
 
cảm biến quang phổ tích hợp.
 
## 4.3 Thiết kế firmware
 
Lưu đồ giải thuật firmware thu thập dữ liệu, áp dụng cho thực nghiệm đo cuvette (nước cất/dung dịch glucose), quét tuần tự cả 3 kênh LED trong mỗi chu kỳ đo:
 
*Hình 3: Lưu đồ thuật toán firmware thu thập dữ liệu NIR*
 
Với thí nghiệm nước cất/dung dịch glucose, firmware này có thể được kiểm thử trước bằng
 
 
## Trường Đại học Bách Khoa - ĐHQG-HCM Khoa Khoa học và Kỹ thuật Máy tính
 
cách đo lặp lại nhiều khung liên tiếp trên cùng một mẫu cố định, dùng để đánh giá độ ổn định của hệ thống (mục 3.7) trước khi đưa vào đo các mẫu có nồng độ glucose thay đổi.
 
## 4.4 Phương pháp đánh giá tín hiệu phần cứng
 
Việc đánh giá chất lượng tín hiệu nên được thực hiện tuần tự theo đúng lộ trình ở mục 4.1 (Bảng 10), tách rõ theo từng bước: [URL 🔗](#page-0)
 
- 1a. Đánh giá baseline – không mẫu: đo lặp lại nhiều lần trong điều kiện không có mẫu (không khí) để xác định mức nhiễu nền và offset của toàn hệ thống – tương ứng Bước 1, Bảng 10. [URL 🔗](#page-0)
- 1b. Đánh giá baseline – nước cất: đo lặp lại nhiều lần với cuvette chứa nước cất để kiểm chứng mối quan hệ Beer–Lambert trong môi trường ít tán xạ, tính SNR và độ lệch chuẩn – tương ứng Bước 2, Bảng 10. Đây là phép đo "sàn nhiễu"của toàn hệ thống, chưa liên quan đến glucose. [URL 🔗](#page-0)
- 1. Đánh giá độ nhạy với nồng độ (dung dịch glucose): pha một dãy dung dịch glucose ở các nồng độ khác nhau (từ thấp đến cao trong dải sinh lý và có thể mở rộng ra ngoài dải để dễ quan sát xu hướng ở bước kiểm tra ban đầu), đo lặp lại ở mỗi nồng độ, sau đó quan sát xem giá trị đọc được tại các bước sóng liên quan có thay đổi theo xu hướng đơn điệu với nồng độ hay không – đây là phép kiểm tra sơ bộ mức độ hệ thống "nhìn thấy"được sự khác biệt do glucose gây ra, dù chưa cần đến mô hình AI để kết luận – tương ứng Bước 3, Bảng 10. [URL 🔗](#page-0)
- 2. Đánh giá độ lặp lại (repeatability): đo lặp lại nhiều lần trên cùng một mẫu (cùng nồng độ, cùng cuvette), cùng điều kiện, tính hệ số biến thiên (CV) giữa các lần đo.
(Việc đánh giá ảnh hưởng của các yếu tố nhiễu đặc trưng cho thực nghiệm in-vivo – áp lực tiếp xúc, chuyển động, sắc tố da... – không thuộc phạm vi Giai đoạn 1 vì hiện tại chưa thực hiện thí nghiệm trên mô sinh học/người, và sẽ chỉ được đặt ra khi mở rộng thực nghiệm ở giai đoạn nghiên cứu tiếp theo.)
 
Kết quả đánh giá ở mục này, đặc biệt là kết quả từ bước dung dịch glucose (bước 3), là căn cứ thực nghiệm đầu tiên trả lời cho vế thứ nhất của câu hỏi nghiên cứu tổng thể của đề tài (mục 1.3), trong phạm vi thực nghiệm in-vitro trên dung dịch glucose pha nước cất.
 
 
## 5 THU THẬP VÀ XÂY DỰNG BỘ DATASET
 
## 5.1 Chuẩn bị mẫu thực nghiệm
 
## 5.1.1 Pha dung dịch glucose chuẩn
 
Nồng độ dung dịch glucose (mg/dL) được xác định bằng công thức:
 
Quy trình pha 100mL dung dịch ở nồng độ C (mg/dL): cân chính xác C (mg) glucose khan (D-glucose anhydrous, độ tinh khiết ≥99%) bằng cân điện tử (độ chính xác 0.01g), hòa tan hoàn toàn trong nước cất, sau đó định mức đến đúng 100mL bằng bình định mức để đảm bảo chính xác thể tích. Dung dịch cần được lắc đều hoàn toàn sau khi hòa tan và nên được pha mới trong ngày tiến hành đo để tránh biến chất.
 
*Bảng 11: Dãy nồng độ glucose đề xuất khảo sát*
 
| Nồng độ (mg/dL) Khối lượng glucose cần cân (mg)/100mL |   |
| --- | --- |
| 0 | 0(nước cất thuần) |
| 50 | 50 |
| 100 | 100 |
| 150 | 150 |
| 200 | 200 |
| 250 | 250 |
| 300 | 300 |
| 400 | 400 |
 
Ghi chú: dãy nồng độ trên là đề xuất kỹ thuật kế thừa từ tài liệu hướng dẫn thực hiện trước đó của bộ môn, không phải số liệu quy định cứng trong đề cương gốc – cần được người hướng dẫn xác nhận lại trước khi áp dụng chính thức cho Task T6.
 
Thứ tự pha chế: nên pha theo thứ tự từ nồng độ thấp đến cao để hạn chế nhiễm chéo dụng cụ cân/đong. Thứ tự này độc lập với thứ tự đo (xem mục 5.2) – có thể ngẫu nhiên hóa thứ tự đo miễn là toàn bộ các dung dịch đã được chuẩn bị sẵn trước khi bắt đầu phiên đo (hai nguyên tắc áp dụng cho hai công đoạn khác nhau: pha chế và đo, không mâu thuẫn nhau).
 
## 5.1.2 Chuẩn bị cuvette và điều kiện đo
 
- Sử dụng cuvette có chiều dài đường quang (path length) cố định, ghi nhận rõ giá trị này vì nó là tham số l trong định luật Beer–Lambert (mục 2.1.2), ảnh hưởng trực tiếp đến khả năng so sánh dữ liệu giữa các lần đo khác nhau nếu path length thay đổi.
- Kiểm tra và loại bỏ bọt khí trong cuvette trước mỗi lần đo.
- Vệ sinh cuvette giữa các lần đo với các nồng độ khác nhau để tránh nhiễm chéo (cross-
contamination).
 
- Đặt hệ thống trong hộp che sáng (dark enclosure) để loại trừ ảnh hưởng ánh sáng môi trường, và giữ nhiệt độ phòng/nhiệt độ dung dịch ổn định trong suốt quá trình đo.
## 5.2 Quy trình thu thập dữ liệu
 
Quy trình thu thập dữ liệu cho mỗi mức nồng độ được đề xuất theo trình tự:
 
- 1. Chuẩn bị dung dịch ở nồng độ cần đo, để ổn định nhiệt độ (cân bằng với nhiệt độ môi trường đo).
- 2. Đưa cuvette vào vị trí đo cố định trong giá cơ khí (fixture), đảm bảo vị trí lặp lại chính xác giữa các lần đo (khoảng cách LED–cuvette–photodiode không đổi).
- 3. Thực hiện đo lặp lại N lần liên tiếp trên cùng một mẫu (N nên đủ lớn, ví dụ 10–30 lần) để có dữ liệu phục vụ đánh giá độ lặp lại (repeatability) và giảm nhiễu ngẫu nhiên khi tổng hợp.
- 4. Với mỗi lần đo, hệ thống quét tuần tự qua cả 3 bước sóng LED đã cấu hình (theo lưu đồ firmware ở mục 4.3), thu được một "khung phổ"(spectral frame) gồm 3 giá trị cường độ tương ứng 3 bước sóng.
- 5. Lặp lại toàn bộ quy trình cho từng mức nồng độ trong dải khảo sát.
- 6. Sau khi hoàn tất một nồng độ, thay dung dịch mới, vệ sinh cuvette, và lặp lại từ bước 1.
Thứ tự đo giữa các nồng độ nên được cân nhắc ngẫu nhiên hóa (randomization) thay vì đo tuần tự tăng dần/giảm dần nồng độ, nhằm tránh nhiễu hệ thống có thể trôi theo thời gian bị nhầm lẫn với xu hướng thay đổi theo nồng độ.
 
## 5.3 Vai trò của giá trị tham chiếu (reference value)
 
Khác với thực nghiệm in-vivo (nơi giá trị tham chiếu glucose phải đo bằng thiết bị glucometer trên người và cần đồng bộ thời gian chặt chẽ với phép đo NIR do glucose máu biến đổi liên tục), trong thực nghiệm in-vitro của Giai đoạn 1, giá trị tham chiếu chính là nồng độ danh định đã biết trước khi pha dung dịch. Điều này mang lại một số thuận lợi quan trọng cần nêu rõ trong báo cáo:
 
- Không có sai số do "trễ đồng bộ"giữa thời điểm đo tín hiệu và thời điểm đo giá trị tham chiếu (vì nồng độ dung dịch không đổi theo thời gian trong quá trình đo, khác với glucose máu ở người).
- Sai số của giá trị tham chiếu chỉ đến từ quá trình cân/pha loãng (có thể ước lượng và kiểm soát được), thay vì từ sai số của thiết bị đo glucometer thương mại (thường có sai số ±10–20% theo công bố của nhà sản xuất).
- Đây là lý do thực nghiệm in-vitro được xem là bước kiểm chứng "sạch"hơn, giúp cô lập được câu hỏi cốt lõi: liệu bản thân phần cứng/nguyên lý NIR có khả năng phân biệt được sự khác biệt nồng độ glucose hay không, tách biệt khỏi các nguồn nhiễu khác vốn sẽ xuất hiện khi thí nghiệm trên người.
## 6 TỔNG KẾT GIAI ĐOẠN 1
 
Phần này cần được hoàn thiện sau khi có số liệu thực nghiệm thực tế, nhưng cấu trúc đánh giá nên bám theo hai trục chính đã đặt ra từ đầu:
 
- Về phần cứng thu nhận tín hiệu: hệ thống có đạt được mức SNR và độ lặp lại (repeatability) chấp nhận được hay không, đối chiếu với ngưỡng đã đặt ra hoặc tham khảo từ các nghiên cứu liên quan. Nêu cụ thể bước sóng nào (trong 3 bước sóng 940nm, 850nm, ≈ 1050nm) cho tín hiệu ổn định nhất, bước sóng nào bị nhiễu nhiều.
- Về bộ dataset: tổng kết quy mô thực tế đã thu thập được (số mức nồng độ, số lần đo lặp mỗi mức, tổng số mẫu dữ liệu), và chất lượng dữ liệu sau khi đã lọc bỏ outlier.
- Về mối quan hệ tín hiệu–nồng độ: dựa trên kết quả phân tích thăm dò (mục 4.4), nêu rõ có quan sát được xu hướng tương quan giữa tín hiệu NIR và nồng độ glucose pha hay không, tại bước sóng nào rõ rệt nhất, mức độ tương quan (hệ số Pearson) là bao nhiêu.
## 7 KẾ HOẠCH THỰC HIỆN
 
Kế hoạch thực hiện Giai đoạn 1 được đề xuất theo các mốc chính sau (cần điều chỉnh số tuần cụ thể theo lịch học phần thực tế):
 
*Bảng 12: Timeline thực hiện Giai đoạn 1*
 
| Task Nội dung công việc | Đầu ra |
| --- | --- |
| T1 Nghiên cứu lý thuyết NIR spectroscopy, khảo sát | Cơ sở lý thuyết (Phần II) |
| tài liệu liên quan |   |
| T2 Lựa chọn linh kiện cho 3 kênh LED, thiết kế sơ | Sơ đồ nguyên lý mạch |
| đồ nguyên lý mạch (3 × LED driver |   |
| N-MOSFET, TIA, AFE); xác nhận pinout |   |
| GPIO47/GPIO48 trên Yolo UNO |   |
| T3 Thi công mạch (3 kênh LED), lập trình firmware | Board mạch chạy thử, |
| cơ bản | firmware đọc được ADC |
| T4 Kiểm tra hệ thống với baseline (không mẫu – | Số liệu SNR/baseline ban |
| bước 1a; nước cất – bước 1b) | đầu |
| T5 Đánh giá thực nghiệm sơ bộ đáp ứng phổ | Mã linh kiện LED3 chính |
| OPT101 tại ≈ 1050nm; chốt mã linh kiện LED3 | thức |
| T6 Pha dung dịch glucose theo các mức nồng độ (đã | Dữ liệu thô thu thập được |
| xác nhận với người hướng dẫn), tiến hành đo |   |
| thực nghiệm |   |
| T7 Xử lý tín hiệu (lọc nhiễu, chuẩn hóa), tổ chức | Bộ dataset hoàn chỉnh |
| thành dataset |   |
| T8 Phân tích thăm dò dữ liệu (EDA), tổng hợp kết | Kết quả phân tích, đồ thị |
| quả | tương quan |
| T9 Viết báo cáo, chuẩn bị demo | Báo cáo hoàn chỉnh + demo |
|   | hệ thống |
 
 
Khoa Khoa học và Kỹ thuật Máy tính
 
## 8 SẢN PHẨM BÀN GIAO
 
Sản phẩm bàn giao của Giai đoạn 1 bao gồm:
 
- 1. Prototype phần cứng thu nhận tín hiệu NIR – hệ thống hoàn chỉnh gồm khối nguồn phát (3 LED: 940nm, 850nm, ≈ 1050nm), bộ thu (OPT101), AFE, ADC (ADS1115), MCU (ESP32-S3), có khả năng đo tín hiệu NIR từ mẫu dung dịch trong cuvette.
- 2. Firmware thu thập dữ liệu – mã nguồn firmware chạy trên MCU, thực hiện quét tuần tự 3 bước sóng (time-multiplexing, 3 kênh GPIO độc lập) và xuất dữ liệu.
- 3. Bộ dataset NIR–glucose (in-vitro) – dữ liệu đã qua tiền xử lý (lọc nhiễu, chuẩn hóa), gồm tín hiệu NIR (3 bước sóng) ứng với các mức nồng độ glucose đã biết trước, tổ chức theo cấu trúc mô tả ở mục 5.
- 4. Báo cáo đánh giá chất lượng tín hiệu và dataset – bao gồm kết quả đánh giá SNR, độ lặp lại, và phân tích thăm dò tương quan tín hiệu–nồng độ (mục 4.4 và 6.1).
- 5. Báo cáo Đồ án chuyên ngành (toàn bộ nội dung Phần I–VIII) và demo hệ thống thực hiện đo trực tiếp trên dung dịch glucose trước hội đồng.
Toàn bộ sản phẩm ở trên được giới hạn trong phạm vi thực nghiệm in-vitro (dung dịch glucose pha nước cất, đo qua cuvette), là nền tảng kỹ thuật và dữ liệu để triển khai Giai đoạn 2 (mở rộng sang mô giả/mô sinh học thật – ngón tay người – và xây dựng mô hình AI).
 
 
## 9 TÀI LIỆU THAM KHẢO
 
- [1] Noninvasive Blood Glucose Monitoring with Machine Learning Enhanced Transmittance Spectroscopy [URL 🔗](https://pubs.acs.org/acsodf/article/11/19/27931/5083478/Noninvasive-Blood-Glucose-Monitoring-with-Machine)
- [2] A Brief Review of OPT101 Sensor Application in Near-Infrared Spectroscopy Instrumentation for Intensive Care Unit Clinics [URL 🔗](https://pdfs.semanticscholar.org/4238/6721eafdeab0ed5d7b02caac0a8ef461db0e.pdf)
- [3] A. Hina and W. Saadeh, “Noninvasive Blood Glucose Monitoring Systems Using Near- Infrared Technology—A Review,” Sensors, vol. 22, no. 13, Art. no. 4855, Jun. 2022 [URL 🔗](https://www.researchgate.net/publication/361588339_Noninvasive_Blood_Glucose_Monitoring_Systems_Using_Near-Infrared_Technology-A_Review)
- [4] Q. Chen, W. Zhang, and W. Wu, “VIS/NIR/FIR spectroscopy for blood glucose monitoring: A review,” AIP Advances, vol. 15, no. 3, Art. no. 030703, Mar. 2025 [URL 🔗](https://pubs.aip.org/aip/adv/article/15/3/030703/3340479/VIS-NIR-FIR-spectroscopy-for-blood-glucose)
- [5] Sensors 2025, 25(12), 3591 (tổng quan cảm biến cho theo dõi glucose không xâm lấn), DOI: 10.3390/s25123591 [URL 🔗](https://doi.org/10.3390/s25123591)
- [6] Benchmark học máy và bộ lọc chemometrics cho đo glucose in-vitro bằng NIR/MIR, Heliyon 2024, e30981, DOI: 10.1016/j.heliyon.2024.e30981 [URL 🔗](https://doi.org/10.1016/j.heliyon.2024.e30981)
- [7] K. H. Hazen, M. A. Arnold, G. W. Small, “Temperature-Insensitive Near-Infrared Spectroscopic Measurement of Glucose in Aqueous Solutions,” Applied Spectroscopy, vol. 48, no. 4, pp. 477–483, 1994, DOI: 10.1366/000370294775268910 [URL 🔗](https://doi.org/10.1366/000370294775268910)
- [8] Sun C. et al., “The Correction Methods for Near Infrared Spectrum of Glucose Aqueous Solution to Reduce the Influence from Temperature,” Spectroscopy and Spectral Analysis, vol. 37, no. 11, p. 3391, 2017, DOI: 10.3964/j.issn.1000-0593(2017)11-3391-08 (trang bài báo) [URL 🔗](https://m.researching.cn/articles/OJ1717ac7a96b17037)
- [9] Texas Instruments, OPT101 Monolithic Photodiode and Single-Supply Transimpedance Amplifier (SBBS002B), ti.com/product/OPT101 [URL 🔗](https://www.ti.com/product/OPT101)
- [[10] Texas Instruments, ADS1115 datasheet, ti.com/product/ADS1115](https://www.ti.com/product/ADS1115)
- [11] Texas Instruments, TMP117 High-Accuracy, Low-Power, Digital Temperature Sensor, trang tổng hợp của Mouser [URL 🔗](https://co.mouser.com/ti-tmp117-temperature-sensor)
- [[12] Microchip, MCP9808 datasheet](https://cdn.sparkfun.com/assets/b/2/1/a/1/MCP9808.pdf)
- [[13] ams, TSL2591 (mô tả sản phẩm và thông số), learn.adafruit.com/adafruit-tsl2591](https://learn.adafruit.com/adafruit-tsl2591)
- [[14] Texas Instruments, OPT3001 Ambient Light Sensor (SBOS681), ti.com/lit/pdf/SBOS681](https://ti.com/lit/pdf/SBOS681)
- [15] Texas Instruments, AFE4490 Integrated Analog Front-End for Pulse Oximeters (SBAS602H), mục Ambient Cancellation Scheme [URL 🔗](https://www.ti.com/product/afe4490)
- [16] A. Savitzky, M. J. E. Golay, “Smoothing and Differentiation of Data by Simplified Least Squares Procedures,” Analytical Chemistry, vol. 36, pp. 1627–1639, 1964, DOI: 10.1021/ac60214a047 [URL 🔗](https://doi.org/10.1021/ac60214a047)
- [17] Analog Devices (Maxim), DS18B20 Programmable Resolution 1-Wire Digital Thermometer [URL 🔗](https://wcm-cce.cldnet.analog.com/media/cn/technical-documentation/data-sheets/2812.pdf)
- [[18] Vishay, VEML7700 High Accuracy Ambient Light Sensor](https://cdn.sparkfun.com/assets/c/a/5/0/6/VEML7700_Datasheet.pdf)