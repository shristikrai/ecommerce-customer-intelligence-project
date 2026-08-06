# ==========================================================
# Product Analysis Dashboard
# ==========================================================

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
    page_title="Product Analysis",
    page_icon="",
    layout="wide",
)
require_login()
logout_button()

# ==========================================================
# Page Heading
# ==========================================================

st.title("Product Analysis")

st.write(
    """
    Analyze product availability, product categories, sales volume,
    revenue performance, product pricing, and customer review scores.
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

    Results are cached for 10 minutes to prevent repeated database
    calls whenever Streamlit reruns the page.
    """

    try:
        return pd.read_sql(query, con=engine)

    except SQLAlchemyError as error:
        st.error("A database error occurred while loading product data.")
        st.exception(error)
        return pd.DataFrame()

    except Exception as error:
        st.error("An unexpected error occurred while loading product data.")
        st.exception(error)
        return pd.DataFrame()


# ==========================================================
# Query 1: Product KPI Cards
# ==========================================================

product_kpi_query = """
SELECT
    (
        SELECT COUNT(DISTINCT product_id)
        FROM products
    ) AS total_products,

    (
        SELECT COUNT(
            DISTINCT COALESCE(
                ct.product_category_name_english,
                p.product_category_name
            )
        )
        FROM products AS p
        LEFT JOIN category_translation AS ct
            ON p.product_category_name =
               ct.product_category_name
        WHERE p.product_category_name IS NOT NULL
    ) AS total_categories,

    (
        SELECT ROUND(AVG(price), 2)
        FROM order_items
    ) AS average_product_price,

    (
        SELECT COUNT(*)
        FROM order_items
    ) AS total_items_sold;
"""


# ==========================================================
# Query 2: Top Categories by Items Sold
# ==========================================================

top_categories_sales_query = """
SELECT
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    ) AS product_category,

    COUNT(*) AS total_items_sold,

    COUNT(DISTINCT oi.order_id) AS total_orders

FROM order_items AS oi

INNER JOIN products AS p
    ON oi.product_id = p.product_id

LEFT JOIN category_translation AS ct
    ON p.product_category_name =
       ct.product_category_name

GROUP BY
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    )

ORDER BY total_items_sold DESC

LIMIT 10;
"""


# ==========================================================
# Query 3: Top Categories by Revenue
# ==========================================================

top_categories_revenue_query = """
SELECT
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    ) AS product_category,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_product_revenue,

    COUNT(*) AS total_items_sold,

    COUNT(DISTINCT oi.order_id) AS total_orders

FROM order_items AS oi

INNER JOIN products AS p
    ON oi.product_id = p.product_id

LEFT JOIN category_translation AS ct
    ON p.product_category_name =
       ct.product_category_name

GROUP BY
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    )

ORDER BY total_product_revenue DESC

LIMIT 10;
"""


# ==========================================================
# Query 4: Average Price by Product Category
# ==========================================================

average_price_category_query = """
SELECT
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    ) AS product_category,

    ROUND(
        AVG(oi.price),
        2
    ) AS average_product_price,

    ROUND(
        MIN(oi.price),
        2
    ) AS minimum_product_price,

    ROUND(
        MAX(oi.price),
        2
    ) AS maximum_product_price,

    COUNT(*) AS total_items_sold

FROM order_items AS oi

INNER JOIN products AS p
    ON oi.product_id = p.product_id

LEFT JOIN category_translation AS ct
    ON p.product_category_name =
       ct.product_category_name

GROUP BY
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    )

HAVING COUNT(*) >= 20

ORDER BY average_product_price DESC

LIMIT 10;
"""


# ==========================================================
# Query 5: Monthly Product Sales Trend
# ==========================================================

monthly_product_sales_query = """
SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    ) AS order_month,

    COUNT(*) AS total_items_sold,

    COUNT(
        DISTINCT oi.order_id
    ) AS total_orders,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_product_revenue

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
# Query 6: Product Category Review Scores
# ==========================================================

category_review_query = """
SELECT
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    ) AS product_category,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews

FROM order_items AS oi

INNER JOIN products AS p
    ON oi.product_id = p.product_id

INNER JOIN reviews AS r
    ON oi.order_id = r.order_id

LEFT JOIN category_translation AS ct
    ON p.product_category_name =
       ct.product_category_name

GROUP BY
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    )

HAVING COUNT(DISTINCT r.review_id) >= 50

ORDER BY average_review_score DESC

LIMIT 10;
"""


# ==========================================================
# Query 7: Product Category Summary Table
# ==========================================================

product_category_summary_query = """
SELECT
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    ) AS product_category,

    COUNT(
        DISTINCT p.product_id
    ) AS total_products,

    COUNT(*) AS total_items_sold,

    COUNT(
        DISTINCT oi.order_id
    ) AS total_orders,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_product_revenue,

    ROUND(
        AVG(oi.price),
        2
    ) AS average_product_price

FROM order_items AS oi

INNER JOIN products AS p
    ON oi.product_id = p.product_id

LEFT JOIN category_translation AS ct
    ON p.product_category_name =
       ct.product_category_name

GROUP BY
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    )

ORDER BY total_product_revenue DESC;
"""


# ==========================================================
# Query 8: Product Physical Characteristics
# ==========================================================

product_characteristics_query = """
SELECT
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    ) AS product_category,

    ROUND(
        AVG(p.product_weight_g),
        2
    ) AS average_weight_grams,

    ROUND(
        AVG(p.product_length_cm),
        2
    ) AS average_length_cm,

    ROUND(
        AVG(p.product_height_cm),
        2
    ) AS average_height_cm,

    ROUND(
        AVG(p.product_width_cm),
        2
    ) AS average_width_cm,

    COUNT(
        DISTINCT p.product_id
    ) AS total_products

FROM products AS p

LEFT JOIN category_translation AS ct
    ON p.product_category_name =
       ct.product_category_name

WHERE p.product_weight_g IS NOT NULL

GROUP BY
    COALESCE(
        ct.product_category_name_english,
        p.product_category_name,
        'Unknown'
    )

HAVING COUNT(DISTINCT p.product_id) >= 20

ORDER BY average_weight_grams DESC

LIMIT 10;
"""


# ==========================================================
# Load Data from MySQL
# ==========================================================

with st.spinner("Loading product analysis data..."):

    product_kpi_df = load_query(product_kpi_query)

    top_categories_sales_df = load_query(
        top_categories_sales_query
    )

    top_categories_revenue_df = load_query(
        top_categories_revenue_query
    )

    average_price_category_df = load_query(
        average_price_category_query
    )

    monthly_product_sales_df = load_query(
        monthly_product_sales_query
    )

    category_review_df = load_query(
        category_review_query
    )

    product_category_summary_df = load_query(
        product_category_summary_query
    )

    product_characteristics_df = load_query(
        product_characteristics_query
    )


# ==========================================================
# Validate KPI Data
# ==========================================================

if product_kpi_df.empty:
    st.warning(
        "No product information was returned from the database."
    )
    st.stop()


# ==========================================================
# Extract KPI Values
# ==========================================================

product_kpis = product_kpi_df.iloc[0]

total_products = (
    product_kpis["total_products"]
    if pd.notna(product_kpis["total_products"])
    else 0
)

total_categories = (
    product_kpis["total_categories"]
    if pd.notna(product_kpis["total_categories"])
    else 0
)

average_product_price = (
    product_kpis["average_product_price"]
    if pd.notna(product_kpis["average_product_price"])
    else 0
)

total_items_sold = (
    product_kpis["total_items_sold"]
    if pd.notna(product_kpis["total_items_sold"])
    else 0
)


# ==========================================================
# KPI Cards
# ==========================================================

kpi_column_1, kpi_column_2, kpi_column_3, kpi_column_4 = st.columns(4)

with kpi_column_1:
    st.metric(
        label="Total Products",
        value=f"{int(total_products):,}",
    )

with kpi_column_2:
    st.metric(
        label="Product Categories",
        value=f"{int(total_categories):,}",
    )

with kpi_column_3:
    st.metric(
        label="Average Product Price",
        value=f"R$ {float(average_product_price):,.2f}",
    )

with kpi_column_4:
    st.metric(
        label="Total Items Sold",
        value=f"{int(total_items_sold):,}",
    )


st.divider()


# ==========================================================
# First Chart Row
# Top Categories by Sales and Revenue
# ==========================================================

chart_column_1, chart_column_2 = st.columns(2)


# ----------------------------------------------------------
# Top Product Categories by Items Sold
# ----------------------------------------------------------

with chart_column_1:
    st.subheader("Top Categories by Items Sold")

    if not top_categories_sales_df.empty:

        sales_chart_df = top_categories_sales_df.sort_values(
            by="total_items_sold",
            ascending=True,
        )

        top_categories_sales_figure = px.bar(
            sales_chart_df,
            x="total_items_sold",
            y="product_category",
            orientation="h",
            text="total_items_sold",
            labels={
                "product_category": "Product Category",
                "total_items_sold": "Items Sold",
            },
        )

        top_categories_sales_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        top_categories_sales_figure.update_layout(
            xaxis_title="Number of Items Sold",
            yaxis_title="Product Category",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            top_categories_sales_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No product category sales data is available."
        )


# ----------------------------------------------------------
# Top Product Categories by Revenue
# ----------------------------------------------------------

with chart_column_2:
    st.subheader("Top Categories by Revenue")

    if not top_categories_revenue_df.empty:

        revenue_chart_df = top_categories_revenue_df.sort_values(
            by="total_product_revenue",
            ascending=True,
        )

        top_categories_revenue_figure = px.bar(
            revenue_chart_df,
            x="total_product_revenue",
            y="product_category",
            orientation="h",
            text="total_product_revenue",
            labels={
                "product_category": "Product Category",
                "total_product_revenue": "Product Revenue (R$)",
            },
        )

        top_categories_revenue_figure.update_traces(
            texttemplate="R$ %{text:,.0f}",
            textposition="outside",
        )

        top_categories_revenue_figure.update_layout(
            xaxis_title="Product Revenue (R$)",
            yaxis_title="Product Category",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            top_categories_revenue_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No product category revenue data is available."
        )


# ==========================================================
# Second Chart Row
# Monthly Sales Trend and Average Price
# ==========================================================

chart_column_3, chart_column_4 = st.columns(2)


# ----------------------------------------------------------
# Monthly Product Sales Trend
# ----------------------------------------------------------

with chart_column_3:
    st.subheader("Monthly Product Sales Trend")

    if not monthly_product_sales_df.empty:

        monthly_product_sales_df["order_month"] = pd.to_datetime(
            monthly_product_sales_df["order_month"],
            format="%Y-%m",
            errors="coerce",
        )

        monthly_product_sales_df = (
            monthly_product_sales_df
            .dropna(subset=["order_month"])
            .sort_values(by="order_month")
        )

        monthly_product_sales_figure = px.line(
            monthly_product_sales_df,
            x="order_month",
            y="total_items_sold",
            markers=True,
            labels={
                "order_month": "Order Month",
                "total_items_sold": "Items Sold",
            },
        )

        monthly_product_sales_figure.update_traces(
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Items Sold: %{y:,}"
                "<extra></extra>"
            )
        )

        monthly_product_sales_figure.update_layout(
            xaxis_title="Order Month",
            yaxis_title="Number of Items Sold",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            monthly_product_sales_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No monthly product sales information is available."
        )


# ----------------------------------------------------------
# Average Product Price by Category
# ----------------------------------------------------------

with chart_column_4:
    st.subheader("Highest Average Price Categories")

    if not average_price_category_df.empty:

        average_price_chart_df = (
            average_price_category_df
            .sort_values(
                by="average_product_price",
                ascending=True,
            )
        )

        average_price_category_figure = px.bar(
            average_price_chart_df,
            x="average_product_price",
            y="product_category",
            orientation="h",
            text="average_product_price",
            labels={
                "product_category": "Product Category",
                "average_product_price": "Average Price (R$)",
            },
        )

        average_price_category_figure.update_traces(
            texttemplate="R$ %{text:,.2f}",
            textposition="outside",
        )

        average_price_category_figure.update_layout(
            xaxis_title="Average Product Price (R$)",
            yaxis_title="Product Category",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            average_price_category_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No average product price data is available."
        )


# ==========================================================
# Third Chart Row
# Category Review Scores and Product Characteristics
# ==========================================================

chart_column_5, chart_column_6 = st.columns(2)


# ----------------------------------------------------------
# Product Category Review Scores
# ----------------------------------------------------------

with chart_column_5:
    st.subheader("Top Categories by Review Score")

    if not category_review_df.empty:

        review_chart_df = category_review_df.sort_values(
            by="average_review_score",
            ascending=True,
        )

        category_review_figure = px.bar(
            review_chart_df,
            x="average_review_score",
            y="product_category",
            orientation="h",
            text="average_review_score",
            labels={
                "product_category": "Product Category",
                "average_review_score": "Average Review Score",
            },
        )

        category_review_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        category_review_figure.update_layout(
            xaxis_title="Average Review Score",
            yaxis_title="Product Category",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        category_review_figure.update_xaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            category_review_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No product category review information is available."
        )


# ----------------------------------------------------------
# Heaviest Product Categories
# ----------------------------------------------------------

with chart_column_6:
    st.subheader("Heaviest Product Categories")

    if not product_characteristics_df.empty:

        weight_chart_df = product_characteristics_df.sort_values(
            by="average_weight_grams",
            ascending=True,
        )

        product_weight_figure = px.bar(
            weight_chart_df,
            x="average_weight_grams",
            y="product_category",
            orientation="h",
            text="average_weight_grams",
            labels={
                "product_category": "Product Category",
                "average_weight_grams": "Average Weight (g)",
            },
        )

        product_weight_figure.update_traces(
            texttemplate="%{text:,.0f} g",
            textposition="outside",
        )

        product_weight_figure.update_layout(
            xaxis_title="Average Product Weight (grams)",
            yaxis_title="Product Category",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            product_weight_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No product characteristic information is available."
        )


st.divider()


# ==========================================================
# Product Category Summary Table
# ==========================================================

st.subheader("Product Category Summary")

if not product_category_summary_df.empty:

    formatted_product_summary_df = (
        product_category_summary_df.copy()
    )

    integer_columns = [
        "total_products",
        "total_items_sold",
        "total_orders",
    ]

    for column_name in integer_columns:
        formatted_product_summary_df[column_name] = (
            formatted_product_summary_df[column_name]
            .fillna(0)
            .astype(int)
        )

    currency_columns = [
        "total_product_revenue",
        "average_product_price",
    ]

    for column_name in currency_columns:
        formatted_product_summary_df[column_name] = (
            formatted_product_summary_df[column_name]
            .fillna(0)
            .map(lambda value: f"R$ {value:,.2f}")
        )

    formatted_product_summary_df = (
        formatted_product_summary_df.rename(
            columns={
                "product_category": "Product Category",
                "total_products": "Products",
                "total_items_sold": "Items Sold",
                "total_orders": "Orders",
                "total_product_revenue": "Product Revenue",
                "average_product_price": "Average Price",
            }
        )
    )

    st.dataframe(
        formatted_product_summary_df,
        use_container_width=True,
        hide_index=True,
        height=450,
    )

else:
    st.info(
        "No product category summary information is available."
    )


st.divider()


# ==========================================================
# Automatically Generated Product Insights
# ==========================================================

st.subheader("Key Product Insights")

product_insights = []


# ----------------------------------------------------------
# Best-Selling Product Category
# ----------------------------------------------------------

if not top_categories_sales_df.empty:

    best_selling_category = top_categories_sales_df.iloc[0]

    best_selling_category_name = best_selling_category[
        "product_category"
    ]

    best_selling_category_items = int(
        best_selling_category["total_items_sold"]
    )

    product_insights.append(
        f"**{best_selling_category_name}** is the best-selling "
        f"product category with approximately "
        f"**{best_selling_category_items:,} items sold**."
    )


# ----------------------------------------------------------
# Highest-Revenue Product Category
# ----------------------------------------------------------

if not top_categories_revenue_df.empty:

    highest_revenue_category = (
        top_categories_revenue_df.iloc[0]
    )

    highest_revenue_category_name = (
        highest_revenue_category["product_category"]
    )

    highest_category_revenue = float(
        highest_revenue_category["total_product_revenue"]
    )

    product_insights.append(
        f"**{highest_revenue_category_name}** generated the highest "
        f"product revenue at approximately "
        f"**R$ {highest_category_revenue:,.2f}**."
    )


# ----------------------------------------------------------
# Highest Average Price Category
# ----------------------------------------------------------

if not average_price_category_df.empty:

    highest_price_category = (
        average_price_category_df.iloc[0]
    )

    highest_price_category_name = (
        highest_price_category["product_category"]
    )

    highest_average_price = float(
        highest_price_category["average_product_price"]
    )

    product_insights.append(
        f"**{highest_price_category_name}** has the highest average "
        f"selling price among categories with sufficient sales, "
        f"at approximately **R$ {highest_average_price:,.2f}**."
    )


# ----------------------------------------------------------
# Highest-Rated Product Category
# ----------------------------------------------------------

if not category_review_df.empty:

    highest_rated_category = category_review_df.iloc[0]

    highest_rated_category_name = (
        highest_rated_category["product_category"]
    )

    highest_review_score = float(
        highest_rated_category["average_review_score"]
    )

    product_insights.append(
        f"**{highest_rated_category_name}** received the highest "
        f"average customer review score of "
        f"**{highest_review_score:.2f} out of 5** among categories "
        f"with at least 50 reviews."
    )


# ----------------------------------------------------------
# Peak Product Sales Month
# ----------------------------------------------------------

if not monthly_product_sales_df.empty:

    peak_sales_month_row = (
        monthly_product_sales_df
        .sort_values(
            by="total_items_sold",
            ascending=False,
        )
        .iloc[0]
    )

    peak_sales_month = peak_sales_month_row["order_month"]

    peak_month_items = int(
        peak_sales_month_row["total_items_sold"]
    )

    formatted_peak_sales_month = (
        peak_sales_month.strftime("%B %Y")
    )

    product_insights.append(
        f"The highest monthly product sales occurred in "
        f"**{formatted_peak_sales_month}**, with approximately "
        f"**{peak_month_items:,} items sold**."
    )


# ----------------------------------------------------------
# Display Product Insights
# ----------------------------------------------------------

if product_insights:

    for insight in product_insights:
        st.markdown(f"- {insight}")

else:
    st.info(
        "Product insights could not be generated because the "
        "required information is unavailable."
    )