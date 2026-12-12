"""
Shared UI helpers, cached data loaders, Plotly theme, and export utilities
for the Retail Pricing Intelligence Streamlit application.
"""

from io import BytesIO
import sys
from pathlib import Path
from typing import Optional, Tuple
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    CLEANED_TRANSACTIONS_PATH,
    DATA_QUALITY_REPORT_PATH,
    DB_PATH,
    LOGO_PATH,
    PROCESSED_DATA_DIR,
    PRODUCT_MASTER_PATH,
    RANDOM_SEED,
    SIMULATED_DATA_DISCLAIMER,
    STYLES_PATH,
    get_raw_dataset_path,
)
from src.data_loader import (
    load_cleaned_transactions,
    load_data_quality_report,
    load_product_master,
    load_raw_transactions,
)
from src.data_cleaning import clean_transactions, validate_cleaned_transactions
from src.feature_engineering import build_product_master
from src.database import init_database


def ensure_data_ready() -> None:
    """
    Ensure processed CSVs and SQLite database exist. If missing, attempt to
    build them from the raw Excel file; otherwise surface a clear setup message.
    """
    if PRODUCT_MASTER_PATH.exists() and CLEANED_TRANSACTIONS_PATH.exists():
        if not DB_PATH.exists():
            master_df = load_product_master()
            init_database(master_df)
        return

    try:
        raw_path = get_raw_dataset_path()
    except FileNotFoundError as exc:
        st.error(
            f"Data files are not available yet. {exc}\n\n"
            "Please place `Online Retail.xlsx` or `Retail_Pricing_Working_Dataset.xlsx` "
            "inside `data/raw/` and reload the application."
        )
        st.stop()

    with st.spinner("Preparing cleaned transactions, product master, and SQLite database..."):
        PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        raw_df = load_raw_transactions(raw_path)
        cleaned_df, _, report_df = clean_transactions(raw_df, exclude_non_merchandise=True)
        validate_cleaned_transactions(cleaned_df)
        cleaned_df.to_csv(CLEANED_TRANSACTIONS_PATH, index=False)
        report_df.to_csv(DATA_QUALITY_REPORT_PATH, index=False)

        master_df = build_product_master(cleaned_df, seed=RANDOM_SEED)
        master_df.to_csv(PRODUCT_MASTER_PATH, index=False)
        init_database(master_df)


@st.cache_data(show_spinner=False)
def get_master_data() -> pd.DataFrame:
    ensure_data_ready()
    return load_product_master()


@st.cache_data(show_spinner=False)
def get_cleaned_transactions() -> pd.DataFrame:
    ensure_data_ready()
    return load_cleaned_transactions()


@st.cache_data(show_spinner=False)
def get_quality_report() -> pd.DataFrame:
    ensure_data_ready()
    return load_data_quality_report()


def apply_custom_css() -> None:
    """Inject custom SaaS stylesheet."""
    if STYLES_PATH.exists():
        css = STYLES_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_sidebar_branding() -> None:
    """Render clean branding in the navigation sidebar."""
    with st.sidebar:
        if LOGO_PATH.exists():
            col_l, col_r = st.columns([1, 3])
            with col_l:
                st.image(str(LOGO_PATH), width=46)
            with col_r:
                st.markdown("**Retail Pricing**\n\nIntelligence")
        else:
            st.markdown("### Retail Pricing Intelligence")
        st.caption("Data-Driven Pricing & Profitability (GBP)")
        st.divider()


def render_page_header(title: str, subtitle: str) -> None:
    """Render consistent page title and subtitle."""
    st.title(title)
    st.markdown(f'<p class="page-subtitle">{subtitle}</p>', unsafe_allow_html=True)


def render_disclaimer() -> None:
    """Render the mandatory simulated-data disclaimer banner."""
    st.markdown(
        f'<div class="disclaimer-banner"><strong>Analytical Notice:</strong> {SIMULATED_DATA_DISCLAIMER}</div>',
        unsafe_allow_html=True,
    )


def render_kpi_card(
    container,
    label: str,
    value: str,
    subtitle: str = "",
    tone: str = "neutral",
) -> None:
    """Render a styled SaaS KPI card inside a Streamlit column."""
    tone_class = {
        "positive": "kpi-positive",
        "negative": "kpi-negative",
        "warning": "kpi-warning",
        "accent": "kpi-accent",
    }.get(tone, "")
    sub_html = f'<div class="kpi-sub {tone_class}">{subtitle}</div>' if subtitle else ""
    container.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly_chart(fig, title: Optional[str] = None, height: int = 390):
    """Apply consistent light-grey plot background and navy typography to Plotly figures."""
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=15, color="#0F172A")))
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F1F5F9",
        font=dict(color="#1E293B", family="Inter, Segoe UI, sans-serif", size=12),
        margin=dict(l=20, r=20, t=48 if title else 24, b=24),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1")
    fig.update_yaxes(gridcolor="#E2E8F0", zerolinecolor="#CBD5E1")
    return fig


def render_global_product_filters(
    master_df: pd.DataFrame,
    key_prefix: str = "global",
    include_country_filter: bool = False,
    cleaned_df: Optional[pd.DataFrame] = None,
) -> Tuple[pd.DataFrame, Optional[str]]:
    """
    Render sidebar filters for Category, Product Search, Price Range,
    Profit Margin Range, and optional Country filter.
    """
    with st.sidebar:
        st.subheader("Portfolio Filters")
        categories = sorted(master_df["Product_Category"].unique().tolist())
        selected_cats = st.multiselect(
            "Product Category",
            options=categories,
            default=categories,
            key=f"{key_prefix}_cats",
        )

        search_term = st.text_input(
            "Product Name / Code Search",
            value="",
            placeholder="e.g. LANTERN or 85123A",
            key=f"{key_prefix}_search",
        ).strip()

        min_p = float(master_df["Average_Selling_Price"].min())
        max_p = float(master_df["Average_Selling_Price"].max())
        price_range = st.slider(
            "Selling Price Range (£)",
            min_value=min_p,
            max_value=max(max_p, min_p + 1.0),
            value=(min_p, max_p),
            step=0.5,
            key=f"{key_prefix}_price",
        )

        min_m = float(master_df["Profit_Margin"].min())
        max_m = float(master_df["Profit_Margin"].max())
        margin_range = st.slider(
            "Profit Margin Range (%)",
            min_value=min_m,
            max_value=max(max_m, min_m + 1.0),
            value=(min_m, max_m),
            step=1.0,
            key=f"{key_prefix}_margin",
        )

        selected_country: Optional[str] = None
        if include_country_filter and cleaned_df is not None:
            countries = ["All Countries"] + sorted(cleaned_df["Country"].dropna().unique().tolist())
            selected_country = st.selectbox(
                "Transaction Country (optional)",
                options=countries,
                index=0,
                key=f"{key_prefix}_country",
            )

    filtered = master_df[
        (master_df["Product_Category"].isin(selected_cats))
        & (master_df["Average_Selling_Price"].between(price_range[0], price_range[1]))
        & (master_df["Profit_Margin"].between(margin_range[0], margin_range[1]))
    ].copy()

    if search_term:
        mask = filtered["Product_Name"].str.contains(search_term, case=False, na=False) | filtered[
            "Product_ID"
        ].str.contains(search_term, case=False, na=False)
        filtered = filtered[mask]

    if include_country_filter and selected_country and selected_country != "All Countries" and cleaned_df is not None:
        country_skus = set(cleaned_df.loc[cleaned_df["Country"] == selected_country, "StockCode"].unique())
        filtered = filtered[filtered["Product_ID"].isin(country_skus)]

    return filtered, selected_country


def build_consolidated_excel(master_df: pd.DataFrame, insights_df: pd.DataFrame) -> bytes:
    """
    Create an in-memory multi-sheet Excel workbook containing:
      - Product Master
      - Pricing Analysis
      - Profitability
      - Competitor Comparison
      - Business Insights
    """
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        master_df.to_excel(writer, sheet_name="Product Master", index=False)

        pricing_cols = [
            "Product_ID",
            "Product_Name",
            "Product_Category",
            "Average_Selling_Price",
            "Minimum_Selling_Price",
            "Maximum_Selling_Price",
            "Cost_Price",
            "Discount_Percentage",
            "Discounted_Selling_Price",
        ]
        master_df[pricing_cols].to_excel(writer, sheet_name="Pricing Analysis", index=False)

        profit_cols = [
            "Product_ID",
            "Product_Name",
            "Product_Category",
            "Total_Units_Sold",
            "Revenue",
            "Total_Cost",
            "Profit",
            "Profit_Per_Unit",
            "Profit_Margin",
            "Markup",
            "Discount_Percentage",
            "Discounted_Profit_Per_Unit",
            "Discounted_Profit_Margin",
        ]
        master_df[profit_cols].to_excel(writer, sheet_name="Profitability", index=False)

        comp_cols = [
            "Product_ID",
            "Product_Name",
            "Product_Category",
            "Average_Selling_Price",
            "Competitor_A_Price",
            "Competitor_B_Price",
            "Competitor_C_Price",
            "Competitor_Avg_Price",
            "Price_Diff_vs_Competitor",
            "Price_Diff_Pct_vs_Competitor",
            "Competitiveness_Status",
        ]
        master_df[comp_cols].to_excel(writer, sheet_name="Competitor Comparison", index=False)

        insights_df.to_excel(writer, sheet_name="Business Insights", index=False)

    return buffer.getvalue()
