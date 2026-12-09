-- =====================================================================
-- PROJECT 1 : File 02 - Stored procedures (the ETL logic lives here)
-- Run this file with the mysql client (it uses DELIMITER).
-- =====================================================================
USE retail_dw;

DROP PROCEDURE IF EXISTS sp_populate_dim_date;
DROP PROCEDURE IF EXISTS sp_load_dim_product;
DROP PROCEDURE IF EXISTS sp_load_dim_customer_scd2;
DROP PROCEDURE IF EXISTS sp_load_fact_sales;
DROP PROCEDURE IF EXISTS sp_run_etl;

DELIMITER $$

-- ---------------------------------------------------------------------
-- A. Fill the date dimension between two dates (loop / control flow)
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_populate_dim_date(IN p_start DATE, IN p_end DATE)
BEGIN
    DECLARE v_d DATE;
    SET v_d = p_start;
    WHILE v_d <= p_end DO
        INSERT IGNORE INTO dim_date
            (date_key, full_date, day_of_month, day_name, week_of_year,
             month_no, month_name, quarter_no, year_no, is_weekend)
        VALUES
            (CAST(DATE_FORMAT(v_d, '%Y%m%d') AS UNSIGNED), v_d, DAY(v_d), DAYNAME(v_d),
             WEEK(v_d, 3), MONTH(v_d), MONTHNAME(v_d), QUARTER(v_d), YEAR(v_d),
             IF(DAYOFWEEK(v_d) IN (1, 7), 1, 0));
        SET v_d = DATE_ADD(v_d, INTERVAL 1 DAY);
    END WHILE;
END$$

-- ---------------------------------------------------------------------
-- B. Product dimension : SCD TYPE 1  (insert new, overwrite changed)
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_load_dim_product()
BEGIN
    INSERT INTO dim_product (product_id, product_name, category, unit_price)
    SELECT product_id, product_name, category, unit_price
    FROM   stg_products
    WHERE  product_id IS NOT NULL
    ON DUPLICATE KEY UPDATE
        product_name = VALUES(product_name),
        category     = VALUES(category),
        unit_price   = VALUES(unit_price);

    INSERT INTO etl_log (proc_name, status, rows_affected, message)
    VALUES ('sp_load_dim_product', 'SUCCESS', ROW_COUNT(), 'SCD1 upsert done');
END$$

-- ---------------------------------------------------------------------
-- C. Customer dimension : SCD TYPE 2  (keep history of changes)
--    Tracked columns: city, state, segment
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_load_dim_customer_scd2()
BEGIN
    DECLARE v_expired INT DEFAULT 0;
    DECLARE v_inserted INT DEFAULT 0;

    -- Step 1: close the current row when a tracked attribute changed
    --         (<=> is the NULL-safe equality operator)
    UPDATE dim_customer d
    JOIN   stg_customers s ON s.customer_id = d.customer_id
    SET    d.effective_end_date = CURRENT_DATE(),
           d.is_current         = 0
    WHERE  d.is_current = 1
      AND  NOT (d.city    <=> s.city
            AND d.state   <=> s.state
            AND d.segment <=> s.segment);
    SET v_expired = ROW_COUNT();

    -- Step 2: insert a fresh current row for (a) brand-new customers and
    --         (b) customers whose row was just closed in step 1
    INSERT INTO dim_customer
        (customer_id, customer_name, email, city, state, segment,
         effective_start_date, effective_end_date, is_current, version_no)
    SELECT s.customer_id, s.customer_name, s.email, s.city, s.state, s.segment,
           CURRENT_DATE(), '9999-12-31', 1, COALESCE(v.max_ver, 0) + 1
    FROM   stg_customers s
    LEFT JOIN (SELECT customer_id, MAX(version_no) AS max_ver
               FROM dim_customer GROUP BY customer_id) v
           ON v.customer_id = s.customer_id
    WHERE  s.customer_id IS NOT NULL
      AND  NOT EXISTS (SELECT 1 FROM dim_customer d
                       WHERE d.customer_id = s.customer_id AND d.is_current = 1);
    SET v_inserted = ROW_COUNT();

    -- Step 3 (SCD1 style): name/email corrections overwrite in place
    UPDATE dim_customer d
    JOIN   stg_customers s ON s.customer_id = d.customer_id
    SET    d.customer_name = s.customer_name,
           d.email         = s.email
    WHERE  d.is_current = 1;

    INSERT INTO etl_log (proc_name, status, rows_affected, message)
    VALUES ('sp_load_dim_customer_scd2', 'SUCCESS', v_inserted,
            CONCAT('expired=', v_expired, ', new_versions_inserted=', v_inserted));
END$$

-- ---------------------------------------------------------------------
-- D. Fact table : INCREMENTAL load (only order lines not already loaded)
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_load_fact_sales()
BEGIN
    INSERT INTO fact_sales
        (order_id, order_line_no, date_key, customer_key, product_key,
         payment_method, quantity, unit_price, discount_pct,
         gross_amount, discount_amount, net_amount)
    SELECT  o.order_id,
            o.order_line_no,
            dd.date_key,
            COALESCE(dc.customer_key, -1),            -- unknown member if missing
            COALESCE(dp.product_key,  -1),
            o.payment_method,
            o.quantity,
            COALESCE(dp.unit_price, 0),
            COALESCE(o.discount_pct, 0),
            ROUND(o.quantity * COALESCE(dp.unit_price, 0), 2),
            ROUND(o.quantity * COALESCE(dp.unit_price, 0) * COALESCE(o.discount_pct, 0) / 100, 2),
            ROUND(o.quantity * COALESCE(dp.unit_price, 0) * (1 - COALESCE(o.discount_pct, 0) / 100), 2)
    FROM    stg_orders o
    JOIN    dim_date dd          ON dd.full_date   = o.order_date
    LEFT JOIN dim_customer dc    ON dc.customer_id = o.customer_id AND dc.is_current = 1
    LEFT JOIN dim_product  dp    ON dp.product_id  = o.product_id
    WHERE   NOT EXISTS (SELECT 1 FROM fact_sales f
                        WHERE f.order_id = o.order_id
                          AND f.order_line_no = o.order_line_no);

    INSERT INTO etl_log (proc_name, status, rows_affected, message)
    VALUES ('sp_load_fact_sales', 'SUCCESS', ROW_COUNT(), 'incremental fact load done');
END$$

-- ---------------------------------------------------------------------
-- E. Master procedure : runs everything in one transaction with
--    exception handling. If anything fails -> ROLLBACK + log the error.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_run_etl()
BEGIN
    DECLARE v_msg TEXT DEFAULT '';

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_msg = MESSAGE_TEXT;
        ROLLBACK;
        INSERT INTO etl_log (proc_name, status, rows_affected, message)
        VALUES ('sp_run_etl', 'FAILED', 0, v_msg);
    END;

    START TRANSACTION;
        CALL sp_load_dim_product();
        CALL sp_load_dim_customer_scd2();
        CALL sp_load_fact_sales();
        INSERT INTO etl_log (proc_name, status, rows_affected, message)
        VALUES ('sp_run_etl', 'SUCCESS', 0, 'full ETL run finished');
    COMMIT;
END$$

DELIMITER ;

-- Fill the calendar once (2024 to 2027)
CALL sp_populate_dim_date('2024-01-01', '2027-12-31');
