# Danh mục nguồn và vai trò bằng chứng

Các registry JSON chứa URL chính xác, loại nguồn, revision/phần đã kiểm tra, nội dung được sử dụng và giới hạn. Ngày xác minh 30/10/2026. Không xem metadata ứng viên là dữ liệu đã đưa vào mô hình.

## 1. Datasheet chính thức

- [TSAL6200 — Vishay 81010](https://www.vishay.com/docs/81010/tsal6200.pdf): nguồn 940 nm và đặc tính điện/quang theo điều kiện thử.
- [VSLY5850 — Vishay 83160](https://www.vishay.com/docs/83160/vsly5850.pdf): nguồn 850 nm, góc ±3° và phổ hữu hạn.
- [OPT101 — Texas Instruments](https://www.ti.com/lit/ds/symlink/opt101.pdf): TIA, đáp ứng phổ, offset, headroom, băng thông và điện nguồn.
- [ADS1115 — Texas Instruments](https://www.ti.com/lit/ds/symlink/ads1115.pdf): signed ADC, PGA, LSB, tốc độ, dải input và nguồn.
- [TMP117 — Texas Instruments](https://www.ti.com/lit/ds/symlink/tmp117.pdf): độ chính xác theo vùng nhiệt, độ phân giải và chế độ nguồn.
- [TSL2591 — ams OSRAM DS000338](https://look.ams-osram.com/m/c901de8e97608f8/original/TSL2591-DS000338.pdf): kênh quang, tích phân và đặc tính điện.
- [ESP32-S3 — Espressif](https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf): CPU/FPU/SRAM, clock và các chế độ nguồn; chưa phải số RAM còn lại trên board.
- [Yolo UNO — OhStem](https://ohstem.vn/san-pham/yolo-uno/): board gốc, thông tin Flash chưa nhất quán; cần xác minh revision/pinout.

Hai mã LED≈1050 nm và MOSFET chưa được Proposal chốt nên không có datasheet tương ứng duy nhất. Phân tích đầy đủ và sai khác Proposal nằm ở [HARDWARE.md](HARDWARE.md); dữ liệu máy đọc ở [hardware_sources.json](../data/provenance/hardware_sources.json). Các tài liệu về cảm biến dự phòng được Proposal dẫn không được coi là linh kiện đã chọn.

## 2. Dataset và nghiên cứu gốc

- [Fuglerud, Aqueous glucose measured by NIR spectroscopy — DataverseNO V2.1](https://doi.org/10.18710/NSHFAK): **nguồn mẫu thực thi**, CC0, ba file đã tải và đối chiếu checksum.
- [Fuglerud và cộng sự, Journal of Biophotonics 2021, e202000450](https://onlinelibrary.wiley.com/doi/full/10.1002/jbio.202000450): bài báo gốc, điều kiện chuẩn bị mẫu/thiết bị/chất gây nhiễu. Không nhập sai số toàn phổ của bài báo làm sai số ba kênh.
- [Davison, Lancaster researchdata/666](https://research.lancaster-university.uk/en/datasets/development-and-optimisation-of-a-near-infrared-spectroscopic-sys/): ứng viên đã xem metadata và danh sách `.opju`, chưa giải mã số liệu để sử dụng.
- [Yao và cộng sự, Cambridge CAM.110905](https://www.repository.cam.ac.uk/items/8e00a93c-0bee-4a5a-8fd7-d12397c627da): ứng viên absorptance và nồng độ %, chưa kiểm chứng đủ biến/đơn vị để sử dụng.
- [NIST SP260-253, mục 4](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.260-253.pdf): khối lượng mol glucose 180.156 g/mol, dùng để đổi mmol/L → mg/dL; không dùng mẫu huyết thanh NIST trong benchmark.

Xem [DATASET.md](DATASET.md), [dataset_sources.json](../data/provenance/dataset_sources.json), snapshot API `data/reference/repository_metadata.json` và hash nguồn trong `metadata.json`.

## 3. Cơ sở toán và phần mềm

- [IUPAC Gold Book, Beer–Lambert law B00626](https://goldbook.iupac.org/terms/view/B00626): định nghĩa quan hệ hấp thụ trong điều kiện lý tưởng, không cung cấp độ nhạy glucose cho LED.
- [LinearRegression 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.linear_model.LinearRegression.html), [Ridge 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.linear_model.Ridge.html), [PLSRegression 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.cross_decomposition.PLSRegression.html), [SVR 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.svm.SVR.html): objective, tham số và hành vi đúng phiên bản đã chạy.
- [StandardScaler 1.2.2](https://scikit-learn.org/1.2/modules/generated/sklearn.preprocessing.StandardScaler.html) và [grouped cross-validation](https://scikit-learn.org/1.2/modules/cross_validation.html#group-shuffle-split): phép chuẩn hóa fit-only và tách nhóm lặp.

Các công thức, độ phức tạp và giới hạn ở [ALGORITHMS.md](ALGORITHMS.md); registry [algorithm_sources.json](../data/provenance/algorithm_sources.json). Chỉ số sai số, bootstrap, Q, payload và phân tích lượng tử hóa được định nghĩa ngay trong tài liệu/mã; Q và biên 5% là lựa chọn phương pháp của dự án, không được gắn cho một tiêu chuẩn ngoài.
