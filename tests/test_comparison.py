from waam_ai.comparison import compare_geometry


def test_geometry_comparison_accepts_targets():
    comparison = compare_geometry(4.0, 5.0, 4.0, 5.0, 0.25, 0.25)
    assert comparison.overall_status == "Acceptable"
    assert comparison.height_within_tolerance
    assert comparison.width_within_tolerance


def test_geometry_comparison_reports_individual_errors():
    comparison = compare_geometry(4.5, 5.1, 4.0, 5.0, 0.25, 0.25)
    assert comparison.overall_status == "Height outside target"
    assert comparison.height_error_mm == 0.5
