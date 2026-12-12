"""
Phase 1: Data Cleaning & Validation
Applies all cleaning rules, flags & documents non-merchandise records,
validates invariants, and saves cleaned_transactions.csv + data_quality_report.csv.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    CLEANED_TRANSACTIONS_PATH,
    DATA_QUALITY_REPORT_PATH,
    PROCESSED_DATA_DIR,
    get_raw_dataset_path,
)
from src.data_loader import load_raw_transactions
from src.data_cleaning import clean_transactions, validate_cleaned_transactions


def main() -> None:
    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = load_raw_transactions(get_raw_dataset_path())

    cleaned_df, non_merch_df, report_df = clean_transactions(raw_df, exclude_non_merchandise=True)
    checks = validate_cleaned_transactions(cleaned_df)

    cleaned_df.to_csv(CLEANED_TRANSACTIONS_PATH, index=False)
    report_df.to_csv(DATA_QUALITY_REPORT_PATH, index=False)

    print("=== Data Cleaning Report ===")
    print(report_df.to_string(index=False))

    print("\n=== Non-Merchandise Breakdown (Excluded from Merchandise Pricing Master) ===")
    if not non_merch_df.empty:
        print(
            non_merch_df.groupby(["StockCode", "Non_Merchandise_Reason"], as_index=False)
            .size()
            .sort_values("size", ascending=False)
            .to_string(index=False)
        )
    else:
        print("None found.")

    print("\n=== Validation Checks ===")
    for k, v in checks.items():
        print(f"  {k}: {'PASS' if v else 'FAIL'}")

    print(f"\nSaved cleaned transactions ({len(cleaned_df):,} rows) -> {CLEANED_TRANSACTIONS_PATH}")
    print(f"Saved data quality report -> {DATA_QUALITY_REPORT_PATH}")


if __name__ == "__main__":
    main()
