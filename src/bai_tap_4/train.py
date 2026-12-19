"""Huấn luyện, so sánh và lưu các mô hình dự đoán tổng giá."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from src.bai_tap_4.evaluate import (
    calculate_metrics,
    save_confusion_matrix,
    save_evaluation_figures,
)
from src.bai_tap_4.preprocessing import (
    FEATURE_COLUMNS,
    PROCESSED_PATH,
    RAW_TARGET_COLUMN,
    ROOT_DIR,
    TARGET_COLUMN,
    build_preprocessor,
    prepare_model_data,
)
from sklearn.pipeline import Pipeline


OUTPUT_DIR = ROOT_DIR / "outputs"
FIGURES_DIR = OUTPUT_DIR / "figures"
COMPARISON_PATH = OUTPUT_DIR / "model_comparison.csv"
MODEL_PATH = ROOT_DIR / "models" / "best_model.joblib"
RANDOM_STATE = 42


def _build_pipeline(model: Any, scale_numeric: bool) -> Pipeline:
    return Pipeline(
        [
            ("preprocessor", build_preprocessor(scale_numeric=scale_numeric)),
            ("model", model),
        ]
    )


def _build_estimator(
    model_name: str, log_target: bool
) -> tuple[Any, dict[str, list[Any]]]:
    if model_name == "Linear Regression":
        model, scale_numeric, grid = LinearRegression(), True, {}
    elif model_name == "Ridge":
        model, scale_numeric, grid = Ridge(), True, {
            "model__alpha": [0.1, 1.0, 10.0, 100.0]
        }
    elif model_name == "Decision Tree":
        model, scale_numeric, grid = DecisionTreeRegressor(
            random_state=RANDOM_STATE
        ), False, {
            "model__max_depth": [4, 8, None],
            "model__min_samples_leaf": [5, 15, 30],
        }
    elif model_name == "Random Forest":
        model, scale_numeric, grid = RandomForestRegressor(
            n_estimators=200,
            min_samples_leaf=2,
            random_state=RANDOM_STATE,
            n_jobs=1,
        ), False, {}
    elif model_name == "Gradient Boosting":
        model, scale_numeric, grid = GradientBoostingRegressor(
            n_estimators=120,
            learning_rate=0.05,
            max_depth=2,
            random_state=RANDOM_STATE,
        ), False, {}
    else:
        raise ValueError(f"Không hỗ trợ mô hình: {model_name}")

    pipeline = _build_pipeline(model, scale_numeric=scale_numeric)
    if log_target:
        estimator: Any = TransformedTargetRegressor(
            regressor=pipeline,
            func=np.log1p,
            inverse_func=np.expm1,
            check_inverse=False,
        )
        grid = {f"regressor__{key}": values for key, values in grid.items()}
    else:
        estimator = pipeline
    return estimator, grid


def _select_hyperparameters(
    estimator: Any,
    parameter_grid: dict[str, list[Any]],
    X_train: pd.DataFrame,
    y_train: pd.Series,
) -> tuple[Any, str]:
    if not parameter_grid:
        return estimator, "tham số mặc định đã khai báo"

    search = GridSearchCV(
        estimator=estimator,
        param_grid=parameter_grid,
        scoring="neg_mean_absolute_error",
        cv=3,
        n_jobs=1,
        refit=True,
    )
    search.fit(X_train, y_train)
    return search.best_estimator_, str(search.best_params_)


def _iqr_bounds(values: pd.Series) -> dict[str, float]:
    """Tính ngưỡng IQR từ nhãn của tập fit hiện tại."""
    q1, q3 = values.quantile([0.25, 0.75])
    iqr = q3 - q1
    return {
        "lower": max(0.0, float(q1 - 1.5 * iqr)),
        "upper": float(q3 + 1.5 * iqr),
    }


def _winsorize_target(values: pd.Series, bounds: dict[str, float]) -> pd.Series:
    return values.clip(lower=bounds["lower"], upper=bounds["upper"])


def _cross_validation_metrics(
    estimator: Any,
    X_train: pd.DataFrame,
    y_actual: pd.Series,
) -> dict[str, float]:
    """CV 5-fold; fit IQR trên fold-train, chấm điểm theo giá gốc."""
    splitter = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    fold_metrics: list[dict[str, float]] = []
    for train_indices, validation_indices in splitter.split(X_train):
        fold_estimator = clone(estimator)
        fold_y_train = y_actual.iloc[train_indices]
        fold_bounds = _iqr_bounds(fold_y_train)
        fold_estimator.fit(
            X_train.iloc[train_indices],
            _winsorize_target(fold_y_train, fold_bounds),
        )
        prediction = fold_estimator.predict(X_train.iloc[validation_indices])
        fold_metrics.append(
            calculate_metrics(
                y_actual.iloc[validation_indices].to_numpy(),
                prediction,
            )
        )

    summary: dict[str, float] = {}
    for metric in ("mae", "rmse", "r2"):
        values = np.asarray([fold[metric] for fold in fold_metrics])
        summary[f"cv_{metric}_mean"] = float(values.mean())
        summary[f"cv_{metric}_std"] = float(values.std(ddof=1))
    return summary


def train_and_compare(data_path: Path = PROCESSED_PATH) -> pd.DataFrame:
    """So sánh năm mô hình trên target gốc và log1p."""
    if not data_path.exists():
        prepare_model_data(output_path=data_path)
    data = pd.read_csv(data_path, encoding="utf-8-sig")
    X = data[FEATURE_COLUMNS].copy()
    y_target = data[TARGET_COLUMN].astype(float)
    y_actual = data[RAW_TARGET_COLUMN].astype(float)
    if not np.array_equal(y_target.to_numpy(), y_actual.to_numpy()):
        raise ValueError("gia_ty và gia_ty_original phải giữ cùng giá trị gốc.")
    indices = np.arange(len(data))
    train_indices, test_indices = train_test_split(
        indices,
        test_size=0.2,
        random_state=RANDOM_STATE,
    )
    X_train = X.iloc[train_indices].reset_index(drop=True)
    X_test = X.iloc[test_indices].reset_index(drop=True)
    y_actual_train = y_actual.iloc[train_indices].reset_index(drop=True)
    y_actual_test = y_actual.iloc[test_indices].reset_index(drop=True)
    target_iqr_bounds = _iqr_bounds(y_actual_train)
    y_fit_train = _winsorize_target(y_actual_train, target_iqr_bounds)
    print(
        "Training target IQR bounds:",
        target_iqr_bounds,
    )

    model_names = [
        "Linear Regression",
        "Ridge",
        "Decision Tree",
        "Random Forest",
        "Gradient Boosting",
    ]
    result_rows: list[dict[str, Any]] = []
    fitted_models: dict[str, Any] = {}
    predictions: dict[str, np.ndarray] = {}

    for model_name in model_names:
        for target_mode, log_target in [
            ("raw gia_ty", False),
            ("log1p(gia_ty)", True),
        ]:
            estimator, parameter_grid = _build_estimator(model_name, log_target)
            estimator, chosen_parameters = _select_hyperparameters(
                estimator,
                parameter_grid,
                X_train,
                y_actual_train,
            )
            cv_summary = _cross_validation_metrics(
                estimator,
                X_train,
                y_actual_train,
            )
            estimator.fit(X_train, y_fit_train)
            train_prediction = estimator.predict(X_train)
            test_prediction = estimator.predict(X_test)
            train_metrics = calculate_metrics(
                y_actual_train.to_numpy(), train_prediction
            )
            test_metrics = calculate_metrics(
                y_actual_test.to_numpy(), test_prediction
            )
            key = f"{model_name} | {target_mode}"
            fitted_models[key] = estimator
            predictions[key] = test_prediction
            result_rows.append(
                {
                    "model": model_name,
                    "target_transform": target_mode,
                    **{f"train_{k}": v for k, v in train_metrics.items()},
                    **{f"test_{k}": v for k, v in test_metrics.items()},
                    **cv_summary,
                    "parameters": chosen_parameters,
                    "target_iqr_upper_train": target_iqr_bounds["upper"],
                }
            )
            print(
                f"{key}: test MAE={test_metrics['mae']:.3f}, "
                f"RMSE={test_metrics['rmse']:.3f}, R2={test_metrics['r2']:.3f}"
            )

    results = pd.DataFrame(result_rows)
    results = results.sort_values(
        ["cv_mae_mean", "cv_mae_std"], ascending=[True, True]
    ).reset_index(drop=True)
    results.insert(0, "cv_rank", np.arange(1, len(results) + 1))
    results["selected"] = False
    results.loc[0, "selected"] = True

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(COMPARISON_PATH, index=False, encoding="utf-8-sig")

    best_key = (
        f"{results.loc[0, 'model']} | {results.loc[0, 'target_transform']}"
    )
    best_model = fitted_models[best_key]
    best_pipeline = (
        best_model.regressor_
        if hasattr(best_model, "regressor_")
        else best_model
    )
    area_winsorizer = best_pipeline.named_steps["preprocessor"].named_transformers_[
        "area"
    ].named_steps["iqr_winsorizer"]
    joblib.dump(
        {
            "pipeline": best_model,
            "feature_columns": FEATURE_COLUMNS,
            "target_column": TARGET_COLUMN,
            "target_iqr_bounds_train": target_iqr_bounds,
            "area_iqr_bounds_train": {
                "lower": area_winsorizer.lower_bound_,
                "upper": area_winsorizer.upper_bound_,
            },
            "best_model": best_key,
        },
        MODEL_PATH,
    )
    save_evaluation_figures(
        y_actual_test.to_numpy(),
        predictions[best_key],
        best_model,
        FIGURES_DIR,
        best_key,
    )

    forest_rows = results.loc[results["model"] == "Random Forest"]
    forest_best = forest_rows.sort_values("cv_mae_mean").iloc[0]
    forest_key = f"Random Forest | {forest_best['target_transform']}"
    from src.bai_tap_4.evaluate import save_feature_plots

    save_feature_plots(
        fitted_models[forest_key],
        FIGURES_DIR,
        forest_key,
    )
    linear_rows = results.loc[results["model"].isin(["Linear Regression", "Ridge"])]
    linear_best = linear_rows.sort_values("cv_mae_mean").iloc[0]
    linear_key = f"{linear_best['model']} | {linear_best['target_transform']}"
    save_feature_plots(
        fitted_models[linear_key],
        FIGURES_DIR,
        linear_key,
    )

    print(f"\nSelected by CV MAE: {best_key}")
    print(f"Comparison table: {COMPARISON_PATH}")
    print(f"Saved model: {MODEL_PATH}")
    return results


def run_classification_extension(data_path: Path = PROCESSED_PATH) -> pd.DataFrame:
    """Phân loại phân khúc theo tertile train, không ghi nhãn theo test."""
    data = pd.read_csv(data_path, encoding="utf-8-sig")
    X = data[FEATURE_COLUMNS].copy()
    target = data[TARGET_COLUMN].astype(float)
    indices = np.arange(len(data))
    train_indices, test_indices = train_test_split(
        indices,
        test_size=0.2,
        random_state=RANDOM_STATE,
    )
    X_train = X.iloc[train_indices].reset_index(drop=True)
    X_test = X.iloc[test_indices].reset_index(drop=True)
    y_train_value = target.iloc[train_indices].reset_index(drop=True)
    y_test_value = target.iloc[test_indices].reset_index(drop=True)
    lower, upper = y_train_value.quantile([1 / 3, 2 / 3]).to_numpy()

    labels = ["Thấp", "Trung bình", "Cao"]
    y_train = pd.cut(
        y_train_value,
        bins=[-np.inf, lower, upper, np.inf],
        labels=labels,
        include_lowest=True,
        duplicates="drop",
    )
    y_test = pd.cut(
        y_test_value,
        bins=[-np.inf, lower, upper, np.inf],
        labels=labels,
        include_lowest=True,
        duplicates="drop",
    )
    if y_train.isna().any() or y_test.isna().any() or y_train.nunique() != 3:
        raise ValueError(
            "Không tạo được đủ ba phân khúc; kiểm tra phân phối target và tertile."
        )

    classifiers: dict[str, Any] = {
        "Logistic Regression": LogisticRegression(
            max_iter=1500,
            class_weight="balanced",
        ),
        "Decision Tree Classifier": DecisionTreeClassifier(
            max_depth=8,
            min_samples_leaf=15,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        ),
        "Random Forest Classifier": RandomForestClassifier(
            n_estimators=200,
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=1,
        ),
    }

    rows: list[dict[str, Any]] = []
    predictions: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for model_name, classifier in classifiers.items():
        estimator = Pipeline(
            [
                ("preprocessor", build_preprocessor(scale_numeric=True)),
                ("model", classifier),
            ]
        )
        estimator.fit(X_train, y_train)
        predicted = estimator.predict(X_test)
        probabilities = estimator.predict_proba(X_test)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_test,
            predicted,
            labels=labels,
            average="macro",
            zero_division=0,
        )
        rows.append(
            {
                "model": model_name,
                "accuracy": float(accuracy_score(y_test, predicted)),
                "precision_macro": float(precision),
                "recall_macro": float(recall),
                "f1_macro": float(f1),
                "roc_auc_ovr_macro": float(
                    roc_auc_score(
                        y_test,
                        probabilities,
                        labels=estimator.named_steps["model"].classes_,
                        multi_class="ovr",
                        average="macro",
                    )
                ),
                "train_tertile_lower": float(lower),
                "train_tertile_upper": float(upper),
            }
        )
        predictions[model_name] = (y_test.to_numpy(), predicted)

    results = pd.DataFrame(rows).sort_values(
        "f1_macro", ascending=False
    ).reset_index(drop=True)
    best_name = str(results.loc[0, "model"])
    actual, predicted = predictions[best_name]
    save_confusion_matrix(
        actual,
        predicted,
        labels,
        FIGURES_DIR / "classification_confusion_matrix.png",
        best_name,
    )
    print(f"Classification tertiles (train): {lower:.3f}, {upper:.3f} billion VND")
    return results


def main() -> None:
    if not PROCESSED_PATH.exists():
        _, report = prepare_model_data()
        print("Prepared rows:", report["rows"])
        print("Reference IQR bounds:", report["reference_iqr_bounds"])
        print("Observed outliers:", report["observed_outliers"])
    results = train_and_compare()
    print(
        results[
            [
                "cv_rank",
                "model",
                "target_transform",
                "test_mae",
                "test_rmse",
                "test_r2",
                "cv_mae_mean",
                "cv_mae_std",
                "selected",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
