"""
Page 2: Competitor Price Intelligence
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

st.set_page_config(page_title="Competitor Analysis | Retail Pricing Intelligence", page_icon="🏷️", layout="wide")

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

apply_custom_css()
render_sidebar_branding()

render_page_header(
    "Competitor Price Intelligence",
    "Compare product pricing against simulated competitor benchmarks.",
)
render_disclaimer()

master_df = get_master_data()
filtered_df, _ = render_global_product_filters(master_df, key_prefix="comp")

with st.sidebar:
    status_options = ["All", "Above Competitor Average", "Competitive", "Below Competitor Average"]
    status_filter = st.selectbox("Competitiveness Status", options=status_options, index=0, key="comp_status_filter")

if status_filter != "All":
    filtered_df = filtered_df[filtered_df["Competitiveness_Status"] == status_filter]

if filtered_df.empty:
    st.warning("No products match the selected filters.")
    st.stop()

# KPI Cards
avg_retail = filtered_df["Average_Selling_Price"].mean()
avg_comp = filtered_df["Competitor_Avg_Price"].mean()
above_cnt = int((filtered_df["Competitiveness_Status"] == "Above Competitor Average").sum())
below_cnt = int((filtered_df["Competitiveness_Status"] == "Below Competitor Average").sum())
avg_diff = filtered_df["Price_Diff_vs_Competitor"].mean()

k1, k2, k3, k4, k5 = st.columns(5)
render_kpi_card(k1, "Average Retail Price", f"£{avg_retail:.2f}", "Portfolio mean ASP", "neutral")
render_kpi_card(k2, "Avg Competitor Price", f"£{avg_comp:.2f}", "Simulated 3-competitor avg", "accent")
render_kpi_card(k3, "Above Competitor Avg", f"{above_cnt:,}", f"{above_cnt / len(filtered_df) * 100:.1f}% of SKUs", "negative")
render_kpi_card(k4, "Below Competitor Avg", f"{below_cnt:,}", f"{below_cnt / len(filtered_df) * 100:.1f}% of SKUs", "positive")
render_kpi_card(
    k5,
    "Avg Price Difference",
    f"£{avg_diff:+.2f}",
    "Our Price minus Comp Avg",
    "negative" if avg_diff > 0 else "positive",
)

# Trim extreme 98th percentile outliers for scatter readability
plot_df = filtered_df[filtered_df["Average_Selling_Price"] <= filtered_df["Average_Selling_Price"].quantile(0.98)]

# Charts 1, 2, 3: Our Price vs Competitor A, B, C
c1, c2, c3 = st.columns(3)
for col_container, comp_col, title in [
    (c1, "Competitor_A_Price", "1. Our Price vs Competitor A (Sim.)"),
    (c2, "Competitor_B_Price", "2. Our Price vs Competitor B (Sim.)"),
    (c3, "Competitor_C_Price", "3. Our Price vs Competitor C (Sim.)"),
]:
    with col_container:
        fig = px.scatter(
            plot_df,
            x=comp_col,
            y="Average_Selling_Price",
            color="Competitiveness_Status",
            hover_data=["Product_Name"],
            color_discrete_map={
                "Below Competitor Average": "#16A34A",
                "Competitive": "#2563EB",
                "Above Competitor Average": "#DC2626",
            },
            labels={comp_col: f"{comp_col.replace('_', ' ')} (£)", "Average_Selling_Price": "Our Price (£)"},
        )
        max_v = max(plot_df[comp_col].max(), plot_df["Average_Selling_Price"].max())
        fig.add_shape(type="line", x0=0, y0=0, x1=max_v, y1=max_v, line=dict(color="#64748B", dash="dash", width=1))
        fig.update_layout(showlegend=False)
        st.plotly_chart(style_plotly_chart(fig, title, height=340), use_container_width=True)

# Charts 4 & 5: Competitor Price Distribution & Category-wise Price Comparison
c4, c5 = st.columns(2)
with c4:
    dist_df = plot_df[["Average_Selling_Price", "Competitor_A_Price", "Competitor_B_Price", "Competitor_C_Price"]].melt(
        var_name="Benchmark", value_name="Price_GBP"
    )
    dist_df["Benchmark"] = dist_df["Benchmark"].replace(
        {
            "Average_Selling_Price": "Our Price",
            "Competitor_A_Price": "Competitor A (Sim.)",
            "Competitor_B_Price": "Competitor B (Sim.)",
            "Competitor_C_Price": "Competitor C (Sim.)",
        }
    )
    fig_dist = px.box(
        dist_df,
        x="Benchmark",
        y="Price_GBP",
        color="Benchmark",
        color_discrete_sequence=["#0F172A", "#2563EB", "#0284C7", "#64748B"],
        labels={"Price_GBP": "Unit Price (£)", "Benchmark": ""},
    )
    fig_dist.update_layout(showlegend=False)
    st.plotly_chart(style_plotly_chart(fig_dist, "4. Competitor Price Distribution (98th Pctile)"), use_container_width=True)

with c5:
    cat_comp = (
        filtered_df.groupby("Product_Category", as_index=False)
        .agg(
            Our_Price=("Average_Selling_Price", "mean"),
            Competitor_Avg=("Competitor_Avg_Price", "mean"),
        )
        .sort_values("Our_Price", ascending=False)
    )
    fig_cat = go.Figure(
        data=[
            go.Bar(name="Our Avg Price (£)", x=cat_comp["Product_Category"], y=cat_comp["Our_Price"], marker_color="#0F172A"),
            go.Bar(name="Competitor Avg (£, Sim.)", x=cat_comp["Product_Category"], y=cat_comp["Competitor_Avg"], marker_color="#3B82F6"),
        ]
    )
    fig_cat.update_layout(barmode="group", xaxis_tickangle=-25, yaxis_title="Average Price (£)")
    st.plotly_chart(style_plotly_chart(fig_cat, "5. Category-Wise Price Comparison (£)"), use_container_width=True)

# Detailed Competitor Comparison Table
st.markdown("### Detailed Competitor Comparison Table")
comp_cols = [
    "Product_Name",
    "Product_Category",
    "Average_Selling_Price",
    "Competitor_A_Price",
    "Competitor_B_Price",
    "Competitor_C_Price",
    "Competitor_Avg_Price",
    "Price_Diff_vs_Competitor",
    "Competitiveness_Status",
]
comp_table = filtered_df[comp_cols].rename(
    columns={
        "Product_Name": "Product Name",
        "Product_Category": "Category",
        "Average_Selling_Price": "Our Selling Price (£)",
        "Competitor_A_Price": "Competitor A (£, Sim.)",
        "Competitor_B_Price": "Competitor B (£, Sim.)",
        "Competitor_C_Price": "Competitor C (£, Sim.)",
        "Competitor_Avg_Price": "Competitor Avg (£, Sim.)",
        "Price_Diff_vs_Competitor": "Price Diff (£)",
        "Competitiveness_Status": "Competitiveness Status",
    }
).sort_values("Price Diff (£)", ascending=False)


def _highlight_status(val: str) -> str:
    if val == "Above Competitor Average":
        return "background-color: #FEE2E2; color: #991B1B; font-weight: 600;"
    if val == "Below Competitor Average":
        return "background-color: #DCFCE7; color: #166534; font-weight: 600;"
    return "background-color: #EFF6FF; color: #1E40AF; font-weight: 600;"


styled_comp = comp_table.style.format(
    {
        "Our Selling Price (£)": "£{:.2f}",
        "Competitor A (£, Sim.)": "£{:.2f}",
        "Competitor B (£, Sim.)": "£{:.2f}",
        "Competitor C (£, Sim.)": "£{:.2f}",
        "Competitor Avg (£, Sim.)": "£{:.2f}",
        "Price Diff (£)": "£{:+.2f}",
    }
).map(_highlight_status, subset=["Competitiveness Status"])

st.dataframe(styled_comp, use_container_width=True, height=430)

st.download_button(
    label="Download Competitor Comparison Report (CSV)",
    data=comp_table.to_csv(index=False).encode("utf-8"),
    file_name="competitor_comparison_report.csv",
    mime="text/csv",
)
