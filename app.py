from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="WAAM-AI | Geometry Intelligence",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="auto",
)

style_path = ROOT / "assets" / "dashboard.css"
st.markdown(
    f"<style>{style_path.read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True,
)

st.logo(
    str(ROOT / "assets" / "waam_ai_logo.svg"),
    size="large",
    icon_image=str(ROOT / "assets" / "waam_ai_mark.svg"),
    icon_size="small",
)

navigation = st.navigation(
    {
        "WORKSPACE": [
            st.Page(
                "pages/overview.py",
                title="Overview",
                icon=":material/dashboard:",
                default=True,
            ),
            st.Page(
                "pages/geometry_prediction.py",
                title="Geometry Prediction",
                icon=":material/tune:",
            ),
            st.Page(
                "pages/exploratory_tuning.py",
                title="Exploratory Tuning",
                icon=":material/search:",
            ),
            st.Page(
                "pages/results_comparison.py",
                title="Results & Comparison",
                icon=":material/compare_arrows:",
            ),
        ],
        "RESOURCES": [
            st.Page(
                "pages/model_limitations.py",
                title="Model Performance",
                icon=":material/analytics:",
            ),
            st.Page(
                "pages/help_user_guide.py",
                title="Help & User Guide",
                icon=":material/help_outline:",
            ),
        ],
    },
    position="sidebar",
    expanded=True,
)

st.sidebar.markdown(
    '<div class="sidebar-attribution">'
    '<span>Designed &amp; Developed by</span>'
    '<a class="sidebar-attribution-link" href="https://peaceebika.github.io/" '
    'target="_blank" rel="noopener noreferrer">'
    'Peace Chinemere Ebika<span aria-hidden="true"> ↗</span></a>'
    '<small>© 2026 WAAM-AI</small>'
    "</div>",
    unsafe_allow_html=True,
)

navigation.run()
