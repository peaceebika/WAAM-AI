from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from waam_ai.experimental_models import (
    FEATURE_NAMES,
    load_experimental_models,
    predict_experimental_pair,
)
from waam_ai.comparison import compare_geometry
from waam_ai.config import load_config
from waam_ai.tuning import load_training_candidates
from waam_ai.visualization import create_geometry_comparison_figure


ROOT = Path(__file__).resolve().parents[1]


def _open_page(page_name):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page(f"pages/{page_name}.py").run(timeout=30)
    return app


def test_experimental_model_pair_loads_as_research_only():
    status = load_experimental_models(ROOT / "models")
    assert status.state == "EXPERIMENTAL_MODEL_LOADED"
    assert status.height_metadata["production_enabled"] is False
    assert status.width_metadata["production_enabled"] is False


def test_experimental_prediction_matches_loaded_model_contract():
    status = load_experimental_models(ROOT / "models")
    parameters = {
        "Voltage": 18.0,
        "Wire Feed Speed": 200.0,
        "Travel Speed (mm/min)": 300.0,
        "CTWD (mm)": 12.0,
    }
    height, width = predict_experimental_pair(status, parameters)
    assert isinstance(height, float)
    assert isinstance(width, float)
    assert height > 0
    assert width > 0


def test_experimental_prediction_matches_direct_model_outputs():
    status = load_experimental_models(ROOT / "models")
    parameters = {
        "Voltage": 18.0,
        "Wire Feed Speed": 200.0,
        "Travel Speed (mm/min)": 300.0,
        "CTWD (mm)": 12.0,
    }
    height, width = predict_experimental_pair(status, parameters)
    frame = pd.DataFrame([parameters])
    direct_height = float(joblib.load(
        ROOT / "models" / "provisional_height_random_forest.joblib"
    ).predict(frame)[0])
    direct_width = float(joblib.load(
        ROOT / "models" / "provisional_width_random_forest.joblib"
    ).predict(frame)[0])
    assert height == pytest.approx(direct_height)
    assert width == pytest.approx(direct_width)


def test_deployment_defaults_and_ranges_work_without_private_candidate_data(
    tmp_path, monkeypatch
):
    from waam_ai import dashboard

    config = load_config()
    monkeypatch.setattr(
        dashboard, "TRAINING_DATA_PATH", tmp_path / "private_candidates.csv"
    )

    assert dashboard._default_process_values(config) == config.default_process_values
    assert (
        dashboard._configured_observed_training_ranges(config)
        == config.observed_training_ranges
    )

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/geometry_prediction.py").run(timeout=30)
    assert not app.exception
    assert "Predicted bead height" in {element.label for element in app.metric}

    app.switch_page("pages/exploratory_tuning.py").run(timeout=30)
    assert not app.exception
    assert any(
        "Exploratory candidate search is unavailable in this deployment."
        in element.value
        for element in app.info
    )


def test_streamlit_displays_loaded_model_predictions():
    app = _open_page("geometry_prediction")
    assert not app.exception

    input_values = {
        element.key.removeprefix("process_"): element.value
        for element in app.number_input
        if element.key and element.key.startswith("process_")
    }
    assert set(input_values) == set(FEATURE_NAMES)
    assert any("Process Setup" in element.value for element in app.markdown)
    training = load_training_candidates(
        ROOT / "data" / "processed" / "combined_height_width.csv"
    )
    assert tuple(input_values[name] for name in FEATURE_NAMES) in set(
        map(tuple, training[FEATURE_NAMES].to_numpy(dtype=float))
    )
    parameters = {name: input_values[name] for name in FEATURE_NAMES}
    expected_height, expected_width = predict_experimental_pair(
        load_experimental_models(ROOT / "models"), parameters
    )

    metrics = {element.label: element.value for element in app.metric}
    assert metrics["Predicted bead height"] == f"{expected_height:.3f} mm"
    assert metrics["Predicted bead width"] == f"{expected_width:.3f} mm"
    assert "Model outputs are estimates, not physical measurements." not in "\n".join(
        element.value for element in app.caption
    )
    assert not any(
        "requested tolerance bands" in element.value for element in app.warning
    )
    assert not any(
        "Experimental research model" in element.value for element in app.warning
    )
    assert not app.warning
    assert not any(
        "Outside observed range" in element.value for element in app.markdown
    )


def test_unbounded_process_inputs_show_observed_range_tooltips():
    app = _open_page("geometry_prediction")
    test_values = {
        "process_Voltage": 24.5,
        "process_Wire Feed Speed": 405.0,
        "process_Travel Speed (mm/min)": 455.0,
        "process_CTWD (mm)": 21.0,
    }
    for key, value in test_values.items():
        app.number_input(key=key).set_value(value)
    app.run()

    dashboard_copy = "\n".join(element.value for element in app.markdown)
    assert "Extrapolated prediction" not in dashboard_copy
    assert not app.warning
    assert not app.exception
    input_values = {
        element.key: element.value
        for element in app.number_input
        if element.key in test_values
    }
    assert input_values == test_values
    assert all(
        float(element.value.removesuffix(" mm")) > 0
        for element in app.metric
        if element.label in {"Predicted bead height", "Predicted bead width"}
    )
    training = load_training_candidates(
        ROOT / "data" / "processed" / "combined_height_width.csv"
    )
    config = load_config()
    tooltips = {
        element.key: element.proto.help
        for element in app.number_input
        if element.key in test_values
    }
    for parameter in config.process_parameters:
        minimum = float(training[parameter.name].min())
        maximum = float(training[parameter.name].max())
        expected_range = (
            f"Application range: {minimum:g}–{maximum:g}"
            + (f" {parameter.unit}" if parameter.name == "Wire Feed Speed" else "")
        )
        assert tooltips[f"process_{parameter.name}"] == expected_range


def test_overview_has_workflow_navigation_without_numbering():
    app = _open_page("overview")
    dashboard_copy = "\n".join(element.value for element in app.markdown)
    for heading in ("Set the process", "Compare results", "Explore candidates"):
        assert heading in dashboard_copy
    for step_number in ("01", "02", "03"):
        assert step_number not in dashboard_copy
    assert {element.label for element in app.get("page_link")} >= {
        "Open Geometry Prediction",
        "Open Results & Comparison",
        "Open Exploratory Tuning",
    }
    assert "Experimental Model" not in dashboard_copy
    assert "Use the project tools to evaluate process inputs" not in dashboard_copy


def test_streamlit_process_updates_compare_predictions_to_starting_setting():
    app = _open_page("geometry_prediction")
    initial_parameters = {
        element.key.removeprefix("process_"): element.value
        for element in app.number_input
        if element.key and element.key.startswith("process_")
    }
    initial_predictions = predict_experimental_pair(
        load_experimental_models(ROOT / "models"), initial_parameters
    )
    np.testing.assert_allclose(
        app.session_state["geometry_starting_predictions"], initial_predictions
    )
    initial_metrics = {element.label: element for element in app.metric}
    assert initial_metrics["Predicted bead height"].delta == (
        f"+0.000 mm vs. starting configuration {initial_predictions[0]:.3f} mm"
    )
    assert initial_metrics["Predicted bead width"].delta == (
        f"+0.000 mm vs. starting configuration {initial_predictions[1]:.3f} mm"
    )

    voltage = next(
        parameter
        for parameter in load_config().process_parameters
        if parameter.name == "Voltage"
    )
    next(
        element for element in app.number_input if element.key == "process_Voltage"
    ).set_value(voltage.minimum)
    app.run()

    current_parameters = {
        element.key.removeprefix("process_"): element.value
        for element in app.number_input
        if element.key and element.key.startswith("process_")
    }
    expected_predictions = predict_experimental_pair(
        load_experimental_models(ROOT / "models"), current_parameters
    )
    metrics = {element.label: element for element in app.metric}
    assert metrics["Predicted bead height"].value == f"{expected_predictions[0]:.3f} mm"
    assert metrics["Predicted bead width"].value == f"{expected_predictions[1]:.3f} mm"
    assert metrics["Predicted bead height"].delta == (
        f"{expected_predictions[0] - initial_predictions[0]:+.3f} mm vs. "
        f"starting configuration {initial_predictions[0]:.3f} mm"
    )
    assert metrics["Predicted bead width"].delta == (
        f"{expected_predictions[1] - initial_predictions[1]:+.3f} mm vs. "
        f"starting configuration {initial_predictions[1]:.3f} mm"
    )
    assert expected_predictions != initial_predictions


def test_geometry_controls_predict_reset_and_compare_saved_baseline():
    app = _open_page("geometry_prediction")
    voltage = next(
        element for element in app.number_input if element.key == "process_Voltage"
    )
    voltage.set_value(12.0)
    app.run(timeout=30)
    assert "Predict Geometry" not in {element.label for element in app.button}

    app.button(key="save_geometry_baseline").click().run(timeout=30)
    assert app.session_state["waam_baseline_label"] == "Saved baseline"
    assert app.session_state["waam_baseline_parameters"]["Voltage"] == 12.0
    app.button(key="reset_process_inputs").click().run(timeout=30)
    default_values = load_training_candidates(
        ROOT / "data" / "processed" / "combined_height_width.csv"
    ).iloc[0]
    for name in FEATURE_NAMES:
        assert app.number_input(key=f"process_{name}").value == default_values[name]

    app.button(key="compare_with_baseline").click().run(timeout=30)
    assert any(
        "Current process vs. saved baseline" in element.value
        for element in app.markdown
    )
    assert not app.exception


def test_all_navigation_pages_render_without_exceptions():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    pages = (
        ("overview", None),
        ("geometry_prediction", "Geometry Prediction"),
        ("exploratory_tuning", "Exploratory Tuning"),
        ("results_comparison", "Results & Comparison"),
        ("model_limitations", "Model Performance"),
        ("help_user_guide", "Help & User Guide"),
    )
    for page_name, heading in pages:
        app.switch_page(f"pages/{page_name}.py").run(timeout=30)
        assert not app.exception
        if heading:
            assert any(heading in element.value for element in app.markdown)


def test_geometry_chart_compares_target_starting_and_current_estimates():
    comparison = compare_geometry(4.4, 5.9, 4.0, 5.0, 0.25, 0.25)
    figure = create_geometry_comparison_figure(comparison, (4.3, 4.7))
    labels = [text.get_text() for text in figure.legends[0].get_texts()]
    assert labels == ["Target", "Starting", "Current"]
    assert len(figure.axes[0].patches) == 6
    import matplotlib.pyplot as plt

    plt.close(figure)


def test_model_performance_page_is_focused_without_model_information_dialog():
    app = _open_page("model_limitations")
    assert not app.exception

    displayed_text = "\n".join(
        element.value
        for elements in (app.markdown, app.caption, app.warning)
        for element in elements
    )
    assert "Model Performance" in displayed_text
    assert "Random Forest regression models estimate bead height and bead width." in (
        displayed_text
    )
    assert "Voltage (V)" in displayed_text
    assert "Predicted bead height (mm)" in displayed_text
    assert "Technical Documentation" not in displayed_text
    assert "Experimental research model; not independently validated" not in displayed_text
    assert "independent manufacturing validation pending" not in displayed_text
    assert any(
        set(element.value["Target"]) == {"Bead height", "Bead width"}
        and "MAE (mm)" in element.value.columns
        and "RMSE (mm)" in element.value.columns
        and "R²" in element.value.columns
        for element in app.dataframe
    )
    assert "Model info" not in {element.label for element in app.button}
    assert "Model information" not in displayed_text
    assert not app.exception


def test_wire_feed_speed_label_keeps_feature_key_and_value():
    app = _open_page("geometry_prediction")
    wire_feed_speed = next(
        element
        for element in app.number_input
        if element.key == "process_Wire Feed Speed"
    )
    assert wire_feed_speed.label == "Wire Feed Speed (in/min)"
    assert wire_feed_speed.proto.help.endswith(" in/min")
    assert "Wire Feed Speed" in FEATURE_NAMES


def test_streamlit_comparison_uses_editable_targets_and_tolerances():
    app = _open_page("exploratory_tuning")

    def set_input(label, value):
        next(element for element in app.number_input if element.label == label).set_value(value)

    predicted_height, predicted_width = predict_experimental_pair(
        load_experimental_models(ROOT / "models"),
        app.session_state["waam_process_values"],
    )
    set_input("Target bead height (mm)", predicted_height - 0.3)
    set_input("Target bead width (mm)", predicted_width + 0.3)
    set_input("Height tolerance (mm)", 0.25)
    set_input("Width tolerance (mm)", 0.25)
    app.run()
    app.button(key="run_exploratory_tuning").click().run(timeout=30)
    ranking_details = app.dataframe[1].value
    current = ranking_details.loc[
        ranking_details["rank"] == "Current"
    ].iloc[0]
    assert current["height_deviation_mm"] == pytest.approx(0.3)
    assert current["width_deviation_mm"] == pytest.approx(-0.3)
    assert current["height_band_status"] == "Above selected target band"
    assert current["width_band_status"] == "Below selected target band"

    set_input("Height tolerance (mm)", 0.35)
    app.run()
    app.button(key="run_exploratory_tuning").click().run(timeout=30)
    ranking_details = app.dataframe[1].value
    current = ranking_details.loc[
        ranking_details["rank"] == "Current"
    ].iloc[0]
    assert current["height_band_status"] == "Within selected target band"
    assert current["width_band_status"] == "Below selected target band"

    set_input("Width tolerance (mm)", 0.35)
    app.run()
    app.button(key="run_exploratory_tuning").click().run(timeout=30)
    ranking_details = app.dataframe[1].value
    current = ranking_details.loc[
        ranking_details["rank"] == "Current"
    ].iloc[0]
    assert current["height_band_status"] == "Within selected target band"
    assert current["width_band_status"] == "Within selected target band"


def test_streamlit_accepts_process_input_above_observed_range():
    app = _open_page("geometry_prediction")
    app.number_input(key="process_Voltage").set_value(24.5)
    app.run()
    voltage_input = next(
        element for element in app.number_input if element.key == "process_Voltage"
    )
    assert voltage_input.value == 24.5
    assert "Predicted bead height" in {element.label for element in app.metric}
    assert not app.exception
