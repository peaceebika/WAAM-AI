from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from waam_ai.experimental_models import (
    FEATURE_NAMES,
    ExperimentalModelStatus,
    load_experimental_models,
    predict_experimental_pair,
)
from waam_ai.tuning import (
    classify_training_support,
    load_held_out_metrics,
    load_training_candidates,
    normalized_objective,
    results_to_csv,
    search_observed_process_settings,
)


ROOT = Path(__file__).resolve().parents[1]
TRAINING_PATH = ROOT / "data" / "processed" / "combined_height_width.csv"
MODELS_PATH = ROOT / "models"
RESULTS_PATH = ROOT / "data" / "model_results" / "model_comparison.csv"


@pytest.fixture
def model_status():
    return load_experimental_models(MODELS_PATH)


@pytest.fixture
def training_data():
    return load_training_candidates(TRAINING_PATH)


def _search(model_status, training_data, current, **kwargs):
    defaults = {
        "target_height_mm": 4.0,
        "target_width_mm": 5.0,
        "height_tolerance_mm": 0.25,
        "width_tolerance_mm": 0.25,
    }
    defaults.update(kwargs)
    return search_observed_process_settings(
        model_status, training_data, current, **defaults
    )


def test_search_uses_validated_feature_order_and_matches_direct_model_predictions(
    model_status, training_data
):
    current = training_data.iloc[0][FEATURE_NAMES].to_dict()
    result = _search(model_status, training_data, current)
    candidates = result.ranked_candidates
    features = candidates.loc[:, FEATURE_NAMES]

    np.testing.assert_allclose(
        candidates["predicted_height_mm"],
        model_status.height_model.predict(features),
    )
    np.testing.assert_allclose(
        candidates["predicted_width_mm"],
        model_status.width_model.predict(features),
    )
    assert list(features.columns) == [
        "Voltage",
        "Wire Feed Speed",
        "Travel Speed (mm/min)",
        "CTWD (mm)",
    ]


def test_search_only_returns_observed_training_configurations(model_status, training_data):
    current = training_data.iloc[0][FEATURE_NAMES].to_dict()
    result = _search(model_status, training_data, current)
    training_configurations = set(
        map(
            tuple,
            training_data[FEATURE_NAMES].drop_duplicates().to_numpy(dtype=float),
        )
    )
    actual = set(
        map(
            tuple,
            result.all_candidates[FEATURE_NAMES].to_numpy(dtype=float),
        )
    )
    assert actual <= training_configurations
    assert set(result.all_candidates["support_status"]) == {
        "Observed training configuration"
    }


def test_user_adjustment_limits_are_enforced(model_status, training_data):
    current = training_data.iloc[0][FEATURE_NAMES].to_dict()
    limits = {name: 0.0 for name in FEATURE_NAMES}
    result = _search(
        model_status,
        training_data,
        current,
        max_adjustment=limits,
    )
    assert len(result.all_candidates) == 1
    for name in FEATURE_NAMES:
        assert result.all_candidates.iloc[0][name] == current[name]


def test_zero_tolerance_objective_is_finite_and_exact_targets_pass(model_status, training_data):
    height_normalized, width_normalized, score = normalized_objective(
        0.0, 0.0, 0.0, 0.0, 1.0, 1.0
    )
    assert (height_normalized, width_normalized, score) == (0.0, 0.0, 0.0)

    current = training_data.iloc[0][FEATURE_NAMES].to_dict()
    initial = _search(model_status, training_data, current)
    best = initial.ranked_candidates.iloc[0]
    exact = _search(
        model_status,
        training_data,
        current,
        target_height_mm=float(best["predicted_height_mm"]),
        target_width_mm=float(best["predicted_width_mm"]),
        height_tolerance_mm=0.0,
        width_tolerance_mm=0.0,
    )
    best_exact = exact.ranked_candidates.iloc[0]
    assert best_exact["height_within_tolerance"]
    assert best_exact["width_within_tolerance"]
    assert best_exact["both_within_tolerance"]


def test_support_flags_unobserved_distant_current_setting(training_data):
    unsupported = {
        "Voltage": 1000.0,
        "Wire Feed Speed": 1000.0,
        "Travel Speed (mm/min)": 1000.0,
        "CTWD (mm)": 1000.0,
    }
    status, distance, exact_count = classify_training_support(unsupported, training_data)
    assert status == "Poorly supported by training data"
    assert distance > 0
    assert exact_count == 0


def test_observed_setting_reports_training_observation_count(training_data):
    observed = training_data.iloc[0][FEATURE_NAMES].to_dict()
    status, _, observation_count = classify_training_support(observed, training_data)
    expected_count = int(
        np.isclose(
            training_data[FEATURE_NAMES].to_numpy(dtype=float),
            np.asarray([observed[name] for name in FEATURE_NAMES]),
            rtol=0.0,
            atol=1e-8,
        ).all(axis=1).sum()
    )
    assert status == "Observed training configuration"
    assert observation_count == expected_count


def test_tuning_requires_loaded_models_and_matching_feature_schema(training_data):
    current = training_data.iloc[0][FEATURE_NAMES].to_dict()
    unavailable = ExperimentalModelStatus(
        "NO_TRAINED_MODEL", None, None, None, None, "missing"
    )
    with pytest.raises(ValueError, match="requires the experimental model pair"):
        _search(unavailable, training_data, current)

    missing_artifacts = load_experimental_models(ROOT / "missing-model-artifacts")
    assert missing_artifacts.state == "NO_TRAINED_MODEL"
    with pytest.raises(ValueError, match="requires the experimental model pair"):
        _search(missing_artifacts, training_data, current)

    loaded = load_experimental_models(MODELS_PATH)
    wrong_schema = ExperimentalModelStatus(
        loaded.state,
        loaded.height_model,
        loaded.width_model,
        {**loaded.height_metadata, "features": list(reversed(FEATURE_NAMES))},
        loaded.width_metadata,
        loaded.message,
    )
    with pytest.raises(ValueError, match="feature ordering"):
        _search(wrong_schema, training_data, current)


def test_search_ranks_by_score_and_exports_csv(model_status, training_data):
    current = training_data.iloc[0][FEATURE_NAMES].to_dict()
    result = _search(model_status, training_data, current)
    repeat = _search(model_status, training_data, current)
    scores = result.all_candidates["combined_objective_score"].to_numpy()
    assert np.all(scores[:-1] <= scores[1:])
    pd.testing.assert_frame_equal(result.all_candidates, repeat.all_candidates)
    assert result.ranked_candidates.iloc[0]["rank"] == 1
    assert "observed training configuration" in result.ranked_candidates.iloc[0][
        "ranking_reason"
    ]

    exported = results_to_csv(result.all_candidates).decode("utf-8")
    parsed = pd.read_csv(StringIO(exported))
    assert len(parsed) == len(result.all_candidates)
    assert "predicted_height_mm" in parsed.columns
    assert "predicted_width_mm" in parsed.columns


def test_invalid_objectives_and_constraints_are_rejected(model_status, training_data):
    current = training_data.iloc[0][FEATURE_NAMES].to_dict()
    with pytest.raises(ValueError, match="not both zero"):
        _search(
            model_status,
            training_data,
            current,
            height_weight=0.0,
            width_weight=0.0,
        )
    with pytest.raises(ValueError, match="cannot be negative"):
        _search(model_status, training_data, current, height_tolerance_mm=-0.1)
    with pytest.raises(ValueError, match="finite"):
        _search(model_status, training_data, current, target_width_mm=float("nan"))
    with pytest.raises(ValueError, match="non-negative"):
        _search(
            model_status,
            training_data,
            current,
            max_adjustment={"Voltage": -1},
        )
    outside_domain = {
        "Voltage": 1000.0,
        "Wire Feed Speed": 1000.0,
        "Travel Speed (mm/min)": 1000.0,
        "CTWD (mm)": 1000.0,
    }
    with pytest.raises(ValueError, match="No observed training configurations"):
        _search(
            model_status,
            training_data,
            outside_domain,
            max_adjustment={name: 0 for name in FEATURE_NAMES},
        )


def test_held_out_metrics_are_loaded_from_saved_comparison():
    metrics = load_held_out_metrics(RESULTS_PATH)
    assert metrics["height"]["mae"] == pytest.approx(0.6185252675471633)
    assert metrics["height"]["rmse"] == pytest.approx(0.8347786871512674)
    assert metrics["width"]["mae"] == pytest.approx(0.515383248252883)
    assert metrics["width"]["rmse"] == pytest.approx(0.6870330937455026)


def test_streamlit_tuning_results_match_direct_model_predictions():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py")).run(timeout=30)
    app.switch_page("pages/exploratory_tuning.py").run(timeout=30)
    assert not app.exception
    next(
        button for button in app.button if button.label == "Find Process Parameters"
    ).click().run(timeout=30)
    assert not app.exception

    displayed = app.dataframe[0].value
    current_row = displayed.loc[displayed["rank"] == "Current"].iloc[0]
    assert app.get("download_button")[0].label == "Download all ranked search results (CSV)"
    status = load_experimental_models(MODELS_PATH)
    direct = predict_experimental_pair(
        status,
        {name: float(current_row[name]) for name in FEATURE_NAMES},
    )
    assert current_row["predicted_height_mm"] == pytest.approx(direct[0])
    assert current_row["predicted_width_mm"] == pytest.approx(direct[1])


def test_streamlit_tuning_search_needs_no_acknowledgment():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/exploratory_tuning.py").run(timeout=30)
    assert not app.exception
    displayed_text = "\n".join(
        element.value
        for elements in (app.markdown, app.caption, app.warning, app.info)
        for element in elements
    )
    removed_messages = (
        "Metrics are retrospective errors on 39 held-out observations",
        "Candidate settings are not validated or sent to equipment.",
        "Production recommendations are disabled.",
        "Model outputs are estimates, not physical measurements.",
        "research-only notice",
    )
    assert all(message not in displayed_text for message in removed_messages)
    assert all(
        "I understand these are unvalidated research estimates" not in element.label
        for element in app.checkbox
    )
    assert "Find Process Parameters" in {element.label for element in app.button}
    assert not app.metric


def test_candidate_comparison_and_load_transfer_to_geometry_page():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/exploratory_tuning.py").run(timeout=30)
    app.button(key="run_exploratory_tuning").click().run(timeout=30)
    displayed = app.dataframe[0].value
    candidate = displayed.loc[displayed["rank"] == "1"].iloc[0]

    app.button(key="compare_selected_candidate").click().run(timeout=30)
    assert any("Search candidate — Rank 1" in element.value for element in app.markdown)
    assert len(app.dataframe) == 2

    app.switch_page("pages/exploratory_tuning.py").run(timeout=30)
    app.button(key="load_selected_candidate").click().run(timeout=30)
    assert app.number_input(key="process_Voltage").value == pytest.approx(
        candidate["Voltage"]
    )
    assert app.number_input(key="process_Wire Feed Speed").value == pytest.approx(
        candidate["Wire Feed Speed"]
    )
    assert app.metric[0].value == f"{candidate['predicted_height_mm']:.3f} mm"
    assert app.metric[1].value == f"{candidate['predicted_width_mm']:.3f} mm"
    assert not app.exception


def test_tuning_results_clear_when_target_or_process_inputs_change():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.switch_page("pages/exploratory_tuning.py").run(timeout=30)
    app.button(key="run_exploratory_tuning").click().run(timeout=30)
    assert "exploratory_tuning_results" in app.session_state

    app.number_input(key="target_height").set_value(4.5).run(timeout=30)
    assert "exploratory_tuning_results" not in app.session_state
    assert not app.dataframe
    assert not app.exception

    app.button(key="run_exploratory_tuning").click().run(timeout=30)
    assert "exploratory_tuning_results" in app.session_state

    app.switch_page("pages/geometry_prediction.py").run(timeout=30)
    app.number_input(key="process_Voltage").set_value(16.0).run(timeout=30)
    assert "exploratory_tuning_results" not in app.session_state
    assert "candidate_comparison" not in app.session_state
    assert not app.exception
