"""
Product-level aggregation, transparent keyword categorization, reproducible
simulated business fields (costs, competitor prices, discounts), and
profitability metric calculations.
"""

import hashlib
from typing import Dict, Tuple
import numpy as np
import pandas as pd

from config import (
    CATEGORY_COST_RATIOS,
    CATEGORY_KEYWORDS,
    COMPETITOR_TOLERANCE_PCT,
    RANDOM_SEED,
)


def categorize_product(
    description: str,
    keyword_map: Dict[str, list] = CATEGORY_KEYWORDS,
) -> str:
    """
    Map a product description to a retail category using transparent keyword rules.
    Returns 'Other / Uncategorized' when no keyword matches.
    """
    if not isinstance(description, str) or not description.strip():
        return "Other / Uncategorized"

    desc_upper = description.upper()
    for category, keywords in keyword_map.items():
        for kw in keywords:
            if kw in desc_upper:
                return category
    return "Other / Uncategorized"


def _product_rng(product_id: str, seed: int = RANDOM_SEED) -> np.random.Generator:
    """Create a deterministic per-product RNG independent of row ordering."""
    digest = hashlib.md5(f"{seed}:{product_id}".encode("utf-8")).hexdigest()
    int_seed = int(digest[:16], 16)
    return np.random.default_rng(int_seed)


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default if denominator is zero or NaN."""
    if denominator is None or np.isnan(denominator) or denominator == 0:
        return default
    return float(numerator) / float(denominator)


def classify_competitiveness(
    our_price: float,
    competitor_avg: float,
    tolerance_pct: float = COMPETITOR_TOLERANCE_PCT,
) -> str:
    """Classify price position relative to competitor average within ±tolerance_pct."""
    if competitor_avg is None or competitor_avg <= 0 or np.isnan(competitor_avg):
        return "Competitive"
    pct_diff = ((our_price - competitor_avg) / competitor_avg) * 100.0
    if pct_diff < -tolerance_pct:
        return "Below Competitor Average"
    if pct_diff > tolerance_pct:
        return "Above Competitor Average"
    return "Competitive"


def build_product_master(
    cleaned_df: pd.DataFrame,
    seed: int = RANDOM_SEED,
    tolerance_pct: float = COMPETITOR_TOLERANCE_PCT,
) -> pd.DataFrame:
    """
    Aggregate cleaned transaction-level data into a product-level master dataset,
    add reproducible simulated cost/competitor/discount fields, and compute
    profitability metrics.
    """
    df = cleaned_df.copy()
    df["StockCode"] = df["StockCode"].astype(str).str.strip()
    df["Description"] = df["Description"].astype(str).str.strip()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    # Determine most frequent valid description per StockCode (alphabetical tie-break)
    desc_counts = (
        df.groupby(["StockCode", "Description"], as_index=False)
        .size()
        .sort_values(["StockCode", "size", "Description"], ascending=[True, False, True])
    )
    canonical_desc = desc_counts.drop_duplicates(subset=["StockCode"], keep="first")[
        ["StockCode", "Description"]
    ].rename(columns={"Description": "Product_Name"})

    # Aggregate transaction metrics by StockCode
    agg_df = (
        df.groupby("StockCode", as_index=False)
        .agg(
            Total_Units_Sold=("Quantity", "sum"),
            Total_Revenue=("Revenue_GBP", "sum"),
            Minimum_Selling_Price=("UnitPrice", "min"),
            Maximum_Selling_Price=("UnitPrice", "max"),
            Number_of_Invoices=("InvoiceNo", "nunique"),
            First_Sale_Date=("InvoiceDate", "min"),
            Last_Sale_Date=("InvoiceDate", "max"),
            Number_of_Countries=("Country", "nunique"),
        )
        .rename(columns={"StockCode": "Product_ID"})
    )

    master = agg_df.merge(
        canonical_desc.rename(columns={"StockCode": "Product_ID"}),
        on="Product_ID",
        how="left",
    )

    # Revenue-weighted average selling price: Total Revenue / Total Units Sold
    master["Average_Selling_Price"] = np.where(
        master["Total_Units_Sold"] > 0,
        master["Total_Revenue"] / master["Total_Units_Sold"],
        0.0,
    ).round(2)

    master["Total_Revenue"] = master["Total_Revenue"].round(2)
    master["Minimum_Selling_Price"] = master["Minimum_Selling_Price"].round(2)
    master["Maximum_Selling_Price"] = master["Maximum_Selling_Price"].round(2)

    # Categorization
    master["Product_Category"] = master["Product_Name"].apply(categorize_product)

    # Generate reproducible simulated business fields per product
    cost_prices = []
    comp_a_prices = []
    comp_b_prices = []
    comp_c_prices = []
    discounts = []

    discount_tiers = np.array([0.0, 5.0, 10.0, 15.0, 20.0])
    discount_probs = np.array([0.35, 0.25, 0.20, 0.12, 0.08])

    for _, row in master.iterrows():
        pid = str(row["Product_ID"])
        asp = float(row["Average_Selling_Price"])
        cat = str(row["Product_Category"])
        rng = _product_rng(pid, seed=seed)

        # Simulated Cost Price (positive, normally lower than ASP)
        min_r, max_r = CATEGORY_COST_RATIOS.get(cat, (0.48, 0.68))
        cost_ratio = float(rng.uniform(min_r, max_r))
        # Allow a small realistic subset (~6%) to have tighter/higher cost ratios for low-margin analysis
        if rng.random() < 0.06:
            cost_ratio = float(rng.uniform(0.84, 0.96))
        cost_price = round(max(0.01, asp * cost_ratio), 2)
        if asp > 0.02 and cost_price >= asp:
            cost_price = round(max(0.01, asp * 0.95), 2)
        cost_prices.append(cost_price)

        # Simulated Competitor Prices (3 competitors with realistic dispersion around ASP)
        comp_a = round(max(0.01, asp * float(rng.uniform(0.84, 1.18))), 2)
        comp_b = round(max(0.01, asp * float(rng.uniform(0.82, 1.20))), 2)
        comp_c = round(max(0.01, asp * float(rng.uniform(0.86, 1.16))), 2)
        comp_a_prices.append(comp_a)
        comp_b_prices.append(comp_b)
        comp_c_prices.append(comp_c)

        # Simulated Discount Percentage
        disc = float(rng.choice(discount_tiers, p=discount_probs))
        discounts.append(disc)

    master["Cost_Price"] = cost_prices
    master["Competitor_A_Price"] = comp_a_prices
    master["Competitor_B_Price"] = comp_b_prices
    master["Competitor_C_Price"] = comp_c_prices
    master["Competitor_Avg_Price"] = (
        (master["Competitor_A_Price"] + master["Competitor_B_Price"] + master["Competitor_C_Price"]) / 3.0
    ).round(2)
    master["Discount_Percentage"] = discounts

    # Profitability calculations (Phase 4)
    master = compute_profitability_metrics(master, tolerance_pct=tolerance_pct)

    # Order columns cleanly
    ordered_cols = [
        "Product_ID",
        "Product_Name",
        "Product_Category",
        "Total_Units_Sold",
        "Total_Revenue",
        "Average_Selling_Price",
        "Minimum_Selling_Price",
        "Maximum_Selling_Price",
        "Number_of_Invoices",
        "First_Sale_Date",
        "Last_Sale_Date",
        "Number_of_Countries",
        "Cost_Price",
        "Competitor_A_Price",
        "Competitor_B_Price",
        "Competitor_C_Price",
        "Competitor_Avg_Price",
        "Discount_Percentage",
        "Revenue",
        "Total_Cost",
        "Profit",
        "Profit_Margin",
        "Markup",
        "Profit_Per_Unit",
        "Discounted_Selling_Price",
        "Discounted_Profit_Per_Unit",
        "Discounted_Profit_Margin",
        "Price_Diff_vs_Competitor",
        "Price_Diff_Pct_vs_Competitor",
        "Competitiveness_Status",
    ]
    return master[ordered_cols]


def compute_profitability_metrics(
    df: pd.DataFrame,
    tolerance_pct: float = COMPETITOR_TOLERANCE_PCT,
) -> pd.DataFrame:
    """
    Compute Revenue, Total_Cost, Profit, Profit_Margin, Markup, Discounted metrics,
    and Competitor comparison columns with safe zero-division handling.
    """
    out = df.copy()

    out["Revenue"] = (out["Total_Units_Sold"] * out["Average_Selling_Price"]).round(2)
    out["Total_Cost"] = (out["Total_Units_Sold"] * out["Cost_Price"]).round(2)
    out["Profit"] = (out["Revenue"] - out["Total_Cost"]).round(2)

    out["Profit_Margin"] = np.where(
        out["Revenue"] > 0,
        (out["Profit"] / out["Revenue"]) * 100.0,
        0.0,
    ).round(2)

    out["Markup"] = np.where(
        out["Cost_Price"] > 0,
        ((out["Average_Selling_Price"] - out["Cost_Price"]) / out["Cost_Price"]) * 100.0,
        0.0,
    ).round(2)

    out["Profit_Per_Unit"] = (out["Average_Selling_Price"] - out["Cost_Price"]).round(2)

    out["Discounted_Selling_Price"] = (
        out["Average_Selling_Price"] * (1.0 - out["Discount_Percentage"] / 100.0)
    ).round(2)

    out["Discounted_Profit_Per_Unit"] = (
        out["Discounted_Selling_Price"] - out["Cost_Price"]
    ).round(2)

    out["Discounted_Profit_Margin"] = np.where(
        out["Discounted_Selling_Price"] > 0,
        (out["Discounted_Profit_Per_Unit"] / out["Discounted_Selling_Price"]) * 100.0,
        0.0,
    ).round(2)

    out["Price_Diff_vs_Competitor"] = (
        out["Average_Selling_Price"] - out["Competitor_Avg_Price"]
    ).round(2)

    out["Price_Diff_Pct_vs_Competitor"] = np.where(
        out["Competitor_Avg_Price"] > 0,
        ((out["Average_Selling_Price"] - out["Competitor_Avg_Price"]) / out["Competitor_Avg_Price"]) * 100.0,
        0.0,
    ).round(2)

    out["Competitiveness_Status"] = [
        classify_competitiveness(p, c, tolerance_pct=tolerance_pct)
        for p, c in zip(out["Average_Selling_Price"], out["Competitor_Avg_Price"])
    ]

    return out
