import pandas as pd
from src.config import logger, REPORTS_DIR

def profile_raw_data(df: pd.DataFrame) -> str:
    """
    Analyzes the raw dataset and generates a comprehensive text profiling report.
    
    Args:
        df (pd.DataFrame): The raw input DataFrame.
        
    Returns:
        str: The path to the saved profiling report.
    """
    logger.info("Profiling step started")
    
    report_lines = []
    report_lines.append("==================================================")
    report_lines.append("          AMAZON SALES DATA PROFILING REPORT      ")
    report_lines.append("==================================================")
    report_lines.append("")
    
    # 1. Dataset Shape
    rows, cols = df.shape
    report_lines.append(f"1. DATASET SHAPE")
    report_lines.append(f"   - Total Rows: {rows}")
    report_lines.append(f"   - Total Columns: {cols}")
    report_lines.append("")
    
    # 2. Duplicate Rows (including indices, and excluding indices)
    dup_all = df.duplicated().sum()
    dup_ex_idx = df.drop(columns=['index'], errors='ignore').duplicated().sum()
    report_lines.append(f"2. DUPLICATE ROWS")
    report_lines.append(f"   - Exact duplicate rows (all columns): {dup_all}")
    report_lines.append(f"   - Duplicate rows (excluding 'index' column): {dup_ex_idx}")
    report_lines.append("")
    
    # 3. Memory Usage
    mem_usage = df.memory_usage(deep=True).sum() / (1024 * 1024) # MB
    report_lines.append(f"3. MEMORY USAGE")
    report_lines.append(f"   - Estimated deep memory footprint: {mem_usage:.2f} MB")
    report_lines.append("")
    
    # 4. Column Metadata: Data types, missing values, unique values
    report_lines.append(f"4. COLUMN METADATA")
    report_lines.append(f"   {'Column':<25} | {'Dtype':<10} | {'Missing':<10} | {'Missing %':<10} | {'Unique':<8}")
    report_lines.append("-" * 75)
    
    null_counts = df.isnull().sum()
    dtypes = df.dtypes
    for col in df.columns:
        missing = null_counts[col]
        missing_pct = (missing / rows) * 100
        nunique = df[col].nunique()
        dtype_str = str(dtypes[col])
        report_lines.append(f"   {col:<25} | {dtype_str:<10} | {missing:<10} | {missing_pct:<9.2f}% | {nunique:<8}")
    report_lines.append("")
    
    # 5. Numerical Column Summaries
    report_lines.append(f"5. NUMERICAL SUMMARIES")
    num_cols = df.select_dtypes(include=['number']).columns.tolist()
    if num_cols:
        summary_df = df[num_cols].describe().T
        report_lines.append(summary_df.to_string())
    else:
        report_lines.append("   No numeric columns found.")
    report_lines.append("")
    
    # 6. Categorical Unique Summaries (Top 5 categories per non-numeric column)
    report_lines.append(f"6. TOP CATEGORICAL VALUES")
    cat_cols = df.select_dtypes(include=['object', 'category', 'bool']).columns.tolist()
    for col in cat_cols:
        report_lines.append(f"   * Column '{col}' (Top 5 values):")
        counts = df[col].value_counts(dropna=False).head(5)
        for val, count in counts.items():
            pct = (count / rows) * 100
            val_str = "NaN" if pd.isna(val) else str(val)
            report_lines.append(f"     - {val_str:<35} : {count:<6} ({pct:.2f}%)")
        report_lines.append("")
        
    # Construct final report text
    report_text = "\n".join(report_lines)
    
    # Save Report
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_file_path = REPORTS_DIR / "data_profiling_report.txt"
    with open(report_file_path, "w", encoding="utf-8") as f:
        f.write(report_text)
        
    logger.info(f"Generated and saved profiling report to {report_file_path}")
    return str(report_file_path)

if __name__ == "__main__":
    # Test execution
    from src.extract import extract_raw_data
    df = extract_raw_data()
    profile_raw_data(df)
