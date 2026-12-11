from dataclasses import dataclass
from itertools import product
from typing import Protocol

import pandas as pd

from .comparison import compare_geometry
from .config import AppConfig


class Predictor(Protocol):
    def predict(self, features): ...


@dataclass(frozen=True)
class Recommendation:
    parameters: dict[str, float] | None
    comparison_status: str
    message: str


def recommend_parameters(
    predictor: Predictor,
    base_parameters: dict[str, float],
    target_height_mm: float,
    target_width_mm: float,
    height_tolerance_mm: float,
    width_tolerance_mm: float,
    config: AppConfig,
    candidates_per_parameter: int = 5,
) -> Recommendation:
    feature_names = [parameter.name for parameter in config.process_parameters]
    missing = [name for name in feature_names if name not in base_parameters]
    if missing:
        return Recommendation(
            parameters=None,
            comparison_status="Unavailable",
            message=f"Missing parameters: {', '.join(missing)}",
        )

    candidates = {}
    for parameter in config.process_parameters:
        values = [
            parameter.minimum
            + (parameter.maximum - parameter.minimum) * index
            / max(candidates_per_parameter - 1, 1)
            for index in range(candidates_per_parameter)
        ]
        candidates[parameter.name] = sorted(set(values + [base_parameters[parameter.name]]))

    best = None
    best_score = float("inf")
    for values in product(*(candidates[name] for name in feature_names)):
        parameters = dict(zip(feature_names, values))
        frame = pd.DataFrame([parameters], columns=feature_names)
        try:
            raw_prediction = predictor.predict(frame)
            prediction = raw_prediction[0]
        except (TypeError, ValueError, AttributeError):
            continue

        if len(prediction) != 2:
            continue
        predicted_height, predicted_width = float(prediction[0]), float(prediction[1])
        comparison = compare_geometry(
            predicted_height,
            predicted_width,
            target_height_mm,
            target_width_mm,
            height_tolerance_mm,
            width_tolerance_mm,
        )
        score = abs(comparison.height_error_mm) / height_tolerance_mm
        score += abs(comparison.width_error_mm) / width_tolerance_mm
        if comparison.overall_status == "Acceptable":
            score -= 2
        if score < best_score:
            best_score = score
            best = (parameters, comparison.overall_status)

    if best is None:
        return Recommendation(
            parameters=None,
            comparison_status="Unavailable",
            message="No valid two-output prediction was available for recommendation.",
        )

    parameters, status = best
    return Recommendation(
        parameters=parameters,
        comparison_status=status,
        message=f"Constrained search result: {status}.",
    )
