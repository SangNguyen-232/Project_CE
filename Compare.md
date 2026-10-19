# So sánh mã nguồn hiện tại với commit 09b0351

<a id="compare-1"></a>

## 1. Mốc so sánh và phạm vi kết luận

Mốc cũ là commit `09b0351d8aece8bcabc0575402d59f87d86e3a4f` (`first commit`). Mốc hiện tại là working tree được rà soát ngày **19/10/2026**, gồm cả các thay đổi chưa commit; HEAD khi rà soát là `33f2e57e5eb2aab1f3cea78a76c5b2b380ba9c25`. Không dùng riêng HEAD để đại diện các sửa đổi chưa commit. Phiên bản phần mềm Python hiện tại là `3.1.0`, firmware tự khai báo `nir-stage1-3.1.0`, config mặc định `3.1.0-mapping-trial`, QC registry `3.1.0`; CSV frame và giao thức thu frame vẫn là v2, giao thức burst là 1. Đây là các lớp version khác nhau.

Đối chiếu được thực hiện bằng cách đọc trực tiếp mã ở commit cũ, mã hiện tại, cấu hình, schema, kiểm thử và chạy lại các luồng phần mềm. Các số liệu dưới đây là kết quả mô phỏng có seed xác định. Chưa có phép thử trên board/cảm biến thật trong đợt rà soát này. Config vẫn `PROVISIONAL`, `hardware.verified=false`; model nhiệt và đối chứng quang mặc định chưa sẵn sàng.

[Instruct.md](Instruct.md) hướng dẫn tái tạo; [Map.md](Map.md) ánh xạ đủ năm yêu cầu và bảy tình huống của tài liệu ánh xạ cũ.

Các sửa đổi hiện có sau HEAD cần được tính vào bản mô tả này: gate loại dark thấp bất thường; Hampel kiểm dự phòng ở biên; CV chỉ chặn khi SD vượt noise_floor; trend quang dùng I_input khi có bù; residual burst có sàn nhiễu tuyệt đối; policy QC registry đã phản ánh bù nhiệt có điều kiện. Các sửa đổi đó giữ nguyên version chuỗi, vì vậy cần ghi cả hash mã/config thay vì chỉ đọc version.

Working tree còn có `Project_CE.code-workspace` và `firmware/.gitignore` chưa được commit tại thời điểm rà soát bổ sung. Các file editor tự sinh đã có trong `firmware/.vscode/`, bị ignore bởi rule ở gốc. Chúng phục vụ môi trường phát triển, không thay thuật toán hoặc giá trị mặc định của pipeline.

<a id="compare-2"></a>

## 2. Thay đổi mục tiêu của pipeline

**Commit cũ:** `signal_processing.py` là một pipeline dài, vừa đọc dữ liệu, trừ nền, kiểm gate, loại ngoại lai, bù nhiệt tùy chọn, chọn Savitzky–Golay, vừa tính I0, độ hấp thụ Beer–Lambert, R² theo nồng độ, LoB/LOD/LOQ ước lượng, tỷ số phổ/NDI và minh họa GroupKFold. Simulator đặt trước hệ số hấp thụ theo nồng độ. Mã cũ đã ghi rõ dữ liệu mô phỏng, không khẳng định kết quả lâm sàng và mặc định tắt bù nhiệt; cần ghi nhận các điểm đúng này.

**Hiện tại:** tập trung vào thu và xử lý tín hiệu sau firmware bằng Python: trừ nền, loại điều kiện vật lý không đạt, phát hiện xung, kiểm độ ổn định nhóm, lọc thời gian; thêm công cụ đặc trưng nhiệt/đối chứng và nhánh burst để khảo sát 50/100/150 Hz. Không tính I0/A, LOD/LOQ, hồi quy nồng độ, đặc trưng ML hay huấn luyện AI. Các trường `concentration`, `sample_type` được giữ cho hợp đồng dữ liệu, không làm nhãn quyết định lọc.

**Ưu điểm:** phù hợp trực tiếp với bốn yêu cầu kỹ thuật cốt lõi; tránh dùng một quan hệ glucose đã được cài trong simulator làm bằng chứng thiết bị đo được glucose. Kết quả tập trung vào chất lượng quan sát và khả năng tái tạo.

**Đánh đổi:** các báo cáo hóa lượng và dashboard của bản cũ không còn được cung cấp. Nếu cần quay lại thí nghiệm nồng độ hoặc ML, phải xây dựng lớp phân tích riêng và dữ liệu đối chứng thực; không thể xem bản hiện tại là bản thay thế tương thích đầu ra của toàn bộ pipeline cũ.

<a id="compare-3"></a>

## 3. Cấu trúc và trách nhiệm mã nguồn

Commit cũ chỉ có ba script Python và config, kèm CSV/ảnh kết quả đã lưu; không có `requirements.txt`, bộ test hay source firmware trong commit đó. Script xử lý tạo thư mục output, nạp config và in thông tin ngay khi import. Đường dẫn input/output chủ yếu cố định trong mã.

Hiện tại các CLI gọi package `nir_pipeline`, công cụ trong `scripts`, source firmware, schema, test và CI. [Struct.md](Struct.md) liệt kê đầy đủ từng file; tài liệu này chỉ nêu các khác biệt có ảnh hưởng hành vi.

Gốc repository và gốc project PlatformIO là hai thư mục khác nhau: repository ở `Project_CE/`, firmware project ở `Project_CE/firmware/`. [Project_CE.code-workspace](Project_CE.code-workspace) mở đồng thời hai folder có tên `Project_CE` và `firmware`, đặt thư mục ban đầu của terminal mới về gốc repository. `.github/workflows/tests.yml` tiếp tục dùng `platformio run -d firmware`; vị trí INI chưa được chuyển lên gốc. Workspace này không tự thay compiler/include paths mà PlatformIO sinh cho project con.

**Ưu điểm:** chức năng có thể kiểm riêng, CLI nhận đường dẫn rõ ràng, import không tự chạy pipeline. Test `IntegrationTests.test_import_without_io_or_print` kiểm hành vi import.

**Nhược điểm:** số thành phần và metadata tăng, cần hiểu nhiều hợp đồng version; phong cách mã hiện tại có nhiều câu lệnh gộp ngắn nên vẫn còn dư địa cải thiện khả năng đọc. Chưa đóng gói thành package cài qua `pip install .`; các CLI nên chạy từ gốc repo.

<a id="compare-4"></a>

## 4. Hợp đồng dữ liệu và thời gian

<a id="compare-4-1"></a>

### 4.1. CSV cũ 24 cột → frame v2 34 cột

Commit cũ dùng 24 cột: định danh, nồng độ/lặp/timestamp, chín điện áp ON/dark, TMP117 và TSL2591. Logger nhận dòng có ít nhất 24 trường, ghi trước khi hoàn tất kiểm kiểu và có thể thay timestamp thiết bị bằng giờ host. Không có `boot_id`, `dev_ts_ms`, PGA thực khai báo hoặc version thu trong từng frame.

Hiện tại firmware xuất đúng 33 cột; host thêm `host_received_at_utc` thành 34 cột. Mười trường bổ sung so với v1 là `schema_version`, `config_version`, `fw_version`, `sample_type`, `cuvette_id`, `run_order`, `pga_mv`, `dev_ts_ms`, `boot_id`, `host_received_at_utc`. Các tên `S850_on`/dark và hai kênh còn lại mang đơn vị mV.

Parser kiểm header đúng tên và thứ tự, đủ số trường, số hữu hạn, integer hợp lệ, UTC host, ID ASCII và metadata nhất quán. Không sắp xếp lại dữ liệu lỗi. Duplicate, đảo order/clock, tái dùng boot đã đóng và sample ID đổi metadata được cách ly. `run_order` bị nhảy tạo cảnh báo `ORDER_GAP`; gap sẽ tách đoạn lọc.

**Ưu điểm:** không đánh đồng giờ nhận USB với thời điểm đo; không ghép mẫu qua reset. Vị trí dòng lỗi vẫn được giữ trong `invalid_records.csv` để đánh giá nhóm.

**Đánh đổi:** CSV v1 chỉ được kiểm bằng `--validate-only --schema-version 1`; không được tự chuyển thành v2 để xử lý. Cần thu lại hoặc cung cấp metadata có căn cứ bằng một quy trình khác; repo không có CLI migration tự dựng thông tin thiếu.

Kiểm trực tiếp `09b0351:data/raw_dataset.csv` bằng parser v1 hiện tại cho 89 valid/1 invalid: dòng 86 có counts TSL=-1, dù status I2C_ERR. Parser yêu cầu integer không âm nên CLI validate trả 1; status lỗi không miễn kiểm kiểu/range. Lệnh và cách diễn giải được ghi tại [Instruct, mục 11](Instruct.md#instruct-11).

<a id="compare-4-2"></a>

### 4.2. Phân đoạn thực sự theo quá trình thu

Bản cũ nhóm theo `sample_id`, loại điểm rồi sắp xếp theo session/batch/nồng độ/sample/lặp trước khi lọc. Không có kiểm cadence thiết bị, nên các điểm còn lại có thể bị coi là liền nhau dù giữa chúng đã mất/loại quan sát.

Bản hiện tại giữ thứ tự vào; nhóm là một lượt liên tiếp của `(session_id, boot_id, sample_id)` và có hậu tố order đầu. Lọc tiếp tục chia đoạn nếu có frame loại, source-line gap, order gap hoặc thời gian khác `500 ± 50 ms` ở mặc định. Không lọc xuyên nhóm, phiên, boot hoặc lỗ hổng thu.

**Đánh đổi:** nhiều khoảng trống hơn, đặc biệt khi nhiễu rải rác. Đó là dữ liệu thiếu hỗ trợ lọc; không được điền 0 hay nội suy để tăng số điểm clean.

<a id="compare-5"></a>

## 5. Gate vật lý: điều gì được giữ và điều gì thay đổi

Cả hai phiên bản đều dùng `D=(dark_pre+dark_post)/2`, `I=ON−D`, tách phép trừ nền OPT101 khỏi giám sát TSL2591. Các ngưỡng **5 mV tín hiệu yếu, 1900 mV bão hòa, 3 mV dark drift, nhiệt 25±1 °C, counts/lux reject** đã có trong JSON của commit cũ; không phải tất cả đều mới được thêm. Giá trị fallback trong script cũ khác JSON ở một số chỗ, ví dụ cutoff bão hòa 2400 mV và yếu 10 mV, có thể làm hành vi thay đổi khi mất file config.

Các sửa đổi thực chất ở `core.py::physical_gate` và `config.py`:

1. Bão hòa kiểm cả ON, dark-pre, dark-post; dùng `>=1900 mV` hoặc `>=PGA`. Bản cũ chỉ kiểm ON `>cutoff`. Như vậy đúng cutoff hiện bị loại và dark bão hòa không thể được che sau phép trừ nền.
2. Tín hiệu yếu kiểm `I<=0` hoặc `I<5 mV`; dark âm hoặc `dark_baseline_mv−D>dark_excess_mv` có `INVALID_OPTICAL:λ`. Với default, D<4,5 mV bị loại; đúng 4,5 mV chưa bị loại bởi điều kiện nền thấp. Bản cũ chủ yếu so I với cutoff.
3. Thêm kiểm dark tuyệt đối vượt baseline: `D−7,5>3 mV`, tạo `DARK_EXCESS:λ` và `AMBIENT_LEAK:λ`. Bản cũ khai báo ngưỡng dark excess nhưng gate chủ yếu dùng chênh pre/post. Hiện phân biệt `DARK_DRIFT` với dấu hiệu nền cao.
4. TSL kiểm bão hòa cả CH0 và CH1, lux âm/status lỗi, gain và integration đúng config. Counts/lux vẫn là đại lượng riêng, không trừ khỏi mV.
5. Thêm kiểm PGA và version config. PGA mặc định hiện là ±2048 mV; JSON cũ khai báo ±4096 mV.
6. Giữ gate nhiệt theo status, tuổi >1000 ms, khoảng 15–40 °C và dung sai ±1 °C quanh 25 °C. Thêm QC xu thế nhiệt theo giây ở cấp nhóm.
7. Tên lý do được chuẩn hóa và xuất riêng cờ kênh, lý do loại frame, cờ nhóm và cảnh báo. Không còn tầng cảnh báo ambient nhẹ theo các ngưỡng 25/15 counts và 0,05 lux như bản cũ.
8. Config thiếu/khóa lạ/sai kiểu/NaN/cửa sổ sai bị từ chối; không tự fallback sang cấu hình khác. `load_config` còn kiểm version QC registry.

**Ưu điểm:** điều kiện rõ đơn vị, có test tại biên, nhất quán giữa raw và QC. Một kênh lỗi loại toàn bộ vector ba kênh.

**Nhược điểm:** các giá trị vẫn là ngưỡng thử. Kiểm cờ không chứng minh nguyên nhân là đứt dây, bọt, hở nắp hay ESD. Mất lớp cảnh báo ambient nhẹ có thể giảm độ nhạy theo dõi sớm; cần thiết kế lại từ dữ liệu thật nếu có nhu cầu. Frame hiện không có trường tuổi TSL riêng; firmware tạo phép tích phân mới mỗi frame, nhưng CSV nhập ngoài không tự chứng minh được độ tươi này.

<a id="compare-6"></a>

## 6. Ngoại lai và lựa chọn bộ lọc

<a id="compare-6-1"></a>

### 6.1. Từ Tukey đồng thuận + thay spike sang Hampel tạo mask

Bản cũ tính Tukey IQR/MAD trên toàn nhóm, loại chính thức bằng Tukey 1,5 IQR với ít nhất hai trong ba kênh đồng thuận. Sau đó Hampel ba điểm thay điểm bất thường bằng median trước SG; MAD bằng 0 có thể khiến Hampel không phát hiện. Một xung đơn kênh có thể không qua luật đồng thuận, rồi bị thay giá trị trong tầng lọc mà không có lý do loại riêng.

Bản hiện tại chạy Hampel **một lượt**, từng kênh, cửa sổ năm điểm; `scale=max(1.4826×MAD, noise_floor_mv)`, `k=3`, noise floor mặc định 0,5 mV. Kênh vượt ngưỡng tạo `SPIKE_CH:λ`, loại toàn frame, giữ nguyên raw. Cửa sổ chỉ dùng đoạn liên tục qua gate. Điểm thiếu cửa sổ chuẩn vẫn được kiểm bằng cửa sổ đối xứng nhỏ hơn nếu có thể; tại hai đầu dùng median/MAD cả đoạn nếu đoạn≥3 điểm. Các điểm này vẫn `INSUFFICIENT_CONTEXT` và không tăng detection_coverage, ngay cả khi đã phát hiện spike. Đoạn dưới ba điểm không có kiểm dự phòng; không khẳng định phát hiện mọi xung biên hoặc nhiễu dài.

**Ưu điểm:** phát hiện đơn kênh, có sàn chống MAD=0 và dấu vết loại rõ ràng. Không biến giá trị thay thế thành quan sát thật.

**Đánh đổi:** mất toàn vector khi chỉ một kênh lỗi, giảm yield; Hampel nhỏ không bắt được mọi nhiễu kéo dài hoặc mọi xung ở biên. Bước nhảy kéo dài cần QC nhóm thay vì chỉ detector xung.

<a id="compare-6-2"></a>

### 6.2. Từ SG mặc định sang MA3 cho mức đo gần ổn định

Bản cũ so RMSE giữa đầu ra lọc và chính tín hiệu đầu vào nhiễu rồi dùng SG5/bậc 2 làm bộ lọc chính. Mã cũ có cảnh báo về SNR phần dư, nhưng độ gần raw không đo được độ gần tín hiệu thật. MA cũ dùng cửa sổ thiếu điểm ở biên; nhóm ngắn trả chuỗi đã qua Hampel như đầu ra.

Bản hiện tại mặc định MA3; SG5/bậc 2 và `none` là lựa chọn đối chiếu. Chỉ xuất điểm có đủ cửa sổ thật, kể cả với SG vốn có chế độ tính biên. Không đủ hỗ trợ thì để trống và ghi trạng thái. Cửa sổ chuẩn Hampel cần hai frame tương lai, MA3 cần một; cả chuỗi xử lý còn phụ thuộc mask láng giềng, kiểm biên cả đoạn và QC nhóm hoàn chỉnh. Đây là xử lý offline, không cam kết độ trễ chỉ một hay hai frame.

`scripts/compare_filters.py` cho ba phương pháp dùng cùng dark/gate/Hampel, cùng điểm được cả ba hỗ trợ, so với latent truth độc lập. RMSE gộp bằng tổng bình phương lỗi trên mọi kênh/seed, không trung bình trực tiếp các RMSE. Không có điểm hỗ trợ thì RMSE `null`.

Benchmark hiện dùng truth độc lập và hai dải seed; số liệu và phạm vi kết luận được tập trung tại mục 10 bên dưới. Cả ba phương pháp dùng chung detector nên không thể lấy số lỗi phát hiện để kết luận riêng về khả năng phát hiện của MA hoặc SG.

**Đánh đổi:** MA làm nhòe thay đổi nhanh; SG có thể phù hợp hơn khi cần bảo toàn hình dạng biến thiên. Muốn đổi mục tiêu đo phải đánh giá lại. Cả hai chưa phải bộ lọc trực tuyến không trễ.

<a id="compare-7"></a>

## 7. QC nhóm và thống kê

Bản cũ in CV trước gate và cảnh báo trend chủ yếu ở 940 nm; trend không tự chặn nhóm. Summary còn tính CV từ tín hiệu đã làm mượt, dễ bị diễn giải thành độ lặp thiết bị tốt hơn thực tế.

Bản hiện tại kiểm cả ba kênh trên dữ liệu chưa làm mượt. Mean/SD/CV dùng I raw sau trừ nền của frame còn hợp lệ; SD mẫu ddof=1, mean sau lọc có cột riêng. `UNSTABLE_GROUP:λ` cần CV>2% **và** SD>noise_floor_mv của kênh (0,5 mV mặc định), giúp tránh loại nhóm mức thấp chỉ vì CV cao trong vùng sàn nhiễu. Trend dùng I_input (đã bù nếu áp dụng), lấy giá trị lớn hơn giữa Theil–Sen trên khoảng đo và chênh median một phần ba đầu/cuối; chuỗi để kiểm trend lấy các frame qua gate, trước loại Hampel. Xu thế nhiệt cũng lấy các frame qua gate.

QC nhóm hiện chặn đầu ra theo số điểm, tỷ lệ loại/context, CV/trend quang, xu thế nhiệt, invalid record và đối chứng nếu bật. Bản ghi lỗi không gán được nhóm chặn mọi nhóm trong lượt. Danh sách ngưỡng và biên chính xác nằm trong [Map.md, mục 5](Map.md#map-5); không phụ thuộc mức mượt của kết quả.

`frame_decision=KEEP` không đủ để dùng kết quả. `accepted_for_analysis=true` đòi có điểm lọc được hỗ trợ và nhóm `ACCEPTED`. `clean_dataset.csv` chỉ lấy các điểm đó; `rejected_log.csv` gồm mọi frame bị loại khỏi tập cuối, kể cả frame KEEP thuộc nhóm REMEASURE hoặc thiếu hỗ trợ. Dòng không parse được nằm riêng trong `invalid_records.csv`.

**Ưu điểm:** đường sau lọc mượt không thể cứu nhóm bất ổn; không công bố SD sau lọc như độ lặp phần cứng.

**Đánh đổi:** nhiều điều kiện chặn và tỷ lệ clean có thể thấp. Cần báo cả số raw, valid, filtered và quyết định nhóm; không chỉ trích một con số RMSE hoặc một hình đẹp.

<a id="compare-8"></a>

## 8. Model nhiệt và đối chứng quang

Bản cũ đã có công thức bù nghịch đảo tuyến tính và mặc định tắt; hệ số chỉ là trial, không có công cụ fit, khoảng áp dụng và kiểm nguồn như hiện tại.

Hiện tại `models.py::characterize` cùng CLI tạo profile `TRIAL` cho simulation hoặc `EMPIRICAL` cho dữ liệu người chạy khai báo thật, lưu SHA-256. Fit nhiệt yêu cầu ít nhất ba nhóm ổn định tại ba nhiệt độ, span ≥0,5 °C, bao quanh T_ref; metadata cùng điều kiện quang/nồng độ và người chạy xác nhận `--same-optical-sample`. Kiểm residual, mẫu số dương và khoảng model. Gate chạy trước bù, không cứu tín hiệu yếu/bão hòa/ngoài dung sai. Dữ liệu real không được dùng profile TRIAL khi tính năng liên quan bật.

Đối chứng sạch là chức năng mới: so median `I_input` với baseline cùng mẫu, nồng độ, cuvette, geometry, drive và trạng thái bù nhiệt. Lệch >2% tạo `OPTICAL_BASELINE_DEVIATION:λ`, nhóm REMEASURE. Chưa bật thì cảnh báo `OPTICAL_BASELINE_NOT_CONFIGURED`. Cần đối chứng vì vết bẩn ổn định từ đầu nhóm không nhất thiết tạo trend/CV cao.

**Ưu điểm:** có nguồn, khoảng áp dụng và điều kiện so sánh; không ngoại suy hoặc chuyển hệ số bước sóng khác tùy tiện.

**Giới hạn:** `EMPIRICAL` là trạng thái fit từ dữ liệu được khai báo real, không xác thực độc lập điều kiện thí nghiệm. CLI characterization kiểm raw/schema/QC nhưng hiện chưa gọi `capture_evidence` như runner; nếu cần bằng chứng serial phải kiểm manifest capture riêng. Profile lưu baseline/hệ số/hash nguồn, không lưu đủ metadata để tự đối chiếu đầy đủ mẫu/geometry/drive của mọi lần áp dụng. Thay đổi model nhiệt sau khi có đối chứng có thể làm lệch không gian so sánh; quy trình đúng là fit nhiệt trước, tạo đối chứng sau.

<a id="compare-9"></a>

## 9. Firmware, logger và nhánh nhiễu tuần hoàn

<a id="compare-9-1"></a>

### 9.1. Thu frame có ACK và bằng chứng

Commit cũ có logger gửi SET/START theo thời gian chờ, không có source firmware đi kèm và không xác minh ACK theo request. Logger hiện tại dùng `REQ seq`/`ACK seq`, HELLO, SET, MODE MEAS, START và STOP; kiểm header, metadata, boot, order; ghi raw, wire bytes, quarantine và capture manifest. `finally` luôn thử STOP; STOP không xác nhận không được gọi là capture hoàn tất an toàn. Hash raw-prefix hỗ trợ kiểm các lần append; không phải chữ ký xác thực chống sửa cả dữ liệu lẫn manifest.

Source firmware mới gồm điều khiển LED tuần tự, ADS1115/TMP117/TSL2591 bằng Wire, state machine và xử lý lỗi. Frame thường dùng ADC 128 SPS, một conversion/pha, lấy TSL khi LED tắt rồi quét 940→850→1050; thứ tự cột vẫn 850/940/1050. Boot/order không reset ở START/STOP. Timestamp ISO firmware là placeholder từ boot; không có RTC thật.

**Đánh đổi:** phải dùng firmware và host đúng giao thức, đúng board/pinout. Target `esp32-s3-devkitc-1` chỉ là cấu hình build; không tự chứng minh phù hợp Yolo UNO. 50 mA trong JSON là danh định driver, firmware không đo hay điều khiển dòng kín.

<a id="compare-9-2"></a>

### 9.2. Burst riêng cho 50/100/150 Hz

Bản cũ không có đường thu/đánh giá riêng đủ tốc độ cho các hài này. Bản hiện tại không diễn giải frame 500 ms (~2 Hz/kênh) là đủ dữ liệu: luôn ghi `MAINS_NOT_IDENTIFIABLE_FROM_FRAME_CSV`.

Firmware burst xuất từng conversion ADC 860 SPS theo cadence yêu cầu 2000–3000 µs, N=128–2000, có timestamp đọc thực, không average/lọc hài. Python fit `DC + linear trend + sin/cos` ở 50,100,150 Hz rồi chỉ trừ phần tuần hoàn; phát hiện xung trên residual, mask một lượt và refit. Kiểm Nyquist theo bước thời gian lớn nhất, ít nhất 10 chu kỳ 50 Hz ở mặc định, gap/jitter ≤20%, clock, hạng mô hình, clipping và cấu hình.

`LIGHT_NOISE` cảnh báo periodic RMS/max(|mean sau lọc|,1 mV)>2%, riêng cờ này không yêu cầu REMEASURE. Residual RMS>max(2%×|mean sau lọc|, noise_floor nhỏ nhất ba kênh) hoặc trend>2% mới chặn kết quả burst. Với default, sàn residual là 0,5 mV; đây là điều kiện cần mô tả riêng cho dark mức thấp. Các cờ này thuộc nhánh burst, không phải cờ frame thông thường.

Burst thiếu TMP117/TSL telemetry nên chỉ cung cấp chẩn đoán ADC. Lệch/trôi tần số nguồn có thể còn residual; thành phần hữu ích trùng tần số mô hình cũng có thể bị trừ. Vì vậy chỉ dùng cho pha gần ổn định, với các điều kiện ở [Map.md, mục 8](Map.md#map-8).

<a id="compare-10"></a>

## 10. Tái tạo, kiểm thử và bằng chứng đầu ra

Bản hiện tại pin bốn dependency trực tiếp: numpy 1.26.4, scipy 1.11.4, matplotlib 3.9.4, pyserial 3.5; kiểm trên Python 3.11.7. Không còn cần pandas/scikit-learn cho pipeline này. Dependency bắc cầu, GitHub Actions và toolchain firmware chưa được khóa toàn bộ bằng lockfile/digest.

Runner không ghi đè output; ghi qua thư mục staging rồi đổi tên khi hoàn tất. Raw không bị sửa; `config_used.json`, input/config/source/contract SHA-256, commit và phiên bản môi trường được lưu trong manifest. Git commit một mình chưa mô tả working tree bẩn, nên hash từng file có ích. Manifest không tự hash chính nó; không phải cơ chế ký chứng cứ. CSV riêng không có capture sidecar vẫn được xử lý, vì vậy nhãn `--data-source real` không tự chứng minh nguồn đo.

`code_identity()` hash các module/CLI Python và các contract JSON/requirements/header/C++/PlatformIO; không bao gồm tài liệu `.md`, test hoặc workflow CI. Hash config/input được ghi riêng. Runner frame kiểm prefix raw và quarantine capture, không kiểm lại wire hash/byte range. Burst processor kiểm raw hash/status/STOP của `.capture.json` nếu có nhưng không kiểm wire hash. Characterization không tự kiểm capture sidecar. Những giới hạn này cần giữ rõ khi nói về khả năng kiểm tra nguồn dữ liệu.

Workspace editor, `.gitignore` và cấu hình `.vscode` tự sinh cũng không nằm trong tập hash của `code_identity()`. Vì vậy manifest thuật toán không phải snapshot đầy đủ của cấu hình cửa sổ editor hay trạng thái IntelliSense trên máy người dùng.

<a id="compare-10-1"></a>

### 10.1. Kết quả so sánh thuật toán trong mô phỏng

Chạy lại với N=60, 20 seed mỗi lượt cho nhóm `stable`:

- Seed 1000–1019: `none=0,496744 mV`, `moving_average=0,292110 mV`, `savgol=0,350438 mV`.
- Seed 5000–5019: `none=0,490127 mV`, `moving_average=0,282631 mV`, `savgol=0,342144 mV`.

MA3 giảm RMSE khoảng 41,2% ở lượt chọn. Hai dải seed độc lập ủng hộ MA3 **trong simulator gần hằng hiện tại**, không chứng minh MA tốt nhất trên mọi tín hiệu. Mô phỏng không có đầy đủ nhiễu màu/drift/động học phần cứng. So sánh này cũng không cô lập riêng độ lợi của Hampel vì cả ba dùng chung detector.

Các số trên được chạy lại ngày 19/10/2026 sau khi source có kiểm Hampel biên. RMSE chỉ lấy nhóm `stable`, trên giao của các điểm được cả ba phương pháp hỗ trợ và gộp các kênh/seed. Với demo toàn bộ 19 scenario, seed 42/N30: 570 frame, 216 REJECT/354 KEEP, 7 nhóm ACCEPTED, 184 dòng clean, 386 dòng rejected log, 0 invalid. Tỷ lệ KEEP khác số dòng clean do còn quyết định nhóm và hỗ trợ cửa sổ lọc.

Fixture năm plateau với alpha giả định 0,003/0,004/0,005 1/°C cho kết quả RMSE 940 nm trước MA: `0,706561 → 0,094943 mV` so với mức thật 310 mV. Đây là kiểm mô hình tổng hợp, chưa phải hiệu quả bù trên thiết bị.

Fixture burst seed 42 có xung, cùng 4491 điểm không mask: RMSE điện áp so truth giảm `1,620534 → 0,049682 mV`. Đây là tín hiệu tổng hợp cố định đúng các hài của model, không phải hiệu quả đo trên board thật. Các lệnh tái tạo từng fixture nằm trong [Instruct.md](Instruct.md).

<a id="compare-10-2"></a>

### 10.2. Bằng chứng kiểm thử local

Kiểm lại ngày **19/10/2026** trên working tree mô tả ở mục 1:

- `pip check`: không có dependency bị hỏng trong môi trường kiểm thử.
- `python -m unittest discover -s tests -v`: **72/72 PASS**, không skip; 37 test pipeline, 28 test mapping/burst, 7 test logger. Hai chương trình C++ native được biên dịch/chạy bằng `g++` bên trong số test này.
- Các CLI mô phỏng→lọc có plot, so sánh 20+20 seed, fit/bù nhiệt, đối chứng sạch và burst có xung: chạy thành công, kiểm hash output khớp manifest.
- Build firmware ESP32-S3 từ bản sao source hiện tại trong thư mục tạm, không dùng `.pio` build cũ: **SUCCESS** trên platform 7.0.1, PlatformIO Core 6.2.0; RAM 36080 bytes, flash 566625 bytes. Dùng platform/toolchain đã có trong máy; chưa nạp board. Có cảnh báo `ARDUINO_USB_MODE` định nghĩa lại. CI pin Core 6.1.18; đợt rà soát này chưa cài/chạy riêng Core đó. Kích thước binary là quan sát của môi trường này, không phải hằng số API hoặc chứng cứ tái tạo bit-for-bit.
- Rà soát bổ sung workspace: JSON khai báo đúng hai folder đang tồn tại và terminal cwd tham chiếu `Project_CE`. Cấu hình C/C++ tự sinh trỏ tới compiler Xtensa ESP32-S3 và các include path hiện có trên máy; source/contract hash vẫn khớp lượt demo đã kiểm. Chạy lại unittest vẫn 72/72 PASS; `platformio project config -d firmware --lint` từ gốc repository và lệnh không có `-d firmware` từ thư mục firmware đều trả 0, báo INI không có lỗi lint. Lint không thay build. Kiểm tĩnh này không xác nhận editor đang chọn đúng cấu hình hoặc cảnh báo đã hết trong UI. Quy trình mở workspace/rebuild index nằm tại [Instruct, mục 2.1](Instruct.md#instruct-2-1) và [8.1](Instruct.md#instruct-8-1).


CI trong `.github/workflows/tests.yml` định nghĩa test, smoke flows và build firmware. Kết quả local không phải bằng chứng rằng workflow đã chạy thành công trên GitHub.

<a id="compare-11"></a>

## 11. Giới hạn và thay đổi khi bàn giao

Ngưỡng/model và phần cứng chưa được xác nhận thực nghiệm; build/native test không thay phép đo pinout, timing, USB, STOP hoặc chất lượng cảm biến. Lọc còn theo lô; Theil–Sen theo cặp và giữ toàn bộ frame có thể tốn bộ nhớ/thời gian với nhóm rất dài. Những giới hạn kỹ thuật cụ thể, gồm tuổi TSL, metadata/config, provenance của characterization và giả định cùng mẫu, được tập trung trong [Map.md, mục 9](Map.md#map-9). Policy registry hiện đã phản ánh bù nhiệt có điều kiện; không còn mô tả cấm mọi bù nhiệt.

Không còn đầu ra I0/A/LOD/LOQ/ML là thay đổi phạm vi, nên người dùng phụ thuộc pipeline cũ cần lớp phân tích mới. Dependency bắc cầu/toolchain chưa được khóa toàn bộ; chưa thể bảo đảm tái tạo bit-for-bit trên mọi máy.

Cây dự án hiện giữ source, config/schema, test/CI và **năm tài liệu**: Compare, Instruct, Map, Struct, [Anh_xa_proposal.md](Anh_xa_proposal.md). Các file dữ liệu/kết quả và cache/build không phải đầu vào bắt buộc được quản lý bởi Git; chúng vẫn có thể tồn tại cục bộ. Tài liệu ánh xạ Proposal được giữ cùng giới hạn xác minh: repository không có bản đề cương gốc, nên không thể khẳng định các số mục/trích dẫn đã được đối chiếu trực tiếp với Proposal. Hướng dẫn firmware nằm trong Instruct; cây thư mục nằm trong Struct.
