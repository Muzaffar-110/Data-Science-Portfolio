-- DuckDB validation queries. Run from the project directory after extracting
-- the original CSVs into data/raw/. No raw fact-to-fact join is used below.

CREATE OR REPLACE VIEW orders AS
SELECT * FROM read_csv_auto('data/raw/olist_orders_dataset.csv', header=true);
CREATE OR REPLACE VIEW items AS
SELECT * FROM read_csv_auto('data/raw/olist_order_items_dataset.csv', header=true);
CREATE OR REPLACE VIEW payments AS
SELECT * FROM read_csv_auto('data/raw/olist_order_payments_dataset.csv', header=true);
CREATE OR REPLACE VIEW reviews AS
SELECT * FROM read_csv_auto('data/raw/olist_order_reviews_dataset.csv', header=true);
CREATE OR REPLACE VIEW products AS
SELECT * FROM read_csv_auto('data/raw/olist_products_dataset.csv', header=true);
CREATE OR REPLACE VIEW sellers AS
SELECT * FROM read_csv_auto('data/raw/olist_sellers_dataset.csv', header=true);
CREATE OR REPLACE VIEW category_translation AS
SELECT * FROM read_csv_auto('data/raw/product_category_name_translation.csv', header=true);

-- A. Source totals and unique key checks.
SELECT 'orders' AS table_name, COUNT(*) AS rows, COUNT(DISTINCT order_id) AS distinct_key FROM orders
UNION ALL SELECT 'items', COUNT(*), COUNT(DISTINCT order_id || '|' || order_item_id::VARCHAR) FROM items
UNION ALL SELECT 'payments', COUNT(*), COUNT(DISTINCT order_id || '|' || payment_sequential::VARCHAR) FROM payments
UNION ALL SELECT 'reviews', COUNT(*), COUNT(DISTINCT review_id) FROM reviews;

-- B. Foreign-key coverage: expected 0 for all four columns.
SELECT
  (SELECT COUNT(*) FROM items i LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL) AS orphan_item_orders,
  (SELECT COUNT(*) FROM items i LEFT JOIN products p USING(product_id) WHERE p.product_id IS NULL) AS orphan_products,
  (SELECT COUNT(*) FROM items i LEFT JOIN sellers s USING(seller_id) WHERE s.seller_id IS NULL) AS orphan_sellers,
  (SELECT COUNT(*) FROM payments p LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL) AS orphan_payment_orders;

-- C. Grain-safe reconciliation. Item and payment facts are grouped first.
WITH item_order AS (
  SELECT order_id, SUM(price) AS merchandise_gmv_brl, SUM(freight_value) AS freight_brl
  FROM items GROUP BY order_id
), payment_order AS (
  SELECT order_id, SUM(payment_value) AS payment_value_brl
  FROM payments GROUP BY order_id
)
SELECT COUNT(*) AS orders,
       SUM(COALESCE(i.merchandise_gmv_brl, 0)) AS merchandise_gmv_brl,
       SUM(COALESCE(i.freight_brl, 0)) AS freight_brl,
       SUM(COALESCE(p.payment_value_brl, 0)) AS payment_value_brl
FROM orders o
LEFT JOIN item_order i USING(order_id)
LEFT JOIN payment_order p USING(order_id);

-- D. Delivery/review comparison at order grain. The source review_id is not unique.
WITH review_order AS (
  SELECT order_id, AVG(review_score) AS mean_review_score, COUNT(*) AS review_rows
  FROM reviews GROUP BY order_id
), delivery AS (
  SELECT order_id,
         date_diff('second', order_delivered_customer_date::TIMESTAMP,
                   order_estimated_delivery_date::TIMESTAMP) / 86400.0 AS estimate_minus_actual,
         date_diff('second', order_estimated_delivery_date::TIMESTAMP,
                   order_delivered_customer_date::TIMESTAMP) / 86400.0 AS actual_minus_estimate
  FROM orders
  WHERE order_status='delivered'
    AND order_delivered_customer_date IS NOT NULL
    AND order_estimated_delivery_date IS NOT NULL
)
SELECT CASE WHEN d.actual_minus_estimate > 0 THEN 'late' ELSE 'on_time_or_early' END AS delivery_group,
       COUNT(*) AS reviewed_orders,
       AVG(r.mean_review_score) AS mean_review_score,
       AVG(d.actual_minus_estimate) AS mean_delivery_variance_days
FROM delivery d JOIN review_order r USING(order_id)
GROUP BY delivery_group ORDER BY delivery_group;

-- E. Category GMV and distinct orders. A multi-category order appears in each relevant category.
SELECT COALESCE(t.product_category_name_english, p.product_category_name, '(unknown)') AS category,
       SUM(i.price) AS merchandise_gmv_brl,
       COUNT(*) AS item_lines,
       COUNT(DISTINCT i.order_id) AS orders
FROM items i JOIN products p USING(product_id)
LEFT JOIN category_translation t USING(product_category_name)
GROUP BY 1 ORDER BY merchandise_gmv_brl DESC;

-- F. Review identifier collisions; expected 814 repeated rows relative to distinct IDs.
SELECT COUNT(*) - COUNT(DISTINCT review_id) AS repeated_review_id_rows FROM reviews;

-- G. Customer RFM input at customer_unique_id grain. Quantiles have ties.
WITH item_order AS (
  SELECT order_id, SUM(price) AS monetary_brl FROM items GROUP BY order_id
), customer_orders AS (
  SELECT c.customer_unique_id, o.order_id, o.order_purchase_timestamp::TIMESTAMP AS purchased_at,
         COALESCE(i.monetary_brl,0) AS monetary_brl
  FROM orders o JOIN read_csv_auto('data/raw/olist_customers_dataset.csv', header=true) c USING(customer_id)
  LEFT JOIN item_order i USING(order_id)
)
SELECT customer_unique_id, COUNT(DISTINCT order_id) AS frequency,
       DATE_DIFF('day', MAX(purchased_at), (SELECT MAX(purchased_at) FROM customer_orders)) AS recency_days,
       SUM(monetary_brl) AS monetary_brl
FROM customer_orders GROUP BY customer_unique_id;
