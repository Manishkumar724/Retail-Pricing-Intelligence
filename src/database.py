"""
SQLite database creation, data ingestion, and query helper utilities.
"""

import sqlite3
import sys
from pathlib import Path
from typing import Optional
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import DB_PATH, PRODUCT_MASTER_PATH, SCHEMA_SQL_PATH


def init_database(
    master_df: Optional[pd.DataFrame] = None,
    db_path: Optional[Path] = None,
    schema_path: Optional[Path] = None,
) -> Path:
    """
    Create or rebuild the SQLite database from sql/schema.sql and populate
    products, product_pricing, product_sales, and competitor_pricing tables.
    """
    target_db = Path(db_path) if db_path is not None else DB_PATH
    target_schema = Path(schema_path) if schema_path is not None else SCHEMA_SQL_PATH

    if master_df is None:
        master_df = pd.read_csv(PRODUCT_MASTER_PATH, dtype={"Product_ID": str})

    schema_sql = target_schema.read_text(encoding="utf-8")

    conn = sqlite3.connect(target_db)
    try:
        conn.executescript(schema_sql)

        products_df = master_df[["Product_ID", "Product_Name", "Product_Category"]].rename(
            columns={
                "Product_ID": "product_id",
                "Product_Name": "product_name",
                "Product_Category": "product_category",
            }
        )
        products_df.to_sql("products", conn, if_exists="append", index=False)

        pricing_df = master_df[
            [
                "Product_ID",
                "Average_Selling_Price",
                "Minimum_Selling_Price",
                "Maximum_Selling_Price",
                "Cost_Price",
                "Discount_Percentage",
                "Profit_Per_Unit",
                "Profit_Margin",
                "Markup",
                "Discounted_Selling_Price",
                "Discounted_Profit_Per_Unit",
                "Discounted_Profit_Margin",
            ]
        ].rename(
            columns={
                "Product_ID": "product_id",
                "Average_Selling_Price": "average_selling_price",
                "Minimum_Selling_Price": "minimum_selling_price",
                "Maximum_Selling_Price": "maximum_selling_price",
                "Cost_Price": "cost_price",
                "Discount_Percentage": "discount_percentage",
                "Profit_Per_Unit": "profit_per_unit",
                "Profit_Margin": "profit_margin",
                "Markup": "markup",
                "Discounted_Selling_Price": "discounted_selling_price",
                "Discounted_Profit_Per_Unit": "discounted_profit_per_unit",
                "Discounted_Profit_Margin": "discounted_profit_margin",
            }
        )
        pricing_df.to_sql("product_pricing", conn, if_exists="append", index=False)

        sales_df = master_df[
            [
                "Product_ID",
                "Total_Units_Sold",
                "Total_Revenue",
                "Total_Cost",
                "Profit",
                "Number_of_Invoices",
                "First_Sale_Date",
                "Last_Sale_Date",
                "Number_of_Countries",
            ]
        ].copy()
        sales_df["First_Sale_Date"] = sales_df["First_Sale_Date"].astype(str)
        sales_df["Last_Sale_Date"] = sales_df["Last_Sale_Date"].astype(str)
        sales_df = sales_df.rename(
            columns={
                "Product_ID": "product_id",
                "Total_Units_Sold": "total_units_sold",
                "Total_Revenue": "total_revenue",
                "Total_Cost": "total_cost",
                "Profit": "profit",
                "Number_of_Invoices": "number_of_invoices",
                "First_Sale_Date": "first_sale_date",
                "Last_Sale_Date": "last_sale_date",
                "Number_of_Countries": "number_of_countries",
            }
        )
        sales_df.to_sql("product_sales", conn, if_exists="append", index=False)

        competitor_df = master_df[
            [
                "Product_ID",
                "Competitor_A_Price",
                "Competitor_B_Price",
                "Competitor_C_Price",
                "Competitor_Avg_Price",
                "Price_Diff_vs_Competitor",
                "Price_Diff_Pct_vs_Competitor",
                "Competitiveness_Status",
            ]
        ].rename(
            columns={
                "Product_ID": "product_id",
                "Competitor_A_Price": "competitor_a_price",
                "Competitor_B_Price": "competitor_b_price",
                "Competitor_C_Price": "competitor_c_price",
                "Competitor_Avg_Price": "competitor_avg_price",
                "Price_Diff_vs_Competitor": "price_diff_vs_competitor",
                "Price_Diff_Pct_vs_Competitor": "price_diff_pct_vs_competitor",
                "Competitiveness_Status": "competitiveness_status",
            }
        )
        competitor_df.to_sql("competitor_pricing", conn, if_exists="append", index=False)

        conn.commit()
    finally:
        conn.close()

    return target_db


def run_query(query: str, db_path: Optional[Path] = None) -> pd.DataFrame:
    """Execute a read-only SQL query against the SQLite database."""
    target_db = Path(db_path) if db_path is not None else DB_PATH
    conn = sqlite3.connect(target_db)
    try:
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()


if __name__ == "__main__":
    db_file = init_database()
    print(f"SQLite database initialized at: {db_file}")
    counts = run_query(
        """
        SELECT
            (SELECT COUNT(*) FROM products) AS products_count,
            (SELECT COUNT(*) FROM product_pricing) AS pricing_count,
            (SELECT COUNT(*) FROM product_sales) AS sales_count,
            (SELECT COUNT(*) FROM competitor_pricing) AS competitor_count
        """
    )
    print(counts.to_string(index=False))
