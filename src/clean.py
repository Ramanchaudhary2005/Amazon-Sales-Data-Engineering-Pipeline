import pandas as pd
import numpy as np
from src.config import logger, CLEANED_CSV_PATH

def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans the raw Amazon sales DataFrame by handling duplicates, formatting columns,
    parsing dates, imputing missing values, and standardizing categorical fields.
    
    Args:
        df (pd.DataFrame): The raw input DataFrame.
        
    Returns:
        pd.DataFrame: The cleaned DataFrame.
    """
    logger.info("Clean step started")
    initial_rows = len(df)
    
    # 1. Drop index and Unnamed: 22 columns if they exist
    cols_to_drop = ['index', 'Unnamed: 22']
    df_clean = df.drop(columns=[col for col in cols_to_drop if col in df.columns], errors='ignore').copy()
    
    # 2. Standardize column names (lowercase, strip whitespace, replace space/dash with underscore)
    df_clean.columns = [col.strip().lower().replace(" ", "_").replace("-", "_") for col in df_clean.columns]
    
    # 3. Remove exact duplicate rows (excluding dropped index column)
    duplicate_count = df_clean.duplicated().sum()
    if duplicate_count > 0:
        df_clean.drop_duplicates(inplace=True)
        logger.info(f"Removed {duplicate_count} duplicate records")
    else:
        logger.info("No duplicate records found to remove")

    # 4. Trim whitespace from all string columns, preserving actual nulls
    for col in df_clean.select_dtypes(include=['object']).columns:
        df_clean[col] = df_clean[col].apply(
            lambda x: str(x).strip() if pd.notnull(x) and str(x).strip().lower() not in ['nan', 'none', 'nat', '<na>', ''] else np.nan
        )
        
    # 5. Convert date column to YYYY-MM-DD
    if 'date' in df_clean.columns:
        # Standardize format '%m-%d-%y'
        parsed_dates = pd.to_datetime(df_clean['date'], format='%m-%d-%y', errors='coerce')
        # Check if any dates failed parsing
        failed_dates_count = parsed_dates.isnull().sum()
        if failed_dates_count > 0:
            logger.warning(f"Failed to parse {failed_dates_count} dates. Coercing to NaT.")
        df_clean['date'] = parsed_dates.dt.strftime('%Y-%m-%d')
        
    # 6. Convert numeric columns
    if 'qty' in df_clean.columns:
        df_clean['qty'] = pd.to_numeric(df_clean['qty'], errors='coerce').fillna(0).astype(int)
    if 'amount' in df_clean.columns:
        df_clean['amount'] = pd.to_numeric(df_clean['amount'], errors='coerce')
        # Impute missing Amount with 0.0
        missing_amount_count = df_clean['amount'].isnull().sum()
        if missing_amount_count > 0:
            df_clean['amount'] = df_clean['amount'].fillna(0.0)
            logger.info(f"Filled {missing_amount_count} missing Amount values with 0.0")

    # 7. Impute missing values for categorical/other columns
    # currency
    if 'currency' in df_clean.columns:
        missing_currency_count = df_clean['currency'].isnull().sum()
        df_clean['currency'] = df_clean['currency'].fillna('INR')
        if missing_currency_count > 0:
            logger.info(f"Filled {missing_currency_count} missing Currency values with INR")
            
    # courier_status
    if 'courier_status' in df_clean.columns:
        missing_courier = df_clean['courier_status'].isnull()
        missing_courier_count = missing_courier.sum()
        if missing_courier_count > 0:
            # Correlate with status: if cancelled, Courier Status is Cancelled, otherwise Unshipped
            df_clean.loc[missing_courier & (df_clean['status'].str.lower() == 'cancelled'), 'courier_status'] = 'Cancelled'
            df_clean.loc[missing_courier & (df_clean['status'].str.lower() != 'cancelled'), 'courier_status'] = 'Unshipped'
            logger.info(f"Filled {missing_courier_count} missing Courier Status values based on order status")
            
    # fulfilled_by
    if 'fulfilled_by' in df_clean.columns:
        missing_fulfilled = df_clean['fulfilled_by'].isnull()
        missing_fulfilled_count = missing_fulfilled.sum()
        if missing_fulfilled_count > 0:
            # Correlate with fulfilment: if Fulfilment is Amazon, then FBA (fulfilled by Amazon), if Merchant, then Easy Ship
            df_clean.loc[missing_fulfilled & (df_clean['fulfilment'].str.lower() == 'amazon'), 'fulfilled_by'] = 'Amazon'
            df_clean.loc[missing_fulfilled & (df_clean['fulfilment'].str.lower() == 'merchant'), 'fulfilled_by'] = 'Easy Ship'
            logger.info(f"Filled {missing_fulfilled_count} missing fulfilled-by values based on fulfillment channel")

    # Shipping fields
    ship_cols = ['ship_city', 'ship_state', 'ship_postal_code', 'ship_country']
    for col in ship_cols:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].fillna('Unknown')
            
    # promotion_ids
    if 'promotion_ids' in df_clean.columns:
        df_clean['promotion_ids'] = df_clean['promotion_ids'].fillna('None')

    # 8. Standardize Categorical Values Casing & Capping
    # Uppercase product ids (preserving nulls)
    for col in ['sku', 'asin', 'style']:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].apply(lambda x: str(x).upper() if pd.notnull(x) else np.nan)
            
    # Capitalize title for status, category, size, city, state, country (preserving nulls)
    title_cols = ['status', 'courier_status', 'category', 'size', 'ship_city', 'ship_state', 'ship_country', 'fulfilment']
    for col in title_cols:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].apply(lambda x: str(x).title() if pd.notnull(x) else np.nan)
            
    # Convert B2B to boolean
    if 'b2b' in df_clean.columns:
        # standard mapping in case it's string or bool
        df_clean['b2b'] = df_clean['b2b'].apply(lambda x: True if pd.notnull(x) and str(x).strip().lower() in ['true', '1', 'yes'] else False)

    # Log completion details
    final_rows = len(df_clean)
    logger.info(f"Clean step completed. Rows after cleaning: {final_rows} (dropped {initial_rows - final_rows} rows)")
    
    # Save file
    CLEANED_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(CLEANED_CSV_PATH, index=False)
    logger.info(f"Saved cleaned sales data to {CLEANED_CSV_PATH}")
    
    return df_clean

if __name__ == "__main__":
    from src.extract import extract_raw_data
    df_raw = extract_raw_data()
    clean_data(df_raw)
