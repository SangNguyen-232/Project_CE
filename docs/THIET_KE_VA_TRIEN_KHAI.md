# Thiết kế và triển khai pipeline NIR v2

Cập nhật 17/10/2026. Đây là mô tả source hiện hành; source v1 được tra cứu trong lịch sử GitHub. Căn cứ yêu cầu: `DE_XUAT_TOI_UU_PIPELINE_NIR.md`. Phần mềm chưa được hiệu chuẩn hoặc kiểm chứng trên thiết bị thật.

## 1. Phạm vi, kiến trúc và trạng thái

Giai đoạn 1 đo truyền qua cuvette nước cất/dung dịch glucose bằng 850/940/≈1050 nm. P0 ưu tiên chất lượng phép đo và suy luận ở cấp nhóm mẫu; chưa dự đoán glucose, chưa đo trên người và chưa tính LOD/LOQ thực nghiệm.

Luồng hiện hành: validate schema/clock → gate trên raw và trừ dark → Hampel một lượt trên đoạn liên tục → detector ba kênh shadow → QC nhóm → mean frame gốc hợp lệ → lựa chọn bracket nước cất → A cấp nhóm. Nhóm REMEASURE không vào clean_dataset. P1/P2 là đối chứng, không được dùng để đổi trạng thái nhóm.

`status=PROVISIONAL`, hardware `verified=false`, noise profile `PENDING_REAL_E0_E4`; các số config chỉ là giả thuyết thử nghiệm. Thay JSON thành CALIBRATED đòi hardware verified và profile EMPIRICAL cùng config_version, nhưng vẫn không đồng nghĩa đã đạt final validation. Chạy real pilot với cấu hình thử phải ghi rõ `--allow-provisional`.

## 2. Cấu trúc source

- `signal_processing.py`: argparse, logging, gọi runner; hỗ trợ validate-only v1/v2.
- `nir_pipeline/schema.py`: header, lexical/typed validation, UTC, sample metadata, stateful order/boot validation.
- `nir_pipeline/config.py`: schema config chính xác, kiểm tra đơn vị/ràng buộc, không fallback âm thầm.
- `nir_pipeline/core.py`: gate, detector, QC nhóm và thống kê raw.
- `nir_pipeline/signals.py`: phân đoạn, Hampel, Theil–Sen, lag-1 và P0/P1/P2 cùng support.
- `nir_pipeline/references.py`: lựa chọn bracket, I0, A và uncertainty có điều kiện.
- `nir_pipeline/runner.py`, `provenance.py`: ghi CSV/JSON/ảnh và manifest/hash.
- `nir_pipeline/simulation.py`, `generate_fake_data.py`: giả lập có truth riêng, không mô hình hóa hiệu ứng glucose đã hiệu chuẩn.
- `serial_logger.py`: protocol v2 có ACK, bảo toàn giờ thiết bị, validate trước ghi.
- `scripts/`: migration có metadata, đặc trưng noise và benchmark tách seed.
- `tests/`: kiểm thử schema, thuật toán, tham chiếu, logger giả lập và công cụ.

Import các module/entry point không tự nạp file, tạo output, in log hoặc chạy pipeline.

## 3. Schema v1/v2 và clock

Nguồn máy đọc: `schemas/columns.json`, `schemas/raw_v2.schema.json`. JSON Schema mô tả bản ghi sau chuyển kiểu; validator Python bổ sung thứ tự CSV, kiểu nguyên ở dạng lexical, số hữu hạn, giờ UTC và ràng buộc nhiều bản ghi.

V1 gồm đúng 24 trường. V2 giữ chúng đúng thứ tự rồi thêm:

1. schema_version, giá trị chuỗi `2`.
2. config_version.
3. fw_version.
4. sample_type: AIR, WATER_BRACKET hoặc STANDARD.
5. cuvette_id.
6. run_order: số nguyên không âm tăng nghiêm ngặt trong session+boot.
7. pga_mv: biên độ một phía 2048 hoặc 4096 mV.
8. dev_ts_ms: số nguyên không âm <=2^63−1, tăng nghiêm ngặt trong boot.
9. boot_id: đổi sau reset; không quay về ID cũ trong cùng session.
10. host_received_at_utc: ISO 8601 có UTC offset bằng 0.

Host CSV có 34 cột. Firmware wire gửi 33 cột đầu; logger append thời gian nhận UTC. Timestamp v1 được giữ nguyên, không dùng thay dev_ts_ms trong phân tích thời gian.

Header và số cột phải khớp chính xác version. CSV mỗi dòng là một frame, không có newline bên trong giá trị. NaN/Inf/sai kiểu/âm ở số nguyên metadata bị quarantine; điện áp âm được giữ để GATE nhận diện WEAK_SIGNAL. Mọi raw input được giữ nguyên, không tự sort hoặc sửa clock. ORDER_GAP là cảnh báo; gap làm đứt cửa sổ lọc. Clock đảo và duplicate order bị quarantine.

Sample_id không được dùng lại với phiên/boot/mẻ/type/cuvette/PGA/config/fw/gain/integration khác. Khi cùng sample xuất hiện lại sau nhóm khác, phần lõi tạo acquisition group mới theo lần bắt đầu, không nối chuỗi. Bộ ba kênh được xét đồng bộ; một kênh REJECT thì loại cả frame khỏi thống kê vector.

V1 chỉ được đọc khi chỉ định version 1 để validate. Migration đòi mapping đủ mười trường theo từng source_line; không suy sample_type từ concentration hoặc bịa dev_ts_ms/boot/PGA.

## 4. Physical GATE

Với mỗi λ: `D=(D_pre+D_post)/2`, `I=S_on-D`. Giữ S_on/pre/post và xuất thêm D/I. So bão hòa trên S_on trước trừ nền. Các điều kiện hiện hành:

- SATURATION khi S_on > saturation_mv hoặc bất kỳ điện áp raw đạt/vượt pga_mv.
- INVALID_OPTICAL khi dark-pre/post âm.
- WEAK_SIGNAL khi I<=0 hoặc I<weak_min_mv riêng kênh.
- DARK_DRIFT khi |D_post−D_pre|>dark_drift_mv.
- DARK_EXCESS khi D−dark_baseline_mv>dark_excess_mv.
- SENSOR_FAULT khi TMP117/TSL2591 status khác OK; lux âm cũng là lỗi.
- TEMP_STALE khi age>max_age_ms; TEMP_OUT_OF_RANGE khi ngoài min/max hoặc lệch reference quá tolerance.
- AMBIENT_EXCESS khi CH0/CH1 vượt baseline quá ngưỡng hoặc lux>max_lux; CH0/CH1 đạt saturation_counts bị SATURATION.
- CONFIG_MISMATCH khi PGA/config_version/gain/integration không khớp config.

Các dấu `>`/`<` cố định: bằng đúng ngưỡng yếu/bão hòa phần mềm/drift/ambient vẫn qua điều kiện đó; I<=0 và raw>=PGA là ngoại lệ đã nêu. Bộ test kiểm tra cả giá trị bằng giới hạn. Không lấy lux trừ mV, không dùng ngưỡng nước cất để loại tín hiệu thấp và không dùng concentration trong gate.

Giá trị thử: I_min=5 mV/kênh; saturation=1900 mV; dark baseline=7.5 mV; excess/drift=3 mV; TMP117 25±1 °C, age<=1000 ms; profile chưa thực nghiệm. PGA khai báo mới 2048 mV để thống nhất phương án đề cương, **không xác nhận firmware thật đã dùng PGA này**.

## 5. Hampel và detector ba kênh

Hampel chỉ có full context khi đủ cửa sổ đối xứng trong đoạn gate-valid với run_order liên tiếp và cadence phù hợp. Không padding, không nén gap, không làm nhiều lượt:

`median=m; scale=max(1.4826*MAD, noise_floor_mv); spike nếu |I−m|>k*scale`.

Tham số khởi đầu w=5, k=3, floor=0.5 mV. Floor khác offset dark và khác mô hình sigma(I)=sqrt(sigma0²+(rho*I)²). Sau phát hiện SPIKE_CH, loại nguyên frame; không thay bằng median cho mean/SD hoặc n_valid.

Biên thiếu context giữ INSUFFICIENT_CONTEXT. MAD toàn nhóm có thể gắn GLOBAL_OUTLIER_CANDIDATE ở biên, nhưng không tự loại frame/nhóm. Tỷ lệ full context quá thấp có thể làm QC nhóm yêu cầu đo lại, theo ngưỡng độc lập.

Common-mode dùng trung bình log I trừ trung vị log từng kênh. Ratio dùng log(I850/I940) và log(I1050/I940). Log chỉ được tính trên gate-valid I>0, không clip.

Source tính thêm common_mode_z và khoảng cách Mahalanobis của ratio. Scale log robust theo median/MAD và floor theo cường độ; covariance dùng tương quan từ residual đã chặn, shrinkage 0.8*corr+0.2*identity. Đây là ước lượng thiết kế tạm, chưa covariance profile thực nghiệm. Cờ xuất khi vượt cả ngưỡng log và hệ số chuẩn hóa; k_common=3.5, k_ratio=4 là thử nghiệm. Hai detector chỉ shadow warning; config từ chối policy reject.

Hệ số nhân chung ổn định từ đầu cả nhóm có thể không bị detector nội nhóm phát hiện; tỷ số không nhìn thấy hệ số nhân chung tuyệt đối. Spike kéo dài/multiple contamination có thể làm median/MAD mất tác dụng. Không nhận diện chắc rung tay/bọt khí chỉ từ các cờ này.

## 6. QC nhóm và P0

Group là một loạt cùng session/boot/sample liên tục. n_raw gồm record parse hợp lệ và record lỗi có đủ identity hint gắn được về nhóm. Dòng hỏng không có identity đáng tin chỉ nằm trong invalid_records; không tự gán cho mẫu. Nếu mẫu được thu ở nhiều loạt, cần xem log invalid cùng manifest để truy xuất.

n_valid là frame gốc không có reject reason sau gate/Hampel. `reject_fraction=(n_raw−n_valid)/n_raw`.

Nhóm REMEASURE nếu n_valid<min_valid, reject_fraction>max_reject_fraction, full-context coverage<min_context_coverage, có invalid record gắn được, CV vượt max_cv_percent, TREND hoặc TEMP_TREND. SD được xuất để mô tả, chưa có ngưỡng SD độc lập trong source. Tham số thử min_valid=8, r_max=0.2, coverage_min=0.5, CV_max=2%, trend_max=2%, nhiệt_slope_max=0.05 °C/s.

Theil–Sen theo dev_ts_ms và chênh median đầu/cuối đánh giá thay đổi kéo dài trên nhánh chưa làm mượt. Không trừ trend để chuyển REMEASURE thành ACCEPTED. Frame KEEP thuộc nhóm REMEASURE giữ trong frame_qc, bị loại khỏi clean_dataset.

P0 là mean các I gốc hợp lệ, xuất thêm SD(ddof=1), median, MAD, CV, lag-1 và context. CV để trống khi mean quá thấp. SD/sqrt(n) chỉ được xuất như `u_repeat_conditional_mv` khi đủ điểm, cadence liên tục và kiểm tra lag-1 không vượt ngưỡng. Kiểm tra này **không chứng minh độc lập**; cờ uncertainty ghi rõ IID approximation hoặc independence not established. Không coi SE là sai số đầy đủ của refill/pha mẫu/phiên.

## 7. Nước cất, A và uncertainty

Chỉ sample_type=WATER_BRACKET được dùng làm tham chiếu. STANDARD dù concentration=0 vẫn là STANDARD; AIR không vào tham chiếu. Chọn bracket gần nhất trước và sau theo thời gian, cùng session/boot/PGA/config/fw/gain/integration. Không bỏ qua bracket gần nhất bị lỗi để âm thầm chọn bracket xa hơn.

Cần cả hai bracket ACCEPTED, khoảng cách<=max_gap_ms, mức trôi I0<=max_drift_fraction và interpolation_enabled. Mặc định interpolation chỉ là thử nghiệm có cờ trạng thái PROVISIONAL; chưa chứng minh nội suy phù hợp thiết bị thật. Nếu disable thì A không được tính, không tự dùng I0 toàn tập hoặc chỉ một phía.

I0 nội suy tuyến tính từ mean raw hợp lệ của hai bracket. `A=-log10(mean_I/I0)`. Thiếu/mất ổn định tham chiếu → REFERENCE_MISSING/REFERENCE_UNSTABLE; I<=0 hoặc I0<=0 → không có A. A âm hợp lệ về toán học được giữ, không clip/ép 0. Mẫu không đạt QC không có A được chấp nhận.

Uncertainty có điều kiện gồm u_repeat và hai uncertainty bracket, thêm phần mô hình nội suy theo config; lan truyền `u(A)=sqrt((uI/I)^2+(uI0/I0)^2)/ln(10)` khi đủ giá trị. Nếu thiếu điều kiện độc lập thì để trống, không thay bằng 0. Covariance do tham chiếu dùng chung, refill và session chưa được định lượng; mọi kết quả uncertainty được ghi rõ phạm vi hạn chế.

## 8. Đối chứng MA/SG và benchmark

P1=MA, P2=SG chỉ chạy trên đoạn frame gốc KEEP liên tiếp, thời gian đều theo cadence/tolerance. Chỉ xuất vị trí nội bộ có đầy đủ hỗ trợ của cả hai cửa sổ; P0 đối chứng dùng cùng vị trí. Các endpoint không so sánh được bị bỏ khỏi comparator_points, không bịa quan sát thay thế. Đầu ra chính P0 full valid mean vẫn tách riêng.

Cấu hình thử MA w=3, SG w=5 bậc 2. Không notch 50 Hz trên chuỗi frame 2 Hz; chưa có firmware chứng minh triệt nhiễu 50 Hz trong pha ADC. Không thêm Kalman/wavelet/LMS hoặc làm mượt để che nhóm không ổn định.

Benchmark N=10/20/30, hai điều kiện noise_scale/correlation, seed riêng theo split. Mỗi nhánh dùng cùng dữ liệu/mask/support. Báo FPR/recall/precision frame và theo kênh, bias/RMSE mV, A-error AU có truth mô phỏng, tỷ lệ đo lại, eligible groups và CI có giới hạn rõ. Các lỗi trôi nhóm không được đánh đồng với lỗi xung cấp frame.

Validation tạo lock config/source/SAP; heldout kiểm tra trước chạy. Không có tự tối ưu ngưỡng bằng heldout và không có PASS theo ngưỡng SAP chưa duyệt. Mọi báo cáo hiện là PROVISIONAL_SIMULATION_ONLY. Xem [SAP-A](SAP-A.md). Dải seed tách biệt ở các lệnh --trials 3 được kiểm chứng; script chưa chặn trials lớn làm giao nhau các dải seed. Giới hạn chỉ tiêu A trong benchmark được nêu ở [phân tích source](../SOURCE_CODE_CHANGE_ANALYSIS.md).

## 9. Hiệu chuẩn và giới hạn trước dữ liệu thật

scripts/calibrate_noise.py chỉ đặc trưng AIR/WATER_BRACKET; không tạo config CALIBRATED. Báo dark/group statistics, khớp variance bằng NNLS khi đủ ba mức tín hiệu tách biệt; lưu residual và miền tín hiệu. Mô hình sqrt(sigma0²+(rho*I)²) là ứng viên; không ép khi thiếu dữ liệu. Refill/session uncertainty để trống đến khi có thiết kế thực nghiệm phù hợp, không lấy SD giữa mức tín hiệu khác nhau làm sigma_refill.

Cần thực hiện E0 ADC/dark/PGA, E1 refills độc lập, E2 mức tín hiệu, E3 warm-up/drift/brackets, E4 lỗi có nhãn ngoài detector. Công cụ noise hiện chưa tự chia/ước lượng mọi thành phần covariance, refill, session hoặc kiểm định goodness-of-fit; đây là phần phải hoàn thiện bằng pilot.

Giới hạn còn lại: chưa có source firmware/ACK trên thiết bị thật; dT/dt và cadence cần clock thật đáng tin; ngưỡng thống kê chưa khóa; noise profile giả định; không alpha nhiệt; chưa validation độc lập; không khẳng định LOD/LOQ hay quan hệ glucose. Cấu hình loại nhầm/remeasure cao có thể xuất hiện trong benchmark và phải được báo, không che đi bằng đổi test.

## 10. Tài liệu lịch sử và tài liệu nghiên cứu

Code/config/data/output v1 nằm tại [commit lịch sử trên GitHub](https://github.com/SangNguyen-232/Project_CE/tree/09b0351d8aece8bcabc0575402d59f87d86e3a4f). Không giữ ZIP hoặc công cụ chạy lại v1 trong bản hiện hành. Mốc 90 raw → 80 clean/10 reject chỉ là kết quả lịch sử, không áp dụng P0 v2.

Proposal.pdf và thuattoan.pdf được giữ nguyên cục bộ và được .gitignore loại khỏi phạm vi push mặc định; chúng chưa được theo dõi ở commit nền. Các điểm không dùng làm mô tả v2: nhóm ngoại lai theo nồng độ trong mã giả, I0 mô tả theo phiên nhưng code v1 dùng global, kết luận dải glucose từ mô phỏng, tuyên bố hoàn chỉnh 50 Hz/nền tuyệt đối, PGA ±4.096 V so với phương án ±2.048 V, TMP117 0x48 trong hình so với 0x49 trong bảng. Việc giữ tài liệu gốc không xác nhận các khẳng định đó.

Các nguồn đã tra cứu ở lần chốt thuật toán:

- Khadem et al. 2024, benchmark CMA/SG/MSC trên phổ glucose NIR/MIR: [bài gốc](https://pmc.ncbi.nlm.nih.gov/articles/PMC11108977/). Chỉ hỗ trợ danh sách ứng viên, không chứng minh SG trên frame lặp là tối ưu.
- Pearson et al. 2016, [Generalized Hampel Filters](https://link.springer.com/article/10.1186/s13634-016-0383-6): khử xung và giới hạn phụ thuộc mục tiêu.
- Savitzky & Golay 1964, [DOI](https://pubs.acs.org/doi/10.1021/ac60214a047), cùng [API SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.savgol_filter.html): nguyên lý/triển khai SG. Chưa truy cập toàn văn trả phí ACS.
- Schmid et al. 2022, [giới hạn đáp ứng/biên SG](https://pmc.ncbi.nlm.nih.gov/articles/PMC9026279/).
- [NIST outliers](https://itl.nist.gov/div898/handbook/eda/section3/eda35h.htm): MAD/modified Z và ngoại lai tiềm năng.
- [TI AFE4490](https://www.ti.com/lit/ds/symlink/afe4490.pdf): nguyên lý pha ambient; không đồng nhất với chức năng đã có của phần cứng dự án.
- [Nghiên cứu validity của dữ liệu NIR](https://pmc.ncbi.nlm.nih.gov/articles/PMC3675860/): kiểm soát nhiệt/thứ tự đo/tham chiếu.

## 11. Đầu ra, cấu hình và trách nhiệm tài liệu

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

Schema/cờ máy đọc được giữ tại [columns.json](../schemas/columns.json), [raw_v2.schema.json](../schemas/raw_v2.schema.json), [qc_registry.json](../schemas/qc_registry.json). Chúng là đặc tả khai báo; validator Python mới thực thi parsing và ràng buộc trạng thái. JSON Schema không thay thế các kiểm tra clock/order nhiều dòng.

[calibration_config.json](../calibration_config.json) là nguồn giá trị tham số hiện hành, [config.py](../nir_pipeline/config.py) kiểm tra cấu trúc/miền giá trị. Những con số trong tài liệu này mô tả cấu hình thử tại lần rà soát, không phải kết quả hiệu chuẩn. [noise_profile.json](../noise_profile.json) là khai báo giả định, chưa phải profile thực nghiệm.

Lệnh cài đặt/chạy thường dùng chỉ duy trì ở [README](../README.md). Chi tiết giao thức chỉ duy trì ở [firmware contract](FIRMWARE_CONTRACT.md), tiêu chí/quy tắc kiểm chứng ở [SAP-A](SAP-A.md), lịch sử và đánh đổi ở [phân tích source](../SOURCE_CODE_CHANGE_ANALYSIS.md). Không sao chép các hướng dẫn đó thành nhiều bản độc lập.
