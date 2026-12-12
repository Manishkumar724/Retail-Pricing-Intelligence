"""
Retail Pricing Intelligence – Main Application Entry Point.
Executive overview, data quality transparency, and centralized export hub.
"""

import sys
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent
for _p in (str(PROJECT_ROOT), str(APP_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

st.set_page_config(
    page_title="Retail Pricing Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

from common import (
    apply_custom_css,
    build_consolidated_excel,
    get_cleaned_transactions,
    get_master_data,
    get_quality_report,
    render_disclaimer,
    render_kpi_card,
    render_page_header,
    render_sidebar_branding,
)
from src.business_insights import generate_business_insights

apply_custom_css()
render_sidebar_branding()

render_page_header(
    "Retail Pricing Intelligence",
    "Data-Driven Product Pricing, Competitor Benchmarking & Profitability Analysis (GBP)",
)
render_disclaimer()

master_df = get_master_data()
cleaned_df = get_cleaned_transactions()
quality_df = get_quality_report()
insights_df = generate_business_insights(master_df)

# Portfolio Snapshot KPIs
c1, c2, c3, c4 = st.columns(4)
render_kpi_card(c1, "Total Merchandise SKUs", f"{len(master_df):,}", "Aggregated by StockCode", "accent")
render_kpi_card(c2, "Cleaned Transactions", f"{len(cleaned_df):,}", f"{cleaned_df['Country'].nunique()} countries", "neutral")
render_kpi_card(c3, "Total Revenue", f"£{master_df['Revenue'].sum():,.2f}", "Historical GBP sales", "positive")
render_kpi_card(c4, "Total Estimated Profit", f"£{master_df['Profit'].sum():,.2f}", f"Avg margin {master_df['Profit_Margin'].mean():.1f}%", "positive")

st.markdown("### Platform Modules")
m1, m2, m3 = st.columns(3)
with m1:
    st.info("**01 · Pricing Overview**\n\nExplore portfolio revenue, profit, category mix, and SKU performance.")
    st.info("**04 · Price Estimator**\n\nCalculate rule-based list & net prices with Conservative/Balanced/Premium scenarios.")
with m2:
    st.info("**02 · Competitor Analysis**\n\nBenchmark retail prices against three simulated market competitors.")
    st.info("**05 · Business Insights**\n\nReview metric-backed recommendations and export insight reports.")
with m3:
    st.info("**03 · Profitability Analysis**\n\nAudit margins, markup, cost vs. price, and promotional discount erosion.")

st.divider()
st.markdown("### Data Pipeline & Quality Transparency")
st.caption(
    "Source: UCI Online Retail Working Dataset (75,000-row monthly stratified sample). "
    "Non-merchandise codes (POST, DOT, M, C2, BANK CHARGES, AMAZONFEE) are flagged and excluded from product pricing."
)
st.dataframe(quality_df, use_container_width=True, hide_index=True)

st.divider()
st.markdown("### Data & Report Export Hub")
e1, e2, e3 = st.columns(3)
with e1:
    st.download_button(
        label="Download Cleaned Transactions (CSV)",
        data=cleaned_df.to_csv(index=False).encode("utf-8"),
        file_name="cleaned_transactions.csv",
        mime="text/csv",
        use_container_width=True,
    )
with e2:
    st.download_button(
        label="Download Product Master (CSV)",
        data=master_df.to_csv(index=False).encode("utf-8"),
        file_name="retail_pricing_master.csv",
        mime="text/csv",
        use_container_width=True,
    )
with e3:
    excel_bytes = build_consolidated_excel(master_df, insights_df)
    st.download_button(
        label="Download Consolidated Workbook (XLSX)",
        data=excel_bytes,
        file_name="retail_pricing_intelligence_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
