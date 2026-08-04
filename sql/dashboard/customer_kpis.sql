SELECT
    COUNT(DISTINCT customer_unique_id) AS total_customers,

    (
        SELECT COUNT(DISTINCT order_id)
        FROM orders
    ) AS total_orders,

    (
        SELECT ROUND(SUM(payment_value),2)
        FROM payments
    ) AS total_revenue,

    (
        SELECT ROUND(AVG(review_score),2)
        FROM reviews
    ) AS average_review,

    (
        SELECT ROUND(
            AVG(DATEDIFF(order_delivered_customer_date,
                         order_purchase_timestamp)),
            1
        )
        FROM orders
        WHERE order_delivered_customer_date IS NOT NULL
    ) AS average_delivery_days,

    (
        SELECT payment_type
        FROM payments
        GROUP BY payment_type
        ORDER BY COUNT(*) DESC
        LIMIT 1
    ) AS top_payment_method

FROM customers;