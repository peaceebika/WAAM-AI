from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .experimental_models import FEATURE_NAMES, ExperimentalModelStatus


HEIGHT_RMSE_MM = 0.8347786871512674
WIDTH_RMSE_MM = 0.6870330937455026
_MIN_SCORE_SCALE = 1e-9
_CONFIG_DECIMALS = 8


@dataclass(frozen=True)
class ExploratorySearchResult:
    ranked_candidates: pd.DataFrame
    all_candidates: pd.DataFrame
    current_setting: pd.DataFrame


def load_training_candidates(path: str | Path) -> pd.DataFrame:
    data = pd.read_csv(path)
    required = set(FEATURE_NAMES + ["partition"])
    missing = sorted(required.difference(data.columns))
    if missing:
        raise ValueError(f"Training dataset is missing required columns: {missing}")
    training = data.loc[data["partition"] == "train", FEATURE_NAMES].copy()
    if training.empty:
        raise ValueError("No training-partition process settings are available.")
    if training.isna().any().any():
        raise ValueError("Training process settings contain missing values.")
    if not np.isfinite(training.to_numpy(dtype=float)).all():
        raise ValueError("Training process settings must all be finite.")
    return training.reset_index(drop=True)


def load_held_out_metrics(path: str | Path) -> dict[str, dict[str, float]]:
    data = pd.read_csv(path)
    required = {"target", "model", "test_mae", "test_rmse"}
    missing = sorted(required.difference(data.columns))
    if missing:
        raise ValueError(f"Model-comparison file is missing required columns: {missing}")
    selected = data.loc[data["model"] == "Random Forest"]
    metrics = {}
    for target, label in (("height", "height"), ("width", "width")):
        rows = selected.loc[selected["target"] == target]
        if len(rows) != 1:
            raise ValueError(f"Expected one held-out Random Forest result for {target}.")
        mae, rmse = float(rows.iloc[0]["test_mae"]), float(rows.iloc[0]["test_rmse"])
        if not np.isfinite([mae, rmse]).all() or mae < 0 or rmse < 0:
            raise ValueError(f"Held-out metrics for {target} are invalid.")
        metrics[label] = {"mae": mae, "rmse": rmse}
    return metrics


def normalized_objective(
    height_error_mm: float,
    width_error_mm: float,
    height_tolerance_mm: float,
    width_tolerance_mm: float,
    height_weight: float,
    width_weight: float,
    height_rmse_mm: float = HEIGHT_RMSE_MM,
    width_rmse_mm: float = WIDTH_RMSE_MM,
) -> tuple[float, float, float]:
    values = np.asarray(
        [
            height_error_mm,
            width_error_mm,
            height_tolerance_mm,
            width_tolerance_mm,
            height_weight,
            width_weight,
            height_rmse_mm,
            width_rmse_mm,
        ],
        dtype=float,
    )
    if not np.isfinite(values).all():
        raise ValueError("Errors, tolerances, weights, and RMSE scales must be finite.")
    if height_tolerance_mm < 0 or width_tolerance_mm < 0:
        raise ValueError("Tolerances cannot be negative.")
    if height_weight < 0 or width_weight < 0 or height_weight + width_weight <= 0:
        raise ValueError("Objective weights must be non-negative and not both zero.")
    if height_rmse_mm < 0 or width_rmse_mm < 0:
        raise ValueError("RMSE scales cannot be negative.")

    height_scale = (
        height_tolerance_mm
        if height_tolerance_mm > 0
        else max(height_rmse_mm, _MIN_SCORE_SCALE)
    )
    width_scale = (
        width_tolerance_mm
        if width_tolerance_mm > 0
        else max(width_rmse_mm, _MIN_SCORE_SCALE)
    )
    height_normalized = abs(height_error_mm) / height_scale
    width_normalized = abs(width_error_mm) / width_scale
    score = (
        height_weight * height_normalized + width_weight * width_normalized
    ) / (height_weight + width_weight)
    return height_normalized, width_normalized, score


def classify_training_support(
    parameters: dict[str, float],
    training_candidates: pd.DataFrame,
) -> tuple[str, float, int]:
    if not isinstance(training_candidates, pd.DataFrame):
        raise TypeError("Training candidates must be provided as a DataFrame.")
    raw_candidates = training_candidates[FEATURE_NAMES].apply(pd.to_numeric, errors="raise")
    candidates = _validated_candidates(raw_candidates)
    current = _validated_parameters(parameters)
    matrix = candidates[FEATURE_NAMES].to_numpy(dtype=float)
    vector = np.asarray([current[name] for name in FEATURE_NAMES], dtype=float)
    scales = _feature_scales(matrix)
    distances = np.sqrt(np.mean(((matrix - vector) / scales) ** 2, axis=1))
    nearest_index = int(np.argmin(distances))
    nearest_distance = float(distances[nearest_index])
    exact = np.allclose(matrix[nearest_index], vector, rtol=0.0, atol=10 ** -_CONFIG_DECIMALS)

    if exact:
        matching_observations = np.isclose(
            raw_candidates.to_numpy(dtype=float),
            vector,
            rtol=0.0,
            atol=10 ** -_CONFIG_DECIMALS,
        ).all(axis=1)
        return (
            "Observed training configuration",
            nearest_distance,
            int(matching_observations.sum()),
        )

    threshold = _support_distance_threshold(matrix, scales)
    if nearest_distance <= threshold:
        return "Near observed training configurations", nearest_distance, 0
    return "Poorly supported by training data", nearest_distance, 0


def search_observed_process_settings(
    model_status: ExperimentalModelStatus,
    training_data: pd.DataFrame,
    current_parameters: dict[str, float],
    target_height_mm: float,
    target_width_mm: float,
    height_tolerance_mm: float,
    width_tolerance_mm: float,
    height_weight: float = 1.0,
    width_weight: float = 1.0,
    max_adjustment: dict[str, float | None] | None = None,
    top_n: int = 10,
    height_rmse_mm: float = HEIGHT_RMSE_MM,
    width_rmse_mm: float = WIDTH_RMSE_MM,
) -> ExploratorySearchResult:
    _validate_request(
        model_status,
        target_height_mm,
        target_width_mm,
        height_tolerance_mm,
        width_tolerance_mm,
        height_weight,
        width_weight,
        top_n,
        height_rmse_mm,
        width_rmse_mm,
    )
    full_training_candidates = _validated_candidates(training_data)
    candidates = full_training_candidates.copy()
    current = _validated_parameters(current_parameters)
    constraints = _validated_adjustments(max_adjustment)

    counts = (
        training_data[FEATURE_NAMES]
        .assign(**{
            name: pd.to_numeric(training_data[name], errors="raise")
            for name in FEATURE_NAMES
        })
        .groupby(FEATURE_NAMES, dropna=False)
        .size()
        .rename("training_observation_count")
        .reset_index()
    )
    candidates = candidates.merge(counts, on=FEATURE_NAMES, how="left")
    for name, maximum_delta in constraints.items():
        if maximum_delta is not None:
            candidates = candidates.loc[
                (candidates[name] - current[name]).abs() <= maximum_delta + 1e-12
            ]
    candidates = candidates.reset_index(drop=True)
    if candidates.empty:
        raise ValueError(
            "No observed training configurations satisfy the selected adjustment limits."
        )

    candidate_results = _evaluate_settings(
        candidates,
        model_status,
        target_height_mm,
        target_width_mm,
        height_tolerance_mm,
        width_tolerance_mm,
        height_weight,
        width_weight,
        height_rmse_mm,
        width_rmse_mm,
        current,
        _feature_scales(full_training_candidates.to_numpy(dtype=float)),
    )
    candidate_results = candidate_results.sort_values(
        ["combined_objective_score", "distance_from_current", *FEATURE_NAMES],
        kind="mergesort",
    ).reset_index(drop=True)
    candidate_results.insert(0, "rank", np.arange(1, len(candidate_results) + 1))
    candidate_results["ranking_reason"] = candidate_results.apply(
        _ranking_reason, axis=1
    )

    current_frame = pd.DataFrame([current], columns=FEATURE_NAMES)
    current_frame["training_observation_count"] = 0
    current_result = _evaluate_settings(
        current_frame,
        model_status,
        target_height_mm,
        target_width_mm,
        height_tolerance_mm,
        width_tolerance_mm,
        height_weight,
        width_weight,
        height_rmse_mm,
        width_rmse_mm,
        current,
        _feature_scales(full_training_candidates.to_numpy(dtype=float)),
    )
    support, distance, observation_count = classify_training_support(
        current, training_data
    )
    current_result["support_status"] = support
    current_result["nearest_support_distance"] = distance
    current_result["training_observation_count"] = observation_count
    current_result.insert(0, "rank", "Current")
    current_result["ranking_reason"] = (
        "Baseline only; not ranked among observed training configurations."
    )

    return ExploratorySearchResult(
        ranked_candidates=candidate_results.head(top_n).copy(),
        all_candidates=candidate_results,
        current_setting=current_result,
    )


def results_to_csv(results: pd.DataFrame) -> bytes:
    if not isinstance(results, pd.DataFrame):
        raise TypeError("CSV export requires a pandas DataFrame.")
    return results.to_csv(index=False).encode("utf-8")


def _validate_request(
    model_status: ExperimentalModelStatus,
    target_height_mm: float,
    target_width_mm: float,
    height_tolerance_mm: float,
    width_tolerance_mm: float,
    height_weight: float,
    width_weight: float,
    top_n: int,
    height_rmse_mm: float,
    width_rmse_mm: float,
) -> None:
    if model_status.state != "EXPERIMENTAL_MODEL_LOADED":
        raise ValueError("Exploratory research tuning requires the experimental model pair.")
    if model_status.height_metadata is None or model_status.width_metadata is None:
        raise ValueError("Experimental model metadata is unavailable.")
    if (
        model_status.height_metadata.get("features") != FEATURE_NAMES
        or model_status.width_metadata.get("features") != FEATURE_NAMES
    ):
        raise ValueError("Model feature ordering does not match the tuning search.")
    if (
        not callable(getattr(model_status.height_model, "predict", None))
        or not callable(getattr(model_status.width_model, "predict", None))
    ):
        raise ValueError("Experimental model pair is not available.")

    numeric = np.asarray(
        [
            target_height_mm,
            target_width_mm,
            height_tolerance_mm,
            width_tolerance_mm,
            height_weight,
            width_weight,
            height_rmse_mm,
            width_rmse_mm,
        ],
        dtype=float,
    )
    if not np.isfinite(numeric).all():
        raise ValueError("Targets, tolerances, weights, and RMSE scales must be finite.")
    if target_height_mm <= 0 or target_width_mm <= 0:
        raise ValueError("Target height and width must be greater than zero.")
    if height_tolerance_mm < 0 or width_tolerance_mm < 0:
        raise ValueError("Tolerances cannot be negative.")
    if height_weight < 0 or width_weight < 0 or height_weight + width_weight <= 0:
        raise ValueError("Weights must be non-negative and not both zero.")
    if height_rmse_mm < 0 or width_rmse_mm < 0:
        raise ValueError("RMSE scales cannot be negative.")
    if isinstance(top_n, bool) or not isinstance(top_n, int) or top_n <= 0:
        raise ValueError("top_n must be a positive integer.")


def _validated_candidates(training_data: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(training_data, pd.DataFrame):
        raise TypeError("Training candidates must be provided as a DataFrame.")
    missing = [name for name in FEATURE_NAMES if name not in training_data.columns]
    if missing:
        raise ValueError(f"Training candidates are missing features: {missing}")
    result = training_data[FEATURE_NAMES].copy()
    result = result.apply(pd.to_numeric, errors="raise")
    if result.empty or result.isna().any().any():
        raise ValueError("At least one complete training process configuration is required.")
    if not np.isfinite(result.to_numpy(dtype=float)).all():
        raise ValueError("Training configurations must be finite.")
    result = result.round(_CONFIG_DECIMALS).drop_duplicates().reset_index(drop=True)
    if result.empty:
        raise ValueError("No unique training process configurations are available.")
    return result


def _validated_parameters(parameters: dict[str, float]) -> dict[str, float]:
    if not isinstance(parameters, dict):
        raise TypeError("Current process parameters must be supplied as a mapping.")
    missing = [name for name in FEATURE_NAMES if name not in parameters]
    if missing:
        raise ValueError(f"Current process parameters are missing: {missing}")
    result = {}
    for name in FEATURE_NAMES:
        try:
            result[name] = float(parameters[name])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be a finite number.") from exc
    if not np.isfinite(list(result.values())).all():
        raise ValueError("Current process parameters must be finite.")
    return result


def _validated_adjustments(
    adjustments: dict[str, float | None] | None,
) -> dict[str, float | None]:
    if adjustments is None:
        return {}
    if not isinstance(adjustments, dict):
        raise TypeError("Parameter adjustment constraints must be a mapping.")
    unknown = sorted(set(adjustments).difference(FEATURE_NAMES))
    if unknown:
        raise ValueError(f"Unknown process-parameter constraints: {unknown}")
    validated = {}
    for name, value in adjustments.items():
        if value is None:
            validated[name] = None
            continue
        try:
            delta = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Maximum adjustment for {name} must be numeric.") from exc
        if not np.isfinite(delta) or delta < 0:
            raise ValueError(f"Maximum adjustment for {name} must be finite and non-negative.")
        validated[name] = delta
    return validated


def _feature_scales(matrix: np.ndarray) -> np.ndarray:
    ranges = np.ptp(matrix, axis=0)
    return np.where(ranges > 0, ranges, 1.0)


def _support_distance_threshold(matrix: np.ndarray, scales: np.ndarray) -> float:
    if len(matrix) < 2:
        return 0.0
    distances = np.sqrt(
        np.mean(((matrix[:, None, :] - matrix[None, :, :]) / scales) ** 2, axis=2)
    )
    np.fill_diagonal(distances, np.inf)
    nearest_neighbor_distances = np.min(distances, axis=1)
    return float(np.quantile(nearest_neighbor_distances, 0.95))


def _evaluate_settings(
    settings: pd.DataFrame,
    model_status: ExperimentalModelStatus,
    target_height_mm: float,
    target_width_mm: float,
    height_tolerance_mm: float,
    width_tolerance_mm: float,
    height_weight: float,
    width_weight: float,
    height_rmse_mm: float,
    width_rmse_mm: float,
    current_parameters: dict[str, float],
    distance_scales: np.ndarray,
) -> pd.DataFrame:
    features = settings[FEATURE_NAMES].loc[:, FEATURE_NAMES]
    predicted_height = _predict_vector(model_status.height_model, features, "height")
    predicted_width = _predict_vector(model_status.width_model, features, "width")
    result = settings.copy()
    result["predicted_height_mm"] = predicted_height
    result["predicted_width_mm"] = predicted_width
    result["height_deviation_mm"] = predicted_height - target_height_mm
    result["width_deviation_mm"] = predicted_width - target_width_mm

    score_values = [
        normalized_objective(
            height_error,
            width_error,
            height_tolerance_mm,
            width_tolerance_mm,
            height_weight,
            width_weight,
            height_rmse_mm,
            width_rmse_mm,
        )
        for height_error, width_error in zip(
            result["height_deviation_mm"], result["width_deviation_mm"]
        )
    ]
    result["normalized_height_error"] = [value[0] for value in score_values]
    result["normalized_width_error"] = [value[1] for value in score_values]
    result["combined_objective_score"] = [value[2] for value in score_values]
    result["height_within_tolerance"] = (
        result["height_deviation_mm"].abs() <= height_tolerance_mm + 1e-12
    )
    result["width_within_tolerance"] = (
        result["width_deviation_mm"].abs() <= width_tolerance_mm + 1e-12
    )
    result["both_within_tolerance"] = (
        result["height_within_tolerance"] & result["width_within_tolerance"]
    )
    result["tolerance_status"] = result.apply(_tolerance_status, axis=1)
    result["distance_from_current"] = np.sqrt(
        np.mean(
            (
                (
                    result[FEATURE_NAMES].to_numpy(dtype=float)
                    - np.asarray([current_parameters[name] for name in FEATURE_NAMES])
                )
                / distance_scales
            )
            ** 2,
            axis=1,
        )
    )

    statuses, distances = [], []
    for _ in settings[FEATURE_NAMES].to_numpy(dtype=float):
        statuses.append("Observed training configuration")
        distances.append(0.0)
    result["support_status"] = statuses
    result["nearest_support_distance"] = distances
    return result


def _predict_vector(model: Any, features: pd.DataFrame, target_name: str) -> np.ndarray:
    predictions = np.asarray(model.predict(features.loc[:, FEATURE_NAMES]), dtype=float)
    if predictions.ndim == 2 and predictions.shape[1] == 1:
        predictions = predictions[:, 0]
    if predictions.shape != (len(features),):
        raise ValueError(
            f"The {target_name} model must return one scalar prediction per candidate."
        )
    if not np.isfinite(predictions).all():
        raise ValueError(f"The {target_name} model returned non-finite predictions.")
    return predictions


def _tolerance_status(row: pd.Series) -> str:
    if row["height_within_tolerance"] and row["width_within_tolerance"]:
        return "Both within requested tolerances"
    if not row["height_within_tolerance"] and not row["width_within_tolerance"]:
        return "Both outside requested tolerances"
    if not row["height_within_tolerance"]:
        return "Height outside requested tolerance"
    return "Width outside requested tolerance"


def _ranking_reason(row: pd.Series) -> str:
    if row["both_within_tolerance"]:
        status = "both requested tolerances met"
    elif row["height_within_tolerance"]:
        status = "height tolerance met; width remains outside tolerance"
    elif row["width_within_tolerance"]:
        status = "width tolerance met; height remains outside tolerance"
    else:
        status = "both predictions remain outside requested tolerances"
    return (
        f"Ranked by weighted normalized prediction error; {status}. "
        "Candidate is an observed training configuration."
    )
