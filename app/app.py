# ==========================================================
# Import Required Libraries
# ==========================================================

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


# ==========================================================
# Page Configuration
# ==========================================================

st.set_page_config(
    page_title="E-commerce Customer Intelligence Platform",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded"
)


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


# ==========================================================
# Data Preparation
# ==========================================================

orders_df["order_purchase_timestamp"] = pd.to_datetime(
    orders_df["order_purchase_timestamp"],
    errors="coerce"
)

orders_df["order_delivered_customer_date"] = pd.to_datetime(
    orders_df["order_delivered_customer_date"],
    errors="coerce"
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


# ==========================================================
# Merge Order and Payment Data
# ==========================================================

revenue_df = payments_df.merge(
    orders_df[
        [
            "order_id",
            "order_purchase_timestamp",
            "purchase_month"
        ]
    ],
    on="order_id",
    how="left"
)


# ==========================================================
# Calculate Executive KPIs
# ==========================================================

total_customers = customers_df["customer_unique_id"].nunique()

total_orders = orders_df["order_id"].nunique()

total_revenue = payments_df["payment_value"].sum()

average_review = reviews_df["review_score"].mean()

average_delivery_days = (
    orders_df["delivery_days"]
    .dropna()
    .mean()
)

top_payment_type = (
    payments_df["payment_type"]
    .value_counts()
    .idxmax()
)


# ==========================================================
# Prepare Monthly Order Trend
# ==========================================================

monthly_orders = (
    orders_df
    .dropna(subset=["order_purchase_timestamp"])
    .groupby("purchase_month")
    .agg(
        total_orders=("order_id", "nunique")
    )
    .reset_index()
)

monthly_orders["purchase_month"] = pd.to_datetime(
    monthly_orders["purchase_month"]
)

# Remove incomplete months with very low order activity.

monthly_orders = monthly_orders[
    monthly_orders["total_orders"] >= 100
].copy()


# ==========================================================
# Prepare Monthly Revenue Trend
# ==========================================================

monthly_revenue = (
    revenue_df
    .dropna(subset=["purchase_month"])
    .groupby("purchase_month")
    .agg(
        total_revenue=("payment_value", "sum")
    )
    .reset_index()
)

monthly_revenue["purchase_month"] = pd.to_datetime(
    monthly_revenue["purchase_month"]
)

# Remove incomplete months with very low revenue activity.

monthly_revenue = monthly_revenue[
    monthly_revenue["total_revenue"] >= 10000
].copy()


# ==========================================================
# Prepare Payment Distribution
# ==========================================================

payment_distribution = (
    payments_df
    .groupby("payment_type")
    .agg(
        transaction_count=("order_id", "count"),
        payment_value=("payment_value", "sum")
    )
    .reset_index()
    .sort_values(
        by="transaction_count",
        ascending=False
    )
)

payment_distribution["payment_type"] = (
    payment_distribution["payment_type"]
    .str.replace("_", " ", regex=False)
    .str.title()
)


# ==========================================================
# Prepare Review Distribution
# ==========================================================

review_distribution = (
    reviews_df
    .groupby("review_score")
    .agg(
        review_count=("review_id", "count")
    )
    .reset_index()
    .sort_values("review_score")
)


# ==========================================================
# Dashboard Header
# ==========================================================

st.title("🛒 E-commerce Customer Intelligence Platform")

st.subheader("Executive Dashboard")

st.markdown(
    """
    This dashboard provides a high-level overview of customer activity,
    orders, revenue, payment behavior, customer reviews, and delivery
    performance within the Brazilian Olist e-commerce marketplace.
    """
)

st.divider()


# ==========================================================
# Executive KPI Cards
# ==========================================================

st.header("📌 Executive KPIs")

row1_col1, row1_col2, row1_col3 = st.columns(3)

with row1_col1:

    st.metric(
        label="👥 Total Customers",
        value=f"{total_customers:,}"
    )

with row1_col2:

    st.metric(
        label="📦 Total Orders",
        value=f"{total_orders:,}"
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
        value=top_payment_type.replace("_", " ").title()
    )

st.divider()


# ==========================================================
# Business Performance Trends
# ==========================================================

st.header("📈 Business Performance Trends")

chart1, chart2 = st.columns(2)


# ==========================================================
# Monthly Orders Chart
# ==========================================================

with chart1:

    st.subheader("Monthly Orders")

    monthly_orders_figure = px.line(
        monthly_orders,
        x="purchase_month",
        y="total_orders",
        markers=True,
        labels={
            "purchase_month": "Purchase Month",
            "total_orders": "Total Orders"
        }
    )

    monthly_orders_figure.update_layout(
        xaxis_title="Purchase Month",
        yaxis_title="Total Orders",
        hovermode="x unified"
    )

    st.plotly_chart(
        monthly_orders_figure,
        width="stretch"
    )

    st.caption(
        """
        Order volume increased considerably throughout 2017 and remained
        strong during most of 2018, reflecting growing marketplace activity.
        """
    )


# ==========================================================
# Monthly Revenue Chart
# ==========================================================

with chart2:

    st.subheader("Monthly Revenue Trend")

    monthly_revenue_figure = px.line(
        monthly_revenue,
        x="purchase_month",
        y="total_revenue",
        markers=True,
        labels={
            "purchase_month": "Purchase Month",
            "total_revenue": "Revenue"
        }
    )

    monthly_revenue_figure.update_layout(
        xaxis_title="Purchase Month",
        yaxis_title="Revenue (R$)",
        hovermode="x unified"
    )

    st.plotly_chart(
        monthly_revenue_figure,
        width="stretch"
    )

    st.caption(
        """
        Monthly revenue follows a pattern similar to order volume,
        indicating that marketplace growth was largely driven by
        increased transaction activity.
        """
    )

st.divider()


# ==========================================================
# Customer and Transaction Overview
# ==========================================================

st.header("📊 Customer and Transaction Overview")

chart3, chart4 = st.columns(2)


# ==========================================================
# Payment Method Distribution Chart
# ==========================================================

with chart3:

    st.subheader("Payment Method Distribution")

    payment_figure = px.bar(
        payment_distribution,
        x="payment_type",
        y="transaction_count",
        text_auto=True,
        labels={
            "payment_type": "Payment Method",
            "transaction_count": "Transaction Count"
        }
    )

    payment_figure.update_layout(
        xaxis_title="Payment Method",
        yaxis_title="Transaction Count",
        showlegend=False
    )

    st.plotly_chart(
        payment_figure,
        width="stretch"
    )

    st.caption(
        """
        Credit cards dominate transaction activity, while boleto is the
        second-most commonly used payment method.
        """
    )


# ==========================================================
# Review Score Distribution Chart
# ==========================================================

with chart4:

    st.subheader("Review Score Distribution")

    review_figure = px.bar(
        review_distribution,
        x="review_score",
        y="review_count",
        text_auto=True,
        labels={
            "review_score": "Review Score",
            "review_count": "Review Count"
        }
    )

    review_figure.update_layout(
        xaxis_title="Review Score",
        yaxis_title="Review Count",
        showlegend=False
    )

    st.plotly_chart(
        review_figure,
        width="stretch"
    )

    st.caption(
        """
        Five-star reviews represent the largest share of customer feedback,
        indicating generally positive customer satisfaction.
        """
    )

st.divider()


# ==========================================================
# Executive Business Insights
# ==========================================================

st.header("💡 Executive Insights")

insight1, insight2, insight3 = st.columns(3)

with insight1:

    st.info(
        f"""
        **Customer and Order Activity**

        The marketplace contains **{total_customers:,} unique customers**
        and **{total_orders:,} orders**.
        """
    )

with insight2:

    st.info(
        f"""
        **Payment Preference**

        **{top_payment_type.replace("_", " ").title()}** is the most
        commonly used payment method.
        """
    )

with insight3:

    st.info(
        f"""
        **Customer Experience**

        The average customer review is **{average_review:.2f} out of 5**,
        while the average delivery duration is approximately
        **{average_delivery_days:.1f} days**.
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