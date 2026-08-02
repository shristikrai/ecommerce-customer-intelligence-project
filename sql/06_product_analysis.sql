-- ==========================================================
-- Product Analysis
-- ==========================================================

USE olist_ecommerce;

-- ==========================================================
-- PRODUCT OVERVIEW
-- ==========================================================

-- Question 1: How many unique products are available?

SELECT
    COUNT(DISTINCT product_id) AS total_products
FROM products;


-- Question 2: How many product categories are available?

SELECT
    COUNT(
        DISTINCT COALESCE(
            ct.product_category_name_english,
            'Unknown Category'
        )
    ) AS total_categories
FROM products p
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name;


-- Question 3: How many products have missing or
-- untranslated categories?

SELECT
    COUNT(*) AS products_with_unknown_category
FROM products p
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
WHERE p.product_category_name IS NULL
   OR ct.product_category_name_english IS NULL;


-- Question 4: How many products belong to each category?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(DISTINCT p.product_id) AS total_products
FROM products p
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY total_products DESC;


-- ==========================================================
-- PRODUCT SALES ANALYSIS
-- ==========================================================


-- Question 5: Which products sold the most units?

SELECT
    oi.product_id,
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS product_name,
    COUNT(*) AS units_sold,
    COUNT(DISTINCT oi.order_id) AS total_orders
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY
    oi.product_id,
    ct.product_category_name_english
ORDER BY units_sold DESC
LIMIT 20;


-- Question 6: Which product categories sold the most units?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(*) AS units_sold,
    COUNT(DISTINCT oi.order_id) AS total_orders
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY units_sold DESC;


-- Question 7: Which products generated the highest
-- merchandise value?

SELECT
    oi.product_id,
    COUNT(*) AS units_sold,
    ROUND(SUM(oi.price), 2) AS product_sales_value
FROM order_items oi
GROUP BY oi.product_id
ORDER BY product_sales_value DESC
LIMIT 20;


-- Question 8: Which categories generated the highest
-- merchandise value?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(*) AS units_sold,
    COUNT(DISTINCT oi.order_id) AS total_orders,
    ROUND(SUM(oi.price), 2) AS category_sales_value
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY category_sales_value DESC;


-- ==========================================================
-- PRODUCT PRICING ANALYSIS
-- ==========================================================

-- Question 9: What is the average item price?

SELECT
    ROUND(AVG(price), 2) AS average_item_price
FROM order_items;


-- Question 10: What are the minimum and maximum item prices?

SELECT
    ROUND(MIN(price), 2) AS minimum_item_price,
    ROUND(MAX(price), 2) AS maximum_item_price
FROM order_items;


-- Question 11: Which products had the highest recorded
-- item prices?

SELECT
    oi.product_id,
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    ROUND(MAX(oi.price), 2) AS maximum_recorded_price
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY
    oi.product_id,
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    )
ORDER BY maximum_recorded_price DESC
LIMIT 20;


-- Question 12: What is the average item price by category?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(*) AS units_sold,
    ROUND(AVG(oi.price), 2) AS average_item_price
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY average_item_price DESC;

-- ==========================================================
-- FREIGHT ANALYSIS
-- ==========================================================

-- Question 13: What is the average freight value per item?

SELECT
    ROUND(AVG(freight_value), 2) AS average_freight_value
FROM order_items;


-- Question 14: What is the average freight value by
-- product category?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(*) AS units_sold,
    ROUND(AVG(oi.freight_value), 2)
        AS average_freight_value
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY average_freight_value DESC;


-- Question 15: Which categories generated the highest
-- total freight value?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    ROUND(SUM(oi.freight_value), 2)
        AS total_freight_value
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY total_freight_value DESC;

-- ==========================================================
-- PRODUCT REVIEW ANALYSIS
-- ==========================================================

-- Question 16: What is the average review score by
-- product category?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(DISTINCT r.review_id) AS total_reviews,
    ROUND(AVG(r.review_score), 2)
        AS average_review_score
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
JOIN reviews r
    ON oi.order_id = r.order_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY average_review_score DESC;

-- Question 17: Which categories have the highest average
-- review scores among categories with at least 50 reviews?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(DISTINCT r.review_id) AS total_reviews,
    ROUND(AVG(r.review_score), 2)
        AS average_review_score
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
JOIN reviews r
    ON oi.order_id = r.order_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
HAVING COUNT(DISTINCT r.review_id) >= 50
ORDER BY average_review_score DESC
LIMIT 20;

-- Question 18: Which categories have the lowest average
-- review scores among categories with at least 50 reviews?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(DISTINCT r.review_id) AS total_reviews,
    ROUND(AVG(r.review_score), 2)
        AS average_review_score
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
JOIN reviews r
    ON oi.order_id = r.order_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
HAVING COUNT(DISTINCT r.review_id) >= 50
ORDER BY average_review_score ASC
LIMIT 20;

-- ==========================================================
-- PRODUCT DEMAND ANALYSIS
-- ==========================================================
-- Question 19: How many products were sold only once?

SELECT
    COUNT(*) AS products_sold_once
FROM (
    SELECT
        product_id
    FROM order_items
    GROUP BY product_id
    HAVING COUNT(*) = 1
) AS single_sale_products;

-- Question 20: Which products were sold only once?

SELECT
    oi.product_id,
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(*) AS units_sold
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY
    oi.product_id,
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    )
HAVING COUNT(*) = 1
ORDER BY oi.product_id;

-- Question 21: Which products appeared in the most
-- distinct orders?

SELECT
    oi.product_id,
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(DISTINCT oi.order_id) AS order_frequency,
    COUNT(*) AS units_sold
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY
    oi.product_id,
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    )
ORDER BY order_frequency DESC
LIMIT 20;


-- Question 22: What is the average sales value per sold item
-- for each category?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,
    COUNT(*) AS units_sold,
    ROUND(SUM(oi.price), 2) AS total_sales_value,
    ROUND(AVG(oi.price), 2)
        AS average_sales_value_per_item
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name
GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)
ORDER BY average_sales_value_per_item DESC;

-- ==========================================================
-- CATEGORY PERFORMANCE ANALYSIS
-- ==========================================================

-- Question 23: How is each product category performing
-- based on units sold and percentage of total units sold?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,

    COUNT(*) AS units_sold,

    ROUND(
        COUNT(*) * 100.0
        / SUM(COUNT(*)) OVER (),
        2
    ) AS percentage_of_total_units

FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name

GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)

ORDER BY units_sold DESC;

-- Question 24: How is each product category performing
-- based on number of orders and percentage of all orders?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,

    COUNT(DISTINCT oi.order_id) AS total_orders,

    ROUND(
        COUNT(DISTINCT oi.order_id) * 100.0
        / (
            SELECT COUNT(DISTINCT order_id)
            FROM order_items
        ),
        2
    ) AS percentage_of_all_orders

FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name

GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)

ORDER BY total_orders DESC;

-- Question 25: How is each product category performing
-- based on sales value and percentage of total sales value?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,

    ROUND(SUM(oi.price), 2) AS category_sales_value,

    ROUND(
        SUM(oi.price) * 100.0
        / SUM(SUM(oi.price)) OVER (),
        2
    ) AS percentage_of_total_sales

FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name

GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)

ORDER BY category_sales_value DESC;

-- Question 26: Which product categories perform best
-- across units sold, orders and sales value?

WITH category_performance AS (
    SELECT
        COALESCE(
            ct.product_category_name_english,
            'Unknown Category'
        ) AS category,

        COUNT(*) AS units_sold,

        COUNT(DISTINCT oi.order_id) AS total_orders,

        SUM(oi.price) AS category_sales_value,

        AVG(oi.price) AS average_item_price

    FROM order_items oi
    JOIN products p
        ON oi.product_id = p.product_id
    LEFT JOIN category_translation ct
        ON p.product_category_name = ct.product_category_name

    GROUP BY COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    )
)

SELECT
    category,
    units_sold,

    ROUND(
        units_sold * 100.0
        / SUM(units_sold) OVER (),
        2
    ) AS units_sold_percentage,

    total_orders,

    ROUND(
        total_orders * 100.0
        / (
            SELECT COUNT(DISTINCT order_id)
            FROM order_items
        ),
        2
    ) AS order_reach_percentage,

    ROUND(category_sales_value, 2)
        AS category_sales_value,

    ROUND(
        category_sales_value * 100.0
        / SUM(category_sales_value) OVER (),
        2
    ) AS sales_value_percentage,

    ROUND(average_item_price, 2)
        AS average_item_price

FROM category_performance
ORDER BY category_sales_value DESC;

-- Question 27: Which category ranks first based on
-- total product sales value?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS best_performing_category,

    COUNT(*) AS units_sold,

    COUNT(DISTINCT oi.order_id) AS total_orders,

    ROUND(SUM(oi.price), 2) AS total_sales_value,

    ROUND(
        SUM(oi.price) * 100.0
        / SUM(SUM(oi.price)) OVER (),
        2
    ) AS percentage_of_total_sales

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