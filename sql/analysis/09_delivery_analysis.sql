
-- ===============================================================
-- DELIVERY ANALYSIS
-- ===============================================================

USE olist_ecommerce;
-- ===============================================================
-- Question 1: Total Delivered Orders
-- ===============================================================

SELECT
    COUNT(*) AS delivered_orders
FROM orders
WHERE order_status = 'delivered';

-- ===============================================================
-- Question 2: Average Delivery Time
-- Purchase → Customer Delivery
-- ===============================================================

SELECT
    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_customer_date,
                order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days
FROM orders
WHERE order_delivered_customer_date IS NOT NULL;

-- ===============================================================
-- Question 3: Average Approval Time
-- Purchase → Approval
-- ===============================================================

SELECT
    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                order_purchase_timestamp,
                order_approved_at
            )
        ),
        2
    ) AS average_approval_hours
FROM orders
WHERE order_approved_at IS NOT NULL;

-- ===============================================================
-- Question 4: Average Shipping Preparation Time
-- Approval → Carrier Pickup
-- ===============================================================

SELECT
    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_carrier_date,
                order_approved_at
            )
        ),
        2
    ) AS average_shipping_days
FROM orders
WHERE order_delivered_carrier_date IS NOT NULL;

-- ===============================================================
-- Question 5: Average Carrier Transit Time
-- Carrier Pickup → Customer Delivery
-- ===============================================================

SELECT
    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_customer_date,
                order_delivered_carrier_date
            )
        ),
        2
    ) AS average_transit_days
FROM orders
WHERE order_delivered_customer_date IS NOT NULL;

-- ===============================================================
-- Question 6: Total Late Deliveries
-- ===============================================================

SELECT
    COUNT(*) AS late_deliveries
FROM orders
WHERE order_delivered_customer_date >
      order_estimated_delivery_date;

-- ===============================================================
-- Question 7: Percentage of Late Deliveries
-- ===============================================================

SELECT
    COUNT(*) AS late_orders,

    ROUND(
        COUNT(*) * 100.0 /
        (
            SELECT COUNT(*)
            FROM orders
            WHERE order_delivered_customer_date IS NOT NULL
        ),
        2
    ) AS late_delivery_percentage

FROM orders
WHERE order_delivered_customer_date >
      order_estimated_delivery_date;

-- ===============================================================
-- Question 8: Total Early Deliveries
-- ===============================================================

SELECT
    COUNT(*) AS early_deliveries
FROM orders
WHERE order_delivered_customer_date <
      order_estimated_delivery_date;

-- ===============================================================
-- Question 9: Average Days Delivered Early
-- ===============================================================

SELECT
    ROUND(
        AVG(
            DATEDIFF(
                order_estimated_delivery_date,
                order_delivered_customer_date
            )
        ),
        2
    ) AS average_days_early
FROM orders
WHERE order_delivered_customer_date <
      order_estimated_delivery_date;

-- ===============================================================
-- Question 10: Average Days Delivered Late
-- ===============================================================

SELECT
    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_customer_date,
                order_estimated_delivery_date
            )
        ),
        2
    ) AS average_days_late
FROM orders
WHERE order_delivered_customer_date >
      order_estimated_delivery_date;

-- ===============================================================
-- Question 11: Top 20 Most Delayed Orders
-- ===============================================================

SELECT
    order_id,
    customer_id,
    order_purchase_timestamp,
    order_estimated_delivery_date,
    order_delivered_customer_date,

    DATEDIFF(
        order_delivered_customer_date,
        order_estimated_delivery_date
    ) AS days_delayed

FROM orders

WHERE order_delivered_customer_date >
      order_estimated_delivery_date

ORDER BY days_delayed DESC

LIMIT 20;

-- ===============================================================
-- Question 12: Top 20 Fastest Deliveries
-- ===============================================================

SELECT
    order_id,
    customer_id,
    order_purchase_timestamp,
    order_delivered_customer_date,

    DATEDIFF(
        order_delivered_customer_date,
        order_purchase_timestamp
    ) AS delivery_days

FROM orders

WHERE order_delivered_customer_date IS NOT NULL

ORDER BY delivery_days

LIMIT 20;

-- ===============================================================
-- Question 13: Monthly Delivery Performance
-- ===============================================================

SELECT

    YEAR(order_purchase_timestamp) AS year,

    MONTH(order_purchase_timestamp) AS month,

    COUNT(*) AS total_orders,

    ROUND(
        AVG(
            DATEDIFF(
                order_delivered_customer_date,
                order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days

FROM orders

WHERE order_delivered_customer_date IS NOT NULL

GROUP BY
    YEAR(order_purchase_timestamp),
    MONTH(order_purchase_timestamp)

ORDER BY
    year,
    month;

-- ===============================================================
-- Question 14: Delivery Performance by Customer State
-- ===============================================================
SELECT

    c.customer_state,

    COUNT(*) AS delivered_orders,

    ROUND(
        AVG(
            DATEDIFF(
                o.order_delivered_customer_date,
                o.order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days

FROM orders o

JOIN customers c
    ON o.customer_id = c.customer_id

WHERE o.order_delivered_customer_date IS NOT NULL

GROUP BY c.customer_state

ORDER BY average_delivery_days;

-- ===============================================================
-- Question 15: Delivery Performance by Seller
-- ===============================================================

SELECT

    s.seller_id,

    COUNT(DISTINCT o.order_id) AS delivered_orders,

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
        AVG(
            CASE
                WHEN o.order_delivered_customer_date >
                     o.order_estimated_delivery_date
                THEN 1
                ELSE 0
            END
        ) * 100,
        2
    ) AS late_delivery_percentage

FROM sellers s

JOIN order_items oi
    ON s.seller_id = oi.seller_id

JOIN orders o
    ON oi.order_id = o.order_id

WHERE o.order_delivered_customer_date IS NOT NULL

GROUP BY s.seller_id

ORDER BY delivered_orders DESC;

-- ===============================================================
-- Question 16: Delivery Performance by Product Category
-- ===============================================================

SELECT

    ct.product_category_name_english,

    COUNT(*) AS total_items,

    ROUND(
        AVG(
            DATEDIFF(
                o.order_delivered_customer_date,
                o.order_purchase_timestamp
            )
        ),
        2
    ) AS average_delivery_days

FROM order_items oi

JOIN orders o
    ON oi.order_id = o.order_id

JOIN products p
    ON oi.product_id = p.product_id

LEFT JOIN category_translation ct
    ON p.product_category_name =
       ct.product_category_name

WHERE o.order_delivered_customer_date IS NOT NULL

GROUP BY
    ct.product_category_name_english

ORDER BY average_delivery_days;

-- ===============================================================
-- Question 17: Monthly Late Delivery Trend
-- ===============================================================

SELECT

    YEAR(order_purchase_timestamp) AS year,

    MONTH(order_purchase_timestamp) AS month,

    COUNT(*) AS delivered_orders,

    SUM(
        CASE
            WHEN order_delivered_customer_date >
                 order_estimated_delivery_date
            THEN 1
            ELSE 0
        END
    ) AS late_orders,

    ROUND(
        SUM(
            CASE
                WHEN order_delivered_customer_date >
                     order_estimated_delivery_date
                THEN 1
                ELSE 0
            END
        ) * 100.0 /
        COUNT(*),
        2
    ) AS late_delivery_percentage

FROM orders

WHERE order_delivered_customer_date IS NOT NULL

GROUP BY
    YEAR(order_purchase_timestamp),
    MONTH(order_purchase_timestamp)

ORDER BY
    year,
    month;