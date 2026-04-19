"""
Operations Agentic AI — top-level orchestrator.

Integrates the four specialised agent groups and applies multiple workflow
patterns depending on the incoming task:

    Routing                   : simple, single-domain requests
    Orchestrator-workers      : multi-domain goals (the default for ops)
    Parallelization           : fleet-wide scans
    Prompt chaining           : remarket -> service -> procurement -> sales
    Evaluator-optimiser       : pricing plans run through a critic

Each specialised agent is itself a ReAct agent with its own tool subset.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List

from agents.remarketing_agent import RemarketingAgent
from agents.service_ops_agent import ServiceOpsAgent
from agents.procurement_agent import ProcurementAgent
from agents.sales_pricing_agent import SalesPricingAgent
from analysis.pattern_analyzer import fleet_scan, flag_outliers
from core.workflow_patterns import Router, Orchestrator, chain, parallel_dispatch
from data.synthetic_data import fleet


@dataclass
class OperationsRun:
    timestamp: str
    pattern: str
    task: str
    outcomes: List[Dict[str, Any]] = field(default_factory=list)
    anomalies: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class OperationsAgenticAI:
    """The top-level agentic system."""

    def __init__(self):
        self.remarketing = RemarketingAgent()
        self.service_ops = ServiceOpsAgent()
        self.procurement = ProcurementAgent()
        self.sales_pricing = SalesPricingAgent()

        self.router = Router({
            "remarketing":   ["lease end", "remarket", "dispose", "resell", "auction"],
            "service_ops":   ["service", "maintenance", "repair", "inspection"],
            "procurement":   ["supplier", "part", "inventory", "stock"],
            "sales_pricing": ["price", "quote", "listing", "offer", "sales"],
        })

        # adapter to match the orchestrator's call signature
        self.workers = {
            "remarketing":   lambda task, context: self.remarketing.run(task, context),
            "service_ops":   lambda task, context: self.service_ops.run(task, context),
            "procurement":   lambda task, context: self.procurement.run(task, context),
            "sales_pricing": lambda task, context: self.sales_pricing.run(task, context),
        }
        self.orchestrator = Orchestrator(self.workers)

    # --------------------------------------------------------------------
    # Pattern 1 — ROUTING (single-domain)
    # --------------------------------------------------------------------
    def route(self, task: str, context: Dict[str, Any]) -> OperationsRun:
        agent_name, confidence = self.router.classify(task)
        run = OperationsRun(_now(), "routing", task,
                            metadata={"route": agent_name, "confidence": confidence})
        run.outcomes.append(self.workers[agent_name](task, context))
        return run

    # --------------------------------------------------------------------
    # Pattern 2 — ORCHESTRATOR-WORKERS (multi-domain)
    # --------------------------------------------------------------------
    def orchestrate(self, goal: str, context: Dict[str, Any]) -> OperationsRun:
        wf = self.orchestrator.run(goal, context)
        run = OperationsRun(_now(), "orchestrator-workers", goal,
                            metadata={"worker_count": len(wf.steps)})
        run.outcomes = [s["result"] for s in wf.steps]
        return run

    # --------------------------------------------------------------------
    # Pattern 3 — PARALLELIZATION (fleet-wide scan)
    # --------------------------------------------------------------------
    def fleet_health_scan(self) -> OperationsRun:
        patterns = fleet_scan()
        outliers = flag_outliers(patterns)
        run = OperationsRun(_now(), "parallelization",
                            "Fleet-wide driving-habit + anomaly scan")
        # Parallel fan-out for each outlier vehicle through service_ops
        calls = [(self.service_ops.run,
                  {"task": f"Triage {p.vehicle_id}",
                   "context": {"vehicle_id": p.vehicle_id}})
                 for p in outliers]
        results = parallel_dispatch(calls) if calls else []
        run.outcomes = results
        run.anomalies = [
            {"vehicle_id": p.vehicle_id, "customer_id": p.customer_id,
             "risk_score": p.risk_score, "driving_style": p.driving_style,
             "anomalies": p.anomalies,
             "preference_alignment": p.preference_alignment}
            for p in patterns
        ]
        return run

    # --------------------------------------------------------------------
    # Pattern 4 — PROMPT CHAINING (end-to-end lease-return pipeline)
    # --------------------------------------------------------------------
    def lease_return_pipeline(self, vehicle_id: str) -> OperationsRun:
        ctx = {"vehicle_id": vehicle_id}
        run = OperationsRun(_now(), "prompt-chaining",
                            f"Lease-return pipeline for {vehicle_id}",
                            metadata={"vehicle_id": vehicle_id})

        def step_remarket(_):
            r = self.remarketing.run(
                f"Assess end-of-lease disposition for {vehicle_id}", ctx)
            run.outcomes.append(r); return r

        def step_service(prev):
            ctx2 = {**ctx}
            r = self.service_ops.run(
                f"Pre-sale inspection for {vehicle_id}", ctx2)
            run.outcomes.append(r); return r

        def step_procure(prev):
            ctx2 = {**ctx, **prev}
            r = self.procurement.run(
                f"Source recommended parts for {vehicle_id}", ctx2)
            run.outcomes.append(r); return r

        def step_price(prev):
            r = self.sales_pricing.run(
                f"Set listing price for {vehicle_id}", ctx)
            run.outcomes.append(r); return r

        chain([step_remarket, step_service, step_procure, step_price], initial=None)
        return run

    # --------------------------------------------------------------------
    # Serialisation
    # --------------------------------------------------------------------
    def to_dict(self, run: OperationsRun) -> Dict[str, Any]:
        return {
            "timestamp": run.timestamp,
            "pattern": run.pattern,
            "task": run.task,
            "metadata": run.metadata,
            "outcomes": run.outcomes,
            "anomalies": run.anomalies,
        }


def _now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds") + "Z"
