-- Drop tables in reverse dependency order
DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

-- 1. Customers lookup table
CREATE TABLE customers (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    ship_city VARCHAR(255) NOT NULL,
    ship_state VARCHAR(255) NOT NULL,
    ship_postal_code VARCHAR(100) NOT NULL,
    ship_country VARCHAR(100) NOT NULL,
    CONSTRAINT uq_customer_address UNIQUE (ship_city, ship_state, ship_postal_code, ship_country)
);

-- 2. Products lookup table
CREATE TABLE products (
    sku VARCHAR(100) PRIMARY KEY,
    asin VARCHAR(50) NOT NULL,
    style VARCHAR(100),
    category VARCHAR(100),
    size VARCHAR(50)
);

-- 3. Orders header table
CREATE TABLE orders (
    order_id VARCHAR(100) PRIMARY KEY,
    customer_id INT NOT NULL,
    order_date DATE NOT NULL,
    status VARCHAR(100) NOT NULL,
    fulfilment VARCHAR(100) NOT NULL,
    sales_channel VARCHAR(100) NOT NULL,
    ship_service_level VARCHAR(100) NOT NULL,
    courier_status VARCHAR(100) NOT NULL,
    promotion_ids TEXT,
    b2b BOOLEAN NOT NULL,
    fulfilled_by VARCHAR(100),
    year INT NOT NULL,
    month INT NOT NULL,
    quarter INT NOT NULL,
    day_of_week VARCHAR(50) NOT NULL,
    weekend_flag BOOLEAN NOT NULL,
    order_status_group VARCHAR(100) NOT NULL,
    fulfilment_category VARCHAR(100) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

-- 4. Sales transaction line item table
CREATE TABLE sales (
    sales_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id VARCHAR(100) NOT NULL,
    sku VARCHAR(100) NOT NULL,
    qty INT NOT NULL,
    currency VARCHAR(10) NOT NULL,
    amount DECIMAL(12, 2) NOT NULL,
    revenue DECIMAL(12, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(order_id),
    FOREIGN KEY (sku) REFERENCES products(sku)
);
