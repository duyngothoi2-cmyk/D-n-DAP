# ============================================================
# BÀI TẬP 3 - EDA + MÔ HÌNH DỰ ĐOÁN GIÁ BẤT ĐỘNG SẢN
# Dữ liệu: CafeLand + Batdongsan.com.vn
# ============================================================

# ============================================================
# 1. IMPORT THƯ VIỆN
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.impute import SimpleImputer

from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


# ============================================================
# 2. CẤU HÌNH
# ============================================================

sns.set_theme(style="whitegrid")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data" / "clean"

FILE_CAFELAND = DATA_DIR / "cafeland_hcm_clean.csv"
FILE_BATDONGSAN = DATA_DIR / "batdongsan_hcm_clean.csv"

OUTPUT_DIR = PROJECT_ROOT / "outputs"
FIGURE_DIR = OUTPUT_DIR / "figures"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 3. ĐỌC 2 DATASET
# ============================================================

print("=" * 70)
print("ĐỌC DỮ LIỆU")
print("=" * 70)

cafeland = pd.read_csv(
    FILE_CAFELAND,
    low_memory=False
)

batdongsan = pd.read_csv(
    FILE_BATDONGSAN,
    low_memory=False
)

print("CafeLand:", cafeland.shape)
print("Batdongsan.com.vn:", batdongsan.shape)


# ============================================================
# 4. THÊM CỘT NGUỒN DỮ LIỆU
# ============================================================

cafeland["nguon_du_lieu"] = "CafeLand"

batdongsan["nguon_du_lieu"] = "Batdongsan.com.vn"


# ============================================================
# 5. GỘP 2 DATASET
# ============================================================

df = pd.concat(
    [cafeland, batdongsan],
    ignore_index=True
)

print("\nDataset sau khi gộp:")
print(df.shape)

print("\nSố lượng theo nguồn:")
print(df["nguon_du_lieu"].value_counts())


# ============================================================
# 6. KIỂM TRA CẤU TRÚC DỮ LIỆU
# ============================================================

print("\n" + "=" * 70)
print("THÔNG TIN DATASET")
print("=" * 70)

print(df.info())


# ============================================================
# 7. KIỂM TRA MISSING
# ============================================================

print("\n" + "=" * 70)
print("GIÁ TRỊ THIẾU")
print("=" * 70)

missing = (
    df.isna()
    .sum()
    .sort_values(ascending=False)
)

missing_percent = (
    df.isna()
    .mean()
    .mul(100)
    .sort_values(ascending=False)
)

missing_table = pd.DataFrame({
    "So_luong_missing": missing,
    "Ty_le_missing_%": missing_percent.round(2)
})

print(missing_table)


# ============================================================
# 8. KIỂM TRA DUPLICATE
# ============================================================

print("\n" + "=" * 70)
print("DỮ LIỆU TRÙNG LẶP")
print("=" * 70)

duplicate_count = df.duplicated().sum()

print("Số dòng trùng:", duplicate_count)

if duplicate_count > 0:
    df = df.drop_duplicates()

print("Dataset sau khi loại duplicate:", df.shape)


# ============================================================
# 9. CHUẨN HÓA KIỂU DỮ LIỆU
# ============================================================

numeric_columns = [
    "gia_ty",
    "dien_tich_m2",
    "gia_tren_m2",
    "so_phong_ngu",
    "so_tang"
]

for col in numeric_columns:

    if col in df.columns:

        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )


# ============================================================
# 10. KIỂM TRA DỮ LIỆU KHÔNG HỢP LỆ
# ============================================================

df = df[
    (df["gia_tren_m2"] > 0) &
    (df["dien_tich_m2"] > 0)
].copy()

print("\nSố dòng hợp lệ:", len(df))


# ============================================================
# 11. FEATURE ENGINEERING
# ============================================================

print("\n" + "=" * 70)
print("FEATURE ENGINEERING")
print("=" * 70)

# Log giá/m2
df["log_gia_m2"] = np.log1p(
    df["gia_tren_m2"]
)

# Log diện tích
df["log_dien_tich"] = np.log1p(
    df["dien_tich_m2"]
)

print("Đã tạo:")
print("- log_gia_m2")
print("- log_dien_tich")


# ============================================================
# 12. THỐNG KÊ CƠ BẢN
# ============================================================

print("\n" + "=" * 70)
print("THỐNG KÊ GIÁ/M2")
print("=" * 70)

print(
    df["gia_tren_m2"]
    .describe()
)


# ============================================================
# 13. GIỚI HẠN OUTLIER CHỈ KHI VẼ BIỂU ĐỒ
# ============================================================

q01 = df["gia_tren_m2"].quantile(0.01)
q99 = df["gia_tren_m2"].quantile(0.99)

df_plot = df[
    df["gia_tren_m2"].between(
        q01,
        q99
    )
].copy()

print("\nKhoảng giá/m2 dùng để trực quan hóa:")
print(f"{q01:.2f} -> {q99:.2f}")

print(
    "Lưu ý: không xóa các dòng này khỏi dataset "
    "gốc, chỉ giới hạn khi vẽ biểu đồ."
)


# ============================================================
# BIỂU ĐỒ 1
# PHÂN PHỐI GIÁ/M2
# ============================================================

plt.figure(figsize=(10, 6))

sns.histplot(
    data=df_plot,
    x="gia_tren_m2",
    hue="nguon_du_lieu",
    kde=True,
    bins=50,
    element="step",
    stat="density",
    common_norm=False
)

plt.title(
    "Biểu đồ 1 - Phân phối giá bất động sản theo m²",
    fontsize=14,
    fontweight="bold"
)

plt.xlabel(
    "Giá/m² (triệu VNĐ/m²)"
)

plt.ylabel(
    "Mật độ"
)

plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "01_phan_phoi_gia_m2.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# ============================================================
# BIỂU ĐỒ 2
# GIÁ/M2 THEO KHU VỰC
# ============================================================

top_quan = (
    df_plot["quan_huyen"]
    .dropna()
    .value_counts()
    .head(10)
    .index
)

df_box = df_plot[
    df_plot["quan_huyen"]
    .isin(top_quan)
].copy()

plt.figure(figsize=(14, 7))

sns.boxplot(
    data=df_box,
    x="quan_huyen",
    y="gia_tren_m2",
    hue="nguon_du_lieu"
)

plt.title(
    "Biểu đồ 2 - Phân bố giá/m² theo khu vực",
    fontsize=14,
    fontweight="bold"
)

plt.xlabel(
    "Quận/Huyện"
)

plt.ylabel(
    "Giá/m² (triệu VNĐ/m²)"
)

plt.xticks(
    rotation=40,
    ha="right"
)

plt.legend(
    title="Nguồn dữ liệu"
)

plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "02_gia_m2_theo_khu_vuc.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# ============================================================
# BIỂU ĐỒ 3
# DIỆN TÍCH VS GIÁ/M2
# ============================================================

df_scatter = df_plot[
    df_plot["dien_tich_m2"]
    <= df_plot["dien_tich_m2"].quantile(0.99)
].copy()

# Nếu dữ liệu quá lớn thì lấy mẫu để biểu đồ dễ nhìn
if len(df_scatter) > 5000:

    df_scatter = df_scatter.sample(
        5000,
        random_state=42
    )

plt.figure(figsize=(10, 6))

sns.scatterplot(
    data=df_scatter,
    x="dien_tich_m2",
    y="gia_tren_m2",
    hue="nguon_du_lieu",
    alpha=0.45,
    s=35
)

plt.title(
    "Biểu đồ 3 - Mối quan hệ giữa diện tích và giá/m²",
    fontsize=14,
    fontweight="bold"
)

plt.xlabel(
    "Diện tích (m²)"
)

plt.ylabel(
    "Giá/m² (triệu VNĐ/m²)"
)

plt.legend(
    title="Nguồn dữ liệu"
)

plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "03_dien_tich_vs_gia_m2.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# ============================================================
# 14. CHUẨN BỊ MÔ HÌNH DỰ ĐOÁN
# ============================================================

print("\n" + "=" * 70)
print("XÂY DỰNG MÔ HÌNH DỰ ĐOÁN GIÁ/M2")
print("=" * 70)


# Các biến đầu vào
features = [
    "dien_tich_m2",
    "so_phong_ngu",
    "so_tang",
    "quan_huyen",
    "loai_hinh",
    "tinh_trang_phap_ly"
]

target = "gia_tren_m2"


# Chỉ lấy những cột thực sự tồn tại
features = [
    col
    for col in features
    if col in df.columns
]

print("Features:")
for col in features:
    print("-", col)

print("\nTarget:", target)


# ============================================================
# 15. TẠO DATASET CHO MACHINE LEARNING
# ============================================================

model_df = df[
    features + [target]
].copy()

# Target không được thiếu
model_df = model_df.dropna(
    subset=[target]
)

X = model_df[features]

y = model_df[target]


# ============================================================
# 16. CHIA TRAIN / TEST
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

print("\nTrain:", X_train.shape)
print("Test :", X_test.shape)


# ============================================================
# 17. PHÂN LOẠI FEATURES
# ============================================================

numeric_features = [
    col
    for col in [
        "dien_tich_m2",
        "so_phong_ngu",
        "so_tang"
    ]
    if col in features
]

categorical_features = [
    col
    for col in [
        "quan_huyen",
        "loai_hinh",
        "tinh_trang_phap_ly"
    ]
    if col in features
]


# ============================================================
# 18. PREPROCESSING
# ============================================================

numeric_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(
                strategy="median"
            )
        )
    ]
)


categorical_transformer = Pipeline(
    steps=[
        (
            "imputer",
            SimpleImputer(
                strategy="most_frequent"
            )
        ),

        (
            "onehot",
            OneHotEncoder(
                handle_unknown="ignore"
            )
        )
    ]
)


preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            numeric_transformer,
            numeric_features
        ),

        (
            "cat",
            categorical_transformer,
            categorical_features
        )
    ]
)


# ============================================================
# 19. RANDOM FOREST
# ============================================================

model = Pipeline(
    steps=[
        (
            "preprocessor",
            preprocessor
        ),

        (
            "regressor",
            RandomForestRegressor(
                n_estimators=200,
                max_depth=15,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            )
        )
    ]
)


# ============================================================
# 20. TRAIN MODEL
# ============================================================

print("\nĐang huấn luyện mô hình...")

model.fit(
    X_train,
    y_train
)

print("Hoàn thành!")


# ============================================================
# 21. DỰ ĐOÁN
# ============================================================

y_pred = model.predict(
    X_test
)


# ============================================================
# 22. ĐÁNH GIÁ MODEL
# ============================================================

mae = mean_absolute_error(
    y_test,
    y_pred
)

rmse = np.sqrt(
    mean_squared_error(
        y_test,
        y_pred
    )
)

r2 = r2_score(
    y_test,
    y_pred
)


print("\n" + "=" * 70)
print("KẾT QUẢ MÔ HÌNH")
print("=" * 70)

print(
    f"MAE  = {mae:.2f} triệu VNĐ/m²"
)

print(
    f"RMSE = {rmse:.2f} triệu VNĐ/m²"
)

print(
    f"R²   = {r2:.4f}"
)


# ============================================================
# 23. BIỂU ĐỒ THỰC TẾ VS DỰ ĐOÁN
# ============================================================

plt.figure(figsize=(9, 7))

sns.scatterplot(
    x=y_test,
    y=y_pred,
    alpha=0.55
)

# Đường dự đoán hoàn hảo
min_value = min(
    y_test.min(),
    y_pred.min()
)

max_value = max(
    y_test.max(),
    y_pred.max()
)

plt.plot(
    [min_value, max_value],
    [min_value, max_value],
    linestyle="--"
)

plt.title(
    "Giá thực tế và giá dự đoán",
    fontsize=14,
    fontweight="bold"
)

plt.xlabel(
    "Giá thực tế (triệu VNĐ/m²)"
)

plt.ylabel(
    "Giá dự đoán (triệu VNĐ/m²)"
)

plt.tight_layout()

plt.savefig(
    FIGURE_DIR / "04_thuc_te_vs_du_doan.png",
    dpi=300,
    bbox_inches="tight"
)

plt.show()


# ============================================================
# 24. LƯU DATASET
# ============================================================

clean_output = (
    OUTPUT_DIR /
    "cafeland_batdongsan_gop_clean.csv"
)

df.to_csv(
    clean_output,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 25. LƯU KẾT QUẢ MÔ HÌNH
# ============================================================

result_model = pd.DataFrame({
    "Metric": [
        "MAE",
        "RMSE",
        "R2"
    ],

    "Value": [
        mae,
        rmse,
        r2
    ]
})

result_model.to_csv(
    OUTPUT_DIR / "model_metrics.csv",
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 26. KẾT THÚC
# ============================================================

print("\n" + "=" * 70)
print("HOÀN THÀNH BÀI TẬP 3")
print("=" * 70)

print("\nDataset:")
print(clean_output)

print("\nBiểu đồ:")
print(FIGURE_DIR)

print("\nModel:")
print("Random Forest Regression")

print("\nTarget:")
print("gia_tren_m2")

print("\nMAE :", round(mae, 2))
print("RMSE:", round(rmse, 2))
print("R2  :", round(r2, 4))