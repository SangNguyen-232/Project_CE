# Phân tích source NIR: thay đổi từ v1 đến v2, ưu điểm, nhược điểm và hướng dẫn sử dụng

**Ngày rà soát:** 17/10/2026. **Phạm vi:** source Python, cấu hình, schema, thuật toán, logger, simulator, kiểm thử, tương thích và tổ chức repository. Đây là tài liệu phân tích source và đặc tả kỹ thuật; [README.md](README.md) là tài liệu hướng dẫn clone/chạy/kiểm thử riêng. Bản đề xuất, thiết kế, firmware contract và SAP rời trước đây đã được hợp nhất vào đây. Repository hiện chỉ giữ source/config/schema/test và hai Markdown, không phân phối dữ liệu hoặc kết quả chạy. Các yêu cầu/giải thích còn giá trị đã được chuyển vào đây; các phương án lịch sử chưa triển khai không được mô tả thành chức năng hiện có.

**Trạng thái khoa học:** phần mềm v2 đã triển khai và kiểm thử bằng phần mềm/mô phỏng. Cấu hình vẫn PROVISIONAL, hardware UNVERIFIED, noise profile PENDING_REAL_E0_E4. Chưa có firmware MCU hoặc dữ liệu pilot thực trong repository; chưa xác nhận khả năng ước lượng glucose hoặc đo trên người.

Để đọc lần đầu: xem mục 1–2 và bảng so sánh mục 21. Để chạy sau clone: xem [README](README.md); mục 22 giải thích migration và mục 27 giải thích output/config. Để triển khai firmware: xem mục 28. Để hiểu tiêu chí kiểm chứng còn chờ phê duyệt: xem mục 29–30.

- [Cách cài đặt/chạy](#setup)
- [Hợp đồng đầu ra và cấu hình](#outputs)
- [Hợp đồng firmware–logger](#firmware-contract)
- [SAP-A: kế hoạch phân tích](#sap-a)
- [Kế hoạch E0–E4 và nguồn nghiên cứu](#pilot-plan)

## 1. Mốc so sánh, trạng thái Git và phương pháp

### 1.1. Source cũ và source hiện tại

Mốc cũ là commit [`09b0351d8aece8bcabc0575402d59f87d86e3a4f`](https://github.com/SangNguyen-232/Project_CE/tree/09b0351d8aece8bcabc0575402d59f87d86e3a4f), message `first commit`. Đây là commit duy nhất trong lịch sử commit hiện có; local main, origin/main và origin/HEAD đều trỏ tới mốc đó. Chọn vì ba script/config v1 và sáu raw/output v1 đều được theo dõi tại đây. Ref remote là thông tin cục bộ tại lần kiểm tra; không fetch hoặc xác nhận GitHub qua mạng trong đợt này.

Các ref nội bộ refs/codex/turn-diffs là snapshot của ứng dụng, không được dùng làm branch phát hành hoặc mốc v1 mới và không bị sửa/xóa. Source v1 được tra cứu bằng Git, không kèm ZIP hoặc bản sao source cũ.

**Source hiện tại** là cây làm việc v2, chưa có commit v2. Trước lượt hợp nhất này, người dùng đã stage các thay đổi v2 và sáu Markdown. Lượt này giữ nguyên index; chỉnh tài liệu/code/test và xóa năm Markdown khác chỉ tác động working tree. Vì vậy `git diff --cached` và `git diff` phản ánh hai lớp khác nhau. Index vẫn có phiên bản tài liệu cũ đã stage, cần stage lại các đường dẫn được sửa/xóa trước khi commit; chưa được commit trực tiếp index cũ nếu muốn chỉ giữ một Markdown.

### 1.2. Bằng chứng và cách đọc báo cáo

Đã đối chiếu các script/config v1 bằng git show với entry points, chín module nir_pipeline, ba script công cụ, schemas, config/profile và toàn bộ test v2. Mọi kết luận trước/sau dựa trên source thực và kết quả kiểm chứng; không mặc định v2 tốt hơn ở mọi tiêu chí.

Các mục 2–19 trình bày trạng thái cũ/mới, lý do, cách thực hiện, ưu/nhược điểm, tác động tương thích và bằng chứng. Những mặt chưa có phép đo như tốc độ/RAM/thiết bị thật được ghi rõ chưa xác minh. Bằng chứng mô phỏng không chứng minh độ nhạy glucose.

### 1.3. Kiến trúc trước và sau

V1: generator → CSV 24 cột; logger ghi cùng định dạng nhưng chưa kiểm đầy đủ; signal_processing.run_pipeline chứa hầu hết xử lý, cố định đường dẫn và xuất CSV/PNG. Đã có GATE, dark correction và cảnh báo giới hạn mô phỏng.

V2: CLI → schema/config → core/signals → references → runner/provenance; simulator có truth riêng; logger có ACK; scripts migration/noise/benchmark; schemas và tests. Không có database, web service, model AI hoặc firmware MCU mới trong source.

## 2. Thay đổi mục tiêu xử lý

**V1:** sàng lọc frame, loại ngoại lai Tukey, mặc định làm mượt bằng SG, tính độ hấp thụ từng frame và các chỉ số R²/LoB/LOD/LOQ trên mô phỏng.

**V2:** lấy chất lượng phép đo và giá trị đại diện **ở cấp nhóm mẫu** làm trọng tâm:

```text
Raw v2 bất biến
  → xác thực schema / kiểu / clock / metadata
  → Physical GATE và trừ dark
  → Hampel phát hiện spike một lượt
  → common-mode / ratio / global-edge ở shadow mode
  → QC nhóm: đủ điểm, tỷ lệ loại, coverage, trend, nhiệt, độ phân tán
  → P0 = mean của các frame gốc hợp lệ
  → I0 từ water bracket trước–sau phù hợp
  → A của nhóm mẫu; lưu trạng thái và uncertainty có điều kiện
```

P1=MA và P2=SG là nhánh đối chứng, dùng cùng mặt nạ lỗi và cùng vị trí có đủ hỗ trợ. Chúng không tự thay P0 và không biến nhóm REMEASURE thành ACCEPTED.

**Cách thực hiện và thành phần:** process_records(), summarize_group() và compute_absorbance() thực hiện quyết định ở cấp frame/nhóm/phép tính; runner.run() xuất chúng ra các bảng riêng.

**Ưu điểm, nhược điểm và kết luận:** Tách được dữ liệu gốc còn hợp lệ khỏi kết quả được chấp nhận; đổi mục tiêu cũng làm mất các kết quả dự đoán/LOD cũ. Chưa thể kết luận giảm sai số đo thật.

**Ảnh hưởng, tương thích và rủi ro:** Thay đổi ngữ nghĩa clean_dataset và A; các notebook/consumer của cột v1 phải được sửa.

**Kiểm chứng:** test_unstable_group_excluded_from_clean_output, test_absorbance_of_mean_and_zero_not_inferred. Cải thiện truy xuất QC đã được kiểm tra, chưa xác nhận độ chính xác glucose.

## 3. Tách cấu trúc code và bỏ side-effect khi import

V1 có phần lớn logic trong `run_pipeline()` dài, hằng đường dẫn ở đầu file; `os.makedirs` và nạp JSON diễn ra khi import. Thiếu JSON kích hoạt fallback chưa đủ trường, có thể lỗi ở bước sau.

V2 tách rõ trách nhiệm:

- [signal_processing.py](signal_processing.py): CLI, logging, validate-only và orchestration.
- [schema.py](nir_pipeline/schema.py): chuẩn cột, validator và quarantine.
- [config.py](nir_pipeline/config.py): cấu trúc/kiểu/ràng buộc cấu hình.
- [core.py](nir_pipeline/core.py): GATE, detector, QC nhóm và thống kê.
- [signals.py](nir_pipeline/signals.py): cửa sổ liên tục, Hampel, Theil–Sen, tương quan trễ và MA/SG.
- [references.py](nir_pipeline/references.py): water brackets, I0, A, uncertainty.
- [runner.py](nir_pipeline/runner.py): đọc/xử lý/xuất một lần chạy.
- [provenance.py](nir_pipeline/provenance.py): hash, môi trường, CSV/JSON và thời gian UTC.
- [simulation.py](nir_pipeline/simulation.py): dữ liệu mô phỏng và truth riêng.

Import các entry point không tự tạo output, nạp config, ghi file hoặc in thông báo. Unit test có chạy import trong thư mục rỗng để kiểm tra điều này.

**Cách thực hiện và thành phần:** main(argv) gọi runner.run(input_path, config_path, output_dir, data_source, allow_provisional, plots); hàm run trả frames, groups, references, absorbance, manifest.

**Ưu điểm, nhược điểm và kết luận:** Tách module giúp kiểm thử riêng và tránh I/O khi import. Đổi lại tăng số module và hợp đồng cần đồng bộ; cách viết khá cô đọng, chưa có package cài đặt bằng pyproject.toml.

**Ảnh hưởng, tương thích và rủi ro:** run_pipeline()/filter_within_sample() v1 không còn là API tương thích; caller Python cũ phải chuyển sang API/module mới. Đường dẫn CLI vẫn tính theo working directory.

**Kiểm chứng:** test_import_has_no_file_or_print_side_effect và test_run_immutable_and_cannot_overwrite. Không có phép đo tốc độ để khẳng định nhanh hơn.

## 4. Schema từ 24 cột sang 34 cột có version

V1 dùng 24 cột; logger `split(',')`, bỏ dòng thiếu nhưng nhận cả dòng thừa, chưa kiểm tra header file nối tiếp. V2 vẫn giữ đúng thứ tự 24 cột gốc rồi bổ sung 10 trường:

1. `schema_version`: chuỗi `2`.
2. `config_version`: cấu hình được dùng khi thu.
3. `fw_version`: firmware đã công bố qua handshake.
4. `sample_type`: AIR / WATER_BRACKET / STANDARD.
5. `cuvette_id`: vật chứa, tách khỏi mẫu vật lý.
6. `run_order`: thứ tự thu trong session+boot.
7. `pga_mv`: FSR một phía, 2048 hoặc 4096 mV.
8. `dev_ts_ms`: thời gian đơn điệu từ boot.
9. `boot_id`: định danh boot, đổi sau reset.
10. `host_received_at_utc`: thời điểm host nhận, có UTC offset.

Nguồn chuẩn: [columns.json](schemas/columns.json), [raw_v2.schema.json](schemas/raw_v2.schema.json). Header/số cột phải khớp **chính xác**, không nhận v1 như v2 hoặc nhận thêm cột tùy ý. JSON Schema mô tả typed record; validator Python còn kiểm tra lexical CSV, số hữu hạn, timestamp và trạng thái qua nhiều dòng.

Firmware gửi 33 trường; host chỉ append UTC thành 34, không đổi timestamp thiết bị. Giá trị nguyên phải là dạng nguyên không âm trong miền int64; NaN/Inf bị quarantine. Điện áp âm vẫn được giữ đến GATE để ghi đúng lỗi tín hiệu yếu; metadata nguyên âm là invalid record.

**Cách thực hiện và thành phần:** parse_record(), read_csv(), RecordValidator.validate() và hằng V1_COLUMNS/V2_COLUMNS/WIRE_COLUMNS thực thi CSV; schemas/*.json là khai báo đối chiếu.

**Ưu điểm, nhược điểm và kết luận:** Từ chối cột sai, NaN/Inf và kiểu nguyên không đúng lexical trước phân tích. Dữ liệu legacy thiếu metadata không thể dùng trực tiếp; người dùng chịu chi phí chuẩn bị mapping và xử lý quarantine.

**Ảnh hưởng, tương thích và rủi ro:** Breaking change 24 → 34 cột host; wire mới 33 cột và config v2. JSON Schema không được tự động thực thi thay validator Python.

**Kiểm chứng:** SchemaTests, test_declared_schema_matches_code và kiểm tra columns/schema trong lần audit. Đây là cải thiện tính hợp lệ dữ liệu, không chứng minh giá trị vật lý đúng.

## 5. Clock, thứ tự và định danh mẫu

V1 thay timestamp bằng giờ host tới giây, không có boot_id/run_order/dev_ts_ms. Việc sắp theo repetition không đủ chứng minh thời gian lấy mẫu đều hoặc tránh nối dữ liệu sau reset.

V2 kiểm tra run_order và dev_ts_ms tăng nghiêm ngặt theo session+boot. Duplicate order và clock đảo bị quarantine. Boot mới có thể bắt đầu lại; quay về boot_id cũ trong cùng session bị chặn. ORDER_GAP được ghi cảnh báo, không tự làm mới thời gian hoặc nội suy frame.

Sample_id không được đổi session/boot/batch/sample_type/cuvette/PGA/config/fw/gain/integration giữa chừng. Một sample xuất hiện lại sau nhóm khác được tách thành acquisition group mới; không nối cửa sổ qua lần gián đoạn. Host timestamp trùng không bị coi là duplicate nếu clock/order thiết bị vẫn hợp lệ.

**Cách thực hiện và thành phần:** RecordValidator lưu last/seen/closed_boots/active_boot/sample_meta; process_records tạo group_id theo session, boot, sample và run_order đầu loạt.

**Ưu điểm, nhược điểm và kết luận:** Ngăn clock đảo/boot tái dùng và không nén gap. Bộ nhớ seen/records tăng theo dữ liệu; sample_id bị ràng buộc chặt giữa phiên nên kế hoạch đo phải cấp ID nhất quán.

**Ảnh hưởng, tương thích và rủi ro:** Không tự sắp xếp/sửa clock. Mapping thời gian v1 phải có nguồn thật; validator chưa khóa concentration bất biến theo sample_id.

**Kiểm chứng:** test_duplicate_and_reverse_clock, test_reset_requires_new_boot, test_sample_metadata_reuse_rejected, test_gaps_not_compressed. Chưa kiểm thử reset/timing trên MCU thật.

## 6. Điều kiện Physical GATE đã được sửa

V1 đã có kiểm tra tín hiệu yếu/bão hòa, dark drift, cảm biến và môi trường. Tuy nhiên một số trường JSON chưa tác động: dark excess tuyệt đối, gain/integration, tốc độ trôi nhiệt; nhãn AMBIENT_LEAK còn dùng cho drift dark.

V2 thực thi các điều kiện trên dữ liệu gốc và ghi lý do rõ ràng:

- `WEAK_SIGNAL`: I<=0 hoặc I<I_min riêng kênh.
- `SATURATION`: S_on vượt ngưỡng phần mềm; raw đạt/vượt PGA cũng bị loại. Không đánh giá chỉ trên tín hiệu sau trừ nền.
- `DARK_DRIFT`: |dark_post−dark_pre| quá giới hạn.
- `DARK_EXCESS`: dark trung bình vượt baseline kín quá giới hạn.
- `INVALID_OPTICAL`: dark âm.
- `SENSOR_FAULT`, `TEMP_STALE`, `TEMP_OUT_OF_RANGE`: tách lỗi trạng thái, tuổi dữ liệu và miền nhiệt.
- `AMBIENT_EXCESS`: TSL2591 CH0/CH1/lux vượt điều kiện; saturation cả CH0/CH1 được kiểm tra.
- `CONFIG_MISMATCH`: PGA/config_version/gain/integration khác cấu hình.

Một kênh không hợp lệ làm nguyên frame bị REJECT cho phân tích vector ba kênh. Cờ per-channel vẫn được lưu. Không dùng nhãn concentration để đặt giới hạn, chọn filter hoặc tìm nước cất.

Các dấu so sánh được kiểm thử: phần mềm dùng `<` cho I_min, `>` cho saturation/drift/excess/ambient; đúng bằng ngưỡng chưa làm hỏng điều kiện đó. I<=0 và raw>=PGA là điều kiện riêng. Không gọi ngưỡng thử 5/1900/3 mV là thông số đã hiệu chuẩn.

**Cách thực hiện và thành phần:** physical_gate() tạo D/I và frame_reject_reasons/channel_flags từ raw; validate_config() kiểm tra cấu hình trước chạy.

**Ưu điểm, nhược điểm và kết luận:** Tách dark drift/excess và ánh sáng môi trường, kiểm tra metadata PGA/gain/integration rõ hơn. Đổi lại, cả vector bị loại khi một kênh lỗi; ngưỡng giả định có thể gây loại nhầm và cần pilot.

**Ảnh hưởng, tương thích và rủi ro:** Tên cờ v1 thay đổi, consumer phải đọc qc_registry v2; TSL2591 chưa có age riêng trong schema, stale phụ thuộc status firmware.

**Kiểm chứng:** GateTests kiểm tra ngưỡng biên, stale, dark drift/excess và metadata. Các ngưỡng 5/1900/3 mV chưa được xác nhận thực nghiệm.

## 7. Hiệu chỉnh dark

Cả hai bản dùng `D=(D_pre+D_post)/2` và `I=S_on−D`; đây là phần được giữ nguyên về công thức. V2 bổ sung điều kiện dark cao tuyệt đối so với baseline kín và tách nhãn lỗi, đồng thời luôn giữ S_on/pre/post gốc trong frame_qc.

TSL2591 vẫn là giám sát độc lập, không lấy lux/counts trừ trực tiếp điện áp OPT101. Trung bình pre/post giả định nền biến thiên chậm và timing thích hợp; source Python không chứng minh firmware đã lấy dark đúng trước/sau từng LED.

**Cách thực hiện và thành phần:** physical_gate() giữ S_on/dark_pre/dark_post và tạo Dλ_mv/Iλ_mv; công thức trừ nền được giữ nguyên.

**Ưu điểm, nhược điểm và kết luận:** Có thể truy nguyên phép trừ từ raw và phân biệt hai lỗi nền. Trung bình hai dark vẫn giả định nền/timing phù hợp; không tạo ra chức năng lock-in hoặc triệt 50 Hz trong firmware.

**Ảnh hưởng, tương thích và rủi ro:** Tên cột hiệu chỉnh mới khác S*_dark_corr v1; các biểu đồ/công cụ đọc phải đổi tên. mV và counts/lux vẫn tách riêng.

**Kiểm chứng:** test_dark_drift_vs_absolute_excess, test_saturation_is_on_before_dark. Cải tiến chủ yếu là kiểm soát và truy xuất, không đổi nguyên lý đo.

## 8. Tukey mặc định được thay bằng Hampel một lượt

V1 loại ngoại lai theo Tukey k=1.5 trong sample_id với luật đồng thuận ít nhất 2/3 kênh; MAD và Tukey k=3 là đối chiếu. Trường `tukey_k_factor` chưa thực sự điều khiển điều kiện ghi cứng.

V2 không xếp chồng Tukey sau Hampel. Với từng kênh trên một đoạn liên tục, dùng:

```text
median_i = median(window)
scale_i = max(1.4826*MAD(window), noise_floor_channel)
spike_i nếu abs(I_i−median_i) > k_H*scale_i
```

w/k/floor lấy từ JSON; thử mặc định w=5, k=3, floor=0.5 mV. Không lấy 7.5 mV offset làm noise sigma; floor không bị tráo với sqrt(sigma0²+(rho*I)²).

Không padding cửa sổ, không lặp đến khi hết outlier. Frame có spike ở một kênh bị loại cả vector; raw không được thay bằng median trong mean/SD/n_valid. Vì vậy “frame sạch” có nghĩa quan sát gốc còn hợp lệ, không có nghĩa đã được tái tạo bằng nội suy.

**Cách thực hiện và thành phần:** hampel_mask() trong signals.py tạo mask không sửa x; detect_group() OR lỗi kênh để loại nguyên frame.

**Ưu điểm, nhược điểm và kết luận:** Mean/SD chỉ dựa quan sát gốc còn hợp lệ, phát hiện được xung một kênh mà luật 2/3 v1 có thể bỏ qua. Hampel có thể bỏ sót nhiễu kéo dài hoặc hỏng median khi contamination lớn.

**Ảnh hưởng, tương thích và rủi ro:** Bỏ chính sách Tukey mặc định và chuỗi Hampel-thay-median/SG v1. n_valid và số frame giữ không được kỳ vọng bằng v1.

**Kiểm chứng:** test_single_channel_spike_rejects_whole_frame, test_hampel_short_and_full_context. Ưu điểm được xác nhận trên ca tổng hợp, chưa chọn w/k tối ưu bằng dữ liệu thật.

## 9. Xử lý biên và detector ba kênh

V1 Hampel cắt cửa sổ ở biên và có thể sửa giá trị, nhưng nhãn filter_type vẫn chỉ SG. V2 đánh dấu FULL_CONTEXT/INSUFFICIENT_CONTEXT/NOT_EVALUATED theo đúng khả năng kiểm tra. Với N=10,w=5 và không có gap, chỉ 6/10 frame có cửa sổ đối xứng đầy đủ; 4 frame biên không tự bị loại.

MAD toàn nhóm ở biên chỉ tạo GLOBAL_OUTLIER_CANDIDATE. Common-mode dựa trên log các kênh trừ trung vị nội nhóm; ratio dựa log(I850/I940), log(I1050/I940). Chỉ log khi frame đã qua GATE và I>0.

V2 xuất thêm common_mode_z và ratio_mahalanobis, dùng scale robust/floor và covariance tương quan shrinkage tạm. Ngưỡng log và chuẩn hóa đều phải vượt trước khi tạo cờ. Đây là **shadow mode**; các cờ ứng viên không tự thay đổi mask frame hoặc group_decision. Config từ chối policy `reject` cho detector này.

Giới hạn được giữ rõ: hệ số nhân chung ổn định từ đầu nhóm có thể không phát hiện; tỷ số không thấy hệ số nhân chung tuyệt đối. Xung kéo dài hoặc tỷ lệ nhiễu lớn có thể làm median/MAD mất hiệu quả. Chưa có phép phân biệt chắc rung tay/bọt khí theo nguyên nhân.

**Cách thực hiện và thành phần:** detect_group() ghi context, common_mode_log/z, ratio_delta_log/mahalanobis; policy warn được validate_config() bắt buộc.

**Ưu điểm, nhược điểm và kết luận:** Không coi biên thiếu context là lỗi chắc chắn và không tự loại theo detector chưa validation. Đổi lại, frame cảnh báo có thể vẫn KEEP; detector nội nhóm không thấy sai lệch nhân chung ổn định toàn nhóm.

**Ảnh hưởng, tương thích và rủi ro:** Các cờ candidate là thông tin chẩn đoán, không tương đương REJECT. Covariance robust shrinkage hiện là thiết kế tạm.

**Kiểm chứng:** test_edge_candidate_does_not_reject, test_shadow_candidates_do_not_alter_mask, test_ratio_candidate. Chưa chứng minh phân biệt được nguyên nhân rung tay/bọt khí.

## 10. QC nhóm từ cảnh báo console sang quyết định lưu được

V1 TREND chỉ in; chưa có quyết định REMEASURE cấp nhóm. CV chủ yếu dùng để in/báo cáo; summary cuối chỉ xuất S940_CV sau lọc.

V2 lưu n_raw, n_valid, reject_fraction, detection_coverage, các thống kê ba kênh, TREND, TEMP_TREND và group_decision. Theil–Sen dùng clock ms đổi sang giây; dT/dt có đơn vị °C/s, không dùng °C/frame. So sánh median đầu/cuối bổ sung kiểm tra chuyển mức kéo dài.

Nhóm bị REMEASURE nếu quá ít frame, tỷ lệ loại quá cao, coverage thấp, có invalid record gắn được về nhóm, CV cao, trend hoặc nhiệt trôi. Các ngưỡng là tham số tạm. Đúng bằng min_valid/r_max được xử lý theo dấu đã công bố.

Frame KEEP thuộc nhóm REMEASURE vẫn còn trong frame_qc, không vào clean_dataset. Không trừ trend, không SG/MA để đổi nhóm không ổn định thành nhóm tốt.

**Cách thực hiện và thành phần:** summarize_group() dùng valid mask, detection coverage, CV, robust_slope()/median đầu-cuối và dT/dt theo giây để tạo group_qc_flags.

**Ưu điểm, nhược điểm và kết luận:** Quyết định đo lại được lưu và áp dụng vào clean. Nhóm ít điểm hoặc nhiều gap có thể mất kết quả; không có cơ chế tự khôi phục nhóm. SD được xuất nhưng chưa có ngưỡng SD độc lập.

**Ảnh hưởng, tương thích và rủi ro:** Frame KEEP không đồng nghĩa ACCEPTED; pipeline tiêu thụ phải xem cả group_decision. Các tỷ lệ/count phải hiểu đúng n_raw có invalid identity hint khi gán được.

**Kiểm chứng:** test_sustained_motion_requires_remeasurement, test_temperature_trend_group_flag, test_equal_group_thresholds_and_short_groups, test_invalid_record_count_affects_group. Cải thiện hành vi QC; chưa ước lượng FPR thực nghiệm.

## 11. P0 thay SG làm đầu ra chính

V1 dùng Hampel rồi SG cho mỗi sample_id; so sánh MA/median trên S940, nhưng các nhánh không hoàn toàn cùng tiền xử lý. Chọn SG cố định, không chọn theo kết quả benchmark thật. Sau lọc, giá trị theo frame được dùng cho A.

V2 P0 là **mean frame gốc hợp lệ** của nhóm đạt QC. Xuất thêm SD(ddof=1), median, MAD, CV, lag-1 và số điểm; không tính SD từ chuỗi đã làm mượt để chứng minh độ lặp tốt.

SD/sqrt(n) chỉ là uncertainty có điều kiện, không sai số tổng thể. Code chỉ xuất khi đủ điểm/cadence và kiểm tra lag-1 phù hợp; cờ ghi rõ giới hạn. Kiểm tra lag-1 không chứng minh độc lập hoàn toàn; refill, cuvette, pha mẫu và session chưa được định lượng.

P1/P2 chỉ xuất trên đoạn KEEP liên tục, cadence phù hợp, đủ cửa sổ. P0 đối chứng, MA và SG dùng cùng vị trí nội bộ; điểm thiếu hỗ trợ không xuất comparator. Nhánh P0 đầy đủ vẫn dùng toàn bộ frame hợp lệ riêng, nên không nhầm P0 của benchmark cùng support với mean full nhóm.

**Cách thực hiện và thành phần:** summarize_group() tính mean/SD/median/MAD/CV trên raw valid; compare_segments() xuất MA/SG và P0 tại cùng interior support.

**Ưu điểm, nhược điểm và kết luận:** Tránh lấy SD của chuỗi đã làm mượt làm độ lặp. Mean vẫn nhạy với lỗi không được mask phát hiện; bỏ biên/gap khi so sánh làm giảm số điểm eligible.

**Ảnh hưởng, tương thích và rủi ro:** Không còn S*_filtered làm đầu ra chính. P0 full-group mean khác P0 trung bình tại support đối chứng; không trộn hai estimand.

**Kiểm chứng:** test_comparator_shared_support_and_no_unsupported_points, test_single_channel_spike_rejects_whole_frame. Chưa có bằng chứng P0 tốt hơn MA/SG trên mọi miền noise hoặc thiết bị thật.

## 12. I0 từ toàn tập chuyển sang water bracket theo thời gian

V1 chọn nước cất bằng concentration=0, in I0 hai tên phiên cố định nhưng tính A bằng trung bình nước cất sạch toàn tập.

V2 chỉ chọn sample_type=WATER_BRACKET. STANDARD có concentration=0 không tự biến thành mẫu trắng; AIR không được dùng làm I0. Chọn nước cất gần nhất trước/sau, cùng session/boot/PGA/config/fw/gain/integration và không chồng thời gian nhóm.

Hai bracket phải ACCEPTED, khoảng cách và mức trôi trong giới hạn, interpolation_enabled. Bracket gần nhất bị lỗi không bị bỏ qua để âm thầm chọn bracket xa hơn. Không có fallback I0_global hoặc dùng tên phiên hard-coded.

I0 lấy từ mean raw hợp lệ của các bracket, nội suy tuyến tính theo thời gian nhóm. Cách này vẫn là lựa chọn thử nghiệm; chưa có đo trôi thật xác nhận mô hình nội suy. Khi tắt interpolation hoặc thiếu tham chiếu, A để trống và ghi cờ.

**Cách thực hiện và thành phần:** compute_absorbance() dùng MATCH_KEYS và thời gian start/end; chọn left/right gần nhất, kiểm QC, max_gap, max_drift và interpolation_enabled.

**Ưu điểm, nhược điểm và kết luận:** Không suy nước cất từ concentration và không dùng I0 toàn tập. Yêu cầu hai bracket làm tăng công đo/mất A khi thiếu trắng; nội suy tuyến tính chưa được xác nhận đúng trôi thực.

**Ảnh hưởng, tương thích và rủi ro:** Config hiện bật nội suy thử; đề xuất gốc từng để lựa chọn này chờ quyết định. Không có fallback một phía/global. batch_id/cuvette_id không nằm trong MATCH_KEYS, cần xác nhận quy trình có cho phép dùng chung trắng như vậy hay không.

**Kiểm chứng:** test_missing_or_bad_nearest_bracket, test_bracket_drift_and_disabled_interpolation, test_absorbance_of_mean_and_zero_not_inferred. Đã xác nhận lựa chọn theo code, chưa xác nhận chất lượng tham chiếu thật.

## 13. Công thức A và uncertainty

V1 tính A từng frame và clip tỷ số vào [1e−4,10], nên giá trị không phù hợp vẫn có thể tạo kết quả số. V2 tính ở cấp nhóm:

`Aλ = −log10(mean(Iλ_valid)/I0λ)`.

I hoặc I0 không dương → A_INVALID/REFERENCE_UNSTABLE; không clip im lặng. A âm do I>I0 vẫn được giữ nếu tỷ số hợp lệ. Mẫu/group không đạt QC không có A được chấp nhận.

V2 truyền uncertainty có điều kiện từ u_repeat, hai bracket và phần mô hình nội suy vào u(A), cùng đơn vị đúng. Nếu thiếu thành phần thì để trống thay vì gán 0. Kết quả chưa bao gồm covariance do chung mẫu trắng, refill/pha mẫu hoặc sai số giữa phiên; trường uncertainty_scope công bố rõ điều đó.

**Cách thực hiện và thành phần:** compute_absorbance() truyền u_repeat và u_I0 có điều kiện; thiếu thành phần thì để null, A_INVALID xóa các A không hợp lệ.

**Ưu điểm, nhược điểm và kết luận:** Bỏ clipping im lặng, giữ A âm hợp lệ và công bố phạm vi uncertainty. Giả định covariance/refill/session còn thiếu nên không thể xem u(A) là uncertainty tổng.

**Ảnh hưởng, tương thích và rủi ro:** A chuyển cấp frame → nhóm và tên cột Aλ_au/u_Aλ_conditional_au. Consumer v1 phải thay schema và cách tổng hợp.

**Kiểm chứng:** test_negative_absorbance_preserved, test_invalid_intensity_and_i0_not_clipped, test_conditional_uncertainty. Đúng hành vi toán học trong test, chưa phải chuẩn hóa đo lường đầy đủ.

## 14. Bù nhiệt, R², LOD/LOQ và AI

V1 có bù nhiệt tùy chọn bằng alpha giả định, in biến thiên phương sai; có R², LoB/LOD/LOQ và một kiểm tra GroupKFold sau tiền xử lý.

V2 kiểm soát nhiệt bằng GATE và QC nhóm; config không cho bật bù nhiệt vì chưa có mô hình alpha thực nghiệm được triển khai/kiểm chứng. Không dùng giảm phương sai toàn tập làm bằng chứng bù đúng.

P0 mới không tự xuất LOD/LOQ glucose hoặc tuyên bố bao phủ dải sinh lý từ mô phỏng. Không giữ GroupKFold như bằng chứng đã giải quyết leakage; chưa có mô hình AI. Concentration chỉ được mang theo cho EDA/tham chiếu sau QC, không tham gia chọn mẫu trắng, ngưỡng hoặc filter.

**Cách thực hiện và thành phần:** validate_config() chặn compensation_enabled=true; core/runner hiện không gọi hồi quy nồng độ, LoB/LOD/LOQ, NDI hoặc GroupKFold.

**Ưu điểm, nhược điểm và kết luận:** Giảm nguy cơ diễn giải alpha/R² mô phỏng thành kết quả thật. Đổi lại có chủ đích giảm chức năng: feature engineering ratio/NDI và các chỉ số cũ không còn được xuất.

**Ảnh hưởng, tương thích và rủi ro:** Model/notebook từng dùng các cột ratio_850_940, ratio_940_1050, ratio_850_1050, NDI_850_940 hoặc A theo frame phải được sửa; shadow ratio mới có mục đích khác.

**Kiểm chứng:** test_no_label_influence và ConfigTests xác nhận hành vi QC/config; audit source xác nhận không còn các bước hồi quy/AI. Không đánh giá hiệu suất mô hình vì chưa có model.

## 15. Cấu hình JSON và trạng thái hiệu chuẩn

V1 có nhiều trường không nối vào code và fallback thiếu trường. V2 có cấu trúc mới: schema/config/QC version, hardware, channels, temperature, ambient, hampel, shadow, group_qc, reference, comparators, calibration.

- Validator kiểm tra đúng key/kiểu, số hữu hạn, miền ngưỡng, cửa sổ lẻ, bậc SG, tỷ lệ nhóm, PGA/rate và chính sách shadow.
- Thiếu/sai config làm dừng rõ ràng, không fallback âm thầm.
- PGA thử chuyển từ JSON cũ 4096 sang 2048 mV để đồng bộ phương án đề cương; hardware verified vẫn false.
- Trường floor, dark baseline/excess/drift, group limits, MA/SG window thực sự điều khiển đúng phần tương ứng. Sigma0/rho phục vụ simulator/noise characterization, không tự bị coi là floor Hampel.
- profile `noise_profile.json` ghi PENDING_REAL_E0_E4, nguồn giả định, các uncertainty chưa có để null.
- Real pilot cần cờ allow-provisional; status CALIBRATED đòi verified hardware/profile EMPIRICAL đúng version. Điều này là kiểm tra điều kiện metadata, chưa chứng nhận độc lập tính xác thực của profile hoặc việc đạt SAP.

**Cách thực hiện và thành phần:** DEFAULT_CONFIG mô tả shape; _same_shape()/validate_config()/load_config() kiểm key/type/range; runner kiểm điều kiện CALIBRATED/profile.

**Ưu điểm, nhược điểm và kết luận:** Không fallback âm thầm khi config thiếu/sai; tham số Hampel/GATE/QC được nối vào code. Đổi lại cấu hình v1 không dùng được và thay JSON vẫn có thể khai sai hardware/profile; kiểm tra metadata không xác thực thí nghiệm.

**Ảnh hưởng, tương thích và rủi ro:** Không tự dịch JSON v1 sang v2. noise_profile EMPIRICAL_CANDIDATE từ characterize chưa đạt EMPIRICAL mà runner yêu cầu; cần review thực nghiệm và quy trình cấp phiên bản.

**Kiểm chứng:** test_valid_and_fail_closed, test_real_run_cannot_claim_calibrated_from_metadata_only. Có guard phần mềm, chưa có schema kiểm đầy đủ mọi trường của profile EMPIRICAL.

## 16. Logger được thay đổi cả giao thức và cách lưu

V1 tự chọn cổng đầu tiên nếu thiếu --port, gửi SET/START không có ACK, sửa timestamp thành giờ host, ghi trước khi thử convert để hiển thị, chấp nhận >=24 trường và không tự kết thúc theo số lần lặp.

V2 yêu cầu cổng và metadata kế hoạch. `RequestClient` gửi REQ có sequence, chờ ACK tương ứng, xác minh HELLO protocol=2/fw_version, chặn ACK lỗi hoặc timeout. SET session/batch/sample/type/cuvette/concentration/PGA/config/reps/interval và MODE/START phải được ACK.

Sau ACK START, firmware gửi header wire chính xác. Logger xác minh identity frame khớp kế hoạch, kiểu/clock/order rồi mới ghi. Trường thiết bị giữ nguyên về văn bản; chỉ append UTC host. Raw bytes tất cả thông điệp nhận lưu `.wire.bin`, lỗi ghi sidecar invalid_records, mỗi lần capture có manifest riêng.

Mặc định dừng khi đủ N frame hợp lệ đã ghi; continuous là tùy chọn. Có timeout thiếu frame hợp lệ; Ctrl+C hoặc lỗi trong phiên đều cố gửi STOP và ghi trạng thái ACK. Chưa có firmware thật để bảo đảm LED tắt; lỗi kiểm tra file nối tiếp trước bắt đầu phiên không gửi START.

Đây là thay đổi không tương thích giao thức v1; không thể chỉ chạy logger mới với firmware cũ rồi coi là đã tích hợp. Xem [hợp đồng firmware tại mục 28](#firmware-contract).

**Cách thực hiện và thành phần:** RequestClient.send()/readline(), capture() và main() thay thế run_logger()/parse_and_display_frame(); chỉ frame parse/identity/clock hợp lệ mới ghi.

**Ưu điểm, nhược điểm và kết luận:** Có ACK/timeout/header và bảo toàn timestamp thiết bị, STOP có trạng thái xác nhận. Đổi lại firmware v1 không dùng được; lỗi timeout vẫn có thể khiến STOP chưa được ACK, không chứng minh LED tắt.

**Ảnh hưởng, tương thích và rủi ro:** CLI bỏ --mode/--start và alias ngắn cũ; START tự gửi sau cấu hình. session/batch/sample/type/cuvette/cổng/nồng độ bắt buộc. capture chưa đối chiếu concentration trong frame với --conc và chưa giới hạn độ dài frame/log; cần sửa riêng.

**Kiểm chứng:** Bốn LoggerTests kiểm ACK/STOP, NaN/duplicate, timestamp và header file nối tiếp. ACK timeout, serial disconnect, malformed ACK/header và reset thật chưa được bộ test hiện tại bao phủ đầy đủ.

## 17. Mô phỏng và ground truth

V1 sinh 90 dòng, bốn mức nồng độ và Beer–Lambert với hệ số giả định; 10 frame lỗi chèn tay. R² cao phản ánh mô hình sinh đã biết, không đo được độ nhạy thực.

V2 tách `simulate()` khỏi CLI, seed tái lập, N điều chỉnh được; mặc định 14 nhóm ×30=420 frame. Có water trước/sau và 12 kịch bản: stable, spike một/ba kênh, common-mode, ratio change, chuyển mức do motion, LED drift, ambient tăng ổn định, dark drift, weak, saturation, temp trend.

Thêm noise cộng/phụ thuộc cường độ, tương quan ba kênh, refill offset và ADC quantization theo pga/32768. Dark danh định được đồng bộ 7.5 mV cho mô phỏng, vẫn không coi là offset thực đã đo. Các giá trị raw có thể lượng tử hóa/clipping ADC trong simulator; khác với việc clip A khi tính toán, vốn đã bị bỏ.

Truth về mức I, lỗi, kênh ảnh hưởng và nhóm không ổn định nằm ở sidecar, không đưa vào raw cho detector sử dụng. Mức I tạo độc lập với concentration; không tạo thêm một đường glucose “đẹp” để chấm thuật toán. Những giả định noise vẫn cần thay bằng E0–E4 thật.

CLI từ chối ghi đè raw và sidecar đã có; output v1 không bị trình sinh v2 thay thế.

**Cách thực hiện và thành phần:** simulate() dùng numpy.default_rng và truth sidecar; CLI main() kiểm raw/sidecar tồn tại trước ghi.

**Ưu điểm, nhược điểm và kết luận:** Truth không đưa vào detector; không dùng glucose law giả định để tự chứng minh hệ thống. Noise vẫn là Gaussian/correlation/refill và lỗi có kịch bản, chưa mô hình đủ hấp thụ nước theo nhiệt độ hoặc nhiễu thực không Gaussian.

**Ảnh hưởng, tương thích và rủi ro:** Demo v2 không tái lập bộ 90 raw v1; mặc định N=30, 14 nhóm. So kết quả v1/v2 trên hai bộ mô phỏng khác nhau không phải A/B đánh giá độ chính xác.

**Kiểm chứng:** test_simulation_reproducible_and_truth_separate và lần sinh lại seed 42 trong audit. Đã kiểm tái lập bytes raw/truth trước khi dọn; dataset không còn được kèm source, cần sinh lại bằng generator. Không xác nhận tính thực tế của simulator.

## 18. Benchmark, calibration và migration mới

- `scripts/migrate_v1.py`: mapping đủ mười trường mới theo source_line; validator v2 kiểm tra trước ghi, manifest ghi hash source/mapping/output. Thiếu sample_type/clock/PGA/boot không được tự đoán.
- `scripts/calibrate_noise.py`: thống kê dark/nhóm AIR/WATER_BRACKET, candidate noise model bằng NNLS nếu đủ mức tách biệt; xuất residual và điều kiện. Không tự khóa ngưỡng hay ước lượng đầy đủ refill/session uncertainty.
- `scripts/benchmark_filters.py`: calibration/validation/heldout seed tách biệt, N=10/20/30 và hai điều kiện noise/correlation. Cùng dữ liệu/mask/support cho P0/P1/P2; báo cả trường hợp không đủ hỗ trợ.

Validation tạo simulation_lock có hash config/code/phần SAP trong tài liệu này; heldout từ chối code/config/SAP đã đổi. Báo cáo có frame FPR/recall/precision, chỉ tiêu kênh, bias/RMSE I và A mô phỏng, remeasurement và CI có chú thích. Không tự tune trên heldout; không báo PASS khi SAP vẫn chưa có ngưỡng số được duyệt.

Mô phỏng hiện chưa bao phủ tự động mọi khả năng vật lý/không Gaussian; fault drop/duplicate/reset và NaN/Inf còn được kiểm tra bằng unit tests riêng. Không gọi bộ case hiện tại là bao phủ đầy đủ tất cả lỗi thực nghiệm.

**Cách thực hiện và thành phần:** migrate() validate mapping/source_line; characterize() tạo candidate NNLS; run_benchmark() tạo paired reports và lock trước heldout.

**Ưu điểm, nhược điểm và kết luận:** Thêm công cụ migration và đánh giá có provenance. Migration chuyển các trường số v1 qua kiểu Python rồi str nên bảo toàn giá trị, không bảo toàn lexical bytes v1. characterize chưa tách mọi loạt sample tái xuất hiện như core và chưa áp dụng đủ gate; chỉ nên coi là ứng viên cần review.

**Ảnh hưởng, tương thích và rủi ro:** Benchmark hiện không chặn trials làm giao seed và chỉ tiêu P0_A_rmse_au tính từ bias đã gộp kênh có thể triệt tiêu dấu; không diễn giải nó là RMSE của từng kênh. Những hạn chế này được ghi nhận, không sửa code trong lần dọn repo.

**Kiểm chứng:** ToolTests và validation/heldout ba seed được thực chạy. Công cụ cải thiện quy trình phần mềm, chưa đáp ứng final validation thực.

## 19. Thay đổi đầu ra và tính tái lập

V1 ghi đè ba CSV và hai PNG tại output cố định; input/raw/config/source không được băm trong manifest. Nhãn mô phỏng được ghi cứng ngay cả khi thay dữ liệu vào.

V2 yêu cầu thư mục mới/rỗng và đường dẫn CLI. Có invalid_records, frame_qc, sample_summary, reference_summary, absorbance_summary, comparator_points, clean_dataset, rejected_log, config_used và manifest; ảnh pipeline_qc tùy chọn. Nhãn nguồn simulation/real và parameter status theo CLI/config, không suy từ tên file.

Manifest ghi input/config/noise profile/code/output SHA-256, package versions, git commit khi có, metadata hardware khai báo và counts. Source hash cần thiết vì commit có thể chưa chứa các thay đổi làm việc. Raw đầu vào được kiểm tra hash không đổi sau xử lý.

`clean_dataset` không chứa AIR hoặc frame KEEP trong nhóm REMEASURE. Frame optical đạt QC có thể chưa tính được A nếu thiếu bracket; phải xem absorbance_summary thay vì suy clean nghĩa là mọi phép tính đã hợp lệ.

**Cách thực hiện và thành phần:** runner.run()/write_csv()/write_json()/code_identity() tạo bảng/manifest và chặn output không rỗng; logger có wire/invalid/capture manifest riêng.

**Ưu điểm, nhược điểm và kết luận:** Hash và môi trường giúp truy lại lần chạy; không ghi đè output cũ. Đổi lại dung lượng output/log và RAM tăng theo số frame; hash không ký số và không thay thế kiểm soát truy cập hay chứng nhận dữ liệu.

**Ảnh hưởng, tương thích và rủi ro:** Không có database, migration SQL, HTTP API, Docker, web app, build firmware hoặc CI/CD trong cây source. Mọi dataset/output sinh khi chạy được ignore và không publish; sau clone phải sinh raw bằng generator trước khi xử lý.

**Kiểm chứng:** test_run_immutable_and_cannot_overwrite, test_all_invalid_preserves_quarantine_and_failure_manifest và kiểm hash input/output trong audit. Không có benchmark CPU/RAM hoặc đánh giá an ninh chuyên biệt để khẳng định cải thiện các mặt đó.

## 20. Kiểm thử, xác minh và giới hạn bằng chứng

### 20.1. Kết quả trước hợp nhất tài liệu

Lần rà soát trước dùng Python 3.11.7, NumPy 1.26.4, SciPy 1.11.4, Matplotlib 3.9.4, pyserial 3.5. 48/48 test v2 đã chạy đạt, cả khi chặn import pandas/sklearn trong tiến trình test. Chặn import không thay thế clean-install; CLI con vẫn dùng môi trường QA đã có thư viện.

Đã compile 18 file Python, parse sáu JSON, đối chiếu columns với code và xác nhận 420 typed record demo hợp JSON Schema Draft 2020-12. Seed42/N30 tái tạo raw/truth v2 đúng byte. Demo có 420 valid/0 invalid, 293 KEEP/127 REJECT, 14 nhóm gồm 7 ACCEPTED/7 REMEASURE, 203 frame clean và 5 nhóm STANDARD có A. Các con số mô tả đúng fixture/cấu hình, không phải kết luận thực nghiệm hoặc A/B cùng dữ liệu với v1.

Baseline v1 từng được thực thi từ Git blobs trong TemporaryDirectory, không giữ source cũ sau chạy: 90 raw →80 clean/10 reject, summary 8 dòng. Ba CSV khớp text/header và số với relative tolerance1e-9, absolute tolerance1e-10. Generator tạo cùng giá trị CSV nhưng bytes khác CRLF/LF, khớp sau chuẩn hóa xuống dòng. Hai PNG được tạo, chưa so pixel với ảnh Git. Chạy v1 cần pandas/scikit-learn có sẵn trong QA; v2 không yêu cầu chúng.

Các kết quả trên là ghi nhận lịch sử của lần rà soát trước. Thư mục output/repository_audit_20261017T150726Z/ đã được xóa theo yêu cầu chỉ giữ source; không có log đó trên bản clone và không dùng số liệu lịch sử thay cho kiểm thử source mới.

### 20.2. Lần hợp nhất trước: đưa SAP vào tài liệu phân tích

scripts/benchmark_filters.py trước đây đọc toàn file docs/SAP-A.md để khóa kế hoạch. Sau khi chuyển SAP vào mục 29, hàm sap_sha256() băm nội dung giữa hai marker SAP-A:BEGIN/SAP-A:END; bỏ khoảng trắng hai đầu, đọc UTF-8 với chuẩn hóa newline của Path.read_text. Phần ngoài SAP có thể chỉnh mà không đổi hash SAP, nhưng sửa source/config vẫn thay lock theo code_identity. Thiếu, lặp, đảo marker hoặc SAP rỗng đều bị từ chối; không bỏ qua kiểm SAP khi tài liệu thiếu.

run_benchmark tính sap_digest trước chạy mọi split, dùng cùng digest để tạo validation lock và kiểm heldout. Thông báo lỗi mới nêu code/config/SAP. serial_logger chỉ đổi docstring sang mục firmware trong file này; không đổi giao thức hoặc hành vi capture. tests/test_tools.py cập nhật nguồn hash và thêm ba test: hash độc lập prose nhưng đổi khi SAP đổi; từ chối vùng SAP sai; từ chối heldout khi SAP không khớp.

**Ưu điểm:** SAP nằm trong tài liệu phân tích nhưng vẫn được khóa riêng, không còn đường dẫn runtime tới Markdown đã xóa. **Đánh đổi:** tài liệu dài hơn, cần dùng mục lục/neo để tra cứu; benchmark phụ thuộc file này và marker phải duy nhất; lock dùng SAP file rời/source cũ không còn hợp lệ. Tạo validation/heldout mới, không sửa báo cáo hoặc lock cũ cho khớp.

### 20.3. Kết quả sau hợp nhất

Đã thực chạy trên source cuối:

- **51/51 test đạt**: 48 test hiện có và ba test SAP mới; không cộng các subtest thành test riêng.
- Compile 18 file Python, parse sáu JSON, load_config hợp lệ; --help của sáu entry point/công cụ trả exit0.
- Demo --plots hoàn tất với 420 valid/0 invalid; 293 KEEP/127 REJECT; 7 ACCEPTED/7 REMEASURE; 203 clean; 5 nhóm STANDARD tính được A. Tất cả CSV demo giống byte với output trước hợp nhất, xác nhận P0/đầu ra số không đổi trong điều kiện này.
- Validation seeds1000–1002 và heldout10000–10002 chạy thành công, mỗi report36 ô, PROVISIONAL_SIMULATION_ONLY. Summary số của cả hai giống kết quả trước hợp nhất; đã kiểm hash code/config/phần SAP của lock mới khớp. Không suy thành đạt nghiệm thu thực nghiệm.
- Heldout dùng lock cũ băm SAP file rời bị từ chối trước tạo thư mục output. Các test xác nhận prose ngoài SAP không đổi hash, sửa SAP đổi hash và marker thiếu/lặp/đảo/rỗng bị chặn.
- So hash trước/sau: chỉ tài liệu này, benchmark_filters.py, tests/test_tools.py và docstring serial_logger.py đổi; năm Markdown khác bị xóa. Core P0, schema/config/profile, simulator, fixtures và các source còn lại giữ nguyên. HEAD và toàn bộ bản ghi index giữ nguyên.
- git diff --check của thay đổi working tree mới không có lỗi. git diff --cached --check của index được stage từ trước có cảnh báo hai dấu cách cuối dòng Markdown cũ và CRLF của hai CSV fixture; index được giữ nguyên nên không tự sửa raw hoặc staging để che cảnh báo. Cần stage lại phần hợp nhất trước commit; không báo cached diff đã sạch.

Các log/manifest/lock của lần hợp nhất ở output/single_document_20261017T155639Z/ đã được xóa trong lần dọn kết quả tiếp theo. Các số đếm phía trên là ghi nhận lần chạy, không hàm ý repo hiện kèm output. Khi clone, thực hiện README để tạo dữ liệu và kết quả mới; không khôi phục/sửa lock cũ để dùng thay validation mới.

Không có package/firmware/frontend/database/Docker build hoặc CI/CD để kiểm tương ứng. Chỉ kiểm compile/CLI/test Python và benchmark mô phỏng; chưa xác minh cài sạch trên OS khác hoặc thiết bị thật.

### 20.4. Kiểm chứng sau dọn sạch kết quả và thêm README

Lần này không đổi Python/config/schema/test; chỉ xóa output/dataset/PDF theo yêu cầu, sửa .gitignore và hai tài liệu. Kiểm thử được tiến hành trong bản sao source sạch bên ngoài repository, bắt đầu không có data/output, dùng venv Python3.11.7 mới không bật system-site-packages. Cài mới bốn dependency pin từ PyPI và các dependency bắc cầu thành công; pip check đạt; không có pandas/scikit-learn. Đây là bằng chứng cài sạch trên môi trường Linux này, chưa phải ma trận OS/Python đầy đủ.

51/51 test chạy đạt trước khi sinh dữ liệu. Sau đó generator seed42/N30, validate, pipeline --plots, seed43, công cụ noise và migration có metadata đầy đủ đều chạy thành công. Raw/truth sinh lại khớp SHA-256 bộ demo đã xóa; P0 cho420 valid, 0 invalid, 293 KEEP, 127 REJECT, 7 ACCEPTED/7 REMEASURE, 203 clean, 5 STANDARD có A. Input bất biến, output hashes khớp manifest. Guard ghi đè raw/output được kiểm tra đúng. Calibration seeds0–2, validation1000–1002, heldout10000–10002 đều có36 ô và PROVISIONAL_SIMULATION_ONLY; đã đối chiếu lock SAP/config/code.

Không clone GitHub trong bước QA vì README giả định toàn bộ source cuối đã được push; dùng bản sao sạch để kiểm tra không phụ thuộc artifact cũ. Không thu Serial thật, không kiểm Windows/macOS hoặc kết luận nghiệm thu glucose. Các log/kết quả QA mới chỉ ở thư mục tạm ngoài dự án; working tree bàn giao vẫn27 file, không data/output/cache/PDF. HEAD và index được giữ nguyên; cần cập nhật staging trước commit để dataset/Markdown cũ đã stage không còn trong cây publish.

## 21. Bảng so sánh trước và sau

| Tiêu chí | Source code cũ | Source code hiện tại | Đánh giá |
|---|---|---|---|
| Chức năng | GATE, Tukey, Hampel+SG, A từng frame, R²/LoB/LOD/LOQ, ratio/NDI, kiểm GroupKFold | Schema/clock chặt, Hampel mask, QC nhóm, P0 mean raw, I0 bracket, A nhóm, shadow, migration/noise/paired benchmark | Kiểm soát phép đo rõ hơn; có giảm chức năng có chủ đích, chưa có dự đoán glucose hoặc LOD thật |
| Kiến trúc | Ba script; pipeline dài, đường dẫn cố định, I/O khi import | CLI và 9 module nir_pipeline, 3 script công cụ, schemas và tests | Phân trách nhiệm/kiểm thử tốt hơn; tăng số hợp đồng và module cần bảo trì |
| Hiệu suất | pandas/groupby/iterrows, xử lý trong RAM | List/dict/NumPy, Theil–Sen, bảng/manifest; vẫn nạp và giữ dữ liệu trong RAM | **Chưa xác minh nhanh hơn hoặc ít RAM hơn**; Theil–Sen tạo độ dốc cặp có thể tốn O(n²) trong nhóm lớn; thiết kế hiện nhắm N nhỏ |
| Bảo mật | Không có secret management hoặc auth; parser lỏng và ghi trước kiểm tra kiểu | Parser số hữu hạn, exact header, config fail-closed; ignore capture/log/credential phổ biến | Tăng kiểm tra đầu vào và giảm publish nhầm; không thêm mã hóa/auth/chữ ký, chưa security audit chuyên biệt |
| Độ ổn định | Clock/append/header chưa chặt; TREND chỉ in; output cố định | Clock/boot/ACK, quarantine, quyết định đo lại, output mới/rỗng, raw giữ nguyên | 51 test đạt trên phần mềm; timeout/STOP/reset thiết bị thật chưa xác minh |
| Khả năng bảo trì | Config có key chưa nối, không có test/dependency manifest trong commit nền | Config validator, test, pin dependency, schema/QC version, tài liệu phân vai | Dễ truy xuất và kiểm hồi quy hơn; khai báo schema/config còn lặp giữa JSON/Python, cần giữ test đồng bộ |
| Khả năng mở rộng | Logic ghép trong script | Module tách và CLI có đường dẫn; công cụ riêng | Thuận lợi thêm chức năng nhưng không phải streaming; hằng CHANNELS/schema và logic vector hiện cố định ba kênh, mở bước sóng cần sửa đồng bộ |
| Khả năng triển khai | Script nguồn không kèm requirements/CI trong commit nền | requirements pin, hướng dẫn mục 27, CLI + giao thức v2 | Có thể chạy lại trong môi trường QA đã kiểm; chưa xác minh cài sạch/CI/firmware v2 trên thiết bị, breaking change với firmware cũ |

## 22. Tái tạo quá trình nâng cấp và chuyển dữ liệu

### 22.1. Tra cứu thay đổi đúng mốc

Thực hiện từ thư mục gốc. Các lệnh này chỉ đọc, không reset hoặc ghi đè working tree:

```bash
git branch --show-current
git log --all --oneline --decorate
git status --short --untracked-files=all
git diff --cached --stat
git diff 09b0351d8aece8bcabc0575402d59f87d86e3a4f -- signal_processing.py serial_logger.py generate_fake_data.py calibration_config.json
git ls-files --others --exclude-standard
git ls-files --others --ignored --exclude-standard
git show 09b0351d8aece8bcabc0575402d59f87d86e3a4f:signal_processing.py
```

Không dùng `git diff HEAD` để kết luận không có file mới. Sau khi người dùng commit v2, có thể dùng `git diff <baseline> <commit-v2>`; hiện chưa có SHA commit-v2 để ghi vào lệnh. Không restore baseline vào checkout đang sửa và không đưa archive v1 trở lại repo.

### 22.2. Thứ tự triển khai tương đương từ v1

1. Giữ Git baseline; định nghĩa version, V2_EXTRA, wire33/host34, enum QC và RecordValidator trước. Không chỉ nối cột vào parser v1. Thêm test exact header/NaN/Inf/boot/order trước khi nối logger.
2. Tách shape/range config v2 qua config.py; thay JSON theo cấu trúc đang có, giữ status PROVISIONAL và hardware verified=false đến khi có bằng chứng. Đây là đổi schema config, không phải copy key v1 nguyên xi.
3. Chuyển physical_gate và dark vào core; nối dark_excess/PGA/gain/integration và unit test giá trị bằng ngưỡng. Thay Tukey/SG chính bằng contiguous_segments + hampel_mask một lượt, không sửa raw.
4. Thêm shadow warning/context, summarize_group và TREND/TEMP_TREND. Chỉ mean raw valid; tách REMEASURE khỏi frame REJECT. Thực thi không ảnh hưởng bởi concentration.
5. Thêm references.compute_absorbance theo WATER_BRACKET/time/MATCH_KEYS; không dùng global I0/clip. Ghi A và uncertainty ở cấp nhóm.
6. Tách runner/provenance, CLI, logging và output mới/rỗng; bỏ các bước hồi quy/feature v1 không còn thuộc P0. Thêm simulator truth tách riêng và scripts migration/noise/benchmark như cây source hiện tại.
7. Thay logger bằng RequestClient/capture và cập nhật firmware theo contract v2; kiểm mock trước, sau đó kiểm thiết bị thật. Không tuyên bố hoàn thành bước firmware chỉ vì Python test qua.
8. Cài bốn dependency từ requirements, chạy unit test/demo/validation rồi heldout với lock ở mục 27. Trước final validation thật: E0–E4, review candidate profile, khóa ngưỡng và SAP; thay phiên bản nếu sửa sau mở test.

Đây là mô tả cách triển khai lại dựa trên source cuối; không phải lịch sử commit từng bước vì các bước v2 chưa được commit riêng. Không có database/schema SQL hoặc migration DB. Migration ở đây chỉ chuyển CSV metadata, không tự sinh thông tin thiết bị đã mất.

### 22.3. Migration v1 → v2 có kiểm soát

Dữ liệu v1 và mapping phải được cung cấp từ hồ sơ thu nhận đáng tin; các đường dẫn dưới đây là đầu vào người vận hành chuẩn bị, không phải file được kèm sẵn:

```bash
python signal_processing.py --input data/local/v1.csv --schema-version 1 --validate-only --data-source simulation
python scripts/migrate_v1.py --input data/local/v1.csv --mapping data/local/mapping.json --output data/local/migrated_v2.csv
python signal_processing.py --input data/local/migrated_v2.csv --output output/migrated_run --data-source real --allow-provisional
```

Đặt `--data-source` đúng nguồn thực; ví dụ validate-only có source simulation chỉ để minh họa CLI trên dữ liệu mô phỏng. Không đổi nhãn dữ liệu thật thành simulation để qua guard.

mapping.json là object có key `"2"`, `"3"`, ... theo **số dòng CSV nguồn**, mỗi value chứa đúng mười trường trong V2_EXTRA. Ví dụ một entry (không phải mapping đầy đủ cho một dataset):

```json
{
  "2": {
    "schema_version": "2",
    "config_version": "2.0.0-trial",
    "fw_version": "actual-fw-version",
    "sample_type": "WATER_BRACKET",
    "cuvette_id": "C01",
    "run_order": 1,
    "pga_mv": 2048,
    "dev_ts_ms": 500,
    "boot_id": "BOOT_01",
    "host_received_at_utc": "2026-10-17T00:00:00+00:00"
  }
}
```

Thay mọi giá trị minh họa bằng metadata thực và cung cấp đủ entry cho mọi dòng hợp lệ. Không suy sample_type từ concentration, không bịa dev_ts_ms/boot/PGA hoặc giờ host. Nếu không có metadata, không thể chuyển dataset đó thành phép đo v2 có clock đáng tin. migrate từ chối output đã tồn tại, mapping thiếu/thừa key hoặc input v1 có dòng invalid; viết `.migration.json` ghi hash source/mapping/output. Giá trị số v1 được chuyển qua typed representation, không cam kết giữ lexical formatting gốc.

## 23. Repository chỉ phân phối source và hướng dẫn

### 23.1. Nội dung giữ lại

Giữ 18 file Python (entry points, chín module, ba công cụ, ba file test), calibration_config.json, noise_profile.json, ba schema/QC registry, requirements.txt, .gitignore, SOURCE_CODE_CHANGE_ANALYSIS.md và README.md. Config/profile/schema là đầu vào/đặc tả cần thiết, không phải kết quả chạy để xóa. noise_profile vẫn là bản giả định PENDING_REAL_E0_E4, không tự được coi là empirical profile.

Không có database, node_modules, Docker volume hoặc firmware build để dọn. Không đổi thuật toán, config, schema hoặc test trong lượt xóa kết quả này. SAP vẫn ở mục29 và nội dung trong vùng được băm giữ nguyên.

### 23.2. Những file đã xóa

Đã xóa toàn bộ output/ gồm CSV/PNG/report/manifest/lock/log và các báo cáo audit sinh trong những lần chạy trước. Ba dataset từng giữ làm ví dụ (data/raw_v2.csv, data/raw_v2.truth.csv, data/raw_v2.simulation.json) cũng được xóa; không giữ fixture ngoại vi bắt buộc cho test. Dữ liệu tạm của test được tạo từ mã Python.

Người dùng xác nhận xóa cả Proposal.pdf và thuattoan.pdf; hai PDF gốc đã bị xóa, không còn được mô tả là giữ cục bộ. Tổng lần dọn: **92 file dữ liệu/kết quả sinh khi chạy và 2 PDF gốc**, 4.882.408 byte. Không tạo bản sao source/PDF/dataset vào thư mục khác trong repository.

Raw/output v1 đã bị xóa từ lượt dọn trước (data/raw_dataset.csv và năm file output v1); chúng còn trong Git baseline. Không tạo lại ZIP v1, check_legacy hoặc requirements legacy. Năm Markdown rời cũ đã xóa ở lượt hợp nhất trước; lượt này thêm README theo yêu cầu hướng dẫn riêng, nên working tree có đúng hai Markdown.

### 23.3. Ignore, Git và tái tạo kết quả

.gitignore bỏ toàn bộ /data/ và /output/, cache/venv/build/dist, log/wire, credential phổ biến và PDF. Không còn ba exception để publish raw/truth/metadata demo. Sau một bản clone source sạch, chạy generator theo README trước pipeline; benchmark tự sinh dữ liệu trong RAM, không cần dataset ngoài.

Ignore không bỏ file đã tracked/staged khỏi index. Index ban đầu chứa raw_demo và Markdown cũ nên cần cập nhật các thay đổi/xóa trước commit; không được commit index cũ rồi nghĩ file đã bị loại khỏi GitHub chỉ vì xóa working tree. Lượt này không stage, commit, push, reset hoặc sửa lịch sử/ref Git. README giả định chủ dự án đã commit/push đúng cây source cuối, không xác nhận remote hiện đã có v2.

Các kiểm thử xác minh lượt này chạy trong bản sao sạch ngoài repository để không để lại data/output/log mới trong dự án. Kết quả thực nghiệm tương lai cần nơi lưu/sao lưu riêng; source Git không thay cho kho dữ liệu nghiên cứu.

### 23.4. Cấu trúc source được bàn giao

```text
.
├── README.md                       # clone/cài/chạy/kiểm thử sau clone
├── SOURCE_CODE_CHANGE_ANALYSIS.md  # so sánh source, đặc tả, firmware, SAP
├── .gitignore
├── requirements.txt
├── calibration_config.json
├── noise_profile.json
├── signal_processing.py
├── serial_logger.py
├── generate_fake_data.py
├── nir_pipeline/
├── scripts/
├── schemas/
└── tests/
```

Không có data/, output/, PDF hoặc cache ở thời điểm bàn giao working tree sạch. .git/index vẫn giữ nguyên để chủ dự án kiểm soát staging, vì vậy chỉ kết luận cấu trúc filesystem hiện hành, không xóa file trong lịch sử Git.

## 24. Vấn đề còn tồn tại và kiểm thử tiếp theo

Các vấn đề dưới đây được xác định từ code hoặc tái hiện riêng, **không sửa production code ngoài phạm vi**:

1. **Sai lệch concentration giữa ACK plan và frame:** capture.expected chưa có concentration, sample_meta cũng không khóa concentration. Mock plan 100 mg/dL nhưng frame 150 mg/dL vẫn ghi đủ ba dòng đã được tái hiện. Không tác động mask QC theo thiết kế, nhưng làm sai nhãn tham chiếu. Ưu tiên đối chiếu giá trị hữu hạn/không âm và tính nhất quán; bổ sung test CLI + frame mismatch trước thu thật.
2. **Chỉ tiêu A của benchmark có thể triệt tiêu kênh:** P0_A_bias_au là mean ba sai số kênh; P0_A_rmse_au lấy RMS của các mean này. Sai số trái dấu có thể triệt tiêu, nên tên trường chưa thể hiểu là RMSE trên mọi λ. Cần báo per-channel RMSE và aggregate của bình phương sai số, coverage/tập chấp nhận; cập nhật version/report trước dùng để chọn filter.
3. **Seed split chưa được chặn theo trials:** base calibration=0, validation=1000, heldout=10000 nhưng trials chỉ bị kiểm >=2. Calibration trials=1001 chạm validation seed1000; validation trials=9001 chạm heldout10000. Các lần --trials 3 trong audit không giao nhau. Cần giới hạn/khai báo dải rõ, ghi lock các dải và có test overlap; hiện chỉ xác minh source, không chạy hàng nghìn seed để tái hiện.
4. **Noise tool gộp mẫu xuất hiện lại:** characterize nhóm theo session/boot/sample, trong khi core tách từng loạt liên tục. Đã tái hiện A(5)→B(5)→A(5) thành thống kê n=10 của A và n=5 của B. Tool cũng mới kiểm trạng thái/PGA/config, chưa thực thi đầy đủ GATE/cadence/QC khi chọn dữ liệu fit; import physical_gate hiện chưa được dùng. Cần phân đoạn và kiểm điều kiện pilot trước nhận profile ứng viên.
5. **Giới hạn tài nguyên/khả năng mở rộng:** read_csv/process_records và logger giữ dữ liệu/error list; wire log không có quota; robust_slope dùng Theil–Sen và RecordValidator.seen tăng theo thời gian. Chưa có thử tải, giới hạn độ dài dòng hoặc stress test capture dài. Không khẳng định hệ thống chịu stream lớn hoặc frame độc hại.
6. **Profile và metadata phần cứng chưa đủ bằng chứng:** CALIBRATED guard chủ yếu kiểm verified/status/config_version; không xác thực toàn bộ E0–E4/uncertainty. Nhiệt chỉ ở vị trí cảm biến được khai báo, chưa chứng minh nhiệt dung dịch; TSL stale phụ thuộc firmware. Firmware MCU, timing LED/ADC, 50 Hz, STOP và serial disconnect thật chưa có test tích hợp.
7. **Thiết kế thực nghiệm và uncertainty chưa hoàn tất:** cần nhiều refill/mẻ/phiên độc lập; covariance do trắng dùng chung, uncertainty pha mẫu và sai lệch phiên; xác nhận MATCH_KEYS có đủ ràng buộc cho quy trình trắng thực. Không tính frame cùng cuvette như mẫu độc lập, không kết luận LOD/LOQ glucose từ mô phỏng.
8. **Đóng gói/vận hành còn thiếu:** chưa clean-install trên OS khác, chưa lock transitive dependencies, chưa CI, không có package release/firmware deployment. Pin bốn thư viện làm rõ môi trường đã kiểm nhưng chưa chứng minh mọi máy đều cài/chạy được.

Kiểm thử ưu tiên: mock concentration/metadata mismatch, ACK malformed/timeout/disconnect/header/reset; per-channel A metrics và seed overlap; noise groups tái xuất hiện/đổi gain/cadence/lỗi raw; tiếp theo hardware-in-the-loop/E0–E4 và validation độc lập theo SAP đã duyệt. Chưa có tiêu chí số được người hướng dẫn phê duyệt để báo nghiệm thu.

## 25. Đánh giá tổng thể và khuyến nghị sử dụng

Nên dùng v2 làm nền nghiên cứu/phát triển: kiểm đầu vào, phân biệt lỗi frame/nhóm/phép tính, mean raw hợp lệ và truy xuất hash là cải tiến có bằng chứng source/test. V1 giữ vai trò tham chiếu trong Git; không cần sao chép source cũ trở lại. V2 chưa chứng minh đo glucose chính xác hơn, chạy nhanh hơn hoặc phù hợp mọi noise profile.

Các đánh đổi chính: mất tương thích schema/config/firmware v1; giảm chức năng R²/LOD/NDI/AI-check cũ; thêm công đo trắng; loại cả vector khi một kênh lỗi; tốn dữ liệu/output và có RAM tăng theo phiên. Hampel/P0/bracket là thiết kế tham chiếu cần hiệu chuẩn và validation, không phải kết luận tối ưu thực nghiệm.

V2 giữ P0 và các giới hạn ở mục24. Lần hợp nhất trước chỉ đổi nguồn SAP/tham chiếu/test liên quan; lần dọn kết quả hiện tại chỉ sửa chính sách ignore và tài liệu, không đổi Python/config/schema/test. Tham số vẫn PROVISIONAL; trước thu thật phải đồng bộ firmware và xử lý lỗi metadata/đánh giá được ghi nhận. Chưa commit/push/deploy; index ban đầu được giữ nguyên và phải cập nhật trước commit. Hướng dẫn chạy tái tạo từ source nằm trong README, không dựa vào output cũ.

## 26. Phụ lục: danh mục source và hash

Working tree sau dọn có **27 file**, gồm18 Python, hai config/profile, ba schema/QC registry, requirements, .gitignore và hai Markdown. Không có dataset hoặc output được kèm. Trạng thái XY chỉ mô tả index/working tree tại lần rà soát, không có nghĩa v2 đã commit/push; README giả định người dùng đã hoàn tất bước đó trước khi clone.

| File | Trạng thái XY | Mục đích giữ |
|---|---|---|
| `.gitignore` | `AM` | Phạm vi publish/cache/capture/credential/PDF cục bộ |
| `README.md` | `AM` | Hướng dẫn clone, môi trường, sinh dữ liệu, chạy và kiểm thử source sạch |
| `SOURCE_CODE_CHANGE_ANALYSIS.md` | `AM` | Phân tích source và đặc tả hiện hành, firmware/SAP/E0–E4 |
| `calibration_config.json` | `M ` | Cấu hình v2 PROVISIONAL, runner/logger dùng trực tiếp |
| `generate_fake_data.py` | `M ` | CLI simulator và sidecar, không ghi đè |
| `nir_pipeline/__init__.py` | `A ` | Version package |
| `nir_pipeline/config.py` | `A ` | Shape/range config validator |
| `nir_pipeline/core.py` | `A ` | Physical gate, detector, QC/statistics nhóm |
| `nir_pipeline/provenance.py` | `A ` | Hash, CSV/JSON, môi trường, thời gian |
| `nir_pipeline/references.py` | `A ` | Water bracket, I0, A, uncertainty |
| `nir_pipeline/runner.py` | `A ` | Orchestration/output/manifest/plot |
| `nir_pipeline/schema.py` | `A ` | CSV parser, RecordValidator, quarantine |
| `nir_pipeline/signals.py` | `A ` | Phân đoạn, Hampel, Theil–Sen, lag1, comparators |
| `nir_pipeline/simulation.py` | `A ` | Simulator và truth, 12 kịch bản |
| `noise_profile.json` | `A ` | Profile giả định được runner băm/kiểm trạng thái |
| `requirements.txt` | `A ` | Bốn dependency runtime pin phiên bản |
| `schemas/columns.json` | `A ` | Khai báo thứ tự v1/v2/wire |
| `schemas/qc_registry.json` | `A ` | Danh mục/version và chính sách cờ QC |
| `schemas/raw_v2.schema.json` | `A ` | Schema JSON của typed record v2 |
| `scripts/benchmark_filters.py` | `AM` | Paired benchmark, băm phần SAP trong tài liệu này, validation/heldout lock |
| `scripts/calibrate_noise.py` | `A ` | Noise characterization/candidate NNLS |
| `scripts/migrate_v1.py` | `A ` | Migration CSV với mapping metadata theo dòng |
| `serial_logger.py` | `MM` | CLI, RequestClient, capture ACK/raw/wire |
| `signal_processing.py` | `M ` | CLI xử lý/validate-only |
| `tests/test_logger.py` | `A ` | 4 test mock ACK/capture/STOP/append |
| `tests/test_pipeline.py` | `A ` | 35 test schema/config/gate/algorithm/reference/integration |
| `tests/test_tools.py` | `AM` | 12 test migration/noise/runner/lock và vùng SAP |

Hash dưới đây nhận diện source/config/schema/test hiện hành; không băm toàn bộ báo cáo vào chính nó. Code và SAP không đổi do xóa dataset/output.

| File | SHA-256 hiện hành |
|---|---|
| `calibration_config.json` | `13762ffa4f0c8cec150f4f27ca4705b1ee62edb77a6b0d85f7fead0d99cf8304` |
| `generate_fake_data.py` | `21c8869b88debd7c39e71a20383b580e597afaf5cd8fb57aaaa4cebf742fc89c` |
| `nir_pipeline/__init__.py` | `bc3729d08bef6e3ebea9c4704a3553be88e325ba9b6e10cc569f022ad2f3aa53` |
| `nir_pipeline/config.py` | `47223e624e16ef7f0af427cc05052877f465a34290f0b906a41e9a3cb7da0d57` |
| `nir_pipeline/core.py` | `09919f8895c7c2029b2ab6bd48463c06ba52f448e17388849805483d4fbcbb28` |
| `nir_pipeline/provenance.py` | `9adbe53e754665ca71b9a31fcb6992f072e3d132cb08edb92bc481357d1fa504` |
| `nir_pipeline/references.py` | `3518dbf0d759d9dd6588a0643fda7702223a199e38525575585aca436da68b66` |
| `nir_pipeline/runner.py` | `af76a5332caf4b5202576cf8ef33c08ead790b4b44512cf1335f97ff6306bd7c` |
| `nir_pipeline/schema.py` | `73e8788d98c556244818c61f76ea985d5283236cdf3807bc547062a7a69fd2c2` |
| `nir_pipeline/signals.py` | `28d8df67f0716ebbb787c5385bb8e426ff8ab5967c2087061f13a7103facd434` |
| `nir_pipeline/simulation.py` | `3d225a2d52a654107a9dc75727078b16bf5766ef1c26ba067428d83a935aae6e` |
| `noise_profile.json` | `14d73a67df2d18b4c972a46546df5b0589a705d04c8b2a0f796c0fa10695fb34` |
| `requirements.txt` | `70b145c3434514824da0955a59710ff909066e4dd4bf913c94cabb0a7254986a` |
| `schemas/columns.json` | `fa2c539d773b5bde2c59be80b418423bb3a88404f84304b2afd3218293fcc9f4` |
| `schemas/qc_registry.json` | `6bfe83584d611c9d8f97257cf86bb145b8a030546b1107e9f9e59411454be036` |
| `schemas/raw_v2.schema.json` | `fbcc501a871e70764f11c4f3af69543b2d507a01edee025c1c87ae91959e18ad` |
| `scripts/benchmark_filters.py` | `02c888f86ba21ed056f1f786da18fd458d8703e43277fabeaa5f1a56fb17b9d5` |
| `scripts/calibrate_noise.py` | `fc188dd7292fecccaab4d548858ce23da28d8bdcbfa4712f1b01c10b7ee0f2eb` |
| `scripts/migrate_v1.py` | `a96f2cfff6b6f48ccfcfb0097130f99c974e3677b6917e59be725b8e95a6ea89` |
| `serial_logger.py` | `4bc97d9732df208ba06646ab67fcddc31763db64637e759cc0b2494cddd02b86` |
| `signal_processing.py` | `a55438d4c82b1a902e00237793f4e7b41ad5d5223892523ed32433943e0ca539` |
| `tests/test_logger.py` | `8dbdeb6a144e1f1811b568ab44a5a29c602931213c0f2e5140e7ae9642bf9031` |
| `tests/test_pipeline.py` | `4b3d6b0201815af2c88678df6209ba5ec704c28160438a36d7ebf0431b73a8f5` |
| `tests/test_tools.py` | `39bec1739b267da755a2a3bdb6eec838537e587b171dcf32f92b8a9b0cceb875` |

Hash nội dung SAP-A mục29: `c25ed8e041c1ac440f3cd9eaa6d841ee76dfa5a3cc04acc650df70bbd50318df`; README và phần prose ngoài vùng SAP không tham gia hash này.

<a id="setup"></a>

## 27. Cài đặt, vận hành, đầu ra và cấu hình hiện hành

### 27.1. Chạy từ bản clone không kèm dữ liệu

Thực hiện [README](README.md) từ bước clone/cài môi trường, kiểm thử, sinh dataset rồi xử lý và benchmark. Source không kèm data/raw_v2.csv, truth/metadata hoặc output; generator tự tạo thư mục data, runner tự tạo output. Unit test tự tạo dữ liệu tạm nên chạy được trước generator. Không đổi code để tự sinh dữ liệu khi pipeline thiếu input: việc tạo dữ liệu phải là bước được người vận hành chỉ định.

README tách phần mô phỏng không cần thiết bị với phần Serial/pilot cần firmware thật. Các đầu vào tùy chọn như raw v1, mapping hoặc pilot phải do người vận hành chuẩn bị có căn cứ; chúng không tồn tại sau clone. Tài liệu này giữ thuật toán, schema, firmware contract và kế hoạch SAP, không duy trì thêm một bản hướng dẫn cài/chạy song song.

<a id="outputs"></a>

### 27.2. Hợp đồng output và nguồn cấu hình

Mỗi lần xử lý yêu cầu thư mục mới/rỗng. Raw đầu vào không được ghi lại. Các output là sản phẩm tái tạo, được giữ cục bộ trong output/ và không kèm trong phạm vi push mặc định:

- `invalid_records.csv`: dòng lỗi, nguyên văn, số dòng và lý do; identity hint chỉ dùng khi có đủ căn cứ.
- `frame_qc.csv`: mọi frame parse hợp lệ, D/I, cờ per-channel/frame/context, quyết định nhóm và accepted_for_analysis. Cờ accepted_for_analysis không tự kiểm tra việc tính A và không tự loại AIR.
- `sample_summary.csv`: mean/median/MAD/SD/CV, lag-1, uncertainty có điều kiện, n_raw/n_valid, reject_fraction, coverage, trend và quyết định nhóm.
- `reference_summary.csv`: water brackets gần nhất, trọng số thời gian, I0, uncertainty và lý do thiếu/lỗi.
- `absorbance_summary.csv`: chỉ nhóm STANDARD; A, u(A), reference IDs và calculation_decision. Nhóm ACCEPTED vẫn có thể không tính được A vì tham chiếu.
- `clean_dataset.csv`: frame KEEP thuộc nhóm ACCEPTED và sample_type khác AIR. Đây không phải cam kết rằng mỗi frame có A.
- `rejected_log.csv`: frame REJECT. KEEP trong nhóm REMEASURE chỉ nằm trong frame_qc, không nằm trong clean hoặc rejected_log.
- `comparator_points.csv`: P0/MA/SG cùng vị trí nội bộ đủ hỗ trợ trên đoạn KEEP liên tục; không chèn điểm vào gap.
- `config_used.json`, `manifest.json`: bản cấu hình, nguồn dữ liệu, status, counts, metadata hardware khai báo, môi trường và hash input/config/profile/code/output.
- `pipeline_qc.png`: chỉ khi --plots; nhãn simulation/real và trạng thái tham số theo lần chạy.

Schema/cờ máy đọc được giữ tại [columns.json](schemas/columns.json), [raw_v2.schema.json](schemas/raw_v2.schema.json), [qc_registry.json](schemas/qc_registry.json). Chúng là đặc tả khai báo; validator Python mới thực thi parsing và ràng buộc trạng thái. JSON Schema không thay thế các kiểm tra clock/order nhiều dòng.

[calibration_config.json](calibration_config.json) là nguồn giá trị tham số hiện hành, [config.py](nir_pipeline/config.py) kiểm tra cấu trúc/miền giá trị. Những con số trong tài liệu này mô tả cấu hình thử tại lần rà soát, không phải kết quả hiệu chuẩn. [noise_profile.json](noise_profile.json) là khai báo giả định, chưa phải profile thực nghiệm.

<a id="firmware-contract"></a>

## 28. Hợp đồng firmware–logger v2

Ngày 17/10/2026. Đây là hợp đồng đã triển khai phía Python và kiểm thử bằng firmware giả lập trong `tests/test_logger.py`; chưa có source MCU trong dự án và chưa xác nhận chạy trên thiết bị thật.

### 28.1. Dòng lệnh và ACK

Mỗi dòng UTF-8 kết thúc newline. Host gửi `REQ <id> <command>`. Firmware trả `ACK <id> OK` hoặc `ACK <id> ERROR <reason>` trước khi gửi dữ liệu tiếp. ID tăng theo kết nối; không gửi ACK của lệnh cũ xen vào lệnh mới.

Lệnh `HELLO 2` phải trả `ACK <id> OK protocol=2 fw_version=<version>`. Logger từ chối protocol khác hoặc không có fw_version. Các lệnh sau phải áp dụng cấu hình rồi ACK:

```text
SET SESSION <session_id>
SET BATCH <batch_id>
SET SAMPLE <sample_id>
SET SAMPLE_TYPE <AIR|WATER_BRACKET|STANDARD>
SET CUVETTE <cuvette_id>
SET CONC <mg/dL>
SET PGA_MV <2048|4096>
SET CONFIG_VERSION <version>
SET REPS <N>
SET INTERVAL <milliseconds>
MODE MEAS
START
STOP
```

ACK của START phải đứng trước header và frame. STOP phải tắt LED/đưa hệ thống về trạng thái dừng trước ACK. Python cố gửi STOP cả khi lỗi sau handshake, nhưng chỉ có thể ghi `stop_acknowledged`; không suy ra LED đã tắt nếu không có ACK. Không có retry tự động để tránh thực thi START hai lần.

### 28.2. Schema

Nguồn máy đọc: `schemas/columns.json`. File raw trên host có **34 cột**, theo đúng thứ tự 24 trường v1 + `schema_version,config_version,fw_version,sample_type,cuvette_id,run_order,pga_mv,dev_ts_ms,boot_id,host_received_at_utc`.

Firmware gửi đúng **33 cột đầu**, gồm boot_id; host append UTC ISO 8601 vào cột 34. Header wire cũng phải đúng 33 cột. Logger không nhận lặng lẽ v1, JSON hoặc bản ghi thừa/thiếu cột. Không chứa newline bên trong giá trị; dùng số thập phân với dấu chấm, không dấu phân cách hàng nghìn. Trường số nguyên không gửi `1.0`.

Firmware giữ nguyên timestamp thiết bị ở cột v1; không dùng nó làm clock khoa học chính. `dev_ts_ms` là số nguyên không âm <=2^63−1, tăng nghiêm ngặt cùng run_order trong từng session+boot. Boot ID phải mới sau reset; không tái sử dụng ID cũ. Timestamp host có thể trùng; nó không thay thế thời điểm ADC.

Sample_type và metadata nguồn mẫu đến từ kế hoạch người vận hành đã ACK, không suy ra từ nồng độ hoặc tín hiệu. Sample_id nhận diện một mẫu vật lý, cuvette_id nhận diện vật chứa. Đổi mẫu/phiên/boot/cấu hình phải dùng định danh nhất quán; logger hiện thu một nhóm theo kế hoạch mỗi lệnh gọi.

### 28.3. Phép đo và đơn vị

LED bật tuần tự, chỉ một LED mỗi pha. Dark-pre/ON/dark-post cần bao quanh từng xung tương ứng; chờ ổn định và hoàn tất ADC trước đọc. Các điện áp gửi bằng mV theo PGA thực (2048 hoặc 4096 là biên một phía); Python không nhận raw ADC counts tại cột điện áp.

Ghi riêng TMP117 temp/status/age và TSL2591 CH0/CH1/lux/gain/integration/status. Schema hiện chưa có tuổi dữ liệu TSL2591; firmware phải phản ánh stale vào status khác OK. Ghi nguồn LED current, ADC data rate và hardware revision thực vào cấu hình/manifest; thay config_version khi đổi cấu hình quang. Các giá trị hardware mặc định hiện là giả định chưa xác nhận.

Theo đề cương, I²C GPIO11/12, LED GPIO21/47/48, ADS1115 0x48 và TMP117 0x49 để tránh trùng; kiểm tra pinout/schematic trước áp dụng. Hình 1 Proposal còn ghi TMP117 0x48 nên không được dùng đơn lẻ để đấu dây.

### 28.4. Phía logger

Bắt buộc chỉ định cổng, session, batch, sample, sample-type, cuvette và nồng độ. Logger kiểm tra header file nối tiếp, xác thực metadata frame với kế hoạch đã ACK rồi kiểm tra kiểu/clock/identity. Chỉ ghi frame hợp lệ; bản ghi lỗi vào sidecar invalid_records, toàn bộ bytes nhận vào `.wire.bin`.

Mặc định dừng sau N frame hợp lệ đã ghi; `--continuous` cho chế độ liên tục. Có timeout ACK và timeout không nhận được frame hợp lệ. Header sai, ACK lỗi hoặc mất đồng bộ là lỗi giao thức; không giả lập firmware đã hỗ trợ tính năng.
<a id="sap-a"></a>

## 29. SAP-A v0.1 — Kế hoạch phân tích trước kiểm thử

Benchmark chỉ băm nội dung kế hoạch giữa hai marker HTML của mục này. Không thêm bản sao marker ở ví dụ/mục khác. Việc chuyển từ SAP file rời sang phần được đánh dấu làm thay hash; mọi lock cũ phải được tạo lại bằng validation mới. Nội dung báo cáo ngoài vùng SAP không được coi là kế hoạch đã khóa.

<!-- SAP-A:BEGIN -->
Ngày lập: 17/10/2026. Trạng thái: **DRAFT — PROVISIONAL, chờ pilot E0–E4 và thống nhất tiêu chí với người hướng dẫn**. Không có số liệu phần cứng độc lập để khóa ngưỡng hoặc kết luận đạt chuẩn.

### 29.1. Phạm vi khóa phần mềm

P0 = gate trên raw + trừ dark + Hampel một lượt trên đoạn liên tục + QC nhóm + mean các frame gốc hợp lệ. P1/P2 dùng đúng cùng mặt nạ, đoạn liên tục và cùng vị trí nội bộ đủ hỗ trợ; báo phần không lọc được. Common-mode/ratio/global-edge chỉ cảnh báo, chưa tự loại frame.

`simulation_lock.json` được tạo sau validation ghi SHA-256 config, các module/entry point, commit hiện có và SHA-256 phần SAP được đánh dấu trong tài liệu duy nhất này; heldout kiểm tra lại trước chạy. Commit ID không thay thế hash source đang sửa. Calibration seeds bắt đầu 0, validation 1000, heldout 10000; các dải không được giao nhau. Không tự tìm ngưỡng theo test. Nếu sửa source/config/SAP, tạo version/validation lock mới.

### 29.2. Chỉ tiêu cần ghi

- False rejection theo kênh/frame trên nhãn sạch ngoài detector; recall loại frame hỏng, precision, chỉ báo shadow tách riêng. Không chấm nhóm trôi kéo dài chỉ bằng recall frame.
- Số frame gốc hợp lệ, tỷ lệ nhóm yêu cầu đo lại và số nhóm độc lập. Một nhóm không ổn định không được làm mượt để chuyển thành ACCEPTED.
- Bias/MAE/RMSE cường độ với mV; A với AU khi có truth/phép tham chiếu thích hợp. Báo cả sai số chẩn đoán ở nhóm không được chấp nhận và sai số của tập chấp nhận, kèm tỷ lệ thiếu kết quả; không chọn chỉ tập đẹp.
- Độ lặp frame, refill, mẻ, phiên tách riêng. CI và đơn vị quan sát phải được ghi. Wilson trên frame chỉ là mô tả khi frame có tương quan; CI kết luận thực nghiệm phải dùng nhóm độc lập/cluster phù hợp.
- So sánh P0/P1/P2 trên cùng support và báo eligible groups/positions. Không dùng CV sau lọc hoặc sai số raw–filtered làm ground truth.

### 29.3. Ngưỡng nghiệm thu số

**Chưa khóa.** Các đề nghị FPR ≤5%, recall ≥95%, sai lệch ≤1/3 σ_refill chỉ là ứng viên; không dùng chúng để báo PASS mặc định. So sánh mV với σ_refill mV, AU với σ_refill,A AU. Không tự chuyển offset dark thành độ lệch chuẩn noise.

Người hướng dẫn/nhóm thực nghiệm cần chốt ngân sách sai số, số refill/phiên độc lập, CI mục tiêu và hành động khi thất bại sau pilot. Bổ sung bằng chứng tham số từng kênh, miền tín hiệu và cấu hình quang trước final test.

### 29.4. Những việc chưa thể xác nhận bằng phần mềm

Firmware timing/PGA/địa chỉ/STOP, noise profile thật, alpha nhiệt, chính sách loại tự động common-mode/ratio, nội suy I0 thực tế và final validation trên mẫu pha/phiên độc lập. `noise_profile.json` hiện có nhãn PENDING_REAL_E0_E4. Chạy benchmark mô phỏng không thay đổi trạng thái này.

### 29.5. Khi thử nghiệm thất bại

Lưu raw, manifest và báo cáo thất bại. Sửa thuật toán ở phiên bản tiếp theo, dùng validation riêng rồi một heldout mới; không điều chỉnh sau khi đọc test và gọi cùng test là xác nhận cuối. P0 giữ mặc định cho đến khi có bằng chứng độc lập hỗ trợ thay thế.
<!-- SAP-A:END -->

<a id="pilot-plan"></a>

## 30. Kế hoạch pilot và căn cứ nghiên cứu còn cần thiết

### 30.1. E0–E4: yêu cầu chưa thể thay bằng mô phỏng

**Điều kiện chặn:** firmware/quy trình đo được kiểm tra trước: LED bật tuần tự, dark pre/ON/post bao quanh từng LED, ADC quy đổi sang mV đúng PGA, cấu hình gain/data rate thực, cảm biến TMP117/TSL2591 trả trạng thái/tuổi dữ liệu đáng tin, `STOP` có hiệu lực và schema v2 ra đúng định dạng.

| Thử nghiệm | Dữ liệu cần thu | Kết quả tối thiểu |
|---|---|---|
| E0 — Điện/ADC/ánh sáng kín | Dark theo kênh, ADC raw và mV, PGA, lặp nhiều frame, hộp kín/hở kiểm soát | Dark offset, biến thiên pre/post, mức bão hòa, giới hạn tín hiệu thấp |
| E1 — Nước cất ổn định | Pilot `N=10/20/30`, tối thiểu đề xuất **5 lần tháo/lắp hoặc đổ lại độc lập** (số tối thiểu cần rà lại bằng pilot), các phiên có nhiệt độ/cấu hình ghi đầy đủ | `σ_frame`, `σ_refill`, phân bố spike, auto-correlation và hiệu ứng N |
| E2 — Mức tín hiệu | Ít nhất 3 mức tín hiệu bằng điều kiện quang có ghi nhận (có thể thay đổi dòng LED nhưng phải tách cấu hình) | `σ(I)` cho từng λ và vùng hiệu lực mô hình |
| E3 — Trôi | Trước/sau warm-up, một chuỗi đủ dài, bracket xen kẽ và nhiệt độ | Trôi theo thời gian, mức biến thiên I0, quy tắc bracket |
| E4 — Gây lỗi pilot | Rung cuvette, lệch vị trí, mở nắp, bọt khí, LED yếu, sát ngưỡng ADC, nhiệt biến thiên; lưu nhãn ngoài tín hiệu | Phân bố lỗi nhân/cộng, miền lỗi detector có khả năng phát hiện, mức chồng lấp với tín hiệu ổn định |

Profile thực nghiệm hoàn chỉnh cần có nguồn bằng chứng gồm: `hardware_rev`, mã firmware/config, `pga_mv`, ADC data-rate, LED current, TSL2591 gain/integration, nhiệt độ, điều kiện hộp/cuvette, số phiên/mẻ/refill, phương pháp ước lượng, số lượng và độ không đảm bảo của các thông số. Không dùng `offset danh định 7.5 mV` làm độ lệch chuẩn nhiễu. Không coi một cặp `dark_pre/post` là đủ để ước lượng phân bố nhiễu.

**Lưu ý ADC:** theo datasheet ADS1115, PGA ±2.048 V cho 62.5 µV/LSB; ±4.096 V cho 125 µV/LSB. Hai con số không thể dùng thay nhau trong mô phỏng mà không biết cấu hình thực. Ngưỡng `S_on > 1900 mV` trong tài liệu trước đây chỉ là cấu hình thử nghiệm, không phải chân lý về bão hòa của mọi biến thể quang/ADC.

### 30.2. Hiệu chuẩn tham số trước benchmark

Tham số phải khóa bằng dữ liệu:

- `w` (Hampel), `k_H`, noise scale/floor theo từng kênh; mô hình `σ(I)` và mức sàn lượng tử hóa thực tế.
- `I_min_λ`, ngưỡng dark drift/excess, ambient, nhiệt độ, GATE LED-ON và điều kiện lỗi ba kênh.
- `n_min`, `r_max`, ngưỡng độ bao phủ spike, TREND, biến thiên I0 được phép nội suy.
- `k_c`, `k_r`, `n_min_detect` cho detector ba kênh; chính sách candidate → reject chỉ thay đổi khi có dữ liệu validation.
- Số lần đo N chính thức (10/20/30 hoặc chế độ thích ứng có điểm dừng tiền đăng ký), được chốt theo ngân sách thời gian/độ ổn định/độ lặp.

Nếu mô hình `σ²(I)=σ0²+(ρI)²` được dữ liệu xác nhận, dùng `σ_model(I)=sqrt(σ0²+(ρI)²)` khi ước lượng mức nhiễu. Noise floor trong Hampel là **rào tối thiểu thực nghiệm/độ phân giải** để tránh scale xấp xỉ 0; định nghĩa riêng và không tráo với `σ_model`. Nếu phần dư cho thấy phụ thuộc khác, không ép mô hình hai tham số này.


### 30.3. Ranh giới giữa đề xuất và source hiện hành

Những phương án từng được đề xuất không tự trở thành chức năng: schema host đã chốt 34/wire33; boot_id/host UTC là bắt buộc; nội suy I0 hiện bật ở cấu hình thử; common-mode/ratio chỉ warning; compensation bị chặn. Simulator hiện có 12 kịch bản nhưng chưa tự động bao phủ đầy đủ non-Gaussian/drop/duplicate/reset; một số lỗi được test riêng. Kế hoạch SAP chưa khóa ngưỡng số và chưa có final validation thật.

Chưa có nguồn MCU để chứng minh tích phân/triệt 50 Hz hoặc LED/dark timing. Không dùng notch50Hz lên chuỗi frame2Hz rồi gọi là đã loại nhiễu nguồn. TMP117/TSL2591 là giám sát theo metadata hiện có; không được suy nhiệt dung dịch hoặc khả năng phân biệt nguyên nhân lỗi từ tên cờ.

Proposal.pdf/thuattoan.pdf đã được xóa theo xác nhận của người dùng. Các chênh lệch lịch sử từng ghi nhận, không dùng làm mô tả v2: mã giả nhóm theo nồng độ, I0 toàn tập so mô tả theo phiên, dải sinh lý/LOD từ mô phỏng, tuyên bố hoàn chỉnh50Hz/nền tuyệt đối, PGA±4.096V trong một mô tả khác phương án±2.048V, TMP1170x48 trong hình khác0x49 trong bảng. Các nhận định trong tài liệu cũ không được coi là bằng chứng phần cứng v2.

### 30.4. Nguồn nghiên cứu được chuyển từ tài liệu trước

Các nguồn sau đã được dẫn ở lần thiết kế thuật toán trước, chưa được tra cứu lại qua mạng trong lượt hợp nhất này. Chúng giúp hiểu lựa chọn phương pháp; không được coi là bằng chứng đo glucose trên phần cứng dự án.

Các nguồn đã tra cứu ở lần chốt thuật toán:

- Khadem et al. 2024, benchmark CMA/SG/MSC trên phổ glucose NIR/MIR: [bài gốc](https://pmc.ncbi.nlm.nih.gov/articles/PMC11108977/). Chỉ hỗ trợ danh sách ứng viên, không chứng minh SG trên frame lặp là tối ưu.
- Pearson et al. 2016, [Generalized Hampel Filters](https://link.springer.com/article/10.1186/s13634-016-0383-6): khử xung và giới hạn phụ thuộc mục tiêu.
- Savitzky & Golay 1964, [DOI](https://pubs.acs.org/doi/10.1021/ac60214a047), cùng [API SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.savgol_filter.html): nguyên lý/triển khai SG. Chưa truy cập toàn văn trả phí ACS.
- Schmid et al. 2022, [giới hạn đáp ứng/biên SG](https://pmc.ncbi.nlm.nih.gov/articles/PMC9026279/).
- [NIST outliers](https://itl.nist.gov/div898/handbook/eda/section3/eda35h.htm): MAD/modified Z và ngoại lai tiềm năng.
- [TI AFE4490](https://www.ti.com/lit/ds/symlink/afe4490.pdf): nguyên lý pha ambient; không đồng nhất với chức năng đã có của phần cứng dự án.
- [Nghiên cứu validity của dữ liệu NIR](https://pmc.ncbi.nlm.nih.gov/articles/PMC3675860/): kiểm soát nhiệt/thứ tự đo/tham chiếu.
