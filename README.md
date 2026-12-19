# Dự án phân tích và dự đoán giá bất động sản

Dự án học phần Phân tích dữ liệu, gồm thu thập và làm sạch dữ liệu bất động sản, phân tích khám phá và huấn luyện mô hình dự đoán giá tại TP. Hồ Chí Minh.

## Cấu trúc thư mục

```text
.
├── app.py                         # Ứng dụng Streamlit
├── requirements.txt               # Thư viện Python
├── data/
│   ├── clean/                     # CSV đã làm sạch và dữ liệu tổng hợp
│   ├── processed/                 # Dữ liệu đầu vào mô hình (bị Git bỏ qua)
│   └── raw/                       # Dữ liệu thô/checkpoint (bị Git bỏ qua)
├── logs/                          # Log chạy cục bộ (bị Git bỏ qua)
├── models/                        # Mô hình đã huấn luyện
├── outputs/
│   ├── figures/                   # Biểu đồ EDA và đánh giá
│   └── *.csv                      # Bảng kết quả
├── src/
│   ├── bai_tap_2/
│   │   ├── 01_thu_thap/           # Notebook thu thập CafeLand, Batdongsan, NhaTot
│   │   └── 02_lam_sach/           # Script chuẩn hóa dữ liệu
│   ├── bai_tap_3/
│   │   ├── 01_phan_tich/          # Phân tích tổng hợp
│   │   └── 02_eda_cafeland/       # Notebook EDA CafeLand
│   └── bai_tap_4/
│       ├── notebooks/             # Notebook mô hình hóa
│       ├── preprocessing.py       # Tiền xử lý
│       ├── train.py               # Huấn luyện và so sánh mô hình
│       └── evaluate.py            # Đánh giá mô hình
├── backup_save/                   # Bản lưu và tài liệu các bài trước
├── .gitignore
└── README.md
```

## Chạy ứng dụng

```bash
pip install -r requirements.txt
streamlit run app.py
```

Các lệnh pipeline cụ thể và yêu cầu dữ liệu đầu vào được mô tả trong notebook và script thuộc `src/`. Dữ liệu trong `data/raw/`, `data/processed/` và log trong `logs/` được giữ cục bộ theo `.gitignore`. Kết quả đã xuất hiện trong `outputs/` và mô hình lưu tại `models/`.
