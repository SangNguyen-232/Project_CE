# Đối chiếu sản phẩm bắt buộc

| Sản phẩm yêu cầu | Bằng chứng trong bản triển khai |
| --- | --- |
| 1. Phạm vi mới và thay đổi | `SCOPE.md`, `REQUIREMENTS.vi.md`, `data/provenance/cleanup.json` |
| 2. Datasheet/tài liệu khoa học có nguồn | `HARDWARE.md`, `SOURCES.md`, ba registry `data/provenance/*_sources.json` |
| 3. Dataset tham chiếu có căn cứ | `data/reference/samples.csv`, `metadata.json`, `repository_metadata.json`, `source_readme.txt`, `DATASET.md` |
| 4. Phân tích 3–4 ứng viên | `ALGORITHMS.md`: OLS, Ridge, PLS1, RBF-SVR |
| 5. Mã và kết quả kiểm chứng | `src/glucose_ce/models.py`, `metrics.py`, `study.py`, `tests/`, `results/pytest.xml` |
| 6. So sánh và lựa chọn | `results/reference_run/algorithm_comparison.csv`, `all_tuning_candidates.csv`, `decision.json`, `comparison.png` |
| 7. Áp dụng đúng thuật toán đã chọn | `models.predict_export`, `study.py`, `selected_model.json`, CLI `predict` |
| 8. Nồng độ glucose đầu ra | `glucose_estimates.csv/.json`: 120 dòng test, đơn vị mg/dL, nguồn/đầu vào/hệ số qua model hash |
| 9. Biểu đồ và phân tích | `REPORT.vi.md`, `glucose_test.png`, `test_condition_metrics.csv`, `uncertainty.json` |
| 10. Kiểm thử và tái lập | `tests/`, `verify_results.py`, `check_reproducibility.py`, `results/verification.json`, `results/reproducibility.json`, `results/source_extraction.json` |
| 11. Kết luận và giới hạn | `results/reference_run/REPORT.vi.md`, kết luận PLS3≈OLS và độ chính xác còn hạn chế |
| 12. Vấn đề cần xác minh phần cứng | `HARDWARE_READINESS.md`, phần giới hạn trong `HARDWARE.md` |

Các đường dẫn kết quả trong bảng mặc định thuộc `results/reference_run/`. Báo cáo được tạo từ kết quả chạy thật; dataset đo ngoài và tính toán giả định được phân loại riêng. Không còn sản phẩm mô phỏng acquisition, bộ lọc hoặc quy tắc loại mẫu. Các yêu cầu cần thiết bị thật được nêu là điều kiện còn thiếu, không đánh dấu đã đo hay đạt.
