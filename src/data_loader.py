"""
Data loading utilities for raw Excel workbooks and processed CSV datasets.
"""

from pathlib import Path
from typing import Optional
import pandas as pd

from config import (
    CLEANED_TRANSACTIONS_PATH,
    DATA_QUALITY_REPORT_PATH,
    PRODUCT_MASTER_PATH,
    get_raw_dataset_path,
)


def load_raw_transactions(file_path: Optional[Path] = None) -> pd.DataFrame:
    """
    Load raw transaction data from the Excel dataset.

    Supports both the full 'Online Retail.xlsx' (default first sheet) and
    'Retail_Pricing_Working_Dataset.xlsx' (sheet 'Transactions').
    """
    path = Path(file_path) if file_path is not None else get_raw_dataset_path()
    if not path.exists():
        raise FileNotFoundError(f"Raw dataset file not found: {path}")

    xl = pd.ExcelFile(path, engine="openpyxl")
    sheet_name = "Transactions" if "Transactions" in xl.sheet_names else xl.sheet_names[0]
    df = pd.read_excel(xl, sheet_name=sheet_name)

    # Drop derived Revenue_GBP if present in the working dataset so cleaning
    # and feature engineering compute and validate Revenue_GBP consistently.
    if "Revenue_GBP" in df.columns:
        df = df.drop(columns=["Revenue_GBP"])

    return df


def load_cleaned_transactions(file_path: Optional[Path] = None) -> pd.DataFrame:
    """Load cleaned transaction-level CSV."""
    path = Path(file_path) if file_path is not None else CLEANED_TRANSACTIONS_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Cleaned transactions file not found at {path}. Run the data pipeline first."
        )
    df = pd.read_csv(path, parse_dates=["InvoiceDate"], dtype={"InvoiceNo": str, "StockCode": str})
    return df


def load_product_master(file_path: Optional[Path] = None) -> pd.DataFrame:
    """Load the product-level master pricing dataset."""
    path = Path(file_path) if file_path is not None else PRODUCT_MASTER_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Product master file not found at {path}. Run the data pipeline first."
        )
    df = pd.read_csv(
        path,
        parse_dates=["First_Sale_Date", "Last_Sale_Date"],
        dtype={"Product_ID": str},
    )
    return df


def load_data_quality_report(file_path: Optional[Path] = None) -> pd.DataFrame:
    """Load the data quality & cleaning report CSV."""
    path = Path(file_path) if file_path is not None else DATA_QUALITY_REPORT_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"Data quality report not found at {path}. Run the data pipeline first."
        )
    return pd.read_csv(path)
