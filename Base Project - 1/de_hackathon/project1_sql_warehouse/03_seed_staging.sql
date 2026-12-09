-- =====================================================================
-- PROJECT 1 : File 03 - Small seed data so you can test WITHOUT Python
-- (In Project 2, Python will fill these staging tables automatically)
-- =====================================================================
USE retail_dw;

TRUNCATE TABLE stg_customers;
TRUNCATE TABLE stg_products;
TRUNCATE TABLE stg_orders;

INSERT INTO stg_customers (customer_id, customer_name, email, city, state, segment) VALUES
(1,  'Arun Kumar',    'arun@mail.com',    'Erode',      'Tamil Nadu', 'Consumer'),
(2,  'Divya Sri',     'divya@mail.com',   'Coimbatore', 'Tamil Nadu', 'Corporate'),
(3,  'Karthik R',     'karthik@mail.com', 'Chennai',    'Tamil Nadu', 'Consumer'),
(4,  'Meena S',       'meena@mail.com',   'Bengaluru',  'Karnataka',  'Home Office'),
(5,  'Rahul Verma',   'rahul@mail.com',   'Hyderabad',  'Telangana',  'Corporate'),
(6,  'Sneha P',       'sneha@mail.com',   'Kochi',      'Kerala',     'Consumer'),
(7,  'Vijay M',       'vijay@mail.com',   'Salem',      'Tamil Nadu', 'Consumer'),
(8,  'Anitha K',      'anitha@mail.com',  'Mumbai',     'Maharashtra','Corporate');

INSERT INTO stg_products (product_id, product_name, category, unit_price) VALUES
(101, 'Wireless Mouse',      'Electronics', 799.00),
(102, 'Mechanical Keyboard', 'Electronics', 2499.00),
(103, 'USB-C Hub',           'Electronics', 1299.00),
(104, 'Notebook Pack',       'Stationery',  249.00),
(105, 'Gel Pen Set',         'Stationery',  149.00),
(106, 'Backpack',            'Accessories', 1599.00),
(107, 'Water Bottle',        'Accessories', 399.00);

INSERT INTO stg_orders (order_id, order_line_no, order_date, customer_id, product_id, quantity, discount_pct, payment_method) VALUES
(1001, 1, '2025-01-05', 1, 101, 2, 0,  'UPI'),
(1001, 2, '2025-01-05', 1, 104, 5, 5,  'UPI'),
(1002, 1, '2025-01-18', 2, 102, 1, 10, 'Card'),
(1003, 1, '2025-02-02', 3, 103, 1, 0,  'Card'),
(1003, 2, '2025-02-02', 3, 105, 10, 0, 'Card'),
(1004, 1, '2025-02-14', 4, 106, 1, 15, 'UPI'),
(1005, 1, '2025-02-20', 5, 102, 2, 5,  'NetBanking'),
(1006, 1, '2025-03-03', 6, 107, 3, 0,  'UPI'),
(1007, 1, '2025-03-12', 1, 103, 1, 0,  'Card'),
(1008, 1, '2025-03-25', 7, 101, 1, 0,  'Cash'),
(1009, 1, '2025-04-04', 2, 106, 2, 10, 'Card'),
(1010, 1, '2025-04-15', 8, 102, 3, 12, 'NetBanking'),
(1010, 2, '2025-04-15', 8, 104, 20, 8, 'NetBanking'),
(1011, 1, '2025-05-09', 3, 107, 2, 0,  'UPI'),
(1012, 1, '2025-05-21', 5, 101, 4, 5,  'Card'),
(1013, 1, '2025-06-01', 1, 106, 1, 0,  'UPI'),
(1014, 1, '2025-06-17', 4, 105, 12, 0, 'Cash'),
(1015, 1, '2025-06-28', 99, 103, 2, 0, 'UPI');   -- customer 99 does not exist -> Unknown member
