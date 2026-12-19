# Hệ thống định giá bất động sản tự động

Dự án học phần **Lập trình Phân tích Dữ liệu (4203014105)**, thực hiện bởi Nhóm 9 và Nhóm 13. Dự án xây dựng quy trình thu thập, xử lý, phân tích và dự đoán giá bất động sản tại Thành phố Hồ Chí Minh từ dữ liệu tin đăng.

## Tổng quan

Mục tiêu của dự án là tìm hiểu các yếu tố liên quan đến giá bất động sản và xây dựng mô hình tham khảo cho người mua, người bán, môi giới và nhà đầu tư. Dữ liệu được khảo sát từ CafeLand và Batdongsan.com.vn; các tập dữ liệu đã chuẩn hóa hiện có trong repository.

Phạm vi phân tích gồm căn hộ, nhà ở và đất tại TP. Hồ Chí Minh. Giá trong tin đăng là giá chào bán, không nhất thiết tương đương giá giao dịch thực tế.

## Câu hỏi nghiên cứu

- Các yếu tố như diện tích, loại hình, vị trí, số phòng, số tầng, pháp lý và hướng nhà liên quan thế nào đến giá bất động sản?
- Giá và đơn giá khác nhau ra sao giữa các khu vực và loại hình?
- Những mô hình hồi quy nào dự đoán giá tốt hơn trên dữ liệu hiện có?

## Quy trình phân tích

1. **Thu thập:** khảo sát và lưu dữ liệu tin đăng từ các nguồn được lựa chọn.
2. **Làm sạch:** chuẩn hóa trường dữ liệu, xử lý giá và diện tích, loại bản ghi trùng hoặc không hợp lệ.
3. **Khám phá:** phân tích phân phối giá, khác biệt theo khu vực và mối quan hệ giữa đặc trưng với giá.
4. **Mô hình hóa:** tiền xử lý dữ liệu, huấn luyện và so sánh mô hình; đánh giá bằng các chỉ số hồi quy.
5. **Trình bày:** xem kết quả qua bảng, biểu đồ và ứng dụng Streamlit.

## Kết quả và đầu ra

- `outputs/model_comparison.csv`, `outputs/model_metrics.csv`: bảng kết quả mô hình.
- `outputs/figures/`: biểu đồ EDA, so sánh dự đoán, phần dư, tầm quan trọng đặc trưng và ma trận nhầm lẫn.
- `models/best_model.joblib`: mô hình đã lưu để ứng dụng sử dụng.
- `app.py`: giao diện Streamlit hỗ trợ thử dự đoán giá.

## Cài đặt và sử dụng

Yêu cầu Python tương thích với các thư viện trong `requirements.txt`.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Chạy ứng dụng:

```powershell
streamlit run app.py
```

Chạy lại pipeline mô hình từ thư mục gốc:

```powershell
python -m src.bai_tap_4.preprocessing
python -m src.bai_tap_4.train
```

Notebook mô hình hóa và giải thích các bước nằm tại `src/bai_tap_4/notebooks/04_modeling.ipynb`. Notebook thu thập, làm sạch và phân tích được tổ chức trong `src/bai_tap_2/` và `src/bai_tap_3/`.

## Cấu trúc repository

```text
.
├── app.py
├── requirements.txt
├── data/
│   └── clean/                    # Dữ liệu đã làm sạch
├── models/                       # Mô hình đã huấn luyện
├── outputs/                      # Bảng kết quả và biểu đồ
├── src/
│   ├── bai_tap_2/                # Thu thập và làm sạch dữ liệu
│   ├── bai_tap_3/                # Phân tích và EDA
│   └── bai_tap_4/                # Tiền xử lý, huấn luyện, đánh giá
├── backup_save/                  # Tài liệu và bản lưu các bài trước
└── README.md
```

## Lưu ý về dữ liệu và mô hình

- Giá dự đoán là giá tham khảo từ dữ liệu tin đăng, không phải cam kết giá mua bán.
- Chất lượng kết quả phụ thuộc vào độ đầy đủ, độ chính xác, thời điểm thu thập và mức độ đại diện của dữ liệu.
- Tin đăng có thể trùng lặp, thiếu thông tin, hết hạn hoặc chứa giá/diện tích bất thường; cần xem xét các giới hạn này khi diễn giải kết quả.
- Một số dữ liệu thô, checkpoint và dữ liệu trung gian được `.gitignore` loại khỏi Git. Cần có các tệp đầu vào tương ứng để chạy lại toàn bộ quy trình thu thập và xử lý.
- Việc thu thập dữ liệu cần tuân thủ điều khoản sử dụng và cơ chế truy cập của từng nguồn; không tìm cách vượt CAPTCHA, giới hạn truy cập hoặc cơ chế bảo vệ.

## Thành viên và phân công

- Ngô Thời Duy: trưởng nhóm, trưởng pipeline dữ liệu, đề cương, biến mục tiêu và kiến trúc thu thập.
- Châu Triệu Vỹ: khảo sát kỹ thuật và thu thập nhóm biến vị trí/vật lý.
- Nguyễn Phú Cường: đánh giá chống thu thập tự động, nhóm biến pháp lý, loại hình, giá và ngày đăng, xử lý lỗi.
- Nguyễn Lý Thành Nhân: kiến trúc dữ liệu và lưu trữ CSV/JSON/Parquet.
- Hoàng Bảo Hân: chất lượng dữ liệu, data dictionary, thiếu, trùng và ngoại lai ban đầu.
- Võ Sơn Thịnh: tài liệu, thuyết trình và quản lý mã nguồn/thư viện.

## Thông tin chi tiết theo Project Charter V3

### Mục tiêu dự án

Dự án hướng tới xây dựng mô hình hồi quy để ước tính giá bất động sản từ thông tin tin đăng. Theo Project Charter, biến mục tiêu nghiên cứu ban đầu là **đơn giá trên mỗi m²** (triệu VNĐ/m²), giúp so sánh bất động sản khác quy mô. Mục tiêu ứng dụng là cung cấp giá tham khảo cho người mua, người bán, người thuê, môi giới và nhà đầu tư; kết quả không thay thế thẩm định chuyên môn.

**Lưu ý về phạm vi triển khai:** phần mô hình hóa Bài 4 hiện dùng **tổng giá `gia_ty` (tỷ VNĐ)** làm target. Đây là phạm vi triển khai riêng của Bài 4, khác lựa chọn đơn giá/m² trong Project Charter. Bài 4 tập trung dữ liệu rao bán và không đại diện giá giao dịch thực tế.

### Câu hỏi nghiên cứu chi tiết

Câu hỏi chính là các đặc điểm vật lý (diện tích, mặt tiền, số phòng) và vị trí (quận/huyện, phường/xã) liên quan thế nào đến giá rao bất động sản tại TP. Hồ Chí Minh, và mô hình nào dự báo tốt trên dữ liệu hiện có.

Các câu hỏi phụ gồm mức chênh lệch giá giữa các tình trạng pháp lý, đặc biệt Sổ hồng/Sổ đỏ với giấy tờ khác, và sự thay đổi đơn giá từ khu vực trung tâm đến ngoại thành.

### Phạm vi dự án

- **Không gian:** TP. Hồ Chí Minh, tập trung các khu vực có nhiều tin đăng.
- **Loại hình theo đề cương:** căn hộ chung cư, nhà riêng/nhà phố và đất nền dự án.
- **Thời gian theo Project Charter V3:** tin đăng còn hiệu lực từ tháng 01/2025 đến tháng 09/2026.
- **Đối tượng dự đoán:** giá rao trong tin đăng; không xem là giá giao dịch đã xác nhận.

### Nguồn và trạng thái dữ liệu

- **Nguồn chính theo đề cương:** [CafeLand – nhà đất bán](https://nhadat.cafeland.vn/nha-dat-ban). Phương án dự kiến dùng Requests và BeautifulSoup, phân trang `?page=N`, có checkpoint và giới hạn tần suất request. Các trường khảo sát gồm tiêu đề, giá, diện tích, địa chỉ, số phòng ngủ/toilet, pháp lý, hướng nhà và ngày cập nhật.
- **Nguồn dự phòng/bổ sung:** notebook thu thập NhaTot/Chợ Tốt; các tệp sạch từ CafeLand và Batdongsan cũng có trong repository. Batdongsan từng bị HTTP 403 khi truy cập tự động; cần tuân thủ quyền truy cập của nguồn.
- **Phân biệt đề cương và hiện trạng:** mẫu Project Charter ghi crawler NhaTot là phần triển khai dự phòng và CafeLand là nguồn chính cần triển khai hợp lệ. Repository hiện có các notebook theo nguồn tại `src/bai_tap_2/01_thu_thap/` và dữ liệu sạch trong `data/clean/`; không nên suy diễn dữ liệu trong repository là toàn bộ dữ liệu raw hay xác nhận crawler đang chạy thành công.
- Chỉ bổ sung nguồn mở/Kaggle hoặc nguồn bên ngoài khi được phép sử dụng, ghi rõ nguồn, giấy phép, thời điểm tải và hạn chế so sánh.

### Biến đầu vào

Đề cương dự kiến khảo sát vị trí (tỉnh/thành, quận/huyện, phường/xã, đường), đặc điểm vật lý (diện tích, mặt tiền, độ rộng đường, phòng ngủ, toilet, số tầng), loại hình, pháp lý, ngày đăng và tương tác nếu có.

Trong pipeline Bài 4, tám đặc trưng thực tế là `dien_tich_m2`, `loai_hinh`, `quan_huyen`, `phuong_xa`, `so_phong_ngu`, `so_tang`, `tinh_trang_phap_ly` và `huong_nha`. Target `gia_ty` không nằm trong tập đặc trưng.

### Rủi ro và giới hạn dữ liệu

- Dữ liệu có thể thiếu trường, không thống nhất đơn vị, trùng tin, chứa ngoại lai hoặc lỗi nhập liệu.
- Tin đăng có thể bị xóa, hết hạn hoặc thay đổi sau thời điểm thu thập.
- Giá rao có thể khác đáng kể giá chốt giao dịch.
- Website có thể đổi cấu trúc hoặc giới hạn truy cập.
- Kết quả chỉ phản ánh các khu vực, loại hình và thời điểm được đại diện trong dữ liệu.

### Yêu cầu sản phẩm của đề cương

Các tiêu chí dưới đây là yêu cầu/định hướng trong tài liệu dự án; không đồng nghĩa mọi mục đã được xác nhận hoàn tất trong repository:

- Dataset raw, dataset sạch và data dictionary.
- Notebook/script có thể chạy theo đúng thứ tự pipeline.
- EDA có ít nhất 8 biểu đồ được diễn giải.
- Ít nhất 2 mô hình dự đoán, có so sánh ưu/nhược điểm.
- Tối thiểu 2 chỉ số đánh giá trong nhóm RMSE, MAE, R².
- Insight và khuyến nghị trả lời câu hỏi kinh doanh; ghi chú minh bạch phần AI hỗ trợ.
- Tài liệu mẫu ghi quy mô 7.477 dòng cho tập ghép Bài 3 và 4.856 dòng, 8 đặc trưng cho tập Bài 4. Đây là số liệu theo các tập/phiên bản trong tài liệu; không cộng gộp vì khác nguồn và phạm vi.

### Phân công thành viên (Project Charter V3)

- **Ngô Thời Duy:** trưởng nhóm, điều phối pipeline dữ liệu, đề cương, biến mục tiêu và kiến trúc thu thập.
- **Châu Triệu Vỹ:** khảo sát kỹ thuật và thu thập nhóm biến vị trí/vật lý.
- **Nguyễn Phú Cường:** đánh giá khả năng thu thập tự động, nhóm biến pháp lý/loại hình/giá/ngày đăng và xử lý lỗi.
- **Nguyễn Lý Thành Nhân:** kiến trúc dữ liệu, lưu trữ CSV/JSON/Parquet.
- **Hoàng Bảo Hân:** chất lượng dữ liệu, data dictionary, dữ liệu thiếu/trùng và ngoại lai ban đầu.
- **Võ Sơn Thịnh:** tài liệu, thuyết trình, quản lý mã nguồn và thư viện.

## Phân loại nội dung theo bài tập

- **Bài 1:** đề cương, mục tiêu, câu hỏi nghiên cứu và phạm vi trong README.
- **Bài 2:** notebook thu thập theo nguồn trong `src/bai_tap_2/01_thu_thap/`; script làm sạch trong `src/bai_tap_2/02_lam_sach/`.
- **Bài 3:** phân tích và EDA trong `src/bai_tap_3/`; một số báo cáo/đầu ra lịch sử nằm trong `backup_save/` và `outputs/`.
- **Bài 4:** tiền xử lý, huấn luyện, đánh giá và notebook trong `src/bai_tap_4/`; đầu ra trong `outputs/`, mô hình trong `models/` và giao diện `app.py`.
- **Dùng chung:** `requirements.txt`.

## Bài tập 4: chi tiết mô hình hóa

Bài 4 dự đoán tổng giá rao bán `gia_ty` từ tám đặc trưng đã nêu. Không đưa `gia`, `gia_ty` hoặc `gia_tren_m2` vào đặc trưng. Script tiền xử lý đọc `data/clean/batdongsan_hcm_clean.csv` và tạo dữ liệu mô hình tại `outputs/model_ready.csv`.

Pipeline xử lý dòng thiếu target/diện tích, dòng trùng và giá trị không dương; xử lý ngoại lai trong pipeline để tránh rò rỉ từ tập kiểm tra; điền thiếu một số trường số và phân loại, đồng thời gộp phường ít mẫu. Huấn luyện dùng tập train/test 80/20 với seed 42 và 5-fold cross-validation; đánh giá hồi quy gồm MAE, RMSE và R². Notebook có phần mở rộng phân loại ba phân khúc giá và lưu confusion matrix.

Chạy từ thư mục gốc:

```powershell
python -m pip install -r requirements.txt
python -m src.bai_tap_4.preprocessing
python -m src.bai_tap_4.train
```

Kết quả mô hình được lưu tại `outputs/model_comparison.csv`, biểu đồ tại `outputs/figures/`, mô hình tốt nhất tại `models/best_model.joblib`. Dữ liệu trung gian `outputs/model_ready.csv` có thể bị `.gitignore` loại khỏi Git; cần chạy bước tiền xử lý trước khi mở ứng dụng nếu tệp chưa có.

### Quy tắc truy cập và chia sẻ dữ liệu

Tôn trọng điều khoản và biện pháp bảo vệ của các website. Không dùng CAPTCHA, cookie/token cá nhân, proxy xoay vòng, giả mạo fingerprint hoặc kỹ thuật vượt giới hạn truy cập. Khi bị từ chối truy cập, chỉ tiếp tục bằng API, tệp xuất hoặc quyền truy cập chính thức. Không commit dữ liệu raw lớn, HTML phản hồi hoặc log cục bộ; kiểm tra `git status` và phần diff trước khi cập nhật repository.
