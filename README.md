# Pipeline NIR–glucose in-vitro v2

Python xử lý tín hiệu cuvette 850/940/≈1050 nm từ ESP32-S3, OPT101/ADS1115 và TMP117/TSL2591. Nhánh chính P0: validate raw → GATE/trừ dark → Hampel một lượt → QC nhóm → mean frame gốc hợp lệ → I0/A từ nước cất trước/sau. MA/SG là đối chứng.

**Trạng thái:** cấu hình PROVISIONAL; hardware UNVERIFIED; noise profile PENDING_REAL_E0_E4. Chưa có firmware MCU hoặc dữ liệu pilot thật trong repository. ACCEPTED là quyết định phần mềm theo cấu hình thử, chưa xác nhận khả năng đo glucose.

## Tài liệu

- [Thiết kế hiện hành](docs/THIET_KE_VA_TRIEN_KHAI.md): schema, thuật toán, đầu ra, cấu hình và giới hạn.
- [Phân tích thay đổi source và repository](SOURCE_CODE_CHANGE_ANALYSIS.md): mốc Git, trước/sau, đánh đổi, kiểm thử, dọn dẹp và việc còn lại; thay thế bản so sánh v1–v2 trước đây.
- [Hợp đồng firmware–logger](docs/FIRMWARE_CONTRACT.md): ACK, wire, clock, đơn vị và STOP.
- [SAP-A](docs/SAP-A.md): kế hoạch đánh giá có version, chưa khóa ngưỡng nghiệm thu.
- [Đề xuất gốc](DE_XUAT_TOI_UU_PIPELINE_NIR.md): yêu cầu lịch sử và kế hoạch E0–E4; không phải đặc tả source hiện hành.

## Cài đặt

Môi trường kiểm chứng: Python 3.11.7. Chạy từ thư mục gốc:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Bốn dependency trực tiếp được pin; chưa có lockfile toàn bộ dependency bắc cầu. Source v2 không yêu cầu pandas/scikit-learn; provenance vẫn ghi phiên bản pandas nếu môi trường có cài sẵn.

## Demo

Ba file `data/raw_v2.csv`, `data/raw_v2.truth.csv`, `data/raw_v2.simulation.json` là ví dụ mô phỏng được giữ trong Git. Chạy bộ có sẵn hoặc tạo dữ liệu mới:

```bash
python signal_processing.py --input data/raw_v2.csv --output output/demo --data-source simulation --plots
python generate_fake_data.py --output data/local/demo_new.csv --n 30 --seed 42
python signal_processing.py --input data/local/demo_new.csv --output output/demo_new --data-source simulation --plots
```

Mỗi thư mục output phải mới/rỗng; simulator không ghi đè raw hoặc sidecar. Mức I mô phỏng độc lập với concentration, không chứng minh độ nhạy glucose. Chi tiết các CSV/JSON đầu ra nằm trong tài liệu thiết kế.

## Kiểm thử và benchmark

```bash
python -m unittest discover -s tests -v
python scripts/benchmark_filters.py --split validation --output output/validation --trials 3
python scripts/benchmark_filters.py --split heldout --output output/heldout --trials 3 --lock output/validation/simulation_lock.json
```

Lock kiểm tra code/config/SAP trước heldout. Dùng `--trials 3` như trên để giữ các dải seed đã kiểm chứng tách biệt; giới hạn seed và chỉ tiêu A chưa hoàn thiện được nêu trong phân tích source. Benchmark mang trạng thái PROVISIONAL_SIMULATION_ONLY, không xác nhận đạt SAP hoặc validation phần cứng.

## Thu và xử lý pilot thật

Firmware phải triển khai hợp đồng v2 trước khi dùng logger mới; cổng và metadata mẫu bắt buộc:

```bash
python serial_logger.py --list-ports
python serial_logger.py --port /dev/ttyACM0 --session SESS_01 --batch BATCH_A \
  --sample WATER_PRE_01 --sample-type WATER_BRACKET --cuvette C01 --conc 0 \
  --reps 30 --interval 500 --output data/local/real_raw_v2.csv
python signal_processing.py --input data/local/real_raw_v2.csv --output output/pilot_01 \
  --data-source real --allow-provisional --plots
python scripts/calibrate_noise.py --input data/local/pilot_water.csv --source real --output output/noise_candidate.json
```

`--allow-provisional` cho phép nghiên cứu pilot, không làm kết quả trở thành đã hiệu chuẩn. Công cụ noise tạo profile ứng viên từ AIR/WATER_BRACKET; không tự khóa ngưỡng. Migration v1 cần mapping đầy đủ theo dòng, xem phân tích source.

## Phạm vi đưa lên GitHub

`.gitignore` loại `output/`, cache, môi trường ảo, log, credential phổ biến và mọi dữ liệu trong `data/` trừ ba file demo đã xét. Raw thật, wire log và bằng chứng chạy giữ cục bộ; sao lưu dữ liệu nghiên cứu vào nơi được quản lý riêng. Tránh `git add -f` với dữ liệu chưa được rà soát. Ignore không bảo vệ file đã từng được theo dõi; kiểm tra `git diff --cached` trước commit.

`Proposal.pdf` và `thuattoan.pdf` là tài liệu gốc chưa được theo dõi ở commit nền, giữ cục bộ và được ignore. Source/raw/output v1 tra cứu tại [commit 09b0351](https://github.com/SangNguyen-232/Project_CE/tree/09b0351d8aece8bcabc0575402d59f87d86e3a4f); không kèm bản sao source cũ. Không dùng PDF cũ làm mô tả v2.
