"""
Rule-based Retail Pricing Engine (no machine learning).
Calculates suggested list price, net selling price after discount, profit per unit,
margin, markup, and competitor positioning with strict input validation.
"""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional
import pandas as pd

from config import COMPETITOR_TOLERANCE_PCT, SCENARIO_MARGINS


@dataclass
class PricingResult:
    """Structured output from the rule-based pricing engine."""
    product_name: str
    cost_price: float
    competitor_avg_price: float
    target_margin_pct: float
    discount_pct: float
    required_net_price: float
    suggested_list_price: float
    discounted_selling_price: float
    profit_per_unit: float
    achieved_margin_pct: float
    net_markup_pct: float
    list_markup_pct: float
    price_difference: float
    pct_difference: float
    net_price_difference: float
    net_pct_difference: float
    competitiveness_status: str
    net_competitiveness_status: str
    tradeoff_explanation: str

    def to_dict(self) -> Dict:
        return asdict(self)


def validate_pricing_inputs(
    cost_price: float,
    competitor_avg_price: float,
    target_margin_pct: float,
    discount_pct: float,
) -> None:
    """Validate financial inputs and reject invalid margins, discounts, or negative costs."""
    if cost_price is None or cost_price <= 0:
        raise ValueError("Cost price must be greater than £0.00.")
    if competitor_avg_price is None or competitor_avg_price < 0:
        raise ValueError("Competitor average price cannot be negative.")
    if target_margin_pct is None or target_margin_pct < 0 or target_margin_pct >= 100:
        raise ValueError("Target profit margin must be between 0% and less than 100%.")
    if discount_pct is None or discount_pct < 0 or discount_pct >= 100:
        raise ValueError("Expected discount must be between 0% and less than 100%.")


def classify_price_position(
    price: float,
    competitor_avg_price: float,
    tolerance_pct: float = COMPETITOR_TOLERANCE_PCT,
) -> str:
    """Classify price against competitor average within ±tolerance_pct."""
    if competitor_avg_price <= 0:
        return "No Competitor Benchmark"
    pct_diff = ((price - competitor_avg_price) / competitor_avg_price) * 100.0
    if pct_diff < -tolerance_pct:
        return "Below Competitor Average"
    if pct_diff > tolerance_pct:
        return "Above Competitor Average"
    return "Competitive"


def estimate_price(
    cost_price: float,
    competitor_avg_price: float,
    target_margin_pct: float,
    discount_pct: float = 0.0,
    product_name: str = "",
    tolerance_pct: float = COMPETITOR_TOLERANCE_PCT,
) -> PricingResult:
    """
    Calculate suggested list price and financial metrics using rule-based formulas:
      Required Net Selling Price = Cost Price / (1 - Target Margin / 100)
      Required List Price = Cost Price / ((1 - Target Margin / 100) * (1 - Discount / 100))
    """
    validate_pricing_inputs(cost_price, competitor_avg_price, target_margin_pct, discount_pct)

    margin_factor = 1.0 - (target_margin_pct / 100.0)
    discount_factor = 1.0 - (discount_pct / 100.0)

    raw_net_price = cost_price / margin_factor
    raw_list_price = cost_price / (margin_factor * discount_factor)

    suggested_list_price = round(raw_list_price, 2)
    required_net_price = round(raw_net_price, 2)
    discounted_selling_price = round(raw_list_price * discount_factor, 2)
    profit_per_unit = round(raw_net_price - cost_price, 2)
    achieved_margin_pct = round(((raw_net_price - cost_price) / raw_net_price) * 100.0, 2)
    net_markup_pct = round(((raw_net_price - cost_price) / cost_price) * 100.0, 2)
    list_markup_pct = round(((raw_list_price - cost_price) / cost_price) * 100.0, 2)

    if competitor_avg_price > 0:
        price_diff = round(suggested_list_price - competitor_avg_price, 2)
        pct_diff = round(((suggested_list_price - competitor_avg_price) / competitor_avg_price) * 100.0, 2)
        net_diff = round(discounted_selling_price - competitor_avg_price, 2)
        net_pct_diff = round(((discounted_selling_price - competitor_avg_price) / competitor_avg_price) * 100.0, 2)
    else:
        price_diff = 0.0
        pct_diff = 0.0
        net_diff = 0.0
        net_pct_diff = 0.0

    status = classify_price_position(suggested_list_price, competitor_avg_price, tolerance_pct)
    net_status = classify_price_position(discounted_selling_price, competitor_avg_price, tolerance_pct)

    if competitor_avg_price <= 0:
        explanation = (
            "No competitor benchmark was provided. Pricing is anchored purely on achieving a "
            f"{target_margin_pct:.1f}% gross margin after a {discount_pct:.1f}% discount."
        )
    elif status == "Above Competitor Average":
        explanation = (
            f"To preserve a {target_margin_pct:.1f}% margin after a {discount_pct:.1f}% discount, "
            f"the suggested list price (£{suggested_list_price:.2f}) is {pct_diff:+.1f}% above the "
            f"competitor average (£{competitor_avg_price:.2f}). Lowering the price to match competitors "
            f"without reducing supplier cost (£{cost_price:.2f}) would compress your gross margin below "
            f"{target_margin_pct:.1f}%. Consider whether brand positioning justifies a premium, or "
            "review supplier costs / discount depth."
        )
    elif status == "Below Competitor Average":
        explanation = (
            f"Your suggested list price (£{suggested_list_price:.2f}) is {abs(pct_diff):.1f}% below "
            f"the competitor average (£{competitor_avg_price:.2f}) while still delivering a "
            f"{target_margin_pct:.1f}% net margin. This indicates cost efficiency and potential room "
            "for margin expansion if demand supports a higher price."
        )
    else:
        explanation = (
            f"Your suggested list price (£{suggested_list_price:.2f}) is within ±{tolerance_pct:.0f}% "
            f"of the competitor average (£{competitor_avg_price:.2f}), balancing market competitiveness "
            f"with your {target_margin_pct:.1f}% target margin."
        )

    return PricingResult(
        product_name=product_name.strip() if product_name else "Custom Product",
        cost_price=round(float(cost_price), 2),
        competitor_avg_price=round(float(competitor_avg_price), 2),
        target_margin_pct=round(float(target_margin_pct), 2),
        discount_pct=round(float(discount_pct), 2),
        required_net_price=required_net_price,
        suggested_list_price=suggested_list_price,
        discounted_selling_price=discounted_selling_price,
        profit_per_unit=profit_per_unit,
        achieved_margin_pct=achieved_margin_pct,
        net_markup_pct=net_markup_pct,
        list_markup_pct=list_markup_pct,
        price_difference=price_diff,
        pct_difference=pct_diff,
        net_price_difference=net_diff,
        net_pct_difference=net_pct_diff,
        competitiveness_status=status,
        net_competitiveness_status=net_status,
        tradeoff_explanation=explanation,
    )


def compare_pricing_scenarios(
    cost_price: float,
    competitor_avg_price: float,
    discount_pct: float = 0.0,
    scenario_margins: Optional[Dict[str, float]] = None,
    tolerance_pct: float = COMPETITOR_TOLERANCE_PCT,
) -> pd.DataFrame:
    """
    Compare Conservative, Balanced, and Premium pricing scenarios side by side.
    """
    margins = scenario_margins if scenario_margins is not None else SCENARIO_MARGINS
    rows: List[Dict] = []

    for scenario_name, margin_pct in margins.items():
        res = estimate_price(
            cost_price=cost_price,
            competitor_avg_price=competitor_avg_price,
            target_margin_pct=margin_pct,
            discount_pct=discount_pct,
            product_name=scenario_name,
            tolerance_pct=tolerance_pct,
        )
        rows.append(
            {
                "Scenario": scenario_name,
                "Target_Margin_Pct": res.target_margin_pct,
                "Suggested_List_Price": res.suggested_list_price,
                "Net_Price_After_Discount": res.discounted_selling_price,
                "Profit_Per_Unit": res.profit_per_unit,
                "Profit_Margin_Pct": res.achieved_margin_pct,
                "Markup_Pct": res.net_markup_pct,
                "Diff_From_Competitor_GBP": res.price_difference,
                "Diff_From_Competitor_Pct": res.pct_difference,
                "Competitiveness_Status": res.competitiveness_status,
            }
        )

    return pd.DataFrame(rows)
