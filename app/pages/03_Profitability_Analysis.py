"""
Page 3: Product Profitability Analysis
"""

import sys
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
APP_DIR = Path(__file__).resolve().parent.parent
for _p in (str(PROJECT_ROOT), str(APP_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

st.set_page_config(page_title="Profitability Analysis | Retail Pricing Intelligence", page_icon="💹", layout="wide")

from common import (
    apply_custom_css,
    get_master_data,
    render_disclaimer,
    render_global_product_filters,
    render_kpi_card,
    render_page_header,
    render_sidebar_branding,
    style_plotly_chart,
)
from config import DEFAULT_TARGET_MARGIN_PCT, LOW_MARGIN_THRESHOLD_PCT

apply_custom_css()
render_sidebar_branding()

render_page_header(
    "Product Profitability Analysis",
    "Identify high-margin products and opportunities to improve profitability.",
)
render_disclaimer()

master_df = get_master_data()

with st.sidebar:
    target_margin = st.number_input(
        "Target Profit Margin (%)",
        min_value=5.0,
        max_value=80.0,
        value=float(DEFAULT_TARGET_MARGIN_PCT),
        step=1.0,
        key="prof_target_margin",
    )

filtered_df, _ = render_global_product_filters(master_df, key_prefix="prof")

if filtered_df.empty:
    st.warning("No products match the selected filters.")
    st.stop()

# Category margin aggregation
cat_prof = (
    filtered_df.groupby("Product_Category", as_index=False)
    .agg(
        Total_Profit=("Profit", "sum"),
        Avg_Margin=("Profit_Margin", "mean"),
        Avg_Discounted_Margin=("Discounted_Profit_Margin", "mean"),
    )
    .sort_values("Total_Profit", ascending=False)
)

highest_cat = cat_prof.sort_values("Avg_Margin", ascending=False).iloc[0]
lowest_cat = cat_prof.sort_values("Avg_Margin", ascending=True).iloc[0]
below_15_cnt = int((filtered_df["Profit_Margin"] < LOW_MARGIN_THRESHOLD_PCT).sum())

# 5 KPI Cards
k1, k2, k3, k4, k5 = st.columns(5)
render_kpi_card(k1, "Total Estimated Profit", f"£{filtered_df['Profit'].sum():,.2f}", "Simulated cost basis", "positive")
render_kpi_card(k2, "Average Profit Margin", f"{filtered_df['Profit_Margin'].mean():.1f}%", f"Target: {target_margin:.0f}%", "accent")
render_kpi_card(k3, "Highest Margin Category", highest_cat["Product_Category"], f"{highest_cat['Avg_Margin']:.1f}% avg margin", "positive")
render_kpi_card(k4, "Lowest Margin Category", lowest_cat["Product_Category"], f"{lowest_cat['Avg_Margin']:.1f}% avg margin", "warning")
render_kpi_card(
    k5,
    "Products Below 15% Margin",
    f"{below_15_cnt:,}",
    f"{below_15_cnt / len(filtered_df) * 100:.1f}% of selection",
    "negative" if below_15_cnt > 0 else "positive",
)

# Row 1: Profit by Category & Average Margin by Category
c1, c2 = st.columns(2)
with c1:
    fig_pcat = px.bar(
        cat_prof,
        x="Product_Category",
        y="Total_Profit",
        color_discrete_sequence=["#16A34A"],
        labels={"Product_Category": "Category", "Total_Profit": "Estimated Profit (£)"},
    )
    fig_pcat.update_xaxes(tickangle=-25)
    st.plotly_chart(style_plotly_chart(fig_pcat, "1. Estimated Profit by Category (£)"), use_container_width=True)

with c2:
    fig_mcat = px.bar(
        cat_prof.sort_values("Avg_Margin", ascending=False),
        x="Product_Category",
        y="Avg_Margin",
        color="Avg_Margin",
        color_continuous_scale=["#DC2626", "#D97706", "#16A34A"],
        labels={"Product_Category": "Category", "Avg_Margin": "Avg Margin (%)"},
    )
    fig_mcat.update_coloraxes(showscale=False)
    fig_mcat.add_hline(y=target_margin, line_dash="dash", line_color="#0F172A", annotation_text=f"Target {target_margin:.0f}%")
    fig_mcat.update_xaxes(tickangle=-25)
    st.plotly_chart(style_plotly_chart(fig_mcat, "2. Average Profit Margin by Category (%)"), use_container_width=True)

# Row 2: Selling Price vs Cost Price & Discount Impact on Profitability
c3, c4 = st.columns(2)
with c3:
    plot_df = filtered_df[filtered_df["Average_Selling_Price"] <= filtered_df["Average_Selling_Price"].quantile(0.98)]
    fig_sc = px.scatter(
        plot_df,
        x="Cost_Price",
        y="Average_Selling_Price",
        color="Profit_Margin",
        color_continuous_scale=["#DC2626", "#D97706", "#16A34A"],
        hover_data=["Product_Name", "Markup"],
        labels={"Cost_Price": "Simulated Cost Price (£)", "Average_Selling_Price": "Selling Price (£)", "Profit_Margin": "Margin (%)"},
    )
    max_v = max(plot_df["Cost_Price"].max(), plot_df["Average_Selling_Price"].max())
    fig_sc.add_shape(type="line", x0=0, y0=0, x1=max_v, y1=max_v, line=dict(color="#64748B", dash="dash", width=1))
    st.plotly_chart(style_plotly_chart(fig_sc, "3. Selling Price vs Simulated Cost Price (98th Pctile)"), use_container_width=True)

with c4:
    fig_disc = go.Figure(
        data=[
            go.Bar(name="Current Avg Margin (%)", x=cat_prof["Product_Category"], y=cat_prof["Avg_Margin"], marker_color="#2563EB"),
            go.Bar(name="Post-Discount Avg Margin (%)", x=cat_prof["Product_Category"], y=cat_prof["Avg_Discounted_Margin"], marker_color="#D97706"),
        ]
    )
    fig_disc.update_layout(barmode="group", xaxis_tickangle=-25, yaxis_title="Profit Margin (%)")
    st.plotly_chart(style_plotly_chart(fig_disc, "6. Discount Impact on Category Profitability (%)"), use_container_width=True)

# Row 3: Top 10 Most Profitable & Bottom 10 by Margin
c5, c6 = st.columns(2)
with c5:
    top10 = filtered_df.nlargest(10, "Profit").sort_values("Profit", ascending=True)
    fig_top = px.bar(
        top10, x="Profit", y="Product_Name", orientation="h",
        color_discrete_sequence=["#16A34A"],
        labels={"Profit": "Estimated Profit (£)", "Product_Name": "Product"},
    )
    st.plotly_chart(style_plotly_chart(fig_top, "4. Top 10 Most Profitable Products (£)"), use_container_width=True)

with c6:
    bot10 = filtered_df.nsmallest(10, "Profit_Margin").sort_values("Profit_Margin", ascending=False)
    fig_bot = px.bar(
        bot10, x="Profit_Margin", y="Product_Name", orientation="h",
        color_discrete_sequence=["#DC2626"],
        labels={"Profit_Margin": "Profit Margin (%)", "Product_Name": "Product"},
    )
    st.plotly_chart(style_plotly_chart(fig_bot, "5. Bottom 10 Products by Profit Margin (%)"), use_container_width=True)

# Profitability Table with Conditional Formatting
st.markdown("### Product Profitability Table")
st.caption(
    f"Conditional formatting: Green = Healthy (≥ {target_margin:.0f}%), "
    f"Yellow = Moderate (15% – {target_margin:.0f}%), Red = Low / Negative (< 15%)."
)

prof_cols = [
    "Product_Name",
    "Product_Category",
    "Cost_Price",
    "Average_Selling_Price",
    "Profit_Per_Unit",
    "Profit_Margin",
    "Markup",
    "Discount_Percentage",
    "Discounted_Profit_Margin",
]
prof_table = filtered_df[prof_cols].rename(
    columns={
        "Product_Name": "Product Name",
        "Product_Category": "Category",
        "Cost_Price": "Cost Price (£, Sim.)",
        "Average_Selling_Price": "Selling Price (£)",
        "Profit_Per_Unit": "Profit / Unit (£)",
        "Profit_Margin": "Profit Margin (%)",
        "Markup": "Markup (%)",
        "Discount_Percentage": "Discount (%, Sim.)",
        "Discounted_Profit_Margin": "Discounted Margin (%)",
    }
).sort_values("Profit Margin (%)", ascending=True)


def _margin_color(val: float) -> str:
    if val >= target_margin:
        return "background-color: #DCFCE7; color: #166534; font-weight: 600;"
    if val >= LOW_MARGIN_THRESHOLD_PCT:
        return "background-color: #FEF3C7; color: #92400E; font-weight: 600;"
    return "background-color: #FEE2E2; color: #991B1B; font-weight: 600;"


styled_prof = prof_table.style.format(
    {
        "Cost Price (£, Sim.)": "£{:.2f}",
        "Selling Price (£)": "£{:.2f}",
        "Profit / Unit (£)": "£{:.2f}",
        "Profit Margin (%)": "{:.1f}%",
        "Markup (%)": "{:.1f}%",
        "Discount (%, Sim.)": "{:.0f}%",
        "Discounted Margin (%)": "{:.1f}%",
    }
).map(_margin_color, subset=["Profit Margin (%)", "Discounted Margin (%)"])

st.dataframe(styled_prof, use_container_width=True, height=430)

st.download_button(
    label="Download Profitability Analysis (CSV)",
    data=prof_table.to_csv(index=False).encode("utf-8"),
    file_name="profitability_analysis.csv",
    mime="text/csv",
)
