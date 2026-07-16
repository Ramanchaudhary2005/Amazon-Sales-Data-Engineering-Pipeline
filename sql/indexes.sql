-- Create indexes on Foreign Keys to speed up joins
CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_sales_order_id ON sales(order_id);
CREATE INDEX idx_sales_sku ON sales(sku);

-- Create indexes for performance of aggregations and filtering
CREATE INDEX idx_orders_date ON orders(order_date);
CREATE INDEX idx_orders_status_group ON orders(order_status_group);
CREATE INDEX idx_products_category ON products(category);
CREATE INDEX idx_orders_year_month ON orders(year, month);
