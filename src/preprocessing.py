"""Chuẩn bị dữ liệu và các bước tiền xử lý dùng chung cho Bài tập 4."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


ROOT_DIR = Path(__file__).resolve().parents[1]
INPUT_PATH = ROOT_DIR / "data" / "clean" / "batdongsan_hcm_clean.csv"
PROCESSED_PATH = ROOT_DIR / "data" / "processed" / "model_ready.csv"
FEATURE_COLUMNS = [
    "dien_tich_m2",
    "loai_hinh",
    "quan_huyen",
    "phuong_xa",
    "so_phong_ngu",
    "so_tang",
    "tinh_trang_phap_ly",
    "huong_nha",
]
TARGET_COLUMN = "gia_ty"
RAW_TARGET_COLUMN = "gia_ty_original"
LOCATION_COLUMN = "phuong_xa"
GROUP_COLUMN = "loai_hinh"
GROUPED_NUMERIC_COLUMNS = ["so_phong_ngu", "so_tang"]
IQR_COLUMNS = ["gia_ty", "dien_tich_m2"]


class IQRWinsorizer(BaseEstimator, TransformerMixin):
    """Winsorize một biến số theo ngưỡng IQR được học trong từng fit."""

    def fit(self, X: Any, y: Any = None) -> "IQRWinsorizer":
        values = pd.to_numeric(
            pd.Series(np.asarray(X).reshape(-1)), errors="coerce"
        ).dropna()
        if values.empty:
            raise ValueError("Không thể fit IQRWinsorizer khi không có giá trị.")
        q1, q3 = values.quantile([0.25, 0.75])
        iqr = q3 - q1
        self.lower_bound_ = max(0.0, float(q1 - 1.5 * iqr))
        self.upper_bound_ = float(q3 + 1.5 * iqr)
        return self

    def transform(self, X: Any) -> np.ndarray:
        values = np.asarray(X, dtype=float)
        return np.clip(values, self.lower_bound_, self.upper_bound_)

    def get_feature_names_out(self, input_features: Any = None) -> np.ndarray:
        if input_features is not None:
            return np.asarray(input_features, dtype=object)
        return np.asarray(["dien_tich_m2"], dtype=object)


class GroupedMedianImputer(BaseEstimator, TransformerMixin):
    """Điền số phòng/tầng bằng median loại hình, kèm cờ thiếu."""

    def fit(self, X: Any, y: Any = None) -> "GroupedMedianImputer":
        frame = pd.DataFrame(X, columns=GROUPED_NUMERIC_COLUMNS + [GROUP_COLUMN])
        self.global_medians_: dict[str, float] = {}
        self.group_medians_: dict[str, dict[str, float]] = {}

        for column in GROUPED_NUMERIC_COLUMNS:
            values = pd.to_numeric(frame[column], errors="coerce")
            global_median = values.median()
            self.global_medians_[column] = (
                float(global_median) if pd.notna(global_median) else 0.0
            )
            group_values = pd.DataFrame(
                {"group": frame[GROUP_COLUMN].astype("string"), "value": values}
            )
            medians = group_values.groupby("group", dropna=False)["value"].median()
            self.group_medians_[column] = {
                str(key): float(value)
                for key, value in medians.items()
                if pd.notna(value)
            }
        return self

    def transform(self, X: Any) -> np.ndarray:
        frame = pd.DataFrame(X, columns=GROUPED_NUMERIC_COLUMNS + [GROUP_COLUMN])
        groups = frame[GROUP_COLUMN].astype("string").fillna("Không rõ")
        output: list[np.ndarray] = []
        for column in GROUPED_NUMERIC_COLUMNS:
            values = pd.to_numeric(frame[column], errors="coerce")
            missing = values.isna().to_numpy(dtype=float)
            group_medians = self.group_medians_[column]
            fallback = self.global_medians_[column]
            fills = groups.map(group_medians).fillna(fallback).to_numpy(dtype=float)
            output.extend(
                [
                    values.fillna(pd.Series(fills, index=values.index)).to_numpy(
                        dtype=float
                    ),
                    missing,
                ]
            )
        return np.column_stack(output)

    def get_feature_names_out(self, input_features: Any = None) -> np.ndarray:
        return np.asarray(
            [
                "so_phong_ngu",
                "so_phong_ngu_missing",
                "so_tang",
                "so_tang_missing",
            ],
            dtype=object,
        )


class RareCategoryGrouper(BaseEstimator, TransformerMixin):
    """Gộp phường ít gặp theo ngưỡng được học trên tập train hiện tại."""

    def __init__(self, min_frequency: int = 20, other_label: str = "Khác"):
        self.min_frequency = min_frequency
        self.other_label = other_label

    def fit(self, X: Any, y: Any = None) -> "RareCategoryGrouper":
        values = pd.Series(np.asarray(X, dtype=object).reshape(-1))
        counts = values.dropna().astype(str).value_counts()
        self.frequent_categories_ = set(
            counts[counts >= self.min_frequency].index.tolist()
        )
        return self

    def transform(self, X: Any) -> np.ndarray:
        values = np.asarray(X, dtype=object).reshape(-1)
        mapped = [
            value
            if pd.isna(value) or str(value) in self.frequent_categories_
            else self.other_label
            for value in values
        ]
        return np.asarray(mapped, dtype=object).reshape(-1, 1)

    def get_feature_names_out(self, input_features: Any = None) -> np.ndarray:
        if input_features is not None:
            return np.asarray(input_features, dtype=object)
        return np.asarray([LOCATION_COLUMN], dtype=object)


def _normalize_categories(frame: pd.DataFrame) -> pd.DataFrame:
    """Chuẩn hóa khoảng trắng và cách viết hoa/thường ở trường văn bản."""
    for column in [
        "loai_hinh",
        "quan_huyen",
        "phuong_xa",
        "tinh_trang_phap_ly",
        "huong_nha",
    ]:
        values = frame[column].astype("string").str.strip().str.replace(
            r"\s+", " ", regex=True
        )
        frame[column] = values.mask(values.str.casefold().isin(["", "nan", "none"]))
        if column in {"tinh_trang_phap_ly", "huong_nha"}:
            frame[column] = frame[column].str.casefold()
    return frame


def prepare_model_data(
    input_path: Path = INPUT_PATH,
    output_path: Path = PROCESSED_PATH,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Làm sạch nhẹ, thống kê IQR và lưu đúng các cột dùng cho mô hình."""
    raw = pd.read_csv(input_path, encoding="utf-8-sig")
    missing_columns = set(FEATURE_COLUMNS + [TARGET_COLUMN]).difference(raw.columns)
    if missing_columns:
        raise ValueError(f"CSV thiếu các cột bắt buộc: {sorted(missing_columns)}")

    original_rows = len(raw)
    frame = raw[FEATURE_COLUMNS + [TARGET_COLUMN]].copy()
    frame[TARGET_COLUMN] = pd.to_numeric(frame[TARGET_COLUMN], errors="coerce")
    frame["dien_tich_m2"] = pd.to_numeric(
        frame["dien_tich_m2"], errors="coerce"
    )
    frame["so_phong_ngu"] = pd.to_numeric(
        frame["so_phong_ngu"], errors="coerce"
    )
    frame["so_tang"] = pd.to_numeric(frame["so_tang"], errors="coerce")

    after_select = len(frame)
    frame = frame.dropna(subset=[TARGET_COLUMN, "dien_tich_m2"])
    after_missing = len(frame)

    if "ma_tin" in raw.columns:
        frame = frame.loc[~raw.loc[frame.index, "ma_tin"].duplicated()].copy()
    else:
        frame = frame.drop_duplicates()
    after_duplicates = len(frame)

    valid = (frame[TARGET_COLUMN] > 0) & (frame["dien_tich_m2"] > 0)
    frame = frame.loc[valid].copy()
    after_invalid = len(frame)
    frame = _normalize_categories(frame)

    frame[RAW_TARGET_COLUMN] = frame[TARGET_COLUMN].astype(float)
    reference_iqr_bounds: dict[str, dict[str, float]] = {}
    observed_outlier_counts: dict[str, int] = {}
    for column in IQR_COLUMNS:
        q1, q3 = frame[column].quantile([0.25, 0.75])
        iqr = q3 - q1
        lower = max(0.0, float(q1 - 1.5 * iqr))
        upper = float(q3 + 1.5 * iqr)
        reference_iqr_bounds[column] = {"lower": lower, "upper": upper}
        observed_outlier_counts[column] = int(
            ((frame[column] < lower) | (frame[column] > upper)).sum()
        )

    output_columns = FEATURE_COLUMNS + [TARGET_COLUMN, RAW_TARGET_COLUMN]
    ready = frame[output_columns].reset_index(drop=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ready.to_csv(output_path, index=False, encoding="utf-8-sig")

    report: dict[str, Any] = {
        "rows": {
            "input": original_rows,
            "after_required_column_selection": after_select,
            "after_missing_target_or_area": after_missing,
            "after_duplicate_removal": after_duplicates,
            "after_nonpositive_value_removal": after_invalid,
            "saved": len(ready),
        },
        "reference_iqr_bounds": reference_iqr_bounds,
        "observed_outliers": observed_outlier_counts,
        "phuong_xa_min_frequency": 20,
        "output_path": str(output_path),
    }
    return ready, report


def build_preprocessor(scale_numeric: bool = True) -> ColumnTransformer:
    """Tạo tiền xử lý học imputer/encoder trong từng lần fit của pipeline."""
    numeric_steps: list[tuple[str, Any]] = [
        (
            "group_median",
            GroupedMedianImputer(),
        )
    ]
    if scale_numeric:
        numeric_steps.append(("scale", StandardScaler()))

    area_steps: list[tuple[str, Any]] = [
        ("iqr_winsorizer", IQRWinsorizer()),
        ("imputer", SimpleImputer(strategy="median"))
    ]
    if scale_numeric:
        area_steps.append(("scale", StandardScaler()))

    categorical_pipeline = Pipeline(
        [
            (
                "imputer",
                SimpleImputer(strategy="constant", fill_value="Không rõ"),
            ),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    location_pipeline = Pipeline(
        [
            ("rare_group", RareCategoryGrouper(min_frequency=20)),
            (
                "imputer",
                SimpleImputer(strategy="constant", fill_value="Không rõ"),
            ),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("area", Pipeline(area_steps), ["dien_tich_m2"]),
            (
                "grouped_numeric",
                Pipeline(numeric_steps),
                GROUPED_NUMERIC_COLUMNS + [GROUP_COLUMN],
            ),
            (
                "categorical",
                categorical_pipeline,
                [
                    "loai_hinh",
                    "quan_huyen",
                    "tinh_trang_phap_ly",
                    "huong_nha",
                ],
            ),
            ("phuong_xa", location_pipeline, [LOCATION_COLUMN]),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )


def main() -> None:
    ready, report = prepare_model_data()
    print("Rows by step:", report["rows"])
    print("Reference IQR bounds:", report["reference_iqr_bounds"])
    print("Observed outliers:", report["observed_outliers"])
    print(f"Saved {len(ready):,} rows to {report['output_path']}")


if __name__ == "__main__":
    main()
