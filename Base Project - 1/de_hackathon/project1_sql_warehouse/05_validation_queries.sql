-- =====================================================================
-- PROJECT 1 : File 05 - Data validation and reconciliation queries
-- Every query below should return "PASS" (or zero bad rows).
-- =====================================================================
USE retail_dw;

-- V1. Row count reconciliation: staging vs fact (valid dates only)
SELECT s.stg_rows, f.fact_rows,
       IF(s.stg_rows = f.fact_rows, 'PASS', 'FAIL') AS result
FROM  (SELECT COUNT(*) stg_rows FROM stg_orders o
       JOIN dim_date d ON d.full_date = o.order_date) s,
      (SELECT COUNT(*) fact_rows FROM fact_sales) f;

-- V2. Amount reconciliation: recompute revenue from staging and compare
SELECT ROUND(SUM(o.quantity * p.unit_price * (1 - o.discount_pct/100)), 2) AS expected_net,
       (SELECT ROUND(SUM(net_amount), 2) FROM fact_sales
        WHERE product_key <> -1)                                          AS actual_net
FROM   stg_orders o JOIN dim_product p ON p.product_id = o.product_id;

-- V3. Duplicate check on the fact grain (expect 0 rows)
SELECT order_id, order_line_no, COUNT(*) AS cnt
FROM   fact_sales
GROUP  BY order_id, order_line_no
HAVING COUNT(*) > 1;

-- V4. Orphan check: fact rows pointing to missing dimension rows (expect 0)
SELECT COUNT(*) AS orphan_rows
FROM   fact_sales f
LEFT JOIN dim_customer c ON c.customer_key = f.customer_key
LEFT JOIN dim_product  p ON p.product_key  = f.product_key
LEFT JOIN dim_date     d ON d.date_key     = f.date_key
WHERE  c.customer_key IS NULL OR p.product_key IS NULL OR d.date_key IS NULL;

-- V5. Facts that landed on the "Unknown" member (data quality KPI)
SELECT SUM(customer_key = -1) AS unknown_customer_rows,
       SUM(product_key  = -1) AS unknown_product_rows
FROM   fact_sales;

-- V6. Exactly ONE current row per customer (expect 0 rows)
SELECT customer_id, COUNT(*) AS current_rows
FROM   dim_customer
WHERE  is_current = 1
GROUP  BY customer_id
HAVING COUNT(*) <> 1;

-- V7. NULL / invalid value checks in the fact (expect 0)
SELECT COUNT(*) AS bad_rows
FROM   fact_sales
WHERE  quantity <= 0 OR unit_price < 0 OR net_amount < 0 OR discount_pct NOT BETWEEN 0 AND 100;

-- V8. ETL audit trail
SELECT * FROM etl_log ORDER BY log_id DESC LIMIT 10;
