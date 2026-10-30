# Datasheet được lấy ở đâu và liên hệ thế nào với ước lượng glucose?

Tài liệu này giải thích nguồn datasheet, cách đọc các thông số đang được dùng và những bước còn thiếu giữa một linh kiện quang điện với nồng độ glucose ước lượng. Các thông số dưới đây đã được đối chiếu với tài liệu chính thức. Ví dụ mã ADC ở mục 5 chỉ minh họa phép đổi đơn vị; không phải dữ liệu đo của dự án.

## 1. Phân biệt ba loại thông tin

**Datasheet** là tài liệu thông số kỹ thuật do nhà sản xuất linh kiện công bố. Nó trả lời những câu hỏi như: LED phát tại bước sóng nào, detector đáp ứng ánh sáng ra sao, ADC đổi điện áp thành mã số theo thang nào, MCU có tài nguyên gì. Một datasheet không tự cung cấp nồng độ glucose của một dung dịch đang đo.

**Dataset tham chiếu** là tập các mẫu có đại lượng đo và nồng độ glucose đã biết để nghiên cứu. Dự án dùng dữ liệu [Fuglerud, DataverseNO V2.1, DOI 10.18710/NSHFAK](https://doi.org/10.18710/NSHFAK): các phổ đo bằng máy quang phổ bên ngoài, kèm nồng độ các dung dịch chuẩn. Ba cột 850/940/1050 nm được trích làm đầu vào. Xem [DATASET.md](DATASET.md).

**Hệ số hiệu chuẩn của mô hình** là các con số được thuật toán học từ những cặp đầu vào quang học–glucose trong tập fit. Chẳng hạn, mô hình PLS cuối cùng có ba trọng số và một intercept để tính mg/dL. Những hệ số này nằm trong [selected_model.json](../results/reference_run/selected_model.json); chúng không có sẵn trong datasheet OPT101 hoặc ADS1115.

Ba loại thông tin có vai trò khác nhau trong nghiên cứu:

1. Datasheet giúp xác định cấu hình, giới hạn và rủi ro phần cứng.
2. Dataset có nhãn cung cấp bằng chứng để học và đánh giá quan hệ quang–glucose.
3. Mô hình đã hiệu chuẩn dùng các đầu vào phù hợp để tạo ra giá trị glucose ước lượng.

Vì vậy, cách mô tả chính xác lần thử nghiệm hiện tại là **áp dụng thuật toán lên dataset đo tham chiếu, có xét các ràng buộc từ datasheet**. Chưa có cơ sở để nói thuật toán đã biến trực tiếp các bảng thông số linh kiện thành nồng độ glucose.

## 2. Nguồn và nơi lưu thông tin trong dự án

Danh mục gồm **bảy datasheet linh kiện/chip chính thức và một trang sản phẩm board chính thức**. Hai hạng mục khác trong Proposal chưa có mã linh kiện cụ thể. Dự án hiện lưu URL, revision, thông số được trích, phần tài liệu đã kiểm tra và giới hạn sử dụng tại:

- [hardware_sources.json](../data/provenance/hardware_sources.json): registry có cấu trúc để đọc bằng chương trình.
- [HARDWARE.md](HARDWARE.md): phân tích phần cứng và phép tính có điều kiện.
- [SOURCES.md](SOURCES.md): danh mục nguồn toàn dự án.

**Các PDF datasheet đầy đủ hiện chưa được đóng gói thành một thư mục PDF cục bộ trong dự án.** Người đọc mở tài liệu gốc qua các liên kết nhà sản xuất bên dưới. `data/reference/samples.csv` là dataset thực nghiệm tham chiếu, không phải một tập datasheet.

### 2.1. LED 940 nm — TSAL6200, Vishay

Nguồn: [TSAL6200, Document 81010, Rev. 2.4](https://www.vishay.com/docs/81010/tsal6200.pdf), đặc biệt trang 1–2.

Thông tin được sử dụng:

- Bước sóng đỉnh khoảng 940 nm và bề rộng phổ khoảng 30 nm.
- Góc nửa cường độ ±17° để xem xét hình học ghép quang.
- Dòng thuận tuyệt đối tối đa 100 mA.
- Điện áp thuận, công suất quang, các hệ số nhiệt và các đường đặc tính theo điều kiện thử.

Ví dụ về cách đọc đúng điều kiện: điện áp thuận 1,35 V và công suất quang 40 mW là giá trị điển hình được nêu tại dòng thử 100 mA, xung 20 ms. Proposal dự kiến khoảng 50 mA, nên không được coi hai giá trị trên là số đo đã biết tại điểm làm việc đó. Datasheet này không cho biết một thay đổi glucose 1 mg/dL sẽ làm tín hiệu 940 nm thay đổi bao nhiêu.

### 2.2. LED 850 nm — VSLY5850, Vishay

Nguồn: [VSLY5850, Document 83160, Rev. 1.2, 17/03/2025](https://www.vishay.com/docs/83160/vsly5850.pdf), trang 1–2.

Thông tin được sử dụng:

- Bước sóng đỉnh điển hình 850 nm; khoảng giá trị được nêu là 840–870 nm.
- Bề rộng phổ khoảng 30 nm.
- Góc nửa cường độ **±3°**.
- Dòng thuận tuyệt đối tối đa 100 mA; đặc tính điện áp, công suất và nhiệt theo điều kiện thử.

Góc ±3° khác mô tả xấp xỉ ±18° trong Proposal. Dự án giữ nguyên mã VSLY5850 và ghi nhận điểm cần hiệu chỉnh trong thiết kế hình học; không tự thay sang một LED khác. Giống TSAL6200, công suất điển hình ở 100 mA không phải công suất đã đo tại 50 mA.

### 2.3. Bộ thu quang — OPT101, Texas Instruments

Nguồn: [OPT101, SBBS002B, Rev. B](https://www.ti.com/lit/ds/symlink/opt101.pdf), các mục 6.3–6.8 và phần mô tả hoạt động.

Thông tin được sử dụng:

- Photodiode silicon tích hợp bộ khuếch đại chuyển đổi dòng–áp, điện trở hồi tiếp nội 1 MΩ.
- Điện áp nguồn 2,7–36 V.
- Đường đáp ứng theo bước sóng; độ đáp ứng 0,45 A/W chỉ được nêu tại **650 nm**.
- Điện áp offset đầu ra 5–10 mV, điển hình 7,5 mV.
- Giới hạn swing đầu ra, băng thông và nhiễu theo điều kiện bảng thông số.

Ví dụ: với điện trở hồi tiếp 1 MΩ và dòng quang tăng thêm 1 µA trong vùng hoạt động tuyến tính, thành phần điện áp do dòng quang tăng xấp xỉ `1 MΩ × 1 µA = 1 V`. Đây là quan hệ điện của TIA; chưa có thông tin để kết luận 1 V tương ứng với bao nhiêu mg/dL.

Không lấy 0,45 A/W tại 650 nm áp cho 850/940/1050 nm. Vùng khoảng 1050 nm gần phía suy giảm đáp ứng của silicon, cần kiểm chứng thực tế. Bảng thông số ghi mức đầu ra cao tối thiểu `VS−1,3 V` theo điều kiện thử; phép tính 2,0 V khi cấp 3,3 V không phải ngưỡng bão hòa chính xác, phổ quát cho mọi mạch.

### 2.4. Bộ đổi tương tự–số — ADS1115, Texas Instruments

Nguồn: [ADS1115, SBAS444E, Rev. E](https://www.ti.com/lit/ds/symlink/ads1115.pdf), các mục điều kiện vận hành, nhiễu, PGA và thanh ghi chuyển đổi.

Thông tin được sử dụng:

- ADC danh định 16 bit có dấu; tốc độ chọn được từ 8 đến 860 SPS.
- Các thang PGA, trong đó dự án phân tích thang ±2,048 V.
- Quy ước mã số và bước lượng tử điện áp.
- Nguồn 2,0–5,5 V, giới hạn điện áp chân vào, dòng điện và giao tiếp I2C.

Ở thang ±2,048 V, toàn dải chuyển đổi có độ rộng 4,096 V. Bước mã là `4,096/65536 = 62,5 µV`. Đo single-ended dương sử dụng nửa dương của dải mã có dấu; không có đủ 65536 mã riêng cho khoảng 0 đến +2,048 V.

Dải PGA mô tả thang chuyển đổi, không cho phép điện áp chân vượt nguồn. Độ phân giải danh định 16 bit cũng không phải độ chính xác 16 bit của toàn hệ thống. Cần biết độ nhạy quang–glucose đã hiệu chuẩn mới liên hệ sai số điện áp với sai số mg/dL.

### 2.5. Cảm biến nhiệt độ — TMP117, Texas Instruments

Nguồn: [TMP117, SNOSD82D, Rev. D](https://www.ti.com/lit/ds/symlink/tmp117.pdf), trang 1 và các mục thông số/chế độ chuyển đổi.

Thông tin được sử dụng:

- Sai số tối đa ±0,1°C trong khoảng −20…50°C.
- Độ phân giải 0,0078125°C mỗi LSB.
- Nguồn, giao tiếp I2C, thời gian/chế độ chuyển đổi và dòng điện.
- Dòng điển hình 3,5 µA gắn với chu kỳ chuyển đổi 1 Hz, không phải mọi cấu hình.

Cảm biến đo nhiệt độ của chính die. Muốn biết nó phản ánh nhiệt độ dung dịch tốt đến đâu phải xem xét vị trí gắn, tiếp xúc và độ trễ nhiệt. Datasheet không cung cấp hệ số bù glucose theo nhiệt độ của hệ quang đang thiết kế. Mô hình hiện tại không đưa nhiệt độ vào ba đặc trưng dự đoán.

### 2.6. Cảm biến ánh sáng — TSL2591, ams OSRAM

Nguồn: [TSL2591, DS000338 v3-00](https://look.ams-osram.com/m/c901de8e97608f8/original/TSL2591-DS000338.pdf), các trang mô tả chung, thông số điện, tích phân và đáp ứng phổ.

Thông tin được sử dụng:

- CH0 có photodiode toàn phổ gồm khả kiến và hồng ngoại; CH1 có đáp ứng hồng ngoại.
- Gain và thời gian tích phân chọn được 100–600 ms.
- Nguồn 2,7–3,6 V; dòng active điển hình 275 µA ở 3 V.
- Giao tiếp, thanh ghi và cách hình thành các đại lượng ánh sáng.

Lux là đại lượng được suy từ công thức gần đáp ứng mắt người; không thay thế trực tiếp tín hiệu truyền qua đo bởi OPT101 và không phải nồng độ glucose. Với thời gian tích phân tối thiểu 100 ms, không thể giả định có một kết quả ambient hoàn toàn mới, độc lập cho mỗi phép chuyển đổi ADC ở 860 SPS. Mô hình hiện tại không dùng lux hoặc các kênh TSL2591 làm đầu vào dự đoán.

### 2.7. Vi điều khiển — ESP32-S3, Espressif

Nguồn: [ESP32-S3 Series Datasheet v2.2](https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf), phần CPU/Memory và quản lý nguồn.

Thông tin được sử dụng: hai lõi LX7, tốc độ tối đa 240 MHz, 512 KB SRAM nội, FPU đơn chính xác, các ngoại vi và chế độ nguồn. Tài nguyên này giúp xem xét khả năng triển khai hàm hồi quy nhỏ. Tuy nhiên, dung lượng SRAM chip không đồng nghĩa toàn bộ dung lượng đó còn trống cho ứng dụng; tốc độ MHz không tự cho biết thời gian hoặc năng lượng của một suy luận.

Mô hình affine đã gộp có ba trọng số và một intercept: bốn số float32 chiếm 16 byte dữ liệu hệ số. Con số này chưa tính mã thực thi, stack/heap, bộ đệm, giao tiếp hoặc runtime. Cần đo trên board khi triển khai thật.

### 2.8. Board Yolo UNO — OhStem

Nguồn: [trang sản phẩm Yolo UNO chính thức](https://ohstem.vn/san-pham/yolo-uno/). Đây là **trang thông tin board**, không phải datasheet ESP32-S3.

Thông tin được sử dụng: chip ESP32-S3, các cổng giao tiếp, sơ đồ chân, nguồn và bộ nhớ được công bố. Trang hiện nêu Flash 16 MB ở phần mô tả nhưng 4 MB ở danh sách kỹ thuật, vì vậy chưa thể dùng trang này để chốt một con số Flash duy nhất cho board đang có. GPIO47/GPIO48 trong Proposal vẫn cần đối chiếu revision và pinout thực.

### 2.9. Hai hạng mục chưa có datasheet xác định

- **LED thứ ba khoảng 1050 nm:** Proposal chưa chốt mã. Chưa xác định được duy nhất phổ phát, công suất, điện áp thuận hoặc bề rộng phổ của linh kiện sẽ lắp.
- **Ba MOSFET driver:** Proposal chưa chốt mã. Cần thông số `RDS(on)` tại điện áp gate thực tế, khả năng tản nhiệt và tổn hao. Chỉ biết `VGS(th)` không đủ để kết luận MOSFET đã dẫn tốt khi điều khiển 3,3 V.

Không điền datasheet của một mã tùy chọn rồi mô tả như đó là linh kiện đã được Proposal chọn.

## 3. Một datasheet thường chứa những loại thông tin nào?

Khi đọc, cần ghi cả giá trị, đơn vị và điều kiện áp dụng:

1. **Đặc điểm và chức năng:** linh kiện làm gì, sơ đồ khối và ứng dụng nhà sản xuất gợi ý.
2. **Pinout và kết nối:** chức năng từng chân, giao tiếp, địa chỉ hoặc thanh ghi nếu có.
3. **Absolute maximum ratings:** giới hạn chịu đựng; đây không phải điểm làm việc được khuyến nghị.
4. **Recommended operating conditions:** miền nguồn, nhiệt độ hoặc điện áp để vận hành theo thiết kế.
5. **Electrical/optical characteristics:** bảng min/typ/max với dòng, nhiệt độ, tải và thời gian thử cụ thể. Giá trị typ không tự trở thành giới hạn được bảo đảm cho mọi linh kiện.
6. **Đường đặc tính điển hình:** ảnh hưởng của bước sóng, dòng, nhiệt độ, tần số hoặc tải. Không tự coi một đường cong điển hình là dữ liệu hiệu chuẩn glucose của từng board.
7. **Timing, nguồn và cơ khí:** thời gian chuyển đổi/ổn định, dòng điện theo chế độ, package, nhiệt và hướng dẫn bố trí mạch.

Các thông tin này cho phép kiểm tra một cấu hình có thể làm việc trong miền điện/quang phù hợp hay không. Chúng chưa trả lời được độ chọn lọc glucose, sai số mg/dL hoặc khả năng tổng quát giữa các ngày đo; các câu hỏi đó cần dữ liệu thực nghiệm và hiệu chuẩn riêng.

## 4. Từ quang học đến đầu vào mô hình: còn thiếu cầu nối nào?

Về nguyên lý, có thể mô tả chuỗi đo tương lai như sau:

```text
LED có phổ phát và dòng làm việc xác định
    → ánh sáng truyền qua dung dịch trong cuvette
    → OPT101 chuyển công suất quang nhận được thành dòng quang rồi điện áp
    → ADS1115 chuyển điện áp thành mã số
    → biểu diễn đặc trưng quang học đã được định nghĩa và hiệu chuẩn
    → mô hình học từ các mẫu chuẩn trên chính hệ đo
    → glucose ước lượng, mg/dL
```

Đây là giải thích quan hệ các đại lượng, không phải firmware hoặc pipeline xử lý tín hiệu được bổ sung vào phạm vi dự án.

### 4.1. Ánh sáng nhận được không chỉ phụ thuộc glucose

Gọi `P_i(λ;c,T,l)` là công suất phổ tới detector ở kênh LED i, đã bao gồm phổ nguồn, ghép quang, truyền qua mẫu, nhiệt độ T và chiều dài quang l. Nếu detector đang trong miền tuyến tính:

\[
I_{\mathrm{ph},i}=\int R_{\mathrm{OPT}}(\lambda)P_i(\lambda;c,T,l)\,d\lambda,
\qquad
V_i\approx V_{\mathrm{offset}}+R_f I_{\mathrm{ph},i}.
\]

Ở đây `R_OPT` có đơn vị A/W, `Rf` có đơn vị Ω, nên `Rf × Iph` có đơn vị V. Datasheet cho một phần đặc tính LED/detector, nhưng chưa cho toàn bộ `P_i` của mạch, cuvette và dung dịch thực tế.

Với giả thiết quang đơn sắc và điều kiện phù hợp, hấp thụ thập phân có dạng `A10=log10(Iblank/Isample)=εcl`. Trong hỗn hợp, nhiều thành phần cùng góp vào hấp thụ; hệ số glucose không thể lấy từ điện trở TIA hoặc độ phân giải ADC. Ba LED có phổ phát hữu hạn nên đầu ra còn là tích phân theo bước sóng. Vì vậy ba cột điểm phổ của máy quang phổ không đồng nhất với ba tín hiệu của LED thực.

### 4.2. Đặc trưng phải gắn với một quy ước đã xác minh

Ví dụ, một hệ đo có thể chọn định nghĩa hấp thụ thập phân từ tỷ số tín hiệu mẫu và blank đã được xác định đúng điều kiện. Nhưng muốn làm vậy phải biết blank là gì, thang điện áp, offset, chiều dài cuvette, cơ số log và tính ổn định của hệ quang. Các đại lượng phải được đo/xác minh, không lấy một giá trị điện áp tùy ý rồi gọi là số đo.

Dataset hiện tại cung cấp AU của máy quang phổ và chưa xác định rõ cơ số log. Mã nguồn giữ nguyên thang AU này để hiệu chuẩn; không biến nó thành điện áp giả. Vì thế **không đưa trực tiếp điện áp hoặc ADC count vào bộ hệ số AU hiện tại**.

### 4.3. Hiệu chuẩn tạo ra cầu nối thống kê tới mg/dL

Để ứng dụng trên phần cứng Proposal, cần có nhiều mẫu chuẩn mà nồng độ glucose được xác định độc lập bằng quy trình chuẩn bị/tham chiếu có căn cứ. Với mỗi mẫu, ghi các đặc trưng của chính hệ đo cùng điều kiện và ID lần pha/ngày đo. Sau đó:

1. Tách calibration, lựa chọn mô hình và test theo đơn vị thực nghiệm độc lập.
2. Học quan hệ từ đặc trưng quang sang nhãn glucose, đơn vị mg/dL.
3. Cố định mô hình và hệ số trước đánh giá test.
4. Dùng mô hình đó cho các mẫu mới trong miền áp dụng đã kiểm chứng.
5. So sánh với nhãn tham chiếu độc lập để biết độ chính xác có đạt mục tiêu nghiên cứu hay không.

Khả năng thực hiện phép tính hồi quy không bảo đảm ba kênh đã chứa đủ thông tin chọn lọc glucose. Nước, chất khác và nhiệt độ có thể tạo biến thiên tương tự; phải để dữ liệu độc lập kiểm chứng khả năng dự đoán. Hiệu chuẩn mới trên thiết bị là điều kiện còn thiếu, không phải công việc đã thực hiện trong nghiên cứu hiện tại.

## 5. Ví dụ sử dụng thật một thông số datasheet trong phép tính

Ví dụ dưới đây minh họa **cách đổi mã ADS1115 thành điện áp**. Chỉ cấu hình PGA và bước mã lấy từ datasheet; mã 16000 là một con số giả định để giải thích phép tính.

**Bước 1 — Xác định đúng cấu hình.** Giả sử ADS1115 đang dùng PGA ±2,048 V và trả về mã dương có dấu `N=16000`, trong điều kiện đầu vào/nguồn phù hợp.

**Bước 2 — Tính bước mã.**

\[
q=\frac{(+2.048)-(-2.048)}{2^{16}}
=\frac{4.096}{65536}
=0.0000625\ \mathrm{V/code}.
\]

**Bước 3 — Đổi mã sang điện áp danh định.**

\[
V=Nq=16000\times0.0000625=1.000\ \mathrm{V}.
\]

Đây là điện áp theo thang danh định của ADC; chưa tính sai số offset/gain/nhiễu thực tế. Nếu đổi PGA thì q thay đổi, nên không dùng 62,5 µV/code cho mọi cấu hình.

**Bước 4 — Xác định điều chưa biết.** Từ 1,000 V, vẫn chưa biết glucose. Còn thiếu tín hiệu blank/mẫu theo từng kênh, đặc trưng quang phù hợp, điều kiện cuvette và mô hình hiệu chuẩn trên thiết bị. Một giá trị điện áp còn có thể thay đổi do nguồn LED, vị trí cuvette hoặc chất khác.

**Bước 5 — Chỉ tính glucose sau khi có mô hình hợp lệ.** Khi đã học được mô hình từ các mẫu chuẩn của chính hệ đo và kiểm chứng đầu vào tương thích, mới có thể tính `g_hat=f(x)` bằng hệ số đã cố định. Bộ hệ số phổ kế trong nghiên cứu hiện tại chưa đáp ứng điều kiện chuyển thiết bị này.

Ví dụ trên không được gán cho mẫu `test-0001`: mẫu đó có ba AU đo bằng thiết bị của tác giả dataset, không có ba mã ADS1115 hoặc điện áp OPT101 được công bố kèm. Ví dụ glucose đã thực thi của mẫu này được lưu đầy đủ trong [worked_example.json](../results/reference_run/worked_example.json) và [báo cáo thực thi](../results/reference_run/REPORT.vi.md).

## 6. Những thông tin còn thiếu để dự đoán glucose bằng hệ đo thực tế

- Mã LED≈1050 nm, MOSFET, revision board và các thông số tương ứng.
- Phổ phát ở dòng/nhiệt thực, đáp ứng detector và hình học/chiều dài quang thực.
- Các đại lượng đo của blank và mẫu theo một định nghĩa đặc trưng nhất quán.
- Mẫu chuẩn ghép cặp đặc trưng–glucose, nguồn gốc và độ bất định của nồng độ tham chiếu.
- Dữ liệu nhiều lần pha/ngày đo độc lập để tránh nhầm độ trôi hoặc thành phần khác với glucose.
- Hệ số hiệu chuẩn học trên đúng thiết bị và kết quả test độc lập sau đóng băng.
- Phép đo sai số, độ trôi, thời gian, bộ nhớ và năng lượng trên board thực.

Danh sách này cũng được cụ thể hóa tại [HARDWARE_READINESS.md](HARDWARE_READINESS.md). Trong trạng thái hiện tại, datasheet hỗ trợ nghiên cứu khả thi; các giá trị glucose đã xuất là ước lượng từ dataset tham chiếu bên ngoài và chưa xác nhận khả năng đo của phần cứng Proposal.
