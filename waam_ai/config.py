from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class ParameterConfig:
    name: str
    label: str
    unit: str
    minimum: float
    maximum: float
    step: float


@dataclass(frozen=True)
class AppConfig:
    process_parameters: tuple[ParameterConfig, ...]
    default_process_values: dict[str, float]
    observed_training_ranges: dict[str, tuple[float, float]]
    default_tolerance_height_mm: float
    default_tolerance_width_mm: float


def load_config(path: Path | str | None = None) -> AppConfig:
    config_path = Path(path) if path is not None else ROOT / "config" / "app.yaml"
    with config_path.open("r", encoding="utf-8") as handle:
        raw: dict[str, Any] = yaml.safe_load(handle)

    parameters = tuple(
        ParameterConfig(
            name=item["name"],
            label=item["label"],
            unit=item["unit"],
            minimum=float(item["minimum"]),
            maximum=float(item["maximum"]),
            step=float(item["step"]),
        )
        for item in raw["process_parameters"]
    )
    default_process_values = {
        name: float(value)
        for name, value in raw["default_process_values"].items()
    }
    observed_training_ranges = {
        name: (float(bounds[0]), float(bounds[1]))
        for name, bounds in raw["observed_training_ranges"].items()
    }
    return AppConfig(
        process_parameters=parameters,
        default_process_values=default_process_values,
        observed_training_ranges=observed_training_ranges,
        default_tolerance_height_mm=float(raw["default_target_tolerance_mm"]["height"]),
        default_tolerance_width_mm=float(raw["default_target_tolerance_mm"]["width"]),
    )
