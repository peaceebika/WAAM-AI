import math
from dataclasses import dataclass
from typing import Iterable

from .config import ParameterConfig


@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool
    errors: tuple[str, ...]


def validate_process_parameters(
    values: dict[str, float], parameters: Iterable[ParameterConfig]
) -> ValidationResult:
    errors = []
    for parameter in parameters:
        value = values.get(parameter.name)
        if value is None:
            errors.append(f"{parameter.label} is required.")
            continue
        if not isinstance(value, (int, float)):
            errors.append(f"{parameter.label} must be numeric.")
            continue
        if not math.isfinite(value):
            errors.append(f"{parameter.label} must be finite.")
            continue
        if value <= 0:
            errors.append(f"{parameter.label} must be greater than zero.")
    return ValidationResult(not errors, tuple(errors))


def validate_target(value: float | None, label: str) -> ValidationResult:
    if value is None:
        return ValidationResult(False, (f"{label} is required.",))
    if not isinstance(value, (int, float)):
        return ValidationResult(False, (f"{label} must be numeric.",))
    if value <= 0:
        return ValidationResult(False, (f"{label} must be greater than zero mm.",))
    if value > 100:
        return ValidationResult(False, (f"{label} is outside the conservative 0-100 mm range.",))
    return ValidationResult(True, ())
