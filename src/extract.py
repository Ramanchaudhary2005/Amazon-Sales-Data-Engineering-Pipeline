import shutil
import pandas as pd
from src.config import logger, RAW_CSV_PATH, PROJECT_ROOT

def extract_raw_data() -> pd.DataFrame:
    """
    Verifies that the raw sales CSV exists, loads it into a pandas DataFrame, 
    and logs metadata details.
    
    Returns:
        pd.DataFrame: The loaded raw dataset.
    """
    logger.info("Extract step started")
    
    # Auto-relocate if the file is in the project root instead of data/raw/
    alternate_path = PROJECT_ROOT / "Amazon Sale Report.csv"
    if not RAW_CSV_PATH.exists() and alternate_path.exists():
        logger.info(f"Relocating raw CSV file from {alternate_path.name} to {RAW_CSV_PATH}")
        RAW_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(alternate_path), str(RAW_CSV_PATH))

    if not RAW_CSV_PATH.exists():
        error_msg = f"Raw CSV file not found at expected path: {RAW_CSV_PATH}"
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    logger.info(f"Reading raw CSV file: {RAW_CSV_PATH}")
    # Read using low_memory=False to suppress mixed data type inference warnings
    df = pd.read_csv(RAW_CSV_PATH, low_memory=False)
    
    rows, cols = df.shape
    logger.info(f"Successfully loaded raw DataFrame. Rows: {rows}, Columns: {cols}")
    
    return df

if __name__ == "__main__":
    # Test execution
    try:
        df_raw = extract_raw_data()
        print("Success! Head:")
        print(df_raw.head(2))
    except Exception as e:
        print("Error:", e)
