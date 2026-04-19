"""
Remarketing Agent Group
-----------------------
Handles end-of-lease returns, disposal timing, auction pricing, and channel
selection (auction / direct-to-consumer / wholesale). Uses ReAct with tools:
    vehicle_history, auction_price, telematics, anomaly_detector
"""
from __future__ import annotations
from typing import Any, Dict

from core.llm_client import MockLLM
from core.react_engine import ReActAgent
from core.tools import get_tools
from analysis.pattern_analyzer import analyse_vehicle


SYSTEM = """You are the Remarketing Agent. Your job is to maximise residual
value on lease returns and off-fleet vehicles. Always ground recommendations
in vehicle history + telematics + auction comparables before deciding a
channel. Flag high-risk driving (it reduces resale value)."""


class RemarketingAgent:
    def __init__(self, llm=None):
        self.llm = llm or MockLLM("remarketing")
        self.agent = ReActAgent(
            name="remarketing",
            system_prompt=SYSTEM,
            llm=self.llm,
            tools=get_tools(["vehicle_history", "auction_price",
                             "telematics", "anomaly_detector"]),
        )

    def run(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        vehicle_id = context.get("vehicle_id", "VIN-001")
        result = self.agent.run(task, context)
        pattern = analyse_vehicle(vehicle_id)

        # Post-process: derive a concrete recommendation
        channel, rationale = self._choose_channel(pattern)
        return {
            "agent": "remarketing",
            "vehicle_id": vehicle_id,
            "driving_risk": pattern.risk_score,
            "driving_style": pattern.driving_style,
            "recommended_channel": channel,
            "rationale": rationale,
            "trace_steps": len(result.trace),
            "trace": result.trace_as_list(),
            "final_answer": result.final_answer,
        }

    @staticmethod
    def _choose_channel(pattern) -> tuple[str, str]:
        if pattern.risk_score >= 0.6:
            return ("wholesale_auction",
                    "High driving-risk profile reduces retail appeal; "
                    "move quickly via wholesale to protect residual.")
        if pattern.driving_style == "calm" and not pattern.anomalies:
            return ("certified_pre_owned_retail",
                    "Low-risk, well-maintained vehicle — list as CPO for premium.")
        return ("online_auction",
                "Balanced profile — online auction broadens the buyer pool.")
