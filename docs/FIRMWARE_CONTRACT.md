# Hợp đồng firmware–logger v2

Ngày 17/10/2026. Đây là hợp đồng đã triển khai phía Python và kiểm thử bằng firmware giả lập trong `tests/test_logger.py`; chưa có source MCU trong dự án và chưa xác nhận chạy trên thiết bị thật.

## 1. Dòng lệnh và ACK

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

## 2. Schema

Nguồn máy đọc: `schemas/columns.json`. File raw trên host có **34 cột**, theo đúng thứ tự 24 trường v1 + `schema_version,config_version,fw_version,sample_type,cuvette_id,run_order,pga_mv,dev_ts_ms,boot_id,host_received_at_utc`.

Firmware gửi đúng **33 cột đầu**, gồm boot_id; host append UTC ISO 8601 vào cột 34. Header wire cũng phải đúng 33 cột. Logger không nhận lặng lẽ v1, JSON hoặc bản ghi thừa/thiếu cột. Không chứa newline bên trong giá trị; dùng số thập phân với dấu chấm, không dấu phân cách hàng nghìn. Trường số nguyên không gửi `1.0`.

Firmware giữ nguyên timestamp thiết bị ở cột v1; không dùng nó làm clock khoa học chính. `dev_ts_ms` là số nguyên không âm <=2^63−1, tăng nghiêm ngặt cùng run_order trong từng session+boot. Boot ID phải mới sau reset; không tái sử dụng ID cũ. Timestamp host có thể trùng; nó không thay thế thời điểm ADC.

Sample_type và metadata nguồn mẫu đến từ kế hoạch người vận hành đã ACK, không suy ra từ nồng độ hoặc tín hiệu. Sample_id nhận diện một mẫu vật lý, cuvette_id nhận diện vật chứa. Đổi mẫu/phiên/boot/cấu hình phải dùng định danh nhất quán; logger hiện thu một nhóm theo kế hoạch mỗi lệnh gọi.

## 3. Phép đo và đơn vị

LED bật tuần tự, chỉ một LED mỗi pha. Dark-pre/ON/dark-post cần bao quanh từng xung tương ứng; chờ ổn định và hoàn tất ADC trước đọc. Các điện áp gửi bằng mV theo PGA thực (2048 hoặc 4096 là biên một phía); Python không nhận raw ADC counts tại cột điện áp.

Ghi riêng TMP117 temp/status/age và TSL2591 CH0/CH1/lux/gain/integration/status. Schema hiện chưa có tuổi dữ liệu TSL2591; firmware phải phản ánh stale vào status khác OK. Ghi nguồn LED current, ADC data rate và hardware revision thực vào cấu hình/manifest; thay config_version khi đổi cấu hình quang. Các giá trị hardware mặc định hiện là giả định chưa xác nhận.

Theo đề cương, I²C GPIO11/12, LED GPIO21/47/48, ADS1115 0x48 và TMP117 0x49 để tránh trùng; kiểm tra pinout/schematic trước áp dụng. Hình 1 Proposal còn ghi TMP117 0x48 nên không được dùng đơn lẻ để đấu dây.

## 4. Phía logger

Bắt buộc chỉ định cổng, session, batch, sample, sample-type, cuvette và nồng độ. Logger kiểm tra header file nối tiếp, xác thực metadata frame với kế hoạch đã ACK rồi kiểm tra kiểu/clock/identity. Chỉ ghi frame hợp lệ; bản ghi lỗi vào sidecar invalid_records, toàn bộ bytes nhận vào `.wire.bin`.

Mặc định dừng sau N frame hợp lệ đã ghi; `--continuous` cho chế độ liên tục. Có timeout ACK và timeout không nhận được frame hợp lệ. Header sai, ACK lỗi hoặc mất đồng bộ là lỗi giao thức; không giả lập firmware đã hỗ trợ tính năng.
