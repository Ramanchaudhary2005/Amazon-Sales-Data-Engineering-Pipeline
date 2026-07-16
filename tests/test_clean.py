import pandas as pd
import pytest
from src.clean import clean_data

def test_clean_data_pipeline():
    # Construct a small raw-like DataFrame with typical dirty data:
    # 1. Whitespaces in string values and column name ('Sales Channel ')
    # 2. Duplicate rows (except index)
    # 3. Mixed casing in fields (e.g. city, sku)
    # 4. Old-style dates (MM-DD-YY)
    # 5. Null amount and currency fields
    
    raw_data = {
        'index': [100, 101, 102],
        'Order ID': ['405-807-573', '405-807-573', '999-999-999'],
        'Date': ['04-30-22', '04-30-22', '05-15-22'],
        'Status': ['Shipped', 'Shipped', 'cancelled'],
        'Fulfilment': ['Merchant', 'Merchant', 'Amazon'],
        'Sales Channel ': ['Internet ', 'Internet ', 'Retail'],
        'ship-service-level': ['Standard', 'Standard', 'Expedited'],
        'Style': ['sty1', 'sty1', 'sty2'],
        'SKU': ['jne3787-kr-s', 'jne3787-kr-s', 'jne3543-kr-m'],
        'Category': ['kurta', 'kurta', 'set'],
        'Size': ['s', 's', 'm'],
        'ASIN': ['asin1', 'asin1', 'asin2'],
        'Courier Status': ['Shipped', 'Shipped', None],
        'Qty': [1, 1, 0],
        'currency': ['INR', 'INR', None],
        'Amount': [487.0, 487.0, None],
        'ship-city': ['mumbai', 'mumbai', 'DELHI'],
        'ship-state': ['maharashtra', 'maharashtra', 'delhi'],
        'ship-postal-code': ['400001', '400001', '110001'],
        'ship-country': ['in', 'in', 'IN'],
        'promotion-ids': ['promo1', 'promo1', None],
        'B2B': ['False', 'False', 'True'],
        'fulfilled-by': ['Easy Ship', 'Easy Ship', None],
        'Unnamed: 22': [None, None, None]
    }
    
    df_raw = pd.DataFrame(raw_data)
    df_clean = clean_data(df_raw)
    
    # 1. Verification of column names normalization
    assert 'order_id' in df_clean.columns
    assert 'sales_channel' in df_clean.columns
    assert 'ship_service_level' in df_clean.columns
    assert 'index' not in df_clean.columns
    assert 'unnamed_22' not in df_clean.columns
    
    # 2. Duplicate dropping (Rows 0 and 1 are identical except for index, so one must be dropped)
    # Remaining should be 2 unique records
    assert len(df_clean) == 2
    
    # Get rows by order_id
    row_shipped = df_clean[df_clean['order_id'] == '405-807-573'].iloc[0]
    row_cancelled = df_clean[df_clean['order_id'] == '999-999-999'].iloc[0]
    
    # 3. Categorical standardizations (capitalized)
    assert row_shipped['category'] == 'Kurta'
    assert row_shipped['ship_city'] == 'Mumbai'
    assert row_shipped['ship_state'] == 'Maharashtra'
    assert row_shipped['sku'] == 'JNE3787-KR-S'
    
    assert row_cancelled['category'] == 'Set'
    assert row_cancelled['ship_city'] == 'Delhi'
    assert row_cancelled['ship_state'] == 'Delhi'
    
    # 4. Date parsing (MM-DD-YY -> YYYY-MM-DD)
    assert row_shipped['date'] == '2022-04-30'
    assert row_cancelled['date'] == '2022-05-15'
    
    # 5. Null imputations
    # Cancelled order should have Amount filled with 0.0, Currency filled with INR, Courier Status filled with Cancelled
    assert row_cancelled['amount'] == 0.0
    assert row_cancelled['currency'] == 'INR'
    assert row_cancelled['courier_status'] == 'Cancelled'
    assert row_cancelled['fulfilled_by'] == 'Amazon' # Imputed from fulfilment='Amazon'
    
    # 6. B2B conversion
    assert row_shipped['b2b'] == False
    assert row_cancelled['b2b'] == True
