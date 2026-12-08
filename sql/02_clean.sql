-- Fix the problems found in the raw files and load the clean tables.

-- Region names arrive with stray spaces and mixed case (" south", "SOUTH").
INSERT INTO customers (customer_id, segment, region)
SELECT customer_id,
       segment,
       UPPER(SUBSTR(TRIM(region), 1, 1)) || LOWER(SUBSTR(TRIM(region), 2))
FROM raw_customers;

INSERT INTO products (product_id, product_name, category, unit_cost)
SELECT product_id, TRIM(product_name), category, CAST(unit_cost AS REAL)
FROM raw_products;

-- Some dates are DD/MM/YYYY. Some orders were exported twice, so keep one row each.
INSERT INTO orders (order_id, order_date, customer_id, channel)
SELECT order_id, order_date, customer_id, channel
FROM (
    SELECT order_id,
           CASE
               WHEN order_date LIKE '__/__/____'
                   THEN SUBSTR(order_date, 7, 4) || '-' || SUBSTR(order_date, 4, 2) || '-' || SUBSTR(order_date, 1, 2)
               ELSE order_date
           END AS order_date,
           customer_id,
           channel,
           ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid) AS copy_no
    FROM raw_orders
)
WHERE copy_no = 1;

-- A blank discount means no discount. Lines with zero quantity are entry errors.
INSERT INTO order_items (order_id, product_id, quantity, unit_price, discount)
SELECT order_id,
       product_id,
       CAST(quantity AS INTEGER),
       CAST(unit_price AS REAL),
       CAST(COALESCE(NULLIF(TRIM(discount), ''), '0') AS REAL)
FROM raw_order_items
WHERE CAST(quantity AS INTEGER) > 0;

INSERT INTO targets (region, year, target_revenue)
SELECT region, CAST(year AS INTEGER), CAST(target_revenue AS REAL)
FROM raw_targets;

-- One row per order line, with everything the analysis and dashboard need.
CREATE VIEW v_sales AS
SELECT o.order_id,
       o.order_date,
       CAST(SUBSTR(o.order_date, 1, 4) AS INTEGER)                    AS year,
       SUBSTR(o.order_date, 1, 7)                                     AS month,
       o.customer_id,
       c.segment,
       c.region,
       o.channel,
       p.product_name,
       p.category,
       i.quantity,
       i.discount,
       ROUND(i.quantity * i.unit_price * (1 - i.discount), 2)         AS revenue,
       ROUND(i.quantity * (i.unit_price * (1 - i.discount) - p.unit_cost), 2) AS profit
FROM order_items i
JOIN orders o    ON o.order_id = i.order_id
JOIN customers c ON c.customer_id = o.customer_id
JOIN products p  ON p.product_id = i.product_id;
