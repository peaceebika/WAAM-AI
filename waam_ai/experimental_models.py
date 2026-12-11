import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd


FEATURE_NAMES = [
    "Voltage",
    "Wire Feed Speed",
    "Travel Speed (mm/min)",
    "CTWD (mm)",
]


@dataclass(frozen=True)
class ExperimentalModelStatus:
    state: str
    height_model: Any | None
    width_model: Any | None
    height_metadata: dict | None
    width_metadata: dict | None
    message: str


def load_experimental_models(models_dir: str | Path) -> ExperimentalModelStatus:
    directory = Path(models_dir)
    height_joblib = directory / "provisional_height_random_forest.joblib"
    width_joblib = directory / "provisional_width_random_forest.joblib"
    height_metadata_path = directory / "provisional_height_random_forest_metadata.json"
    width_metadata_path = directory / "provisional_width_random_forest_metadata.json"

    required = (
        height_joblib,
        width_joblib,
        height_metadata_path,
        width_metadata_path,
    )
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        return ExperimentalModelStatus(
            state="NO_TRAINED_MODEL",
            height_model=None,
            width_model=None,
            height_metadata=None,
            width_metadata=None,
            message="No complete experimental model pair is available.",
        )

    try:
        with height_metadata_path.open("r", encoding="utf-8") as handle:
            height_metadata = json.load(handle)
        with width_metadata_path.open("r", encoding="utf-8") as handle:
            width_metadata = json.load(handle)
        height_model = joblib.load(height_joblib)
        width_model = joblib.load(width_joblib)
    except Exception as exc:
        return ExperimentalModelStatus(
            state="NO_TRAINED_MODEL",
            height_model=None,
            width_model=None,
            height_metadata=None,
            width_metadata=None,
            message=f"Experimental model artifacts could not be loaded: {exc}",
        )

    if not callable(getattr(height_model, "predict", None)):
        height_model = None
    if not callable(getattr(width_model, "predict", None)):
        width_model = None
    if height_model is None or width_model is None:
        return ExperimentalModelStatus(
            state="NO_TRAINED_MODEL",
            height_model=None,
            width_model=None,
            height_metadata=height_metadata,
            width_metadata=width_metadata,
            message="One or both experimental artifacts lack a predict method.",
        )

    if (
        height_metadata.get("status") != "PROVISIONAL_RESEARCH_TARGET_NOT_PHYSICALLY_VALIDATED"
        or width_metadata.get("status") != "PROVISIONAL_RESEARCH_TARGET_NOT_PHYSICALLY_VALIDATED"
    ):
        if (
            height_metadata.get("status") == "VALIDATED_MODEL"
            and width_metadata.get("status") == "VALIDATED_MODEL"
            and height_metadata.get("production_enabled") is True
            and width_metadata.get("production_enabled") is True
        ):
            return ExperimentalModelStatus(
                state="VALIDATED_MODEL_AVAILABLE",
                height_model=height_model,
                width_model=width_model,
                height_metadata=height_metadata,
                width_metadata=width_metadata,
                message="Validated model pair loaded.",
            )
        return ExperimentalModelStatus(
            state="NO_TRAINED_MODEL",
            height_model=None,
            width_model=None,
            height_metadata=height_metadata,
            width_metadata=width_metadata,
            message="Experimental artifacts do not have expected provisional metadata.",
        )

    if (
        height_metadata.get("features") != FEATURE_NAMES
        or width_metadata.get("features") != FEATURE_NAMES
    ):
        return ExperimentalModelStatus(
            state="NO_TRAINED_MODEL",
            height_model=None,
            width_model=None,
            height_metadata=height_metadata,
            width_metadata=width_metadata,
            message="Experimental model feature schema does not match the application input order.",
        )

    if (
        height_metadata.get("production_enabled") is not False
        or width_metadata.get("production_enabled") is not False
        or height_metadata.get("automatic_recommendations_enabled") is not False
        or width_metadata.get("automatic_recommendations_enabled") is not False
    ):
        return ExperimentalModelStatus(
            state="NO_TRAINED_MODEL",
            height_model=None,
            width_model=None,
            height_metadata=height_metadata,
            width_metadata=width_metadata,
            message="Experimental artifacts attempted to enable production or recommendations.",
        )

    return ExperimentalModelStatus(
        state="EXPERIMENTAL_MODEL_LOADED",
        height_model=height_model,
        width_model=width_model,
        height_metadata=height_metadata,
        width_metadata=width_metadata,
        message="Experimental research model pair loaded. Targets remain provisional.",
    )


def predict_experimental_pair(status: ExperimentalModelStatus, parameters: dict[str, float]) -> tuple[float, float]:
    if status.state not in {"EXPERIMENTAL_MODEL_LOADED", "VALIDATED_MODEL_AVAILABLE"}:
        raise RuntimeError("No experimental model pair is loaded.")
    frame = pd.DataFrame([[parameters[name] for name in FEATURE_NAMES]], columns=FEATURE_NAMES)
    height = float(status.height_model.predict(frame)[0])
    width = float(status.width_model.predict(frame)[0])
    return height, width
