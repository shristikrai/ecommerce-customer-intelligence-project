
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
    page_title="Review Analysis",
    page_icon="",
    layout="wide",
)
require_login()
logout_button()

# ==========================================================
# Page Heading
# ==========================================================

st.title(" Review Analysis")

st.write(
    """
    Analyze customer satisfaction, review-score distribution,
    positive and negative feedback, monthly rating trends,
    product-category performance, and delivery impact on reviews.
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

    Query results are cached for 10 minutes to reduce repeated
    database calls whenever Streamlit reruns the page.
    """

    try:
        return pd.read_sql(query, con=engine)

    except SQLAlchemyError as error:
        st.error(
            "A database error occurred while loading review data."
        )
        st.exception(error)
        return pd.DataFrame()

    except Exception as error:
        st.error(
            "An unexpected error occurred while loading review data."
        )
        st.exception(error)
        return pd.DataFrame()


# ==========================================================
# Query 1: Review KPI Cards
# ==========================================================
#
# Positive reviews: scores 4 and 5
# Negative reviews: scores 1 and 2
# ==========================================================

review_kpi_query = """
SELECT
    COUNT(*) AS total_reviews,

    ROUND(
        AVG(review_score),
        2
    ) AS average_review_score,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN review_score >= 4 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS positive_review_percentage,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN review_score <= 2 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS negative_review_percentage

FROM reviews

WHERE review_score IS NOT NULL;
"""


# ==========================================================
# Query 2: Review Score Distribution
# ==========================================================

review_score_distribution_query = """
SELECT
    review_score,

    COUNT(*) AS total_reviews,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM reviews
                WHERE review_score IS NOT NULL
            ),
            0
        ),
        2
    ) AS review_percentage

FROM reviews

WHERE review_score IS NOT NULL

GROUP BY review_score

ORDER BY review_score;
"""


# ==========================================================
# Query 3: Review Sentiment Distribution
# ==========================================================
#
# Review sentiment:
# 4–5 = Positive
# 3   = Neutral
# 1–2 = Negative
# ==========================================================

review_sentiment_query = """
SELECT
    CASE
        WHEN review_score >= 4 THEN 'Positive'
        WHEN review_score = 3 THEN 'Neutral'
        ELSE 'Negative'
    END AS review_sentiment,

    COUNT(*) AS total_reviews,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM reviews
                WHERE review_score IS NOT NULL
            ),
            0
        ),
        2
    ) AS review_percentage

FROM reviews

WHERE review_score IS NOT NULL

GROUP BY
    CASE
        WHEN review_score >= 4 THEN 'Positive'
        WHEN review_score = 3 THEN 'Neutral'
        ELSE 'Negative'
    END

ORDER BY
    CASE review_sentiment
        WHEN 'Positive' THEN 1
        WHEN 'Neutral' THEN 2
        ELSE 3
    END;
"""


# ==========================================================
# Query 4: Monthly Review Trend
# ==========================================================
#
# This query uses the order-purchase date to analyze when
# reviewed orders were originally purchased.
# ==========================================================

monthly_review_trend_query = """
SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    ) AS order_month,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN r.review_score >= 4 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(r.review_id), 0),
        2
    ) AS positive_review_percentage

FROM reviews AS r

INNER JOIN orders AS o
    ON r.order_id = o.order_id

WHERE o.order_purchase_timestamp IS NOT NULL
  AND r.review_score IS NOT NULL

GROUP BY
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    )

ORDER BY order_month;
"""


# ==========================================================
# Query 5: Reviews by Order Status
# ==========================================================

review_by_order_status_query = """
SELECT
    o.order_status,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN r.review_score >= 4 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(r.review_id), 0),
        2
    ) AS positive_review_percentage

FROM reviews AS r

INNER JOIN orders AS o
    ON r.order_id = o.order_id

WHERE r.review_score IS NOT NULL

GROUP BY o.order_status

ORDER BY total_reviews DESC;
"""


# ==========================================================
# Query 6: Review Score by Delivery Performance
# ==========================================================
#
# On Time:
# Delivered on or before the estimated date.
#
# Late:
# Delivered after the estimated date.
# ==========================================================

delivery_review_query = """
SELECT
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
            THEN 'On Time'

        WHEN o.order_delivered_customer_date
             > o.order_estimated_delivery_date
            THEN 'Late'

        ELSE 'Unknown'
    END AS delivery_performance,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN r.review_score >= 4 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(r.review_id), 0),
        2
    ) AS positive_review_percentage

FROM reviews AS r

INNER JOIN orders AS o
    ON r.order_id = o.order_id

WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
  AND r.review_score IS NOT NULL

GROUP BY
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
            THEN 'On Time'

        WHEN o.order_delivered_customer_date
             > o.order_estimated_delivery_date
            THEN 'Late'

        ELSE 'Unknown'
    END

ORDER BY average_review_score DESC;
"""


# ==========================================================
# Query 7: Review Score by Delivery Time
# ==========================================================

review_by_delivery_days_query = """
SELECT
    CASE
        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) <= 7
            THEN '0–7 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 8 AND 14
            THEN '8–14 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 15 AND 21
            THEN '15–21 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 22 AND 30
            THEN '22–30 Days'

        ELSE 'More Than 30 Days'
    END AS delivery_time_category,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score

FROM reviews AS r

INNER JOIN orders AS o
    ON r.order_id = o.order_id

WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND r.review_score IS NOT NULL

GROUP BY
    CASE
        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) <= 7
            THEN '0–7 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 8 AND 14
            THEN '8–14 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 15 AND 21
            THEN '15–21 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 22 AND 30
            THEN '22–30 Days'

        ELSE 'More Than 30 Days'
    END

ORDER BY
    CASE delivery_time_category
        WHEN '0–7 Days' THEN 1
        WHEN '8–14 Days' THEN 2
        WHEN '15–21 Days' THEN 3
        WHEN '22–30 Days' THEN 4
        ELSE 5
    END;
"""


# ==========================================================
# Query 8: Top Product Categories by Review Score
# ==========================================================
#
# The inner query creates one unique order-category
# combination. This reduces duplicate review records caused
# by an order containing multiple products from the same
# category.
# ==========================================================

top_category_review_query = """
SELECT
    order_categories.product_category,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN r.review_score >= 4 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(r.review_id), 0),
        2
    ) AS positive_review_percentage

FROM
(
    SELECT DISTINCT
        oi.order_id,

        COALESCE(
            ct.product_category_name_english,
            p.product_category_name,
            'Unknown'
        ) AS product_category

    FROM order_items AS oi

    INNER JOIN products AS p
        ON oi.product_id = p.product_id

    LEFT JOIN category_translation AS ct
        ON p.product_category_name =
           ct.product_category_name
) AS order_categories

INNER JOIN reviews AS r
    ON order_categories.order_id = r.order_id

WHERE r.review_score IS NOT NULL

GROUP BY order_categories.product_category

HAVING COUNT(DISTINCT r.review_id) >= 50

ORDER BY
    average_review_score DESC,
    total_reviews DESC

LIMIT 10;
"""


# ==========================================================
# Query 9: Lowest-Rated Product Categories
# ==========================================================

lowest_category_review_query = """
SELECT
    order_categories.product_category,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN r.review_score <= 2 THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(r.review_id), 0),
        2
    ) AS negative_review_percentage

FROM
(
    SELECT DISTINCT
        oi.order_id,

        COALESCE(
            ct.product_category_name_english,
            p.product_category_name,
            'Unknown'
        ) AS product_category

    FROM order_items AS oi

    INNER JOIN products AS p
        ON oi.product_id = p.product_id

    LEFT JOIN category_translation AS ct
        ON p.product_category_name =
           ct.product_category_name
) AS order_categories

INNER JOIN reviews AS r
    ON order_categories.order_id = r.order_id

WHERE r.review_score IS NOT NULL

GROUP BY order_categories.product_category

HAVING COUNT(DISTINCT r.review_id) >= 50

ORDER BY
    average_review_score ASC,
    total_reviews DESC

LIMIT 10;
"""


# ==========================================================
# Query 10: Review Comment Availability
# ==========================================================

review_comment_query = """
SELECT
    CASE
        WHEN review_comment_message IS NOT NULL
             AND TRIM(review_comment_message) <> ''
            THEN 'Comment Provided'

        ELSE 'No Comment'
    END AS comment_status,

    COUNT(*) AS total_reviews,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM reviews
            ),
            0
        ),
        2
    ) AS review_percentage,

    ROUND(
        AVG(review_score),
        2
    ) AS average_review_score

FROM reviews

GROUP BY
    CASE
        WHEN review_comment_message IS NOT NULL
             AND TRIM(review_comment_message) <> ''
            THEN 'Comment Provided'

        ELSE 'No Comment'
    END

ORDER BY total_reviews DESC;
"""


# ==========================================================
# Query 11: Review Response-Time Summary
# ==========================================================
#
# This measures the time between review creation and the
# review-answer timestamp in the dataset.
# ==========================================================

review_response_time_query = """
SELECT
    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                review_creation_date,
                review_answer_timestamp
            )
        ),
        2
    ) AS average_response_hours,

    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                review_creation_date,
                review_answer_timestamp
            )
        ) / 24,
        2
    ) AS average_response_days,

    ROUND(
        MIN(
            TIMESTAMPDIFF(
                HOUR,
                review_creation_date,
                review_answer_timestamp
            )
        ),
        2
    ) AS minimum_response_hours,

    ROUND(
        MAX(
            TIMESTAMPDIFF(
                HOUR,
                review_creation_date,
                review_answer_timestamp
            )
        ),
        2
    ) AS maximum_response_hours

FROM reviews

WHERE review_creation_date IS NOT NULL
  AND review_answer_timestamp IS NOT NULL
  AND review_answer_timestamp >= review_creation_date;
"""


# ==========================================================
# Query 12: Review Summary Table
# ==========================================================

review_summary_query = """
SELECT
    review_score,

    COUNT(*) AS total_reviews,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM reviews
                WHERE review_score IS NOT NULL
            ),
            0
        ),
        2
    ) AS review_percentage,

    SUM(
        CASE
            WHEN review_comment_message IS NOT NULL
                 AND TRIM(review_comment_message) <> ''
                THEN 1
            ELSE 0
        END
    ) AS reviews_with_comments,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN review_comment_message IS NOT NULL
                     AND TRIM(review_comment_message) <> ''
                    THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS comment_percentage

FROM reviews

WHERE review_score IS NOT NULL

GROUP BY review_score

ORDER BY review_score DESC;
"""


# ==========================================================
# Load Data from MySQL
# ==========================================================

with st.spinner("Loading review analysis data..."):

    review_kpi_df = load_query(
        review_kpi_query
    )

    review_score_distribution_df = load_query(
        review_score_distribution_query
    )

    review_sentiment_df = load_query(
        review_sentiment_query
    )

    monthly_review_trend_df = load_query(
        monthly_review_trend_query
    )

    review_by_order_status_df = load_query(
        review_by_order_status_query
    )

    delivery_review_df = load_query(
        delivery_review_query
    )

    review_by_delivery_days_df = load_query(
        review_by_delivery_days_query
    )

    top_category_review_df = load_query(
        top_category_review_query
    )

    lowest_category_review_df = load_query(
        lowest_category_review_query
    )

    review_comment_df = load_query(
        review_comment_query
    )

    review_response_time_df = load_query(
        review_response_time_query
    )

    review_summary_df = load_query(
        review_summary_query
    )


# ==========================================================
# Validate KPI Data
# ==========================================================

if review_kpi_df.empty:
    st.warning(
        "No review information was returned from the database."
    )
    st.stop()


# ==========================================================
# Extract KPI Values
# ==========================================================

review_kpis = review_kpi_df.iloc[0]

total_reviews = (
    review_kpis["total_reviews"]
    if pd.notna(review_kpis["total_reviews"])
    else 0
)

average_review_score = (
    review_kpis["average_review_score"]
    if pd.notna(review_kpis["average_review_score"])
    else 0
)

positive_review_percentage = (
    review_kpis["positive_review_percentage"]
    if pd.notna(review_kpis["positive_review_percentage"])
    else 0
)

negative_review_percentage = (
    review_kpis["negative_review_percentage"]
    if pd.notna(review_kpis["negative_review_percentage"])
    else 0
)


# ==========================================================
# KPI Cards
# ==========================================================

kpi_column_1, kpi_column_2, kpi_column_3, kpi_column_4 = (
    st.columns(4)
)

with kpi_column_1:
    st.metric(
        label="Total Reviews",
        value=f"{int(total_reviews):,}",
    )

with kpi_column_2:
    st.metric(
        label="Average Review Score",
        value=f"{float(average_review_score):.2f} / 5",
    )

with kpi_column_3:
    st.metric(
        label="Positive Reviews",
        value=f"{float(positive_review_percentage):.2f}%",
    )

with kpi_column_4:
    st.metric(
        label="Negative Reviews",
        value=f"{float(negative_review_percentage):.2f}%",
    )


st.divider()


# ==========================================================
# First Chart Row
# Review Score and Sentiment Distribution
# ==========================================================

chart_column_1, chart_column_2 = st.columns(2)


# ----------------------------------------------------------
# Review Score Distribution
# ----------------------------------------------------------

with chart_column_1:
    st.subheader("Review Score Distribution")

    if not review_score_distribution_df.empty:

        review_score_figure = px.bar(
            review_score_distribution_df,
            x="review_score",
            y="total_reviews",
            text="total_reviews",
            labels={
                "review_score": "Review Score",
                "total_reviews": "Number of Reviews",
            },
        )

        review_score_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
            hovertemplate=(
                "<b>Score: %{x}</b><br>"
                "Reviews: %{y:,}"
                "<extra></extra>"
            ),
        )

        review_score_figure.update_layout(
            xaxis_title="Review Score",
            yaxis_title="Number of Reviews",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        review_score_figure.update_xaxes(
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
        )

        st.plotly_chart(
            review_score_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No review-score distribution data is available."
        )


# ----------------------------------------------------------
# Review Sentiment Distribution
# ----------------------------------------------------------

with chart_column_2:
    st.subheader("Review Sentiment Distribution")

    if not review_sentiment_df.empty:

        review_sentiment_figure = px.pie(
            review_sentiment_df,
            names="review_sentiment",
            values="total_reviews",
            hole=0.45,
        )

        review_sentiment_figure.update_traces(
            textposition="inside",
            textinfo="label+percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Reviews: %{value:,}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            ),
        )

        review_sentiment_figure.update_layout(
            showlegend=True,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            review_sentiment_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No review-sentiment information is available."
        )


# ==========================================================
# Second Chart Row
# Monthly Review Trend and Order Status
# ==========================================================

chart_column_3, chart_column_4 = st.columns(2)


# ----------------------------------------------------------
# Monthly Average Review Score
# ----------------------------------------------------------

with chart_column_3:
    st.subheader("Monthly Average Review Score")

    if not monthly_review_trend_df.empty:

        monthly_review_trend_df["order_month"] = pd.to_datetime(
            monthly_review_trend_df["order_month"],
            format="%Y-%m",
            errors="coerce",
        )

        monthly_review_trend_df = (
            monthly_review_trend_df
            .dropna(subset=["order_month"])
            .sort_values(by="order_month")
        )

        monthly_review_figure = px.line(
            monthly_review_trend_df,
            x="order_month",
            y="average_review_score",
            markers=True,
            labels={
                "order_month": "Order Month",
                "average_review_score": "Average Review Score",
            },
        )

        monthly_review_figure.update_traces(
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Average score: %{y:.2f}"
                "<extra></extra>"
            )
        )

        monthly_review_figure.update_layout(
            xaxis_title="Order Month",
            yaxis_title="Average Review Score",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        monthly_review_figure.update_yaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            monthly_review_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No monthly review information is available."
        )


# ----------------------------------------------------------
# Average Review Score by Order Status
# ----------------------------------------------------------

with chart_column_4:
    st.subheader("Review Score by Order Status")

    if not review_by_order_status_df.empty:

        order_status_chart_df = (
            review_by_order_status_df
            .sort_values(
                by="average_review_score",
                ascending=True,
            )
        )

        order_status_review_figure = px.bar(
            order_status_chart_df,
            x="average_review_score",
            y="order_status",
            orientation="h",
            text="average_review_score",
            labels={
                "order_status": "Order Status",
                "average_review_score": "Average Review Score",
            },
        )

        order_status_review_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        order_status_review_figure.update_layout(
            xaxis_title="Average Review Score",
            yaxis_title="Order Status",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        order_status_review_figure.update_xaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            order_status_review_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No order-status review data is available."
        )


# ==========================================================
# Third Chart Row
# Delivery Performance and Delivery Time
# ==========================================================

chart_column_5, chart_column_6 = st.columns(2)


# ----------------------------------------------------------
# Review Score by Delivery Performance
# ----------------------------------------------------------

with chart_column_5:
    st.subheader("Review Score by Delivery Performance")

    if not delivery_review_df.empty:

        delivery_review_figure = px.bar(
            delivery_review_df,
            x="delivery_performance",
            y="average_review_score",
            text="average_review_score",
            labels={
                "delivery_performance": "Delivery Performance",
                "average_review_score": "Average Review Score",
            },
        )

        delivery_review_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        delivery_review_figure.update_layout(
            xaxis_title="Delivery Performance",
            yaxis_title="Average Review Score",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        delivery_review_figure.update_yaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            delivery_review_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No delivery-performance review data is available."
        )


# ----------------------------------------------------------
# Review Score by Delivery Time
# ----------------------------------------------------------

with chart_column_6:
    st.subheader("Review Score by Delivery Time")

    if not review_by_delivery_days_df.empty:

        delivery_time_figure = px.line(
            review_by_delivery_days_df,
            x="delivery_time_category",
            y="average_review_score",
            markers=True,
            labels={
                "delivery_time_category": "Delivery Time",
                "average_review_score": "Average Review Score",
            },
        )

        delivery_time_figure.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Average score: %{y:.2f}"
                "<extra></extra>"
            )
        )

        delivery_time_figure.update_layout(
            xaxis_title="Delivery Time Category",
            yaxis_title="Average Review Score",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        delivery_time_figure.update_xaxes(
            categoryorder="array",
            categoryarray=[
                "0–7 Days",
                "8–14 Days",
                "15–21 Days",
                "22–30 Days",
                "More Than 30 Days",
            ],
        )

        delivery_time_figure.update_yaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            delivery_time_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No delivery-time review information is available."
        )


# ==========================================================
# Fourth Chart Row
# Best and Lowest-Rated Product Categories
# ==========================================================

chart_column_7, chart_column_8 = st.columns(2)


# ----------------------------------------------------------
# Top-Rated Product Categories
# ----------------------------------------------------------

with chart_column_7:
    st.subheader("Top-Rated Product Categories")

    if not top_category_review_df.empty:

        top_category_chart_df = (
            top_category_review_df
            .sort_values(
                by="average_review_score",
                ascending=True,
            )
        )

        top_category_review_figure = px.bar(
            top_category_chart_df,
            x="average_review_score",
            y="product_category",
            orientation="h",
            text="average_review_score",
            labels={
                "product_category": "Product Category",
                "average_review_score": "Average Review Score",
            },
        )

        top_category_review_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        top_category_review_figure.update_layout(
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

        top_category_review_figure.update_xaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            top_category_review_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No top-rated product-category data is available."
        )


# ----------------------------------------------------------
# Lowest-Rated Product Categories
# ----------------------------------------------------------

with chart_column_8:
    st.subheader("Lowest-Rated Product Categories")

    if not lowest_category_review_df.empty:

        lowest_category_chart_df = (
            lowest_category_review_df
            .sort_values(
                by="average_review_score",
                ascending=False,
            )
        )

        lowest_category_review_figure = px.bar(
            lowest_category_chart_df,
            x="average_review_score",
            y="product_category",
            orientation="h",
            text="average_review_score",
            labels={
                "product_category": "Product Category",
                "average_review_score": "Average Review Score",
            },
        )

        lowest_category_review_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        lowest_category_review_figure.update_layout(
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

        lowest_category_review_figure.update_xaxes(
            range=[0, 5]
        )

        st.plotly_chart(
            lowest_category_review_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No lowest-rated product-category data is available."
        )


# ==========================================================
# Review Comment Availability
# ==========================================================

st.subheader("Review Comment Availability")

if not review_comment_df.empty:

    review_comment_figure = px.bar(
        review_comment_df,
        x="comment_status",
        y="total_reviews",
        text="total_reviews",
        labels={
            "comment_status": "Comment Status",
            "total_reviews": "Number of Reviews",
        },
    )

    review_comment_figure.update_traces(
        texttemplate="%{text:,}",
        textposition="outside",
    )

    review_comment_figure.update_layout(
        xaxis_title="Comment Availability",
        yaxis_title="Number of Reviews",
        showlegend=False,
        margin=dict(
            l=20,
            r=20,
            t=20,
            b=20,
        ),
    )

    st.plotly_chart(
        review_comment_figure,
        use_container_width=True,
    )

else:
    st.info(
        "No review-comment information is available."
    )


st.divider()


# ==========================================================
# Review Response-Time Metrics
# ==========================================================

st.subheader("Review Response-Time Summary")

if not review_response_time_df.empty:

    response_time_values = review_response_time_df.iloc[0]

    average_response_hours = (
        response_time_values["average_response_hours"]
        if pd.notna(response_time_values["average_response_hours"])
        else 0
    )

    average_response_days = (
        response_time_values["average_response_days"]
        if pd.notna(response_time_values["average_response_days"])
        else 0
    )

    minimum_response_hours = (
        response_time_values["minimum_response_hours"]
        if pd.notna(response_time_values["minimum_response_hours"])
        else 0
    )

    maximum_response_hours = (
        response_time_values["maximum_response_hours"]
        if pd.notna(response_time_values["maximum_response_hours"])
        else 0
    )

    response_column_1, response_column_2, response_column_3, response_column_4 = (
        st.columns(4)
    )

    with response_column_1:
        st.metric(
            label="Average Response Hours",
            value=f"{float(average_response_hours):,.2f}",
        )

    with response_column_2:
        st.metric(
            label="Average Response Days",
            value=f"{float(average_response_days):,.2f}",
        )

    with response_column_3:
        st.metric(
            label="Minimum Response Hours",
            value=f"{float(minimum_response_hours):,.2f}",
        )

    with response_column_4:
        st.metric(
            label="Maximum Response Hours",
            value=f"{float(maximum_response_hours):,.2f}",
        )

else:
    st.info(
        "No review-response-time information is available."
    )


st.divider()


# ==========================================================
# Review Summary Table
# ==========================================================

st.subheader("Review Score Summary")

if not review_summary_df.empty:

    formatted_review_summary_df = review_summary_df.copy()

    formatted_review_summary_df["review_score"] = (
        formatted_review_summary_df["review_score"]
        .fillna(0)
        .astype(int)
    )

    formatted_review_summary_df["total_reviews"] = (
        formatted_review_summary_df["total_reviews"]
        .fillna(0)
        .astype(int)
    )

    formatted_review_summary_df["reviews_with_comments"] = (
        formatted_review_summary_df["reviews_with_comments"]
        .fillna(0)
        .astype(int)
    )

    formatted_review_summary_df["review_percentage"] = (
        formatted_review_summary_df["review_percentage"]
        .fillna(0)
        .map(lambda value: f"{value:.2f}%")
    )

    formatted_review_summary_df["comment_percentage"] = (
        formatted_review_summary_df["comment_percentage"]
        .fillna(0)
        .map(lambda value: f"{value:.2f}%")
    )

    formatted_review_summary_df = (
        formatted_review_summary_df.rename(
            columns={
                "review_score": "Review Score",
                "total_reviews": "Total Reviews",
                "review_percentage": "Review Share",
                "reviews_with_comments": "Reviews with Comments",
                "comment_percentage": "Comment Rate",
            }
        )
    )

    st.dataframe(
        formatted_review_summary_df,
        use_container_width=True,
        hide_index=True,
    )

else:
    st.info(
        "No review summary information is available."
    )


st.divider()


# ==========================================================
# Automatically Generated Review Insights
# ==========================================================

st.subheader("Key Review Insights")

review_insights = []


# ----------------------------------------------------------
# Most Common Review Score
# ----------------------------------------------------------

if not review_score_distribution_df.empty:

    most_common_score_row = (
        review_score_distribution_df
        .sort_values(
            by="total_reviews",
            ascending=False,
        )
        .iloc[0]
    )

    most_common_score = int(
        most_common_score_row["review_score"]
    )

    most_common_score_count = int(
        most_common_score_row["total_reviews"]
    )

    most_common_score_percentage = float(
        most_common_score_row["review_percentage"]
    )

    review_insights.append(
        f"The most common customer rating was "
        f"**{most_common_score} out of 5**, representing "
        f"**{most_common_score_count:,} reviews** or approximately "
        f"**{most_common_score_percentage:.2f}%** of all reviews."
    )


# ----------------------------------------------------------
# Overall Satisfaction
# ----------------------------------------------------------

review_insights.append(
    f"The overall average customer review score is "
    f"**{float(average_review_score):.2f} out of 5**. Positive "
    f"reviews account for **{float(positive_review_percentage):.2f}%** "
    f"of all reviews."
)


# ----------------------------------------------------------
# On-Time vs Late Delivery Reviews
# ----------------------------------------------------------

if not delivery_review_df.empty:

    on_time_row = delivery_review_df[
        delivery_review_df["delivery_performance"] == "On Time"
    ]

    late_row = delivery_review_df[
        delivery_review_df["delivery_performance"] == "Late"
    ]

    if not on_time_row.empty and not late_row.empty:

        on_time_score = float(
            on_time_row.iloc[0]["average_review_score"]
        )

        late_score = float(
            late_row.iloc[0]["average_review_score"]
        )

        score_difference = on_time_score - late_score

        review_insights.append(
            f"Orders delivered on time received an average review "
            f"score of **{on_time_score:.2f}**, compared with "
            f"**{late_score:.2f}** for late deliveries. This is a "
            f"difference of approximately "
            f"**{score_difference:.2f} rating points**."
        )


# ----------------------------------------------------------
# Highest-Rated Category
# ----------------------------------------------------------

if not top_category_review_df.empty:

    highest_rated_category = top_category_review_df.iloc[0]

    highest_category_name = highest_rated_category[
        "product_category"
    ]

    highest_category_score = float(
        highest_rated_category["average_review_score"]
    )

    highest_category_reviews = int(
        highest_rated_category["total_reviews"]
    )

    review_insights.append(
        f"**{highest_category_name}** is the highest-rated product "
        f"category among categories with at least 50 reviews, with "
        f"an average score of **{highest_category_score:.2f} out of 5** "
        f"based on **{highest_category_reviews:,} reviews**."
    )


# ----------------------------------------------------------
# Lowest-Rated Category
# ----------------------------------------------------------

if not lowest_category_review_df.empty:

    lowest_rated_category = lowest_category_review_df.iloc[0]

    lowest_category_name = lowest_rated_category[
        "product_category"
    ]

    lowest_category_score = float(
        lowest_rated_category["average_review_score"]
    )

    review_insights.append(
        f"**{lowest_category_name}** has the lowest average review "
        f"score among categories with at least 50 reviews, at "
        f"**{lowest_category_score:.2f} out of 5**."
    )


# ----------------------------------------------------------
# Review Comments
# ----------------------------------------------------------

if not review_comment_df.empty:

    comment_row = review_comment_df[
        review_comment_df["comment_status"] == "Comment Provided"
    ]

    if not comment_row.empty:

        comment_count = int(
            comment_row.iloc[0]["total_reviews"]
        )

        comment_percentage = float(
            comment_row.iloc[0]["review_percentage"]
        )

        review_insights.append(
            f"Customers provided written feedback in "
            f"**{comment_count:,} reviews**, representing approximately "
            f"**{comment_percentage:.2f}%** of all reviews."
        )


# ----------------------------------------------------------
# Display Review Insights
# ----------------------------------------------------------

if review_insights:

    for insight in review_insights:
        st.markdown(f"- {insight}")

else:
    st.info(
        "Review insights could not be generated because the "
        "required information is unavailable."
    )