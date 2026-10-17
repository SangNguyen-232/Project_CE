# Phân tích thay đổi source code và tối ưu repository NIR v2

**Ngày đối chiếu:** 17/10/2026. **Phạm vi:** toàn bộ file làm việc, file tracked/untracked/ignored, source/config/schema/test/dependency/tài liệu và output; không thay thuật toán trong lần dọn repository này.

Đây là **tài liệu phân tích tổng hợp duy nhất**, hợp nhất nội dung có giá trị của `THAY_DOI_SOURCE_CODE_V1_V2.md`; file tên cũ đã được thay thế, không giữ hai bản phân tích song song. [Thiết kế](docs/THIET_KE_VA_TRIEN_KHAI.md), [firmware contract](docs/FIRMWARE_CONTRACT.md), [SAP-A](docs/SAP-A.md) và [đề xuất lịch sử](DE_XUAT_TOI_UU_PIPELINE_NIR.md) có mục đích khác và vẫn được giữ.

**Giới hạn kết luận:** v2 đã triển khai và được kiểm thử bằng phần mềm/mô phỏng; cấu hình vẫn PROVISIONAL, hardware UNVERIFIED, noise profile PENDING_REAL_E0_E4. Không đồng nhất test qua, benchmark đã chạy và validation trên dữ liệu thật.

## 1. Mốc so sánh, trạng thái Git và phương pháp

### 1.1. Source cũ và source hiện tại

Mốc cũ là commit [`09b0351d8aece8bcabc0575402d59f87d86e3a4f`](https://github.com/SangNguyen-232/Project_CE/tree/09b0351d8aece8bcabc0575402d59f87d86e3a4f), message `first commit`. Đây là commit duy nhất trong lịch sử commit hiện có; local `main`, `origin/main` và `origin/HEAD` đều trỏ tới mốc đó. Chọn mốc này vì bốn file source/config đang sửa và sáu raw/output v1 đã xóa đều được Git theo dõi ở đây; không suy một branch khác là phiên bản cũ.

Git còn có các ref nội bộ `refs/codex/turn-diffs/...` trỏ snapshot tree của ứng dụng. Chúng không phải branch phát hành/commit nền mới; không dùng thay commit trên. Không xóa hoặc sửa các ref này. `origin/main` là thông tin ref cục bộ tại lần kiểm tra; không fetch hoặc xác nhận trạng thái GitHub qua mạng trong đợt này.

**Trạng thái trước và sau công việc:** đang ở `main`, HEAD không đổi, index không có thay đổi staged. Toàn bộ v2 và dọn dẹp trong báo cáo là thay đổi **chưa commit**. Không có commit v2, rename được commit, tag release hay deploy đã xác nhận. `git diff HEAD` chỉ cho thấy các file tracked thay đổi; file mới phải kiểm tra thêm bằng `git ls-files --others --exclude-standard`. Git chưa thể hiện rename của bản phân tích cũ vì file đó vốn untracked.

### 1.2. Bằng chứng và cách đọc báo cáo

Đã đọc ba script v1/config bằng `git show`, đối chiếu source thực trong nir_pipeline, entry points, scripts, schemas, toàn bộ test, cấu hình và dependency v2. Kiểm kê filesystem gồm cả cache/output/giấy tờ gốc; rà caller/import/đường dẫn bằng tìm kiếm toàn cây. Chạy lại v1 trong TemporaryDirectory từ đúng Git blobs và tự hủy sau kiểm chứng; không tạo lại archive source cũ trong repository.

Các mục 2–19 trình bày trạng thái cũ/mới, vấn đề, thành phần thực hiện, ưu/nhược điểm, tác động tương thích và bằng chứng. Khi chưa có đo CPU/RAM, thiết bị thật hoặc benchmark phù hợp, đánh giá ghi rõ chưa xác minh. Cải thiện kiểm soát dữ liệu không tự suy ra cải thiện độ nhạy glucose.

### 1.3. Kiến trúc trước và sau

V1: `generate_fake_data.py` → CSV 24 cột; `serial_logger.py` ghi CSV cùng kiểu nhưng chưa validate đầy đủ; `signal_processing.run_pipeline()` chứa phần lớn xử lý, cố định đường dẫn và xuất CSV/PNG.

V2: CLI → `schema`/`config` → `core` + `signals` → `references` → `runner`/`provenance`; simulator độc lập có truth; logger dùng giao thức ACK; scripts phục vụ migration/noise/benchmark; tests và schemas hỗ trợ kiểm chứng. Không có service web/database/AI model hoặc firmware MCU được bổ sung.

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

Đây là thay đổi không tương thích giao thức v1; không thể chỉ chạy logger mới với firmware cũ rồi coi là đã tích hợp. Xem [hợp đồng firmware](docs/FIRMWARE_CONTRACT.md).

**Cách thực hiện và thành phần:** RequestClient.send()/readline(), capture() và main() thay thế run_logger()/parse_and_display_frame(); chỉ frame parse/identity/clock hợp lệ mới ghi.

**Ưu điểm, nhược điểm và kết luận:** Có ACK/timeout/header và bảo toàn timestamp thiết bị, STOP có trạng thái xác nhận. Đổi lại firmware v1 không dùng được; lỗi timeout vẫn có thể khiến STOP chưa được ACK, không chứng minh LED tắt.

**Ảnh hưởng, tương thích và rủi ro:** CLI bỏ --mode/--start và alias ngắn cũ; START tự gửi sau cấu hình. session/batch/sample/type/cuvette/cổng/nồng độ bắt buộc. capture chưa đối chiếu concentration trong frame với --conc và chưa giới hạn độ dài frame/log; cần sửa riêng.

**Kiểm chứng:** 4 LoggerTests kiểm ACK/STOP, NaN/duplicate, timestamp và header file nối tiếp. ACK timeout, serial disconnect, malformed ACK/header và reset thật chưa được bộ test hiện tại bao phủ đầy đủ.

## 17. Mô phỏng và ground truth

V1 sinh 90 dòng, bốn mức nồng độ và Beer–Lambert với hệ số giả định; 10 frame lỗi chèn tay. R² cao phản ánh mô hình sinh đã biết, không đo được độ nhạy thực.

V2 tách `simulate()` khỏi CLI, seed tái lập, N điều chỉnh được; mặc định 14 nhóm ×30=420 frame. Có water trước/sau và 12 kịch bản: stable, spike một/ba kênh, common-mode, ratio change, chuyển mức do motion, LED drift, ambient tăng ổn định, dark drift, weak, saturation, temp trend.

Thêm noise cộng/phụ thuộc cường độ, tương quan ba kênh, refill offset và ADC quantization theo pga/32768. Dark danh định được đồng bộ 7.5 mV cho mô phỏng, vẫn không coi là offset thực đã đo. Các giá trị raw có thể lượng tử hóa/clipping ADC trong simulator; khác với việc clip A khi tính toán, vốn đã bị bỏ.

Truth về mức I, lỗi, kênh ảnh hưởng và nhóm không ổn định nằm ở sidecar, không đưa vào raw cho detector sử dụng. Mức I tạo độc lập với concentration; không tạo thêm một đường glucose “đẹp” để chấm thuật toán. Những giả định noise vẫn cần thay bằng E0–E4 thật.

CLI từ chối ghi đè raw và sidecar đã có; output v1 không bị trình sinh v2 thay thế.

**Cách thực hiện và thành phần:** simulate() dùng numpy.default_rng và truth sidecar; CLI main() kiểm raw/sidecar tồn tại trước ghi.

**Ưu điểm, nhược điểm và kết luận:** Truth không đưa vào detector; không dùng glucose law giả định để tự chứng minh hệ thống. Noise vẫn là Gaussian/correlation/refill và lỗi có kịch bản, chưa mô hình đủ hấp thụ nước theo nhiệt độ hoặc nhiễu thực không Gaussian.

**Ảnh hưởng, tương thích và rủi ro:** Demo v2 không tái lập bộ 90 raw v1; mặc định N=30, 14 nhóm. So kết quả v1/v2 trên hai bộ mô phỏng khác nhau không phải A/B đánh giá độ chính xác.

**Kiểm chứng:** test_simulation_reproducible_and_truth_separate và lần sinh lại seed 42 trong audit. Đã kiểm tái lập bytes raw/truth, không xác nhận tính thực tế của simulator.

## 18. Benchmark, calibration và migration mới

- `scripts/migrate_v1.py`: mapping đủ mười trường mới theo source_line; validator v2 kiểm tra trước ghi, manifest ghi hash source/mapping/output. Thiếu sample_type/clock/PGA/boot không được tự đoán.
- `scripts/calibrate_noise.py`: thống kê dark/nhóm AIR/WATER_BRACKET, candidate noise model bằng NNLS nếu đủ mức tách biệt; xuất residual và điều kiện. Không tự khóa ngưỡng hay ước lượng đầy đủ refill/session uncertainty.
- `scripts/benchmark_filters.py`: calibration/validation/heldout seed tách biệt, N=10/20/30 và hai điều kiện noise/correlation. Cùng dữ liệu/mask/support cho P0/P1/P2; báo cả trường hợp không đủ hỗ trợ.

Validation tạo simulation_lock có hash config/code/SAP; heldout từ chối code/config/SAP đã đổi. Báo cáo có frame FPR/recall/precision, chỉ tiêu kênh, bias/RMSE I và A mô phỏng, remeasurement và CI có chú thích. Không tự tune trên heldout; không báo PASS khi SAP vẫn chưa có ngưỡng số được duyệt.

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

**Ảnh hưởng, tương thích và rủi ro:** Không có database, migration SQL, HTTP API, Docker, web app, build firmware hoặc CI/CD trong cây source. Output chứa đường dẫn máy/ID phiên nên được ignore; chỉ ba fixture mô phỏng được publish.

**Kiểm chứng:** test_run_immutable_and_cannot_overwrite, test_all_invalid_preserves_quarantine_and_failure_manifest và kiểm hash input/output trong audit. Không có benchmark CPU/RAM hoặc đánh giá an ninh chuyên biệt để khẳng định cải thiện các mặt đó.

## 20. Kiểm thử, xác minh và giới hạn bằng chứng

### 20.1. Môi trường và kết quả thực chạy

Môi trường QA: Python 3.11.7, NumPy 1.26.4, SciPy 1.11.4, Matplotlib 3.9.4, pyserial 3.5. QA v1 sử dụng thêm pandas/scikit-learn đã có trong môi trường; chúng không còn là dependency trực tiếp của v2. `requirements.txt` pin bốn dependency runtime, chưa khóa dependency bắc cầu và chưa có ma trận Python/OS.

Đã thực hiện sau khi dọn repository:

- **48/48 unit test đạt**, chạy bằng `python -m unittest discover -s tests -v`. Chạy thêm cùng 48 test trong tiến trình chặn import pandas/sklearn cũng đạt; không cộng thành 96 test khác nhau. Tiến trình CLI con vẫn dùng môi trường QA có sẵn, nên đây không phải bằng chứng cài đặt sạch hoàn toàn trên máy mới.
- **18 file Python** compile bằng `ast.parse`/`compile` không tạo pyc; **6 JSON** parse được. `load_config()` xác nhận cấu hình hiện hành; columns.json khớp V1/V2/WIRE trong Python. JSON Schema Draft 2020-12 hợp lệ và **420 typed record** demo đều được validator JSON Schema chấp nhận sau parsing.
- `--help` của cả ba entry point và ba script công cụ trả exit 0; `serial_logger.py --list-ports` chạy thành công. Không mở cổng hoặc thu frame thật, không coi việc liệt kê cổng là tích hợp thiết bị.
- Sinh lại seed 42, N=30: bytes raw và truth v2 khớp fixture được giữ. Metadata simulation có thời điểm/môi trường riêng, không đòi mọi metadata byte-identical giữa máy.
- Demo P0 + `--plots` hoàn tất: 420 valid, 0 invalid, 293 KEEP, 127 REJECT; 14 nhóm, 7 ACCEPTED/7 REMEASURE; 203 frame clean và 5 nhóm STANDARD tính được A. 90 frame KEEP còn lại thuộc nhóm phải đo lại. Không dùng tỷ lệ này như kết quả đo glucose hoặc cải thiện so v1 vì bộ mô phỏng khác nhau.
- Validation seeds 1000–1002 và heldout 10000–10002, mỗi split 36 ô tổng hợp. Cả hai **PROVISIONAL_SIMULATION_ONLY**; đã kiểm lock config/code/SAP khớp, input/output hashes khớp. Không có kết luận PASS theo SAP hoặc xếp hạng MA/SG/P0 tốt nhất chung.
- So hash trước/sau đợt dọn: 18 file source/test Python, calibration_config, noise_profile, schemas và ba fixture mô phỏng được giữ nguyên. Chỉ thay dependency và tài liệu/chính sách publish; không sửa thuật toán hoặc thêm test thường trực chỉ để phục vụ dọn file.
- Kiểm tra tài liệu/repository: sáu Markdown có 37 liên kết file nội bộ tồn tại và không trỏ tới file ignored; sáu khối bash hợp lệ cú pháp; 25 hash trong phụ lục khớp file hiện hành; Git diff --check không có lỗi. Các kiểm tra ignore dương/âm xác nhận output/capture/PDF/credential mẫu bị loại còn source/config/schema/demo được giữ. `pip install --dry-run --no-index -r requirements.txt` thành công với package đã cài; chưa phải cài sạch.

### 20.2. Kiểm chứng lại baseline v1

Tạo TemporaryDirectory từ đúng Git blobs v1, chạy pipeline trên raw đã lưu: 90 raw → 80 clean/10 rejected, summary 8 dòng. Header/text của ba CSV khớp; số được đối chiếu với relative tolerance 1e-9, absolute tolerance 1e-10. Hai PNG v1 được tạo nhưng chưa so pixel với ảnh Git; không báo ảnh giống hoàn toàn.

Chạy generator v1 tạo 90 record có toàn bộ giá trị CSV giống raw trong commit. **Bytes khác do CRLF/LF**: baseline có 91 dòng CRLF; file sinh trên Linux dùng LF. Sau chuẩn hóa CRLF thành LF thì bytes khớp. Vì vậy tái lập nội dung đạt, raw SHA-256 chưa chuẩn hóa không trùng. Không biến khác biệt xuống dòng thành lỗi thuật toán. Thư mục chứa source v1 tạm đã tự xóa khi kiểm tra kết thúc.

### 20.3. Bằng chứng cục bộ và phạm vi kiểm tra

Bằng chứng lần này nằm tại `output/repository_audit_20261017T150726Z/`: inventory trước/sau, unit_tests.log, unit_tests_without_legacy_imports.log, v1_result.json/v1_run.log, verification.json, secret_scan.json, demo manifest, validation/heldout và lock. Đây là output cục bộ bị ignore, không phải file bắt buộc phải có khi clone. Không đặt liên kết Markdown tới output không được publish. Muốn có bằng chứng mới, chạy lại các lệnh ở README và giữ output với source/config/SAP của lần chạy đó.

Không có pyproject/setup/package build, frontend, firmware build, database, Docker hoặc CI/CD trong cây làm việc để build/deploy tương ứng. Đã kiểm compile và CLI Python; chưa xây wheel, chưa cài sạch offline/online trên máy khác, chưa chạy CI đa nền tảng. Git diff --check và kiểm liên kết Markdown là kiểm tra tài liệu/repository, không thay unit test hoặc validation thực nghiệm.

## 21. Bảng so sánh trước và sau

| Tiêu chí | Source code cũ | Source code hiện tại | Đánh giá |
|---|---|---|---|
| Chức năng | GATE, Tukey, Hampel+SG, A từng frame, R²/LoB/LOD/LOQ, ratio/NDI, kiểm GroupKFold | Schema/clock chặt, Hampel mask, QC nhóm, P0 mean raw, I0 bracket, A nhóm, shadow, migration/noise/paired benchmark | Kiểm soát phép đo rõ hơn; có giảm chức năng có chủ đích, chưa có dự đoán glucose hoặc LOD thật |
| Kiến trúc | Ba script; pipeline dài, đường dẫn cố định, I/O khi import | CLI và 9 module nir_pipeline, 3 script công cụ, schemas và tests | Phân trách nhiệm/kiểm thử tốt hơn; tăng số hợp đồng và module cần bảo trì |
| Hiệu suất | pandas/groupby/iterrows, xử lý trong RAM | List/dict/NumPy, Theil–Sen, bảng/manifest; vẫn nạp và giữ dữ liệu trong RAM | **Chưa xác minh nhanh hơn hoặc ít RAM hơn**; Theil–Sen tạo độ dốc cặp có thể tốn O(n²) trong nhóm lớn; thiết kế hiện nhắm N nhỏ |
| Bảo mật | Không có secret management hoặc auth; parser lỏng và ghi trước kiểm tra kiểu | Parser số hữu hạn, exact header, config fail-closed; ignore capture/log/credential phổ biến | Tăng kiểm tra đầu vào và giảm publish nhầm; không thêm mã hóa/auth/chữ ký, chưa security audit chuyên biệt |
| Độ ổn định | Clock/append/header chưa chặt; TREND chỉ in; output cố định | Clock/boot/ACK, quarantine, quyết định đo lại, output mới/rỗng, raw giữ nguyên | 48 test đạt trên phần mềm; timeout/STOP/reset thiết bị thật chưa xác minh |
| Khả năng bảo trì | Config có key chưa nối, không có test/dependency manifest trong commit nền | Config validator, test, pin dependency, schema/QC version, tài liệu phân vai | Dễ truy xuất và kiểm hồi quy hơn; khai báo schema/config còn lặp giữa JSON/Python, cần giữ test đồng bộ |
| Khả năng mở rộng | Logic ghép trong script | Module tách và CLI có đường dẫn; công cụ riêng | Thuận lợi thêm chức năng nhưng không phải streaming; hằng CHANNELS/schema và logic vector hiện cố định ba kênh, mở bước sóng cần sửa đồng bộ |
| Khả năng triển khai | Script nguồn không kèm requirements/CI trong commit nền | requirements pin, README lệnh chạy, CLI + giao thức v2 | Có thể chạy lại trong môi trường QA đã kiểm; chưa xác minh cài sạch/CI/firmware v2 trên thiết bị, breaking change với firmware cũ |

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
8. Cài bốn dependency từ requirements, chạy unit test/demo/validation rồi heldout với lock như README. Trước final validation thật: E0–E4, review candidate profile, khóa ngưỡng và SAP; thay phiên bản nếu sửa sau mở test.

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

## 23. Kiểm kê và quyết định dọn repository

### 23.1. Những việc thực hiện trong lượt này

- Hợp nhất bản phân tích untracked tên cũ thành **SOURCE_CODE_CHANGE_ANALYSIS.md**; nội dung cũ đã được đối chiếu, bổ sung API/test/đánh đổi và chỉnh theo source, không giữ hai tài liệu phân tích trùng mục đích.
- Rút README thành điểm vào cài/chạy/tra cứu. Sửa mô tả QC trong thiết kế: chỉ CV có ngưỡng phân tán độc lập; thêm hợp đồng output và phân vai tài liệu. Thêm nhãn lịch sử cho đề xuất gốc, giữ nội dung yêu cầu/E0–E4 để truy nguyên.
- Bỏ pandas khỏi requirements vì không có import pandas/sklearn trong 18 file Python v2; 48 test có import guard vẫn đạt. Giữ NumPy/SciPy/Matplotlib/pyserial đúng phiên bản đã kiểm. Không sửa provenance chỉ để bỏ việc ghi phiên bản pandas có sẵn.
- Mở rộng .gitignore cho output/cache/venv/build artifact/log/data chưa duyệt/credential phổ biến/PDF gốc. Giữ ba fixture demo có vai trò rõ ràng bằng exception cụ thể; không ignore rộng mọi JSON/CSV/PDF của dự án.
- Chuyển `docs/source_comparison_manifest.json`, `docs/validation_results.json`, `docs/validation_tests.log` vào thư mục audit cục bộ nêu ở mục 20.3. Đây là bằng chứng sinh từ source/lần chạy, không được module/test nào đọc; không xóa nội dung hoặc sửa chúng để giả làm bằng chứng mới. Bằng chứng lần này ghi riêng.
- Xóa **18 file pyc** trong bốn thư mục __pycache__ đã xác nhận chỉ chứa bytecode. Chúng không phải source hoặc dữ liệu nghiên cứu và có thể tạo lại. Không xóa `.git`, venv ngoài repo, dữ liệu ngoài workspace, thay đổi nguồn người dùng hoặc file cấu hình quan trọng.

Sáu raw/output v1 dưới đây **đã ở trạng thái D trước lượt này** theo yêu cầu dọn v1 trước đó; tiếp tục giữ deletion, không nhận đó là xóa mới trong lượt này:

- `data/raw_dataset.csv`
- `output/clean_dataset.csv`
- `output/rejected_log.csv`
- `output/sample_summary.csv`
- `output/overlay_before_after.png`
- `output/pipeline_dashboard.png`

Chúng còn trong baseline Git, đã kiểm lại pipeline như mục 20.2. Không khôi phục ZIP v1, check_legacy.py hoặc requirements-legacy.txt đã loại trước đó.

### 23.2. Phân loại A/B/C và ảnh hưởng

**A — giữ để phát triển/chạy/kiểm thử/bảo trì:** toàn bộ 18 file Python, hai config/profile, ba schema/QC registry, requirements, .gitignore, sáu Markdown có vai trò khác nhau và ba file demo gồm raw/truth/metadata. Hai CSV demo là đầu vào/bằng chứng mô phỏng được xét duyệt, được giữ dù có thể sinh lại để CLI mặc định/README dùng ngay và người đọc biết nguồn giả định.

**B — cần quyết định nội dung/publish, chưa xóa:** `Proposal.pdf` và `thuattoan.pdf` chưa tracked ở commit nền và chưa có bản thay thế đầy đủ được xác minh. Đã kiểm metadata/text: chúng là tài liệu gốc có nội dung lịch sử; một tài liệu có thông tin nhận diện cá nhân ở trang đầu. Không chép thông tin đó vào báo cáo. Giữ nguyên bytes cục bộ và ignore khỏi push mặc định. Muốn xóa vĩnh viễn hoặc công bố lại cần xác nhận của chủ dự án và rà soát bản dành cho công bố; lượt này không cần chặn công việc vì không xóa/publish chúng.

Đề xuất gốc cũng được đánh giá B vì có phương án trước triển khai và tên tài liệu không còn trong cây. Quyết định **giữ với nhãn lịch sử** do vẫn chứa thiết kế E0–E4/lý do kỹ thuật chưa bị thay thế đầy đủ. Giữ SAP riêng vì benchmark đọc và băm đúng `docs/SAP-A.md`; không di chuyển, sửa hoặc hợp nhất file này trong lượt dọn.

**C — không đưa vào GitHub mặc định:** output/PNG/CSV/report/manifest/lock/log tái tạo, cache pyc, venv/build/dist, wire logs, mọi capture ngoài bộ demo, credential kiểu .env và PDF gốc nêu trên. Ngoại trừ pyc, dữ liệu/output đang có chỉ được ignore/di chuyển cục bộ; không xóa mù quáng vì chúng có thể chứa bằng chứng hoặc dữ liệu người dùng. Ignore là chính sách publish, không phải sao lưu: raw thật cần nơi lưu nghiên cứu độc lập.

**Kiểm dependency trước quyết định:** imports và tests không đọc ba báo cáo docs đã chuyển; chỉ tài liệu phân tích cũ liên kết tới chúng và liên kết đó đã được thay bằng giải thích bằng chứng cục bộ. README trỏ tên phân tích mới. Source benchmark vẫn trỏ SAP-A hiện hữu; CLI mặc định vẫn tìm được data/raw_v2.csv. Không xóa lockfile hay migration; không có lockfile package/DB được phát hiện để xóa.

### 23.3. Giới hạn .gitignore và kiểm tra thông tin nhạy cảm

Gitignore chỉ ngăn add mặc định file chưa tracked. Nó không bỏ một secret đã commit khỏi lịch sử và không chống `git add -f`, staging nhầm hoặc sao chép ra ngoài. Sáu tracked deletion cũ vẫn hiện trong Git dù đường dẫn nằm dưới output/data ignored; chưa stage hoặc chạy git rm --cached trong lượt này.

Đã quét pattern khóa riêng, access key phổ biến, token GitHub/OpenAI, URL có user:password và phép gán credential trong file làm việc, cùng các blob có thể truy cập từ refs hiện có. Không thấy chuỗi khớp hoặc credential nhúng trong remote URL. Không in giá trị nghi ngờ vào log/báo cáo. Kết quả không chứng minh repository hoàn toàn không có secret hoặc dữ liệu cá nhân; PDF được xét thêm bằng text thay vì chỉ byte pattern. Không thay lịch sử Git vì chưa phát hiện secret đã commit cần xử lý.

Nếu xuất hiện secret thật trong lần rà soát sau: thu hồi/rotate trước, đánh giá commit/ref chứa nó và lập kế hoạch xử lý lịch sử được chủ dự án cho phép; thêm ignore đơn lẻ không đủ. Hiện không có hành động rotate/rewrite nào đã thực hiện.

### 23.4. Cấu trúc dự kiến đưa vào commit

```text
.
├── .gitignore
├── README.md
├── SOURCE_CODE_CHANGE_ANALYSIS.md
├── DE_XUAT_TOI_UU_PIPELINE_NIR.md
├── requirements.txt
├── calibration_config.json
├── noise_profile.json
├── signal_processing.py
├── serial_logger.py
├── generate_fake_data.py
├── nir_pipeline/       # 9 module Python
├── scripts/            # migration, noise characterization, benchmark
├── schemas/            # columns, typed record schema, QC registry
├── tests/              # 3 file, 48 test methods
├── docs/               # thiết kế, firmware contract, SAP-A
└── data/               # chỉ raw_v2.csv + truth.csv + simulation.json
```

Output và hai PDF vẫn tồn tại cục bộ nhưng không thuộc cấu trúc publish trên. Danh sách chi tiết và trạng thái Git nằm ở phụ lục cuối; không suy file untracked đã được lưu an toàn trên GitHub.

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

## 25. Đánh giá tổng thể và trạng thái bàn giao

V2 có giá trị rõ nhất ở kiểm tra đầu vào, phân mức frame/nhóm/phép tính, bảo toàn quan sát gốc và truy xuất bằng hash. Sự cải thiện này được source/test xác nhận; nó không làm tín hiệu ba bước sóng tự trở nên nhạy với glucose. Việc bỏ dự đoán/LOD/NDI và tắt bù nhiệt là thu hẹp phạm vi có chủ đích, có chi phí chuyển đổi consumer v1. Hampel/P0/I0 bracket là thiết kế tham chiếu phù hợp để tiếp tục nghiên cứu chất lượng phép đo, chưa được chứng minh là thuật toán tối ưu thực nghiệm.

Repository đã được phân loại để chuẩn bị commit: source/config/schema/test giữ nguyên, tài liệu hiện hành rõ vai trò, output và dữ liệu chưa duyệt không nằm trong add mặc định, chỉ một bản phân tích tổng hợp. Chưa có file B bị xóa hoặc tự công bố; hai PDF chờ quyết định nếu muốn xóa/công bố lại. **Chưa commit, stage, push hoặc deploy; HEAD/index không đổi.** Sẵn sàng để người dùng review và commit như bản phần mềm nghiên cứu PROVISIONAL, chưa sẵn sàng coi là hệ đo glucose đã được nghiệm thu. Trước push phải xem staging diff và bảo đảm đủ file untracked cần thiết được add; file ignored cục bộ sẽ không có trên clone mới.

Sau thay source/config/SAP: cập nhật tài liệu nếu hành vi đổi, chạy lại test/validation, tạo lock mới rồi heldout đúng version; không sửa manifest cũ cho khớp source mới. Khi có commit v2, cập nhật mốc source hiện tại bằng SHA thật, không dùng HEAD v1 để đại diện code đang sửa.

## 26. Phụ lục: từng file giữ lại và dấu vết source

Phạm vi publish dự kiến có **34 file hiện hữu**: 4 file tracked đã sửa và 30 file mới untracked; sáu file tracked v1 ở trạng thái xóa không nằm trong danh sách hiện hữu. Ký hiệu M = khác baseline tracked, A = mới so với baseline nhưng **chưa được add/commit**. Không có rename đã được Git commit xác nhận.

| File | Trạng thái so baseline | Mục đích giữ |
|---|---|---|
| `.gitignore` | A (untracked) | Phạm vi publish/cache/capture/credential/PDF cục bộ |
| `DE_XUAT_TOI_UU_PIPELINE_NIR.md` | A (untracked) | Yêu cầu lịch sử, lý do thiết kế và E0–E4 |
| `README.md` | A (untracked) | Cài đặt, CLI và điểm vào tài liệu |
| `SOURCE_CODE_CHANGE_ANALYSIS.md` | A (untracked) | Bản phân tích tổng hợp hiện tại, thay tên cũ |
| `calibration_config.json` | M | Cấu hình v2 PROVISIONAL, runner/logger dùng trực tiếp |
| `data/raw_v2.csv` | A (untracked) | Fixture raw mô phỏng 420 record; input CLI mặc định |
| `data/raw_v2.simulation.json` | A (untracked) | Seed/config/raw hash/giả định của fixture |
| `data/raw_v2.truth.csv` | A (untracked) | Truth độc lập cho fixture, không đưa detector |
| `docs/FIRMWARE_CONTRACT.md` | A (untracked) | Giao thức wire/ACK/STOP để triển khai MCU |
| `docs/SAP-A.md` | A (untracked) | Kế hoạch kiểm chứng; benchmark đọc và băm file |
| `docs/THIET_KE_VA_TRIEN_KHAI.md` | A (untracked) | Đặc tả thuật toán/schema/output hiện hành |
| `generate_fake_data.py` | M | CLI simulator và sidecar, không ghi đè |
| `nir_pipeline/__init__.py` | A (untracked) | Version package |
| `nir_pipeline/config.py` | A (untracked) | Shape/range config validator |
| `nir_pipeline/core.py` | A (untracked) | Physical gate, detector, QC/statistics nhóm |
| `nir_pipeline/provenance.py` | A (untracked) | Hash, CSV/JSON, môi trường, thời gian |
| `nir_pipeline/references.py` | A (untracked) | Water bracket, I0, A, uncertainty |
| `nir_pipeline/runner.py` | A (untracked) | Orchestration/output/manifest/plot |
| `nir_pipeline/schema.py` | A (untracked) | CSV parser, RecordValidator, quarantine |
| `nir_pipeline/signals.py` | A (untracked) | Phân đoạn, Hampel, Theil–Sen, lag1, comparators |
| `nir_pipeline/simulation.py` | A (untracked) | Simulator và truth, 12 kịch bản |
| `noise_profile.json` | A (untracked) | Profile giả định được runner băm/kiểm trạng thái |
| `requirements.txt` | A (untracked) | Bốn dependency runtime pin phiên bản |
| `schemas/columns.json` | A (untracked) | Khai báo thứ tự v1/v2/wire |
| `schemas/qc_registry.json` | A (untracked) | Danh mục/version và chính sách cờ QC |
| `schemas/raw_v2.schema.json` | A (untracked) | Schema JSON của typed record v2 |
| `scripts/benchmark_filters.py` | A (untracked) | Simulation paired validation/heldout và lock |
| `scripts/calibrate_noise.py` | A (untracked) | Noise characterization/candidate NNLS |
| `scripts/migrate_v1.py` | A (untracked) | Migration CSV với mapping metadata theo dòng |
| `serial_logger.py` | M | CLI, RequestClient, capture ACK/raw/wire |
| `signal_processing.py` | M | CLI xử lý/validate-only |
| `tests/test_logger.py` | A (untracked) | 4 test mock ACK/capture/STOP/append |
| `tests/test_pipeline.py` | A (untracked) | 35 test schema/config/gate/algorithm/reference/integration |
| `tests/test_tools.py` | A (untracked) | 9 test migration/noise/lock/runner |

Các SHA-256 sau băm nội dung source hiện hành, độc lập với HEAD v1. Không băm chính báo cáo vào chính nó. Khi source được sửa tiếp, bảng này chỉ còn mô tả snapshot của lần audit này.

| File | SHA-256 hiện hành |
|---|---|
| `calibration_config.json` | `13762ffa4f0c8cec150f4f27ca4705b1ee62edb77a6b0d85f7fead0d99cf8304` |
| `docs/SAP-A.md` | `0b24a1d5174596187c97c10c1495eb94a7dc7dbed8c8fa0b0ebf3800d53ada3a` |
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
| `scripts/benchmark_filters.py` | `3ab7bf898f3150f75adeae500350d7ed46467b9bf3ac308949d9f81c23c8529b` |
| `scripts/calibrate_noise.py` | `fc188dd7292fecccaab4d548858ce23da28d8bdcbfa4712f1b01c10b7ee0f2eb` |
| `scripts/migrate_v1.py` | `a96f2cfff6b6f48ccfcfb0097130f99c974e3677b6917e59be725b8e95a6ea89` |
| `serial_logger.py` | `b7262e2046cf9152c65fc19f61f3072ec1241cf5c857e915b3de3c8ce065d058` |
| `signal_processing.py` | `a55438d4c82b1a902e00237793f4e7b41ad5d5223892523ed32433943e0ca539` |
| `tests/test_logger.py` | `8dbdeb6a144e1f1811b568ab44a5a29c602931213c0f2e5140e7ae9642bf9031` |
| `tests/test_pipeline.py` | `4b3d6b0201815af2c88678df6209ba5ec704c28160438a36d7ebf0431b73a8f5` |
| `tests/test_tools.py` | `17021e689df39b7beadb3761f040eac5bc5f4feac61fe685a04db1b747d059e1` |
