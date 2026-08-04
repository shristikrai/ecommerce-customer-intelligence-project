-- ==========================================================
-- Review Analysis
-- ==========================================================

USE olist_ecommerce;

-- ==========================================================
-- REVIEW OVERVIEW
-- ==========================================================

-- Question 1: How many review records are available?

SELECT
    COUNT(*) AS total_review_records
FROM reviews;


-- Question 2: How many unique reviews are available?

SELECT
    COUNT(DISTINCT review_id) AS unique_reviews
FROM reviews;


-- Question 3: How many orders received a review?

SELECT
    COUNT(DISTINCT order_id) AS reviewed_orders
FROM reviews;


-- Question 4: What is the overall average review score?

SELECT
    ROUND(AVG(review_score), 2) AS average_review_score
FROM reviews;


-- Question 5: What are the minimum and maximum
-- review scores?

SELECT
    MIN(review_score) AS minimum_review_score,
    MAX(review_score) AS maximum_review_score
FROM reviews;


-- ==========================================================
-- REVIEW SCORE DISTRIBUTION
-- ==========================================================


-- Question 6: How many reviews received each score?

SELECT
    review_score,
    COUNT(*) AS total_reviews
FROM reviews
GROUP BY review_score
ORDER BY review_score;


-- Question 7: What percentage of reviews received
-- each score?

SELECT
    review_score,
    COUNT(*) AS total_reviews,

    ROUND(
        COUNT(*) * 100.0
        / SUM(COUNT(*)) OVER (),
        2
    ) AS review_percentage

FROM reviews
GROUP BY review_score
ORDER BY review_score;


-- Question 8: How many reviews are positive, neutral,
-- or negative?

SELECT
    CASE
        WHEN review_score >= 4 THEN 'Positive'
        WHEN review_score = 3 THEN 'Neutral'
        ELSE 'Negative'
    END AS review_sentiment,

    COUNT(*) AS total_reviews,

    ROUND(
        COUNT(*) * 100.0
        / SUM(COUNT(*)) OVER (),
        2
    ) AS review_percentage

FROM reviews
GROUP BY review_sentiment
ORDER BY total_reviews DESC;


-- Question 9: What percentage of reviews are five-star
-- reviews?

SELECT
    COUNT(*) AS five_star_reviews,

    ROUND(
        COUNT(*) * 100.0
        / (
            SELECT COUNT(*)
            FROM reviews
        ),
        2
    ) AS five_star_percentage

FROM reviews
WHERE review_score = 5;


-- Question 10: What percentage of reviews are one-star
-- reviews?

SELECT
    COUNT(*) AS one_star_reviews,

    ROUND(
        COUNT(*) * 100.0
        / (
            SELECT COUNT(*)
            FROM reviews
        ),
        2
    ) AS one_star_percentage

FROM reviews
WHERE review_score = 1;


-- ==========================================================
-- REVIEW COMMENT ANALYSIS
-- ==========================================================

-- Question 11: How many reviews contain a written comment?

SELECT
    COUNT(*) AS reviews_with_comments
FROM reviews
WHERE review_comment_message IS NOT NULL
  AND TRIM(review_comment_message) <> '';


-- Question 12: How many reviews do not contain a
-- written comment?

SELECT
    COUNT(*) AS reviews_without_comments
FROM reviews
WHERE review_comment_message IS NULL
   OR TRIM(review_comment_message) = '';


-- Question 13: What percentage of reviews contain
-- written comments?

SELECT
    COUNT(
        CASE
            WHEN review_comment_message IS NOT NULL
             AND TRIM(review_comment_message) <> ''
            THEN 1
        END
    ) AS reviews_with_comments,

    COUNT(*) AS total_reviews,

    ROUND(
        COUNT(
            CASE
                WHEN review_comment_message IS NOT NULL
                 AND TRIM(review_comment_message) <> ''
                THEN 1
            END
        ) * 100.0
        / COUNT(*),
        2
    ) AS comment_percentage

FROM reviews;


-- Question 14: What is the average length of written
-- review comments?

SELECT
    ROUND(
        AVG(CHAR_LENGTH(review_comment_message)),
        2
    ) AS average_comment_length

FROM reviews
WHERE review_comment_message IS NOT NULL
  AND TRIM(review_comment_message) <> '';


-- Question 15: Which reviews contain the longest comments?

SELECT
    review_id,
    order_id,
    review_score,
    CHAR_LENGTH(review_comment_message)
        AS comment_length,
    review_comment_message

FROM reviews
WHERE review_comment_message IS NOT NULL
  AND TRIM(review_comment_message) <> ''
ORDER BY comment_length DESC
LIMIT 20;


-- Question 16: Do lower-scored reviews contain longer
-- comments?

SELECT
    review_score,
    COUNT(*) AS reviews_with_comments,

    ROUND(
        AVG(CHAR_LENGTH(review_comment_message)),
        2
    ) AS average_comment_length

FROM reviews
WHERE review_comment_message IS NOT NULL
  AND TRIM(review_comment_message) <> ''
GROUP BY review_score
ORDER BY review_score;

-- ==========================================================
-- PRODUCT CATEGORY REVIEW ANALYSIS
-- ==========================================================

-- Question 17: What is the average review score by
-- product category?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,

    COUNT(DISTINCT r.review_id) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score

FROM reviews r
JOIN order_items oi
    ON r.order_id = oi.order_id
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name

GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)

ORDER BY average_review_score DESC;


-- Question 18: Which categories have the highest review
-- scores among categories with at least 50 reviews?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,

    COUNT(DISTINCT r.review_id) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score

FROM reviews r
JOIN order_items oi
    ON r.order_id = oi.order_id
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name

GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)

HAVING COUNT(DISTINCT r.review_id) >= 50

ORDER BY average_review_score DESC
LIMIT 20;


-- Question 19: Which categories have the lowest review
-- scores among categories with at least 50 reviews?

SELECT
    COALESCE(
        ct.product_category_name_english,
        'Unknown Category'
    ) AS category,

    COUNT(DISTINCT r.review_id) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score

FROM reviews r
JOIN order_items oi
    ON r.order_id = oi.order_id
JOIN products p
    ON oi.product_id = p.product_id
LEFT JOIN category_translation ct
    ON p.product_category_name = ct.product_category_name

GROUP BY COALESCE(
    ct.product_category_name_english,
    'Unknown Category'
)

HAVING COUNT(DISTINCT r.review_id) >= 50

ORDER BY average_review_score
LIMIT 20;

-- ==========================================================
-- DELIVERY IMPACT ON REVIEWS
-- ==========================================================


-- Question 20: What is the average review score for
-- on-time and late deliveries?

SELECT
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
        THEN 'On Time or Early'

        WHEN o.order_delivered_customer_date
             > o.order_estimated_delivery_date
        THEN 'Late'

        ELSE 'Delivery Information Missing'
    END AS delivery_status,

    COUNT(DISTINCT r.review_id) AS total_reviews,

    ROUND(
        AVG(r.review_score),
        2
    ) AS average_review_score

FROM reviews r
JOIN orders o
    ON r.order_id = o.order_id

GROUP BY delivery_status
ORDER BY average_review_score DESC;


-- Question 21: What is the review score distribution for
-- on-time versus late deliveries?

SELECT
    CASE
        WHEN o.order_delivered_customer_date
             <= o.order_estimated_delivery_date
        THEN 'On Time or Early'
        ELSE 'Late'
    END AS delivery_status,

    r.review_score,
    COUNT(DISTINCT r.review_id) AS total_reviews

FROM reviews r
JOIN orders o
    ON r.order_id = o.order_id

WHERE o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL

GROUP BY delivery_status, r.review_score
ORDER BY delivery_status, r.review_score;


-- Question 22: What is the average delivery time for each
-- review score?

SELECT
    r.review_score,

    COUNT(DISTINCT r.review_id) AS total_reviews,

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

FROM reviews r
JOIN orders o
    ON r.order_id = o.order_id

WHERE o.order_delivered_customer_date IS NOT NULL

GROUP BY r.review_score
ORDER BY r.review_score;


-- Question 23: How many days early or late were orders
-- delivered for each review score?

SELECT
    r.review_score,

    ROUND(
        AVG(
            TIMESTAMPDIFF(
                HOUR,
                o.order_estimated_delivery_date,
                o.order_delivered_customer_date
            )
        ) / 24,
        2
    ) AS average_days_from_estimate

FROM reviews r
JOIN orders o
    ON r.order_id = o.order_id

WHERE o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL

GROUP BY r.review_score
ORDER BY r.review_score;