"""
Phase 1: Exploratory Data Inspection
Inspects the raw Excel dataset and prints a comprehensive data quality summary.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd
from config import NON_MERCHANDISE_CODES, get_raw_dataset_path
from src.data_loader import load_raw_transactions
from src.data_cleaning import inspect_dataset


def main() -> None:
    raw_path = get_raw_dataset_path()
    print(f"=== Inspecting Raw Dataset: {raw_path.name} ===")
    df = load_raw_transactions(raw_path)
    summary = inspect_dataset(df)

    print(f"Rows: {summary['rows']:,} | Columns: {summary['columns']}")
    print("\n--- Column Data Types ---")
    for col, dtype in summary["column_dtypes"].items():
        print(f"  {col}: {dtype} (Missing: {summary['missing_values'][col]:,})")

    print(f"\nExact Duplicates: {summary['exact_duplicates']:,}")
    print(f"Cancelled Invoices (InvoiceNo starts with 'C'): {summary['cancelled_invoices_count']:,}")
    print(f"Unique StockCodes: {summary['unique_stock_codes']:,}")
    print(f"Unique Descriptions: {summary['unique_descriptions']:,}")
    print(f"Countries Represented: {summary['unique_countries']:,}")
    print(f"Date Range: {summary['date_min']}  to  {summary['date_max']}")
    print(f"UnitPrice Range: £{summary['unit_price_min']:.2f}  to  £{summary['unit_price_max']:,.2f}")
    print(f"Quantity Range: {summary['quantity_min']}  to  {summary['quantity_max']:,}")

    # Inspect non-merchandise / unusual stock codes
    stock_upper = df["StockCode"].astype(str).str.strip().str.upper()
    nm_df = df[stock_upper.isin(NON_MERCHANDISE_CODES.keys())]
    print(f"\nNon-Merchandise Records Found: {len(nm_df):,}")
    if not nm_df.empty:
        print(nm_df.groupby("StockCode").size().sort_values(ascending=False).to_string())

    # Also check any non-standard alphabetic StockCodes not in NON_MERCHANDISE_CODES
    alpha_codes = stock_upper[stock_upper.str.isalpha() & ~stock_upper.isin(NON_MERCHANDISE_CODES.keys())].unique()
    print(f"\nOther Pure-Alphabetic StockCodes: {list(alpha_codes)}")


if __name__ == "__main__":
    main()
