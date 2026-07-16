import sqlalchemy as sa
import pandas as pd
from pathlib import Path
from src.config import (
    logger, DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, SQL_DIR
)

def get_db_engine(connect_to_db=True) -> sa.Engine:
    """
    Creates and returns a SQLAlchemy engine for MySQL connection.
    
    Args:
        connect_to_db (bool): If True, connects directly to DB_NAME database. 
                              If False, connects to MySQL server without database specified.
    """
    # Escaping password if necessary
    escaped_password = sa.URL.create(
        drivername="mysql+pymysql",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME if connect_to_db else None
    )
    return sa.create_engine(escaped_password)

def initialize_database():
    """
    Creates the database if it doesn't exist, runs DDL scripts 
    (tables, indexes, views) to prepare the schema.
    """
    logger.info("Initializing database schema")
    
    # Step 1: Connect to server without DB to create database
    server_engine = get_db_engine(connect_to_db=False)
    with server_engine.connect() as conn:
        conn.execute(sa.text(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`"))
        logger.info(f"Database '{DB_NAME}' verified/created successfully.")
    server_engine.dispose()
    
    # Step 2: Connect to the specific DB to run DDLs
    db_engine = get_db_engine(connect_to_db=True)
    
    # Helper to read and execute SQL file
    def execute_sql_file(file_path: Path):
        logger.info(f"Running SQL script: {file_path.name}")
        with open(file_path, "r", encoding="utf-8") as f:
            sql_script = f.read()
            
        # Split sql script into individual queries by semicolon
        # Taking care of empty statements
        statements = sql_script.split(";")
        with db_engine.begin() as conn:
            for stmt in statements:
                stmt_clean = stmt.strip()
                if stmt_clean:
                    conn.execute(sa.text(stmt_clean))
                    
    execute_sql_file(SQL_DIR / "tables.sql")
    execute_sql_file(SQL_DIR / "indexes.sql")
    execute_sql_file(SQL_DIR / "views.sql")
    
    logger.info("Database schema, indexes, and views initialized successfully.")
    db_engine.dispose()

def load_data_to_mysql(df: pd.DataFrame):
    """
    Normalizes the transformed DataFrame and loads it into the MySQL database tables:
    1. customers
    2. products
    3. orders
    4. sales
    
    Args:
        df (pd.DataFrame): Transformed sales DataFrame.
    """
    logger.info("Database loading step started")
    
    # Re-initialize tables
    initialize_database()
    
    engine = get_db_engine(connect_to_db=True)
    
    try:
        # Ensure ship_postal_code is a clean string (remove .0 from floats)
        df['ship_postal_code'] = df['ship_postal_code'].apply(
            lambda x: str(int(float(x))) if pd.notnull(x) and str(x) not in ['Unknown', 'nan', ''] else str(x)
        )
        
        # --- 1. Load Customers Lookup ---
        logger.info("Normalizing and loading 'customers' table")
        customer_cols = ['ship_city', 'ship_state', 'ship_postal_code', 'ship_country']
        unique_customers = df[customer_cols].drop_duplicates().copy()
        
        # Write customers to DB
        unique_customers.to_sql(
            name='customers',
            con=engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=5000
        )
        logger.info(f"Loaded {len(unique_customers)} unique customers.")
        
        # Query back customers with IDs to map them
        db_customers = pd.read_sql("SELECT customer_id, ship_city, ship_state, ship_postal_code, ship_country FROM customers", con=engine)
        
        # Ensure matching types for merge
        db_customers['ship_postal_code'] = db_customers['ship_postal_code'].astype(str)
        df['ship_postal_code'] = df['ship_postal_code'].astype(str)
        
        # Merge back to get customer_id
        df_mapped = df.merge(db_customers, on=customer_cols, how='inner')
        logger.info(f"Successfully mapped customer IDs to {len(df_mapped)} sales records.")
        
        # --- 2. Load Products Lookup ---
        logger.info("Normalizing and loading 'products' table")
        product_cols = ['sku', 'asin', 'style', 'category', 'size']
        # De-duplicate on 'sku' (Primary Key) to ensure uniqueness
        unique_products = df_mapped[product_cols].drop_duplicates(subset=['sku'], keep='first').copy()
        
        unique_products.to_sql(
            name='products',
            con=engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=5000
        )
        logger.info(f"Loaded {len(unique_products)} unique products.")
        
        # --- 3. Load Orders Table ---
        logger.info("Normalizing and loading 'orders' table")
        order_cols = [
            'order_id', 'customer_id', 'date', 'status', 'fulfilment', 'sales_channel',
            'ship_service_level', 'courier_status', 'promotion_ids', 'b2b', 'fulfilled_by',
            'year', 'month', 'quarter', 'day_of_week', 'weekend_flag', 'order_status_group',
            'fulfilment_category'
        ]
        # Deduplicate on order_id (Primary Key)
        unique_orders = df_mapped[order_cols].drop_duplicates(subset=['order_id']).copy()
        unique_orders.rename(columns={'date': 'order_date'}, inplace=True)
        
        unique_orders.to_sql(
            name='orders',
            con=engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=2000
        )
        logger.info(f"Loaded {len(unique_orders)} unique orders.")
        
        # --- 4. Load Sales Table ---
        logger.info("Loading 'sales' transaction table")
        sales_cols = ['order_id', 'sku', 'qty', 'currency', 'amount', 'revenue']
        sales_df = df_mapped[sales_cols].copy()
        
        sales_df.to_sql(
            name='sales',
            con=engine,
            if_exists='append',
            index=False,
            method='multi',
            chunksize=2000
        )
        logger.info(f"Loaded {len(sales_df)} line-item transaction records into 'sales'.")
        
        logger.info("Successfully loaded all data into normalized MySQL tables.")
        
    except Exception as e:
        logger.error(f"Error loading data to MySQL: {e}")
        raise e
    finally:
        engine.dispose()

if __name__ == "__main__":
    # Test initialization
    initialize_database()
