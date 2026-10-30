# Phần cứng, datasheet và giới hạn chuyển giao

Ngày kiểm tra nguồn: **30/10/2026**. Các URL, thông số và caveat dùng bởi chương trình nằm tại `config/study.json` (mục `hardware`); tài liệu dưới đây bổ sung giải thích và vị trí nguồn. Đây là nghiên cứu tính khả thi trên cấu hình trong Proposal, chưa phải kết quả thử nghiệm thiết bị. Các công thức phân tích bên dưới không tạo tín hiệu thu nhận, bộ lọc hoặc quy tắc loại mẫu.

## Cấu hình nền tảng

Giữ mục tiêu đo **truyền qua dung dịch trong cuvette** và cấu hình ba LED 850/940/≈1050 nm → OPT101 → ADS1115 → Yolo UNO/ESP32-S3; TMP117 và TSL2591 vẫn là cảm biến của thiết kế. Không đổi thành đầu đo trên người hoặc thay linh kiện khi chưa có căn cứ. Proposal gốc được giữ nguyên; phạm vi phần mềm mới và các hiệu chỉnh kỹ thuật được giải thích trong tài liệu nghiên cứu, không sửa âm thầm nội dung gốc.

## Những thông số đã xác minh

**H01 — TSAL6200.** Datasheet Vishay 81010, rev 2.4, pp 1–2: đỉnh940 nm, bề rộng phổ30 nm, góc nửa cường độ±17°, dòng thuận tuyệt đối tối đa100 mA. Công suất quang40 mW và điện áp thuận1.35 V là giá trị điển hình ở100 mA với điều kiện xung ghi trong tài liệu; không được gán chúng cho điểm làm việc50 mA của Proposal. Bề rộng phổ yêu cầu xét cả dải phát khi chuyển mô hình từ phổ kế sang LED. [Datasheet chính thức](https://www.vishay.com/docs/81010/tsal6200.pdf).

**H02 — VSLY5850.** Datasheet Vishay 83160, rev 1.2, pp 1–2: đỉnh điển hình850 nm, khoảng840–870 nm; bề rộng phổ30 nm, góc nửa cường độ**±3°**, khác≈±18° trong Proposal. Dòng tối đa100 mA; điện áp 1.65 V và công suất55 mW điển hình được công bố ở100 mA. Giữ mã linh kiện, nhưng thiết kế hình học phải theo góc datasheet. Không suy diễn công suất ở50 mA hoặc hệ số hấp thụ glucose từ các giá trị này. [Datasheet chính thức](https://www.vishay.com/docs/83160/vsly5850.pdf).

**H03 — OPT101.** TI SBBS002B, mục 6.3–6.8: nguồn2.7–36 V, điện trở hồi tiếp 1MΩ; đáp ứng0.45A/W chỉ ở650 nm. Figure 1 cho đường đáp ứng phổ điển hình giảm về phía bước sóng dài; không cung cấp bảo đảm độ nhạy1050 nm. Offset ngõ ra5–10 mV, điển hình7.5 mV. Bảng6.5 ghi mức ngõ ra cao tối thiểuVS−1.3 V, điển hìnhVS−1.15 V theo điều kiện bảng. Với3.3 V, 2.0 V là phép tính bảo thủ từ mức tối thiểu, **không phải ngưỡng bão hòa chính xác của mọi thiết bị**. Giá trị14kHz và thông số nhiễu cũng có điều kiện đo; không đồng nghĩa tốc độ hay nhiễu của hệ thống3.3 V. [Datasheet chính thức](https://www.ti.com/lit/ds/symlink/opt101.pdf).

**H04 — ADS1115.** TI SBAS444E, mục 5.3, 6.1, 7.3.3: 16 bit có dấu, 8–860 SPS, nguồn2.0–5.5 V. Ở PGA±2.048 V, bước mã q=4.096/65536=62.5 µV; phép đo single-ended dương sử dụng nửa dương của dải mã. Dải PGA là thang chuyển đổi, không cho phép điện áp chân vượt nguồn: miền vận hành GND…VDD khác miền absolute maximum GND−0.3…VDD+0.3 V. Độ phân giải danh định không bằng độ chính xác toàn chuỗi. Dòng150 µA là giá trị điển hình chế độ chuyển đổi liên tục. [Datasheet chính thức](https://www.ti.com/lit/ds/symlink/ads1115.pdf).

**H05 — TMP117.** TI SNOSD82D, p 1 và mục 7.4: sai số tối đa±0.1°C trong−20…50°C; LSB0.0078125°C. Dòng3.5 µA điển hình ứng với chu kỳ1 Hz, không phải mọi cấu hình. Nguồn tối thiểu1.7 V trong−55…70°C, 1.8 V khi xét toàn dải nhiệt. Nhiệt độ die không tự động bằng nhiệt độ dung dịch; cần kiểm tra tiếp xúc nhiệt và độ trễ. Datasheet không cung cấp hệ số bù glucose. [Datasheet chính thức](https://www.ti.com/lit/ds/symlink/tmp117.pdf).

**H06 — TSL2591.** ams OSRAM DS000338 v3-00, pp 1, 6–7, 11, 16: CH0 toàn phổ và CH1 hồng ngoại; lux là phép quy đổi gần đáp ứng mắt người. Nguồn2.7–3.6 V; dòng active điển hình275 µA ở3 V; thời gian tích phân100–600ms. Vì vậy không thể có một kết quả ambient mới, độc lập ở mỗi chuyển đổi ADC860 SPS. Không dùng lux để thay tín hiệu truyền qua của OPT101 hoặc tính nồng độ glucose. Cần đo đáp ứng vùng850–1050 nm và gắn đúng vị trí cơ khí. [Datasheet chính thức](https://look.ams-osram.com/m/c901de8e97608f8/original/TSL2591-DS000338.pdf).

**H07–H08 — ESP32-S3 và Yolo UNO.** Datasheet ESP32-S3 v2.2, phần CPU/Memory, nêu hai lõi LX7, tối đa240 MHz, 512 KB SRAM nội và FPU đơn chính xác. Đây là tài nguyên chip; phần còn lại cho ứng dụng tùy runtime. Trang OhStem ghi16 MB Flash trong mô tả nhưng4 MB trong danh sách kỹ thuật; phải kiểm tra phiên bản board. GPIO47/48 trong Proposal vẫn là đề xuất cần đối chiếu pinout, không mặc định là chân rảnh. [Datasheet Espressif](https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf), [trang Yolo UNO](https://ohstem.vn/san-pham/yolo-uno/).

**H09–H10 — Chưa đủ mã linh kiện.** Proposal chưa chốt LED≈1050 nm và mã ba N-MOSFET nên chưa thể dẫn datasheet tương ứng duy nhất. Không tự thay mã hàng. Cần xác định phổ phát, điện áp và công suất LED3; RDS(on) ở điện áp gate thực tế, tổn hao và nhiệt của MOSFET. VGS(th) đơn thuần không chứng minh khả năng đóng hoàn toàn ở3.3 V. Với giả định 50 mA qua 75 Ω trong Proposal, phép tính I²R=0.1875 W cho thấy cần đánh giá dự phòng nhiệt và derating của điện trở1/4 W; không xác nhận dòng thực tế vì VF, nguồn và tổn hao chưa được đo.

## Từ phổ tham chiếu đến ba kênh LED

Giá trị phổ tại850/940/1050 nm chỉ là **đặc trưng tham chiếu gần bước sóng**, không phải mẫu của ba LED thật. Tín hiệu kênh i về nguyên lý phụ thuộc tích phân:

\[
V_i-V_{\mathrm{offset}}\propto R_f\int E_i(\lambda)\, T(\lambda, c, T_s, l)\, R_{\mathrm{OPT}}(\lambda)\, d\lambda.
\]

E là phổ phát và ghép quang, T là truyền qua theo nồng độ c, nhiệt độ mẫu Ts và chiều dài l; ROPT là đáp ứng detector. Đây là biểu thức kỹ thuật cho phép ghép quang–điện tuyến tính, không phải quan hệ hiệu chuẩn glucose đã biết. Thiếu E thực đo, đường quang và đáp ứng hệ thống thì không được tích phân bằng hệ số bịa đặt. Chọn ba giá trị phổ hữu ích để kiểm tra thuật toán với cùng số đầu vào dự kiến; không xác nhận khả năng phân biệt glucose bằng phần cứng.

Hiệu chuẩn hấp thụ quang thường dùng A10=log10(Iblank/Isample), nhưng phải biết quy ước log, mẫu blank, chiều dài cuvette và điều kiện của nguồn dữ liệu. Không chuyển số hấp thụ từ phổ kế thành điện áp ADC khi thiếu ánh xạ vật lý. Mô hình hồi quy chỉ có ý nghĩa trong miền đặc trưng và thang đơn vị đã được hiệu chuẩn.

## Phân tích lượng tử hóa có điều kiện

Để đánh giá mức khuếch đại sai số của mô hình đã chọn, có thể xét riêng một kịch bản toán học: net blank Vb>0 và net sample Vs>0 đã được xác định; A10=log10(Vb/Vs); mỗi điện áp có sai số lượng tử độc lập đều ±q/2. Khi đó:

\[
\sigma_A=\frac{q}{\sqrt{12}\ln10}\sqrt{V_b^{-2}+V_s^{-2}},\quad q=62.5\,\mu V.
\]

Nếu Vb=Vs=1 V, sigmaA≈1.108×10⁻⁵AU; nếu cả hai 0.1 V thì≈1.108×10⁻⁴AU. Đây là điện áp giả định để tính độ nhạy, **không phải dữ liệu đo**. Với mô hình đóng băng f và gradient J=∂f/∂A, phương sai glucose bậc nhất là JΣAJᵀ; nếu các kênh độc lập và cùng sigmaA thì sigmaGlucose=sigmaA||J||₂. Đối với mô hình tuyến tính, J chính là vector hệ số đã quy về đầu vào ban đầu.

Kết quả này chỉ là đóng góp lượng tử hóa theo giả định. Nó không bao gồm nhiễu analog, trừ tối, tương quan kênh, gain/offset/INL, sai số pha dung dịch, sai số nhiệt hoặc chuyển giao phổ kế→LED. Nếu đầu vào của dataset dùng log tự nhiên hoặc quy ước chưa rõ, phải đổi thang gradient tương ứng trước khi gắn kết quả với phần cứng. Không gọi con số này là độ bất định toàn phần hay giới hạn phát hiện glucose.

## Tính toán, bộ nhớ và năng lượng

Hồi quy tuyến tính nhiều biến, Ridge và PLS sau khi gộp hệ số đều có thể suy luận y=b+βᵀx với ba đầu vào: 3 phép nhân, 3 phép cộng; bốn hệ sốfloat32 chiếm16 byte, chưa tính mã chương trình, runtime, đầu vào và metadata. Có thể giữ thêm tham số chuẩn hóa nếu không gộp chúng; phải thống nhất export với thực thi. Huấn luyện thực hiện trên máy tính; không cần nhúng thư viện Python vào MCU.

SVR RBF cần tính khoảng cách và hàm mũ cho từng support vector; với m vector và p=3, payload số thực đầy đủ của support vectors, dual coefficients, scaler mean/scale, gamma và intercept là `4[m(p+1)+2p+2] byte`, chưa tính cấu trúc/allocator. Với p=3 và m=193 hiện tại, tổng là 3120 byte, gấp 195 lần 16 byte của affine ba kênh. Khả năng nằm trong SRAM phải đo trên runtime thực; lượng phép tính lớn hơn một tích vô hướng và chưa phải bằng chứng năng lượng. Độ chính xác trên dữ liệu tham chiếu vẫn là điều kiện phải xét trước khi chọn thuật toán.

Không có phép đo thời gian suy luận hoặc năng lượng trên ESP32-S3 trong dự án này. Timing Python trên máy chủ không thay thế benchmark MCU. Năng lượng phải tính từ E=∫V(t)I(t)dt trong cùng điều kiện đo; chưa biết duty cycle, dòng board và thời gian thực thi thì không công bốµJ/mẫu. Mô hình ít phép tính tạo cơ hội ngủ giữa các lần suy luận; nguồn sáng, cảm biến và kết nối vô tuyến cũng phải được đo khi đánh giá tổng năng lượng.

## Những việc cần xác minh khi có phần cứng

1. Chốt mã LED3, MOSFET và phiên bản Yolo UNO; xác nhận GPIO và nguồn/I2C.
2. Đo phổ phát ở dòng làm việc, đáp ứng detector tại từng kênh và ghép quang qua cuvette.
3. Xác định chiều dài quang, blank, thang log và hệ số hiệu chuẩn trên chính thiết bị.
4. Đánh giá điện áp, headroom, nhiễu và sai số tổng; LSB ADC không cung cấp độ nhạy glucose.
5. Đo nhiệt độ dung dịch, độ trễ TMP117 và ảnh hưởng nhiệt trên nồng độ ước lượng; không áp hệ số của bước sóng khác.
6. Thu các lần pha độc lập trên nhiều ngày, nồng độ tham chiếu và độ bất định; chia theo lô/ngày trước khi hiệu chuẩn.
7. Kiểm chứng chuyển giao mô hình bằng tập đo độc lập của thiết bị, bao gồm nhiễu do chất khác và thay đổi điều kiện quang.
8. Benchmarkfloat32, RAM/Flash, thời gian và năng lượng trên MCU. Chỉ kết luận sẵn sàng phần cứng sau các kiểm chứng này.

Các mục trên là câu hỏi nghiên cứu tương lai; dự án hiện tại không tái triển khai firmware, lọc nhiễu hay hệ thống ngưỡng loại mẫu.

## Ứng viên nhiệt độ và đầu ra đang dùng

Cấu hình hiện hành chọn OLS làm đại diện affine với dung sai hòa; PLS3 gần tương đương. Bốn họ đều có kết quả test riêng trong [báo cáo cùng lần chạy](../results/run/REPORT.vi.md). Ứng viên OLS có nhiệt độ nguồn thêm một hệ số và median fit: payload float32 24 byte. Đây là hiệu chuẩn thống kê với metadata nhiệt của nguồn, chưa phải bù nhiệt đã xác nhận bằng TMP117. Không có TSL2591 hoặc LED-off trong dataset để tự tạo phép đo thêm.
