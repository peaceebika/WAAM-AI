from dataclasses import dataclass
from typing import Protocol

import numpy as np
import pandas as pd


FEATURE_NAMES = (
    "Voltage",
    "Wire Feed Speed",
    "Travel Speed (mm/min)",
    "CTWD (mm)",
)


class Predictor(Protocol):
    def predict(self, features): ...


@dataclass(frozen=True)
class PredictionResult:
    height_mm: float
    width_mm: float


def predict_geometry(predictor: Predictor, parameters: dict[str, float]) -> PredictionResult:
    frame = pd.DataFrame([[parameters[name] for name in FEATURE_NAMES]], columns=FEATURE_NAMES)
    raw = predictor.predict(frame)
    array = np.asarray(raw)
    if array.ndim == 1:
        if array.size != 2:
            raise ValueError("The model must return two values: bead height and bead width.")
        values = array
    elif array.ndim == 2 and array.shape == (1, 2):
        values = array[0]
    else:
        raise ValueError("The model output must contain one height and one width value.")
    return PredictionResult(height_mm=float(values[0]), width_mm=float(values[1]))
