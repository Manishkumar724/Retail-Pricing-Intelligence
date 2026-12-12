"""
Page 5: Business Insights & Recommendations
"""

import sys
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
APP_DIR = Path(__file__).resolve().parent.parent
for _p in (str(PROJECT_ROOT), str(APP_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

st.set_page_config(page_title="Business Insights | Retail Pricing Intelligence", page_icon="💡", layout="wide")

from common import (
    apply_custom_css,
    get_master_data,
    render_disclaimer,
    render_global_product_filters,
    render_kpi_card,
    render_page_header,
    render_sidebar_branding,
)
from config import LOW_MARGIN_THRESHOLD_PCT
from src.business_insights import generate_business_insights

apply_custom_css()
render_sidebar_branding()

render_page_header(
    "Business Insights & Recommendations",
    "Actionable, metric-backed pricing and profitability recommendations derived from your portfolio.",
)
render_disclaimer()

master_df = get_master_data()

with st.sidebar:
    st.subheader("Insight Thresholds")
    low_margin_thresh = st.number_input(
        "Low Margin Threshold (%)",
        min_value=5.0,
        max_value=50.0,
        value=float(LOW_MARGIN_THRESHOLD_PCT),
        step=1.0,
        key="ins_low_margin",
    )
    comp_gap_thresh = st.number_input(
        "Competitor Gap Threshold (%)",
        min_value=5.0,
        max_value=30.0,
        value=10.0,
        step=1.0,
        key="ins_comp_gap",
    )

filtered_df, _ = render_global_product_filters(master_df, key_prefix="insights")

if filtered_df.empty:
    st.warning("No products match the current filter selection.")
    st.stop()

insights_df = generate_business_insights(
    filtered_df,
    low_margin_threshold=low_margin_thresh,
    overpriced_threshold_pct=comp_gap_thresh,
    underpriced_threshold_pct=-comp_gap_thresh,
)

# Summary KPIs
high_cnt = int((insights_df["Priority"] == "High").sum()) if not insights_df.empty else 0
med_cnt = int((insights_df["Priority"] == "Medium").sum()) if not insights_df.empty else 0
low_cnt = int((insights_df["Priority"] == "Low").sum()) if not insights_df.empty else 0

k1, k2, k3, k4 = st.columns(4)
render_kpi_card(k1, "Insights Generated", f"{len(insights_df)}", f"Across {len(filtered_df):,} filtered SKUs", "accent")
render_kpi_card(k2, "High Priority Actions", f"{high_cnt}", "Immediate margin/discount review", "negative" if high_cnt > 0 else "positive")
render_kpi_card(k3, "Medium Priority Actions", f"{med_cnt}", "Positioning & category optimization", "warning")
render_kpi_card(k4, "Portfolio Monitoring", f"{low_cnt}", "Core star SKU tracking", "positive")

# Priority filter
priorities = ["All", "High", "Medium", "Low"]
selected_priority = st.radio("Filter Recommendations by Priority", options=priorities, horizontal=True)
display_insights = insights_df if selected_priority == "All" else insights_df[insights_df["Priority"] == selected_priority]

st.markdown("### Strategic Recommendations")
for _, row in display_insights.iterrows():
    badge_cls = {
        "High": "badge-high",
        "Medium": "badge-medium",
        "Low": "badge-low",
    }.get(row["Priority"], "badge-medium")

    st.markdown(
        f"""
        <div class="insight-card">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                <span style="font-size:0.78rem; font-weight:600; color:#64748B; text-transform:uppercase;">
                    {row['Insight_ID']} · {row['Focus_Area']}
                </span>
                <span class="{badge_cls}">{row['Priority']} Priority</span>
            </div>
            <h4 style="margin:0 0 0.45rem 0; color:#0F172A;">{row['Insight_Title']}</h4>
            <p style="margin:0.2rem 0; font-size:0.92rem;"><strong>Supporting Metric:</strong> {row['Supporting_Metric']}</p>
            <p style="margin:0.2rem 0; font-size:0.92rem;"><strong>Business Implication:</strong> {row['Business_Implication']}</p>
            <p style="margin:0.2rem 0; font-size:0.92rem; color:#1E40AF;"><strong>Suggested Action:</strong> {row['Suggested_Action']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("### Insights Summary Table")
st.dataframe(display_insights, use_container_width=True, hide_index=True)

st.download_button(
    label="Download Business Insights Report (CSV)",
    data=insights_df.to_csv(index=False).encode("utf-8"),
    file_name="business_insights_report.csv",
    mime="text/csv",
)
