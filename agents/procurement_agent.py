"""
Procurement Agent Group
-----------------------
Sources parts / inventory driven by Service-Ops demand signals. Optimises
for total landed cost (price + lead time + reliability).
"""
from __future__ import annotations
from typing import Any, Dict, List

from core.llm_client import MockLLM
from core.react_engine import ReActAgent
from core.tools import get_tools
from data.synthetic_data import suppliers


SYSTEM = """You are the Procurement Agent. Given a list of parts to source,
use supplier_catalog to compare price, lead time and supplier reliability.
Recommend a procurement plan that minimises total landed cost while honouring
urgency SLAs from Service & Operations."""


class ProcurementAgent:
    def __init__(self, llm=None):
        self.llm = llm or MockLLM("procurement")
        self.agent = ReActAgent(
            name="procurement",
            system_prompt=SYSTEM,
            llm=self.llm,
            tools=get_tools(["supplier_catalog"]),
        )

    def run(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        parts: List[str] = context.get("parts_to_preorder", []) or ["oil_filter"]
        urgency = context.get("urgency", "next_cycle")

        # The ReAct agent runs once for narrative; we then compute a real plan.
        result = self.agent.run(task, context)

        plan = []
        total = 0.0
        for part in parts:
            candidates = [s for s in suppliers() if part in s["parts"]]
            if not candidates:
                plan.append({"part": part, "status": "no_supplier_found"})
                continue
            # Weight lead-time heavier if urgency is immediate
            weight = 20 if urgency == "immediate" else 5
            best = min(candidates,
                       key=lambda s: s["price"][part] + weight * s["lead_time"])
            plan.append({
                "part": part,
                "supplier": best["name"],
                "unit_price_usd": best["price"][part],
                "lead_time_days": best["lead_time"],
            })
            total += best["price"][part]

        return {
            "agent": "procurement",
            "urgency": urgency,
            "procurement_plan": plan,
            "estimated_total_usd": round(total, 2),
            "trace_steps": len(result.trace),
            "trace": result.trace_as_list(),
            "final_answer": result.final_answer,
        }
