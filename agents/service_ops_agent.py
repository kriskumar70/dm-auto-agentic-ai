"""
Service & Operations Agent Group
--------------------------------
Owns maintenance scheduling, service-bay dispatch, fleet health. Consumes
driving-habit signals to move from reactive to predictive maintenance and
honours individual service-time preferences.
"""
from __future__ import annotations
from typing import Any, Dict

from core.llm_client import MockLLM
from core.react_engine import ReActAgent
from core.tools import get_tools
from analysis.pattern_analyzer import analyse_vehicle
from data.synthetic_data import customers


SYSTEM = """You are the Service & Operations Agent. Proactively schedule
maintenance based on telematics (harsh braking, mileage, anomalies). Respect
the customer's preferred service window and channel. Escalate safety-related
anomalies immediately."""


class ServiceOpsAgent:
    def __init__(self, llm=None):
        self.llm = llm or MockLLM("service_ops")
        self.agent = ReActAgent(
            name="service_ops",
            system_prompt=SYSTEM,
            llm=self.llm,
            tools=get_tools(["maintenance_schedule", "telematics",
                             "anomaly_detector", "customer_profile"]),
        )

    def run(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        vehicle_id = context.get("vehicle_id", "VIN-001")
        result = self.agent.run(task, context)
        pattern = analyse_vehicle(vehicle_id)
        cust = customers().get(pattern.customer_id, {})

        urgency = self._urgency(pattern)
        slot = self._slot_for_customer(cust, urgency)

        recommended_parts = []
        if pattern.driving_style == "aggressive":
            recommended_parts.extend(["brake_pad", "tire"])
        if any(a.get("metric") == "night_driving_share" for a in pattern.anomalies):
            recommended_parts.append("wiper")

        return {
            "agent": "service_ops",
            "vehicle_id": vehicle_id,
            "urgency": urgency,
            "proposed_slot": slot,
            "parts_to_preorder": recommended_parts,
            "driver_risk_score": pattern.risk_score,
            "trace_steps": len(result.trace),
            "trace": result.trace_as_list(),
            "final_answer": result.final_answer,
        }

    @staticmethod
    def _urgency(pattern) -> str:
        if pattern.risk_score >= 0.7:
            return "immediate"
        if pattern.risk_score >= 0.4 or pattern.anomalies:
            return "this_week"
        return "next_cycle"

    @staticmethod
    def _slot_for_customer(cust: Dict[str, Any], urgency: str) -> str:
        pref = cust.get("service_pref", "weekday-morning")
        if urgency == "immediate":
            return "earliest_available_mobile_unit"
        return f"{pref}_slot"
