"""
Phase 2-4: Product-Level Master Dataset & Profitability Analysis
Builds data/processed/retail_pricing_master.csv from cleaned_transactions.csv
and prints category and profitability summaries.
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import PRODUCT_MASTER_PATH, RANDOM_SEED
from src.data_loader import load_cleaned_transactions
from src.feature_engineering import build_product_master


def main() -> None:
    cleaned_df = load_cleaned_transactions()
    master_df = build_product_master(cleaned_df, seed=RANDOM_SEED)
    master_df.to_csv(PRODUCT_MASTER_PATH, index=False)

    print(f"=== Product Master Created: {len(master_df):,} Products ===")
    print(f"Total Revenue: £{master_df['Revenue'].sum():,.2f}")
    print(f"Total Estimated Cost: £{master_df['Total_Cost'].sum():,.2f}")
    print(f"Total Estimated Profit: £{master_df['Profit'].sum():,.2f}")
    print(f"Average Selling Price (Mean across SKUs): £{master_df['Average_Selling_Price'].mean():.2f}")
    print(f"Average Profit Margin (Mean across SKUs): {master_df['Profit_Margin'].mean():.2f}%")
    print(f"Products Below 15% Margin: {(master_df['Profit_Margin'] < 15.0).sum():,}")

    print("\n=== Category Summary ===")
    cat_summary = (
        master_df.groupby("Product_Category", as_index=False)
        .agg(
            Products=("Product_ID", "count"),
            Revenue=("Revenue", "sum"),
            Profit=("Profit", "sum"),
            Avg_Margin=("Profit_Margin", "mean"),
        )
        .sort_values("Profit", ascending=False)
    )
    print(cat_summary.to_string(index=False))
    print(f"\nSaved product master -> {PRODUCT_MASTER_PATH}")


if __name__ == "__main__":
    main()
