-- =====================================================================
-- PROJECT 1 : File 06 - Prove SCD2 and incremental load work
-- Run AFTER the first CALL sp_run_etl()
-- =====================================================================
USE retail_dw;

-- Day 2 customer feed: customer 1 moved to Chennai, customer 4 became Corporate,
-- and a brand-new customer 9 arrived.
TRUNCATE TABLE stg_customers;
INSERT INTO stg_customers (customer_id, customer_name, email, city, state, segment) VALUES
(1, 'Arun Kumar',  'arun@mail.com',   'Chennai',    'Tamil Nadu', 'Consumer'),
(2, 'Divya Sri',   'divya@mail.com',  'Coimbatore', 'Tamil Nadu', 'Corporate'),
(3, 'Karthik R',   'karthik@mail.com','Chennai',    'Tamil Nadu', 'Consumer'),
(4, 'Meena S',     'meena@mail.com',  'Bengaluru',  'Karnataka',  'Corporate'),
(5, 'Rahul Verma', 'rahul@mail.com',  'Hyderabad',  'Telangana',  'Corporate'),
(6, 'Sneha P',     'sneha@mail.com',  'Kochi',      'Kerala',     'Consumer'),
(7, 'Vijay M',     'vijay@mail.com',  'Salem',      'Tamil Nadu', 'Consumer'),
(8, 'Anitha K',    'anitha@mail.com', 'Mumbai',     'Maharashtra','Corporate'),
(9, 'Ishaan T',    'ishaan@mail.com', 'Pune',       'Maharashtra','Consumer');

-- Day 2 orders: two new lines (old lines are still in staging -> must NOT duplicate)
INSERT INTO stg_orders (order_id, order_line_no, order_date, customer_id, product_id, quantity, discount_pct, payment_method) VALUES
(1016, 1, '2025-07-02', 1, 102, 1, 5,  'Card'),
(1017, 1, '2025-07-09', 9, 107, 4, 0,  'UPI');

CALL sp_run_etl();

SELECT * FROM dim_customer WHERE customer_id IN (1, 4, 9) ORDER BY customer_id, version_no;
SELECT COUNT(*) AS fact_rows_after_day2 FROM fact_sales;   -- expect 20, not 38
