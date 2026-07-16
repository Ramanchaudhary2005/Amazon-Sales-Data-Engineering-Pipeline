-- 1. View for Monthly Sales Performance
CREATE OR REPLACE VIEW view_monthly_sales AS
SELECT 
    o.year,
    o.month,
    DATE_FORMAT(o.order_date, '%Y-%m') AS month_year,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(s.qty) AS total_items_sold,
    SUM(s.revenue) AS total_revenue
FROM orders o
JOIN sales s ON o.order_id = s.order_id
GROUP BY o.year, o.month, month_year
ORDER BY o.year DESC, o.month DESC;

-- 2. View for Product Sales Performance
CREATE OR REPLACE VIEW view_top_products AS
SELECT 
    s.sku,
    p.asin,
    p.category,
    p.style,
    SUM(s.qty) AS total_qty_sold,
    SUM(s.revenue) AS total_revenue
FROM sales s
JOIN products p ON s.sku = p.sku
GROUP BY s.sku, p.asin, p.category, p.style
ORDER BY total_qty_sold DESC;

-- 3. View for State-wise Sales Aggregates
CREATE OR REPLACE VIEW view_state_sales AS
SELECT 
    c.ship_state,
    c.ship_country,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(s.qty) AS total_items_sold,
    SUM(s.revenue) AS total_revenue
FROM orders o
JOIN sales s ON o.order_id = s.order_id
JOIN customers c ON o.customer_id = c.customer_id
GROUP BY c.ship_state, c.ship_country
ORDER BY total_revenue DESC;

-- 4. View for Cancelled Orders Analytics
CREATE OR REPLACE VIEW view_cancelled_orders AS
SELECT 
    o.status AS order_status,
    COUNT(DISTINCT o.order_id) AS cancelled_orders_count,
    SUM(s.qty) AS cancelled_items_qty,
    SUM(s.amount) AS potential_lost_revenue
FROM orders o
JOIN sales s ON o.order_id = s.order_id
WHERE o.order_status_group = 'Cancelled'
GROUP BY o.status
ORDER BY cancelled_orders_count DESC;
