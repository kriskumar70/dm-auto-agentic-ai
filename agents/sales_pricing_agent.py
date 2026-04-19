"""
Sales & Pricing Agent Group
---------------------------
Sets listing prices, tailors offers to individual customer preferences, and
reacts to competitor moves. Pulls driving-habit-adjusted residuals from the
remarketing agent's view of the world.
"""
from __future__ import annotations
from typing import Any, Dict

from core.llm_client import MockLLM
from core.react_engine import ReActAgent
from core.tools import get_tools
from analysis.pattern_analyzer import analyse_vehicle
from data.synthetic_data import fleet, customers


SYSTEM = """You are the Sales & Pricing Agent. Blend market comparables,
vehicle condition (including driving-habit risk), and individual customer
price-sensitivity + loyalty to recommend a listing price and a personalised
offer. Never quote below floor derived from auction comparables."""


class SalesPricingAgent:
    def __init__(self, llm=None):
        self.llm = llm or MockLLM("sales_pricing")
        self.agent = ReActAgent(
            name="sales_pricing",
            system_prompt=SYSTEM,
            llm=self.llm,
            tools=get_tools(["market_pricing", "auction_price",
                             "customer_profile", "vehicle_history"]),
        )

    def run(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        vehicle_id = context.get("vehicle_id", "VIN-001")
        customer_id = context.get("customer_id")
        veh = fleet().get(vehicle_id, {})
        pattern = analyse_vehicle(vehicle_id)
        cust = customers().get(customer_id or veh.get("owner_id", ""), {})

        result = self.agent.run(task, context)

        # Compute a pricing recommendation
        from data.synthetic_data import market_prices, auction_history
        market = [m["price"] for m in market_prices(veh.get("model", ""))]
        floor = max([a["sold_for"] for a in auction_history(veh.get("model", ""))] or [0])
        market_avg = sum(market) / len(market) if market else floor * 1.4
        # Adjust for driving risk
        risk_discount = 1 - min(0.12, pattern.risk_score * 0.15)
        # Personalise by price sensitivity + loyalty
        personalisation = {
            "high": -0.04, "medium": -0.02, "low": 0.00,
        }.get(cust.get("price_sensitivity", "medium"), -0.02)
        loyalty_bonus = min(0.03, cust.get("loyalty_years", 0) * 0.005)
        adjustment = personalisation - loyalty_bonus

        list_price = round(max(floor * 1.05, market_avg * risk_discount), 0)
        offer_price = round(list_price * (1 + adjustment), 0)

        return {
            "agent": "sales_pricing",
            "vehicle_id": vehicle_id,
            "customer_id": cust.get("name", customer_id),
            "list_price_usd": list_price,
            "personalised_offer_usd": offer_price,
            "market_average_usd": round(market_avg, 0),
            "floor_price_usd": floor,
            "driver_risk_applied": pattern.risk_score,
            "rationale": (
                f"Market avg ${round(market_avg,0)}, adjusted -{int((1-risk_discount)*100)}% "
                f"for driving risk, then personalised {int(adjustment*100)}% for "
                f"{cust.get('price_sensitivity','medium')} sensitivity "
                f"and {cust.get('loyalty_years',0)}y loyalty."
            ),
            "trace_steps": len(result.trace),
            "trace": result.trace_as_list(),
            "final_answer": result.final_answer,
        }
