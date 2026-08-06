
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
    page_title="Seller Analysis",
    page_icon="",
    layout="wide",
)
require_login()
logout_button()

# ==========================================================
# Page Heading
# ==========================================================

st.title("Seller Analysis")

st.write(
    """
    Analyze seller participation, sales performance, revenue,
    geographic distribution, customer ratings, and monthly trends.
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
    Execute a SQL query and return the results as a DataFrame.

    Results are cached for 10 minutes to reduce repeated database
    calls whenever Streamlit reruns the page.
    """

    try:
        return pd.read_sql(query, con=engine)

    except SQLAlchemyError as error:
        st.error("A database error occurred while loading seller data.")
        st.exception(error)
        return pd.DataFrame()

    except Exception as error:
        st.error("An unexpected error occurred while loading seller data.")
        st.exception(error)
        return pd.DataFrame()


# ==========================================================
# Query 1: Seller KPI Cards
# ==========================================================

seller_kpi_query = """
SELECT
    (
        SELECT COUNT(DISTINCT seller_id)
        FROM sellers
    ) AS total_sellers,

    (
        SELECT COUNT(DISTINCT seller_id)
        FROM order_items
    ) AS active_sellers,

    (
        SELECT ROUND(SUM(price), 2)
        FROM order_items
    ) AS total_seller_revenue,

    (
        SELECT ROUND(AVG(seller_revenue), 2)
        FROM
        (
            SELECT
                seller_id,
                SUM(price) AS seller_revenue
            FROM order_items
            GROUP BY seller_id
        ) AS seller_revenue_summary
    ) AS average_revenue_per_seller;
"""


# ==========================================================
# Query 2: Top Sellers by Revenue
# ==========================================================

top_sellers_revenue_query = """
SELECT
    oi.seller_id,

    s.seller_city,

    s.seller_state,

    COUNT(
        DISTINCT oi.order_id
    ) AS total_orders,

    COUNT(*) AS total_items_sold,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_revenue,

    ROUND(
        AVG(oi.price),
        2
    ) AS average_item_price

FROM order_items AS oi

INNER JOIN sellers AS s
    ON oi.seller_id = s.seller_id

GROUP BY
    oi.seller_id,
    s.seller_city,
    s.seller_state

ORDER BY total_revenue DESC

LIMIT 10;
"""


# ==========================================================
# Query 3: Top Sellers by Items Sold
# ==========================================================

top_sellers_items_query = """
SELECT
    oi.seller_id,

    s.seller_city,

    s.seller_state,

    COUNT(*) AS total_items_sold,

    COUNT(
        DISTINCT oi.order_id
    ) AS total_orders,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_revenue

FROM order_items AS oi

INNER JOIN sellers AS s
    ON oi.seller_id = s.seller_id

GROUP BY
    oi.seller_id,
    s.seller_city,
    s.seller_state

ORDER BY total_items_sold DESC

LIMIT 10;
"""


# ==========================================================
# Query 4: Seller Distribution by State
# ==========================================================

seller_state_distribution_query = """
SELECT
    seller_state,

    COUNT(
        DISTINCT seller_id
    ) AS total_sellers

FROM sellers

WHERE seller_state IS NOT NULL

GROUP BY seller_state

ORDER BY total_sellers DESC;
"""


# ==========================================================
# Query 5: Seller Revenue by State
# ==========================================================

seller_state_revenue_query = """
SELECT
    s.seller_state,

    COUNT(
        DISTINCT s.seller_id
    ) AS active_sellers,

    COUNT(
        DISTINCT oi.order_id
    ) AS total_orders,

    COUNT(*) AS total_items_sold,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_revenue,

    ROUND(
        AVG(oi.price),
        2
    ) AS average_item_price

FROM order_items AS oi

INNER JOIN sellers AS s
    ON oi.seller_id = s.seller_id

WHERE s.seller_state IS NOT NULL

GROUP BY s.seller_state

ORDER BY total_revenue DESC;
"""


# ==========================================================
# Query 6: Monthly Seller Revenue Trend
# ==========================================================

monthly_seller_revenue_query = """
SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    ) AS order_month,

    COUNT(
        DISTINCT oi.seller_id
    ) AS active_sellers,

    COUNT(
        DISTINCT oi.order_id
    ) AS total_orders,

    COUNT(*) AS total_items_sold,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_revenue

FROM order_items AS oi

INNER JOIN orders AS o
    ON oi.order_id = o.order_id

WHERE o.order_purchase_timestamp IS NOT NULL

GROUP BY
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    )

ORDER BY order_month;
"""


# ==========================================================
# Query 7: Top Sellers by Average Review Score
# ==========================================================
#
# The inner query first creates one seller-order combination.
# This helps prevent duplicated seller-order rows when reviewing
# seller performance.
# ==========================================================

seller_review_query = """
SELECT
    seller_orders.seller_id,

    s.seller_city,

    s.seller_state,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    COUNT(
        DISTINCT seller_orders.order_id
    ) AS reviewed_orders

FROM
(
    SELECT DISTINCT
        seller_id,
        order_id
    FROM order_items
) AS seller_orders

INNER JOIN sellers AS s
    ON seller_orders.seller_id = s.seller_id

INNER JOIN reviews AS r
    ON seller_orders.order_id = r.order_id

GROUP BY
    seller_orders.seller_id,
    s.seller_city,
    s.seller_state

HAVING COUNT(DISTINCT r.review_id) >= 20

ORDER BY
    average_review_score DESC,
    total_reviews DESC

LIMIT 10;
"""


# ==========================================================
# Query 8: Seller Performance Summary
# ==========================================================

seller_summary_query = """
SELECT
    oi.seller_id,

    s.seller_city,

    s.seller_state,

    COUNT(
        DISTINCT oi.order_id
    ) AS total_orders,

    COUNT(*) AS total_items_sold,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_revenue,

    ROUND(
        AVG(oi.price),
        2
    ) AS average_item_price,

    ROUND(
        SUM(oi.freight_value),
        2
    ) AS total_freight_value

FROM order_items AS oi

INNER JOIN sellers AS s
    ON oi.seller_id = s.seller_id

GROUP BY
    oi.seller_id,
    s.seller_city,
    s.seller_state

ORDER BY total_revenue DESC;
"""


# ==========================================================
# Query 9: Seller Order Volume Distribution
# ==========================================================

seller_order_volume_query = """
SELECT
    CASE
        WHEN seller_orders.total_orders BETWEEN 1 AND 10
            THEN '1–10 Orders'

        WHEN seller_orders.total_orders BETWEEN 11 AND 50
            THEN '11–50 Orders'

        WHEN seller_orders.total_orders BETWEEN 51 AND 100
            THEN '51–100 Orders'

        WHEN seller_orders.total_orders BETWEEN 101 AND 500
            THEN '101–500 Orders'

        ELSE 'More Than 500 Orders'
    END AS order_volume_category,

    COUNT(*) AS total_sellers

FROM
(
    SELECT
        seller_id,

        COUNT(
            DISTINCT order_id
        ) AS total_orders

    FROM order_items

    GROUP BY seller_id
) AS seller_orders

GROUP BY
    CASE
        WHEN seller_orders.total_orders BETWEEN 1 AND 10
            THEN '1–10 Orders'

        WHEN seller_orders.total_orders BETWEEN 11 AND 50
            THEN '11–50 Orders'

        WHEN seller_orders.total_orders BETWEEN 51 AND 100
            THEN '51–100 Orders'

        WHEN seller_orders.total_orders BETWEEN 101 AND 500
            THEN '101–500 Orders'

        ELSE 'More Than 500 Orders'
    END

ORDER BY
    CASE order_volume_category
        WHEN '1–10 Orders' THEN 1
        WHEN '11–50 Orders' THEN 2
        WHEN '51–100 Orders' THEN 3
        WHEN '101–500 Orders' THEN 4
        ELSE 5
    END;
"""


# ==========================================================
# Load Data from MySQL
# ==========================================================

with st.spinner("Loading seller analysis data..."):

    seller_kpi_df = load_query(seller_kpi_query)

    top_sellers_revenue_df = load_query(
        top_sellers_revenue_query
    )

    top_sellers_items_df = load_query(
        top_sellers_items_query
    )

    seller_state_distribution_df = load_query(
        seller_state_distribution_query
    )

    seller_state_revenue_df = load_query(
        seller_state_revenue_query
    )

    monthly_seller_revenue_df = load_query(
        monthly_seller_revenue_query
    )

    seller_review_df = load_query(
        seller_review_query
    )

    seller_summary_df = load_query(
        seller_summary_query
    )

    seller_order_volume_df = load_query(
        seller_order_volume_query
    )


# ==========================================================
# Validate KPI Data
# ==========================================================

if seller_kpi_df.empty:
    st.warning(
        "No seller information was returned from the database."
    )
    st.stop()


# ==========================================================
# Extract KPI Values
# ==========================================================

seller_kpis = seller_kpi_df.iloc[0]

total_sellers = (
    seller_kpis["total_sellers"]
    if pd.notna(seller_kpis["total_sellers"])
    else 0
)

active_sellers = (
    seller_kpis["active_sellers"]
    if pd.notna(seller_kpis["active_sellers"])
    else 0
)

total_seller_revenue = (
    seller_kpis["total_seller_revenue"]
    if pd.notna(seller_kpis["total_seller_revenue"])
    else 0
)

average_revenue_per_seller = (
    seller_kpis["average_revenue_per_seller"]
    if pd.notna(seller_kpis["average_revenue_per_seller"])
    else 0
)


# ==========================================================
# KPI Cards
# ==========================================================

kpi_column_1, kpi_column_2, kpi_column_3, kpi_column_4 = st.columns(4)

with kpi_column_1:
    st.metric(
        label="Total Sellers",
        value=f"{int(total_sellers):,}",
    )

with kpi_column_2:
    st.metric(
        label="Active Sellers",
        value=f"{int(active_sellers):,}",
    )

with kpi_column_3:
    st.metric(
        label="Total Seller Revenue",
        value=f"R$ {float(total_seller_revenue):,.2f}",
    )

with kpi_column_4:
    st.metric(
        label="Average Revenue per Seller",
        value=f"R$ {float(average_revenue_per_seller):,.2f}",
    )


st.divider()


# ==========================================================
# First Chart Row
# Top Sellers by Revenue and Items Sold
# ==========================================================

chart_column_1, chart_column_2 = st.columns(2)


# ----------------------------------------------------------
# Top Sellers by Revenue
# ----------------------------------------------------------

with chart_column_1:
    st.subheader("Top Sellers by Revenue")

    if not top_sellers_revenue_df.empty:

        revenue_chart_df = top_sellers_revenue_df.sort_values(
            by="total_revenue",
            ascending=True,
        )

        top_seller_revenue_figure = px.bar(
            revenue_chart_df,
            x="total_revenue",
            y="seller_id",
            orientation="h",
            text="total_revenue",
            labels={
                "seller_id": "Seller ID",
                "total_revenue": "Revenue (R$)",
            },
        )

        top_seller_revenue_figure.update_traces(
            texttemplate="R$ %{text:,.0f}",
            textposition="outside",
            hovertemplate=(
                "<b>Seller: %{y}</b><br>"
                "Revenue: R$ %{x:,.2f}"
                "<extra></extra>"
            ),
        )

        top_seller_revenue_figure.update_layout(
            xaxis_title="Total Revenue (R$)",
            yaxis_title="Seller ID",
            showlegend=False,
            margin=dict(
                l=20,
                r=50,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            top_seller_revenue_figure,
            use_container_width=True,
        )

    else:
        st.info("No seller revenue data is available.")


# ----------------------------------------------------------
# Top Sellers by Items Sold
# ----------------------------------------------------------

with chart_column_2:
    st.subheader("Top Sellers by Items Sold")

    if not top_sellers_items_df.empty:

        items_chart_df = top_sellers_items_df.sort_values(
            by="total_items_sold",
            ascending=True,
        )

        top_seller_items_figure = px.bar(
            items_chart_df,
            x="total_items_sold",
            y="seller_id",
            orientation="h",
            text="total_items_sold",
            labels={
                "seller_id": "Seller ID",
                "total_items_sold": "Items Sold",
            },
        )

        top_seller_items_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
            hovertemplate=(
                "<b>Seller: %{y}</b><br>"
                "Items sold: %{x:,}"
                "<extra></extra>"
            ),
        )

        top_seller_items_figure.update_layout(
            xaxis_title="Number of Items Sold",
            yaxis_title="Seller ID",
            showlegend=False,
            margin=dict(
                l=20,
                r=50,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            top_seller_items_figure,
            use_container_width=True,
        )

    else:
        st.info("No seller item-sales data is available.")


# ==========================================================
# Second Chart Row
# Seller Distribution and Revenue by State
# ==========================================================

chart_column_3, chart_column_4 = st.columns(2)


# ----------------------------------------------------------
# Seller Distribution by State
# ----------------------------------------------------------

with chart_column_3:
    st.subheader("Seller Distribution by State")

    if not seller_state_distribution_df.empty:

        state_distribution_chart_df = (
            seller_state_distribution_df
            .head(15)
            .sort_values(
                by="total_sellers",
                ascending=True,
            )
        )

        seller_state_distribution_figure = px.bar(
            state_distribution_chart_df,
            x="total_sellers",
            y="seller_state",
            orientation="h",
            text="total_sellers",
            labels={
                "seller_state": "Seller State",
                "total_sellers": "Number of Sellers",
            },
        )

        seller_state_distribution_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        seller_state_distribution_figure.update_layout(
            xaxis_title="Number of Sellers",
            yaxis_title="Seller State",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            seller_state_distribution_figure,
            use_container_width=True,
        )

    else:
        st.info("No seller-state information is available.")


# ----------------------------------------------------------
# Seller Revenue by State
# ----------------------------------------------------------

with chart_column_4:
    st.subheader("Seller Revenue by State")

    if not seller_state_revenue_df.empty:

        state_revenue_chart_df = (
            seller_state_revenue_df
            .head(15)
            .sort_values(
                by="total_revenue",
                ascending=True,
            )
        )

        seller_state_revenue_figure = px.bar(
            state_revenue_chart_df,
            x="total_revenue",
            y="seller_state",
            orientation="h",
            text="total_revenue",
            labels={
                "seller_state": "Seller State",
                "total_revenue": "Revenue (R$)",
            },
        )

        seller_state_revenue_figure.update_traces(
            texttemplate="R$ %{text:,.0f}",
            textposition="outside",
        )

        seller_state_revenue_figure.update_layout(
            xaxis_title="Total Revenue (R$)",
            yaxis_title="Seller State",
            showlegend=False,
            margin=dict(
                l=20,
                r=50,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            seller_state_revenue_figure,
            use_container_width=True,
        )

    else:
        st.info("No seller-state revenue information is available.")


# ==========================================================
# Third Chart Row
# Monthly Revenue Trend and Order Volume Distribution
# ==========================================================

chart_column_5, chart_column_6 = st.columns(2)


# ----------------------------------------------------------
# Monthly Seller Revenue Trend
# ----------------------------------------------------------

with chart_column_5:
    st.subheader("Monthly Seller Revenue Trend")

    if not monthly_seller_revenue_df.empty:

        monthly_seller_revenue_df["order_month"] = pd.to_datetime(
            monthly_seller_revenue_df["order_month"],
            format="%Y-%m",
            errors="coerce",
        )

        monthly_seller_revenue_df = (
            monthly_seller_revenue_df
            .dropna(subset=["order_month"])
            .sort_values(by="order_month")
        )

        monthly_revenue_figure = px.line(
            monthly_seller_revenue_df,
            x="order_month",
            y="total_revenue",
            markers=True,
            labels={
                "order_month": "Order Month",
                "total_revenue": "Seller Revenue (R$)",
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
            xaxis_title="Order Month",
            yaxis_title="Total Revenue (R$)",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            monthly_revenue_figure,
            use_container_width=True,
        )

    else:
        st.info("No monthly seller revenue data is available.")


# ----------------------------------------------------------
# Seller Order Volume Distribution
# ----------------------------------------------------------

with chart_column_6:
    st.subheader("Seller Order Volume Distribution")

    if not seller_order_volume_df.empty:

        seller_order_volume_figure = px.bar(
            seller_order_volume_df,
            x="order_volume_category",
            y="total_sellers",
            text="total_sellers",
            labels={
                "order_volume_category": "Seller Order Volume",
                "total_sellers": "Number of Sellers",
            },
        )

        seller_order_volume_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        seller_order_volume_figure.update_layout(
            xaxis_title="Order Volume Category",
            yaxis_title="Number of Sellers",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        seller_order_volume_figure.update_xaxes(
            categoryorder="array",
            categoryarray=[
                "1–10 Orders",
                "11–50 Orders",
                "51–100 Orders",
                "101–500 Orders",
                "More Than 500 Orders",
            ],
        )

        st.plotly_chart(
            seller_order_volume_figure,
            use_container_width=True,
        )

    else:
        st.info("No seller order-volume data is available.")


# ==========================================================
# Top Sellers by Customer Review Score
# ==========================================================

st.subheader("Top Sellers by Customer Review Score")

if not seller_review_df.empty:

    seller_review_chart_df = seller_review_df.sort_values(
        by="average_review_score",
        ascending=True,
    )

    seller_review_figure = px.bar(
        seller_review_chart_df,
        x="average_review_score",
        y="seller_id",
        orientation="h",
        text="average_review_score",
        labels={
            "seller_id": "Seller ID",
            "average_review_score": "Average Review Score",
        },
    )

    seller_review_figure.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside",
        hovertemplate=(
            "<b>Seller: %{y}</b><br>"
            "Average score: %{x:.2f}"
            "<extra></extra>"
        ),
    )

    seller_review_figure.update_layout(
        xaxis_title="Average Review Score",
        yaxis_title="Seller ID",
        showlegend=False,
        margin=dict(
            l=20,
            r=40,
            t=20,
            b=20,
        ),
    )

    seller_review_figure.update_xaxes(
        range=[0, 5]
    )

    st.plotly_chart(
        seller_review_figure,
        use_container_width=True,
    )

else:
    st.info("No seller review information is available.")


st.divider()


# ==========================================================
# Seller Performance Summary Table
# ==========================================================

st.subheader("Seller Performance Summary")

if not seller_summary_df.empty:

    formatted_seller_summary_df = seller_summary_df.copy()

    integer_columns = [
        "total_orders",
        "total_items_sold",
    ]

    for column_name in integer_columns:
        formatted_seller_summary_df[column_name] = (
            formatted_seller_summary_df[column_name]
            .fillna(0)
            .astype(int)
        )

    currency_columns = [
        "total_revenue",
        "average_item_price",
        "total_freight_value",
    ]

    for column_name in currency_columns:
        formatted_seller_summary_df[column_name] = (
            formatted_seller_summary_df[column_name]
            .fillna(0)
            .map(lambda value: f"R$ {value:,.2f}")
        )

    formatted_seller_summary_df = (
        formatted_seller_summary_df.rename(
            columns={
                "seller_id": "Seller ID",
                "seller_city": "Seller City",
                "seller_state": "Seller State",
                "total_orders": "Orders",
                "total_items_sold": "Items Sold",
                "total_revenue": "Revenue",
                "average_item_price": "Average Item Price",
                "total_freight_value": "Freight Value",
            }
        )
    )

    st.dataframe(
        formatted_seller_summary_df,
        use_container_width=True,
        hide_index=True,
        height=450,
    )

else:
    st.info("No seller summary information is available.")


st.divider()


# ==========================================================
# Automatically Generated Seller Insights
# ==========================================================

st.subheader("Key Seller Insights")

seller_insights = []


# ----------------------------------------------------------
# Highest-Revenue Seller
# ----------------------------------------------------------

if not top_sellers_revenue_df.empty:

    top_revenue_seller = top_sellers_revenue_df.iloc[0]

    top_revenue_seller_id = top_revenue_seller["seller_id"]

    top_revenue_seller_value = float(
        top_revenue_seller["total_revenue"]
    )

    top_revenue_seller_state = top_revenue_seller["seller_state"]

    seller_insights.append(
        f"Seller **{top_revenue_seller_id}** generated the highest "
        f"revenue at approximately "
        f"**R$ {top_revenue_seller_value:,.2f}** and is located in "
        f"**{top_revenue_seller_state}**."
    )


# ----------------------------------------------------------
# Highest-Volume Seller
# ----------------------------------------------------------

if not top_sellers_items_df.empty:

    top_volume_seller = top_sellers_items_df.iloc[0]

    top_volume_seller_id = top_volume_seller["seller_id"]

    top_volume_items = int(
        top_volume_seller["total_items_sold"]
    )

    seller_insights.append(
        f"Seller **{top_volume_seller_id}** sold the highest number "
        f"of products, with approximately "
        f"**{top_volume_items:,} items sold**."
    )


# ----------------------------------------------------------
# State with Most Sellers
# ----------------------------------------------------------

if not seller_state_distribution_df.empty:

    leading_seller_state = seller_state_distribution_df.iloc[0]

    leading_seller_state_name = leading_seller_state[
        "seller_state"
    ]

    leading_seller_state_count = int(
        leading_seller_state["total_sellers"]
    )

    seller_insights.append(
        f"**{leading_seller_state_name}** has the largest seller "
        f"presence, with **{leading_seller_state_count:,} sellers**."
    )


# ----------------------------------------------------------
# Highest-Revenue Seller State
# ----------------------------------------------------------

if not seller_state_revenue_df.empty:

    leading_revenue_state = seller_state_revenue_df.iloc[0]

    leading_revenue_state_name = leading_revenue_state[
        "seller_state"
    ]

    leading_state_revenue = float(
        leading_revenue_state["total_revenue"]
    )

    seller_insights.append(
        f"**{leading_revenue_state_name}** generated the highest "
        f"seller revenue at approximately "
        f"**R$ {leading_state_revenue:,.2f}**."
    )


# ----------------------------------------------------------
# Peak Seller Revenue Month
# ----------------------------------------------------------

if not monthly_seller_revenue_df.empty:

    peak_month_row = (
        monthly_seller_revenue_df
        .sort_values(
            by="total_revenue",
            ascending=False,
        )
        .iloc[0]
    )

    peak_month = peak_month_row["order_month"]

    peak_month_revenue = float(
        peak_month_row["total_revenue"]
    )

    formatted_peak_month = peak_month.strftime("%B %Y")

    seller_insights.append(
        f"The highest monthly seller revenue occurred in "
        f"**{formatted_peak_month}**, reaching approximately "
        f"**R$ {peak_month_revenue:,.2f}**."
    )


# ----------------------------------------------------------
# Highest-Rated Seller
# ----------------------------------------------------------

if not seller_review_df.empty:

    highest_rated_seller = seller_review_df.iloc[0]

    highest_rated_seller_id = highest_rated_seller[
        "seller_id"
    ]

    highest_seller_score = float(
        highest_rated_seller["average_review_score"]
    )

    highest_seller_reviews = int(
        highest_rated_seller["total_reviews"]
    )

    seller_insights.append(
        f"Seller **{highest_rated_seller_id}** received the highest "
        f"average review score of **{highest_seller_score:.2f} out of 5** "
        f"among sellers with at least 20 reviews, based on "
        f"**{highest_seller_reviews:,} reviews**."
    )


# ----------------------------------------------------------
# Display Seller Insights
# ----------------------------------------------------------

if seller_insights:

    for insight in seller_insights:
        st.markdown(f"- {insight}")

else:
    st.info(
        "Seller insights could not be generated because the "
        "required information is unavailable."
    )