from waam_ai.config import load_config
from waam_ai.validation import validate_process_parameters, validate_target


def test_process_parameters_accept_observed_range():
    config = load_config()
    values = {
        "Voltage": 18.0,
        "Wire Feed Speed": 200.0,
        "Travel Speed (mm/min)": 300.0,
        "CTWD (mm)": 12.0,
    }
    assert validate_process_parameters(values, config.process_parameters).is_valid


def test_process_parameters_reject_non_positive_values():
    config = load_config()
    values = {
        "Voltage": 0.0,
        "Wire Feed Speed": 200.0,
        "Travel Speed (mm/min)": 300.0,
        "CTWD (mm)": 12.0,
    }
    result = validate_process_parameters(values, config.process_parameters)
    assert not result.is_valid
    assert any("Voltage" in error for error in result.errors)


def test_process_parameters_accept_values_above_configured_maxima():
    config = load_config()
    values = {
        "Voltage": 24.5,
        "Wire Feed Speed": 405.0,
        "Travel Speed (mm/min)": 455.0,
        "CTWD (mm)": 21.0,
    }
    assert validate_process_parameters(values, config.process_parameters).is_valid


def test_process_parameters_accept_positive_values_below_configured_minima():
    config = load_config()
    values = {
        "Voltage": 0.5,
        "Wire Feed Speed": 0.5,
        "Travel Speed (mm/min)": 0.5,
        "CTWD (mm)": 0.5,
    }
    assert validate_process_parameters(values, config.process_parameters).is_valid


def test_process_parameters_reject_non_finite_values():
    config = load_config()
    values = {
        "Voltage": float("inf"),
        "Wire Feed Speed": 200.0,
        "Travel Speed (mm/min)": 300.0,
        "CTWD (mm)": 12.0,
    }
    result = validate_process_parameters(values, config.process_parameters)
    assert not result.is_valid
    assert any("Voltage must be finite" in error for error in result.errors)


def test_positive_target_validation():
    assert validate_target(4.0, "Target height").is_valid
    assert not validate_target(0.0, "Target height").is_valid
