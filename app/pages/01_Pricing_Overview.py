"""
Page 1: Retail Pricing Overview Dashboard
"""

import sys
from pathlib import Path
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
APP_DIR = Path(__file__).resolve().parent.parent
for _p in (str(PROJECT_ROOT), str(APP_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

st.set_page_config(page_title="Pricing Overview | Retail Pricing Intelligence", page_icon="📊", layout="wide")

from common import (
    apply_custom_css,
    get_cleaned_transactions,
    get_master_data,
    render_disclaimer,
    render_global_product_filters,
    render_kpi_card,
    render_page_header,
    render_sidebar_branding,
    style_plotly_chart,
)
from config import DEFAULT_TARGET_MARGIN_PCT

apply_custom_css()
render_sidebar_branding()

render_page_header(
    "Retail Pricing Overview",
    "Understand product pricing, revenue and profitability across your retail portfolio.",
)
render_disclaimer()

master_df = get_master_data()
cleaned_df = get_cleaned_transactions()

with st.sidebar:
    target_margin = st.number_input(
        "Target Margin Benchmark (%)",
        min_value=5.0,
        max_value=80.0,
        value=float(DEFAULT_TARGET_MARGIN_PCT),
        step=1.0,
        key="overview_target_margin",
    )

filtered_df, selected_country = render_global_product_filters(
    master_df,
    key_prefix="overview",
    include_country_filter=True,
    cleaned_df=cleaned_df,
)

if filtered_df.empty:
    st.warning("No products match the current filter selection. Adjust your filters in the sidebar.")
    st.stop()

if selected_country and selected_country != "All Countries":
    st.caption(f"Filtered to products sold in **{selected_country}** ({len(filtered_df):,} SKUs).")

# 6 KPI Cards
below_target = int((filtered_df["Profit_Margin"] < target_margin).sum())
below_target_pct = (below_target / len(filtered_df)) * 100.0

k1, k2, k3, k4, k5, k6 = st.columns(6)
render_kpi_card(k1, "Total Products", f"{len(filtered_df):,}", "Filtered SKUs", "accent")
render_kpi_card(k2, "Total Revenue", f"£{filtered_df['Revenue'].sum():,.0f}", "Historical GBP", "positive")
render_kpi_card(k3, "Total Est. Profit", f"£{filtered_df['Profit'].sum():,.0f}", "Simulated cost basis", "positive")
render_kpi_card(k4, "Avg Selling Price", f"£{filtered_df['Average_Selling_Price'].mean():.2f}", "Mean SKU ASP", "neutral")
render_kpi_card(k5, "Avg Profit Margin", f"{filtered_df['Profit_Margin'].mean():.1f}%", f"Target: {target_margin:.0f}%", "accent")
render_kpi_card(
    k6,
    f"Below {target_margin:.0f}% Margin",
    f"{below_target:,}",
    f"{below_target_pct:.1f}% of selection",
    "warning" if below_target > 0 else "positive",
)

# Category aggregation
cat_agg = (
    filtered_df.groupby("Product_Category", as_index=False)
    .agg(
        Products=("Product_ID", "count"),
        Revenue=("Revenue", "sum"),
        Profit=("Profit", "sum"),
        Avg_Margin=("Profit_Margin", "mean"),
    )
    .sort_values("Revenue", ascending=False)
)

# Row 1: Revenue by Category & Profit Margin by Category
col1, col2 = st.columns(2)
with col1:
    fig_rev = px.bar(
        cat_agg,
        x="Product_Category",
        y="Revenue",
        color_discrete_sequence=["#2563EB"],
        labels={"Product_Category": "Category", "Revenue": "Revenue (£)"},
    )
    fig_rev.update_xaxes(tickangle=-25)
    st.plotly_chart(style_plotly_chart(fig_rev, "1. Revenue by Product Category (£)"), use_container_width=True)

with col2:
    cat_margin = cat_agg.sort_values("Avg_Margin", ascending=False)
    fig_margin = px.bar(
        cat_margin,
        x="Product_Category",
        y="Avg_Margin",
        color="Avg_Margin",
        color_continuous_scale=["#DC2626", "#D97706", "#16A34A"],
        labels={"Product_Category": "Category", "Avg_Margin": "Avg Profit Margin (%)"},
    )
    fig_margin.update_coloraxes(showscale=False)
    fig_margin.update_xaxes(tickangle=-25)
    st.plotly_chart(style_plotly_chart(fig_margin, "2. Average Profit Margin by Category (%)"), use_container_width=True)

# Row 2: Top 10 Products by Revenue & Top 10 Products by Profit
col3, col4 = st.columns(2)
with col3:
    top10_rev = filtered_df.nlargest(10, "Revenue").sort_values("Revenue", ascending=True)
    fig_t10_rev = px.bar(
        top10_rev,
        x="Revenue",
        y="Product_Name",
        orientation="h",
        color_discrete_sequence=["#1D4ED8"],
        labels={"Revenue": "Revenue (£)", "Product_Name": "Product"},
    )
    st.plotly_chart(style_plotly_chart(fig_t10_rev, "3. Top 10 Products by Revenue (£)"), use_container_width=True)

with col4:
    top10_prof = filtered_df.nlargest(10, "Profit").sort_values("Profit", ascending=True)
    fig_t10_prof = px.bar(
        top10_prof,
        x="Profit",
        y="Product_Name",
        orientation="h",
        color_discrete_sequence=["#16A34A"],
        labels={"Profit": "Estimated Profit (£)", "Product_Name": "Product"},
    )
    st.plotly_chart(style_plotly_chart(fig_t10_prof, "4. Top 10 Products by Estimated Profit (£)"), use_container_width=True)

# Row 3: Selling Price vs Competitor Average & Product Distribution Donut
col5, col6 = st.columns(2)
with col5:
    scatter_df = filtered_df[filtered_df["Average_Selling_Price"] <= filtered_df["Average_Selling_Price"].quantile(0.98)]
    fig_scatter = px.scatter(
        scatter_df,
        x="Competitor_Avg_Price",
        y="Average_Selling_Price",
        color="Competitiveness_Status",
        hover_data=["Product_Name", "Product_Category", "Profit_Margin"],
        color_discrete_map={
            "Below Competitor Average": "#16A34A",
            "Competitive": "#2563EB",
            "Above Competitor Average": "#DC2626",
        },
        labels={
            "Competitor_Avg_Price": "Simulated Competitor Avg Price (£)",
            "Average_Selling_Price": "Our Selling Price (£)",
            "Competitiveness_Status": "Position",
        },
    )
    max_val = max(scatter_df["Competitor_Avg_Price"].max(), scatter_df["Average_Selling_Price"].max())
    fig_scatter.add_shape(
        type="line", x0=0, y0=0, x1=max_val, y1=max_val,
        line=dict(color="#64748B", dash="dash", width=1.5),
    )
    st.plotly_chart(
        style_plotly_chart(fig_scatter, "5. Selling Price vs Simulated Competitor Avg (98th Pctile)"),
        use_container_width=True,
    )

with col6:
    fig_donut = px.pie(
        cat_agg,
        names="Product_Category",
        values="Products",
        hole=0.48,
        color_discrete_sequence=px.colors.qualitative.Safe,
    )
    fig_donut.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(style_plotly_chart(fig_donut, "6. Product Distribution by Category"), use_container_width=True)

# Product Performance Table
st.markdown("### Product Performance Table")
table_cols = [
    "Product_Name",
    "Product_Category",
    "Average_Selling_Price",
    "Cost_Price",
    "Competitor_Avg_Price",
    "Revenue",
    "Profit",
    "Profit_Margin",
]
display_df = filtered_df[table_cols].rename(
    columns={
        "Product_Name": "Product Name",
        "Product_Category": "Category",
        "Average_Selling_Price": "Selling Price (£)",
        "Cost_Price": "Cost Price (£, Sim.)",
        "Competitor_Avg_Price": "Competitor Avg (£, Sim.)",
        "Revenue": "Revenue (£)",
        "Profit": "Profit (£, Sim.)",
        "Profit_Margin": "Profit Margin (%)",
    }
).sort_values("Revenue (£)", ascending=False)

st.dataframe(
    display_df.style.format(
        {
            "Selling Price (£)": "£{:.2f}",
            "Cost Price (£, Sim.)": "£{:.2f}",
            "Competitor Avg (£, Sim.)": "£{:.2f}",
            "Revenue (£)": "£{:,.2f}",
            "Profit (£, Sim.)": "£{:,.2f}",
            "Profit Margin (%)": "{:.1f}%",
        }
    ),
    use_container_width=True,
    height=420,
)

st.download_button(
    label="Download Filtered Product Overview (CSV)",
    data=display_df.to_csv(index=False).encode("utf-8"),
    file_name="pricing_overview_filtered.csv",
    mime="text/csv",
)
