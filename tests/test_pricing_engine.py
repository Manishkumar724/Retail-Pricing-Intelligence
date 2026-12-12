"""
Automated tests for the rule-based pricing engine and competitor comparisons.
"""

import sys
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pricing_engine import compare_pricing_scenarios, estimate_price


def test_pricing_engine_reference_example():
    """
    Validate exact reference example:
      Cost = £20, Target Margin = 30%, Discount = 10%
      Expected List Price = ~£31.75
      Expected Discounted Price = ~£28.57
      Expected Profit Per Unit = ~£8.57
      Expected Discounted Profit Margin = ~30%
    """
    res = estimate_price(
        cost_price=20.0,
        competitor_avg_price=30.0,
        target_margin_pct=30.0,
        discount_pct=10.0,
        product_name="Test Product",
    )

    assert res.suggested_list_price == pytest.approx(31.75, abs=0.01)
    assert res.discounted_selling_price == pytest.approx(28.57, abs=0.01)
    assert res.required_net_price == pytest.approx(28.57, abs=0.01)
    assert res.profit_per_unit == pytest.approx(8.57, abs=0.01)
    assert res.achieved_margin_pct == pytest.approx(30.0, abs=0.1)
    assert res.competitiveness_status == "Above Competitor Average"
    assert res.price_difference == pytest.approx(1.75, abs=0.01)


@pytest.mark.parametrize("bad_margin", [-5.0, 100.0, 120.0])
def test_invalid_margin_inputs_rejected(bad_margin):
    with pytest.raises(ValueError):
        estimate_price(cost_price=20.0, competitor_avg_price=25.0, target_margin_pct=bad_margin, discount_pct=10.0)


@pytest.mark.parametrize("bad_discount", [-1.0, 100.0, 150.0])
def test_invalid_discount_inputs_rejected(bad_discount):
    with pytest.raises(ValueError):
        estimate_price(cost_price=20.0, competitor_avg_price=25.0, target_margin_pct=30.0, discount_pct=bad_discount)


@pytest.mark.parametrize("bad_cost", [0.0, -10.0])
def test_invalid_cost_rejected(bad_cost):
    with pytest.raises(ValueError):
        estimate_price(cost_price=bad_cost, competitor_avg_price=25.0, target_margin_pct=30.0, discount_pct=10.0)


def test_competitor_status_classification():
    below = estimate_price(cost_price=10.0, competitor_avg_price=25.0, target_margin_pct=30.0, discount_pct=0.0)
    assert below.competitiveness_status == "Below Competitor Average"

    comp = estimate_price(cost_price=14.0, competitor_avg_price=20.0, target_margin_pct=30.0, discount_pct=0.0)
    assert comp.competitiveness_status == "Competitive"


def test_scenario_comparison_outputs_three_tiers():
    df = compare_pricing_scenarios(cost_price=20.0, competitor_avg_price=30.0, discount_pct=10.0)
    assert list(df["Scenario"]) == ["Conservative", "Balanced", "Premium"]
    assert df.loc[df["Scenario"] == "Balanced", "Suggested_List_Price"].iloc[0] == pytest.approx(31.75, abs=0.01)
