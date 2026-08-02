-- ==========================================================
-- Order Analysis
-- ==========================================================

USE olist_ecommerce;

-- ==========================================================
-- ORDER OVERVIEW
-- ==========================================================

-- Question 1: How many total orders are in the dataset?

SELECT
    COUNT(*) AS total_orders
FROM orders;

-- Question 2: How many unique customers placed orders?

SELECT
    COUNT(DISTINCT c.customer_unique_id) AS unique_customers
FROM orders o
JOIN customers c
    ON o.customer_id = c.customer_id;


-- Question 3: How many orders belong to each order status?

SELECT
    order_status,
    COUNT(*) AS total_orders
FROM orders
GROUP BY order_status
ORDER BY total_orders DESC;


-- Question 4: What percentage of orders belongs to each status?

SELECT
    order_status,
    COUNT(*) AS total_orders,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS order_percentage
FROM orders
GROUP BY order_status
ORDER BY total_orders DESC;


-- Question 5: How many orders were delivered and cancelled?

SELECT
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
    ) AS cancelled_orders
FROM orders;


-- ==========================================================
-- TIME ANALYSIS
-- ==========================================================


-- Question 6: How many orders were placed each year?

SELECT
    YEAR(order_purchase_timestamp) AS purchase_year,
    COUNT(*) AS total_orders
FROM orders
GROUP BY YEAR(order_purchase_timestamp)
ORDER BY purchase_year;


-- Question 7: How many orders were placed each month?

SELECT
    DATE_FORMAT(
        order_purchase_timestamp,
        '%Y-%m'
    ) AS purchase_month,
    COUNT(*) AS total_orders
FROM orders
GROUP BY DATE_FORMAT(order_purchase_timestamp, '%Y-%m')
ORDER BY purchase_month;


-- Question 8: How many orders were placed on each weekday?

SELECT
    DAYNAME(order_purchase_timestamp) AS purchase_weekday,
    COUNT(*) AS total_orders
FROM orders
GROUP BY
    DAYNAME(order_purchase_timestamp),
    DAYOFWEEK(order_purchase_timestamp)
ORDER BY DAYOFWEEK(order_purchase_timestamp);


-- Question 9: How many orders were placed during each hour?

SELECT
    HOUR(order_purchase_timestamp) AS purchase_hour,
    COUNT(*) AS total_orders
FROM orders
GROUP BY HOUR(order_purchase_timestamp)
ORDER BY purchase_hour;


-- Question 10: Which month had the highest number of orders?

SELECT
    DATE_FORMAT(
        order_purchase_timestamp,
        '%Y-%m'
    ) AS peak_month,
    COUNT(*) AS total_orders
FROM orders
GROUP BY DATE_FORMAT(order_purchase_timestamp, '%Y-%m')
ORDER BY total_orders DESC
LIMIT 1;


-- Question 11: Which weekday had the highest number of orders?

SELECT
    DAYNAME(order_purchase_timestamp) AS peak_weekday,
    COUNT(*) AS total_orders
FROM orders
GROUP BY DAYNAME(order_purchase_timestamp)
ORDER BY total_orders DESC
LIMIT 1;


-- Question 12: Which hour had the highest number of orders?

SELECT
    HOUR(order_purchase_timestamp) AS peak_hour,
    COUNT(*) AS total_orders
FROM orders
GROUP BY HOUR(order_purchase_timestamp)
ORDER BY total_orders DESC
LIMIT 1;


-- ==========================================================
-- CUSTOMER ORDER BEHAVIOUR
-- ==========================================================


-- Question 13: What is the average number of orders per
-- unique customer?

SELECT
    ROUND(AVG(customer_order_count), 2)
        AS average_orders_per_customer
FROM (
    SELECT
        c.customer_unique_id,
        COUNT(o.order_id) AS customer_order_count
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
) AS customer_orders;


-- Question 14: Which customers placed the most orders?

SELECT
    c.customer_unique_id,
    COUNT(o.order_id) AS total_orders
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_unique_id
ORDER BY total_orders DESC
LIMIT 20;


-- Question 15: Which customers placed more than one order?

SELECT
    c.customer_unique_id,
    COUNT(o.order_id) AS total_orders
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_unique_id
HAVING COUNT(o.order_id) > 1
ORDER BY total_orders DESC;


-- Question 16: How many repeat customers are there?

SELECT
    COUNT(*) AS repeat_customers
FROM (
    SELECT
        c.customer_unique_id
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
    HAVING COUNT(o.order_id) > 1
) AS repeat_customer_list;


-- Question 17: How many customers placed exactly one order?

SELECT
    COUNT(*) AS single_order_customers
FROM (
    SELECT
        c.customer_unique_id
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
    HAVING COUNT(o.order_id) = 1
) AS single_order_customer_list;


-- ==========================================================
-- DELIVERY ANALYSIS
-- ==========================================================


-- Question 18: What is the average delivery time in days?
-- Delivery time:
-- purchase date to customer delivery date.

SELECT
    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                order_purchase_timestamp,
                order_delivered_customer_date
            )
        ) / 24,
        2
    ) AS average_delivery_days
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL;


-- Question 19: What is the average order approval time
-- in hours?

SELECT
    ROUND(
        AVG(
            TIMESTAMPDIFF(
                MINUTE,
                order_purchase_timestamp,
                order_approved_at
            )
        ) / 60,
        2
    ) AS average_approval_hours
FROM orders
WHERE order_approved_at IS NOT NULL;


-- Question 20: What is the average time between approval
-- and carrier handoff?

SELECT
    ROUND(
        AVG(
            TIMESTAMPDIFF(
                MINUTE,
                order_approved_at,
                order_delivered_carrier_date
            )
        ) / 60,
        2
    ) AS average_handoff_hours
FROM orders
WHERE order_approved_at IS NOT NULL
  AND order_delivered_carrier_date IS NOT NULL;


-- Question 21: How many orders were delivered late?

SELECT
    COUNT(*) AS delayed_orders
FROM orders
WHERE order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL
  AND order_delivered_customer_date
      > order_estimated_delivery_date;


-- Question 22: Which orders had the fastest delivery?

SELECT
    order_id,
    order_purchase_timestamp,
    order_delivered_customer_date,
    ROUND(
        TIMESTAMPDIFF(
            HOUR,
            order_purchase_timestamp,
            order_delivered_customer_date
        ) / 24,
        2
    ) AS delivery_days
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
ORDER BY delivery_days
LIMIT 20;


-- ==========================================================
-- ORDER TRENDS
-- ==========================================================


-- Question 23: What was the monthly order growth rate?

WITH monthly_orders AS (
    SELECT
        DATE_FORMAT(
            order_purchase_timestamp,
            '%Y-%m'
        ) AS purchase_month,
        COUNT(*) AS total_orders
    FROM orders
    GROUP BY DATE_FORMAT(order_purchase_timestamp, '%Y-%m')
),

monthly_comparison AS (
    SELECT
        purchase_month,
        total_orders,
        LAG(total_orders) OVER (
            ORDER BY purchase_month
        ) AS previous_month_orders
    FROM monthly_orders
)

SELECT
    purchase_month,
    total_orders,
    previous_month_orders,

    total_orders - previous_month_orders
        AS order_difference,

    ROUND(
        (
            total_orders - previous_month_orders
        ) * 100.0
        / NULLIF(previous_month_orders, 0),
        2
    ) AS monthly_growth_percentage
FROM monthly_comparison
ORDER BY purchase_month;


-- Question 24: What is the running total of orders
-- over time?

WITH monthly_orders AS (
    SELECT
        DATE_FORMAT(
            order_purchase_timestamp,
            '%Y-%m'
        ) AS purchase_month,
        COUNT(*) AS total_orders
    FROM orders
    GROUP BY DATE_FORMAT(order_purchase_timestamp, '%Y-%m')
)

SELECT
    purchase_month,
    total_orders,

    SUM(total_orders) OVER (
        ORDER BY purchase_month
    ) AS running_total_orders
FROM monthly_orders
ORDER BY purchase_month;


-- Question 25: Compare each month's orders with the
-- previous month's orders.

WITH monthly_orders AS (
    SELECT
        DATE_FORMAT(
            order_purchase_timestamp,
            '%Y-%m'
        ) AS purchase_month,
        COUNT(*) AS current_month_orders
    FROM orders
    GROUP BY DATE_FORMAT(order_purchase_timestamp, '%Y-%m')
)

SELECT
    purchase_month,
    current_month_orders,

    LAG(current_month_orders) OVER (
        ORDER BY purchase_month
    ) AS previous_month_orders,

    current_month_orders
    - LAG(current_month_orders) OVER (
        ORDER BY purchase_month
    ) AS change_in_orders
FROM monthly_orders
ORDER BY purchase_month;