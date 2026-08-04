-- ==========================================================
-- Geographic Analysis
-- ==========================================================

USE olist_ecommerce;

-- ==========================================================
-- CUSTOMER AND SELLER DISTRIBUTION
-- ==========================================================

-- Question 1: How many unique customers are in each state?

SELECT
    customer_state,
    COUNT(DISTINCT customer_unique_id) AS total_customers
FROM customers
GROUP BY customer_state
ORDER BY total_customers DESC;


-- Question 2: What percentage of customers comes from
-- each state?

SELECT
    customer_state,
    COUNT(DISTINCT customer_unique_id) AS total_customers,
    ROUND(
        COUNT(DISTINCT customer_unique_id) * 100.0
        / SUM(COUNT(DISTINCT customer_unique_id)) OVER (),
        2
    ) AS customer_percentage
FROM customers
GROUP BY customer_state
ORDER BY total_customers DESC;


-- Question 3: How many sellers are located in each state?

SELECT
    seller_state,
    COUNT(DISTINCT seller_id) AS total_sellers
FROM sellers
GROUP BY seller_state
ORDER BY total_sellers DESC;


-- Question 4: Which cities contain the most customers?

SELECT
    customer_city,
    customer_state,
    COUNT(DISTINCT customer_unique_id) AS total_customers
FROM customers
GROUP BY customer_city, customer_state
ORDER BY total_customers DESC
LIMIT 20;


-- Question 5: Which cities contain the most sellers?

SELECT
    seller_city,
    seller_state,
    COUNT(DISTINCT seller_id) AS total_sellers
FROM sellers
GROUP BY seller_city, seller_state
ORDER BY total_sellers DESC
LIMIT 20;


-- ==========================================================
-- ORDER AND PAYMENT VALUE BY LOCATION
-- ==========================================================

-- Question 6: How many orders came from each customer state?

SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS total_orders
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_state
ORDER BY total_orders DESC;


-- Question 7: What is the total payment value generated
-- by each customer state?

SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(p.payment_value), 2) AS total_payment_value
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN payments p
    ON o.order_id = p.order_id
GROUP BY c.customer_state
ORDER BY total_payment_value DESC;


-- Question 8: What percentage of total payment value came
-- from each customer state?

SELECT
    c.customer_state,
    ROUND(SUM(p.payment_value), 2) AS total_payment_value,
    ROUND(
        SUM(p.payment_value) * 100.0
        / SUM(SUM(p.payment_value)) OVER (),
        2
    ) AS payment_value_percentage
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN payments p
    ON o.order_id = p.order_id
GROUP BY c.customer_state
ORDER BY total_payment_value DESC;


-- Question 9: Which customer cities generated the highest
-- payment value?

SELECT
    c.customer_city,
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(p.payment_value), 2) AS total_payment_value
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN payments p
    ON o.order_id = p.order_id
GROUP BY c.customer_city, c.customer_state
ORDER BY total_payment_value DESC
LIMIT 20;


-- Question 10: What is the average order payment value
-- by customer state?

WITH order_payments AS (
    SELECT
        c.customer_state,
        o.order_id,
        SUM(p.payment_value) AS order_payment_value
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY c.customer_state, o.order_id
)

SELECT
    customer_state,
    COUNT(*) AS total_orders,
    ROUND(AVG(order_payment_value), 2)
        AS average_order_payment
FROM order_payments
GROUP BY customer_state
ORDER BY average_order_payment DESC;


-- ==========================================================
-- DELIVERY AND SATISFACTION BY LOCATION
-- ==========================================================


-- Question 11: What is the average delivery time by
-- customer state?

SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS delivered_orders,
    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                o.order_purchase_timestamp,
                o.order_delivered_customer_date
            )
        ) / 24,
        2
    ) AS average_delivery_days
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
WHERE o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
ORDER BY average_delivery_days DESC;


-- Question 12: What is the late-delivery percentage
-- by customer state?

SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS delivered_orders,

    COUNT(
        DISTINCT CASE
            WHEN o.order_delivered_customer_date
                 > o.order_estimated_delivery_date
            THEN o.order_id
        END
    ) AS late_orders,

    ROUND(
        COUNT(
            DISTINCT CASE
                WHEN o.order_delivered_customer_date
                     > o.order_estimated_delivery_date
                THEN o.order_id
            END
        ) * 100.0
        / COUNT(DISTINCT o.order_id),
        2
    ) AS late_delivery_percentage

FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id

WHERE o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL

GROUP BY c.customer_state
ORDER BY late_delivery_percentage DESC;


-- Question 13: What is the average review score by
-- customer state?

SELECT
    c.customer_state,
    COUNT(DISTINCT r.review_id) AS total_reviews,
    ROUND(AVG(r.review_score), 2)
        AS average_review_score
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN reviews r
    ON o.order_id = r.order_id
GROUP BY c.customer_state
ORDER BY average_review_score DESC;


-- Question 14: What is the cancellation rate by state?

SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS total_orders,

    COUNT(
        DISTINCT CASE
            WHEN o.order_status = 'canceled'
            THEN o.order_id
        END
    ) AS canceled_orders,

    ROUND(
        COUNT(
            DISTINCT CASE
                WHEN o.order_status = 'canceled'
                THEN o.order_id
            END
        ) * 100.0
        / COUNT(DISTINCT o.order_id),
        2
    ) AS cancellation_rate

FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_state
ORDER BY cancellation_rate DESC;