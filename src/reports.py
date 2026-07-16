import pandas as pd
import time
from src.config import logger, REPORTS_DIR
from src.database import get_db_engine

def generate_reports() -> int:
    """
    Executes reporting queries on the MySQL database views and direct tables,
    then exports them as CSV deliverables to the reports/ directory.
    
    Returns:
        int: Number of generated reports.
    """
    logger.info("Reports generation step started")
    start_time = time.time()
    
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    engine = get_db_engine(connect_to_db=True)
    
    # Dictionary mapping report names to SQL queries and output files
    report_queries = {
        "Monthly Sales": (
            "SELECT * FROM view_monthly_sales;",
            REPORTS_DIR / "monthly_sales.csv"
        ),
        "Top Products": (
            "SELECT * FROM view_top_products LIMIT 100;",
            REPORTS_DIR / "top_products.csv"
        ),
        "Sales by State": (
            "SELECT * FROM view_state_sales;",
            REPORTS_DIR / "state_sales.csv"
        ),
        "Cancelled Orders": (
            "SELECT * FROM view_cancelled_orders;",
            REPORTS_DIR / "cancelled_orders.csv"
        ),
        "Average Order Value": (
            """
            SELECT 
                COUNT(DISTINCT o.order_id) AS total_orders,
                SUM(s.revenue) AS total_revenue,
                SUM(s.revenue) / COUNT(DISTINCT o.order_id) AS average_order_value
            FROM orders o
            JOIN sales s ON o.order_id = s.order_id
            WHERE o.order_status_group != 'Cancelled';
            """,
            REPORTS_DIR / "average_order_value.csv"
        ),
        "B2B vs B2C Sales": (
            """
            SELECT 
                CASE WHEN o.b2b = 1 THEN 'B2B' ELSE 'B2C' END AS sales_segment,
                COUNT(DISTINCT o.order_id) AS total_orders,
                SUM(s.qty) AS total_qty_sold,
                SUM(s.revenue) AS total_revenue,
                SUM(s.revenue) / COUNT(DISTINCT o.order_id) AS avg_order_value
            FROM orders o
            JOIN sales s ON o.order_id = s.order_id
            GROUP BY o.b2b;
            """,
            REPORTS_DIR / "b2b_vs_b2c_sales.csv"
        ),
        "Top Cities": (
            """
            SELECT 
                c.ship_city,
                c.ship_state,
                COUNT(DISTINCT o.order_id) AS total_orders,
                SUM(s.revenue) AS total_revenue
            FROM orders o
            JOIN sales s ON o.order_id = s.order_id
            JOIN customers c ON o.customer_id = c.customer_id
            GROUP BY c.ship_city, c.ship_state
            ORDER BY total_revenue DESC
            LIMIT 10;
            """,
            REPORTS_DIR / "top_cities.csv"
        )
    }
    
    reports_count = 0
    try:
        for report_name, (query, file_path) in report_queries.items():
            logger.info(f"Generating report: {report_name} -> {file_path.name}")
            report_start = time.time()
            
            # Execute query and load into dataframe
            df_report = pd.read_sql(query, con=engine)
            
            # Export to CSV
            df_report.to_csv(file_path, index=False)
            
            report_duration = time.time() - report_start
            logger.info(f"Report '{report_name}' exported successfully in {report_duration:.2f}s ({len(df_report)} rows)")
            reports_count += 1
            
        duration = time.time() - start_time
        logger.info(f"Reports generation completed. Generated {reports_count} reports in {duration:.2f}s")
        return reports_count
        
    except Exception as e:
        logger.error(f"Error during report generation: {e}")
        raise e
    finally:
        engine.dispose()

if __name__ == "__main__":
    generate_reports()
