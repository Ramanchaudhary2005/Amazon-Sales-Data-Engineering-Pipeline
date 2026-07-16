import pandas as pd
import pytest
from src.validate import validate_data
from src.config import INVALID_RECORDS_PATH

def test_validate_data_rules(tmp_path, monkeypatch):
    # Setup temporary file path for invalid records so we don't overwrite production ones during tests
    temp_invalid_path = tmp_path / "invalid_records.csv"
    monkeypatch.setattr("src.validate.INVALID_RECORDS_PATH", temp_invalid_path)
    
    # Create test data
    # 1. Row 1: Valid
    # 2. Row 2: Invalid (negative quantity)
    # 3. Row 3: Invalid (negative amount)
    # 4. Row 4: Invalid (missing order_id)
    # 5. Row 5: Invalid (missing sku)
    # 6. Row 6 & 7: Invalid (duplicate order_id)
    test_data = {
        'order_id': ['ORD-001', 'ORD-002', 'ORD-003', None, 'ORD-005', 'ORD-006', 'ORD-006'],
        'date': ['2022-04-30', '2022-04-30', '2022-04-30', '2022-04-30', '2022-04-30', '2022-04-30', '2022-04-30'],
        'status': ['Shipped', 'Shipped', 'Shipped', 'Shipped', 'Shipped', 'Shipped', 'Shipped'],
        'fulfilment': ['Merchant', 'Merchant', 'Merchant', 'Merchant', 'Merchant', 'Merchant', 'Merchant'],
        'sales_channel': ['Internet', 'Internet', 'Internet', 'Internet', 'Internet', 'Internet', 'Internet'],
        'ship_service_level': ['Standard', 'Standard', 'Standard', 'Standard', 'Standard', 'Standard', 'Standard'],
        'style': ['sty1', 'sty1', 'sty1', 'sty1', 'sty1', 'sty1', 'sty1'],
        'sku': ['sku1', 'sku1', 'sku1', 'sku1', None, 'sku1', 'sku1'],
        'category': ['Kurta', 'Kurta', 'Kurta', 'Kurta', 'Kurta', 'Kurta', 'Kurta'],
        'size': ['s', 's', 's', 's', 's', 's', 's'],
        'asin': ['asin1', 'asin1', 'asin1', 'asin1', 'asin1', 'asin1', 'asin1'],
        'courier_status': ['Shipped', 'Shipped', 'Shipped', 'Shipped', 'Shipped', 'Shipped', 'Shipped'],
        'qty': [1, -5, 1, 1, 1, 1, 1], # ORD-002 has negative qty
        'currency': ['INR', 'INR', 'INR', 'INR', 'INR', 'INR', 'INR'],
        'amount': [100.0, 100.0, -10.0, 100.0, 100.0, 100.0, 100.0], # ORD-003 has negative amount
        'ship_city': ['Mumbai', 'Mumbai', 'Mumbai', 'Mumbai', 'Mumbai', 'Mumbai', 'Mumbai'],
        'ship_state': ['Maharashtra', 'Maharashtra', 'Maharashtra', 'Maharashtra', 'Maharashtra', 'Maharashtra', 'Maharashtra'],
        'ship_postal_code': ['400001', '400001', '400001', '400001', '400001', '400001', '400001'],
        'ship_country': ['India', 'India', 'India', 'India', 'India', 'India', 'India'],
        'promotion_ids': ['None', 'None', 'None', 'None', 'None', 'None', 'None'],
        'b2b': [False, False, False, False, False, False, False],
        'fulfilled_by': ['Easy Ship', 'Easy Ship', 'Easy Ship', 'Easy Ship', 'Easy Ship', 'Easy Ship', 'Easy Ship']
    }
    
    df = pd.DataFrame(test_data)
    
    # Run validation
    df_valid = validate_data(df)
    
    # Only ORD-001 should be valid. 
    # ORD-002: negative qty
    # ORD-003: negative amount
    # Null: missing order_id
    # ORD-005: missing sku
    # ORD-006: duplicate order_ids
    assert len(df_valid) == 1
    assert df_valid['order_id'].iloc[0] == 'ORD-001'
    
    # Check invalid records output file
    assert temp_invalid_path.exists()
    df_invalid = pd.read_csv(temp_invalid_path)
    
    # There should be 6 invalid records (since ORD-006 count is 2 and both are flagged as duplicates)
    assert len(df_invalid) == 6
    
    # Verify validation_errors contain reasons
    ord002_err = df_invalid[df_invalid['order_id'] == 'ORD-002']['validation_errors'].iloc[0]
    assert "Quantity is negative" in ord002_err
    
    ord003_err = df_invalid[df_invalid['order_id'] == 'ORD-003']['validation_errors'].iloc[0]
    assert "Amount is negative" in ord003_err
    
    ord005_err = df_invalid[df_invalid['order_id'] == 'ORD-005']['validation_errors'].iloc[0]
    assert "Missing required field" in ord005_err
    
    ord006_errs = df_invalid[df_invalid['order_id'] == 'ORD-006']['validation_errors'].tolist()
    for err in ord006_errs:
        assert "Duplicate Order ID" in err
