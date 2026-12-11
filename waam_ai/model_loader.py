from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import joblib


class PredictionModel(Protocol):
    def predict(self, features): ...


@dataclass(frozen=True)
class ModelLoadResult:
    model: PredictionModel | None
    status: str
    model_path: str | None = None


def load_model(path: str | Path | None) -> ModelLoadResult:
    if not path:
        return ModelLoadResult(
            model=None,
            status="No validated model loaded. Predictions are disabled.",
        )

    model_path = Path(path)
    if not model_path.exists():
        return ModelLoadResult(
            model=None,
            status=f"Model file not found: {model_path}",
            model_path=str(model_path),
        )
    if not model_path.is_file():
        return ModelLoadResult(
            model=None,
            status=f"Model path is not a file: {model_path}",
            model_path=str(model_path),
        )

    try:
        model = joblib.load(model_path)
    except Exception as exc:
        return ModelLoadResult(
            model=None,
            status=f"Model could not be loaded: {exc}",
            model_path=str(model_path),
        )

    if not callable(getattr(model, "predict", None)):
        return ModelLoadResult(
            model=None,
            status="Loaded artifact does not provide a predict method.",
            model_path=str(model_path),
        )

    return ModelLoadResult(
        model=model,
        status="Model artifact loaded. Validation has not been inferred by this interface.",
        model_path=str(model_path),
    )
