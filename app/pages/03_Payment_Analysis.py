
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError

from database import get_database_engine
from auth import require_login, logout_button

# ==========================================================
# Streamlit Page Configuration
# ==========================================================

st.set_page_config(
    page_title="Payment Analysis",
    page_icon="",
    layout="wide",
)
require_login()
logout_button()

# ==========================================================
# Page Heading
# ==========================================================

st.title(" Payment Analysis")

st.write(
    """
    Analyze total payment value, customer payment preferences,
    installment usage, transaction values, and monthly payment trends.
    """
)


# ==========================================================
# Get Database Engine
# ==========================================================

try:
    engine = get_database_engine()

except Exception as error:
    st.error("Unable to connect to the MySQL database.")
    st.exception(error)
    st.stop()


# ==========================================================
# SQL Query Function
# ==========================================================

@st.cache_data(ttl=600)
def load_query(query: str) -> pd.DataFrame:
    """
    Execute a SQL query and return the result as a DataFrame.

    Query results are cached for 10 minutes to prevent repeated
    database calls whenever Streamlit reruns the page.
    """

    try:
        return pd.read_sql(query, con=engine)

    except SQLAlchemyError as error:
        st.error("A database error occurred while loading payment data.")
        st.exception(error)
        return pd.DataFrame()

    except Exception as error:
        st.error("An unexpected error occurred while loading payment data.")
        st.exception(error)
        return pd.DataFrame()


# ==========================================================
# Query 1: Payment KPI Cards
# ==========================================================

payment_kpi_query = """
SELECT
    ROUND(SUM(payment_value), 2) AS total_payment_value,

    ROUND(AVG(payment_value), 2) AS average_payment_value,

    COUNT(DISTINCT order_id) AS total_paid_orders,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN payment_type = 'credit_card' THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS credit_card_usage_percentage

FROM payments;
"""


# ==========================================================
# Query 2: Payment Method Distribution
# ==========================================================

payment_method_query = """
SELECT
    CASE
        WHEN payment_type = 'credit_card' THEN 'Credit Card'
        WHEN payment_type = 'boleto' THEN 'Boleto'
        WHEN payment_type = 'voucher' THEN 'Voucher'
        WHEN payment_type = 'debit_card' THEN 'Debit Card'
        WHEN payment_type = 'not_defined' THEN 'Not Defined'
        ELSE payment_type
    END AS payment_method,

    COUNT(*) AS transaction_count,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM payments
            ),
            0
        ),
        2
    ) AS transaction_percentage

FROM payments

GROUP BY payment_type

ORDER BY transaction_count DESC;
"""


# ==========================================================
# Query 3: Payment Value by Payment Method
# ==========================================================

payment_value_by_method_query = """
SELECT
    CASE
        WHEN payment_type = 'credit_card' THEN 'Credit Card'
        WHEN payment_type = 'boleto' THEN 'Boleto'
        WHEN payment_type = 'voucher' THEN 'Voucher'
        WHEN payment_type = 'debit_card' THEN 'Debit Card'
        WHEN payment_type = 'not_defined' THEN 'Not Defined'
        ELSE payment_type
    END AS payment_method,

    ROUND(SUM(payment_value), 2) AS total_payment_value,

    ROUND(AVG(payment_value), 2) AS average_payment_value,

    COUNT(DISTINCT order_id) AS total_orders

FROM payments

GROUP BY payment_type

ORDER BY total_payment_value DESC;
"""


# ==========================================================
# Query 4: Monthly Payment Trend
# ==========================================================

monthly_payment_query = """
SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    ) AS payment_month,

    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%b %%Y'
    ) AS payment_month_label,

    ROUND(
        SUM(p.payment_value),
        2
    ) AS total_payment_value,

    ROUND(
        AVG(p.payment_value),
        2
    ) AS average_payment_value,

    COUNT(DISTINCT p.order_id) AS total_paid_orders

FROM payments AS p

INNER JOIN orders AS o
    ON p.order_id = o.order_id

WHERE o.order_purchase_timestamp IS NOT NULL

GROUP BY
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    ),

    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%b %%Y'
    )

ORDER BY payment_month;
"""


# ==========================================================
# Query 5: Installment Distribution
# ==========================================================

installment_distribution_query = """
SELECT
    payment_installments,

    COUNT(*) AS transaction_count,

    ROUND(
        SUM(payment_value),
        2
    ) AS total_payment_value

FROM payments

WHERE payment_installments BETWEEN 1 AND 24

GROUP BY payment_installments

ORDER BY payment_installments;
"""


# ==========================================================
# Query 6: Average Payment by Installment
# ==========================================================

average_payment_installment_query = """
SELECT
    payment_installments,

    COUNT(*) AS transaction_count,

    ROUND(
        AVG(payment_value),
        2
    ) AS average_payment_value

FROM payments

WHERE payment_installments BETWEEN 1 AND 24

GROUP BY payment_installments

ORDER BY payment_installments;
"""


# ==========================================================
# Query 7: Payment Method Summary
# ==========================================================

payment_summary_query = """
SELECT
    CASE
        WHEN payment_type = 'credit_card' THEN 'Credit Card'
        WHEN payment_type = 'boleto' THEN 'Boleto'
        WHEN payment_type = 'voucher' THEN 'Voucher'
        WHEN payment_type = 'debit_card' THEN 'Debit Card'
        WHEN payment_type = 'not_defined' THEN 'Not Defined'
        ELSE payment_type
    END AS payment_method,

    COUNT(*) AS transaction_count,

    COUNT(DISTINCT order_id) AS total_orders,

    ROUND(SUM(payment_value), 2) AS total_payment_value,

    ROUND(AVG(payment_value), 2) AS average_payment_value,

    ROUND(MIN(payment_value), 2) AS minimum_payment_value,

    ROUND(MAX(payment_value), 2) AS maximum_payment_value

FROM payments

GROUP BY payment_type

ORDER BY total_payment_value DESC;
"""


# ==========================================================
# Load Data from MySQL
# ==========================================================

with st.spinner("Loading payment analysis data..."):

    payment_kpi_df = load_query(payment_kpi_query)

    payment_method_df = load_query(payment_method_query)

    payment_value_by_method_df = load_query(
        payment_value_by_method_query
    )

    monthly_payment_df = load_query(monthly_payment_query)

    installment_distribution_df = load_query(
        installment_distribution_query
    )

    average_payment_installment_df = load_query(
        average_payment_installment_query
    )

    payment_summary_df = load_query(payment_summary_query)


# ==========================================================
# Validate KPI Data
# ==========================================================

if payment_kpi_df.empty:
    st.warning(
        "No payment information was returned from the database."
    )
    st.stop()


# ==========================================================
# Extract KPI Values
# ==========================================================

payment_kpis = payment_kpi_df.iloc[0]

total_payment_value = (
    payment_kpis["total_payment_value"]
    if pd.notna(payment_kpis["total_payment_value"])
    else 0
)

average_payment_value = (
    payment_kpis["average_payment_value"]
    if pd.notna(payment_kpis["average_payment_value"])
    else 0
)

total_paid_orders = (
    payment_kpis["total_paid_orders"]
    if pd.notna(payment_kpis["total_paid_orders"])
    else 0
)

credit_card_usage = (
    payment_kpis["credit_card_usage_percentage"]
    if pd.notna(
        payment_kpis["credit_card_usage_percentage"]
    )
    else 0
)


# ==========================================================
# KPI Cards
# ==========================================================

kpi_column_1, kpi_column_2, kpi_column_3, kpi_column_4 = st.columns(4)

with kpi_column_1:
    st.metric(
        label="Total Payment Value",
        value=f"R$ {total_payment_value:,.2f}",
    )

with kpi_column_2:
    st.metric(
        label="Average Payment Value",
        value=f"R$ {average_payment_value:,.2f}",
    )

with kpi_column_3:
    st.metric(
        label="Total Paid Orders",
        value=f"{int(total_paid_orders):,}",
    )

with kpi_column_4:
    st.metric(
        label="Credit Card Usage",
        value=f"{credit_card_usage:.2f}%",
    )


st.divider()


# ==========================================================
# First Chart Row
# ==========================================================

chart_column_1, chart_column_2 = st.columns(2)


# ----------------------------------------------------------
# Payment Method Distribution
# ----------------------------------------------------------

with chart_column_1:
    st.subheader("Payment Method Distribution")

    if not payment_method_df.empty:

        payment_method_figure = px.bar(
            payment_method_df,
            x="payment_method",
            y="transaction_count",
            text="transaction_count",
            labels={
                "payment_method": "Payment Method",
                "transaction_count": "Number of Transactions",
            },
        )

        payment_method_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        payment_method_figure.update_layout(
            xaxis_title="Payment Method",
            yaxis_title="Number of Transactions",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            payment_method_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No payment method distribution data is available."
        )


# ----------------------------------------------------------
# Payment Value by Payment Method
# ----------------------------------------------------------

with chart_column_2:
    st.subheader("Payment Value by Method")

    if not payment_value_by_method_df.empty:

        payment_value_figure = px.bar(
            payment_value_by_method_df,
            x="payment_method",
            y="total_payment_value",
            text="total_payment_value",
            labels={
                "payment_method": "Payment Method",
                "total_payment_value": "Total Payment Value (R$)",
            },
        )

        payment_value_figure.update_traces(
            texttemplate="R$ %{text:,.0f}",
            textposition="outside",
        )

        payment_value_figure.update_layout(
            xaxis_title="Payment Method",
            yaxis_title="Total Payment Value (R$)",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            payment_value_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No payment value information is available."
        )


# ==========================================================
# Second Chart Row
# ==========================================================

chart_column_3, chart_column_4 = st.columns(2)


# ----------------------------------------------------------
# Monthly Payment Trend
# ----------------------------------------------------------

with chart_column_3:
    st.subheader("Monthly Payment Trend")

    if not monthly_payment_df.empty:

        monthly_payment_df["payment_month"] = pd.to_datetime(
            monthly_payment_df["payment_month"],
            format="%Y-%m",
            errors="coerce",
        )

        monthly_payment_df = monthly_payment_df.dropna(
            subset=["payment_month"]
        )

        monthly_payment_df = monthly_payment_df.sort_values(
            by="payment_month"
        )

        monthly_payment_figure = px.line(
            monthly_payment_df,
            x="payment_month",
            y="total_payment_value",
            markers=True,
            labels={
                "payment_month": "Payment Month",
                "total_payment_value": "Total Payment Value (R$)",
            },
        )

        monthly_payment_figure.update_traces(
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Payment Value: R$ %{y:,.2f}"
                "<extra></extra>"
            )
        )

        monthly_payment_figure.update_layout(
            xaxis_title="Payment Month",
            yaxis_title="Total Payment Value (R$)",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            monthly_payment_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No monthly payment information is available."
        )


# ----------------------------------------------------------
# Installment Distribution
# ----------------------------------------------------------

with chart_column_4:
    st.subheader("Installment Usage Distribution")

    if not installment_distribution_df.empty:

        installment_distribution_figure = px.bar(
            installment_distribution_df,
            x="payment_installments",
            y="transaction_count",
            labels={
                "payment_installments": "Number of Installments",
                "transaction_count": "Number of Transactions",
            },
        )

        installment_distribution_figure.update_layout(
            xaxis_title="Number of Installments",
            yaxis_title="Number of Transactions",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        installment_distribution_figure.update_xaxes(
            dtick=1
        )

        st.plotly_chart(
            installment_distribution_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No installment distribution information is available."
        )


# ==========================================================
# Average Payment by Installment
# ==========================================================

st.subheader("Average Payment Value by Installment")

if not average_payment_installment_df.empty:

    average_installment_figure = px.line(
        average_payment_installment_df,
        x="payment_installments",
        y="average_payment_value",
        markers=True,
        labels={
            "payment_installments": "Number of Installments",
            "average_payment_value": "Average Payment Value (R$)",
        },
    )

    average_installment_figure.update_traces(
        hovertemplate=(
            "<b>%{x} installment(s)</b><br>"
            "Average Payment: R$ %{y:,.2f}"
            "<extra></extra>"
        )
    )

    average_installment_figure.update_layout(
        xaxis_title="Number of Installments",
        yaxis_title="Average Payment Value (R$)",
        showlegend=False,
        margin=dict(
            l=20,
            r=20,
            t=20,
            b=20,
        ),
    )

    average_installment_figure.update_xaxes(
        dtick=1
    )

    st.plotly_chart(
        average_installment_figure,
        use_container_width=True,
    )

else:
    st.info(
        "No average installment payment information is available."
    )


st.divider()


# ==========================================================
# Payment Method Summary Table
# ==========================================================

st.subheader("Payment Method Summary")

if not payment_summary_df.empty:

    formatted_payment_summary_df = payment_summary_df.copy()

    currency_columns = [
        "total_payment_value",
        "average_payment_value",
        "minimum_payment_value",
        "maximum_payment_value",
    ]

    for column_name in currency_columns:
        formatted_payment_summary_df[column_name] = (
            formatted_payment_summary_df[column_name]
            .fillna(0)
            .map(lambda value: f"R$ {value:,.2f}")
        )

    formatted_payment_summary_df["transaction_count"] = (
        formatted_payment_summary_df["transaction_count"]
        .fillna(0)
        .astype(int)
    )

    formatted_payment_summary_df["total_orders"] = (
        formatted_payment_summary_df["total_orders"]
        .fillna(0)
        .astype(int)
    )

    formatted_payment_summary_df = (
        formatted_payment_summary_df.rename(
            columns={
                "payment_method": "Payment Method",
                "transaction_count": "Transactions",
                "total_orders": "Orders",
                "total_payment_value": "Total Payment Value",
                "average_payment_value": "Average Payment Value",
                "minimum_payment_value": "Minimum Payment",
                "maximum_payment_value": "Maximum Payment",
            }
        )
    )

    st.dataframe(
        formatted_payment_summary_df,
        use_container_width=True,
        hide_index=True,
    )

else:
    st.info(
        "No payment summary information is available."
    )


st.divider()


# ==========================================================
# Automatically Generated Key Insights
# ==========================================================

st.subheader("Key Payment Insights")

insights = []


# ----------------------------------------------------------
# Most Frequently Used Payment Method
# ----------------------------------------------------------

if not payment_method_df.empty:

    most_used_payment_method = payment_method_df.iloc[0]

    most_used_method_name = most_used_payment_method[
        "payment_method"
    ]

    most_used_method_count = int(
        most_used_payment_method["transaction_count"]
    )

    most_used_method_percentage = float(
        most_used_payment_method["transaction_percentage"]
    )

    insights.append(
        f"**{most_used_method_name}** is the most frequently used "
        f"payment method, accounting for "
        f"**{most_used_method_count:,} transactions** "
        f"or approximately "
        f"**{most_used_method_percentage:.2f}%** of all payment records."
    )


# ----------------------------------------------------------
# Payment Method Generating the Most Value
# ----------------------------------------------------------

if not payment_value_by_method_df.empty:

    highest_value_method = payment_value_by_method_df.iloc[0]

    highest_value_method_name = highest_value_method[
        "payment_method"
    ]

    highest_method_value = float(
        highest_value_method["total_payment_value"]
    )

    insights.append(
        f"**{highest_value_method_name}** generated the highest "
        f"total payment value at approximately "
        f"**R$ {highest_method_value:,.2f}**."
    )


# ----------------------------------------------------------
# Most Common Installment Option
# ----------------------------------------------------------

if not installment_distribution_df.empty:

    most_common_installment_row = (
        installment_distribution_df
        .sort_values(
            by="transaction_count",
            ascending=False,
        )
        .iloc[0]
    )

    most_common_installment = int(
        most_common_installment_row[
            "payment_installments"
        ]
    )

    most_common_installment_count = int(
        most_common_installment_row[
            "transaction_count"
        ]
    )

    insights.append(
        f"The most commonly selected payment plan was "
        f"**{most_common_installment} installment(s)**, used in "
        f"**{most_common_installment_count:,} transactions**."
    )


# ----------------------------------------------------------
# Highest Monthly Payment Value
# ----------------------------------------------------------

if not monthly_payment_df.empty:

    highest_payment_month_row = (
        monthly_payment_df
        .sort_values(
            by="total_payment_value",
            ascending=False,
        )
        .iloc[0]
    )

    highest_payment_month = highest_payment_month_row[
        "payment_month"
    ]

    highest_month_payment_value = float(
        highest_payment_month_row[
            "total_payment_value"
        ]
    )

    formatted_highest_payment_month = (
        highest_payment_month.strftime("%B %Y")
    )

    insights.append(
        f"The highest monthly payment value was recorded in "
        f"**{formatted_highest_payment_month}**, reaching approximately "
        f"**R$ {highest_month_payment_value:,.2f}**."
    )


# ----------------------------------------------------------
# Display Key Insights
# ----------------------------------------------------------

if insights:

    for insight in insights:
        st.markdown(f"- {insight}")

else:
    st.info(
        "Payment insights could not be generated because the "
        "required information is unavailable."
    )