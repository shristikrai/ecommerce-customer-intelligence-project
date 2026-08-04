-- ==========================================================
-- Executive Business KPIs
-- ==========================================================

USE olist_ecommerce;

-- ==========================================================
-- Question 1: What are the main marketplace volume KPIs?
-- ==========================================================

SELECT
    (
        SELECT COUNT(DISTINCT customer_unique_id)
        FROM customers
    ) AS total_unique_customers,

    (
        SELECT COUNT(DISTINCT order_id)
        FROM orders
    ) AS total_orders,

    (
        SELECT COUNT(DISTINCT product_id)
        FROM products
    ) AS total_products,

    (
        SELECT COUNT(DISTINCT seller_id)
        FROM sellers
    ) AS total_sellers,

    (
        SELECT COUNT(DISTINCT review_id)
        FROM reviews
    ) AS total_reviews;


-- ==========================================================
-- Question 2: What are the main payment KPIs?
--
-- Payments are first combined by order because an order can
-- contain more than one payment record.
-- ==========================================================

WITH order_payments AS (
    SELECT
        order_id,
        SUM(payment_value) AS order_payment_value
    FROM payments
    GROUP BY order_id
)

SELECT
    ROUND(SUM(order_payment_value), 2)
        AS total_payment_value,

    ROUND(AVG(order_payment_value), 2)
        AS average_order_value,

    ROUND(MIN(order_payment_value), 2)
        AS minimum_order_value,

    ROUND(MAX(order_payment_value), 2)
        AS maximum_order_value

FROM order_payments;


-- ==========================================================
-- Question 3: What are the main order-status KPIs?
-- ==========================================================

SELECT
    COUNT(*) AS total_orders,

    SUM(
        CASE
            WHEN order_status = 'delivered'
            THEN 1
            ELSE 0
        END
    ) AS delivered_orders,

    SUM(
        CASE
            WHEN order_status = 'canceled'
            THEN 1
            ELSE 0
        END
    ) AS canceled_orders,

    ROUND(
        SUM(
            CASE
                WHEN order_status = 'delivered'
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS delivered_order_rate,

    ROUND(
        SUM(
            CASE
                WHEN order_status = 'canceled'
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS cancellation_rate

FROM orders;


-- ==========================================================
-- Question 4: What are the main delivery KPIs?
-- ==========================================================

SELECT
    COUNT(*) AS delivered_orders,

    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                order_purchase_timestamp,
                order_delivered_customer_date
            )
        ) / 24,
        2
    ) AS average_delivery_days,

    SUM(
        CASE
            WHEN order_delivered_customer_date
                 > order_estimated_delivery_date
            THEN 1
            ELSE 0
        END
    ) AS late_orders,

    ROUND(
        SUM(
            CASE
                WHEN order_delivered_customer_date
                     > order_estimated_delivery_date
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS late_delivery_rate

FROM orders
WHERE order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL;


-- ==========================================================
-- Question 5: What are the main customer-order KPIs?
-- ==========================================================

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
    COUNT(*) AS customers_with_orders,

    SUM(
        CASE
            WHEN total_orders = 1
            THEN 1
            ELSE 0
        END
    ) AS single_order_customers,

    SUM(
        CASE
            WHEN total_orders > 1
            THEN 1
            ELSE 0
        END
    ) AS repeat_customers,

    ROUND(
        SUM(
            CASE
                WHEN total_orders > 1
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS repeat_customer_rate,

    ROUND(
        AVG(total_orders),
        2
    ) AS average_orders_per_customer

FROM customer_orders;


-- ==========================================================
-- Question 6: What are the main customer-value KPIs?
-- ==========================================================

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
)

SELECT
    ROUND(SUM(total_spent), 2)
        AS total_customer_payment_value,

    ROUND(AVG(total_spent), 2)
        AS average_customer_lifetime_value,

    ROUND(MAX(total_spent), 2)
        AS highest_customer_lifetime_value,

    ROUND(AVG(total_orders), 2)
        AS average_orders_per_customer

FROM customer_spending;


-- ==========================================================
-- Question 7: What are the main review KPIs?
-- ==========================================================

SELECT
    COUNT(DISTINCT review_id) AS total_reviews,

    ROUND(
        AVG(review_score),
        2
    ) AS average_review_score,

    ROUND(
        SUM(
            CASE
                WHEN review_score >= 4
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS positive_review_rate,

    ROUND(
        SUM(
            CASE
                WHEN review_score = 5
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS five_star_rate,

    ROUND(
        SUM(
            CASE
                WHEN review_score = 1
                THEN 1
                ELSE 0
            END
        ) * 100.0 / COUNT(*),
        2
    ) AS one_star_rate

FROM reviews;


-- ==========================================================
-- Question 8: What are the main product-sales KPIs?
-- ==========================================================

SELECT
    COUNT(*) AS total_units_sold,

    COUNT(DISTINCT order_id) AS orders_with_items,

    COUNT(DISTINCT product_id) AS products_sold,

    ROUND(
        SUM(price),
        2
    ) AS total_merchandise_sales_value,

    ROUND(
        AVG(price),
        2
    ) AS average_item_price,

    ROUND(
        AVG(freight_value),
        2
    ) AS average_freight_value

FROM order_items;


-- ==========================================================
-- Question 9: What is the average basket size?
-- ==========================================================

WITH order_baskets AS (
    SELECT
        order_id,
        COUNT(*) AS items_in_order
    FROM order_items
    GROUP BY order_id
)

SELECT
    ROUND(
        AVG(items_in_order),
        2
    ) AS average_items_per_order,

    MAX(items_in_order)
        AS maximum_items_in_one_order

FROM order_baskets;


-- ==========================================================
-- Question 10: Which product category generated the
-- highest merchandise sales value?
-- ==========================================================

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS top_product_category,

    COUNT(*) AS units_sold,

    COUNT(DISTINCT oi.order_id)
        AS total_orders,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_sales_value,

    ROUND(
        SUM(oi.price) * 100.0
        / SUM(SUM(oi.price)) OVER (),
        2
    ) AS sales_value_percentage

FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name

GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)

ORDER BY total_sales_value DESC
LIMIT 1;


-- ==========================================================
-- Question 11: Who is the top seller by merchandise
-- sales value?
-- ==========================================================

SELECT
    s.seller_id,
    s.seller_city,
    s.seller_state,

    COUNT(*) AS units_sold,

    COUNT(DISTINCT oi.order_id)
        AS total_orders,

    ROUND(
        SUM(oi.price),
        2
    ) AS total_sales_value

FROM sellers s
JOIN order_items oi
    ON s.seller_id = oi.seller_id

GROUP BY
    s.seller_id,
    s.seller_city,
    s.seller_state

ORDER BY total_sales_value DESC
LIMIT 1;


-- ==========================================================
-- Question 12: Which customer state generated the highest
-- payment value?
-- ==========================================================

SELECT
    c.customer_state,

    COUNT(DISTINCT c.customer_unique_id)
        AS unique_customers,

    COUNT(DISTINCT o.order_id)
        AS total_orders,

    ROUND(
        SUM(p.payment_value),
        2
    ) AS total_payment_value

FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN payments p
    ON o.order_id = p.order_id

GROUP BY c.customer_state
ORDER BY total_payment_value DESC
LIMIT 1;


-- ==========================================================
-- Question 13: Which customer city generated the highest
-- payment value?
-- ==========================================================

SELECT
    c.customer_city,
    c.customer_state,

    COUNT(DISTINCT c.customer_unique_id)
        AS unique_customers,

    COUNT(DISTINCT o.order_id)
        AS total_orders,

    ROUND(
        SUM(p.payment_value),
        2
    ) AS total_payment_value

FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN payments p
    ON o.order_id = p.order_id

GROUP BY
    c.customer_city,
    c.customer_state

ORDER BY total_payment_value DESC
LIMIT 1;


-- ==========================================================
-- Question 14: Which month generated the highest payment
-- value?
-- ==========================================================

SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%Y-%m'
    ) AS best_month,

    COUNT(DISTINCT o.order_id)
        AS total_orders,

    ROUND(
        SUM(p.payment_value),
        2
    ) AS total_payment_value

FROM orders o
JOIN payments p
    ON o.order_id = p.order_id

GROUP BY DATE_FORMAT(
    o.order_purchase_timestamp,
    '%Y-%m'
)

ORDER BY total_payment_value DESC
LIMIT 1;


-- ==========================================================
-- Question 15: Which payment method generated the highest
-- payment value?
-- ==========================================================

SELECT
    payment_type,

    COUNT(*) AS payment_records,

    ROUND(
        SUM(payment_value),
        2
    ) AS total_payment_value,

    ROUND(
        SUM(payment_value) * 100.0
        / SUM(SUM(payment_value)) OVER (),
        2
    ) AS payment_value_percentage

FROM payments
GROUP BY payment_type
ORDER BY total_payment_value DESC
LIMIT 1;


-- ==========================================================
-- Question 16: What is the monthly payment-value trend?
-- ==========================================================

SELECT
    DATE_FORMAT(
        o.order_purchase_timestamp,
        '%Y-%m'
    ) AS purchase_month,

    COUNT(DISTINCT o.order_id)
        AS total_orders,

    ROUND(
        SUM(p.payment_value),
        2
    ) AS total_payment_value

FROM orders o
JOIN payments p
    ON o.order_id = p.order_id

GROUP BY DATE_FORMAT(
    o.order_purchase_timestamp,
    '%Y-%m'
)

ORDER BY purchase_month;


-- ==========================================================
-- Question 17: What is the monthly order trend?
-- ==========================================================

SELECT
    DATE_FORMAT(
        order_purchase_timestamp,
        '%Y-%m'
    ) AS purchase_month,

    COUNT(DISTINCT order_id)
        AS total_orders

FROM orders
GROUP BY DATE_FORMAT(
    order_purchase_timestamp,
    '%Y-%m'
)

ORDER BY purchase_month;