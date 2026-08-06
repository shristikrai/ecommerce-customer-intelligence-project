from pathlib import Path

import streamlit as st


# ==========================================================
# Application Paths
# ==========================================================

APP_FOLDER = Path(__file__).resolve().parents[1]

LOGO_PATH = APP_FOLDER / "assets" / "brand_logo.png"


# ==========================================================
# Display Application Logo
# ==========================================================

def display_app_logo() -> None:
    """
    Display the Olist brand logo at the top of the dashboard.
    """

    if LOGO_PATH.exists():
        st.image(
            str(LOGO_PATH),
            width=180,
        )
    else:
        st.warning(
            f"Logo file was not found at: {LOGO_PATH}"
        )