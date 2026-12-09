-- =====================================================================
-- PROJECT 1 : File 07 - Prove the error handling + ROLLBACK works
-- customer_name is NOT NULL in dim_customer, so a NULL name will make
-- the ETL fail. sp_run_etl must roll back everything and log FAILED.
-- =====================================================================
USE retail_dw;

SELECT COUNT(*) AS fact_before FROM fact_sales;

INSERT INTO stg_customers (customer_id, customer_name, email, city, state, segment)
VALUES (500, NULL, 'bad@mail.com', 'Erode', 'Tamil Nadu', 'Consumer');
INSERT INTO stg_orders (order_id, order_line_no, order_date, customer_id, product_id, quantity, discount_pct, payment_method)
VALUES (9001, 1, '2025-08-01', 1, 101, 1, 0, 'UPI');

CALL sp_run_etl();

SELECT COUNT(*) AS fact_after_failed_run FROM fact_sales;   -- must equal fact_before
SELECT proc_name, status, message FROM etl_log ORDER BY log_id DESC LIMIT 1;
