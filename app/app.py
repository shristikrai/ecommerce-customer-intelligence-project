# ==========================================================
# Import Required Libraries
# ==========================================================

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from components.branding import (
    LOGO_PATH,
    display_app_logo,
)

from auth import (
    initialize_authentication,
    login_page,
    logout_button,
)


# ==========================================================
# Page Configuration
# ==========================================================

st.set_page_config(
    page_title="E-commerce Customer Intelligence Platform",
    page_icon=str(LOGO_PATH),
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================================
# Initialize Authentication
# ==========================================================

initialize_authentication()


# ==========================================================
# Show Login Page Before Dashboard
# ==========================================================

if not st.session_state.authenticated:
    login_page()
    st.stop()


# ==========================================================
# Display Dashboard Branding
# ==========================================================

display_app_logo()


# ==========================================================
# Authenticated User Controls
# ==========================================================

logout_button()


# ==========================================================
# File Paths
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_FOLDER = PROJECT_ROOT / "data" / "raw1"


# ==========================================================
# Load Data
# ==========================================================

@st.cache_data
def load_data():
    """
    Load the required Olist datasets from the data/raw1 folder.

    Returns:
        tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        Customer, order, payment, and review DataFrames.
    """

    customers = pd.read_csv(
        DATA_FOLDER / "olist_customers_dataset.csv"
    )

    orders = pd.read_csv(
        DATA_FOLDER / "olist_orders_dataset.csv"
    )

    payments = pd.read_csv(
        DATA_FOLDER / "olist_order_payments_dataset.csv"
    )

    reviews = pd.read_csv(
        DATA_FOLDER / "olist_order_reviews_dataset.csv"
    )

    return customers, orders, payments, reviews


# ==========================================================
# Load and Validate Data
# ==========================================================

try:
    customers_df, orders_df, payments_df, reviews_df = load_data()

except FileNotFoundError as error:
    st.error(
        """
        One or more required CSV files could not be found.

        Please confirm that the files are stored inside:

        `data/raw1/`
        """
    )

    st.exception(error)
    st.stop()

except pd.errors.EmptyDataError as error:
    st.error(
        """
        One or more CSV files are empty.

        Please confirm that the Olist CSV files contain data.
        """
    )

    st.exception(error)
    st.stop()

except pd.errors.ParserError as error:
    st.error(
        """
        One or more CSV files could not be read correctly.

        Please verify that the files are valid CSV files.
        """
    )

    st.exception(error)
    st.stop()

except Exception as error:
    st.error(
        """
        An unexpected error occurred while loading the dashboard data.
        """
    )

    st.exception(error)
    st.stop()


# ==========================================================
# Validate Required Columns
# ==========================================================

required_customer_columns = {
    "customer_unique_id",
}

required_order_columns = {
    "order_id",
    "order_purchase_timestamp",
    "order_delivered_customer_date",
}

required_payment_columns = {
    "order_id",
    "payment_type",
    "payment_value",
}

required_review_columns = {
    "review_id",
    "review_score",
}


def validate_required_columns(
    dataframe: pd.DataFrame,
    required_columns: set[str],
    dataset_name: str,
) -> None:
    """
    Confirm that a DataFrame contains the columns required
    by the executive dashboard.
    """

    missing_columns = required_columns.difference(dataframe.columns)

    if missing_columns:
        missing_columns_text = ", ".join(
            sorted(missing_columns)
        )

        st.error(
            f"""
            The **{dataset_name}** dataset is missing required columns:

            `{missing_columns_text}`
            """
        )

        st.stop()


validate_required_columns(
    customers_df,
    required_customer_columns,
    "customers",
)

validate_required_columns(
    orders_df,
    required_order_columns,
    "orders",
)

validate_required_columns(
    payments_df,
    required_payment_columns,
    "payments",
)

validate_required_columns(
    reviews_df,
    required_review_columns,
    "reviews",
)


# ==========================================================
# Data Preparation
# ==========================================================

orders_df["order_purchase_timestamp"] = pd.to_datetime(
    orders_df["order_purchase_timestamp"],
    errors="coerce",
)

orders_df["order_delivered_customer_date"] = pd.to_datetime(
    orders_df["order_delivered_customer_date"],
    errors="coerce",
)

orders_df["delivery_days"] = (
    orders_df["order_delivered_customer_date"]
    - orders_df["order_purchase_timestamp"]
).dt.days

orders_df["purchase_month"] = (
    orders_df["order_purchase_timestamp"]
    .dt.to_period("M")
    .astype(str)
)

payments_df["payment_value"] = pd.to_numeric(
    payments_df["payment_value"],
    errors="coerce",
)

reviews_df["review_score"] = pd.to_numeric(
    reviews_df["review_score"],
    errors="coerce",
)


# ==========================================================
# Remove Invalid Delivery Durations
# ==========================================================

orders_df.loc[
    orders_df["delivery_days"] < 0,
    "delivery_days",
] = pd.NA


# ==========================================================
# Merge Order and Payment Data
# ==========================================================

revenue_df = payments_df.merge(
    orders_df[
        [
            "order_id",
            "order_purchase_timestamp",
            "purchase_month",
        ]
    ],
    on="order_id",
    how="left",
)


# ==========================================================
# Calculate Executive KPIs
# ==========================================================

total_customers = customers_df[
    "customer_unique_id"
].nunique()

total_orders = orders_df[
    "order_id"
].nunique()

total_revenue = payments_df[
    "payment_value"
].sum()

average_review = reviews_df[
    "review_score"
].mean()

average_delivery_days = (
    orders_df["delivery_days"]
    .dropna()
    .mean()
)

payment_type_counts = (
    payments_df["payment_type"]
    .dropna()
    .value_counts()
)

if payment_type_counts.empty:
    top_payment_type = "Not Available"
else:
    top_payment_type = payment_type_counts.idxmax()


# ==========================================================
# Safely Handle Missing KPI Results
# ==========================================================

if pd.isna(total_revenue):
    total_revenue = 0.0

if pd.isna(average_review):
    average_review = 0.0

if pd.isna(average_delivery_days):
    average_delivery_days = 0.0


# ==========================================================
# Prepare Monthly Order Trend
# ==========================================================

monthly_orders = (
    orders_df
    .dropna(
        subset=["order_purchase_timestamp"]
    )
    .groupby("purchase_month")
    .agg(
        total_orders=(
            "order_id",
            "nunique",
        )
    )
    .reset_index()
)

monthly_orders["purchase_month"] = pd.to_datetime(
    monthly_orders["purchase_month"],
    format="%Y-%m",
    errors="coerce",
)

monthly_orders = (
    monthly_orders
    .dropna(subset=["purchase_month"])
    .sort_values("purchase_month")
)


# ==========================================================
# Remove Incomplete Months with Very Low Order Activity
# ==========================================================

monthly_orders = monthly_orders[
    monthly_orders["total_orders"] >= 100
].copy()


# ==========================================================
# Prepare Monthly Revenue Trend
# ==========================================================

monthly_revenue = (
    revenue_df
    .dropna(
        subset=["purchase_month"]
    )
    .groupby("purchase_month")
    .agg(
        total_revenue=(
            "payment_value",
            "sum",
        )
    )
    .reset_index()
)

monthly_revenue["purchase_month"] = pd.to_datetime(
    monthly_revenue["purchase_month"],
    format="%Y-%m",
    errors="coerce",
)

monthly_revenue = (
    monthly_revenue
    .dropna(subset=["purchase_month"])
    .sort_values("purchase_month")
)


# ==========================================================
# Remove Incomplete Months with Very Low Revenue Activity
# ==========================================================

monthly_revenue = monthly_revenue[
    monthly_revenue["total_revenue"] >= 10000
].copy()


# ==========================================================
# Prepare Payment Distribution
# ==========================================================

payment_distribution = (
    payments_df
    .dropna(subset=["payment_type"])
    .groupby("payment_type")
    .agg(
        transaction_count=(
            "order_id",
            "count",
        ),
        payment_value=(
            "payment_value",
            "sum",
        ),
    )
    .reset_index()
    .sort_values(
        by="transaction_count",
        ascending=False,
    )
)

payment_distribution["payment_type"] = (
    payment_distribution["payment_type"]
    .str.replace(
        "_",
        " ",
        regex=False,
    )
    .str.title()
)


# ==========================================================
# Prepare Review Distribution
# ==========================================================

review_distribution = (
    reviews_df
    .dropna(subset=["review_score"])
    .groupby("review_score")
    .agg(
        review_count=(
            "review_id",
            "count",
        )
    )
    .reset_index()
    .sort_values("review_score")
)


# ==========================================================
# Sidebar User Information
# ==========================================================

current_username = (
    st.session_state.username
    if st.session_state.username
    else "User"
)

st.sidebar.markdown("### Olist Dashboard")

st.sidebar.caption(
    "E-Commerce Customer Intelligence Platform"
)

st.sidebar.markdown("---")

st.sidebar.write(
    f"Welcome, **{current_username}**!"
)


# ==========================================================
# Dashboard Header
# ==========================================================

st.title("E-Commerce Customer Intelligence Platform")

st.subheader("Executive Dashboard")

st.markdown(
    """
    This dashboard provides a high-level overview of customer activity,
    orders, revenue, payment behavior, customer reviews, and delivery
    performance within the Brazilian Olist e-commerce marketplace.
    """
)

st.success(
    f"Welcome, **{current_username}**. You are successfully logged in."
)

st.divider()


# ==========================================================
# Executive KPI Cards
# ==========================================================

st.header("Executive KPIs")

row1_col1, row1_col2, row1_col3 = st.columns(3)

with row1_col1:
    st.metric(
        label="Total Customers",
        value=f"{int(total_customers):,}",
    )

with row1_col2:
    st.metric(
        label="Total Orders",
        value=f"{int(total_orders):,}",
    )

with row1_col3:
    st.metric(
        label="Total Revenue",
        value=f"R$ {float(total_revenue):,.2f}",
    )


row2_col1, row2_col2, row2_col3 = st.columns(3)

with row2_col1:
    st.metric(
        label="Average Review",
        value=f"{float(average_review):.2f} / 5",
    )

with row2_col2:
    st.metric(
        label="Average Delivery",
        value=f"{float(average_delivery_days):.1f} days",
    )

with row2_col3:
    st.metric(
        label="Top Payment Method",
        value=(
            top_payment_type.replace(
                "_",
                " ",
            ).title()
            if top_payment_type != "Not Available"
            else top_payment_type
        ),
    )


st.divider()


# ==========================================================
# Business Performance Trends
# ==========================================================

st.header("Business Performance Trends")

chart1, chart2 = st.columns(2)


# ==========================================================
# Monthly Orders Chart
# ==========================================================

with chart1:
    st.subheader("Monthly Orders")

    if not monthly_orders.empty:
        monthly_orders_figure = px.line(
            monthly_orders,
            x="purchase_month",
            y="total_orders",
            markers=True,
            labels={
                "purchase_month": "Purchase Month",
                "total_orders": "Total Orders",
            },
        )

        monthly_orders_figure.update_traces(
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Orders: %{y:,}"
                "<extra></extra>"
            )
        )

        monthly_orders_figure.update_layout(
            xaxis_title="Purchase Month",
            yaxis_title="Total Orders",
            hovermode="x unified",
            height=420,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            monthly_orders_figure,
            width="stretch",
        )

        st.caption(
            """
            Order volume increased considerably throughout 2017 and remained
            strong during most of 2018, reflecting growing marketplace activity.
            """
        )

    else:
        st.info(
            "No monthly order information is available."
        )


# ==========================================================
# Monthly Revenue Chart
# ==========================================================

with chart2:
    st.subheader("Monthly Revenue Trend")

    if not monthly_revenue.empty:
        monthly_revenue_figure = px.line(
            monthly_revenue,
            x="purchase_month",
            y="total_revenue",
            markers=True,
            labels={
                "purchase_month": "Purchase Month",
                "total_revenue": "Revenue",
            },
        )

        monthly_revenue_figure.update_traces(
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Revenue: R$ %{y:,.2f}"
                "<extra></extra>"
            )
        )

        monthly_revenue_figure.update_layout(
            xaxis_title="Purchase Month",
            yaxis_title="Revenue (R$)",
            hovermode="x unified",
            height=420,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            monthly_revenue_figure,
            width="stretch",
        )

        st.caption(
            """
            Monthly revenue follows a pattern similar to order volume,
            indicating that marketplace growth was largely driven by
            increased transaction activity.
            """
        )

    else:
        st.info(
            "No monthly revenue information is available."
        )


st.divider()


# ==========================================================
# Customer and Transaction Overview
# ==========================================================

st.header("Customer and Transaction Overview")

chart3, chart4 = st.columns(2)


# ==========================================================
# Payment Method Distribution Chart
# ==========================================================

with chart3:
    st.subheader("Payment Method Distribution")

    if not payment_distribution.empty:
        payment_figure = px.bar(
            payment_distribution,
            x="payment_type",
            y="transaction_count",
            text="transaction_count",
            labels={
                "payment_type": "Payment Method",
                "transaction_count": "Transaction Count",
            },
        )

        payment_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Transactions: %{y:,}"
                "<extra></extra>"
            ),
        )

        payment_figure.update_layout(
            xaxis_title="Payment Method",
            yaxis_title="Transaction Count",
            showlegend=False,
            height=420,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            payment_figure,
            width="stretch",
        )

        st.caption(
            """
            Credit cards dominate transaction activity, while boleto is the
            second-most commonly used payment method.
            """
        )

    else:
        st.info(
            "No payment-method information is available."
        )


# ==========================================================
# Review Score Distribution Chart
# ==========================================================

with chart4:
    st.subheader("Review Score Distribution")

    if not review_distribution.empty:
        review_figure = px.bar(
            review_distribution,
            x="review_score",
            y="review_count",
            text="review_count",
            labels={
                "review_score": "Review Score",
                "review_count": "Review Count",
            },
        )

        review_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
            hovertemplate=(
                "<b>Review score: %{x}</b><br>"
                "Reviews: %{y:,}"
                "<extra></extra>"
            ),
        )

        review_figure.update_layout(
            xaxis_title="Review Score",
            yaxis_title="Review Count",
            showlegend=False,
            height=420,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        review_figure.update_xaxes(
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
        )

        st.plotly_chart(
            review_figure,
            width="stretch",
        )

        st.caption(
            """
            Five-star reviews represent the largest share of customer feedback,
            indicating generally positive customer satisfaction.
            """
        )

    else:
        st.info(
            "No review-score information is available."
        )


st.divider()


# ==========================================================
# Executive Business Insights
# ==========================================================

st.header(" Executive Insights")

insight1, insight2, insight3 = st.columns(3)

with insight1:
    st.info(
        f"""
        **Customer and Order Activity**

        The marketplace contains **{int(total_customers):,} unique customers**
        and **{int(total_orders):,} orders**.
        """
    )

with insight2:
    formatted_top_payment_type = (
        top_payment_type.replace(
            "_",
            " ",
        ).title()
        if top_payment_type != "Not Available"
        else top_payment_type
    )

    st.info(
        f"""
        **Payment Preference**

        **{formatted_top_payment_type}** is the most commonly used
        payment method.
        """
    )

with insight3:
    st.info(
        f"""
        **Customer Experience**

        The average customer review is
        **{float(average_review):.2f} out of 5**, while the average
        delivery duration is approximately
        **{float(average_delivery_days):.1f} days**.
        """
    )


# ==========================================================
# Additional Project Overview
# ==========================================================

st.divider()

st.header("Project Technology Stack")

technology_col1, technology_col2, technology_col3 = st.columns(3)

with technology_col1:
    st.info(
        """
        **Data Storage**

        The Olist CSV datasets were consumed and stored in a
        MySQL relational database.
        """
    )

with technology_col2:
    st.info(
        """
        **Data Analysis**

        Pandas, SQL, Plotly, and Cufflinks were used to explore
        patterns and generate business insights.
        """
    )

with technology_col3:
    st.info(
        """
        **Dashboard Application**

        Streamlit was used to build an interactive multipage
        analytics dashboard.
        """
    )


# ==========================================================
# Dashboard Navigation Message
# ==========================================================

st.success(
    """
    👈 Use the sidebar to explore detailed customer, order, payment,
    product, seller, review, delivery, and geographic analysis pages.
    """
)