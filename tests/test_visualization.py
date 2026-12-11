import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from waam_ai.comparison import compare_geometry
from waam_ai.visualization import (
    create_geometry_comparison_figure,
    create_prediction_comparison_figure,
)


def test_process_comparison_chart_shows_baseline_and_current_predictions():
    figure = create_prediction_comparison_figure(
        (4.309, 4.728),
        (4.409, 5.985),
        first_label="Starting configuration",
        second_label="Current",
    )
    axis = figure.axes[0]
    assert [text.get_text() for text in figure.legends[0].get_texts()] == [
        "Starting configuration",
        "Current",
    ]
    assert [tick.get_text() for tick in axis.get_xticklabels()] == [
        "Bead height",
        "Bead width",
    ]
    assert [bar.get_height() for bar in axis.containers[0]] == [4.309, 4.728]
    assert [bar.get_height() for bar in axis.containers[1]] == [4.409, 5.985]
    plt.close(figure)


def test_geometry_chart_uses_grouped_bars_and_millimeter_axis():
    comparison = compare_geometry(4.309, 4.728, 4.0, 5.0, 0.25, 0.25)
    figure = create_geometry_comparison_figure(comparison)
    axis = figure.axes[0]
    target_bars, predicted_bars = axis.containers

    assert [text.get_text() for text in figure.legends[0].get_texts()] == [
        "Target",
        "Current",
    ]
    assert [tick.get_text() for tick in axis.get_xticklabels()] == [
        "Bead height",
        "Bead width",
    ]
    assert axis.get_ylabel() == "Geometry (mm)"
    assert all(
        target.get_x() + target.get_width() < predicted.get_x()
        or predicted.get_x() + predicted.get_width() < target.get_x()
        for target, predicted in zip(target_bars, predicted_bars)
    )
    assert [bar.get_height() for bar in target_bars] == [4.0, 5.0]
    assert [bar.get_height() for bar in predicted_bars] == [4.309, 4.728]
    plt.close(figure)


def test_geometry_chart_is_compact_and_labels_fit_figure():
    comparison = compare_geometry(4.309, 4.728, 4.0, 5.0, 0.25, 0.25)
    figure = create_geometry_comparison_figure(comparison)
    axis = figure.axes[0]
    figure.canvas.draw()

    width, height = figure.get_size_inches()
    assert width == 6.2
    assert 3.4 <= height <= 3.6
    assert max(
        title.get_fontsize()
        for title in (axis.title, axis._left_title, axis._right_title)
        if title.get_text()
    ) <= 9
    assert axis.yaxis.label.get_fontsize() <= 8
    assert all(label.get_fontsize() <= 7.5 for label in axis.get_xticklabels())
    assert all(label.get_fontsize() <= 7.5 for label in axis.get_yticklabels())
    assert all(
    label.get_fontsize() <= 7.5
        for label in figure.legends[0].get_texts()
    )

    tight_bbox = axis.get_tightbbox(figure.canvas.get_renderer())
    figure_bbox = figure.bbox
    assert tight_bbox.x0 >= 0
    assert tight_bbox.y0 >= 0
    assert tight_bbox.x1 <= figure_bbox.width
    assert tight_bbox.y1 <= figure_bbox.height
    plt.close(figure)
