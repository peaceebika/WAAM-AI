import matplotlib.pyplot as plt
import numpy as np
import streamlit as st

from .comparison import GeometryComparison


def create_prediction_comparison_figure(
    first_predictions: tuple[float, float],
    second_predictions: tuple[float, float],
    first_label: str = "Baseline",
    second_label: str = "Current",
):
    positions = np.arange(2)
    bar_width = 0.34
    figure, axis = plt.subplots(figsize=(6.2, 3.5), facecolor="#FFFFFF")
    axis.set_facecolor("#FFFFFF")
    axis.bar(
        positions - bar_width / 2,
        first_predictions,
        bar_width,
        label=first_label,
        color="#6B6560",
    )
    axis.bar(
        positions + bar_width / 2,
        second_predictions,
        bar_width,
        label=second_label,
        color="#B87333",
    )
    axis.set_xticks(positions, ["Bead height", "Bead width"])
    axis.set_ylabel("Geometry (mm)", fontsize=8, labelpad=5, color="#6B6560")
    axis.set_title(
        "Predicted geometry comparison",
        fontsize=9,
        fontweight="bold",
        loc="left",
        pad=7,
        color="#242424",
    )
    handles, labels = axis.get_legend_handles_labels()
    figure.legend(
        handles,
        labels,
        frameon=False,
        fontsize=7.5,
        ncol=2,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.015),
        handlelength=1.2,
        columnspacing=0.9,
    )
    axis.tick_params(axis="both", labelsize=7.5, length=3, pad=3, colors="#6B6560")
    axis.grid(axis="y", color="#DDD6CE", alpha=0.8, linestyle="--")
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["bottom", "left"]].set_color("#DDD6CE")
    for text in figure.legends[0].get_texts():
        text.set_color("#6B6560")
    figure.tight_layout(pad=1.1, rect=(0, 0.1, 1, 0.98))
    return figure


def create_geometry_comparison_figure(
    comparison: GeometryComparison,
    starting_predictions: tuple[float, float] | None = None,
):
    positions = np.arange(2)
    series_count = 3 if starting_predictions is not None else 2
    bar_width = 0.24 if starting_predictions is not None else 0.36
    predicted_height = comparison.target_height_mm + comparison.height_error_mm
    predicted_width = comparison.target_width_mm + comparison.width_error_mm
    series = [
        (
            "Target",
            [comparison.target_height_mm, comparison.target_width_mm],
            "#242424",
        )
    ]
    if starting_predictions is not None:
        series.append(("Starting", list(starting_predictions), "#6B6560"))
    series.append(
        ("Current", [predicted_height, predicted_width], "#B87333")
    )

    figure, axis = plt.subplots(figsize=(6.2, 3.5), facecolor="#FFFFFF")
    axis.set_facecolor("#FFFFFF")
    offset_scale = 0.65 if series_count == 2 else 1.12
    offsets = np.linspace(-offset_scale, offset_scale, series_count)
    for offset, (label, values, color) in zip(offsets, series):
        axis.bar(positions + offset * bar_width, values, bar_width, label=label, color=color)
    axis.set_xticks(positions, ["Bead height", "Bead width"])
    axis.set_ylabel("Geometry (mm)", fontsize=8, labelpad=5, color="#6B6560")
    axis.set_title(
        "Target, starting and current estimates"
        if starting_predictions is not None
        else "Target vs. model estimate",
        fontsize=9,
        fontweight="bold",
        loc="left",
        pad=7,
        color="#242424",
    )
    handles, labels = axis.get_legend_handles_labels()
    figure.legend(
        handles,
        labels,
        frameon=False,
        fontsize=7.5,
        ncol=series_count,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.015),
        handlelength=1.2,
        columnspacing=0.9,
    )
    axis.tick_params(axis="both", labelsize=7.5, length=3, pad=3, colors="#6B6560")
    axis.grid(axis="y", color="#DDD6CE", alpha=0.8, linestyle="--")
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["bottom", "left"]].set_color("#DDD6CE")
    for text in figure.legends[0].get_texts():
        text.set_color("#6B6560")
    figure.tight_layout(pad=1.1, rect=(0, 0.1, 1, 0.98))
    return figure


def _target_band_status(error_mm: float, within_selected_band: bool) -> str:
    if within_selected_band:
        return "Within selected target band"
    if error_mm > 0:
        return "Above selected target band"
    return "Below selected target band"


def render_geometry_comparison(
    comparison: GeometryComparison | None,
    height_tolerance_mm: float,
    width_tolerance_mm: float,
    starting_predictions: tuple[float, float] | None = None,
) -> None:
    st.subheader("Geometry comparison")
    if comparison is None:
        st.info("No comparison is available because a usable model prediction is not available.")
        return

    predicted_height = comparison.target_height_mm + comparison.height_error_mm
    predicted_width = comparison.target_width_mm + comparison.width_error_mm
    st.markdown("#### Prediction summary")
    height_column, width_column = st.columns(2)
    with height_column:
        with st.container(border=True):
            height_delta = None
            if starting_predictions is not None:
                height_delta_mm = round(
                    predicted_height - starting_predictions[0], 3
                )
                height_delta_mm = 0.0 if height_delta_mm == 0 else height_delta_mm
                height_delta = (
                    f"{height_delta_mm:+.3f} mm vs. start "
                    f"{starting_predictions[0]:.3f} mm"
                )
            st.metric(
                "Predicted bead height",
                f"{predicted_height:.3f} mm",
                delta=height_delta,
                delta_color="off",
            )
            st.markdown(
                '<div class="geometry-deviation-label">'
                "Predicted target deviation</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="geometry-deviation-value">'
                f"{comparison.height_error_mm:+.3f} mm</div>",
                unsafe_allow_html=True,
            )
            st.caption(
                f"Target {comparison.target_height_mm:.3f} mm | "
                f"selected tolerance ±{height_tolerance_mm:.3f} mm"
            )
            st.markdown(
                '<div class="geometry-band-status">'
                f"{_target_band_status(comparison.height_error_mm, comparison.height_within_tolerance)}"
                "</div>",
                unsafe_allow_html=True,
            )
    with width_column:
        with st.container(border=True):
            width_delta = None
            if starting_predictions is not None:
                width_delta_mm = round(predicted_width - starting_predictions[1], 3)
                width_delta_mm = 0.0 if width_delta_mm == 0 else width_delta_mm
                width_delta = (
                    f"{width_delta_mm:+.3f} mm vs. start "
                    f"{starting_predictions[1]:.3f} mm"
                )
            st.metric(
                "Predicted bead width",
                f"{predicted_width:.3f} mm",
                delta=width_delta,
                delta_color="off",
            )
            st.markdown(
                '<div class="geometry-deviation-label">'
                "Predicted target deviation</div>",
                unsafe_allow_html=True,
            )
            st.markdown(
                f'<div class="geometry-deviation-value">'
                f"{comparison.width_error_mm:+.3f} mm</div>",
                unsafe_allow_html=True,
            )
            st.caption(
                f"Target {comparison.target_width_mm:.3f} mm | "
                f"selected tolerance ±{width_tolerance_mm:.3f} mm"
            )
            st.markdown(
                '<div class="geometry-band-status">'
                f"{_target_band_status(comparison.width_error_mm, comparison.width_within_tolerance)}"
                "</div>",
                unsafe_allow_html=True,
            )


    st.markdown("#### Target versus prediction")
    figure = create_geometry_comparison_figure(comparison, starting_predictions)
    with st.container(border=True, key="geometry_chart_layout"):
        left_spacer, chart_column, right_spacer = st.columns([1, 3, 1])
        with chart_column:
            st.pyplot(figure, width="stretch")
    plt.close(figure)
