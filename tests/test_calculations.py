"""
Automated tests for revenue, profit, margin, markup, discount, and
product-master reproducibility calculations.
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.feature_engineering import build_product_master, compute_profitability_metrics


def test_profitability_and_discount_calculations():
    df = pd.DataFrame(
        [
            {
                "Product_ID": "SKU1",
                "Product_Name": "TEST MUG",
                "Product_Category": "Home & Kitchen",
                "Total_Units_Sold": 10,
                "Average_Selling_Price": 20.0,
                "Cost_Price": 12.0,
                "Competitor_Avg_Price": 18.0,
                "Discount_Percentage": 10.0,
            }
        ]
    )
    out = compute_profitability_metrics(df)
    row = out.iloc[0]

    # Revenue = 10 * 20 = 200
    assert row["Revenue"] == pytest.approx(200.0, abs=0.01)
    # Total Cost = 10 * 12 = 120
    assert row["Total_Cost"] == pytest.approx(120.0, abs=0.01)
    # Profit = 200 - 120 = 80
    assert row["Profit"] == pytest.approx(80.0, abs=0.01)
    # Profit Margin = (80 / 200) * 100 = 40%
    assert row["Profit_Margin"] == pytest.approx(40.0, abs=0.01)
    # Markup = ((20 - 12) / 12) * 100 = 66.67% (distinct from Profit Margin!)
    assert row["Markup"] == pytest.approx(66.67, abs=0.01)
    assert row["Markup"] != row["Profit_Margin"]

    # Discounted Price = 20 * 0.90 = 18.0
    assert row["Discounted_Selling_Price"] == pytest.approx(18.0, abs=0.01)
    # Discounted Profit Per Unit = 18 - 12 = 6.0
    assert row["Discounted_Profit_Per_Unit"] == pytest.approx(6.0, abs=0.01)
    # Discounted Margin = (6 / 18) * 100 = 33.33%
    assert row["Discounted_Profit_Margin"] == pytest.approx(33.33, abs=0.01)

    # Competitor diff = 20 - 18 = +2.0 (+11.11%)
    assert row["Price_Diff_vs_Competitor"] == pytest.approx(2.0, abs=0.01)
    assert row["Price_Diff_Pct_vs_Competitor"] == pytest.approx(11.11, abs=0.01)
    assert row["Competitiveness_Status"] == "Above Competitor Average"


def test_zero_denominator_safety():
    df = pd.DataFrame(
        [
            {
                "Product_ID": "SKU_ZERO",
                "Product_Name": "ZERO TEST",
                "Product_Category": "Other / Uncategorized",
                "Total_Units_Sold": 0,
                "Average_Selling_Price": 0.0,
                "Cost_Price": 0.0,
                "Competitor_Avg_Price": 0.0,
                "Discount_Percentage": 0.0,
            }
        ]
    )
    out = compute_profitability_metrics(df)
    row = out.iloc[0]
    assert row["Profit_Margin"] == 0.0
    assert row["Markup"] == 0.0
    assert row["Discounted_Profit_Margin"] == 0.0


def test_revenue_weighted_asp_and_reproducibility():
    tx = pd.DataFrame(
        [
            {"InvoiceNo": "1", "StockCode": "A1", "Description": "RED MUG", "Quantity": 10, "InvoiceDate": "2010-12-01", "UnitPrice": 2.0, "CustomerID": 1, "Country": "United Kingdom", "Revenue_GBP": 20.0},
            {"InvoiceNo": "2", "StockCode": "A1", "Description": "RED MUG", "Quantity": 2, "InvoiceDate": "2010-12-02", "UnitPrice": 5.0, "CustomerID": 2, "Country": "France", "Revenue_GBP": 10.0},
        ]
    )
    m1 = build_product_master(tx, seed=42)
    m2 = build_product_master(tx, seed=42)

    # Revenue-weighted ASP = 30 / 12 = 2.50 (NOT simple mean (2+5)/2 = 3.50)
    assert m1.iloc[0]["Average_Selling_Price"] == pytest.approx(2.50, abs=0.01)
    # Reproducibility across runs
    assert m1.iloc[0]["Cost_Price"] == m2.iloc[0]["Cost_Price"]
    assert m1.iloc[0]["Competitor_Avg_Price"] == m2.iloc[0]["Competitor_Avg_Price"]
    assert m1.iloc[0]["Discount_Percentage"] == m2.iloc[0]["Discount_Percentage"]
