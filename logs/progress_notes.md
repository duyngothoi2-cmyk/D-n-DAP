# Note tiến trình

| Thời gian | Lỗi phát sinh / Hướng sửa | Mô tả dễ hiểu |
|---|---|---|
| 2026-09-12 14:00 | NhaTot trả `403` khi cào HTML / Chuyển sang API JSON | Website chặn request HTML ngay từ trang đầu, nên dùng endpoint API thay cho đọc giao diện web. |
| 2026-09-12 14:10 | Tích hợp API NhaTot / Dùng `ads`, `offset`, checkpoint và parser 22 cột | Dữ liệu lấy trực tiếp từ JSON, ánh xạ vào các cột cần thiết và lưu từng đợt để có thể chạy tiếp. |
| 2026-09-12 14:15 | Batdongsan trả `403` tại `/p1` / Ghi log và chuẩn bị fail-fast | Batdongsan cũng chặn request tự động; crawler cũ thử tiếp nhiều trang rồi bị ngắt. |
| 2026-09-12 14:16 | Request bị `403/429` / Dừng ngay, giữ checkpoint và log | Không thử lặp vô ích; không né CAPTCHA, xoay IP hoặc giả mạo cơ chế bảo vệ. |
| 2026-09-12 14:20 | Batdongsan tiếp tục thử sau `403` / Sửa `crawl_batdongsan()` theo fail-fast | Gặp `403/429` thì dừng nguồn ngay, lưu checkpoint và không gửi thêm request; không thể đảm bảo website cho phép crawler nếu chưa có API/quyền chính thức. |

## Trạng thái hiện tại

- Notebook crawler nguồn dự phòng: `notebooks/02_data_collection.ipynb`
- File riêng: `data/raw/nhatot_raw.csv`, `data/raw/batdongsan_raw.csv`
- Dữ liệu thô, checkpoint mỗi 150 dòng, không gộp hai nguồn.
- Log chi tiết: `logs/request_blocked.log`

## Cập nhật Bài tập 4 — 2026-12-18

- Đã kiểm tra `archive/legacy/Baitap2_Tuan7/chuanhoa.py` và CSV sạch: 4.856 dòng, không thiếu `gia_ty`/`dien_tich_m2`, không trùng `ma_tin`; target lệch phải (skew 6,86).
- Biên IQR quan sát được: `gia_ty` tối đa 55 tỷ, `dien_tich_m2` tối đa 311,5 m²; winsorize để giữ tin lớn, đồng thời lưu `gia_ty_original` để tính metric theo giá gốc.
- Phòng ngủ/tầng: median theo `loai_hinh` + cờ thiếu; phân loại thiếu thành `Không rõ`; phường tần suất <20 được gộp trong pipeline train-only để tránh leakage.
- Xây pipeline tám đặc trưng, so sánh Linear Regression, Ridge, Decision Tree, Random Forest, Gradient Boosting với target gốc và `log1p`; split 80/20, seed 42, CV 5-fold.
- `.gitignore` bỏ qua `/data/processed/*`; giữ nguyên quy tắc, nên file `model_ready.csv` là artifact local cho đến khi nhóm duyệt ngoại lệ Git cụ thể.
- Kết quả hồi quy: Random Forest/target gốc tốt nhất theo CV MAE 11,28 tỷ (độ lệch chuẩn 0,82); test MAE 11,36 tỷ, RMSE 43,22 tỷ, R² 0,24. Dự đoán mẫu qua artifact joblib và Streamlit smoke test thành công.
- Phân loại mở rộng: tertile train 6,573/19 tỷ; Random Forest Classifier đứng đầu test (Accuracy 0,784, F1 macro 0,786, ROC-AUC OVR 0,920); confusion matrix lưu cùng thư mục biểu đồ.
- Rà soát leakage: IQR target giờ chỉ được học từ train và tính lại trên từng fold; IQR diện tích được học trong transformer của pipeline. Bảng chỉ số được chạy lại theo quy trình này; các ngưỡng IQR toàn dữ liệu trong báo cáo preprocessing chỉ là thống kê tham khảo, không dùng để fit.
- Kết quả cuối sau train-only IQR: biên target train trên 55,994 tỷ, diện tích train trên 318,704 m²; Random Forest/target gốc đạt CV MAE 11,246 ± 0,827 tỷ, test MAE 11,292 tỷ, RMSE 43,083 tỷ, R² 0,247. Phân loại Random Forest đạt Accuracy 0,787, F1 macro 0,789, ROC-AUC OVR 0,920.
- Kiểm tra cuối: notebook hợp lệ và code cell compile; artifact model nạp/dự đoán được; Streamlit submit không lỗi; đủ năm biểu đồ hồi quy/phân loại.
