"""Clean and enrich the Ho Chi Minh City real-estate dataset.

The script uses only information present in each row or its ``mo_ta`` field.
Missing fields are filled only when an explicit text pattern is found.
"""

from pathlib import Path
import re

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "cafeland_6000_dong_raw.csv"
OUTPUT_FILE = PROJECT_ROOT / "outputs" / "bai_tap_2" / "cafeland_6000_dong_clean.csv"
MISSING_MARKERS = {"", "nan", "none", "null", "n/a", "na", "-", "--"}


def is_missing(value):
    if pd.isna(value):
        return True
    return isinstance(value, str) and value.strip().lower() in MISSING_MARKERS


def clean_text(value):
    if is_missing(value):
        return np.nan
    return re.sub(r"\s+", " ", str(value)).strip()


def first_match(text, patterns):
    if is_missing(text):
        return None
    for pattern in patterns:
        match = re.search(pattern, str(text), flags=re.IGNORECASE)
        if match:
            return match
    return None


def number(value):
    return float(str(value).replace(",", "."))


def extract_bedroom(text):
    match = first_match(text, [r"(\d+(?:[.,]\d+)?)\s*(?:PN|phòng ngủ)\b"])
    return number(match.group(1)) if match else np.nan


def extract_bathroom(text):
    match = first_match(text, [r"(\d+(?:[.,]\d+)?)\s*(?:WC|phòng tắm|phòng vệ sinh)\b"])
    return number(match.group(1)) if match else np.nan


def extract_floor(text):
    match = first_match(text, [r"(\d+(?:[.,]\d+)?)\s*tầng\b"])
    return number(match.group(1)) if match else np.nan


def extract_area(text):
    match = first_match(text, [r"(\d+(?:[.,]\d+)?)\s*m(?:²|2|\^2)\b"])
    return number(match.group(1)) if match else np.nan


def extract_price_value(text):
    """Return the first explicit price in billion VND."""
    if is_missing(text):
        return np.nan
    text = str(text).lower()
    match = re.search(r"(\d+)\s*tỷ\s*(\d+)(?!\s*(?:tỷ|triệu))", text)
    if match:
        return float(f"{match.group(1)}.{match.group(2)}")
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*tỷ\b", text)
    if match:
        return number(match.group(1))
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*triệu\b", text)
    return number(match.group(1)) / 1000 if match else np.nan


def extract_price_text(text):
    """Return an explicit source price to fill the original gia column."""
    if is_missing(text):
        return np.nan
    text = str(text).lower()
    match = re.search(r"(\d+)\s*tỷ\s*(\d+)(?!\s*(?:tỷ|triệu))", text)
    if match:
        return f"{match.group(1)} tỷ {match.group(2)}"
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(tỷ|triệu)\b", text)
    return f"{match.group(1).replace(',', '.')} {match.group(2)}" if match else np.nan


def extract_direction(text):
    match = first_match(text, [
        r"\b(Đông\s+Bắc|Đông\s+Nam|Tây\s+Bắc|Tây\s+Nam|Đông|Tây|Nam|Bắc)\b",
    ])
    return re.sub(r"\s+", " ", match.group(1)).title() if match else np.nan


def extract_district(text):
    match = first_match(text, [
        r"\b(Quận|Huyện)\s+([\wÀ-ỹ]+(?:\s+[\wÀ-ỹ]+){0,4})"
        r"(?=\s*\(|\s*[,.;|]|\s*$)",
    ])
    return f"{match.group(1).title()} {match.group(2).strip()}" if match else np.nan


def extract_ward(text):
    match = first_match(text, [
        r"\b(?:P\.|Phường|Xã)\s*([\wÀ-ỹ]+(?:\s+[\wÀ-ỹ]+){0,5})"
        r"(?=\s*\)|\s*[,.;|]|\s*$)",
    ])
    return f"P. {match.group(1).strip()}" if match else np.nan


def extract_legal(text):
    match = first_match(text, [
        r"(sổ\s+hồng|sổ\s+đỏ|hợp đồng mua bán|hđ mua bán|đang chờ sổ|pháp lý đầy đủ)"
    ])
    if not match:
        return np.nan
    labels = {
        "sổ hồng": "Sổ hồng", "sổ đỏ": "Sổ đỏ", "hợp đồng mua bán": "Hợp đồng mua bán",
        "hđ mua bán": "HĐ mua bán", "đang chờ sổ": "Đang chờ sổ",
        "pháp lý đầy đủ": "Pháp lý đầy đủ",
    }
    return labels[re.sub(r"\s+", " ", match.group(1).lower())]


def extract_interior(text):
    match = first_match(text, [
        r"\b(full nội thất|đầy đủ nội thất|nội thất cơ bản|nội thất cao cấp|có nội thất|không nội thất)\b"
    ])
    return match.group(1).strip().capitalize() if match else np.nan


def extract_property_type(text):
    match = first_match(text, [
        r"\b(căn hộ chung cư|căn hộ|nhà phố|nhà riêng|biệt thự|shophouse|đất nền|đất)\b"
    ])
    return match.group(1).strip().capitalize() if match else np.nan


def extract_project(text):
    """Extract only names explicitly introduced by 'dự án'."""
    match = first_match(text, [
        r"\bdự án\s+([\wÀ-ỹ][\wÀ-ỹ .'&-]{1,80}?)(?=\s*(?:,|\.|\(|-|\bquận\b|\bphường\b|$))"
    ])
    return match.group(1).strip(" .,-") if match else np.nan


def convert_price(value):
    return extract_price_value(value)


def convert_area(value):
    if is_missing(value):
        return np.nan
    match = re.search(r"\d+(?:[.,]\d+)?", str(value))
    return number(match.group()) if match else np.nan


def fill_from_description(df, column, extractor, recovered):
    """Fill only missing values and count successful recoveries."""
    if column not in df.columns or "mo_ta" not in df.columns:
        return
    if column in {
        "gia", "quan_huyen", "phuong_xa", "huong_nha",
        "tinh_trang_phap_ly", "noi_that", "loai_bat_dong_san",
        "loai_hinh", "ten_du_an",
    }:
        df[column] = df[column].astype("string")
    missing = df[column].isna()
    extracted = df.loc[missing, "mo_ta"].apply(extractor)
    valid = extracted.notna()
    df.loc[extracted.index[valid], column] = extracted[valid]
    recovered[column] = int(valid.sum())


def main():
    if not INPUT_FILE.is_file():
        raise FileNotFoundError(f"Kh?ng t?m th?y d? li?u ??u v?o: {INPUT_FILE}")
    df = pd.read_csv(INPUT_FILE, low_memory=False)
    print("Kích thước ban đầu:", df.shape)

    if "ma_tin" in df.columns:
        df = df.drop_duplicates(subset="ma_tin", keep="first").copy()

    # Normalize text and common missing markers before extracting values.
    for column in df.columns:
        if pd.api.types.is_object_dtype(df[column]) or isinstance(df[column].dtype, pd.StringDtype):
            df[column] = df[column].map(clean_text)

    missing_before = df.isna().sum().copy()
    recovered = {}
    extractors = {
        "gia": extract_price_text,
        "dien_tich": extract_area,
        "so_phong_ngu": extract_bedroom,
        "so_phong": extract_bathroom,
        "so_tang": extract_floor,
        "quan_huyen": extract_district,
        "phuong_xa": extract_ward,
        "huong_nha": extract_direction,
        "tinh_trang_phap_ly": extract_legal,
        "noi_that": extract_interior,
        "loai_bat_dong_san": extract_property_type,
        "loai_hinh": extract_property_type,
        "ten_du_an": extract_project,
    }
    for column, extractor in extractors.items():
        if column in df.columns and column not in recovered:
            fill_from_description(df, column, extractor, recovered)

    missing_after_extraction = df.isna().sum().copy()

    # Derived values always prefer the original/recovered source columns.
    if "gia" in df.columns:
        df["gia_ty"] = pd.to_numeric(df["gia"].map(convert_price), errors="coerce")
        if "mo_ta" in df.columns:
            missing = df["gia_ty"].isna()
            extracted = df.loc[missing, "mo_ta"].map(extract_price_value)
            df.loc[missing, "gia_ty"] = pd.to_numeric(extracted, errors="coerce")
    else:
        df["gia_ty"] = df["mo_ta"].map(extract_price_value) if "mo_ta" in df else np.nan

    if "dien_tich" in df.columns:
        df["dien_tich_m2"] = pd.to_numeric(df["dien_tich"].map(convert_area), errors="coerce")
        if "mo_ta" in df.columns:
            missing = df["dien_tich_m2"].isna()
            extracted = df.loc[missing, "mo_ta"].map(extract_area)
            df.loc[missing, "dien_tich_m2"] = pd.to_numeric(extracted, errors="coerce")
    else:
        df["dien_tich_m2"] = df["mo_ta"].map(extract_area) if "mo_ta" in df else np.nan

    if "ngay_dang" in df.columns:
        df["ngay_dang"] = pd.to_datetime(df["ngay_dang"], errors="coerce", dayfirst=True)
    if "tinh_thanh" in df.columns:
        df["tinh_thanh"] = df["tinh_thanh"].fillna("Hồ Chí Minh")

    # Reject impossible numeric values before calculating unit prices.
    bounds = {
        "gia_ty": (0, None), "dien_tich_m2": (10, 1000),
        "so_phong_ngu": (0, 20), "so_phong": (0, 20), "so_tang": (0, 100),
    }
    for column, (lower, upper) in bounds.items():
        if column in df.columns:
            df[column] = pd.to_numeric(df[column], errors="coerce")
            df.loc[df[column] <= lower, column] = np.nan
            if upper is not None:
                df.loc[df[column] > upper, column] = np.nan

    df["gia_tren_m2"] = df["gia_ty"] * 1000 / df["dien_tich_m2"]
    df = df.dropna(subset=["gia_ty", "dien_tich_m2"]).reset_index(drop=True)

    missing_after = df.isna().sum()
    print("Kích thước sau khi chuẩn hóa:", df.shape)
    print("\nSố ô thiếu trước/sau extraction và số ô phục hồi:")
    report_columns = sorted(set(missing_before.index) | set(missing_after_extraction.index) | set(recovered))
    report = pd.DataFrame({
        "truoc": missing_before.reindex(report_columns, fill_value=0),
        "sau_extraction": missing_after_extraction.reindex(report_columns, fill_value=0),
        "phuc_hoi": pd.Series(recovered).reindex(report_columns, fill_value=0),
    })
    print(report.to_string())

    suspicious = df["gia_tren_m2"].lt(0.1) | df["gia_tren_m2"].gt(1000)
    suspicious_columns = [c for c in ["ma_tin", "gia_ty", "dien_tich_m2", "gia_tren_m2"] if c in df]
    suspicious_rows = df.loc[suspicious, suspicious_columns]
    print(f"\nCảnh báo giá trị nghi ngờ: {len(suspicious_rows)} dòng")
    if not suspicious_rows.empty:
        print(suspicious_rows.head(20).to_string(index=False))
        df = df.loc[~suspicious].reset_index(drop=True)
        print(f"Đã xóa {len(suspicious_rows)} giá trị nghi ngờ")
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
    print(f"\nĐã lưu: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
