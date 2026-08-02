-- ==========================================================
-- Customer Analysis
-- ==========================================================

USE olist_ecommerce;

-- ==========================================================
-- Question 1: How many customer records are available?
-- ==========================================================

SELECT
    COUNT(*) AS total_customer_records
FROM customers;

-- ==========================================================
-- Question 2: How many unique customers are available?
-- ==========================================================

SELECT
    COUNT(DISTINCT customer_unique_id) AS unique_customers
FROM customers;

-- ==========================================================
-- Question 3: How many states contain customers?
-- ==========================================================

SELECT
    COUNT(DISTINCT customer_state) AS total_customer_states
FROM customers;

-- ==========================================================
-- Question 4: How many cities contain customers?
-- ==========================================================

SELECT
    COUNT(DISTINCT customer_city) AS total_customer_cities
FROM customers;

-- ==========================================================
-- Question 5: What is the customer distribution by state?
-- ==========================================================

#SELECT  customer_state from customers;

SELECT
    customer_state,
    COUNT(*) AS total_customers
FROM customers
GROUP BY customer_state
ORDER BY total_customers DESC;


-- ==========================================================
-- Question 6: What are the top 10 states by customer count?
-- ==========================================================

SELECT
    customer_state,
    COUNT(*) AS total_customers
FROM customers
GROUP BY customer_state
ORDER BY total_customers DESC
LIMIT 10;


-- ==========================================================
-- Question 7: What are the top 10 cities by customer count?
-- ==========================================================

SELECT
    customer_city,
    customer_state,
    COUNT(*) AS total_customers
FROM customers
GROUP BY customer_city, customer_state
ORDER BY total_customers DESC
LIMIT 10;


-- ==========================================================
-- Question 8: What percentage of customers comes from
-- each state?
-- ==========================================================

SELECT
    customer_state,
    COUNT(*) AS total_customers,
    ROUND(
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (),
        2
    ) AS customer_percentage
FROM customers
GROUP BY customer_state
ORDER BY total_customers DESC;


-- ==========================================================
-- Question 9: Which states have more than 1,000 customers?
-- ==========================================================

SELECT
    customer_state,
    COUNT(*) AS total_customers
FROM customers
GROUP BY customer_state
HAVING COUNT(*) > 1000
ORDER BY total_customers DESC;

-- ==========================================================
-- Question 10: How many orders each customers have placed?
-- ==========================================================
SELECT
    c.customer_unique_id,
    COUNT(o.order_id) AS total_orders
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_unique_id
ORDER BY total_orders DESC;

-- ==========================================================
-- Question 11: Top 20 customers by number of orders
-- ==========================================================
SELECT
    c.customer_unique_id,
    COUNT(o.order_id) AS total_orders
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_unique_id
ORDER BY total_orders DESC
LIMIT 20;

-- ====================================================================
-- Question 12: Identify customers who have placed more than one order
-- ====================================================================

SELECT
    c.customer_unique_id,
    COUNT(o.order_id) AS total_orders
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_unique_id
HAVING COUNT(o.order_id)>1
ORDER BY total_orders DESC;

-- ==========================================================
-- Question 13: New Customers by Year
-- ==========================================================
SELECT
YEAR(order_purchase_timestamp) AS purchase_year,
COUNT(DISTINCT customer_id) AS new_customers
FROM orders
GROUP BY purchase_year;

-- ==========================================================
-- Question 13: New Customers by Month
-- ==========================================================
SELECT
DATE_FORMAT(order_purchase_timestamp,'%Y-%m') AS month,
COUNT(DISTINCT customer_id) AS customers
FROM orders
GROUP BY month
ORDER BY month;

-- ==========================================================
-- Question 10: Are there duplicate customer IDs?
-- ==========================================================

SELECT
    customer_id,
    COUNT(*) AS duplicate_count
FROM customers
GROUP BY customer_id
HAVING COUNT(*) > 1
ORDER BY duplicate_count DESC;



