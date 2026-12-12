"""
Data inspection, cleaning, non-merchandise flagging, and validation
for the Retail Pricing Intelligence System.
"""

from typing import Dict, Any, Tuple
import numpy as np
import pandas as pd

from config import NON_MERCHANDISE_CODES


def inspect_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Perform exploratory data inspection on the raw transaction DataFrame
    before making any modifications.
    """
    invoice_str = df["InvoiceNo"].astype(str).str.strip()
    stock_str = df["StockCode"].astype(str).str.strip()
    desc_series = df["Description"]
    date_series = pd.to_datetime(df["InvoiceDate"], errors="coerce")

    summary: Dict[str, Any] = {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": {col: int(df[col].isna().sum()) for col in df.columns},
        "exact_duplicates": int(df.duplicated().sum()),
        "cancelled_invoices_count": int(invoice_str.str.upper().str.startswith("C").sum()),
        "unique_stock_codes": int(stock_str.nunique(dropna=True)),
        "unique_descriptions": int(desc_series.dropna().astype(str).str.strip().nunique()),
        "unique_countries": int(df["Country"].nunique(dropna=True)),
        "date_min": str(date_series.min()) if not date_series.isna().all() else None,
        "date_max": str(date_series.max()) if not date_series.isna().all() else None,
        "unit_price_min": float(pd.to_numeric(df["UnitPrice"], errors="coerce").min()),
        "unit_price_max": float(pd.to_numeric(df["UnitPrice"], errors="coerce").max()),
        "quantity_min": float(pd.to_numeric(df["Quantity"], errors="coerce").min()),
        "quantity_max": float(pd.to_numeric(df["Quantity"], errors="coerce").max()),
        "numeric_summary": df.select_dtypes(include=[np.number]).describe().to_dict(),
    }
    return summary


def flag_non_merchandise(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identify and flag non-merchandise records (postage, manual adjustments,
    discounts, bank charges, samples, carriage, marketplace fees).
    """
    out = df.copy()
    code_upper = out["StockCode"].astype(str).str.strip().str.upper()

    out["Is_Non_Merchandise"] = code_upper.isin(NON_MERCHANDISE_CODES.keys())
    out["Non_Merchandise_Reason"] = code_upper.map(NON_MERCHANDISE_CODES).fillna("")
    return out


def clean_transactions(
    df: pd.DataFrame,
    exclude_non_merchandise: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Clean raw transaction records according to business rules and generate a
    transparent data quality & cleaning report.

    Returns:
        cleaned_merchandise_df: Validated merchandise transactions ready for pricing master.
        non_merchandise_df: Flagged non-merchandise transactions preserved for auditability.
        quality_report_df: Detailed report of independent & sequential filter impacts.
    """
    work = df.copy()
    original_count = len(work)

    # Standardize string representations for inspection without losing nulls
    work["InvoiceNo"] = work["InvoiceNo"].astype(str).str.strip()
    work["StockCode"] = work["StockCode"].where(work["StockCode"].isna(), work["StockCode"].astype(str).str.strip())
    work["Description"] = work["Description"].where(
        work["Description"].isna(), work["Description"].astype(str).str.strip()
    )
    work["Quantity"] = pd.to_numeric(work["Quantity"], errors="coerce")
    work["UnitPrice"] = pd.to_numeric(work["UnitPrice"], errors="coerce")
    work["InvoiceDate"] = pd.to_datetime(work["InvoiceDate"], errors="coerce")

    # Independent condition counts (records may satisfy multiple conditions)
    cond_cancelled = work["InvoiceNo"].str.upper().str.startswith("C", na=False)
    cond_non_pos_qty = work["Quantity"].isna() | (work["Quantity"] <= 0)
    cond_non_pos_price = work["UnitPrice"].isna() | (work["UnitPrice"] <= 0)
    cond_missing_desc = work["Description"].isna() | (work["Description"].astype(str).str.strip() == "")
    cond_missing_stock = work["StockCode"].isna() | (work["StockCode"].astype(str).str.strip() == "")
    cond_invalid_date = work["InvoiceDate"].isna()
    cond_duplicate = work.duplicated()

    report_rows = [
        {
            "Step": "0. Original Dataset",
            "Filter_Rule": "Raw input records",
            "Independent_Matching_Records": original_count,
            "Sequential_Records_Removed": 0,
            "Remaining_Records": original_count,
        }
    ]

    def _apply_step(step_name: str, rule_desc: str, mask_to_remove: pd.Series, indep_count: int) -> None:
        nonlocal work
        before = len(work)
        work = work.loc[~mask_to_remove].copy()
        removed = before - len(work)
        report_rows.append(
            {
                "Step": step_name,
                "Filter_Rule": rule_desc,
                "Independent_Matching_Records": int(indep_count),
                "Sequential_Records_Removed": int(removed),
                "Remaining_Records": int(len(work)),
            }
        )

    _apply_step(
        "1. Cancelled Invoices",
        "Remove InvoiceNo starting with 'C'",
        work["InvoiceNo"].str.upper().str.startswith("C", na=False),
        cond_cancelled.sum(),
    )
    _apply_step(
        "2. Non-Positive Quantity",
        "Remove Quantity <= 0 or NaN",
        work["Quantity"].isna() | (work["Quantity"] <= 0),
        cond_non_pos_qty.sum(),
    )
    _apply_step(
        "3. Non-Positive UnitPrice",
        "Remove UnitPrice <= 0 or NaN",
        work["UnitPrice"].isna() | (work["UnitPrice"] <= 0),
        cond_non_pos_price.sum(),
    )
    _apply_step(
        "4. Missing Description",
        "Remove null or blank Description",
        work["Description"].isna() | (work["Description"].astype(str).str.strip() == ""),
        cond_missing_desc.sum(),
    )
    _apply_step(
        "5. Missing StockCode",
        "Remove null or blank StockCode",
        work["StockCode"].isna() | (work["StockCode"].astype(str).str.strip() == ""),
        cond_missing_stock.sum(),
    )
    _apply_step(
        "6. Invalid InvoiceDate",
        "Remove unparseable InvoiceDate",
        work["InvoiceDate"].isna(),
        cond_invalid_date.sum(),
    )
    _apply_step(
        "7. Exact Duplicates",
        "Remove exact duplicate rows",
        work.duplicated(),
        cond_duplicate.sum(),
    )

    # Flag non-merchandise records before optional exclusion
    work = flag_non_merchandise(work)
    non_merch_mask = work["Is_Non_Merchandise"]
    non_merchandise_df = work.loc[non_merch_mask].copy()

    if exclude_non_merchandise:
        before_nm = len(work)
        work = work.loc[~non_merch_mask].copy()
        removed_nm = before_nm - len(work)
        report_rows.append(
            {
                "Step": "8. Non-Merchandise Exclusion",
                "Filter_Rule": "Flagged & excluded non-merchandise StockCodes (POST, DOT, M, D, S, BANK CHARGES, C2, AMAZONFEE, CRUK, PADS)",
                "Independent_Matching_Records": int(non_merch_mask.sum()),
                "Sequential_Records_Removed": int(removed_nm),
                "Remaining_Records": int(len(work)),
            }
        )

    # Ensure clean numeric types and calculate Revenue_GBP
    work["Quantity"] = work["Quantity"].astype(int) if (work["Quantity"] % 1 == 0).all() else work["Quantity"].astype(float)
    work["UnitPrice"] = work["UnitPrice"].astype(float)
    work["Revenue_GBP"] = (work["Quantity"] * work["UnitPrice"]).round(4)

    # Preserve missing CustomerID as NaN/blank; normalize valid IDs cleanly
    work["CustomerID"] = pd.to_numeric(work["CustomerID"], errors="coerce")
    work["Country"] = work["Country"].astype(str).str.strip()

    report_rows.append(
        {
            "Step": "9. Final Validated Dataset",
            "Filter_Rule": (
                f"Missing CustomerID preserved: {int(work['CustomerID'].isna().sum())}; "
                f"Remaining duplicates: {int(work.duplicated().sum())}"
            ),
            "Independent_Matching_Records": int(len(work)),
            "Sequential_Records_Removed": int(original_count - len(work)),
            "Remaining_Records": int(len(work)),
        }
    )

    quality_report_df = pd.DataFrame(report_rows)
    return work.reset_index(drop=True), non_merchandise_df.reset_index(drop=True), quality_report_df


def validate_cleaned_transactions(df: pd.DataFrame) -> Dict[str, bool]:
    """
    Validate that cleaned transactions satisfy all data quality invariants.
    Raises AssertionError if any critical invariant is violated.
    """
    checks = {
        "no_non_positive_prices": bool((df["UnitPrice"] > 0).all()),
        "no_non_positive_quantities": bool((df["Quantity"] > 0).all()),
        "no_cancelled_invoices": bool(~df["InvoiceNo"].astype(str).str.upper().str.startswith("C").any()),
        "no_missing_descriptions": bool(
            df["Description"].notna().all() and (df["Description"].astype(str).str.strip() != "").all()
        ),
        "no_missing_stock_codes": bool(
            df["StockCode"].notna().all() and (df["StockCode"].astype(str).str.strip() != "").all()
        ),
        "revenue_matches_qty_times_price": bool(
            np.allclose(df["Revenue_GBP"], df["Quantity"] * df["UnitPrice"], atol=1e-2)
        ),
        "valid_invoice_dates": bool(pd.api.types.is_datetime64_any_dtype(df["InvoiceDate"]) and df["InvoiceDate"].notna().all()),
        "no_exact_duplicates": bool(df.duplicated().sum() == 0),
    }

    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise ValueError(f"Data validation failed on checks: {failed}")

    return checks
