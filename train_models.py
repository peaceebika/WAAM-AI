from __future__ import absolute_import

import json
import platform
import sys
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold, cross_validate
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "processed" / "combined_height_width.csv"
RESULTS_DIR = ROOT / "data" / "model_results"
MODEL_DIR = ROOT / "models"
FEATURES = [
    "Voltage",
    "Wire Feed Speed",
    "Travel Speed (mm/min)",
    "CTWD (mm)",
]
TARGETS = {
    "height": ("AvH_mm", "VarH_mm2"),
    "width": ("AvW_mm", "VarW_mm2"),
}


def make_models(random_state: int = 42):
    return {
        "Linear Regression": Pipeline([
            ("scaler", StandardScaler()),
            ("model", LinearRegression()),
        ]),
        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=None,
            min_samples_leaf=2,
            random_state=random_state,
            n_jobs=-1,
        ),
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=2,
            random_state=random_state,
        ),
        "MLP": Pipeline([
            ("scaler", StandardScaler()),
            ("model", MLPRegressor(
                hidden_layer_sizes=(32, 16),
                activation="relu",
                solver="adam",
                alpha=0.001,
                learning_rate_init=0.001,
                max_iter=5000,
                random_state=random_state,
            )),
        ]),
    }


def rmse(y_true, y_pred):
    return float(mean_squared_error(y_true, y_pred) ** 0.5)


def evaluate_target(data, target_name, target_column):
    train = data[data["partition"] == "train"].copy()
    test = data[data["partition"] == "held_out"].copy()

    x_train = train[FEATURES]
    y_train = train[target_column]
    x_test = test[FEATURES]
    y_test = test[target_column]

    cv = GroupKFold(n_splits=min(5, train["process_group"].nunique()))
    rows = []
    predictions = {}

    for model_name, model in make_models().items():
        cv_mae = []
        cv_rmse = []
        cv_r2 = []
        splits = cv.split(x_train, y_train, groups=train["process_group"])
        for fold_train, fold_valid in splits:
            fitted = make_models()[model_name]
            fitted.fit(x_train.iloc[fold_train], y_train.iloc[fold_train])
            fold_prediction = fitted.predict(x_train.iloc[fold_valid])
            cv_mae.append(mean_absolute_error(y_train.iloc[fold_valid], fold_prediction))
            cv_rmse.append(rmse(y_train.iloc[fold_valid], fold_prediction))
            cv_r2.append(r2_score(y_train.iloc[fold_valid], fold_prediction))

        # Recreate because make_models() objects cannot safely be reused across folds.
        final_model = make_models()[model_name]
        final_model.fit(x_train, y_train)
        test_prediction = final_model.predict(x_test)

        predictions[model_name] = test_prediction
        rows.append({
            "target": target_name,
            "model": model_name,
            "train_sample_count": len(train),
            "test_sample_count": len(test),
            "cv_train_process_group_count": train["process_group"].nunique(),
            "cv_fold_count": cv.n_splits,
            "cv_mae_mean": float(np.mean(cv_mae)),
            "cv_rmse_mean": float(np.mean(cv_rmse)),
            "cv_r2_mean": float(np.mean(cv_r2)),
            "test_mae": mean_absolute_error(y_test, test_prediction),
            "test_rmse": rmse(y_test, test_prediction),
            "test_r2": r2_score(y_test, test_prediction),
        })

    return pd.DataFrame(rows), test, y_test, predictions


def plot_actual_vs_predicted(
    target_name,
    y_test,
    predictions,
):
    plt.figure(figsize=(10, 7))
    all_values = list(np.asarray(y_test))
    for values in predictions.values():
        all_values.extend(np.asarray(values).tolist())
    limits = (min(all_values), max(all_values))

    for index, (model_name, predicted) in enumerate(predictions.items(), start=1):
        plt.subplot(2, 2, index)
        plt.scatter(y_test, predicted, alpha=0.75)
        plt.plot(limits, limits, "k--", linewidth=1)
        plt.xlabel("Actual")
        plt.ylabel("Predicted")
        plt.title(model_name)
        plt.grid(alpha=0.2)

    plt.suptitle(f"{target_name} - Actual vs Predicted")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / f"{target_name}_actual_vs_predicted.png", dpi=180)
    plt.close()


def plot_residuals(target_name, y_test, predictions):
    plt.figure(figsize=(10, 7))
    for index, (model_name, predicted) in enumerate(predictions.items(), start=1):
        residuals = np.asarray(y_test) - np.asarray(predicted)
        plt.subplot(2, 2, index)
        plt.scatter(predicted, residuals, alpha=0.75)
        plt.axhline(0, color="black", linestyle="--", linewidth=1)
        plt.xlabel("Predicted")
        plt.ylabel("Residual")
        plt.title(model_name)
        plt.grid(alpha=0.2)

    plt.suptitle(f"{target_name} - Residual Plots")
    plt.tight_layout()
    plt.savefig(RESULTS_DIR / f"{target_name}_residuals.png", dpi=180)
    plt.close()


def save_model(model_name, model, target_name, metadata):
    final_model = make_models()[model_name]
    data = pd.read_csv(DATA_PATH)
    train = data[data["partition"] == "train"]
    target_column = metadata["target_column"]
    final_model.fit(train[FEATURES], train[target_column])
    filename = f"provisional_{target_name}_{model_name.lower().replace(' ', '_')}.joblib"
    path = MODEL_DIR / filename
    joblib.dump(final_model, path)
    metadata_payload = {
        "model_file": filename,
        "model_name": model_name,
        "target_name": target_name,
        "target_column": target_column,
        "target_definition": metadata["target_definition"],
        "features": FEATURES,
        "training_rows": len(train),
        "held_out_rows": int((data["partition"] == "held_out").sum()),
        "process_group_column": "process_group",
        "random_state": 42,
        "status": "PROVISIONAL_RESEARCH_TARGET_NOT_PHYSICALLY_VALIDATED",
        "production_enabled": False,
        "automatic_recommendations_enabled": False,
        "scikit_learn_version": sklearn.__version__,
        "python_version": sys.version,
        "platform": platform.platform(),
        "limitations": [
            "PH/PL and lower-plus-upper height aggregation remain unconfirmed.",
            "W0-W4 and the 35-point equal-weight width mean remain unconfirmed.",
            "No external validation was performed.",
            "No interpass-temperature or ANSYS inputs were used.",
            "The 127-row paired set is a small pilot dataset.",
        ],
    }
    joblib.dump(metadata_payload, MODEL_DIR / f"{path.stem}_metadata.joblib")
    with (MODEL_DIR / f"{path.stem}_metadata.json").open("w", encoding="utf-8") as handle:
        json.dump(metadata_payload, handle, indent=2)


def main():
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(DATA_PATH)

    required = set(FEATURES + ["AvH_mm", "VarH_mm2", "AvW_mm", "VarW_mm2", "process_group", "partition"])
    missing = sorted(required.difference(data.columns))
    if missing:
        raise RuntimeError(f"Missing required columns: {missing}")
    if data[list(required)].isna().any().any():
        raise RuntimeError("Required inputs or targets contain missing values.")

    all_results = []
    metadata_defs = {
        "height": (
            "AvH_mm",
            "Provisional mean of seven reconciled G:M profile values "
            "(PH,P1,P2,P3,P4,P5,PL); G:M sum lower_plus_upper where the workbook formula applies.",
        ),
        "width": (
            "AvW_mm",
            "Provisional equal-weight mean of 35 complete width-grid values across "
            "PH,P1,P2,P3,P4,P5,PL and W0,W1,W2,W3,W4.",
        ),
    }

    for target_name, (target_column, target_definition) in metadata_defs.items():
        result, test, y_test, predictions = evaluate_target(
            data, target_name, target_column
        )
        all_results.append(result)
        plot_actual_vs_predicted(target_name, y_test, predictions)
        plot_residuals(target_name, y_test, predictions)

        test_predictions = pd.DataFrame({
            "experiment_id": test["experiment_id"].values,
            "source_sheet": test["source_sheet"].values,
            "source_row": test["source_row"].values,
            "process_group": test["process_group"].values,
            "actual": y_test.values,
        })
        for model_name, predicted in predictions.items():
            test_predictions[model_name] = predicted
        test_predictions.to_csv(
            RESULTS_DIR / f"{target_name}_test_predictions.csv", index=False
        )

    comparison = pd.concat(all_results, ignore_index=True)
    comparison.to_csv(RESULTS_DIR / "model_comparison.csv", index=False)

    best_rows = []
    for target_name in ("height", "width"):
        subset = comparison[comparison["target"] == target_name].copy()
        best = subset.sort_values(["test_rmse", "test_mae", "test_r2"], ascending=[True, True, False]).iloc[0]
        best_rows.append(best)
        save_model(
            best["model"],
            None,
            target_name,
            {
                "target_column": metadata_defs[target_name][0],
                "target_definition": metadata_defs[target_name][1],
            },
        )

    pd.DataFrame(best_rows).to_csv(
        RESULTS_DIR / "best_models.csv", index=False
    )
    print(comparison.to_string(index=False))
    print(pd.DataFrame(best_rows).to_string(index=False))


if __name__ == "__main__":
    main()
