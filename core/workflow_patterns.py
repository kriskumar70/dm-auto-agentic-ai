"""
Workflow patterns for composing agents (based on Anthropic's
"Building effective agents" taxonomy).

Patterns implemented:
    - Routing:              classify input -> dispatch to the right agent
    - Parallelization:      fan-out tasks to multiple agents, gather results
    - Orchestrator-workers: planner decomposes, specialised workers execute
    - Prompt chaining:      sequence agents, each step feeds the next
    - Evaluator-optimiser:  generator + critic loop
"""
from __future__ import annotations
import concurrent.futures
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Tuple


@dataclass
class WorkflowResult:
    pattern: str
    steps: List[Dict[str, Any]] = field(default_factory=list)
    output: Any = None


# --- Routing ---------------------------------------------------------------
class Router:
    """Rule + keyword based classifier that routes a task to one agent."""

    def __init__(self, routes: Dict[str, List[str]]):
        # routes = {"agent_name": ["keyword1", "keyword2", ...]}
        self.routes = {k: [re.compile(rf"\b{re.escape(kw)}\b", re.I) for kw in v]
                       for k, v in routes.items()}

    def classify(self, task: str) -> Tuple[str, float]:
        scores = {name: sum(bool(p.search(task)) for p in pats)
                  for name, pats in self.routes.items()}
        top = max(scores, key=scores.get)
        total = sum(scores.values()) or 1
        return top, scores[top] / total


# --- Parallelization -------------------------------------------------------
def parallel_dispatch(calls: List[Tuple[Callable, Dict[str, Any]]],
                      max_workers: int = 4) -> List[Any]:
    """Run independent agent/tool calls concurrently."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(fn, **kwargs) for fn, kwargs in calls]
        return [f.result() for f in futures]


# --- Orchestrator-workers --------------------------------------------------
@dataclass
class WorkerPlan:
    worker: str
    task: str
    context: Dict[str, Any] = field(default_factory=dict)


class Orchestrator:
    """
    Planner decomposes a high-level goal into sub-tasks for specialised
    worker agents, collects their outputs, then synthesises a final plan.
    """

    def __init__(self, workers: Dict[str, Any]):
        self.workers = workers  # name -> callable(task, context) -> result

    def decompose(self, goal: str, context: Dict[str, Any]) -> List[WorkerPlan]:
        """
        Heuristic planner. In production this would itself be an LLM call.
        We keep it rule-based so the demo is predictable.
        """
        plans: List[WorkerPlan] = []
        g = goal.lower()
        if any(k in g for k in ("end of lease", "remarket", "dispose", "resell")):
            plans.append(WorkerPlan("remarketing", goal, context))
        if any(k in g for k in ("service", "maintenance", "fleet")):
            plans.append(WorkerPlan("service_ops", goal, context))
        if any(k in g for k in ("part", "supplier", "procure", "inventory")):
            plans.append(WorkerPlan("procurement", goal, context))
        if any(k in g for k in ("price", "listing", "sales", "quote", "offer")):
            plans.append(WorkerPlan("sales_pricing", goal, context))
        if not plans:  # default: ask all four in parallel
            plans = [WorkerPlan(w, goal, context) for w in self.workers.keys()]
        return plans

    def run(self, goal: str, context: Dict[str, Any]) -> WorkflowResult:
        plans = self.decompose(goal, context)
        calls = [(self.workers[p.worker], {"task": p.task, "context": p.context})
                 for p in plans if p.worker in self.workers]
        results = parallel_dispatch(calls)
        return WorkflowResult(
            pattern="orchestrator-workers",
            steps=[{"worker": p.worker, "task": p.task, "result": r}
                   for p, r in zip(plans, results)],
            output={"goal": goal, "sub_results": len(results)},
        )


# --- Prompt chaining -------------------------------------------------------
def chain(steps: List[Callable[[Any], Any]], initial: Any) -> WorkflowResult:
    trace = []
    current = initial
    for i, step in enumerate(steps):
        current = step(current)
        trace.append({"step": i, "output": current})
    return WorkflowResult(pattern="prompt-chaining", steps=trace, output=current)


# --- Evaluator / Optimiser ------------------------------------------------
def evaluate_and_refine(generator: Callable[[str], str],
                        critic: Callable[[str], Tuple[bool, str]],
                        task: str, max_rounds: int = 3) -> WorkflowResult:
    trace = []
    draft = generator(task)
    for r in range(max_rounds):
        ok, feedback = critic(draft)
        trace.append({"round": r, "draft": draft, "ok": ok, "feedback": feedback})
        if ok:
            break
        draft = generator(f"{task}\nPrevious draft: {draft}\nCritique: {feedback}")
    return WorkflowResult(pattern="evaluator-optimiser", steps=trace, output=draft)
