"""Chỉ số và biểu đồ đánh giá mô hình hồi quy giá bất động sản."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.metrics import ConfusionMatrixDisplay


def calculate_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    """Tính lỗi trên thang tỷ VNĐ, không biến đổi target."""
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
        "r2": float(r2_score(actual, predicted)),
    }


def _save_prediction_plots(
    actual: np.ndarray,
    predicted: np.ndarray,
    output_dir: Path,
    model_name: str,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    residuals = actual - predicted

    fig, axis = plt.subplots(figsize=(8, 6))
    axis.scatter(actual, predicted, alpha=0.55, edgecolors="none")
    lower = min(float(actual.min()), float(predicted.min()))
    upper = max(float(actual.max()), float(predicted.max()))
    axis.plot([lower, upper], [lower, upper], color="crimson", linestyle="--")
    axis.set(
        title=f"Giá dự đoán và giá thực tế — {model_name}",
        xlabel="Giá thực tế (tỷ VNĐ)",
        ylabel="Giá dự đoán (tỷ VNĐ)",
    )
    fig.tight_layout()
    fig.savefig(output_dir / "predicted_vs_actual.png", dpi=160)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 6))
    axis.scatter(predicted, residuals, alpha=0.55, edgecolors="none")
    axis.axhline(0, color="crimson", linestyle="--")
    axis.set(
        title=f"Phần dư theo giá dự đoán — {model_name}",
        xlabel="Giá dự đoán (tỷ VNĐ)",
        ylabel="Phần dư (giá thực tế − giá dự đoán, tỷ VNĐ)",
    )
    fig.tight_layout()
    fig.savefig(output_dir / "residuals.png", dpi=160)
    plt.close(fig)


def _unwrap_fitted_pipeline(estimator: Any) -> Any:
    """Lấy pipeline đã fit, kể cả khi được bọc bởi TransformedTargetRegressor."""
    if hasattr(estimator, "regressor_"):
        return estimator.regressor_
    return estimator


def save_feature_plots(
    estimator: Any,
    output_dir: Path,
    title_suffix: str,
) -> None:
    """Lưu importance cho mô hình cây và hệ số cho mô hình tuyến tính."""
    output_dir.mkdir(parents=True, exist_ok=True)
    pipeline = _unwrap_fitted_pipeline(estimator)
    preprocessor = pipeline.named_steps["preprocessor"]
    model = pipeline.named_steps["model"]
    feature_names = preprocessor.get_feature_names_out()

    if hasattr(model, "feature_importances_"):
        importances = np.asarray(model.feature_importances_, dtype=float)
        top_indices = np.argsort(importances)[-20:]
        fig, axis = plt.subplots(figsize=(10, 7))
        axis.barh(feature_names[top_indices], importances[top_indices])
        axis.set(
            title=f"Top 20 mức độ quan trọng của đặc trưng — {title_suffix}",
            xlabel="Feature importance",
            ylabel="Đặc trưng đã mã hóa",
        )
        fig.tight_layout()
        fig.savefig(output_dir / "feature_importance.png", dpi=160)
        plt.close(fig)

    if hasattr(model, "coef_"):
        coefficients = np.asarray(model.coef_).reshape(-1)
        coefficient_frame = pd.DataFrame(
            {"feature": feature_names, "coefficient": coefficients}
        )
        most_positive = coefficient_frame.nlargest(15, "coefficient")
        most_negative = coefficient_frame.nsmallest(15, "coefficient")
        selected = pd.concat([most_negative, most_positive]).sort_values(
            "coefficient"
        )
        fig, axis = plt.subplots(figsize=(10, 9))
        colors = np.where(selected["coefficient"] >= 0, "#2a9d8f", "#e76f51")
        axis.barh(selected["feature"], selected["coefficient"], color=colors)
        axis.axvline(0, color="black", linewidth=0.8)
        axis.set(
            title=f"15 hệ số dương và âm lớn nhất — {title_suffix}",
            xlabel="Hệ số hồi quy (tỷ VNĐ; biến đổi theo thang target)",
            ylabel="Đặc trưng đã mã hóa",
        )
        fig.tight_layout()
        fig.savefig(output_dir / "linear_coefficients.png", dpi=160)
        plt.close(fig)


def save_evaluation_figures(
    actual: np.ndarray,
    predicted: np.ndarray,
    estimator: Any,
    output_dir: Path,
    model_name: str,
) -> None:
    """Tạo toàn bộ hình đánh giá cho notebook/báo cáo."""
    _save_prediction_plots(actual, predicted, output_dir, model_name)
    save_feature_plots(estimator, output_dir, model_name)


def save_confusion_matrix(
    actual: np.ndarray,
    predicted: np.ndarray,
    labels: list[str],
    output_path: Path,
    model_name: str,
) -> None:
    """Lưu confusion matrix cho phân loại phân khúc giá."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, axis = plt.subplots(figsize=(7, 6))
    ConfusionMatrixDisplay.from_predictions(
        actual,
        predicted,
        labels=labels,
        display_labels=labels,
        cmap="Blues",
        ax=axis,
        colorbar=False,
    )
    axis.set_title(f"Ma trận nhầm lẫn — {model_name}")
    axis.set_xlabel("Phân khúc dự đoán")
    axis.set_ylabel("Phân khúc thực tế")
    fig.tight_layout()
    fig.savefig(output_path, dpi=160)
    plt.close(fig)
