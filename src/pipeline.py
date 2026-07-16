import time
import sys
from src.config import logger
from src.extract import extract_raw_data
from src.profile import profile_raw_data
from src.clean import clean_data
from src.validate import validate_data
from src.transform import transform_data
from src.database import load_data_to_mysql
from src.reports import generate_reports

def run_pipeline():
    """
    Main orchestrator that runs the entire end-to-end ETL pipeline:
    Extract -> Profile -> Clean -> Validate -> Transform -> Load -> Generate Reports
    """
    start_time = time.time()
    logger.info("INFO  Pipeline started")
    
    try:
        # 1. Extract
        logger.info("=== STEP 1: EXTRACT ===")
        df_raw = extract_raw_data()
        logger.info(f"INFO  Loaded {len(df_raw)} rows")
        
        # 2. Profile
        logger.info("=== STEP 2: PROFILE ===")
        profile_path = profile_raw_data(df_raw)
        logger.info(f"INFO  Profile report saved to {profile_path}")
        
        # 3. Clean
        logger.info("=== STEP 3: CLEAN ===")
        df_clean = clean_data(df_raw)
        
        # 4. Validate
        logger.info("=== STEP 4: VALIDATE ===")
        df_val = validate_data(df_clean)
        logger.info("INFO  Validation completed")
        
        # 5. Transform
        logger.info("=== STEP 5: TRANSFORM ===")
        df_trans = transform_data(df_val)
        logger.info("INFO  Transformations completed")
        
        # 6. Database Load
        logger.info("=== STEP 6: DATABASE LOAD ===")
        load_data_to_mysql(df_trans)
        logger.info("INFO  Loaded data into MySQL")
        
        # 7. Generate Reports
        logger.info("=== STEP 7: GENERATE REPORTS ===")
        num_reports = generate_reports()
        logger.info(f"INFO  Generated {num_reports} reports")
        
        duration = time.time() - start_time
        logger.info(f"INFO  Pipeline completed successfully in {duration:.2f} seconds")
        
    except Exception as e:
        logger.critical(f"FATAL  Pipeline execution failed: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    run_pipeline()
