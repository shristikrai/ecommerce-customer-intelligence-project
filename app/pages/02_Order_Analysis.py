import streamlit as st
import plotly.express as px

from database import load_query
from auth import require_login, logout_button

# ==========================================================
# Page Configuration
# ==========================================================

st.set_page_config(
    page_title="Order Analysis",
    page_icon="",
    layout="wide",
)
require_login()
logout_button()

# ==========================================================
# Page Header
# ==========================================================

st.title(" Order Analysis")

st.markdown(
    """
    Analyze order volume, delivery performance, order status,
    monthly trends, and customer locations.
    """
)


# ==========================================================
# KPI Query
# ==========================================================

order_kpi_query = """
SELECT
    COUNT(DISTINCT order_id) AS total_orders,

    SUM(
        CASE
            WHEN order_status = 'delivered' THEN 1
            ELSE 0
        END
    ) AS delivered_orders,

    SUM(
        CASE
            WHEN order_status = 'canceled' THEN 1
            ELSE 0
        END
    ) AS canceled_orders,

    ROUND(
        AVG(
            CASE
                WHEN order_delivered_customer_date IS NOT NULL
                     AND order_purchase_timestamp IS NOT NULL
                THEN DATEDIFF(
                    order_delivered_customer_date,
                    order_purchase_timestamp
                )
            END
        ),
        1
    ) AS average_delivery_days

FROM orders;
"""

order_kpi_df = load_query(order_kpi_query)


# ==========================================================
# KPI Cards
# ==========================================================

if not order_kpi_df.empty:

    total_orders = order_kpi_df.iloc[0]["total_orders"]
    delivered_orders = order_kpi_df.iloc[0]["delivered_orders"]
    canceled_orders = order_kpi_df.iloc[0]["canceled_orders"]
    average_delivery_days = order_kpi_df.iloc[0]["average_delivery_days"]

    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)

    with kpi_col1:
        st.metric(
            label="Total Orders",
            value=f"{int(total_orders):,}",
        )

    with kpi_col2:
        st.metric(
            label="Delivered Orders",
            value=f"{int(delivered_orders):,}",
        )

    with kpi_col3:
        st.metric(
            label="Canceled Orders",
            value=f"{int(canceled_orders):,}",
        )

    with kpi_col4:
        if average_delivery_days is not None:
            delivery_value = f"{float(average_delivery_days):.1f} days"
        else:
            delivery_value = "N/A"

        st.metric(
            label="Average Delivery Days",
            value=delivery_value,
        )

else:
    st.warning("Order KPI data could not be loaded.")


st.divider()


# ==========================================================
# Order Status Distribution Query
# ==========================================================

order_status_query = """
SELECT
    order_status,
    COUNT(DISTINCT order_id) AS total_orders
FROM orders
GROUP BY order_status
ORDER BY total_orders DESC;
"""

order_status_df = load_query(order_status_query)


# ==========================================================
# Monthly Order Trend Query
# ==========================================================

monthly_orders_query = """
SELECT
    DATE_FORMAT(
        order_purchase_timestamp,
        '%%Y-%%m'
    ) AS order_month,

    COUNT(DISTINCT order_id) AS total_orders

FROM orders

WHERE order_purchase_timestamp IS NOT NULL

GROUP BY
    DATE_FORMAT(
        order_purchase_timestamp,
        '%%Y-%%m'
    )

ORDER BY order_month;
"""

monthly_orders_df = load_query(monthly_orders_query)


# ==========================================================
# First Row of Charts
# ==========================================================

chart_col1, chart_col2 = st.columns(2)


with chart_col1:

    st.subheader("Order Status Distribution")

    if not order_status_df.empty:

        order_status_chart = px.bar(
            order_status_df,
            x="order_status",
            y="total_orders",
            color="order_status",
            labels={
                "order_status": "Order Status",
                "total_orders": "Number of Orders",
            },
        )

        order_status_chart.update_layout(
            showlegend=False,
            xaxis_title="Order Status",
            yaxis_title="Number of Orders",
        )

        st.plotly_chart(
            order_status_chart,
            use_container_width=True,
        )

    else:
        st.warning("Order status data could not be loaded.")


with chart_col2:

    st.subheader("Monthly Order Trend")

    if not monthly_orders_df.empty:

        monthly_orders_chart = px.line(
            monthly_orders_df,
            x="order_month",
            y="total_orders",
            markers=True,
            labels={
                "order_month": "Order Month",
                "total_orders": "Number of Orders",
            },
        )

        monthly_orders_chart.update_layout(
            xaxis_title="Order Month",
            yaxis_title="Number of Orders",
        )

        st.plotly_chart(
            monthly_orders_chart,
            use_container_width=True,
        )

    else:
        st.warning("Monthly order data could not be loaded.")


st.divider()


# ==========================================================
# Top Customer Cities Query
# ==========================================================

top_cities_query = """
SELECT
    c.customer_city,
    COUNT(DISTINCT o.order_id) AS total_orders

FROM orders AS o

INNER JOIN customers AS c
    ON o.customer_id = c.customer_id

GROUP BY c.customer_city

ORDER BY total_orders DESC

LIMIT 10;
"""

top_cities_df = load_query(top_cities_query)


# ==========================================================
# Monthly Delivery Performance Query
# ==========================================================

delivery_performance_query = """
SELECT
    DATE_FORMAT(
        order_purchase_timestamp,
        '%%Y-%%m'
    ) AS order_month,

    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_customer_date,
                order_purchase_timestamp
            )
        ),
        1
    ) AS average_delivery_days

FROM orders

WHERE
    order_delivered_customer_date IS NOT NULL
    AND order_purchase_timestamp IS NOT NULL

GROUP BY
    DATE_FORMAT(
        order_purchase_timestamp,
        '%%Y-%%m'
    )

ORDER BY order_month;
"""

delivery_performance_df = load_query(delivery_performance_query)


# ==========================================================
# Second Row of Charts
# ==========================================================

chart_col3, chart_col4 = st.columns(2)


with chart_col3:

    st.subheader("Top 10 Customer Cities by Orders")

    if not top_cities_df.empty:

        city_chart_data = top_cities_df.sort_values(
            by="total_orders",
            ascending=True,
        )

        city_chart = px.bar(
            city_chart_data,
            x="total_orders",
            y="customer_city",
            orientation="h",
            labels={
                "customer_city": "Customer City",
                "total_orders": "Number of Orders",
            },
        )

        city_chart.update_layout(
            xaxis_title="Number of Orders",
            yaxis_title="Customer City",
        )

        st.plotly_chart(
            city_chart,
            use_container_width=True,
        )

    else:
        st.warning("Customer city data could not be loaded.")


with chart_col4:

    st.subheader("Monthly Average Delivery Time")

    if not delivery_performance_df.empty:

        delivery_chart = px.line(
            delivery_performance_df,
            x="order_month",
            y="average_delivery_days",
            markers=True,
            labels={
                "order_month": "Order Month",
                "average_delivery_days": "Average Delivery Days",
            },
        )

        delivery_chart.update_layout(
            xaxis_title="Order Month",
            yaxis_title="Average Delivery Days",
        )

        st.plotly_chart(
            delivery_chart,
            use_container_width=True,
        )

    else:
        st.warning("Delivery performance data could not be loaded.")


st.divider()


# ==========================================================
# Order Status Summary Table
# ==========================================================

st.subheader("Order Status Summary")

if not order_status_df.empty:

    st.dataframe(
        order_status_df,
        use_container_width=True,
        hide_index=True,
    )

else:
    st.warning("Order status summary is unavailable.")