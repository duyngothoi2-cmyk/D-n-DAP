"""Giao diện Streamlit ước tính nhanh tổng giá bất động sản."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st


ROOT_DIR = Path(__file__).resolve().parent
MODEL_PATH = ROOT_DIR / "models" / "best_model.joblib"
DATA_PATH = ROOT_DIR / "outputs" / "model_ready.csv"


@st.cache_resource
def load_model_bundle() -> dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Chưa có mô hình tại {MODEL_PATH}. Hãy chạy `python -m src.bai_tap_4.train`."
        )
    return joblib.load(MODEL_PATH)


def _options(frame: pd.DataFrame, column: str) -> list[str]:
    values = frame[column].dropna().astype(str).unique().tolist()
    return sorted(values) if values else ["Không rõ"]


st.set_page_config(page_title="Định giá nhanh TP.HCM", page_icon="🏠")
st.title("Định giá nhanh bất động sản TP.HCM")
st.caption("Giá tham khảo từ mô hình hồi quy; không thay thế định giá chuyên môn.")

if not DATA_PATH.exists():
    st.error("Chưa có dữ liệu xử lý. Hãy chạy `python -m src.bai_tap_4.preprocessing`.")
    st.stop()

bundle = load_model_bundle()
model = bundle["pipeline"]
data = pd.read_csv(DATA_PATH, encoding="utf-8-sig")

with st.form("valuation_form"):
    area = st.number_input(
        "Diện tích (m²)",
        min_value=1.0,
        max_value=10000.0,
        value=80.0,
        step=1.0,
    )
    property_type = st.selectbox("Loại hình", _options(data, "loai_hinh"))
    district = st.selectbox("Quận/huyện", ["Không rõ"] + _options(data, "quan_huyen"))
    ward = st.text_input("Phường/xã", value="")

    bedroom_missing = st.checkbox("Không rõ số phòng ngủ", value=False)
    bedrooms = (
        np.nan
        if bedroom_missing
        else st.number_input(
            "Số phòng ngủ", min_value=0, max_value=30, value=2, step=1
        )
    )
    floor_missing = st.checkbox("Không rõ số tầng", value=False)
    floors = (
        np.nan
        if floor_missing
        else st.number_input("Số tầng", min_value=0, max_value=100, value=2, step=1)
    )

    legal = st.selectbox(
        "Tình trạng pháp lý",
        ["Không rõ"] + _options(data, "tinh_trang_phap_ly"),
    )
    direction = st.selectbox(
        "Hướng nhà",
        ["Không rõ"] + _options(data, "huong_nha"),
    )
    submitted = st.form_submit_button("Ước tính giá")

if submitted:
    features = pd.DataFrame(
        [
            {
                "dien_tich_m2": area,
                "loai_hinh": property_type,
                "quan_huyen": district,
                "phuong_xa": ward.strip() or "Không rõ",
                "so_phong_ngu": bedrooms,
                "so_tang": floors,
                "tinh_trang_phap_ly": legal,
                "huong_nha": direction,
            }
        ],
        columns=bundle["feature_columns"],
    )
    estimated_price = float(model.predict(features)[0])
    st.metric("Tổng giá dự đoán", f"{estimated_price:,.2f} tỷ VNĐ")
    target_cap = bundle["target_iqr_bounds_train"]["upper"]
    st.warning(
        f"Target khi fit được winsorize ở biên IQR train "
        f"{target_cap:.2f} tỷ; tin giá cao hơn ngưỡng này có thể bị dự đoán thấp."
    )
