"""
Data-driven Business Insights & Recommendations generator.
Every insight is derived dynamically from the processed product-level master dataset.
"""

from typing import List, Dict
import pandas as pd

from config import LOW_MARGIN_THRESHOLD_PCT


def generate_business_insights(
    master_df: pd.DataFrame,
    low_margin_threshold: float = LOW_MARGIN_THRESHOLD_PCT,
    overpriced_threshold_pct: float = 10.0,
    underpriced_threshold_pct: float = -10.0,
) -> pd.DataFrame:
    """
    Analyze the product master DataFrame and generate actionable, metric-backed
    business insights and recommendations.
    """
    if master_df is None or master_df.empty:
        return pd.DataFrame(
            columns=[
                "Insight_ID",
                "Focus_Area",
                "Priority",
                "Insight_Title",
                "Supporting_Metric",
                "Business_Implication",
                "Suggested_Action",
            ]
        )

    df = master_df.copy()
    insights: List[Dict[str, str]] = []

    def add_insight(
        focus: str,
        priority: str,
        title: str,
        metric: str,
        implication: str,
        action: str,
    ) -> None:
        insights.append(
            {
                "Insight_ID": f"INS-{len(insights) + 1:02d}",
                "Focus_Area": focus,
                "Priority": priority,
                "Insight_Title": title,
                "Supporting_Metric": metric,
                "Business_Implication": implication,
                "Suggested_Action": action,
            }
        )

    # 1. Top profit-contributing category
    cat_summary = (
        df.groupby("Product_Category", as_index=False)
        .agg(
            Product_Count=("Product_ID", "count"),
            Total_Revenue=("Revenue", "sum"),
            Total_Profit=("Profit", "sum"),
            Avg_Margin=("Profit_Margin", "mean"),
        )
        .sort_values("Total_Profit", ascending=False)
    )
    if not cat_summary.empty:
        top_cat = cat_summary.iloc[0]
        total_profit = df["Profit"].sum()
        share_pct = (top_cat["Total_Profit"] / total_profit * 100.0) if total_profit > 0 else 0.0
        add_insight(
            "Category Profitability",
            "Medium",
            f"{top_cat['Product_Category']} leads portfolio profit contribution",
            f"£{top_cat['Total_Profit']:,.2f} profit ({share_pct:.1f}% of total), avg margin {top_cat['Avg_Margin']:.1f}% across {int(top_cat['Product_Count'])} products",
            "Portfolio profitability is heavily anchored in this category; stockouts or unplanned discounting here directly impact overall gross profit.",
            "Protect core SKU availability, monitor competitor price moves closely, and avoid blanket promotional discounts in this category.",
        )

    # 2. Category with lowest average margin
    cat_by_margin = cat_summary.sort_values("Avg_Margin", ascending=True)
    if not cat_by_margin.empty:
        low_cat = cat_by_margin.iloc[0]
        add_insight(
            "Category Margin Risk",
            "High",
            f"{low_cat['Product_Category']} has the lowest average profit margin",
            f"Avg margin {low_cat['Avg_Margin']:.1f}% (£{low_cat['Total_Profit']:,.2f} profit on £{low_cat['Total_Revenue']:,.2f} revenue)",
            "Thin category margins leave little buffer for shipping cost inflation, returns, or promotional markdowns.",
            "Audit supplier purchase costs for top-volume SKUs in this category and test selective 3–5% price increases where competitor benchmarks allow.",
        )

    # 3. Products below low-margin threshold
    low_margin_df = df[df["Profit_Margin"] < low_margin_threshold]
    if not low_margin_df.empty:
        pct_low = (len(low_margin_df) / len(df)) * 100.0
        top_low_cat = low_margin_df["Product_Category"].value_counts().index[0]
        top_low_cat_count = int(low_margin_df["Product_Category"].value_counts().iloc[0])
        add_insight(
            "Low Margin SKUs",
            "High",
            f"{len(low_margin_df)} products ({pct_low:.1f}%) fall below the {low_margin_threshold:.0f}% margin threshold",
            f"Most concentrated in {top_low_cat} ({top_low_cat_count} SKUs); combined revenue £{low_margin_df['Revenue'].sum():,.2f}",
            "High-turnover low-margin SKUs consume fulfilment and working capital while contributing disproportionately little profit.",
            f"Review supplier costs and minimum order quantities for the {top_low_cat_count} low-margin SKUs in {top_low_cat}, or bundle them with higher-margin items.",
        )

    # 4. High revenue but low margin products (top quartile revenue, below threshold margin)
    rev_75 = df["Revenue"].quantile(0.75)
    high_rev_low_margin = df[(df["Revenue"] >= rev_75) & (df["Profit_Margin"] < low_margin_threshold)].sort_values(
        "Revenue", ascending=False
    )
    if not high_rev_low_margin.empty:
        sample_sku = high_rev_low_margin.iloc[0]
        add_insight(
            "High-Revenue / Low-Margin Alert",
            "High",
            f"{len(high_rev_low_margin)} top-revenue products generate strong sales at sub-{low_margin_threshold:.0f}% margins",
            f"Lead example: {sample_sku['Product_Name']} (£{sample_sku['Revenue']:,.2f} revenue at {sample_sku['Profit_Margin']:.1f}% margin)",
            "Even a modest margin improvement on high-revenue SKUs yields substantial incremental GBP profit.",
            "Prioritize vendor renegotiation or tiered pricing on these high-volume SKUs before applying any further discounts.",
        )

    # 5. Products priced significantly above competitor average
    overpriced_df = df[df["Price_Diff_Pct_vs_Competitor"] > overpriced_threshold_pct].sort_values(
        "Price_Diff_Pct_vs_Competitor", ascending=False
    )
    if not overpriced_df.empty:
        top_over = overpriced_df.iloc[0]
        add_insight(
            "Competitor Price Positioning",
            "Medium",
            f"{len(overpriced_df)} products are priced more than {overpriced_threshold_pct:.0f}% above simulated competitor averages",
            f"Highest gap: {top_over['Product_Name']} at £{top_over['Average_Selling_Price']:.2f} vs competitor avg £{top_over['Competitor_Avg_Price']:.2f} ({top_over['Price_Diff_Pct_vs_Competitor']:+.1f}%)",
            "Significant premiums above market benchmarks can slow conversion or erode repeat purchase volume on price-sensitive items.",
            "Review price elasticity and unit velocity on these SKUs; consider targeted price alignment where margins exceed 30%.",
        )

    # 6. Products priced significantly below competitor average
    underpriced_df = df[df["Price_Diff_Pct_vs_Competitor"] < underpriced_threshold_pct].sort_values(
        "Price_Diff_Pct_vs_Competitor", ascending=True
    )
    if not underpriced_df.empty:
        top_under = underpriced_df.iloc[0]
        add_insight(
            "Margin Expansion Opportunity",
            "Medium",
            f"{len(underpriced_df)} products are priced more than {abs(underpriced_threshold_pct):.0f}% below simulated competitor averages",
            f"Example: {top_under['Product_Name']} at £{top_under['Average_Selling_Price']:.2f} vs competitor avg £{top_under['Competitor_Avg_Price']:.2f} ({top_under['Price_Diff_Pct_vs_Competitor']:+.1f}%)",
            "Underpricing relative to market benchmarks leaves potential gross margin on the table.",
            "Test incremental price increases (e.g., 5–8%) on underpriced SKUs that have strong sales velocity.",
        )

    # 7. Discount erosion impact
    discounted_df = df[df["Discount_Percentage"] > 0].copy()
    if not discounted_df.empty:
        discounted_df["Margin_Erosion_Pts"] = discounted_df["Profit_Margin"] - discounted_df["Discounted_Profit_Margin"]
        avg_erosion = discounted_df["Margin_Erosion_Pts"].mean()
        negative_after_disc = discounted_df[discounted_df["Discounted_Profit_Margin"] <= 0]
        add_insight(
            "Discount Impact Analysis",
            "High" if len(negative_after_disc) > 0 else "Medium",
            f"Simulated discounts erode margins by an average of {avg_erosion:.1f} percentage points across {len(discounted_df)} discounted SKUs",
            f"{len(negative_after_disc)} SKUs turn zero or negative margin after their simulated discount",
            "Promotional discounts cut directly into unit profit; low-margin SKUs can quickly become loss-making under 15–20% discounts.",
            "Enforce a minimum post-discount margin guardrail (e.g., >=15%) in the Price Estimator before approving promotional markdowns.",
        )

    # 8. Top revenue & profit star product
    top_rev_prod = df.sort_values("Revenue", ascending=False).iloc[0]
    top_prof_prod = df.sort_values("Profit", ascending=False).iloc[0]
    add_insight(
        "Portfolio Star Performers",
        "Low",
        f"Top revenue SKU: {top_rev_prod['Product_Name']} | Top profit SKU: {top_prof_prod['Product_Name']}",
        f"Top revenue: £{top_rev_prod['Revenue']:,.2f} ({top_rev_prod['Profit_Margin']:.1f}% margin); Top profit: £{top_prof_prod['Profit']:,.2f}",
        "A small set of hero products drives outsized top-line and bottom-line performance.",
        "Use hero SKUs as anchor items in category merchandising and monitor their stock levels and competitor parity weekly.",
    )

    return pd.DataFrame(insights)
