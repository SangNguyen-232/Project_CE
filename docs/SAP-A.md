# SAP-A v0.1 — Kế hoạch phân tích trước kiểm thử

Ngày lập: 17/10/2026. Trạng thái: **DRAFT — PROVISIONAL, chờ pilot E0–E4 và thống nhất tiêu chí với người hướng dẫn**. Không có số liệu phần cứng độc lập để khóa ngưỡng hoặc kết luận đạt chuẩn.

## 1. Phạm vi khóa phần mềm

P0 = gate trên raw + trừ dark + Hampel một lượt trên đoạn liên tục + QC nhóm + mean các frame gốc hợp lệ. P1/P2 dùng đúng cùng mặt nạ, đoạn liên tục và cùng vị trí nội bộ đủ hỗ trợ; báo phần không lọc được. Common-mode/ratio/global-edge chỉ cảnh báo, chưa tự loại frame.

`simulation_lock.json` được tạo sau validation ghi SHA-256 config, các module/entry point, commit hiện có và SHA-256 SAP này; heldout kiểm tra lại trước chạy. Commit ID không thay thế hash source đang sửa. Calibration seeds bắt đầu 0, validation 1000, heldout 10000; các dải không được giao nhau. Không tự tìm ngưỡng theo test. Nếu sửa source/config/SAP, tạo version/validation lock mới.

## 2. Chỉ tiêu cần ghi

- False rejection theo kênh/frame trên nhãn sạch ngoài detector; recall loại frame hỏng, precision, chỉ báo shadow tách riêng. Không chấm nhóm trôi kéo dài chỉ bằng recall frame.
- Số frame gốc hợp lệ, tỷ lệ nhóm yêu cầu đo lại và số nhóm độc lập. Một nhóm không ổn định không được làm mượt để chuyển thành ACCEPTED.
- Bias/MAE/RMSE cường độ với mV; A với AU khi có truth/phép tham chiếu thích hợp. Báo cả sai số chẩn đoán ở nhóm không được chấp nhận và sai số của tập chấp nhận, kèm tỷ lệ thiếu kết quả; không chọn chỉ tập đẹp.
- Độ lặp frame, refill, mẻ, phiên tách riêng. CI và đơn vị quan sát phải được ghi. Wilson trên frame chỉ là mô tả khi frame có tương quan; CI kết luận thực nghiệm phải dùng nhóm độc lập/cluster phù hợp.
- So sánh P0/P1/P2 trên cùng support và báo eligible groups/positions. Không dùng CV sau lọc hoặc sai số raw–filtered làm ground truth.

## 3. Ngưỡng nghiệm thu số

**Chưa khóa.** Các đề nghị FPR ≤5%, recall ≥95%, sai lệch ≤1/3 σ_refill chỉ là ứng viên; không dùng chúng để báo PASS mặc định. So sánh mV với σ_refill mV, AU với σ_refill,A AU. Không tự chuyển offset dark thành độ lệch chuẩn noise.

Người hướng dẫn/nhóm thực nghiệm cần chốt ngân sách sai số, số refill/phiên độc lập, CI mục tiêu và hành động khi thất bại sau pilot. Bổ sung bằng chứng tham số từng kênh, miền tín hiệu và cấu hình quang trước final test.

## 4. Những việc chưa thể xác nhận bằng phần mềm

Firmware timing/PGA/địa chỉ/STOP, noise profile thật, alpha nhiệt, chính sách loại tự động common-mode/ratio, nội suy I0 thực tế và final validation trên mẫu pha/phiên độc lập. `noise_profile.json` hiện có nhãn PENDING_REAL_E0_E4. Chạy benchmark mô phỏng không thay đổi trạng thái này.

## 5. Khi thử nghiệm thất bại

Lưu raw, manifest và báo cáo thất bại. Sửa thuật toán ở phiên bản tiếp theo, dùng validation riêng rồi một heldout mới; không điều chỉnh sau khi đọc test và gọi cùng test là xác nhận cuối. P0 giữ mặc định cho đến khi có bằng chứng độc lập hỗ trợ thay thế.
