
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
    page_title="Geographic Analysis",
    page_icon="",
    layout="wide",
)
require_login()
logout_button()

# ==========================================================
# Page Heading
# ==========================================================

st.title(" Geographic Analysis")

st.write(
    """
    Analyze customer and seller locations, geographic order
    distribution, payment value by state, city-level activity,
    and delivery performance across Brazil.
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
            "A database error occurred while loading geographic data."
        )
        st.exception(error)
        return pd.DataFrame()

    except Exception as error:
        st.error(
            "An unexpected error occurred while loading geographic data."
        )
        st.exception(error)
        return pd.DataFrame()


# ==========================================================
# Query 1: Geographic KPI Cards
# ==========================================================

geographic_kpi_query = """
SELECT
    (
        SELECT COUNT(DISTINCT customer_state)
        FROM customers
        WHERE customer_state IS NOT NULL
    ) AS customer_states,

    (
        SELECT COUNT(
            DISTINCT CONCAT(
                customer_city,
                '-',
                customer_state
            )
        )
        FROM customers
        WHERE customer_city IS NOT NULL
          AND customer_state IS NOT NULL
    ) AS customer_cities,

    (
        SELECT COUNT(DISTINCT customer_unique_id)
        FROM customers
    ) AS unique_customers,

    (
        SELECT COUNT(DISTINCT seller_state)
        FROM sellers
        WHERE seller_state IS NOT NULL
    ) AS seller_states;
"""


# ==========================================================
# Query 2: Customers by State
# ==========================================================

customers_by_state_query = """
SELECT
    customer_state,

    COUNT(
        DISTINCT customer_unique_id
    ) AS total_customers,

    COUNT(
        DISTINCT customer_city
    ) AS total_cities,

    COUNT(
        DISTINCT customer_zip_code_prefix
    ) AS total_zip_areas

FROM customers

WHERE customer_state IS NOT NULL

GROUP BY customer_state

ORDER BY total_customers DESC;
"""


# ==========================================================
# Query 3: Orders by Customer State
# ==========================================================

orders_by_state_query = """
SELECT
    c.customer_state,

    COUNT(
        DISTINCT o.order_id
    ) AS total_orders,

    COUNT(
        DISTINCT c.customer_unique_id
    ) AS ordering_customers,

    ROUND(
        COUNT(DISTINCT o.order_id) /
        NULLIF(
            COUNT(DISTINCT c.customer_unique_id),
            0
        ),
        2
    ) AS average_orders_per_customer

FROM customers AS c

INNER JOIN orders AS o
    ON c.customer_id = o.customer_id

WHERE c.customer_state IS NOT NULL

GROUP BY c.customer_state

ORDER BY total_orders DESC;
"""


# ==========================================================
# Query 4: Payment Value by Customer State
# ==========================================================
#
# Payment value is calculated directly from the payments table.
# This avoids multiplying payment values through order-item joins.
# ==========================================================

payment_by_state_query = """
SELECT
    c.customer_state,

    COUNT(
        DISTINCT o.order_id
    ) AS total_paid_orders,

    ROUND(
        SUM(p.payment_value),
        2
    ) AS total_payment_value,

    ROUND(
        SUM(p.payment_value) /
        NULLIF(
            COUNT(DISTINCT o.order_id),
            0
        ),
        2
    ) AS average_order_payment

FROM customers AS c

INNER JOIN orders AS o
    ON c.customer_id = o.customer_id

INNER JOIN payments AS p
    ON o.order_id = p.order_id

WHERE c.customer_state IS NOT NULL

GROUP BY c.customer_state

ORDER BY total_payment_value DESC;
"""


# ==========================================================
# Query 5: Top Customer Cities by Orders
# ==========================================================

top_customer_cities_query = """
SELECT
    c.customer_city,

    c.customer_state,

    COUNT(
        DISTINCT c.customer_unique_id
    ) AS total_customers,

    COUNT(
        DISTINCT o.order_id
    ) AS total_orders

FROM customers AS c

INNER JOIN orders AS o
    ON c.customer_id = o.customer_id

WHERE c.customer_city IS NOT NULL
  AND c.customer_state IS NOT NULL

GROUP BY
    c.customer_city,
    c.customer_state

ORDER BY total_orders DESC

LIMIT 15;
"""


# ==========================================================
# Query 6: Seller Distribution by State
# ==========================================================

sellers_by_state_query = """
SELECT
    seller_state,

    COUNT(
        DISTINCT seller_id
    ) AS total_sellers,

    COUNT(
        DISTINCT seller_city
    ) AS seller_cities,

    COUNT(
        DISTINCT seller_zip_code_prefix
    ) AS seller_zip_areas

FROM sellers

WHERE seller_state IS NOT NULL

GROUP BY seller_state

ORDER BY total_sellers DESC;
"""


# ==========================================================
# Query 7: Customer and Seller State Comparison
# ==========================================================

customer_seller_comparison_query = """
SELECT
    states.state,

    COALESCE(
        customer_summary.total_customers,
        0
    ) AS total_customers,

    COALESCE(
        seller_summary.total_sellers,
        0
    ) AS total_sellers

FROM
(
    SELECT customer_state AS state
    FROM customers
    WHERE customer_state IS NOT NULL

    UNION

    SELECT seller_state AS state
    FROM sellers
    WHERE seller_state IS NOT NULL
) AS states

LEFT JOIN
(
    SELECT
        customer_state AS state,

        COUNT(
            DISTINCT customer_unique_id
        ) AS total_customers

    FROM customers

    WHERE customer_state IS NOT NULL

    GROUP BY customer_state
) AS customer_summary
    ON states.state = customer_summary.state

LEFT JOIN
(
    SELECT
        seller_state AS state,

        COUNT(
            DISTINCT seller_id
        ) AS total_sellers

    FROM sellers

    WHERE seller_state IS NOT NULL

    GROUP BY seller_state
) AS seller_summary
    ON states.state = seller_summary.state

ORDER BY total_customers DESC;
"""


# ==========================================================
# Query 8: Delivery Performance by Customer State
# ==========================================================

delivery_by_state_query = """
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
    ) AS on_time_percentage

FROM customers AS c

INNER JOIN orders AS o
    ON c.customer_id = o.customer_id

WHERE o.order_status = 'delivered'
  AND c.customer_state IS NOT NULL
  AND o.order_purchase_timestamp IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL

GROUP BY c.customer_state

ORDER BY average_delivery_days ASC;
"""


# ==========================================================
# Query 9: Monthly Orders by Top Customer States
# ==========================================================
#
# This query displays the monthly order trend for the five
# states with the largest total number of orders.
# ==========================================================

monthly_state_orders_query = """
SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    ) AS order_month,

    c.customer_state,

    COUNT(
        DISTINCT o.order_id
    ) AS total_orders

FROM customers AS c

INNER JOIN orders AS o
    ON c.customer_id = o.customer_id

INNER JOIN
(
    SELECT
        c2.customer_state

    FROM customers AS c2

    INNER JOIN orders AS o2
        ON c2.customer_id = o2.customer_id

    WHERE c2.customer_state IS NOT NULL

    GROUP BY c2.customer_state

    ORDER BY COUNT(DISTINCT o2.order_id) DESC

    LIMIT 5
) AS top_states
    ON c.customer_state = top_states.customer_state

WHERE o.order_purchase_timestamp IS NOT NULL

GROUP BY
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%%Y-%%m'
    ),
    c.customer_state

ORDER BY
    order_month,
    c.customer_state;
"""


# ==========================================================
# Query 10: Geographic Coordinates by State
# ==========================================================
#
# The geolocation table contains many rows for the same ZIP
# prefix. It is first summarized to one row per ZIP prefix
# before joining with customers.
#
# This prevents customer counts from becoming duplicated.
# ==========================================================

customer_map_query = """
SELECT
    c.customer_state,

    ROUND(
        AVG(g.latitude),
        6
    ) AS latitude,

    ROUND(
        AVG(g.longitude),
        6
    ) AS longitude,

    COUNT(
        DISTINCT c.customer_unique_id
    ) AS total_customers,

    COUNT(
        DISTINCT o.order_id
    ) AS total_orders

FROM customers AS c

INNER JOIN
(
    SELECT
        geolocation_zip_code_prefix,

        AVG(geolocation_lat) AS latitude,

        AVG(geolocation_lng) AS longitude

    FROM geolocation

    WHERE geolocation_lat IS NOT NULL
      AND geolocation_lng IS NOT NULL

    GROUP BY geolocation_zip_code_prefix
) AS g
    ON c.customer_zip_code_prefix =
       g.geolocation_zip_code_prefix

LEFT JOIN orders AS o
    ON c.customer_id = o.customer_id

WHERE c.customer_state IS NOT NULL

GROUP BY c.customer_state

ORDER BY total_customers DESC;
"""


# ==========================================================
# Query 11: Geographic State Summary Table
# ==========================================================

geographic_summary_query = """
SELECT
    customer_summary.customer_state,

    customer_summary.total_customers,

    customer_summary.total_customer_cities,

    COALESCE(
        order_summary.total_orders,
        0
    ) AS total_orders,

    COALESCE(
        payment_summary.total_payment_value,
        0
    ) AS total_payment_value,

    COALESCE(
        seller_summary.total_sellers,
        0
    ) AS total_sellers,

    delivery_summary.average_delivery_days,

    delivery_summary.on_time_percentage

FROM
(
    SELECT
        customer_state,

        COUNT(
            DISTINCT customer_unique_id
        ) AS total_customers,

        COUNT(
            DISTINCT customer_city
        ) AS total_customer_cities

    FROM customers

    WHERE customer_state IS NOT NULL

    GROUP BY customer_state
) AS customer_summary

LEFT JOIN
(
    SELECT
        c.customer_state,

        COUNT(
            DISTINCT o.order_id
        ) AS total_orders

    FROM customers AS c

    INNER JOIN orders AS o
        ON c.customer_id = o.customer_id

    GROUP BY c.customer_state
) AS order_summary
    ON customer_summary.customer_state =
       order_summary.customer_state

LEFT JOIN
(
    SELECT
        c.customer_state,

        ROUND(
            SUM(p.payment_value),
            2
        ) AS total_payment_value

    FROM customers AS c

    INNER JOIN orders AS o
        ON c.customer_id = o.customer_id

    INNER JOIN payments AS p
        ON o.order_id = p.order_id

    GROUP BY c.customer_state
) AS payment_summary
    ON customer_summary.customer_state =
       payment_summary.customer_state

LEFT JOIN
(
    SELECT
        seller_state,

        COUNT(
            DISTINCT seller_id
        ) AS total_sellers

    FROM sellers

    WHERE seller_state IS NOT NULL

    GROUP BY seller_state
) AS seller_summary
    ON customer_summary.customer_state =
       seller_summary.seller_state

LEFT JOIN
(
    SELECT
        c.customer_state,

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
        ) AS on_time_percentage

    FROM customers AS c

    INNER JOIN orders AS o
        ON c.customer_id = o.customer_id

    WHERE o.order_status = 'delivered'
      AND o.order_purchase_timestamp IS NOT NULL
      AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_estimated_delivery_date IS NOT NULL

    GROUP BY c.customer_state
) AS delivery_summary
    ON customer_summary.customer_state =
       delivery_summary.customer_state

ORDER BY customer_summary.total_customers DESC;
"""


# ==========================================================
# Load Data from MySQL
# ==========================================================

with st.spinner("Loading geographic analysis data..."):

    geographic_kpi_df = load_query(
        geographic_kpi_query
    )

    customers_by_state_df = load_query(
        customers_by_state_query
    )

    orders_by_state_df = load_query(
        orders_by_state_query
    )

    payment_by_state_df = load_query(
        payment_by_state_query
    )

    top_customer_cities_df = load_query(
        top_customer_cities_query
    )

    sellers_by_state_df = load_query(
        sellers_by_state_query
    )

    customer_seller_comparison_df = load_query(
        customer_seller_comparison_query
    )

    delivery_by_state_df = load_query(
        delivery_by_state_query
    )

    monthly_state_orders_df = load_query(
        monthly_state_orders_query
    )

    customer_map_df = load_query(
        customer_map_query
    )

    geographic_summary_df = load_query(
        geographic_summary_query
    )


# ==========================================================
# Validate KPI Data
# ==========================================================

if geographic_kpi_df.empty:
    st.warning(
        "No geographic information was returned from the database."
    )
    st.stop()


# ==========================================================
# Extract KPI Values
# ==========================================================

geographic_kpis = geographic_kpi_df.iloc[0]

customer_states = (
    geographic_kpis["customer_states"]
    if pd.notna(geographic_kpis["customer_states"])
    else 0
)

customer_cities = (
    geographic_kpis["customer_cities"]
    if pd.notna(geographic_kpis["customer_cities"])
    else 0
)

unique_customers = (
    geographic_kpis["unique_customers"]
    if pd.notna(geographic_kpis["unique_customers"])
    else 0
)

seller_states = (
    geographic_kpis["seller_states"]
    if pd.notna(geographic_kpis["seller_states"])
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
        label="Customer States",
        value=f"{int(customer_states):,}",
    )

with kpi_column_2:
    st.metric(
        label="Customer Cities",
        value=f"{int(customer_cities):,}",
    )

with kpi_column_3:
    st.metric(
        label="Unique Customers",
        value=f"{int(unique_customers):,}",
    )

with kpi_column_4:
    st.metric(
        label="Seller States",
        value=f"{int(seller_states):,}",
    )


st.divider()


# ==========================================================
# First Chart Row
# Customers and Orders by State
# ==========================================================

chart_column_1, chart_column_2 = st.columns(2)


# ----------------------------------------------------------
# Customers by State
# ----------------------------------------------------------

with chart_column_1:
    st.subheader("Customers by State")

    if not customers_by_state_df.empty:

        customer_state_chart_df = (
            customers_by_state_df
            .head(15)
            .sort_values(
                by="total_customers",
                ascending=True,
            )
        )

        customers_by_state_figure = px.bar(
            customer_state_chart_df,
            x="total_customers",
            y="customer_state",
            orientation="h",
            text="total_customers",
            labels={
                "customer_state": "Customer State",
                "total_customers": "Unique Customers",
            },
        )

        customers_by_state_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        customers_by_state_figure.update_layout(
            xaxis_title="Number of Unique Customers",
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
            customers_by_state_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No customer-state information is available."
        )


# ----------------------------------------------------------
# Orders by State
# ----------------------------------------------------------

with chart_column_2:
    st.subheader("Orders by Customer State")

    if not orders_by_state_df.empty:

        order_state_chart_df = (
            orders_by_state_df
            .head(15)
            .sort_values(
                by="total_orders",
                ascending=True,
            )
        )

        orders_by_state_figure = px.bar(
            order_state_chart_df,
            x="total_orders",
            y="customer_state",
            orientation="h",
            text="total_orders",
            labels={
                "customer_state": "Customer State",
                "total_orders": "Total Orders",
            },
        )

        orders_by_state_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        orders_by_state_figure.update_layout(
            xaxis_title="Number of Orders",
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
            orders_by_state_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No order-by-state information is available."
        )


# ==========================================================
# Second Chart Row
# Payment Value by State and Top Cities
# ==========================================================

chart_column_3, chart_column_4 = st.columns(2)


# ----------------------------------------------------------
# Payment Value by Customer State
# ----------------------------------------------------------

with chart_column_3:
    st.subheader("Payment Value by Customer State")

    if not payment_by_state_df.empty:

        payment_state_chart_df = (
            payment_by_state_df
            .head(15)
            .sort_values(
                by="total_payment_value",
                ascending=True,
            )
        )

        payment_by_state_figure = px.bar(
            payment_state_chart_df,
            x="total_payment_value",
            y="customer_state",
            orientation="h",
            text="total_payment_value",
            labels={
                "customer_state": "Customer State",
                "total_payment_value": "Payment Value (R$)",
            },
        )

        payment_by_state_figure.update_traces(
            texttemplate="R$ %{text:,.0f}",
            textposition="outside",
        )

        payment_by_state_figure.update_layout(
            xaxis_title="Total Payment Value (R$)",
            yaxis_title="Customer State",
            showlegend=False,
            margin=dict(
                l=20,
                r=50,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            payment_by_state_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No payment-by-state information is available."
        )


# ----------------------------------------------------------
# Top Customer Cities by Orders
# ----------------------------------------------------------

with chart_column_4:
    st.subheader("Top Customer Cities by Orders")

    if not top_customer_cities_df.empty:

        city_chart_df = top_customer_cities_df.copy()

        city_chart_df["city_state"] = (
            city_chart_df["customer_city"].str.title()
            + ", "
            + city_chart_df["customer_state"]
        )

        city_chart_df = city_chart_df.sort_values(
            by="total_orders",
            ascending=True,
        )

        top_cities_figure = px.bar(
            city_chart_df,
            x="total_orders",
            y="city_state",
            orientation="h",
            text="total_orders",
            labels={
                "city_state": "Customer City",
                "total_orders": "Total Orders",
            },
        )

        top_cities_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        top_cities_figure.update_layout(
            xaxis_title="Number of Orders",
            yaxis_title="Customer City",
            showlegend=False,
            margin=dict(
                l=20,
                r=40,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            top_cities_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No city-level order information is available."
        )


# ==========================================================
# Third Chart Row
# Sellers by State and Customer-Seller Comparison
# ==========================================================

chart_column_5, chart_column_6 = st.columns(2)


# ----------------------------------------------------------
# Sellers by State
# ----------------------------------------------------------

with chart_column_5:
    st.subheader("Seller Distribution by State")

    if not sellers_by_state_df.empty:

        seller_state_chart_df = (
            sellers_by_state_df
            .head(15)
            .sort_values(
                by="total_sellers",
                ascending=True,
            )
        )

        sellers_by_state_figure = px.bar(
            seller_state_chart_df,
            x="total_sellers",
            y="seller_state",
            orientation="h",
            text="total_sellers",
            labels={
                "seller_state": "Seller State",
                "total_sellers": "Total Sellers",
            },
        )

        sellers_by_state_figure.update_traces(
            texttemplate="%{text:,}",
            textposition="outside",
        )

        sellers_by_state_figure.update_layout(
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
            sellers_by_state_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No seller-state information is available."
        )


# ----------------------------------------------------------
# Customer and Seller State Comparison
# ----------------------------------------------------------

with chart_column_6:
    st.subheader("Customers and Sellers by State")

    if not customer_seller_comparison_df.empty:

        comparison_chart_df = (
            customer_seller_comparison_df
            .head(15)
            .melt(
                id_vars="state",
                value_vars=[
                    "total_customers",
                    "total_sellers",
                ],
                var_name="location_type",
                value_name="total_count",
            )
        )

        comparison_chart_df["location_type"] = (
            comparison_chart_df["location_type"]
            .replace(
                {
                    "total_customers": "Customers",
                    "total_sellers": "Sellers",
                }
            )
        )

        comparison_figure = px.bar(
            comparison_chart_df,
            x="state",
            y="total_count",
            color="location_type",
            barmode="group",
            labels={
                "state": "State",
                "total_count": "Total Count",
                "location_type": "Location Type",
            },
        )

        comparison_figure.update_layout(
            xaxis_title="State",
            yaxis_title="Number of Customers or Sellers",
            legend_title="Location Type",
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            comparison_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No customer-seller comparison data is available."
        )


# ==========================================================
# Fourth Chart Row
# Delivery Performance and Monthly State Orders
# ==========================================================

chart_column_7, chart_column_8 = st.columns(2)


# ----------------------------------------------------------
# Average Delivery Time by State
# ----------------------------------------------------------

with chart_column_7:
    st.subheader("Average Delivery Time by State")

    if not delivery_by_state_df.empty:

        delivery_state_chart_df = (
            delivery_by_state_df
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

        delivery_state_figure = px.bar(
            delivery_state_chart_df,
            x="average_delivery_days",
            y="customer_state",
            orientation="h",
            text="average_delivery_days",
            labels={
                "customer_state": "Customer State",
                "average_delivery_days": "Average Delivery Days",
            },
        )

        delivery_state_figure.update_traces(
            texttemplate="%{text:.2f}",
            textposition="outside",
        )

        delivery_state_figure.update_layout(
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
            delivery_state_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No state delivery information is available."
        )


# ----------------------------------------------------------
# Monthly Orders for Top Five States
# ----------------------------------------------------------

with chart_column_8:
    st.subheader("Monthly Orders for Top Customer States")

    if not monthly_state_orders_df.empty:

        monthly_state_orders_df["order_month"] = pd.to_datetime(
            monthly_state_orders_df["order_month"],
            format="%Y-%m",
            errors="coerce",
        )

        monthly_state_orders_df = (
            monthly_state_orders_df
            .dropna(subset=["order_month"])
            .sort_values(by="order_month")
        )

        monthly_state_figure = px.line(
            monthly_state_orders_df,
            x="order_month",
            y="total_orders",
            color="customer_state",
            markers=True,
            labels={
                "order_month": "Order Month",
                "total_orders": "Total Orders",
                "customer_state": "Customer State",
            },
        )

        monthly_state_figure.update_layout(
            xaxis_title="Order Month",
            yaxis_title="Number of Orders",
            legend_title="Customer State",
            margin=dict(
                l=20,
                r=20,
                t=20,
                b=20,
            ),
        )

        st.plotly_chart(
            monthly_state_figure,
            use_container_width=True,
        )

    else:
        st.info(
            "No monthly state-order information is available."
        )


# ==========================================================
# Customer Distribution Map
# ==========================================================

st.subheader("Customer Distribution Across Brazil")

if not customer_map_df.empty:

    map_df = customer_map_df.copy()

    coordinate_columns = [
        "latitude",
        "longitude",
        "total_customers",
        "total_orders",
    ]

    for column_name in coordinate_columns:
        map_df[column_name] = pd.to_numeric(
            map_df[column_name],
            errors="coerce",
        )

    map_df = map_df.dropna(
        subset=[
            "latitude",
            "longitude",
            "total_customers",
        ]
    )

    customer_map_figure = px.scatter_geo(
        map_df,
        lat="latitude",
        lon="longitude",
        size="total_customers",
        hover_name="customer_state",
        hover_data={
            "latitude": False,
            "longitude": False,
            "total_customers": ":,",
            "total_orders": ":,",
        },
        projection="natural earth",
        labels={
            "total_customers": "Customers",
            "total_orders": "Orders",
        },
    )

    customer_map_figure.update_geos(
        scope="south america",
        showland=True,
        showcountries=True,
        showcoastlines=True,
        fitbounds="locations",
    )

    customer_map_figure.update_layout(
        height=600,
        margin=dict(
            l=0,
            r=0,
            t=20,
            b=0,
        ),
    )

    st.plotly_chart(
        customer_map_figure,
        use_container_width=True,
    )

else:
    st.info(
        "No geographic coordinate data is available."
    )


st.divider()


# ==========================================================
# Geographic State Summary Table
# ==========================================================

st.subheader("Geographic State Summary")

if not geographic_summary_df.empty:

    formatted_geographic_summary_df = (
        geographic_summary_df.copy()
    )

    integer_columns = [
        "total_customers",
        "total_customer_cities",
        "total_orders",
        "total_sellers",
    ]

    for column_name in integer_columns:
        formatted_geographic_summary_df[column_name] = (
            formatted_geographic_summary_df[column_name]
            .fillna(0)
            .astype(int)
        )

    formatted_geographic_summary_df[
        "total_payment_value"
    ] = (
        formatted_geographic_summary_df[
            "total_payment_value"
        ]
        .fillna(0)
        .map(lambda value: f"R$ {value:,.2f}")
    )

    formatted_geographic_summary_df[
        "average_delivery_days"
    ] = (
        formatted_geographic_summary_df[
            "average_delivery_days"
        ]
        .fillna(0)
        .map(lambda value: f"{value:.2f}")
    )

    formatted_geographic_summary_df[
        "on_time_percentage"
    ] = (
        formatted_geographic_summary_df[
            "on_time_percentage"
        ]
        .fillna(0)
        .map(lambda value: f"{value:.2f}%")
    )

    formatted_geographic_summary_df = (
        formatted_geographic_summary_df.rename(
            columns={
                "customer_state": "State",
                "total_customers": "Customers",
                "total_customer_cities": "Customer Cities",
                "total_orders": "Orders",
                "total_payment_value": "Payment Value",
                "total_sellers": "Sellers",
                "average_delivery_days": "Average Delivery Days",
                "on_time_percentage": "On-Time Delivery Rate",
            }
        )
    )

    st.dataframe(
        formatted_geographic_summary_df,
        use_container_width=True,
        hide_index=True,
        height=500,
    )

else:
    st.info(
        "No geographic summary information is available."
    )


st.divider()


# ==========================================================
# Automatically Generated Geographic Insights
# ==========================================================

st.subheader("Key Geographic Insights")

geographic_insights = []


# ----------------------------------------------------------
# State with Most Customers
# ----------------------------------------------------------

if not customers_by_state_df.empty:

    top_customer_state_row = customers_by_state_df.iloc[0]

    top_customer_state = top_customer_state_row[
        "customer_state"
    ]

    top_customer_count = int(
        top_customer_state_row["total_customers"]
    )

    geographic_insights.append(
        f"**{top_customer_state}** has the largest customer base, "
        f"with approximately **{top_customer_count:,} unique customers**."
    )


# ----------------------------------------------------------
# State with Most Orders
# ----------------------------------------------------------

if not orders_by_state_df.empty:

    top_order_state_row = orders_by_state_df.iloc[0]

    top_order_state = top_order_state_row[
        "customer_state"
    ]

    top_state_orders = int(
        top_order_state_row["total_orders"]
    )

    geographic_insights.append(
        f"**{top_order_state}** generated the highest number of "
        f"orders, with approximately **{top_state_orders:,} orders**."
    )


# ----------------------------------------------------------
# State with Highest Payment Value
# ----------------------------------------------------------

if not payment_by_state_df.empty:

    top_payment_state_row = payment_by_state_df.iloc[0]

    top_payment_state = top_payment_state_row[
        "customer_state"
    ]

    top_state_payment_value = float(
        top_payment_state_row["total_payment_value"]
    )

    geographic_insights.append(
        f"**{top_payment_state}** generated the highest total "
        f"payment value at approximately "
        f"**R$ {top_state_payment_value:,.2f}**."
    )


# ----------------------------------------------------------
# City with Most Orders
# ----------------------------------------------------------

if not top_customer_cities_df.empty:

    top_city_row = top_customer_cities_df.iloc[0]

    top_customer_city = str(
        top_city_row["customer_city"]
    ).title()

    top_city_state = top_city_row[
        "customer_state"
    ]

    top_city_orders = int(
        top_city_row["total_orders"]
    )

    geographic_insights.append(
        f"**{top_customer_city}, {top_city_state}** is the leading "
        f"customer city, with approximately "
        f"**{top_city_orders:,} orders**."
    )


# ----------------------------------------------------------
# State with Most Sellers
# ----------------------------------------------------------

if not sellers_by_state_df.empty:

    top_seller_state_row = sellers_by_state_df.iloc[0]

    top_seller_state = top_seller_state_row[
        "seller_state"
    ]

    top_seller_count = int(
        top_seller_state_row["total_sellers"]
    )

    geographic_insights.append(
        f"**{top_seller_state}** has the largest seller presence, "
        f"with approximately **{top_seller_count:,} sellers**."
    )


# ----------------------------------------------------------
# Fastest Delivery State
# ----------------------------------------------------------

if not delivery_by_state_df.empty:

    fastest_state_row = (
        delivery_by_state_df
        .sort_values(
            by="average_delivery_days",
            ascending=True,
        )
        .iloc[0]
    )

    fastest_state = fastest_state_row[
        "customer_state"
    ]

    fastest_delivery_days = float(
        fastest_state_row["average_delivery_days"]
    )

    geographic_insights.append(
        f"**{fastest_state}** had the shortest average delivery "
        f"time at approximately **{fastest_delivery_days:.2f} days**."
    )


# ----------------------------------------------------------
# Slowest Delivery State
# ----------------------------------------------------------

if not delivery_by_state_df.empty:

    slowest_state_row = (
        delivery_by_state_df
        .sort_values(
            by="average_delivery_days",
            ascending=False,
        )
        .iloc[0]
    )

    slowest_state = slowest_state_row[
        "customer_state"
    ]

    slowest_delivery_days = float(
        slowest_state_row["average_delivery_days"]
    )

    geographic_insights.append(
        f"**{slowest_state}** had the longest average delivery "
        f"time at approximately **{slowest_delivery_days:.2f} days**."
    )


# ----------------------------------------------------------
# Display Geographic Insights
# ----------------------------------------------------------

if geographic_insights:

    for insight in geographic_insights:
        st.markdown(f"- {insight}")

else:
    st.info(
        "Geographic insights could not be generated because the "
        "required information is unavailable."
    )