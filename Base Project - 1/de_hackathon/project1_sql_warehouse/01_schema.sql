-- =====================================================================
-- PROJECT 1 : SQL DATA WAREHOUSE  (Retail Star Schema)
-- File 01 : Create database, staging, dimensions, fact, and ETL log
-- Works on MySQL 8.x (also tested on MariaDB 10.11)
-- =====================================================================

DROP DATABASE IF EXISTS retail_dw;
CREATE DATABASE retail_dw CHARACTER SET utf8mb4;
USE retail_dw;

-- ---------------------------------------------------------------------
-- 1. STAGING LAYER  (raw copy of source data, no keys, no constraints)
--    Truncated and reloaded on every ETL run.
-- ---------------------------------------------------------------------
CREATE TABLE stg_customers (
    customer_id    INT,
    customer_name  VARCHAR(100),
    email          VARCHAR(150),
    city           VARCHAR(80),
    state          VARCHAR(80),
    segment        VARCHAR(30),
    loaded_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE stg_products (
    product_id     INT,
    product_name   VARCHAR(200),
    category       VARCHAR(80),
    unit_price     DECIMAL(10,2),
    loaded_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE stg_orders (
    order_id        INT,
    order_line_no   INT,
    order_date      DATE,
    customer_id     INT,
    product_id      INT,
    quantity        INT,
    discount_pct    DECIMAL(5,2),
    payment_method  VARCHAR(30),
    loaded_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ---------------------------------------------------------------------
-- 2. DIMENSION TABLES
-- ---------------------------------------------------------------------

-- 2a. Date dimension (filled by sp_populate_dim_date)
CREATE TABLE dim_date (
    date_key      INT          PRIMARY KEY,      -- 20250131 style smart key
    full_date     DATE         NOT NULL UNIQUE,
    day_of_month  TINYINT      NOT NULL,
    day_name      VARCHAR(10)  NOT NULL,
    week_of_year  TINYINT      NOT NULL,
    month_no      TINYINT      NOT NULL,
    month_name    VARCHAR(10)  NOT NULL,
    quarter_no    TINYINT      NOT NULL,
    year_no       SMALLINT     NOT NULL,
    is_weekend    TINYINT(1)   NOT NULL
);

-- 2b. Product dimension  -> SCD TYPE 1 (overwrite on change)
CREATE TABLE dim_product (
    product_key   INT AUTO_INCREMENT PRIMARY KEY,   -- surrogate key
    product_id    INT           NOT NULL UNIQUE,    -- natural / business key
    product_name  VARCHAR(200)  NOT NULL,
    category      VARCHAR(80)   NOT NULL,
    unit_price    DECIMAL(10,2) NOT NULL,
    updated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 2c. Customer dimension -> SCD TYPE 2 (keep full history)
CREATE TABLE dim_customer (
    customer_key          INT AUTO_INCREMENT PRIMARY KEY,   -- surrogate key
    customer_id           INT          NOT NULL,            -- natural key
    customer_name         VARCHAR(100) NOT NULL,
    email                 VARCHAR(150),
    city                  VARCHAR(80),
    state                 VARCHAR(80),
    segment               VARCHAR(30),
    effective_start_date  DATE         NOT NULL,
    effective_end_date    DATE         NOT NULL DEFAULT '9999-12-31',
    is_current            TINYINT(1)   NOT NULL DEFAULT 1,
    version_no            INT          NOT NULL DEFAULT 1,
    INDEX idx_cust_nk (customer_id, is_current)
);

-- 2d. "Unknown" members: used when a fact row has a missing/unknown key
INSERT INTO dim_product  (product_key, product_id, product_name, category, unit_price)
VALUES (-1, -1, 'Unknown Product', 'Unknown', 0.00);

INSERT INTO dim_customer (customer_key, customer_id, customer_name, email, city, state,
                          segment, effective_start_date, effective_end_date, is_current, version_no)
VALUES (-1, -1, 'Unknown Customer', NULL, 'Unknown', 'Unknown', 'Unknown',
        '1900-01-01', '9999-12-31', 1, 1);

-- ---------------------------------------------------------------------
-- 3. FACT TABLE  (grain = ONE ORDER LINE)
-- ---------------------------------------------------------------------
CREATE TABLE fact_sales (
    sales_key        BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id         INT           NOT NULL,          -- degenerate dimension
    order_line_no    INT           NOT NULL,          -- degenerate dimension
    date_key         INT           NOT NULL,
    customer_key     INT           NOT NULL,
    product_key      INT           NOT NULL,
    payment_method   VARCHAR(30),
    quantity         INT           NOT NULL,          -- additive measure
    unit_price       DECIMAL(10,2) NOT NULL,          -- price at time of sale
    discount_pct     DECIMAL(5,2)  NOT NULL,          -- non-additive measure
    gross_amount     DECIMAL(12,2) NOT NULL,          -- additive
    discount_amount  DECIMAL(12,2) NOT NULL,          -- additive
    net_amount       DECIMAL(12,2) NOT NULL,          -- additive
    etl_loaded_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_order_line (order_id, order_line_no),   -- stops duplicate loads
    KEY idx_fact_date (date_key),
    KEY idx_fact_customer (customer_key),
    KEY idx_fact_product (product_key),
    CONSTRAINT fk_fact_date     FOREIGN KEY (date_key)     REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_customer FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
    CONSTRAINT fk_fact_product  FOREIGN KEY (product_key)  REFERENCES dim_product(product_key)
);

-- ---------------------------------------------------------------------
-- 4. ETL AUDIT LOG
-- ---------------------------------------------------------------------
CREATE TABLE etl_log (
    log_id         INT AUTO_INCREMENT PRIMARY KEY,
    proc_name      VARCHAR(60),
    status         VARCHAR(10),          -- SUCCESS / FAILED
    rows_affected  INT,
    message        TEXT,
    logged_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
ggggggg