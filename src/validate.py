import pandas as pd
from src.config import logger, INVALID_RECORDS_PATH

def validate_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Enforces business rules on the cleaned sales DataFrame.
    Segregates invalid records and writes them to reports/invalid_records.csv.
    
    Rules:
    1. Order ID must not be null/empty
    2. Quantity >= 0
    3. Amount >= 0
    4. Date must be a valid, parsed date
    5. Required columns (sku, asin, status) cannot be empty
    6. No duplicate Order IDs
    
    Args:
        df (pd.DataFrame): Cleaned input DataFrame.
        
    Returns:
        pd.DataFrame: Validated DataFrame containing only valid records.
    """
    logger.info("Validation step started")
    initial_rows = len(df)
    
    # Initialize failure reason series
    reasons = pd.Series("", index=df.index)
    
    # Rule 1: Order ID must not be null/empty
    rule1_fail = df['order_id'].isnull() | (df['order_id'] == '') | (df['order_id'].astype(str).str.lower() == 'nan')
    reasons.loc[rule1_fail] += "Missing Order ID; "
    
    # Rule 2: Quantity >= 0
    rule2_fail = df['qty'] < 0
    reasons.loc[rule2_fail] += "Quantity is negative; "
    
    # Rule 3: Amount >= 0
    rule3_fail = df['amount'] < 0
    reasons.loc[rule3_fail] += "Amount is negative; "
    
    # Rule 4: Date must be valid
    rule4_fail = df['date'].isnull() | (df['date'] == '') | (df['date'].astype(str).str.lower() == 'nat')
    reasons.loc[rule4_fail] += "Invalid Date format or missing; "
    
    # Rule 5: Required columns cannot be empty (sku, asin, status)
    rule5_fail = (
        df['sku'].isnull() | (df['sku'] == '') |
        df['asin'].isnull() | (df['asin'] == '') |
        df['status'].isnull() | (df['status'] == '')
    )
    reasons.loc[rule5_fail] += "Missing required field (sku/asin/status); "
    
    # Rule 6: No duplicate Order IDs
    # Find all duplicate order IDs (keep=False marks all occurrences of duplicates as True)
    rule6_fail = df.duplicated(subset=['order_id'], keep=False) & ~rule1_fail
    reasons.loc[rule6_fail] += "Duplicate Order ID; "
    
    # Identify valid vs invalid masks
    is_invalid = reasons != ""
    invalid_count = is_invalid.sum()
    
    # Segregate records
    invalid_df = df[is_invalid].copy()
    invalid_df['validation_errors'] = reasons[is_invalid].str.rstrip("; ")
    
    valid_df = df[~is_invalid].copy()
    
    # Log findings
    if invalid_count > 0:
        logger.warning(f"Validation failed for {invalid_count} records. Writing to {INVALID_RECORDS_PATH}")
        INVALID_RECORDS_PATH.parent.mkdir(parents=True, exist_ok=True)
        invalid_df.to_csv(INVALID_RECORDS_PATH, index=False)
    else:
        logger.info("Validation passed: All records conform to business rules")
        # Write an empty file with correct headers to maintain structure
        INVALID_RECORDS_PATH.parent.mkdir(parents=True, exist_ok=True)
        empty_cols = list(df.columns) + ['validation_errors']
        pd.DataFrame(columns=empty_cols).to_csv(INVALID_RECORDS_PATH, index=False)
        
    logger.info(f"Validation step completed. Valid rows: {len(valid_df)}, Invalid rows: {invalid_count}")
    return valid_df

if __name__ == "__main__":
    from src.extract import extract_raw_data
    from src.clean import clean_data
    df_raw = extract_raw_data()
    df_clean = clean_data(df_raw)
    validate_data(df_clean)
