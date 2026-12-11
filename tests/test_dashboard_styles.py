from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_dashboard_styles_define_narrow_layout_behavior():
    styles = (ROOT / "assets" / "dashboard.css").read_text(encoding="utf-8")
    assert "@media (max-width: 720px)" in styles
    assert "[data-testid=\"stSidebar\"]" in styles
    assert '[data-testid="stSidebar"] {\n    display: none !important;' not in styles
    assert "min-width: 100% !important" in styles


def test_geometry_chart_has_centered_mobile_layout_rules():
    styles = (ROOT / "assets" / "dashboard.css").read_text(encoding="utf-8")
    assert ".st-key-geometry_chart_layout" in styles
    assert "justify-content: center" in styles
    assert "object-fit: contain" in styles


def test_streamlit_source_uses_current_width_arguments():
    source_files = [
        ROOT / "app.py",
        *sorted((ROOT / "waam_ai").glob("*.py")),
    ]
    assert all(
        "use_container_width" not in path.read_text(encoding="utf-8")
        for path in source_files
    )


def test_premium_palette_is_configured_for_both_applications():
    required_colors = (
        "#171717",
        "#242424",
        "#B87333",
        "#D99A62",
        "#F5F3F0",
        "#FFFFFF",
        "#DDD6CE",
        "#6B6560",
    )
    style_files = (
        ROOT / "assets" / "dashboard.css",
        ROOT / "submission" / "assets" / "dashboard.css",
    )
    config_files = (
        ROOT / ".streamlit" / "config.toml",
        ROOT / "submission" / ".streamlit" / "config.toml",
    )

    for path in style_files:
        styles = path.read_text(encoding="utf-8").lower()
        assert all(color.lower() in styles for color in required_colors)

    for path in config_files:
        config = path.read_text(encoding="utf-8").lower()
        assert 'primarycolor = "#8b4f1f"' in config
        assert 'backgroundcolor = "#f5f3f0"' in config
        assert 'secondarybackgroundcolor = "#ffffff"' in config
        assert 'textcolor = "#242424"' in config
