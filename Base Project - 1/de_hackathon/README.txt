de_hackathon - Project 1 (SQL warehouse) + Project 2 (Python ETL)

project1_sql_warehouse/   01..07 .sql files (run in order; see the guide)
project2_python_etl/      Python code, tests, and the DATASETS in data/raw/
    data/raw/customers.csv, orders.csv          Day-1 dirty source data
    data/raw/customers_day2.csv, orders_day2.csv Day-2 data (changes + new orders)
    data/raw/products_fallback.json              offline copy of the products API
    output/                                      sample reject files from my test run
database/retail_dw_loaded_dump.sql  the warehouse AFTER Day 1 + Day 2 (restore with:
                                    mysql -u root -p < retail_dw_loaded_dump.sql)
Project1_and_Project2_Code_and_Guide.txt   full guide + explanation
*.png                                       architecture diagrams

Quick start: read the guide, run project1 01_schema.sql + 02_procedures.sql,
then in project2_python_etl: pip install -r requirements.txt, set DB_USER /
DB_PASSWORD, python main.py
