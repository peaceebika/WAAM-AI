from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from waam_ai.config import load_config
from waam_ai.experimental_models import (
    FEATURE_NAMES,
    load_experimental_models,
    predict_experimental_pair,
)
from waam_ai.tuning import (
    load_held_out_metrics,
    load_training_candidates,
    results_to_csv,
    search_observed_process_settings,
)
from waam_ai.validation import validate_process_parameters, validate_target
from waam_ai.visualization import create_prediction_comparison_figure


ROOT = Path(__file__).resolve().parents[1]
MODEL_RESULTS_PATH = ROOT / "data" / "model_results" / "model_comparison.csv"
TRAINING_DATA_PATH = ROOT / "data" / "processed" / "combined_height_width.csv"
GEOMETRY_PAGE_PATH = "pages/geometry_prediction.py"
RESULTS_PAGE_PATH = "pages/results_comparison.py"
PROCESS_DEFAULTS_VERSION = 1


@st.cache_resource
def load_model_status():
    return load_experimental_models(ROOT / "models")


@st.cache_data(show_spinner=False)
def load_tuning_data():
    return load_training_candidates(TRAINING_DATA_PATH)


def _default_process_values(config) -> dict[str, float]:
    if not TRAINING_DATA_PATH.is_file():
        return config.default_process_values.copy()
    training_candidates = load_tuning_data()
    for _, row in training_candidates.iterrows():
        values = {
            parameter.name: float(row[parameter.name])
            for parameter in config.process_parameters
        }
        if all(
            parameter.minimum <= values[parameter.name] <= parameter.maximum
            for parameter in config.process_parameters
        ):
            return values
    raise ValueError(
        "No eligible observed training configuration fits the configured input bounds."
    )


def _same_process_values(
    values: dict[str, float] | None, expected: dict[str, float]
) -> bool:
    return values is not None and all(
        name in values and float(values[name]) == value
        for name, value in expected.items()
    )


def _ensure_process_state(config) -> dict[str, float]:
    defaults = _default_process_values(config)
    if st.session_state.get("waam_process_defaults_version") != PROCESS_DEFAULTS_VERSION:
        previous_midpoints = {
            parameter.name: float((parameter.minimum + parameter.maximum) / 2)
            for parameter in config.process_parameters
        }
        current_values = st.session_state.get("waam_process_values")
        starting_values = st.session_state.get("geometry_starting_parameters")
        if _same_process_values(current_values, previous_midpoints) and _same_process_values(
            starting_values, previous_midpoints
        ):
            st.session_state["waam_process_values"] = defaults.copy()
            st.session_state["geometry_starting_parameters"] = defaults.copy()
            st.session_state["waam_baseline_parameters"] = defaults.copy()
            st.session_state["waam_baseline_label"] = "Starting configuration"
            for name, value in defaults.items():
                st.session_state[f"process_{name}"] = value
            for key in (
                "geometry_starting_predictions",
                "waam_baseline_predictions",
                "candidate_comparison",
                "exploratory_tuning_results",
            ):
                st.session_state.pop(key, None)
        st.session_state["waam_process_defaults_version"] = PROCESS_DEFAULTS_VERSION

    if "geometry_starting_parameters" not in st.session_state:
        st.session_state["geometry_starting_parameters"] = defaults.copy()
    if "waam_process_values" not in st.session_state:
        st.session_state["waam_process_values"] = st.session_state[
            "geometry_starting_parameters"
        ].copy()

    process_values = dict(st.session_state["waam_process_values"])
    for parameter in config.process_parameters:
        process_values.setdefault(parameter.name, defaults[parameter.name])
        widget_key = f"process_{parameter.name}"
        if widget_key not in st.session_state:
            st.session_state[widget_key] = float(process_values[parameter.name])
    st.session_state["waam_process_values"] = process_values

    if "waam_baseline_parameters" not in st.session_state:
        st.session_state["waam_baseline_parameters"] = st.session_state[
            "geometry_starting_parameters"
        ].copy()
        st.session_state["waam_baseline_label"] = "Starting configuration"
    return process_values


def _sync_process_parameter(name: str) -> None:
    process_values = dict(st.session_state.get("waam_process_values", {}))
    process_values[name] = float(st.session_state[f"process_{name}"])
    st.session_state["waam_process_values"] = process_values
    _clear_exploratory_tuning_results()


def _clear_exploratory_tuning_results() -> None:
    st.session_state.pop("exploratory_tuning_results", None)
    st.session_state.pop("candidate_comparison", None)


def _reset_process_inputs(defaults: dict[str, float]) -> None:
    st.session_state["waam_process_values"] = defaults.copy()
    for name, value in defaults.items():
        st.session_state[f"process_{name}"] = value
    _clear_exploratory_tuning_results()


def _ensure_target_state(config) -> dict[str, float]:
    defaults = {
        "target_height": 4.0,
        "target_width": 5.0,
        "height_tolerance": float(config.default_tolerance_height_mm),
        "width_tolerance": float(config.default_tolerance_width_mm),
    }
    if "waam_target_values" not in st.session_state:
        st.session_state["waam_target_values"] = defaults.copy()

    values = dict(st.session_state["waam_target_values"])
    for name, value in defaults.items():
        values.setdefault(name, value)
        if name not in st.session_state:
            st.session_state[name] = values[name]
    st.session_state["waam_target_values"] = values
    return values


def _sync_target_value(name: str) -> None:
    values = dict(st.session_state.get("waam_target_values", {}))
    values[name] = float(st.session_state[name])
    st.session_state["waam_target_values"] = values
    _clear_exploratory_tuning_results()


def _render_page_header(title: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="page-intro"><div class="page-intro-copy"><h1>{title}</h1>'
        f'<p class="page-subtitle">{subtitle}</p></div></div>',
        unsafe_allow_html=True,
    )


def render_overview_page() -> None:
    st.markdown(
        f"""
        <section class="hero-panel">
          <div class="hero-copy">
            <h1>Overview</h1>
            <p class="hero-subtitle">Set process inputs, compare geometry estimates, or explore observed settings.</p>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    overview_columns = st.columns(3)
    overview_cards = (
        (
            "Set the process",
            "Adjust process inputs and see geometry estimates update.",
            GEOMETRY_PAGE_PATH,
            "Open Geometry Prediction",
            ":material/tune:",
        ),
        (
            "Compare results",
            "Compare current estimates with a saved baseline.",
            RESULTS_PAGE_PATH,
            "Open Results & Comparison",
            ":material/compare_arrows:",
        ),
        (
            "Explore candidates",
            "Rank observed settings against target geometry.",
            "pages/exploratory_tuning.py",
            "Open Exploratory Tuning",
            ":material/search:",
        ),
    )
    for column, (heading, description, page_path, link_label, icon) in zip(
        overview_columns, overview_cards
    ):
        with column:
            with st.container(border=True):
                st.markdown(
                    f'<div class="workflow-card"><h3>{heading}</h3>'
                    f"<p>{description}</p></div>",
                    unsafe_allow_html=True,
                )
                st.page_link(page_path, label=link_label, icon=icon)

def _observed_training_ranges(training_candidates, process_parameters):
    return {
        parameter.name: (
            float(training_candidates[parameter.name].min()),
            float(training_candidates[parameter.name].max()),
        )
        for parameter in process_parameters
    }


def _configured_observed_training_ranges(config):
    if TRAINING_DATA_PATH.is_file():
        return _observed_training_ranges(
            load_tuning_data(), config.process_parameters
        )
    return config.observed_training_ranges


def render_geometry_prediction_page() -> None:
    config = load_config()
    model_status = load_model_status()
    process_values = _ensure_process_state(config)
    defaults = _default_process_values(config)

    _render_page_header(
        "Geometry Prediction",
        "Adjust the process inputs to update estimated bead height and width.",
    )

    observed_ranges = _configured_observed_training_ranges(config)
    with st.container(border=True):
        st.markdown(
            '<p class="section-heading">Process Setup</p>',
            unsafe_allow_html=True,
        )
        parameter_columns = st.columns(4)
        for index, parameter in enumerate(config.process_parameters):
            is_wire_feed_speed = parameter.name == "Wire Feed Speed"
            input_label = f"{parameter.label} ({parameter.unit})"
            observed_minimum, observed_maximum = observed_ranges[parameter.name]
            range_unit = f" {parameter.unit}" if is_wire_feed_speed else ""
            with parameter_columns[index]:
                st.number_input(
                    input_label,
                    step=parameter.step,
                    help=(
                        f"Application range: {observed_minimum:g}–"
                        f"{observed_maximum:g}{range_unit}"
                    ),
                    key=f"process_{parameter.name}",
                    on_change=_sync_process_parameter,
                    args=(parameter.name,),
                )

    parameters = {
        parameter.name: float(
            st.session_state.get(
                f"process_{parameter.name}", process_values[parameter.name]
            )
        )
        for parameter in config.process_parameters
    }
    st.session_state["waam_process_values"] = parameters.copy()
    process_validation = validate_process_parameters(
        parameters, config.process_parameters
    )
    for error in process_validation.errors:
        st.error(error)

    action_columns = st.columns([1.15, 1.2, 1.25])
    with action_columns[0]:
        st.button(
            "Reset to Default",
            key="reset_process_inputs",
            width="stretch",
            on_click=_reset_process_inputs,
            args=(defaults,),
        )
    with action_columns[1]:
        save_baseline_clicked = st.button(
            "Save as Baseline",
            key="save_geometry_baseline",
            width="stretch",
            disabled=not process_validation.is_valid,
        )
    with action_columns[2]:
        compare_clicked = st.button(
            "Compare with Baseline",
            key="compare_with_baseline",
            width="stretch",
        )

    if compare_clicked:
        st.switch_page(RESULTS_PAGE_PATH)

    if model_status.state not in {
        "EXPERIMENTAL_MODEL_LOADED",
        "VALIDATED_MODEL_AVAILABLE",
    }:
        st.error(model_status.message)
        return
    if not process_validation.is_valid:
        return

    try:
        predictions = predict_experimental_pair(model_status, parameters)
    except (TypeError, ValueError, AttributeError, RuntimeError) as exc:
        st.error(f"Prediction failed: {exc}")
        return

    if "geometry_starting_predictions" not in st.session_state:
        st.session_state["geometry_starting_predictions"] = predict_experimental_pair(
            model_status,
            st.session_state["geometry_starting_parameters"],
        )
    if "waam_baseline_predictions" not in st.session_state:
        baseline_parameters = st.session_state["waam_baseline_parameters"]
        st.session_state["waam_baseline_predictions"] = predict_experimental_pair(
            model_status, baseline_parameters
        )

    if save_baseline_clicked:
        st.session_state["waam_baseline_parameters"] = parameters.copy()
        st.session_state["waam_baseline_predictions"] = tuple(predictions)
        st.session_state["waam_baseline_label"] = "Saved baseline"
        st.toast("Baseline saved.")

    baseline_predictions = st.session_state["waam_baseline_predictions"]
    baseline_label = st.session_state.get(
        "waam_baseline_label", "Starting configuration"
    )
    baseline_delta_height = round(predictions[0] - baseline_predictions[0], 3)
    baseline_delta_width = round(predictions[1] - baseline_predictions[1], 3)
    if baseline_delta_height == 0:
        baseline_delta_height = 0.0
    if baseline_delta_width == 0:
        baseline_delta_width = 0.0
    st.markdown("#### Predicted bead geometry")
    metric_columns = st.columns(2)
    metric_columns[0].metric(
        "Predicted bead height",
        f"{predictions[0]:.3f} mm",
        delta=(
            f"{baseline_delta_height:+.3f} mm vs. {baseline_label.lower()} "
            f"{baseline_predictions[0]:.3f} mm"
        ),
        delta_color="off",
    )
    metric_columns[1].metric(
        "Predicted bead width",
        f"{predictions[1]:.3f} mm",
        delta=(
            f"{baseline_delta_width:+.3f} mm vs. {baseline_label.lower()} "
            f"{baseline_predictions[1]:.3f} mm"
        ),
        delta_color="off",
    )
    st.markdown("#### Baseline comparison")
    figure = create_prediction_comparison_figure(
        baseline_predictions,
        predictions,
        first_label=baseline_label,
        second_label="Current",
    )
    with st.container(border=True, key="geometry_chart_layout"):
        st.pyplot(figure, width="stretch")
    plt.close(figure)


def _current_signature(
    parameters: dict[str, float],
    target_height: float,
    target_width: float,
    height_tolerance: float,
    width_tolerance: float,
    height_weight: float,
    width_weight: float,
    use_adjustment_limits: bool,
    adjustment_limits: dict[str, float],
    top_n: int,
) -> tuple:
    return (
        tuple((name, float(parameters[name])) for name in FEATURE_NAMES),
        float(target_height),
        float(target_width),
        float(height_tolerance),
        float(width_tolerance),
        float(height_weight),
        float(width_weight),
        bool(use_adjustment_limits),
        tuple(sorted((name, float(value)) for name, value in adjustment_limits.items())),
        int(top_n),
    )


def _target_band_status(deviation_mm: float, tolerance_mm: float) -> str:
    if abs(deviation_mm) <= tolerance_mm:
        return "Within selected target band"
    if deviation_mm > 0:
        return "Above selected target band"
    return "Below selected target band"


def _render_tuning_tab(
    model_status,
    parameters: dict[str, float],
    process_is_valid: bool,
    target_height: float,
    target_width: float,
    height_tolerance: float,
    width_tolerance: float,
) -> None:
    if model_status.state != "EXPERIMENTAL_MODEL_LOADED":
        st.info(
            "The tuning search is unavailable because the experimental model pair "
            "is not loaded."
        )
        return

    try:
        training_candidates = load_tuning_data()
    except FileNotFoundError:
        st.info("Exploratory candidate search is unavailable in this deployment.")
        return
    try:
        held_out_metrics = load_held_out_metrics(MODEL_RESULTS_PATH)
    except (OSError, ValueError, KeyError) as exc:
        st.error(f"Research model data could not be loaded: {exc}")
        return

    with st.expander("Search constraints and objective weights", expanded=False):
        use_adjustment_limits = st.checkbox(
            "Limit changes from the current process setting",
            value=False,
            key="tuning_use_adjustment_limits",
        )
        adjustment_limits = {}
        parameter_spans = training_candidates.max() - training_candidates.min()
        if use_adjustment_limits:
            adjustment_columns = st.columns(2)
            for index, parameter in enumerate(FEATURE_NAMES):
                maximum = max(float(parameter_spans[parameter]), 0.01)
                with adjustment_columns[index % 2]:
                    adjustment_limits[parameter] = st.number_input(
                        f"Maximum adjustment: {parameter}",
                        min_value=0.0,
                        max_value=maximum,
                        value=max(float(parameter_spans[parameter]) * 0.2, 0.0),
                        step=max(float(parameter_spans[parameter]) / 20, 0.01),
                        key=f"tuning_delta_{parameter}",
                    )

        weight_columns = st.columns(2)
        with weight_columns[0]:
            height_weight = st.number_input(
                "Height objective weight",
                min_value=0.0,
                max_value=10.0,
                value=1.0,
                step=0.25,
                key="tuning_height_weight",
            )
        with weight_columns[1]:
            width_weight = st.number_input(
                "Width objective weight",
                min_value=0.0,
                max_value=10.0,
                value=1.0,
                step=0.25,
                key="tuning_width_weight",
            )
        top_n = st.slider(
            "Candidates to display",
            min_value=1,
            max_value=min(20, len(training_candidates.drop_duplicates())),
            value=min(10, len(training_candidates.drop_duplicates())),
            key="tuning_top_n",
        )

    if height_weight + width_weight <= 0:
        st.error("At least one objective weight must be greater than zero.")
    targets_valid = (
        validate_target(target_height, "Target bead height").is_valid
        and validate_target(target_width, "Target bead width").is_valid
    )
    can_search = (
        process_is_valid
        and targets_valid
        and height_weight + width_weight > 0
    )
    if not process_is_valid:
        st.error("Correct the process inputs before running the search.")
    run_search = st.button(
        "Find Process Parameters",
        type="primary",
        disabled=not can_search,
        key="run_exploratory_tuning",
        width="stretch",
        help="Ranks eligible process configurations from the observed training data.",
    )

    signature = _current_signature(
        parameters,
        target_height,
        target_width,
        height_tolerance,
        width_tolerance,
        height_weight,
        width_weight,
        use_adjustment_limits,
        adjustment_limits,
        top_n,
    )
    if run_search:
        try:
            search_result = search_observed_process_settings(
                model_status,
                training_candidates,
                parameters,
                target_height,
                target_width,
                height_tolerance,
                width_tolerance,
                height_weight=height_weight,
                width_weight=width_weight,
                max_adjustment=adjustment_limits if use_adjustment_limits else None,
                top_n=top_n,
                height_rmse_mm=held_out_metrics["height"]["rmse"],
                width_rmse_mm=held_out_metrics["width"]["rmse"],
            )
            st.session_state["exploratory_tuning_results"] = {
                "signature": signature,
                "candidates": search_result.all_candidates,
                "top": search_result.ranked_candidates,
                "current": search_result.current_setting,
            }
            st.session_state.pop("candidate_comparison", None)
        except (TypeError, ValueError, RuntimeError) as exc:
            st.error(f"Exploratory search could not run: {exc}")

    saved_results = st.session_state.get("exploratory_tuning_results")
    if saved_results is None:
        return
    if saved_results["signature"] != signature:
        _clear_exploratory_tuning_results()
        return

    st.markdown("#### Current setting and ranked candidates")
    comparison_table = pd.concat(
        [saved_results["current"], saved_results["top"]],
        ignore_index=True,
    )
    comparison_table["rank"] = comparison_table["rank"].astype(str)
    comparison_table["height_band_status"] = comparison_table[
        "height_deviation_mm"
    ].map(lambda value: _target_band_status(float(value), height_tolerance))
    comparison_table["width_band_status"] = comparison_table[
        "width_deviation_mm"
    ].map(lambda value: _target_band_status(float(value), width_tolerance))
    display_columns = [
        "rank",
        *FEATURE_NAMES,
        "predicted_height_mm",
        "predicted_width_mm",
        "tolerance_status",
    ]
    column_config = {
        "rank": st.column_config.TextColumn("Rank"),
        "Voltage": st.column_config.NumberColumn("Voltage (V)", format="%.1f"),
        "Wire Feed Speed": st.column_config.NumberColumn(
            "WFS (in/min)", format="%.1f"
        ),
        "Travel Speed (mm/min)": st.column_config.NumberColumn(
            "Travel speed (mm/min)", format="%.1f"
        ),
        "CTWD (mm)": st.column_config.NumberColumn("CTWD (mm)", format="%.2f"),
        "predicted_height_mm": st.column_config.NumberColumn(
            "Est. height (mm)", format="%.3f"
        ),
        "predicted_width_mm": st.column_config.NumberColumn(
            "Est. width (mm)", format="%.3f"
        ),
        "tolerance_status": st.column_config.TextColumn("Target band"),
        "height_deviation_mm": st.column_config.NumberColumn(
            "Height delta (mm)", format="%+.3f"
        ),
        "width_deviation_mm": st.column_config.NumberColumn(
            "Width delta (mm)", format="%+.3f"
        ),
        "combined_objective_score": st.column_config.NumberColumn(
            "Weighted score", format="%.3f"
        ),
        "training_observation_count": st.column_config.NumberColumn(
            "Training reps", format="%d"
        ),
    }
    st.dataframe(
        comparison_table[display_columns],
        column_config=column_config,
        width="stretch",
        hide_index=True,
    )
    detail_columns = [
        "rank",
        "height_deviation_mm",
        "height_band_status",
        "width_deviation_mm",
        "width_band_status",
        "combined_objective_score",
        "support_status",
        "training_observation_count",
    ]
    with st.expander("Ranking details"):
        st.dataframe(
            comparison_table[detail_columns],
            column_config=column_config,
            width="stretch",
            hide_index=True,
        )
        for row in saved_results["top"].itertuples(index=False):
            st.markdown(f"**Rank {row.rank}:** {row.ranking_reason}")
    st.download_button(
        "Download all ranked search results (CSV)",
        data=results_to_csv(saved_results["candidates"]),
        file_name="waam_exploratory_tuning_results.csv",
        mime="text/csv",
        key="download_exploratory_tuning_csv",
        width="stretch",
    )

    candidate_indices = list(range(len(saved_results["top"])))
    selected_index = st.selectbox(
        "Candidate to compare or load",
        options=candidate_indices,
        format_func=lambda index: (
            f"Rank {int(saved_results['top'].iloc[index]['rank'])} — "
            f"{saved_results['top'].iloc[index]['predicted_height_mm']:.3f} mm H / "
            f"{saved_results['top'].iloc[index]['predicted_width_mm']:.3f} mm W"
        ),
        key="selected_tuning_candidate",
    )
    selected_candidate = saved_results["top"].iloc[selected_index]
    candidate_columns = st.columns(2)
    with candidate_columns[0]:
        compare_candidate = st.button(
            "Compare Candidate",
            key="compare_selected_candidate",
            width="stretch",
        )
    with candidate_columns[1]:
        load_candidate = st.button(
            "Load Candidate in Geometry Prediction",
            key="load_selected_candidate",
            width="stretch",
        )
    if compare_candidate:
        current_row = saved_results["current"].iloc[0]
        st.session_state["candidate_comparison"] = {
            "rank": int(selected_candidate["rank"]),
            "candidate_parameters": {
                name: float(selected_candidate[name]) for name in FEATURE_NAMES
            },
            "candidate_predictions": (
                float(selected_candidate["predicted_height_mm"]),
                float(selected_candidate["predicted_width_mm"]),
            ),
            "current_parameters": {
                name: float(current_row[name]) for name in FEATURE_NAMES
            },
            "current_predictions": (
                float(current_row["predicted_height_mm"]),
                float(current_row["predicted_width_mm"]),
            ),
            "target_height": float(target_height),
            "target_width": float(target_width),
        }
        st.switch_page(RESULTS_PAGE_PATH)
    if load_candidate:
        candidate_parameters = {
            name: float(selected_candidate[name]) for name in FEATURE_NAMES
        }
        st.session_state["waam_process_values"] = candidate_parameters.copy()
        for name, value in candidate_parameters.items():
            st.session_state[f"process_{name}"] = value
        _clear_exploratory_tuning_results()
        st.switch_page(GEOMETRY_PAGE_PATH)

    plot_rows = pd.concat(
        [saved_results["current"], saved_results["top"].head(5)],
        ignore_index=True,
    )
    labels = [
        "Current" if row["rank"] == "Current" else f"Rank {row['rank']}"
        for _, row in plot_rows.iterrows()
    ]
    chart_columns = st.columns(2)
    for column, target_label, deviation_column, tolerance in (
        (chart_columns[0], "Height", "height_deviation_mm", height_tolerance),
        (chart_columns[1], "Width", "width_deviation_mm", width_tolerance),
    ):
        with column:
            figure, axis = plt.subplots(figsize=(6, 3.5), facecolor="#FFFFFF")
            axis.set_facecolor("#FFFFFF")
            values = plot_rows[deviation_column].astype(float).to_numpy()
            bars = axis.bar(labels, values, color="#B87333", width=0.62)
            axis.axhline(0, color="#242424", linewidth=0.9)
            axis.axhline(tolerance, color="#8B4F1F", linestyle="--", linewidth=1)
            axis.axhline(-tolerance, color="#8B4F1F", linestyle="--", linewidth=1)
            axis.set_title(
                f"Predicted {target_label.lower()} deviation",
                loc="left",
                color="#242424",
            )
            axis.set_ylabel("Prediction minus target (mm)", color="#6B6560")
            axis.tick_params(axis="both", colors="#6B6560")
            axis.tick_params(axis="x", rotation=25, labelsize=8)
            axis.grid(axis="y", color="#DDD6CE", alpha=0.8)
            axis.set_axisbelow(True)
            axis.spines[["top", "right"]].set_visible(False)
            axis.spines[["bottom", "left"]].set_color("#DDD6CE")
            axis.bar_label(bars, fmt="%.2f", padding=2, fontsize=8)
            figure.tight_layout()
            st.pyplot(figure, width="stretch")
            plt.close(figure)


def render_exploratory_tuning_page() -> None:
    config = load_config()
    model_status = load_model_status()
    process_values = _ensure_process_state(config)
    _ensure_target_state(config)
    process_validation = validate_process_parameters(
        process_values, config.process_parameters
    )
    _render_page_header(
        "Exploratory Tuning",
        "Set target dimensions and rank observed process settings.",
    )
    target_columns = st.columns(2)
    with target_columns[0]:
        with st.container(border=True):
            st.markdown("#### Height target")
            st.number_input(
                "Target bead height (mm)",
                min_value=0.01,
                max_value=100.0,
                step=0.1,
                key="target_height",
                on_change=_sync_target_value,
                args=("target_height",),
            )
            st.number_input(
                "Height tolerance (mm)",
                min_value=0.01,
                max_value=100.0,
                step=0.05,
                key="height_tolerance",
                on_change=_sync_target_value,
                args=("height_tolerance",),
            )
    with target_columns[1]:
        with st.container(border=True):
            st.markdown("#### Width target")
            st.number_input(
                "Target bead width (mm)",
                min_value=0.01,
                max_value=100.0,
                step=0.1,
                key="target_width",
                on_change=_sync_target_value,
                args=("target_width",),
            )
            st.number_input(
                "Width tolerance (mm)",
                min_value=0.01,
                max_value=100.0,
                step=0.05,
                key="width_tolerance",
                on_change=_sync_target_value,
                args=("width_tolerance",),
            )

    _render_tuning_tab(
        model_status,
        process_values,
        process_validation.is_valid,
        float(st.session_state["target_height"]),
        float(st.session_state["target_width"]),
        float(st.session_state["height_tolerance"]),
        float(st.session_state["width_tolerance"]),
    )


def _comparison_table(
    first_parameters: dict[str, float],
    second_parameters: dict[str, float],
    first_predictions: tuple[float, float],
    second_predictions: tuple[float, float],
    first_label: str,
    second_label: str,
) -> pd.DataFrame:
    data = {
        "Measure": [
            *(
                "Wire Feed Speed (in/min)"
                if name == "Wire Feed Speed"
                else name
                for name in FEATURE_NAMES
            ),
            "Predicted bead height (mm)",
            "Predicted bead width (mm)",
        ],
        first_label: [
            *(first_parameters[name] for name in FEATURE_NAMES),
            first_predictions[0],
            first_predictions[1],
        ],
        second_label: [
            *(second_parameters[name] for name in FEATURE_NAMES),
            second_predictions[0],
            second_predictions[1],
        ],
    }
    data["Difference (second - first)"] = [
        second - first
        for first, second in zip(data[first_label], data[second_label])
    ]
    return pd.DataFrame(data)


def render_results_comparison_page() -> None:
    config = load_config()
    model_status = load_model_status()
    process_values = _ensure_process_state(config)
    _render_page_header(
        "Results & Comparison",
        "Compare estimated geometry and process settings across configurations.",
    )

    if model_status.state not in {
        "EXPERIMENTAL_MODEL_LOADED",
        "VALIDATED_MODEL_AVAILABLE",
    }:
        st.error(model_status.message)
        return
    process_validation = validate_process_parameters(
        process_values, config.process_parameters
    )
    if not process_validation.is_valid:
        for error in process_validation.errors:
            st.error(error)
        return

    baseline_parameters = dict(st.session_state["waam_baseline_parameters"])
    try:
        current_predictions = predict_experimental_pair(model_status, process_values)
        baseline_predictions = st.session_state.get("waam_baseline_predictions")
        if baseline_predictions is None:
            baseline_predictions = predict_experimental_pair(
                model_status, baseline_parameters
            )
            st.session_state["waam_baseline_predictions"] = tuple(
                baseline_predictions
            )
    except (TypeError, ValueError, AttributeError, RuntimeError) as exc:
        st.error(f"Comparison predictions could not be calculated: {exc}")
        return

    baseline_label = st.session_state.get(
        "waam_baseline_label", "Starting configuration"
    )
    st.markdown(f"#### Current process vs. {baseline_label.lower()}")
    st.dataframe(
        _comparison_table(
            baseline_parameters,
            process_values,
            tuple(baseline_predictions),
            tuple(current_predictions),
            baseline_label,
            "Current",
        ),
        width="stretch",
        hide_index=True,
    )
    figure = create_prediction_comparison_figure(
        tuple(baseline_predictions),
        tuple(current_predictions),
        first_label=baseline_label,
        second_label="Current",
    )
    with st.container(border=True, key="baseline_comparison_chart"):
        st.pyplot(figure, width="stretch")
    plt.close(figure)

    if st.button("Save Current as Baseline", key="save_baseline_from_results"):
        st.session_state["waam_baseline_parameters"] = process_values.copy()
        st.session_state["waam_baseline_predictions"] = tuple(current_predictions)
        st.session_state["waam_baseline_label"] = "Saved baseline"
        st.toast("Baseline saved.")

    candidate = st.session_state.get("candidate_comparison")
    if candidate is not None:
        st.markdown(f"#### Search candidate — Rank {candidate['rank']}")
        st.caption(
            f"Search targets: {candidate['target_height']:.3f} mm height and "
            f"{candidate['target_width']:.3f} mm width."
        )
        st.dataframe(
            _comparison_table(
                candidate["current_parameters"],
                candidate["candidate_parameters"],
                tuple(candidate["current_predictions"]),
                tuple(candidate["candidate_predictions"]),
                "Search-time current",
                "Candidate",
            ),
            width="stretch",
            hide_index=True,
        )
        figure = create_prediction_comparison_figure(
            tuple(candidate["current_predictions"]),
            tuple(candidate["candidate_predictions"]),
            first_label="Search-time current",
            second_label=f"Candidate Rank {candidate['rank']}",
        )
        with st.container(border=True, key="candidate_comparison_chart"):
            st.pyplot(figure, width="stretch")
        plt.close(figure)
        st.page_link(
            GEOMETRY_PAGE_PATH,
            label="Open Geometry Prediction",
            icon=":material/tune:",
        )


def render_model_limitations_page() -> None:
    model_status = load_model_status()
    if model_status.state != "EXPERIMENTAL_MODEL_LOADED":
        _render_page_header(
            "Model Performance",
            "Architecture, process inputs, geometry outputs, and performance.",
        )
        st.info(model_status.message)
        return

    _render_page_header(
        "Model Performance",
        "Architecture, process inputs, geometry outputs, and performance.",
    )

    try:
        results = pd.read_csv(MODEL_RESULTS_PATH)
    except (OSError, ValueError) as exc:
        st.error(f"Model-comparison results could not be read: {exc}")
        return
    random_forest = results.loc[results["model"] == "Random Forest"]
    random_forest = random_forest.loc[
        random_forest["target"].isin(["height", "width"])
    ]
    results_table = random_forest[
        ["target", "test_mae", "test_rmse", "test_r2"]
    ].copy()
    results_table["target"] = results_table["target"].map(
        {"height": "Bead height", "width": "Bead width"}
    )
    results_table.columns = [
        "Target",
        "MAE (mm)",
        "RMSE (mm)",
        "R²",
    ]
    model_name = (model_status.height_metadata or {}).get(
        "model_name", "Random Forest"
    )
    st.markdown("#### Architecture")
    st.write(f"{model_name} regression models estimate bead height and bead width.")
    st.markdown("#### Inputs and outputs")
    input_output_columns = st.columns(2)
    with input_output_columns[0]:
        st.markdown("**Inputs**")
        st.write(
            "Voltage (V) · Wire Feed Speed (in/min) · "
            "Travel Speed (mm/min) · CTWD (mm)"
        )
    with input_output_columns[1]:
        st.markdown("**Outputs**")
        st.write("Predicted bead height (mm) · predicted bead width (mm)")

    st.markdown("#### Performance metrics")
    st.dataframe(results_table, width="stretch", hide_index=True)
    st.markdown("#### Held-out prediction error (mm)")
    figure, axis = plt.subplots(figsize=(7, 3.8), facecolor="#FFFFFF")
    axis.set_facecolor("#FFFFFF")
    positions = range(len(results_table))
    bar_width = 0.34
    mae_bars = axis.bar(
        [position - bar_width / 2 for position in positions],
        random_forest["test_mae"].to_numpy(dtype=float),
        width=bar_width,
        label="MAE",
        color="#B87333",
    )
    rmse_bars = axis.bar(
        [position + bar_width / 2 for position in positions],
        random_forest["test_rmse"].to_numpy(dtype=float),
        width=bar_width,
        label="RMSE",
        color="#242424",
    )
    axis.set_xticks(list(positions), results_table["Target"].tolist())
    axis.set_ylabel("Error (mm)", color="#6B6560")
    axis.tick_params(axis="both", colors="#6B6560")
    axis.grid(axis="y", color="#DDD6CE", alpha=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["bottom", "left"]].set_color("#DDD6CE")
    axis.legend(frameon=False, ncols=2)
    axis.bar_label(mae_bars, fmt="%.2f", padding=2, fontsize=8)
    axis.bar_label(rmse_bars, fmt="%.2f", padding=2, fontsize=8)
    figure.tight_layout()
    st.pyplot(figure, width="stretch")
    plt.close(figure)


def render_help_page() -> None:
    config = load_config()
    _render_page_header(
        "Help & User Guide",
        "Process inputs, predictions, comparisons, and search results.",
    )
    st.markdown("#### Process inputs")
    process_rows = [
        {
            "Input": parameter.label,
            "Displayed unit": parameter.unit,
        }
        for parameter in config.process_parameters
    ]
    st.dataframe(pd.DataFrame(process_rows), width="stretch", hide_index=True)

    with st.expander("Using the workspace"):
        steps = st.columns(3)
        guide_sections = (
            (
                "Predict geometry",
                "Adjust the four process inputs. Estimated bead height and width "
                "update automatically.",
            ),
            (
                "Compare configurations",
                "Save a process setup as the baseline, then review differences in "
                "settings and estimated geometry.",
            ),
            (
                "Search observed settings",
                "Enter target dimensions and tolerances. Search results can be "
                "downloaded as CSV.",
            ),
        )
        for column, (heading, description) in zip(steps, guide_sections):
            with column:
                with st.container(border=True):
                    st.markdown(f"#### {heading}")
                    st.write(description)

    with st.expander("How to read the tuning results"):
        st.markdown(
            "- **Prediction minus target** is a signed target deviation.\n"
            "- **Within selected target band** means the estimate lies within the "
            "entered tolerance.\n"
            "- **Weighted score** ranks candidates using the selected geometry "
            "weights.\n"
            "- Candidates are observed training configurations, not validated "
            "physical process recommendations."
        )
    st.page_link(
        "pages/model_limitations.py",
        label="View Model Performance",
        icon=":material/info:",
    )
