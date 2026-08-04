-- ==========================================================
-- Customer Segmentation and RFM Analysis
-- ==========================================================

USE olist_ecommerce;

-- ==========================================================
-- CUSTOMER VALUE
-- ==========================================================


-- Question 1: What is the lifetime payment value of each
-- unique customer?

SELECT
    c.customer_unique_id,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(p.payment_value), 2)
        AS lifetime_payment_value
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN payments p
    ON o.order_id = p.order_id
GROUP BY c.customer_unique_id
ORDER BY lifetime_payment_value DESC;


-- Question 2: Who are the top 100 customers by lifetime
-- payment value?

SELECT
    c.customer_unique_id,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(SUM(p.payment_value), 2)
        AS lifetime_payment_value
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN payments p
    ON o.order_id = p.order_id
GROUP BY c.customer_unique_id
ORDER BY lifetime_payment_value DESC
LIMIT 100;


-- Question 3: What is the average payment value per
-- customer?

SELECT
    ROUND(AVG(customer_total), 2)
        AS average_payment_per_customer
FROM (
    SELECT
        c.customer_unique_id,
        SUM(p.payment_value) AS customer_total
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY c.customer_unique_id
) AS customer_spending;


-- Question 4: What is the average order payment value
-- for each customer?

WITH order_payments AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        SUM(p.payment_value) AS order_payment_value
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY c.customer_unique_id, o.order_id
)

SELECT
    customer_unique_id,
    COUNT(*) AS total_orders,
    ROUND(AVG(order_payment_value), 2)
        AS average_order_payment
FROM order_payments
GROUP BY customer_unique_id
ORDER BY average_order_payment DESC;


-- ==========================================================
-- PURCHASE FREQUENCY
-- ==========================================================


-- Question 5: How many customers are single-order versus
-- repeat customers?

WITH customer_orders AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS total_orders
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)

SELECT
    CASE
        WHEN total_orders = 1 THEN 'Single-order Customer'
        ELSE 'Repeat Customer'
    END AS customer_type,

    COUNT(*) AS total_customers,

    ROUND(
        COUNT(*) * 100.0
        / SUM(COUNT(*)) OVER (),
        2
    ) AS customer_percentage

FROM customer_orders
GROUP BY customer_type;


-- Question 6: What is the customer distribution by
-- purchase frequency?

WITH customer_orders AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS total_orders
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)

SELECT
    total_orders,
    COUNT(*) AS total_customers
FROM customer_orders
GROUP BY total_orders
ORDER BY total_orders;


-- ==========================================================
-- CUSTOMER VALUE SEGMENTS
-- ==========================================================


-- Question 7: Segment customers into low, medium and
-- high-value groups using customer spending percentiles.

WITH customer_spending AS (
    SELECT
        c.customer_unique_id,
        COUNT(DISTINCT o.order_id) AS total_orders,
        SUM(p.payment_value) AS total_spent
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY c.customer_unique_id
),

ranked_customers AS (
    SELECT
        customer_unique_id,
        total_orders,
        total_spent,

        NTILE(3) OVER (
            ORDER BY total_spent
        ) AS value_group

    FROM customer_spending
)

SELECT
    customer_unique_id,
    total_orders,
    ROUND(total_spent, 2) AS total_spent,

    CASE
        WHEN value_group = 1 THEN 'Low Value'
        WHEN value_group = 2 THEN 'Medium Value'
        WHEN value_group = 3 THEN 'High Value'
    END AS customer_segment

FROM ranked_customers
ORDER BY total_spent DESC;


-- Question 8: Summarize customer value segments.

WITH customer_spending AS (
    SELECT
        c.customer_unique_id,
        SUM(p.payment_value) AS total_spent
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY c.customer_unique_id
),

ranked_customers AS (
    SELECT
        customer_unique_id,
        total_spent,
        NTILE(3) OVER (
            ORDER BY total_spent
        ) AS value_group
    FROM customer_spending
)

SELECT
    CASE
        WHEN value_group = 1 THEN 'Low Value'
        WHEN value_group = 2 THEN 'Medium Value'
        WHEN value_group = 3 THEN 'High Value'
    END AS customer_segment,

    COUNT(*) AS total_customers,
    ROUND(SUM(total_spent), 2) AS segment_payment_value,
    ROUND(AVG(total_spent), 2) AS average_customer_value

FROM ranked_customers
GROUP BY value_group
ORDER BY value_group;


-- ==========================================================
-- RFM ANALYSIS
-- ==========================================================


-- Question 9: Calculate Recency, Frequency and Monetary
-- values for every unique customer.

WITH customer_order_payments AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp,
        SUM(p.payment_value) AS order_payment_value
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp
),

dataset_reference_date AS (
    SELECT
        DATE_ADD(
            MAX(order_purchase_timestamp),
            INTERVAL 1 DAY
        ) AS reference_date
    FROM orders
)

SELECT
    cop.customer_unique_id,

    DATEDIFF(
        dr.reference_date,
        MAX(cop.order_purchase_timestamp)
    ) AS recency_days,

    COUNT(DISTINCT cop.order_id) AS frequency,

    ROUND(
        SUM(cop.order_payment_value),
        2
    ) AS monetary_value

FROM customer_order_payments cop
CROSS JOIN dataset_reference_date dr
GROUP BY
    cop.customer_unique_id,
    dr.reference_date
ORDER BY monetary_value DESC;


-- Question 10: Assign RFM scores to customers.

WITH customer_order_payments AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp,
        SUM(p.payment_value) AS order_payment_value
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp
),

rfm_values AS (
    SELECT
        cop.customer_unique_id,

        DATEDIFF(
            DATE_ADD(
                MAX(MAX(cop.order_purchase_timestamp))
                    OVER (),
                INTERVAL 1 DAY
            ),
            MAX(cop.order_purchase_timestamp)
        ) AS recency_days,

        COUNT(DISTINCT cop.order_id) AS frequency,
        SUM(cop.order_payment_value) AS monetary_value

    FROM customer_order_payments cop
    GROUP BY cop.customer_unique_id
),

rfm_scores AS (
    SELECT
        customer_unique_id,
        recency_days,
        frequency,
        monetary_value,

        NTILE(5) OVER (
            ORDER BY recency_days DESC
        ) AS recency_score,

        NTILE(5) OVER (
            ORDER BY frequency
        ) AS frequency_score,

        NTILE(5) OVER (
            ORDER BY monetary_value
        ) AS monetary_score

    FROM rfm_values
)

SELECT
    customer_unique_id,
    recency_days,
    frequency,
    ROUND(monetary_value, 2) AS monetary_value,
    recency_score,
    frequency_score,
    monetary_score,
    CONCAT(
        recency_score,
        frequency_score,
        monetary_score
    ) AS rfm_score

FROM rfm_scores
ORDER BY monetary_value DESC;


-- Question 11: Identify customer RFM segments.

WITH customer_order_payments AS (
    SELECT
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp,
        SUM(p.payment_value) AS order_payment_value
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY
        c.customer_unique_id,
        o.order_id,
        o.order_purchase_timestamp
),

rfm_values AS (
    SELECT
        customer_unique_id,

        DATEDIFF(
            DATE_ADD(
                MAX(MAX(order_purchase_timestamp)) OVER (),
                INTERVAL 1 DAY
            ),
            MAX(order_purchase_timestamp)
        ) AS recency_days,

        COUNT(DISTINCT order_id) AS frequency,
        SUM(order_payment_value) AS monetary_value

    FROM customer_order_payments
    GROUP BY customer_unique_id
),

rfm_scores AS (
    SELECT
        *,

        NTILE(5) OVER (
            ORDER BY recency_days DESC
        ) AS r_score,

        NTILE(5) OVER (
            ORDER BY frequency
        ) AS f_score,

        NTILE(5) OVER (
            ORDER BY monetary_value
        ) AS m_score

    FROM rfm_values
)

SELECT
    customer_unique_id,
    recency_days,
    frequency,
    ROUND(monetary_value, 2) AS monetary_value,

    CASE
        WHEN r_score >= 4
         AND f_score >= 4
         AND m_score >= 4
            THEN 'Champions'

        WHEN r_score >= 3
         AND f_score >= 3
            THEN 'Loyal Customers'

        WHEN r_score >= 4
         AND f_score <= 2
            THEN 'New Customers'

        WHEN r_score <= 2
         AND f_score >= 3
            THEN 'At Risk'

        WHEN r_score <= 2
         AND f_score <= 2
            THEN 'Inactive'

        ELSE 'Potential Loyalists'
    END AS rfm_segment

FROM rfm_scores
ORDER BY monetary_value DESC;


-- Question 12: What percentage of payment value comes
-- from the top 20% of customers?

WITH customer_spending AS (
    SELECT
        c.customer_unique_id,
        SUM(p.payment_value) AS total_spent
    FROM customers c
    JOIN orders o
        ON c.customer_id = o.customer_id
    JOIN payments p
        ON o.order_id = p.order_id
    GROUP BY c.customer_unique_id
),

ranked_customers AS (
    SELECT
        customer_unique_id,
        total_spent,

        NTILE(5) OVER (
            ORDER BY total_spent DESC
        ) AS spending_group

    FROM customer_spending
)

SELECT
    ROUND(
        SUM(
            CASE
                WHEN spending_group = 1
                THEN total_spent
                ELSE 0
            END
        ) * 100.0
        / SUM(total_spent),
        2
    ) AS top_20_percent_payment_contribution

FROM ranked_customers;