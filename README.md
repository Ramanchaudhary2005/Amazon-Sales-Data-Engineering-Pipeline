# Amazon Sales Data ETL Pipeline

An end-to-end, robust data engineering pipeline that ingests, profiles, cleans, validates, transforms, and loads Amazon sales data into a normalized MySQL relational database, and automatically generates ready-to-use business intelligence reports.

This project is built to demonstrate modern data engineering practices, including data profiling, data normalization, database constraint handling, query indexing, robust unit testing, and pipeline automation.

---

## Architecture Overview

```
                      +-----------------------------+
                      | Raw Amazon Sale Report CSV  |
                      +--------------+--------------+
                                     |
                                     v
                       +-------------+-------------+
                       |           Extract         |
                       +-------------+-------------+
                                     |
                                     v
                       +-------------+-------------+
                       |           Profile         |
                       +-------------+-------------+
                                     |
                                     v
                       +-------------+-------------+
                       |            Clean          |
                       +-------------+-------------+
                                     |
                                     v
                       +-------------+-------------+
                       |          Validate         |  ---[invalid records]--> (reports/invalid_records.csv)
                       +-------------+-------------+
                                     |
                                     v
                       +-------------+-------------+
                       |          Transform        |
                       +-------------+-------------+
                                     |
                                     v
                       +-------------+-------------+
                       |        MySQL Load         |
                       +-------------+-------------+
                                     |
                                     v
                       +-------------+-------------+
                       |      Generate Reports     |  ---[CSVs/SQL Views]--> (reports/)
                       +---------------------------+
```

### Components and Responsibilities

1. **Extract (`src/extract.py`)**: Checks for raw CSV presence, automatically relocates the dataset if placed in root, loads it into a Pandas DataFrame using `low_memory=False` to handle mixed-type columns, and logs metadata.
2. **Profile (`src/profile.py`)**: Performs initial EDA (Exploratory Data Analysis) to calculate dimensions, duplicate metrics, memory usage, categorical distribution, and missing values, saving the output to `reports/data_profiling_report.txt`.
3. **Clean (`src/clean.py`)**: Drops exact duplicates and unused columns (like `index`, `Unnamed: 22`). Trims whitespaces, standardizes column names to snake_case, standardizes dates into `YYYY-MM-DD` format, and performs contextual null value imputation (e.g. filling missing amount values with `0.0`, assigning missing courier status based on order status).
4. **Validate (`src/validate.py`)**: Segregates records using strict business verification rules (non-negative qty/amount, valid non-null dates, present identifiers). Flaggings and failure reasons are archived in `reports/invalid_records.csv`.
5. **Transform (`src/transform.py`)**: Computes analytical dimensions such as year, month, quarter, day of week, weekend flags, and classifies orders into order status groups (e.g., Delivered, Cancelled, Returned, In Transit, Pending). Calculates actual generated `revenue` (setting revenue to `0.0` for cancelled and returned orders).
6. **Database (`src/database.py`)**: Creates database schema and loads clean records into a normalized relational model. To maximize loading speed and preserve relational integrity, it bulk-inserts lookup tables (customers, products), queries them back to retrieve IDs, and maps them to insert header tables (orders) and transactional tables (sales).
7. **Reports (`src/reports.py`)**: Triggers analytic SQL reports querying normalized tables and database views, exporting CSV deliverables to the `reports/` folder.

---

## Database Relational Model

The database schema is normalized to avoid redundancy and enforce referential integrity:

### Tables
1. **`customers`**: Auto-incrementing surrogate `customer_id` representing a unique shipping location (unique index on `ship_city`, `ship_state`, `ship_postal_code`, `ship_country`).
2. **`products`**: Lookup table keyed by `sku` containing Amazon standard identifiers (`asin`), `style`, `category`, and `size`.
3. **`orders`**: Transaction header table keyed by `order_id` referencing `customer_id`. Holds order date, status groupings, fulfillment channels, and date/time dimension fields.
4. **`sales`**: Line item detail table containing quantities (`qty`), pricing (`amount`), and computed net `revenue` referencing both `order_id` and `sku`.

---

## Requirements and Installation

Make sure you have **Python 3.8+** and a running **MySQL Server (v8.0+)** instance.

1. Clone the project and navigate into the root directory.
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.template` to `.env` and fill out your local MySQL credentials:
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=amazon_sales_analytics
   ```

---

## How to Run

### 1. Execute the Pipeline
Run the main orchestrator script from the project root:
```bash
python pipeline.py
```
This single command automatically processes the raw CSV file, creates the MySQL schema, loads data, and exports analysis reports.

### 2. Run Unit Tests
Unit tests check the integrity of cleaning and validation modules:
```bash
python -m pytest tests/
```

---

## Outputs and Deliverables

- **Logs**: Detailed execution timestamps and metrics are saved to `logs/pipeline.log`.
- **Invalid Records**: Any record violating validation rules is logged in `reports/invalid_records.csv` along with failure reasons.
- **Profiling Report**: Deep data statistics are printed in `reports/data_profiling_report.txt`.
- **CSV Reports**:
  - `monthly_sales.csv`: Monthly orders, items sold, and net revenue.
  - `top_products.csv`: Best-selling SKUs by quantity and revenue.
  - `state_sales.csv`: Geographic distribution of sales.
  - `cancelled_orders.csv`: Total cancelled order count and potential lost revenue.
  - `average_order_value.csv`: Calculated AOV across non-cancelled transactions.
  - `b2b_vs_b2c_sales.csv`: Split performance between business and consumer categories.
  - `top_cities.csv`: Top 10 cities by total sales.
