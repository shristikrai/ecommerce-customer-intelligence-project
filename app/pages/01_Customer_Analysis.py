# ==========================================================
# Import Required Libraries
# ==========================================================

import sys
from pathlib import Path

import streamlit as st
from auth import require_login, logout_button


# ==========================================================
# Make the App Folder Importable
# ==========================================================

# This file is inside app/pages.
# parents[1] points back to the app folder.

APP_FOLDER = Path(__file__).resolve().parents[1]

if str(APP_FOLDER) not in sys.path:
    sys.path.append(str(APP_FOLDER))


# ==========================================================
# Import Database and Utility Functions
# ==========================================================

from database import load_query
from utils import read_dashboard_sql


# ==========================================================
# Page Configuration
# ==========================================================

st.set_page_config(
    page_title="Customer Analysis",
    page_icon="👥",
    layout="wide"
)
require_login()
logout_button()

# ==========================================================
# Page Header
# ==========================================================

st.title("Customer Analysis")

st.markdown(
    """
    This page analyzes customer activity and key marketplace performance
    indicators using data loaded directly from the MySQL database.
    """
)

st.divider()


# ==========================================================
# Load Customer KPI SQL Query
# ==========================================================

try:
    customer_kpi_query = read_dashboard_sql(
        "customer_kpis.sql"
    )

    customer_kpi_df = load_query(
        customer_kpi_query
    )

except FileNotFoundError as error:
    st.error(
        "The customer KPI SQL file could not be found."
    )
    st.exception(error)
    st.stop()


# ==========================================================
# Display Customer KPI Results
# ==========================================================

if not customer_kpi_df.empty:

    total_customers = customer_kpi_df.loc[
        0,
        "total_customers"
    ]

    total_orders = customer_kpi_df.loc[
        0,
        "total_orders"
    ]

    total_revenue = customer_kpi_df.loc[
        0,
        "total_revenue"
    ]

    average_review = customer_kpi_df.loc[
        0,
        "average_review"
    ]

    average_delivery_days = customer_kpi_df.loc[
        0,
        "average_delivery_days"
    ]

    top_payment_method = customer_kpi_df.loc[
        0,
        "top_payment_method"
    ]


    # ======================================================
    # Customer and Marketplace KPI Cards
    # ======================================================

    st.subheader("Customer and Marketplace KPIs")

    row1_col1, row1_col2, row1_col3 = st.columns(3)

    with row1_col1:
        st.metric(
            label="👥 Total Customers",
            value=f"{total_customers:,.0f}"
        )

    with row1_col2:
        st.metric(
            label="📦 Total Orders",
            value=f"{total_orders:,.0f}"
        )

    with row1_col3:
        st.metric(
            label="💰 Total Revenue",
            value=f"R$ {total_revenue:,.2f}"
        )


    row2_col1, row2_col2, row2_col3 = st.columns(3)

    with row2_col1:
        st.metric(
            label="⭐ Average Review",
            value=f"{average_review:.2f} / 5"
        )

    with row2_col2:
        st.metric(
            label="🚚 Average Delivery",
            value=f"{average_delivery_days:.1f} days"
        )

    with row2_col3:
        st.metric(
            label="💳 Top Payment Method",
            value=(
                str(top_payment_method)
                .replace("_", " ")
                .title()
            )
        )


    # ======================================================
    # Connection Confirmation
    # ======================================================

    #st.success(
   #     "Customer KPI data was loaded successfully from MySQL."
    #)


    # ======================================================
    # Preliminary Business Insight
    # ======================================================

    st.divider()

    st.subheader(" Initial Customer Insight")

    st.info(
        f"""
        The marketplace contains **{total_customers:,.0f} unique customers**
        and **{total_orders:,.0f} orders**.

        The most commonly used payment method is
        **{str(top_payment_method).replace("_", " ").title()}**.

        The average customer review is **{average_review:.2f} out of 5**,
        while the average delivery duration is approximately
        **{average_delivery_days:.1f} days**.
        """
    )

else:

    st.warning(
        """
        Customer KPI data could not be loaded from MySQL.

        Please check:

        - The MySQL server is running.
        - The `.env` database information is correct.
        - The `customer_kpis.sql` file exists.
        - The required MySQL tables are available.
        """
    )