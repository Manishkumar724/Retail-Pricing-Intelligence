"""
Automated tests for data cleaning, validation, and non-merchandise handling.
"""

import sys
from pathlib import Path
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_cleaning import clean_transactions, validate_cleaned_transactions


def _sample_dirty_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            # Valid merchandise row 1
            {"InvoiceNo": "536365", "StockCode": "71053", "Description": " WHITE METAL LANTERN ", "Quantity": 6, "InvoiceDate": "2010-12-01 08:26", "UnitPrice": 3.39, "CustomerID": 17850, "Country": "United Kingdom"},
            # Exact duplicate of row 1
            {"InvoiceNo": "536365", "StockCode": "71053", "Description": " WHITE METAL LANTERN ", "Quantity": 6, "InvoiceDate": "2010-12-01 08:26", "UnitPrice": 3.39, "CustomerID": 17850, "Country": "United Kingdom"},
            # Valid row with missing CustomerID (must be preserved)
            {"InvoiceNo": "536366", "StockCode": "22633", "Description": "HAND WARMER UNION JACK", "Quantity": 4, "InvoiceDate": "2010-12-01 08:28", "UnitPrice": 1.85, "CustomerID": None, "Country": "United Kingdom"},
            # Cancelled invoice
            {"InvoiceNo": "C536379", "StockCode": "22633", "Description": "HAND WARMER UNION JACK", "Quantity": -1, "InvoiceDate": "2010-12-01 09:41", "UnitPrice": 1.85, "CustomerID": 14527, "Country": "United Kingdom"},
            # Negative quantity without 'C'
            {"InvoiceNo": "536380", "StockCode": "22633", "Description": "HAND WARMER UNION JACK", "Quantity": -5, "InvoiceDate": "2010-12-01 09:42", "UnitPrice": 1.85, "CustomerID": 14527, "Country": "United Kingdom"},
            # Zero/invalid unit price
            {"InvoiceNo": "536381", "StockCode": "22633", "Description": "HAND WARMER UNION JACK", "Quantity": 2, "InvoiceDate": "2010-12-01 09:43", "UnitPrice": 0.0, "CustomerID": 14527, "Country": "United Kingdom"},
            # Missing product description
            {"InvoiceNo": "536382", "StockCode": "22633", "Description": None, "Quantity": 2, "InvoiceDate": "2010-12-01 09:44", "UnitPrice": 1.85, "CustomerID": 14527, "Country": "United Kingdom"},
            # Non-merchandise postage
            {"InvoiceNo": "536403", "StockCode": "POST", "Description": "POSTAGE", "Quantity": 1, "InvoiceDate": "2010-12-01 11:27", "UnitPrice": 15.0, "CustomerID": 12791, "Country": "Netherlands"},
        ]
    )


def test_clean_transactions_removes_invalid_and_preserves_missing_customer():
    raw = _sample_dirty_df()
    cleaned, non_merch, report = clean_transactions(raw, exclude_non_merchandise=True)

    # Should keep only the 2 valid unique merchandise rows
    assert len(cleaned) == 2
    assert len(non_merch) == 1
    assert non_merch.iloc[0]["StockCode"] == "POST"

    # Whitespace trimmed from Description
    assert cleaned.iloc[0]["Description"] == "WHITE METAL LANTERN"

    # Missing CustomerID preserved
    assert cleaned["CustomerID"].isna().sum() == 1

    # Revenue calculated accurately
    assert pytest.approx(cleaned.iloc[0]["Revenue_GBP"], abs=1e-4) == 6 * 3.39

    # Validation passes
    checks = validate_cleaned_transactions(cleaned)
    assert all(checks.values())
    assert not report.empty
