-- ======================================================
-- SQL DATA EXPLORATION
-- Olist Ecommerce Project
-- ======================================================
USE olist_ecommerce;

-- Display all tables available in the Olist Ecommerce database.
-- This helps verify that the data ingestion process completed successfully.

SHOW TABLES;


-- Count the total number of tables in the Olist Ecommerce database.

SELECT COUNT(*) AS total_tables
FROM information_schema.tables
WHERE table_schema = 'olist_ecommerce'; 

-- Display the structure of the customers table,
-- including column names, data types and keys.
DESC customers;

-- Count the total number of customer records.
SELECT COUNT(*) AS total_customers
FROM customers;

-- Count the total number of orders placed.
SELECT COUNT(*) AS total_orders
FROM orders;

-- Count the total number of products available.
SELECT COUNT(*) AS total_products
FROM products;

-- Count the total number of sellers in the marketplace.
SELECT COUNT(*) AS total_sellers
FROM sellers;

-- Count the total number of customer reviews.
SELECT COUNT(*) AS total_reviews
FROM reviews;

-- Count the total payments record.
SELECT COUNT(*) AS total_payments
FROM payments;

-- Count order items
SELECT COUNT(*) AS total_order_items
FROM order_items;

