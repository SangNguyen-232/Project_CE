# Đối chiếu sản phẩm hiện hành

Mọi kết quả thực thi được dẫn dưới đây thuộc duy nhất thư mục `results/run/`; đọc [báo cáo tổng hợp](../results/run/REPORT.vi.md) trước khi diễn giải số liệu.

| Sản phẩm | Bằng chứng hiện có |
| --- | --- |
| 1. Phạm vi nghiên cứu | [SCOPE.md](SCOPE.md), [yêu cầu gốc](REQUIREMENTS.vi.md), [cấu hình](../config/study.json) |
| 2. Datasheet và nguồn khoa học | [SOURCES.md](SOURCES.md), [HARDWARE.md](HARDWARE.md), mục `hardware`/`sources` trong cấu hình |
| 3. Dataset và provenance | [DATASET.md](DATASET.md), [metadata](../data/reference/metadata.json), [metadata toàn phổ](../data/reference/full_spectra_metadata.json), CSV/NPZ nguồn |
| 4. Phân tích bốn ứng viên | [ALGORITHMS.md](ALGORITHMS.md), [kiến thức](KNOWLEDGE_GUIDE.vi.md) |
| 5. Mã và kiểm thử | `src/glucose_ce/`, `tests/`, [pytest.xml](../results/run/pytest.xml) |
| 6. So sánh và lựa chọn | [all_tuning_candidates.csv](../results/run/all_tuning_candidates.csv), [algorithm_comparison.csv](../results/run/algorithm_comparison.csv), [decision.json](../results/run/decision.json) |
| 7. Áp dụng mô hình đã đóng băng | `models.predict_export`, `study.py`, `models/<algo>.json`, [protocol.json](../results/run/protocol.json) |
| 8. Nồng độ glucose đầu ra | `glucose_estimates_<algo>.csv`: 120 dòng mỗi mô hình, đơn vị mg/dL, nguồn/đầu vào/model hash/sai số/trạng thái |
| 9. Biểu đồ và phân tích | [REPORT.vi.md](../results/run/REPORT.vi.md), [dự đoán test](../results/run/all_test_predictions.png), [so cặp](../results/run/paired_baseline.png) |
| 10. Kiểm chứng nguồn và tính toán | [verify_results.py](../scripts/verify_results.py), [manifest.json](../results/run/manifest.json), [verification.json](../results/run/verification.json), pytest XML |
| 11. Kết luận và giới hạn | Báo cáo cùng lần chạy: affine OLS≈PLS3, sai số còn lớn và chưa xác nhận ích lợi ba kênh |
| 12. Điều kiện khi có phần cứng | [HARDWARE_READINESS.md](HARDWARE_READINESS.md), phần giới hạn trong báo cáo |

Ứng viên nhiệt độ và đối chứng toàn phổ có đầu ra riêng trong cùng bộ kết quả. Chúng không được gọi là xác nhận đăng ký trước hoặc phép đo TMP117/phần cứng. Không còn yêu cầu chạy một script lịch sử hoặc giữ nhiều bộ kết quả để thực hiện nghiên cứu hiện hành.
