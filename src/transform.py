import pandas as pd
from src.config import logger, PROCESSED_CSV_PATH

def transform_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transforms the validated sales DataFrame by deriving temporal features, 
    grouping categories, and calculating financial metrics like revenue.
    
    Args:
        df (pd.DataFrame): Validated input DataFrame.
        
    Returns:
        pd.DataFrame: Transformed DataFrame.
    """
    logger.info("Transform step started")
    df_transformed = df.copy()
    
    # 1. Parse dates and extract temporal features
    # Note: Date was cleaned to YYYY-MM-DD string, so we parse it here.
    dates = pd.to_datetime(df_transformed['date'], format='%Y-%m-%d')
    df_transformed['year'] = dates.dt.year
    df_transformed['month'] = dates.dt.month
    df_transformed['quarter'] = dates.dt.quarter
    df_transformed['day_of_week'] = dates.dt.day_name()
    # Weekend flag: 1 if Saturday or Sunday, else 0
    df_transformed['weekend_flag'] = dates.dt.dayofweek.isin([5, 6]).astype(int)
    
    # 2. Derive order_status_group
    # Mapping dictionary based on lowercase values of status
    status_mapping = {
        'shipped': 'Delivered',
        'shipped - delivered to buyer': 'Delivered',
        'shipped - out for delivery': 'Delivered',
        'cancelled': 'Cancelled',
        'shipped - returned to seller': 'Returned',
        'shipped - returning to seller': 'Returned',
        'shipped - rejected by buyer': 'Returned',
        'pending': 'Pending',
        'pending - waiting for pick up': 'Pending',
        'shipping': 'In Transit',
        'shipped - picked up': 'In Transit',
        'shipped - lost in transit': 'Lost/Damaged',
        'shipped - damaged': 'Lost/Damaged'
    }
    
    def map_status_group(status_val):
        status_clean = str(status_val).strip().lower()
        return status_mapping.get(status_clean, 'Other')
        
    df_transformed['order_status_group'] = df_transformed['status'].apply(map_status_group)
    
    # 3. Derive fulfilment_category (FBA: Amazon, FBM: Merchant)
    def map_fulfilment_category(fulfilment_val):
        f_clean = str(fulfilment_val).strip().lower()
        if f_clean == 'amazon':
            return 'FBA'
        elif f_clean == 'merchant':
            return 'FBM'
        else:
            return 'Other'
            
    df_transformed['fulfilment_category'] = df_transformed['fulfilment'].apply(map_fulfilment_category)
    
    # 4. Calculate Revenue
    # Revenue is 0 for Cancelled or Returned orders. Otherwise, it equals the Amount column.
    df_transformed['revenue'] = df_transformed['amount'].copy()
    zero_revenue_mask = df_transformed['order_status_group'].isin(['Cancelled', 'Returned'])
    df_transformed.loc[zero_revenue_mask, 'revenue'] = 0.0
    
    logger.info("Derived columns: year, month, quarter, day_of_week, weekend_flag, order_status_group, fulfilment_category, revenue")
    
    # Save transformed data
    PROCESSED_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    df_transformed.to_csv(PROCESSED_CSV_PATH, index=False)
    logger.info(f"Saved transformed sales data to {PROCESSED_CSV_PATH}")
    
    return df_transformed

if __name__ == "__main__":
    from src.extract import extract_raw_data
    from src.clean import clean_data
    from src.validate import validate_data
    df_raw = extract_raw_data()
    df_clean = clean_data(df_raw)
    df_val = validate_data(df_clean)
    transform_data(df_val)
