-- Raw tables hold the CSV files exactly as received (everything as text).
-- Clean tables are typed, keyed and indexed.

DROP VIEW IF EXISTS v_sales;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS targets;

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    segment     TEXT NOT NULL,
    region      TEXT NOT NULL
);

CREATE TABLE products (
    product_id   TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    unit_cost    REAL NOT NULL CHECK (unit_cost > 0)
);

CREATE TABLE orders (
    order_id    TEXT PRIMARY KEY,
    order_date  TEXT NOT NULL,              -- ISO format, YYYY-MM-DD
    customer_id TEXT NOT NULL REFERENCES customers (customer_id),
    channel     TEXT NOT NULL
);

CREATE TABLE order_items (
    order_id   TEXT    NOT NULL REFERENCES orders (order_id),
    product_id TEXT    NOT NULL REFERENCES products (product_id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL    NOT NULL CHECK (unit_price > 0),
    discount   REAL    NOT NULL CHECK (discount BETWEEN 0 AND 1),
    PRIMARY KEY (order_id, product_id)
);

CREATE TABLE targets (
    region         TEXT    NOT NULL,
    year           INTEGER NOT NULL,
    target_revenue REAL    NOT NULL,
    PRIMARY KEY (region, year)
);

CREATE INDEX idx_orders_date ON orders (order_date);
CREATE INDEX idx_orders_customer ON orders (customer_id);
CREATE INDEX idx_items_product ON order_items (product_id);
