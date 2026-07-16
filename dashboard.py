import streamlit as st
import pandas as pd
import numpy as np
import time
import sqlalchemy as sa
import plotly.express as px
from pathlib import Path
import os
import sys

# Add project root to python path
project_root = Path(__file__).resolve().parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.config import (
    DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME,
    REPORTS_DIR, PROCESSED_CSV_PATH, CLEANED_CSV_PATH, PIPELINE_LOG_PATH
)
from src.pipeline import run_pipeline

# Page Configuration
st.set_page_config(
    page_title="Amazon Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply Styling
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.05);
        border-left: 5px solid #ff9900;
        margin-bottom: 15px;
    }
    .metric-value {
        font-size: 24px;
        font-weight: bold;
        color: #111;
    }
    .metric-label {
        font-size: 14px;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- DATA LOADING FUNCTIONS -----------------

def get_db_connection():
    """Attempts to establish connection to MySQL database."""
    try:
        # First check if we can reach the MySQL server at all (without specifying a database)
        server_url = sa.URL.create(
            drivername="mysql+pymysql",
            username=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT,
            database=None
        )
        server_engine = sa.create_engine(server_url, connect_args={"connect_timeout": 3})
        with server_engine.connect() as conn:
            # Check if our target database exists
            result = conn.execute(sa.text(f"SHOW DATABASES LIKE '{DB_NAME}'"))
            db_exists = result.fetchone() is not None
        server_engine.dispose()
        
        if not db_exists:
            # Server is reachable but database doesn't exist yet — return a special marker
            return "server_only"
        
        # Database exists, connect to it
        db_url = sa.URL.create(
            drivername="mysql+pymysql",
            username=DB_USER,
            password=DB_PASSWORD,
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME
        )
        engine = sa.create_engine(db_url, connect_args={"connect_timeout": 3})
        with engine.connect() as conn:
            conn.execute(sa.text("SELECT 1;"))
        return engine
    except Exception as e:
        return None

@st.cache_data(ttl=60)
def load_dashboard_data(use_db=False):
    """Loads all data needed for charts, prioritizing Database and falling back to CSVs."""
    engine = None
    if use_db:
        engine = get_db_connection()
        
    if engine is not None:
        try:
            # Query data from Database
            with engine.connect() as conn:
                df_monthly = pd.read_sql("SELECT * FROM view_monthly_sales", con=conn)
                df_products = pd.read_sql("SELECT * FROM view_top_products", con=conn)
                df_state = pd.read_sql("SELECT * FROM view_state_sales", con=conn)
                df_cancelled = pd.read_sql("SELECT * FROM view_cancelled_orders", con=conn)
                
                # Retrieve raw transactions for filtering
                df_transactions = pd.read_sql("""
                    SELECT o.order_id, o.order_date, o.order_status_group, o.fulfilment_category, o.b2b, 
                           s.qty, s.amount, s.revenue, p.category, p.sku,
                           c.ship_city, c.ship_state, c.ship_country
                    FROM orders o
                    JOIN sales s ON o.order_id = s.order_id
                    JOIN products p ON s.sku = p.sku
                    JOIN customers c ON o.customer_id = c.customer_id
                """, con=conn)
                
            return {
                "source": "MySQL Database",
                "monthly": df_monthly,
                "products": df_products,
                "state": df_state,
                "cancelled": df_cancelled,
                "transactions": df_transactions
            }
        except Exception as e:
            st.sidebar.warning(f"Failed to query database, falling back to CSVs. Error: {e}")
            
    # Fallback: Load from CSV files
    st.sidebar.info("Data Source: CSV Reports (Fallback)")
    try:
        # Load pre-processed transactions
        if PROCESSED_CSV_PATH.exists():
            df_trans = pd.read_csv(PROCESSED_CSV_PATH)
        elif CLEANED_CSV_PATH.exists():
            df_trans = pd.read_csv(CLEANED_CSV_PATH)
            # Add placeholders for transformed cols if not transformed yet
            df_trans['revenue'] = df_trans['amount']
            df_trans['order_status_group'] = 'Delivered'
            df_trans['fulfilment_category'] = 'FBA'
        else:
            return None
            
        # Parse Dates
        df_trans['date'] = pd.to_datetime(df_trans['date'])
        
        # Build aggregations matching database views
        # 1. Monthly Sales
        df_monthly = df_trans.groupby(df_trans['date'].dt.to_period('M')).agg(
            total_orders=('order_id', 'nunique'),
            total_items_sold=('qty', 'sum'),
            total_revenue=('revenue', 'sum')
        ).reset_index()
        df_monthly['month_year'] = df_monthly['date'].astype(str)
        df_monthly['year'] = df_monthly['date'].dt.year
        df_monthly['month'] = df_monthly['date'].dt.month
        df_monthly.sort_values(['year', 'month'], ascending=False, inplace=True)
        
        # 2. Top Products
        df_products = df_trans.groupby(['sku', 'asin', 'category', 'style']).agg(
            total_qty_sold=('qty', 'sum'),
            total_revenue=('revenue', 'sum')
        ).reset_index().sort_values('total_qty_sold', ascending=False)
        
        # 3. State Sales
        df_state = df_trans.groupby(['ship_state', 'ship_country']).agg(
            total_orders=('order_id', 'nunique'),
            total_items_sold=('qty', 'sum'),
            total_revenue=('revenue', 'sum')
        ).reset_index().sort_values('total_revenue', ascending=False)
        
        # 4. Cancelled Orders
        df_cancelled = df_trans[df_trans['order_status_group'] == 'Cancelled'].groupby('status').agg(
            cancelled_orders_count=('order_id', 'nunique'),
            cancelled_items_qty=('qty', 'sum'),
            potential_lost_revenue=('amount', 'sum')
        ).reset_index().sort_values('cancelled_orders_count', ascending=False)
        
        # Re-map columns for compatibility with SQL Views
        df_transactions = df_trans.rename(columns={'date': 'order_date'})
        
        return {
            "source": "Processed CSVs",
            "monthly": df_monthly,
            "products": df_products,
            "state": df_state,
            "cancelled": df_cancelled,
            "transactions": df_transactions
        }
    except Exception as e:
        st.error(f"Error loading CSV files: {e}")
        return None

# ----------------- SIDEBAR CONTROLS -----------------

st.sidebar.image("https://upload.wikimedia.org/wikipedia/commons/a/a9/Amazon_logo.svg", width=150)
st.sidebar.title("Sales ETL Dashboard")
st.sidebar.markdown("---")

# Data source selection
db_connection = get_db_connection()
if isinstance(db_connection, str) and db_connection == "server_only":
    st.sidebar.success("✅ MySQL Server Connected")
    st.sidebar.warning("⚠️ Database not created yet. Click 'Trigger ETL Pipeline' below to create it.")
    use_db = False
elif db_connection is not None:
    st.sidebar.success("✅ MySQL Database Connected")
    use_db = st.sidebar.checkbox("Use Database Mode", value=True)
else:
    st.sidebar.error("❌ MySQL Database Offline")
    st.sidebar.info("Configure credentials in `.env` to connect.")
    use_db = False

# Load data
data = load_dashboard_data(use_db)

if data is None:
    st.warning("⚠️ No clean data found. Please run the ETL Pipeline first!")
    if st.button("Run ETL Pipeline Now"):
        with st.spinner("Processing ETL steps (Extract -> Clean -> Validate -> Transform)..."):
            try:
                run_pipeline()
                st.success("ETL Pipeline completed successfully! Refreshing dashboard...")
                st.rerun()
            except Exception as e:
                st.error(f"ETL pipeline run failed: {e}")
    st.stop()

df_trans = data["transactions"]

# Filtering Options in Sidebar
st.sidebar.subheader("Filters")
categories = ["All"] + sorted(list(df_trans['category'].dropna().unique()))
selected_category = st.sidebar.selectbox("Product Category", categories)

status_groups = ["All"] + sorted(list(df_trans['order_status_group'].dropna().unique()))
selected_status = st.sidebar.selectbox("Order Status Group", status_groups)

# Apply Filter
df_filtered = df_trans.copy()
if selected_category != "All":
    df_filtered = df_filtered[df_filtered['category'] == selected_category]
if selected_status != "All":
    df_filtered = df_filtered[df_filtered['order_status_group'] == selected_status]

# Pipeline trigger in sidebar
st.sidebar.subheader("Orchestration")
if st.sidebar.button("Trigger ETL Pipeline"):
    st.sidebar.info("Running ETL Process...")
    log_placeholder = st.sidebar.empty()
    try:
        # Run pipeline
        run_pipeline()
        st.sidebar.success("Pipeline Completed!")
        time.sleep(1)
        st.rerun()
    except Exception as e:
        st.sidebar.error(f"Failed: {e}")

# Display logs view
if st.sidebar.checkbox("Show Pipeline Logs"):
    st.sidebar.subheader("Recent logs:")
    if PIPELINE_LOG_PATH.exists():
        with open(PIPELINE_LOG_PATH, "r", encoding="utf-8") as lf:
            logs = lf.readlines()
        st.sidebar.text_area("Pipeline Log Output", "".join(logs[-15:]), height=250)
    else:
        st.sidebar.info("No log file found yet.")

# ----------------- MAIN PANEL -----------------

st.title("📦 Amazon Sales Analytics Dashboard")
st.markdown(f"**Data Source:** Connected to `{data['source']}` | **Filtered Rows:** `{len(df_filtered):,}`")

# 1. KPI Cards Row
col1, col2, col3, col4 = st.columns(4)

total_revenue = df_filtered['revenue'].sum()
total_orders = df_filtered['order_id'].nunique()
total_items = df_filtered['qty'].sum()
aov = total_revenue / total_orders if total_orders > 0 else 0

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Total Net Revenue</div>
        <div class="metric-value">₹{total_revenue:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Total Orders</div>
        <div class="metric-value">{total_orders:,}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Items Sold</div>
        <div class="metric-value">{total_items:,}</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">Avg Order Value (AOV)</div>
        <div class="metric-value">₹{aov:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# 2. Charts Layout Row 1: Monthly Trends and Segment Splits
row1_col1, row1_col2 = st.columns([2, 1])

with row1_col1:
    st.subheader("📈 Monthly Revenue & Order Volume Trends")
    # Aggregate monthly
    df_filtered['order_date_dt'] = pd.to_datetime(df_filtered['order_date'])
    df_monthly_agg = df_filtered.groupby(df_filtered['order_date_dt'].dt.to_period('M')).agg(
        Revenue=('revenue', 'sum'),
        Orders=('order_id', 'nunique')
    ).reset_index()
    df_monthly_agg['Month'] = df_monthly_agg['order_date_dt'].astype(str)
    
    if not df_monthly_agg.empty:
        fig_monthly = px.bar(
            df_monthly_agg, 
            x='Month', 
            y='Revenue',
            title="Monthly Net Revenue (INR)",
            labels={'Revenue': 'Revenue (₹)'},
            color_discrete_sequence=['#ff9900']
        )
        fig_monthly.update_layout(height=350, margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_monthly, use_container_width=True)
    else:
        st.info("No data available for the selected filters.")

with row1_col2:
    st.subheader("⚖️ B2B vs B2C Sales")
    df_b2b = df_filtered.groupby('b2b').agg(
        Revenue=('revenue', 'sum')
    ).reset_index()
    df_b2b['Segment'] = df_b2b['b2b'].map({True: 'B2B Business', False: 'B2C Retail'})
    
    if not df_b2b.empty:
        fig_b2b = px.pie(
            df_b2b, 
            values='Revenue', 
            names='Segment', 
            hole=0.4,
            color_discrete_sequence=['#ff9900', '#146eb4'],
            title="Revenue Distribution"
        )
        fig_b2b.update_layout(height=350, margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig_b2b, use_container_width=True)
    else:
        st.info("No data.")

st.markdown("---")

# 3. Charts Layout Row 2: Top Products & Regional Sales
row2_col1, row2_col2 = st.columns(2)

with row2_col1:
    st.subheader("🏆 Top 10 Products by Quantity Sold")
    df_prod_agg = df_filtered.groupby(['sku', 'category']).agg(
        quantity=('qty', 'sum'),
        revenue=('revenue', 'sum')
    ).reset_index().sort_values('quantity', ascending=False).head(10)
    
    if not df_prod_agg.empty:
        fig_prod = px.bar(
            df_prod_agg, 
            y='sku', 
            x='quantity',
            orientation='h',
            title="Top SKUs",
            labels={'sku': 'Product SKU', 'quantity': 'Quantity Sold'},
            color='category',
            color_discrete_sequence=px.colors.qualitative.Dark2
        )
        fig_prod.update_layout(height=350, yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_prod, use_container_width=True)
    else:
        st.info("No product data available.")

with row2_col2:
    st.subheader("📍 State-wise Net Revenue")
    # Get top 10 states
    df_state_agg = df_filtered.groupby('ship_state').agg(
        revenue=('revenue', 'sum')
    ).reset_index().sort_values('revenue', ascending=False).head(10)
    
    if not df_state_agg.empty:
        fig_state = px.bar(
            df_state_agg,
            x='ship_state',
            y='revenue',
            title="Top 10 States by Revenue",
            labels={'ship_state': 'State', 'revenue': 'Revenue (₹)'},
            color_discrete_sequence=['#146eb4']
        )
        fig_state.update_layout(height=350)
        st.plotly_chart(fig_state, use_container_width=True)
    else:
        st.info("No regional data available.")

st.markdown("---")

# 4. Charts Layout Row 3: Fulfillment & Status Distributions
row3_col1, row3_col2 = st.columns(2)

with row3_col1:
    st.subheader("🚚 Fulfillment Categories")
    df_fulfil = df_filtered.groupby('fulfilment_category').agg(
        orders=('order_id', 'nunique'),
        revenue=('revenue', 'sum')
    ).reset_index()
    
    if not df_fulfil.empty:
        fig_fulfil = px.bar(
            df_fulfil,
            x='fulfilment_category',
            y='orders',
            title="Orders by Fulfillment (FBA vs FBM)",
            labels={'fulfilment_category': 'Fulfillment Group', 'orders': 'Order Count'},
            color='fulfilment_category',
            color_discrete_map={'FBA': '#ff9900', 'FBM': '#232f3e'}
        )
        fig_fulfil.update_layout(height=300)
        st.plotly_chart(fig_fulfil, use_container_width=True)
    else:
        st.info("No fulfillment data.")

with row3_col2:
    st.subheader("📋 Order Status Group Breakdown")
    df_status_agg = df_filtered.groupby('order_status_group').agg(
        orders=('order_id', 'nunique')
    ).reset_index().sort_values('orders', ascending=False)
    
    if not df_status_agg.empty:
        fig_status = px.pie(
            df_status_agg,
            values='orders',
            names='order_status_group',
            title="Order Status Distribution",
            color_discrete_sequence=px.colors.sequential.YlOrBr_r
        )
        fig_status.update_layout(height=300)
        st.plotly_chart(fig_status, use_container_width=True)
    else:
        st.info("No status data.")
