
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
    page_title="Delivery Analysis",
    page_icon="",
    layout="wide",
)
require_login()
logout_button()

# ==========================================================
# Page Heading
# ==========================================================

st.title(" Delivery Analysis")

st.write(
    """
    Analyze delivery speed, on-time delivery performance, delays,
    freight costs, geographic differences, and the relationship
    between delivery performance and customer review scores.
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

    Results are cached for 10 minutes to reduce repeated
    database calls whenever Streamlit reruns the page.
    """

    try:
        return pd.read_sql(query, con=engine)

    except SQLAlchemyError as error:
        st.error(
            "A database error occurred while loading delivery data."
        )
        st.exception(error)
        return pd.DataFrame()

    except Exception as error:
        st.error(
            "An unexpected error occurred while loading delivery data."
        )
        st.exception(error)
        return pd.DataFrame()


# ==========================================================
# Query 1: Delivery KPI Cards
# ==========================================================
#
# On-time delivery:
# Actual delivery date is on or before estimated delivery date.
#
# Late delivery:
# Actual delivery date is after estimated delivery date.
# ==========================================================

delivery_kpi_query = """
SELECT
    COUNT(*) AS delivered_orders,

    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_customer_date,
                order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN order_delivered_customer_date
                     <= order_estimated_delivery_date
                    THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_delivery_percentage,

    ROUND(
        AVG(
            DATEDIFF(
                order_estimated_delivery_date,
                order_delivered_customer_date
            )
        ),
        2
    ) AS average_days_before_estimate

FROM orders

WHERE order_status = 'delivered'
  AND order_purchase_timestamp IS NOT NULL
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL;
"""


# ==========================================================
# Query 2: On-Time vs Late Delivery
# ==========================================================

delivery_status_query = """
SELECT
    CASE
        WHEN order_delivered_customer_date
             <= order_estimated_delivery_date
            THEN 'On Time'

        ELSE 'Late'
    END AS delivery_status,

    COUNT(*) AS total_orders,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM orders
                WHERE order_status = 'delivered'
                  AND order_delivered_customer_date IS NOT NULL
                  AND order_estimated_delivery_date IS NOT NULL
            ),
            0
        ),
        2
    ) AS delivery_percentage

FROM orders

WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL

GROUP BY
    CASE
        WHEN order_delivered_customer_date
             <= order_estimated_delivery_date
            THEN 'On Time'

        ELSE 'Late'
    END

ORDER BY total_orders DESC;
"""


# ==========================================================
# Query 3: Monthly Average Delivery Time
# ==========================================================

monthly_delivery_query = """
SELECT
    DATE_FORMAT(
        order_purchase_timestamp,
        '%%Y-%%m'
    ) AS order_month,

    COUNT(*) AS delivered_orders,

    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_customer_date,
                order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN order_delivered_customer_date
                     <= order_estimated_delivery_date
                    THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_percentage

FROM orders

WHERE order_status = 'delivered'
  AND order_purchase_timestamp IS NOT NULL
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL

GROUP BY
    DATE_FORMAT(
        order_purchase_timestamp,
        '%%Y-%%m'
    )

ORDER BY order_month;
"""


# ==========================================================
# Query 4: Delivery Delay Distribution
# ==========================================================

delivery_delay_query = """
SELECT
    CASE
        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) <= 0
            THEN 'On Time or Early'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) BETWEEN 1 AND 5
            THEN '1-5 Days Late'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) BETWEEN 6 AND 10
            THEN '6-10 Days Late'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) BETWEEN 11 AND 20
            THEN '11-20 Days Late'

        ELSE 'More Than 20 Days Late'
    END AS delay_category,

    COUNT(*) AS total_orders

FROM orders

WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL

GROUP BY
    CASE
        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) <= 0
            THEN 'On Time or Early'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) BETWEEN 1 AND 5
            THEN '1-5 Days Late'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) BETWEEN 6 AND 10
            THEN '6-10 Days Late'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_estimated_delivery_date
        ) BETWEEN 11 AND 20
            THEN '11-20 Days Late'

        ELSE 'More Than 20 Days Late'
    END

ORDER BY
    CASE delay_category
        WHEN 'On Time or Early' THEN 1
        WHEN '1-5 Days Late' THEN 2
        WHEN '6-10 Days Late' THEN 3
        WHEN '11-20 Days Late' THEN 4
        ELSE 5
    END;
"""


# ==========================================================
# Query 5: Complete Delivery-Time Distribution
# ==========================================================

delivery_time_distribution_query = """
SELECT
    CASE
        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 0 AND 7
            THEN '0-7 Days'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 8 AND 14
            THEN '8-14 Days'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 15 AND 21
            THEN '15-21 Days'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 22 AND 30
            THEN '22-30 Days'

        ELSE 'More Than 30 Days'
    END AS delivery_time_category,

    COUNT(*) AS total_orders,

    ROUND(
        100.0 * COUNT(*) /
        NULLIF(
            (
                SELECT COUNT(*)
                FROM orders
                WHERE order_status = 'delivered'
                  AND order_purchase_timestamp IS NOT NULL
                  AND order_delivered_customer_date IS NOT NULL
            ),
            0
        ),
        2
    ) AS order_percentage

FROM orders

WHERE order_status = 'delivered'
  AND order_purchase_timestamp IS NOT NULL
  AND order_delivered_customer_date IS NOT NULL
  AND DATEDIFF(
        order_delivered_customer_date,
        order_purchase_timestamp
      ) >= 0

GROUP BY
    CASE
        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 0 AND 7
            THEN '0-7 Days'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 8 AND 14
            THEN '8-14 Days'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 15 AND 21
            THEN '15-21 Days'

        WHEN DATEDIFF(
            order_delivered_customer_date,
            order_purchase_timestamp
        ) BETWEEN 22 AND 30
            THEN '22-30 Days'

        ELSE 'More Than 30 Days'
    END

ORDER BY
    CASE delivery_time_category
        WHEN '0-7 Days' THEN 1
        WHEN '8-14 Days' THEN 2
        WHEN '15-21 Days' THEN 3
        WHEN '22-30 Days' THEN 4
        ELSE 5
    END;
"""


# ==========================================================
# Query 6: Delivery Performance by Customer State
# ==========================================================

delivery_state_query = """
SELECT
    c.customer_state,

    COUNT(
        DISTINCT o.order_id
    ) AS delivered_orders,

    ROUND(
        AVG(
            DATEDIFF(
                o.order_delivered_customer_date,
                o.order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN o.order_delivered_customer_date
                     <= o.order_estimated_delivery_date
                    THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(DISTINCT o.order_id), 0),
        2
    ) AS on_time_percentage,

    SUM(
        CASE
            WHEN o.order_delivered_customer_date
                 > o.order_estimated_delivery_date
                THEN 1
            ELSE 0
        END
    ) AS late_orders

FROM orders AS o

INNER JOIN customers AS c
    ON o.customer_id = c.customer_id

WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL

GROUP BY c.customer_state

ORDER BY average_delivery_days ASC;
"""


# ==========================================================
# Query 7: Freight Value by Delivery Performance
# ==========================================================
#
# The order-level freight subquery prevents orders containing
# multiple items from being counted incorrectly.
# ==========================================================

freight_delivery_query = """
SELECT
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
            THEN 'On Time'

        ELSE 'Late'
    END AS delivery_status,

    COUNT(
        DISTINCT o.order_id
    ) AS total_orders,

    ROUND(
        AVG(order_freight.total_freight_value),
        2
    ) AS average_freight_value,

    ROUND(
        SUM(order_freight.total_freight_value),
        2
    ) AS total_freight_value

FROM orders AS o

INNER JOIN
(
    SELECT
        order_id,

        SUM(freight_value) AS total_freight_value

    FROM order_items

    GROUP BY order_id
) AS order_freight
    ON o.order_id = order_freight.order_id

WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL

GROUP BY
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
            THEN 'On Time'

        ELSE 'Late'
    END

ORDER BY average_freight_value DESC;
"""


# ==========================================================
# Query 8: Review Score by Delivery Performance
# ==========================================================

delivery_review_query = """
SELECT
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
            THEN 'On Time'

        ELSE 'Late'
    END AS delivery_status,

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

FROM orders AS o

INNER JOIN reviews AS r
    ON o.order_id = r.order_id

WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
  AND r.review_score IS NOT NULL

GROUP BY
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
            THEN 'On Time'

        ELSE 'Late'
    END

ORDER BY average_review_score DESC;
"""


# ==========================================================
# Query 9: Review Score by Delivery-Time Category
# ==========================================================

delivery_time_review_query = """
SELECT
    CASE
        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 0 AND 7
            THEN '0-7 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 8 AND 14
            THEN '8-14 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 15 AND 21
            THEN '15-21 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 22 AND 30
            THEN '22-30 Days'

        ELSE 'More Than 30 Days'
    END AS delivery_time_category,

    COUNT(
        DISTINCT r.review_id
    ) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score

FROM orders AS o

INNER JOIN reviews AS r
    ON o.order_id = r.order_id

WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND r.review_score IS NOT NULL
  AND DATEDIFF(
        o.order_delivered_customer_date,
        o.order_purchase_timestamp
      ) >= 0

GROUP BY
    CASE
        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 0 AND 7
            THEN '0-7 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 8 AND 14
            THEN '8-14 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 15 AND 21
            THEN '15-21 Days'

        WHEN DATEDIFF(
            o.order_delivered_customer_date,
            o.order_purchase_timestamp
        ) BETWEEN 22 AND 30
            THEN '22-30 Days'

        ELSE 'More Than 30 Days'
    END

ORDER BY
    CASE delivery_time_category
        WHEN '0-7 Days' THEN 1
        WHEN '8-14 Days' THEN 2
        WHEN '15-21 Days' THEN 3
        WHEN '22-30 Days' THEN 4
        ELSE 5
    END;
"""


# ==========================================================
# Query 10: Most Delayed States
# ==========================================================

late_delivery_state_query = """
SELECT
    c.customer_state,

    COUNT(
        DISTINCT o.order_id
    ) AS late_orders,

    ROUND(
        AVG(
            DATEDIFF(
                o.order_delivered_customer_date,
                o.order_estimated_delivery_date
            )
        ),
        2
    ) AS average_delay_days,

    MAX(
        DATEDIFF(
            o.order_delivered_customer_date,
            o.order_estimated_delivery_date
        )
    ) AS maximum_delay_days

FROM orders AS o

INNER JOIN customers AS c
    ON o.customer_id = c.customer_id

WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL
  AND o.order_delivered_customer_date
      > o.order_estimated_delivery_date

GROUP BY c.customer_state

ORDER BY late_orders DESC

LIMIT 10;
"""


# ==========================================================
# Query 11: Delivery Summary by State
# ==========================================================

delivery_summary_query = """
SELECT
    c.customer_state,

    COUNT(
        DISTINCT o.order_id
    ) AS delivered_orders,

    ROUND(
        AVG(
            DATEDIFF(
                o.order_delivered_customer_date,
                o.order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days,

    SUM(
        CASE
            WHEN o.order_delivered_customer_date
                 <= o.order_estimated_delivery_date
                THEN 1
            ELSE 0
        END
    ) AS on_time_orders,

    SUM(
        CASE
            WHEN o.order_delivered_customer_date
                 > o.order_estimated_delivery_date
                THEN 1
            ELSE 0
        END
    ) AS late_orders,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN o.order_delivered_customer_date
                     <= o.order_estimated_delivery_date
                    THEN 1
                ELSE 0
            END
        ) / NULLIF(COUNT(DISTINCT o.order_id), 0),
        2
    ) AS on_time_percentage,

    ROUND(
        AVG(
            DATEDIFF(
                o.order_estimated_delivery_date,
                o.order_delivered_customer_date
            )
        ),
        2
    ) AS average_days_before_estimate

FROM orders AS o

INNER JOIN customers AS c
    ON o.customer_id = c.customer_id

WHERE o.order_status = 'delivered'
  AND o.order_purchase_timestamp IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL

GROUP BY c.customer_state

ORDER BY delivered_orders DESC;
"""


# ==========================================================
# Load Data from MySQL
# ==========================================================

with st.spinner("Loading delivery analysis data..."):

    delivery_kpi_df = load_query(
        delivery_kpi_query
    )

    delivery_status_df = load_query(
        delivery_status_query
    )

    monthly_delivery_df = load_query(
        monthly_delivery_query
    )

    delivery_delay_df = load_query(
        delivery_delay_query
    )

    delivery_time_distribution_df = load_query(
        delivery_time_distribution_query
    )

    delivery_state_df = load_query(
        delivery_state_query
    )

    freight_delivery_df = load_query(
        freight_delivery_query
    )

    delivery_review_df = load_query(
        delivery_review_query
    )

    delivery_time_review_df = load_query(
        delivery_time_review_query
    )

    late_delivery_state_df = load_query(
        late_delivery_state_query
    )

    delivery_summary_df = load_query(
        delivery_summary_query
    )


# ==========================================================
# Validate KPI Data
# ==========================================================

if delivery_kpi_df.empty:
    st.warning(
        "No delivery information was returned from the database."
    )
    st.stop()


# ==========================================================
# Extract KPI Values
# ==========================================================

delivery_kpis = delivery_kpi_df.iloc[0]

delivered_orders = (
    delivery_kpis["delivered_orders"]
    if pd.notna(delivery_kpis["delivered_orders"])
    else 0
)

average_delivery_days = (
    delivery_kpis["average_delivery_days"]
    if pd.notna(delivery_kpis["average_delivery_days"])
    else 0
)

on_time_delivery_percentage = (
    delivery_kpis["on_time_delivery_percentage"]
    if pd.notna(
        delivery_kpis["on_time_delivery_percentage"]
    )
    else 0
)

average_days_before_estimate = (
    delivery_kpis["average_days_before_estimate"]
    if pd.notna(
        delivery_kpis["average_days_before_estimate"]
    )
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
        label="Delivered Orders",
        value=f"{int(delivered_orders):,}",
    )

with kpi_column_2:
    st.metric(
        label="Average Delivery Time",
        value=f"{float(average_delivery_days):.2f} days",
    )

with kpi_column_3:
    st.metric(
        label="On-Time Delivery Rate",
        value=f"{float(on_time_delivery_percentage):.2f}%",
    )

with kpi_column_4:
    st.metric(
        label="Average Days Before Estimate",
        value=f"{float(average_days_before_estimate):.2f} days",
    )


st.divider()


# ==========================================================
# First Chart Row
# On-Time Delivery and Monthly Delivery Trend
# ==========================================================

chart_column_1, chart_column_2 = st.columns(2)


# ----------------------------------------------------------
# On-Time vs Late Delivery
# ----------------------------------------------------------

with chart_column_1:
    st.subheader("On-Time vs Late Delivery")

    if not delivery_status_df.empty:

        delivery_status_figure = px.pie(
            delivery_status_df,
            names="delivery_status",
            values="total_orders",
            hole=0.45,
        )

        delivery_status_figure.update_traces(
            textposition="inside",
            textinfo="label+percent",
            hovertemplate=(
                "<b>%{label}</b><br>"
                "Orders: %{value:,}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            ),
        )

        delivery_status_figure.update_layout(
            showlegend=True,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            delivery_status_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No delivery-status information is available."
        )


# ----------------------------------------------------------
# Monthly Average Delivery Time
# ----------------------------------------------------------

with chart_column_2:
    st.subheader("Monthly Average Delivery Time")

    if not monthly_delivery_df.empty:

        monthly_delivery_df["order_month"] = pd.to_datetime(
            monthly_delivery_df["order_month"],
            format="%Y-%m",
            errors="coerce",
        )

        monthly_delivery_df = (
            monthly_delivery_df
            .dropna(subset=["order_month"])
            .sort_values(by="order_month")
        )

        monthly_delivery_figure = px.line(
            monthly_delivery_df,
            x="order_month",
            y="average_delivery_days",
            markers=True,
            labels={
                "order_month": "Order Month",
                "average_delivery_days": "Average Delivery Days",
            },
        )

        monthly_delivery_figure.update_traces(
            hovertemplate=(
                "<b>%{x|%b %Y}</b><br>"
                "Average delivery: %{y:.2f} days"
                "<extra></extra>"
            )
        )

        monthly_delivery_figure.update_layout(
            xaxis_title="Order Month",
            yaxis_title="Average Delivery Days",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            monthly_delivery_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No monthly delivery information is available."
        )


# ==========================================================
# Second Chart Row
# Delivery-Time Distribution and Delay Distribution
# ==========================================================

chart_column_3, chart_column_4 = st.columns(2)


# ----------------------------------------------------------
# Delivery-Time Distribution
# ----------------------------------------------------------

with chart_column_3:
    st.subheader("Delivery-Time Distribution")

    if not delivery_time_distribution_df.empty:

        delivery_time_figure = px.bar(
            delivery_time_distribution_df,
            x="delivery_time_category",
            y="total_orders",
            text="total_orders",
            labels={
                "delivery_time_category": "Delivery Time",
                "total_orders": "Number of Orders",
            },
        )

        delivery_time_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        delivery_time_figure.update_layout(
            xaxis_title="Delivery Time Category",
            yaxis_title="Number of Orders",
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
                "0-7 Days",
                "8-14 Days",
                "15-21 Days",
                "22-30 Days",
                "More Than 30 Days",
            ],
        )

        st.plotly_chart(
            delivery_time_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No delivery-time distribution is available."
        )


# ----------------------------------------------------------
# Delivery Delay Distribution
# ----------------------------------------------------------

with chart_column_4:
    st.subheader("Delivery Delay Distribution")

    if not delivery_delay_df.empty:

        delivery_delay_figure = px.bar(
            delivery_delay_df,
            x="delay_category",
            y="total_orders",
            text="total_orders",
            labels={
                "delay_category": "Delivery Delay",
                "total_orders": "Number of Orders",
            },
        )

        delivery_delay_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        delivery_delay_figure.update_layout(
            xaxis_title="Delay Category",
            yaxis_title="Number of Orders",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        delivery_delay_figure.update_xaxes(
            categoryorder="array",
            categoryarray=[
                "On Time or Early",
                "1-5 Days Late",
                "6-10 Days Late",
                "11-20 Days Late",
                "More Than 20 Days Late",
            ],
        )

        st.plotly_chart(
            delivery_delay_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No delivery-delay information is available."
        )


# ==========================================================
# Third Chart Row
# Delivery by State and Most Delayed States
# ==========================================================

chart_column_5, chart_column_6 = st.columns(2)


# ----------------------------------------------------------
# Average Delivery Time by State
# ----------------------------------------------------------

with chart_column_5:
    st.subheader("Average Delivery Time by State")

    if not delivery_state_df.empty:

        state_delivery_chart_df = (
            delivery_state_df
            .sort_values(
                by="average_delivery_days",
                ascending=False,
            )
            .head(15)
            .sort_values(
                by="average_delivery_days",
                ascending=True,
            )
        )

        state_delivery_figure = px.bar(
            state_delivery_chart_df,
            x="average_delivery_days",
            y="customer_state",
            orientation="h",
            text="average_delivery_days",
            labels={
                "customer_state": "Customer State",
                "average_delivery_days": "Average Delivery Days",
            },
        )

        state_delivery_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        state_delivery_figure.update_layout(
            xaxis_title="Average Delivery Days",
            yaxis_title="Customer State",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            state_delivery_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No delivery-by-state information is available."
        )


# ----------------------------------------------------------
# States with Most Late Deliveries
# ----------------------------------------------------------

with chart_column_6:
    st.subheader("States with Most Late Deliveries")

    if not late_delivery_state_df.empty:

        late_state_chart_df = (
            late_delivery_state_df
            .sort_values(
                by="late_orders",
                ascending=True,
            )
        )

        late_state_figure = px.bar(
            late_state_chart_df,
            x="late_orders",
            y="customer_state",
            orientation="h",
            text="late_orders",
            labels={
                "customer_state": "Customer State",
                "late_orders": "Late Orders",
            },
        )

        late_state_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        late_state_figure.update_layout(
            xaxis_title="Number of Late Orders",
            yaxis_title="Customer State",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            late_state_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No late-delivery state information is available."
        )


# ==========================================================
# Fourth Chart Row
# Freight and Review Score by Delivery Status
# ==========================================================

chart_column_7, chart_column_8 = st.columns(2)


# ----------------------------------------------------------
# Average Freight by Delivery Status
# ----------------------------------------------------------

with chart_column_7:
    st.subheader("Average Freight by Delivery Status")

    if not freight_delivery_df.empty:

        freight_delivery_figure = px.bar(
            freight_delivery_df,
            x="delivery_status",
            y="average_freight_value",
            text="average_freight_value",
            labels={
                "delivery_status": "Delivery Status",
                "average_freight_value": "Average Freight Value (R$)",
            },
        )

        freight_delivery_figure.update_traces(
            texttemplate="R$ %{text:,.2f}",
            textposition="outside",
        )

        freight_delivery_figure.update_layout(
            xaxis_title="Delivery Status",
            yaxis_title="Average Freight Value (R$)",
            showlegend=False,
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            freight_delivery_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No freight and delivery information is available."
        )


# ----------------------------------------------------------
# Review Score by Delivery Status
# ----------------------------------------------------------

with chart_column_8:
    st.subheader("Review Score by Delivery Status")

    if not delivery_review_df.empty:

        delivery_review_figure = px.bar(
            delivery_review_df,
            x="delivery_status",
            y="average_review_score",
            text="average_review_score",
            labels={
                "delivery_status": "Delivery Status",
                "average_review_score": "Average Review Score",
            },
        )

        delivery_review_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        delivery_review_figure.update_layout(
            xaxis_title="Delivery Status",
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
            "No review and delivery information is available."
        )


# ==========================================================
# Review Score by Delivery Time
# ==========================================================

st.subheader("Customer Review Score by Delivery Time")

if not delivery_time_review_df.empty:

    delivery_time_review_figure = px.line(
        delivery_time_review_df,
        x="delivery_time_category",
        y="average_review_score",
        markers=True,
        labels={
            "delivery_time_category": "Delivery Time",
            "average_review_score": "Average Review Score",
        },
    )

    delivery_time_review_figure.update_traces(
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Average review score: %{y:.2f}"
            "<extra></extra>"
        )
    )

    delivery_time_review_figure.update_layout(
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

    delivery_time_review_figure.update_xaxes(
        categoryorder="array",
        categoryarray=[
            "0-7 Days",
            "8-14 Days",
            "15-21 Days",
            "22-30 Days",
            "More Than 30 Days",
        ],
    )

    delivery_time_review_figure.update_yaxes(
        range=[0, 5]
    )

    st.plotly_chart(
        delivery_time_review_figure,
        use_container_width=True,
    )

else:
    st.info(
        "No delivery-time review information is available."
    )


st.divider()


# ==========================================================
# Delivery Summary Table
# ==========================================================

st.subheader("Delivery Performance by State")

if not delivery_summary_df.empty:

    formatted_delivery_summary_df = (
        delivery_summary_df.copy()
    )

    integer_columns = [
        "delivered_orders",
        "on_time_orders",
        "late_orders",
    ]

    for column_name in integer_columns:
        formatted_delivery_summary_df[column_name] = (
            formatted_delivery_summary_df[column_name]
            .fillna(0)
            .astype(int)
        )

    decimal_columns = [
        "average_delivery_days",
        "average_days_before_estimate",
    ]

    for column_name in decimal_columns:
        formatted_delivery_summary_df[column_name] = (
            formatted_delivery_summary_df[column_name]
            .fillna(0)
            .map(lambda value: f"{value:.2f}")
        )

    formatted_delivery_summary_df["on_time_percentage"] = (
        formatted_delivery_summary_df["on_time_percentage"]
        .fillna(0)
        .map(lambda value: f"{value:.2f}%")
    )

    formatted_delivery_summary_df = (
        formatted_delivery_summary_df.rename(
            columns={
                "customer_state": "Customer State",
                "delivered_orders": "Delivered Orders",
                "average_delivery_days": "Average Delivery Days",
                "on_time_orders": "On-Time Orders",
                "late_orders": "Late Orders",
                "on_time_percentage": "On-Time Rate",
                "average_days_before_estimate": (
                    "Average Days Before Estimate"
                ),
            }
        )
    )

    st.dataframe(
        formatted_delivery_summary_df,
        use_container_width=True,
        hide_index=True,
        height=450,
    )

else:
    st.info(
        "No state delivery summary is available."
    )


st.divider()


# ==========================================================
# Automatically Generated Delivery Insights
# ==========================================================

st.subheader("Key Delivery Insights")

delivery_insights = []


# ----------------------------------------------------------
# Overall Delivery Performance
# ----------------------------------------------------------

delivery_insights.append(
    f"The average delivery time is "
    f"**{float(average_delivery_days):.2f} days**, and "
    f"**{float(on_time_delivery_percentage):.2f}%** of delivered "
    f"orders arrived on or before their estimated delivery date."
)


# ----------------------------------------------------------
# On-Time and Late Order Counts
# ----------------------------------------------------------

if not delivery_status_df.empty:

    on_time_row = delivery_status_df[
        delivery_status_df["delivery_status"] == "On Time"
    ]

    late_row = delivery_status_df[
        delivery_status_df["delivery_status"] == "Late"
    ]

    if not on_time_row.empty:

        on_time_orders = int(
            on_time_row.iloc[0]["total_orders"]
        )

        delivery_insights.append(
            f"Approximately **{on_time_orders:,} orders** were "
            f"delivered on time or earlier than expected."
        )

    if not late_row.empty:

        late_orders = int(
            late_row.iloc[0]["total_orders"]
        )

        late_percentage = float(
            late_row.iloc[0]["delivery_percentage"]
        )

        delivery_insights.append(
            f"Approximately **{late_orders:,} orders** were delivered "
            f"late, representing **{late_percentage:.2f}%** of all "
            f"completed deliveries."
        )


# ----------------------------------------------------------
# Fastest Delivery State
# ----------------------------------------------------------

if not delivery_state_df.empty:

    fastest_state_row = (
        delivery_state_df
        .sort_values(
            by="average_delivery_days",
            ascending=True,
        )
        .iloc[0]
    )

    fastest_state = fastest_state_row["customer_state"]

    fastest_state_days = float(
        fastest_state_row["average_delivery_days"]
    )

    delivery_insights.append(
        f"**{fastest_state}** had the shortest average delivery "
        f"time at approximately **{fastest_state_days:.2f} days**."
    )


# ----------------------------------------------------------
# Slowest Delivery State
# ----------------------------------------------------------

if not delivery_state_df.empty:

    slowest_state_row = (
        delivery_state_df
        .sort_values(
            by="average_delivery_days",
            ascending=False,
        )
        .iloc[0]
    )

    slowest_state = slowest_state_row["customer_state"]

    slowest_state_days = float(
        slowest_state_row["average_delivery_days"]
    )

    delivery_insights.append(
        f"**{slowest_state}** had the longest average delivery "
        f"time at approximately **{slowest_state_days:.2f} days**."
    )


# ----------------------------------------------------------
# Delivery Impact on Reviews
# ----------------------------------------------------------

if not delivery_review_df.empty:

    on_time_review_row = delivery_review_df[
        delivery_review_df["delivery_status"] == "On Time"
    ]

    late_review_row = delivery_review_df[
        delivery_review_df["delivery_status"] == "Late"
    ]

    if (
        not on_time_review_row.empty
        and not late_review_row.empty
    ):

        on_time_review_score = float(
            on_time_review_row.iloc[0][
                "average_review_score"
            ]
        )

        late_review_score = float(
            late_review_row.iloc[0][
                "average_review_score"
            ]
        )

        review_score_difference = (
            on_time_review_score - late_review_score
        )

        delivery_insights.append(
            f"On-time deliveries received an average review score "
            f"of **{on_time_review_score:.2f}**, compared with "
            f"**{late_review_score:.2f}** for late deliveries. "
            f"This is a difference of approximately "
            f"**{review_score_difference:.2f} rating points**."
        )


# ----------------------------------------------------------
# Peak Delivery-Time Month
# ----------------------------------------------------------

if not monthly_delivery_df.empty:

    slowest_month_row = (
        monthly_delivery_df
        .sort_values(
            by="average_delivery_days",
            ascending=False,
        )
        .iloc[0]
    )

    slowest_month = slowest_month_row["order_month"]

    slowest_month_days = float(
        slowest_month_row["average_delivery_days"]
    )

    formatted_slowest_month = (
        slowest_month.strftime("%B %Y")
    )

    delivery_insights.append(
        f"The longest monthly average delivery time occurred in "
        f"**{formatted_slowest_month}**, at approximately "
        f"**{slowest_month_days:.2f} days**."
    )


# ----------------------------------------------------------
# Display Delivery Insights
# ----------------------------------------------------------

if delivery_insights:

    for insight in delivery_insights:
        st.markdown(f"- {insight}")

else:
    st.info(
        "Delivery insights could not be generated because the "
        "required information is unavailable."
    )