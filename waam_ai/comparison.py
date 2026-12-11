from dataclasses import dataclass


@dataclass(frozen=True)
class GeometryComparison:
    height_error_mm: float
    width_error_mm: float
    target_height_mm: float
    target_width_mm: float
    height_within_tolerance: bool
    width_within_tolerance: bool
    overall_status: str


def compare_geometry(
    predicted_height_mm: float,
    predicted_width_mm: float,
    target_height_mm: float,
    target_width_mm: float,
    height_tolerance_mm: float,
    width_tolerance_mm: float,
) -> GeometryComparison:
    height_error = predicted_height_mm - target_height_mm
    width_error = predicted_width_mm - target_width_mm
    height_ok = abs(height_error) <= height_tolerance_mm
    width_ok = abs(width_error) <= width_tolerance_mm

    if height_ok and width_ok:
        status = "Acceptable"
    elif not height_ok and not width_ok:
        status = "Height and width outside target"
    elif not height_ok:
        status = "Height outside target"
    else:
        status = "Width outside target"

    return GeometryComparison(
        height_error_mm=height_error,
        width_error_mm=width_error,
        target_height_mm=target_height_mm,
        target_width_mm=target_width_mm,
        height_within_tolerance=height_ok,
        width_within_tolerance=width_ok,
        overall_status=status,
    )
