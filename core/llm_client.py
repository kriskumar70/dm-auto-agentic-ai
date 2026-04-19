"""
LLM Client - Pluggable interface for any LLM backend.

In production, swap `MockLLM` for `AnthropicLLM` (or OpenAI, Bedrock, etc.).
The mock returns deterministic, structured reasoning so the demo runs offline.
"""
from __future__ import annotations
import json
import random
import textwrap
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class LLMResponse:
    content: str
    tool_calls: List[Dict[str, Any]]
    finish_reason: str  # "tool_use" | "stop"


class LLMClient:
    """Base interface."""

    def complete(self, system: str, messages: List[Dict[str, str]],
                 tools: Optional[List[Dict[str, Any]]] = None) -> LLMResponse:
        raise NotImplementedError


class MockLLM(LLMClient):
    """
    Deterministic mock that emulates an LLM following a ReAct loop.
    It inspects the last user message and decides whether to call a tool
    or emit a final answer. Used so the demo runs without API keys.
    """

    def __init__(self, persona: str = "operations"):
        self.persona = persona
        self._step = 0
        random.seed(42)

    def complete(self, system, messages, tools=None):
        self._step += 1
        last = messages[-1]["content"].lower() if messages else ""
        tool_names = [t["name"] for t in (tools or [])]

        # Heuristic ReAct emulation: pick the most relevant tool first,
        # then on the second turn produce a final answer.
        if self._step == 1 and tool_names:
            chosen = self._pick_tool(last, tool_names)
            args = self._build_args(chosen, last)
            thought = f"I should call `{chosen}` to gather grounded data before recommending."
            return LLMResponse(
                content=f"Thought: {thought}",
                tool_calls=[{"name": chosen, "arguments": args}],
                finish_reason="tool_use",
            )

        # Synthesise a structured answer based on observations in the trace
        observations = [m["content"] for m in messages if m["role"] == "tool"]
        summary = self._synthesise(last, observations)
        self._step = 0  # reset for next agent run
        return LLMResponse(content=summary, tool_calls=[], finish_reason="stop")

    # ------- helpers ------------------------------------------------------
    def _pick_tool(self, query: str, tool_names: List[str]) -> str:
        keywords = {
            "telematics": ["driving", "habit", "speed", "brake", "anomaly"],
            "vehicle_history": ["history", "lease", "remarket", "resale"],
            "auction_price": ["auction", "remarket", "dispose"],
            "maintenance_schedule": ["service", "maintenance", "repair"],
            "supplier_catalog": ["procure", "supplier", "part", "inventory"],
            "market_pricing": ["price", "sales", "competitor"],
            "customer_profile": ["preference", "customer", "individual"],
            "anomaly_detector": ["anomaly", "outlier", "unusual"],
        }
        for tool in tool_names:
            for kw in keywords.get(tool, []):
                if kw in query:
                    return tool
        return tool_names[0]

    def _build_args(self, tool: str, query: str) -> Dict[str, Any]:
        # Pull a vehicle ID out of the query if present
        vid = "VIN-001"
        for token in query.split():
            if token.upper().startswith("VIN-"):
                vid = token.upper().rstrip(".,;:")
                break
        return {"vehicle_id": vid, "query": query[:140]}

    def _synthesise(self, query: str, observations: List[str]) -> str:
        joined = " | ".join(o[:200] for o in observations[-3:])
        confidence = round(random.uniform(0.78, 0.96), 2)
        return textwrap.dedent(f"""
        FINAL ANSWER
        ------------
        Based on the grounded observations [{joined}], the recommended course
        of action is to proceed with the workflow as routed. Confidence: {confidence}.
        Risk factors and individual preferences have been reflected in the plan.
        """).strip()


# Optional: real Anthropic client (only used if ANTHROPIC_API_KEY is set)
class AnthropicLLM(LLMClient):
    def __init__(self, model: str = "claude-sonnet-4-6"):
        try:
            import anthropic  # type: ignore
            self.client = anthropic.Anthropic()
            self.model = model
        except Exception as exc:  # pragma: no cover
            raise RuntimeError("Install `anthropic` and set ANTHROPIC_API_KEY") from exc

    def complete(self, system, messages, tools=None):
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            system=system,
            messages=messages,
            tools=tools or [],
        )
        tool_calls = [
            {"name": b.name, "arguments": b.input}
            for b in resp.content if getattr(b, "type", "") == "tool_use"
        ]
        text = "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text")
        return LLMResponse(
            content=text,
            tool_calls=tool_calls,
            finish_reason=resp.stop_reason or "stop",
        )
