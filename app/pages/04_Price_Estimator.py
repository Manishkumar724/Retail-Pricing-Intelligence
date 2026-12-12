"""
Page 4: Interactive Retail Price Estimator
Rule-based pricing engine (no machine learning).
"""

import sys
from pathlib import Path
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
APP_DIR = Path(__file__).resolve().parent.parent
for _p in (str(PROJECT_ROOT), str(APP_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

st.set_page_config(page_title="Price Estimator | Retail Pricing Intelligence", page_icon="🧮", layout="wide")

from common import (
    apply_custom_css,
    get_master_data,
    render_kpi_card,
    render_page_header,
    render_sidebar_branding,
    style_plotly_chart,
)
from config import COMPETITOR_TOLERANCE_PCT, PRICING_ENGINE_WARNING, SCENARIO_MARGINS
from src.pricing_engine import compare_pricing_scenarios, estimate_price

apply_custom_css()
render_sidebar_branding()

render_page_header(
    "Retail Price Estimator",
    "Calculate suitable product prices using cost, margin and competitor benchmarks.",
)

master_df = get_master_data()

# Optional quick-fill from existing product catalog
with st.expander("Optional: Load benchmark values from an existing catalog product", expanded=False):
    product_choices = ["Custom Entry"] + sorted(master_df["Product_Name"].unique().tolist())
    chosen_prod = st.selectbox("Select Catalog Product", options=product_choices, index=0)
    if chosen_prod != "Custom Entry":
        row = master_df[master_df["Product_Name"] == chosen_prod].iloc[0]
        default_name = str(row["Product_Name"])
        default_cost = float(row["Cost_Price"])
        default_comp = float(row["Competitor_Avg_Price"])
        default_disc = float(row["Discount_Percentage"])
    else:
        default_name = ""
        default_cost = 20.00
        default_comp = 30.00
        default_disc = 10.0

# Input Form
st.markdown("### 1. Pricing Inputs")
in1, in2, in3, in4, in5 = st.columns([1.4, 1, 1, 1, 1])
with in1:
    product_name = st.text_input("Product Name (optional)", value=default_name, placeholder="e.g. Ceramic Lantern")
with in2:
    cost_price = st.number_input("Product Cost Price (£)", min_value=0.01, value=default_cost, step=0.50, format="%.2f")
with in3:
    competitor_avg = st.number_input("Competitor Avg Price (£)", min_value=0.00, value=default_comp, step=0.50, format="%.2f")
with in4:
    target_margin = st.number_input("Target Profit Margin (%)", min_value=0.0, max_value=99.0, value=30.0, step=1.0, format="%.1f")
with in5:
    expected_discount = st.number_input("Expected Discount (%)", min_value=0.0, max_value=99.0, value=default_disc, step=1.0, format="%.1f")

tolerance_pct = st.slider(
    "Competitiveness Tolerance Band (±%)",
    min_value=1.0,
    max_value=15.0,
    value=float(COMPETITOR_TOLERANCE_PCT),
    step=1.0,
)

try:
    result = estimate_price(
        cost_price=cost_price,
        competitor_avg_price=competitor_avg,
        target_margin_pct=target_margin,
        discount_pct=expected_discount,
        product_name=product_name,
        tolerance_pct=tolerance_pct,
    )
except ValueError as err:
    st.error(f"Invalid pricing input: {err}")
    st.stop()

# Output KPIs
st.markdown("### 2. Calculated Pricing Recommendation")
k1, k2, k3, k4, k5, k6 = st.columns(6)
render_kpi_card(k1, "Suggested List Price", f"£{result.suggested_list_price:.2f}", "Before discount", "accent")
render_kpi_card(k2, "Discounted Selling Price", f"£{result.discounted_selling_price:.2f}", f"After {result.discount_pct:.1f}% discount", "neutral")
render_kpi_card(k3, "Profit Per Unit", f"£{result.profit_per_unit:.2f}", f"Cost: £{result.cost_price:.2f}", "positive")
render_kpi_card(k4, "Net Profit Margin", f"{result.achieved_margin_pct:.1f}%", f"Target: {result.target_margin_pct:.1f}%", "positive")
render_kpi_card(k5, "Net Markup", f"{result.net_markup_pct:.1f}%", f"List markup: {result.list_markup_pct:.1f}%", "neutral")

status_tone = (
    "negative" if result.competitiveness_status == "Above Competitor Average"
    else "positive" if result.competitiveness_status == "Below Competitor Average"
    else "accent"
)
render_kpi_card(
    k6,
    "Competitor Diff",
    f"£{result.price_difference:+.2f} ({result.pct_difference:+.1f}%)",
    result.competitiveness_status,
    status_tone,
)

st.info(f"**Market Positioning & Trade-Off Analysis:** {result.tradeoff_explanation}")

# Scenario Comparison (Customizable)
st.markdown("### 3. Pricing Scenario Comparison")
sc1, sc2, sc3 = st.columns(3)
with sc1:
    m_cons = st.number_input("Conservative Margin (%)", min_value=1.0, max_value=95.0, value=SCENARIO_MARGINS["Conservative"], step=1.0)
with sc2:
    m_bal = st.number_input("Balanced Margin (%)", min_value=1.0, max_value=95.0, value=SCENARIO_MARGINS["Balanced"], step=1.0)
with sc3:
    m_prem = st.number_input("Premium Margin (%)", min_value=1.0, max_value=95.0, value=SCENARIO_MARGINS["Premium"], step=1.0)

scenarios_df = compare_pricing_scenarios(
    cost_price=cost_price,
    competitor_avg_price=competitor_avg,
    discount_pct=expected_discount,
    scenario_margins={"Conservative": m_cons, "Balanced": m_bal, "Premium": m_prem},
    tolerance_pct=tolerance_pct,
)

# 3 Scenario Cards
card_cols = st.columns(3)
for idx, (_, srow) in enumerate(scenarios_df.iterrows()):
    with card_cols[idx]:
        st.markdown(
            f"""
            <div class="scenario-card">
                <div class="kpi-label">{srow['Scenario']} ({srow['Target_Margin_Pct']:.0f}% Target Margin)</div>
                <div class="kpi-value">£{srow['Suggested_List_Price']:.2f} <span style="font-size:0.85rem;color:#64748B;">list</span></div>
                <div class="kpi-sub">Net after {expected_discount:.0f}% discount: <strong>£{srow['Net_Price_After_Discount']:.2f}</strong></div>
                <div class="kpi-sub">Profit / unit: <strong class="kpi-positive">£{srow['Profit_Per_Unit']:.2f}</strong> ({srow['Profit_Margin_Pct']:.1f}% margin)</div>
                <div class="kpi-sub">Vs. Competitor Avg: <strong>£{srow['Diff_From_Competitor_GBP']:+.2f}</strong> ({srow['Diff_From_Competitor_Pct']:+.1f}%)</div>
                <div class="kpi-sub">Status: <strong>{srow['Competitiveness_Status']}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# Scenario Visual Comparison Chart
fig_scen = go.Figure(
    data=[
        go.Bar(name="Suggested List Price (£)", x=scenarios_df["Scenario"], y=scenarios_df["Suggested_List_Price"], marker_color="#0F172A"),
        go.Bar(name="Net Price After Discount (£)", x=scenarios_df["Scenario"], y=scenarios_df["Net_Price_After_Discount"], marker_color="#2563EB"),
        go.Bar(name="Profit Per Unit (£)", x=scenarios_df["Scenario"], y=scenarios_df["Profit_Per_Unit"], marker_color="#16A34A"),
    ]
)
if competitor_avg > 0:
    fig_scen.add_hline(
        y=competitor_avg,
        line_dash="dash",
        line_color="#DC2626",
        annotation_text=f"Competitor Avg: £{competitor_avg:.2f}",
    )
fig_scen.update_layout(barmode="group", yaxis_title="Amount (£)")
st.plotly_chart(style_plotly_chart(fig_scen, "Scenario Comparison: List Price, Net Price & Unit Profit (£)", height=370), use_container_width=True)

# Formula Explanation
with st.expander("How was this price calculated?", expanded=True):
    margin_factor = 1.0 - (result.target_margin_pct / 100.0)
    discount_factor = 1.0 - (result.discount_pct / 100.0)
    st.markdown(
        f"""
        This estimator uses transparent **gross-margin pricing formulas** (not machine learning):

        1. **Required Net Selling Price** (what you keep after any discount to achieve a **{result.target_margin_pct:.1f}%** margin):
           `Cost Price / (1 - Target Margin / 100)` = `£{result.cost_price:.2f} / {margin_factor:.4f}` = **£{result.required_net_price:.2f}**

        2. **Suggested List Price** (the sticker price needed so that after a **{result.discount_pct:.1f}%** discount, your net price equals £{result.required_net_price:.2f}):
           `Cost Price / ((1 - Target Margin / 100) × (1 - Discount / 100))` = `£{result.cost_price:.2f} / ({margin_factor:.4f} × {discount_factor:.4f})` = **£{result.suggested_list_price:.2f}**

        3. **Margin vs. Markup**:
           - **Profit Margin** = `(£{result.discounted_selling_price:.2f} - £{result.cost_price:.2f}) / £{result.discounted_selling_price:.2f}` = **{result.achieved_margin_pct:.1f}%** (profit as % of selling price).
           - **Markup** = `(£{result.discounted_selling_price:.2f} - £{result.cost_price:.2f}) / £{result.cost_price:.2f}` = **{result.net_markup_pct:.1f}%** (profit as % of cost).
        """
    )

st.markdown(
    f'<div class="warning-banner"><strong>Important Limitation:</strong> {PRICING_ENGINE_WARNING}</div>',
    unsafe_allow_html=True,
)

st.download_button(
    label="Download Price Estimation Scenarios (CSV)",
    data=scenarios_df.to_csv(index=False).encode("utf-8"),
    file_name="price_estimation_scenarios.csv",
    mime="text/csv",
)
