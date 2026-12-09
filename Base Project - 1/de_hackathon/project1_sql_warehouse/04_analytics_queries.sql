-- =====================================================================
-- PROJECT 1 : File 04 - Analytics queries (JOINS, CTE, WINDOW FUNCTIONS)
-- =====================================================================
USE retail_dw;

-- Q1. Monthly revenue (basic star-schema join + GROUP BY)
SELECT d.year_no, d.month_no, d.month_name,
       COUNT(DISTINCT f.order_id) AS orders,
       SUM(f.net_amount)          AS revenue
FROM   fact_sales f
JOIN   dim_date d ON d.date_key = f.date_key
GROUP  BY d.year_no, d.month_no, d.month_name
ORDER  BY d.year_no, d.month_no;

-- Q2. Month-over-month growth using LAG()
WITH monthly AS (
    SELECT d.year_no, d.month_no, SUM(f.net_amount) AS revenue
    FROM   fact_sales f JOIN dim_date d ON d.date_key = f.date_key
    GROUP  BY d.year_no, d.month_no
)
SELECT year_no, month_no, revenue,
       LAG(revenue) OVER (ORDER BY year_no, month_no) AS prev_month_revenue,
       ROUND( (revenue - LAG(revenue) OVER (ORDER BY year_no, month_no))
              / LAG(revenue) OVER (ORDER BY year_no, month_no) * 100, 2) AS growth_pct
FROM   monthly;

-- Q3. Top 2 products per category (RANK inside each category)
WITH product_rev AS (
    SELECT p.category, p.product_name, SUM(f.net_amount) AS revenue
    FROM   fact_sales f JOIN dim_product p ON p.product_key = f.product_key
    GROUP  BY p.category, p.product_name
), ranked AS (
    SELECT category, product_name, revenue,
           RANK() OVER (PARTITION BY category ORDER BY revenue DESC) AS rnk
    FROM   product_rev
)
SELECT * FROM ranked WHERE rnk <= 2 ORDER BY category, rnk;

-- Q4. Running total of revenue (cumulative window)
SELECT d.full_date,
       SUM(f.net_amount) AS daily_revenue,
       SUM(SUM(f.net_amount)) OVER (ORDER BY d.full_date) AS running_total
FROM   fact_sales f JOIN dim_date d ON d.date_key = f.date_key
GROUP  BY d.full_date
ORDER  BY d.full_date;

-- Q5. Customer value segmentation with CTE + CASE
WITH cust AS (
    SELECT c.customer_id, c.customer_name,
           COUNT(DISTINCT f.order_id) AS orders,
           SUM(f.net_amount)          AS lifetime_value
    FROM   fact_sales f JOIN dim_customer c ON c.customer_key = f.customer_key
    GROUP  BY c.customer_id, c.customer_name
)
SELECT customer_id, customer_name, orders, lifetime_value,
       CASE WHEN lifetime_value >= 5000 THEN 'Gold'
            WHEN lifetime_value >= 2000 THEN 'Silver'
            ELSE 'Bronze' END AS tier,
       DENSE_RANK() OVER (ORDER BY lifetime_value DESC) AS value_rank
FROM   cust
ORDER  BY lifetime_value DESC;

-- Q6. Revenue by payment method and weekday vs weekend
SELECT f.payment_method,
       SUM(CASE WHEN d.is_weekend = 1 THEN f.net_amount ELSE 0 END) AS weekend_revenue,
       SUM(CASE WHEN d.is_weekend = 0 THEN f.net_amount ELSE 0 END) AS weekday_revenue
FROM   fact_sales f JOIN dim_date d ON d.date_key = f.date_key
GROUP  BY f.payment_method;

-- Q7. SCD2 history: see every version of a customer
SELECT customer_key, customer_id, customer_name, city, segment,
       effective_start_date, effective_end_date, is_current, version_no
FROM   dim_customer
WHERE  customer_id > 0
ORDER  BY customer_id, version_no;
