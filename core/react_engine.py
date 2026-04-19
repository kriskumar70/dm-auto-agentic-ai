"""
ReAct paradigm engine — interleaved Reasoning + Acting loop.

The loop:
    Thought  -> reason about the next step
    Action   -> call a tool with arguments
    Observation -> feed the tool's result back in
    ... repeat until the LLM produces a final answer ...

This is the mechanism every specialised agent uses underneath.
"""
from __future__ import annotations
import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from core.llm_client import LLMClient
from core.tools import Tool


@dataclass
class TraceStep:
    kind: str   # "thought" | "action" | "observation" | "final"
    content: Any
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {"kind": self.kind, "content": self.content, "ts": self.ts}


@dataclass
class ReActResult:
    final_answer: str
    trace: List[TraceStep]
    steps: int

    def trace_as_list(self) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self.trace]


class ReActAgent:
    """Generic ReAct agent that plugs any LLM + tool list."""

    def __init__(self, name: str, system_prompt: str, llm: LLMClient,
                 tools: List[Tool], max_steps: int = 4):
        self.name = name
        self.system = system_prompt
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self._tool_schemas = [t.to_anthropic_schema() for t in tools]
        self._tool_map = {t.name: t for t in tools}

    def run(self, task: str, context: Optional[Dict[str, Any]] = None) -> ReActResult:
        trace: List[TraceStep] = []
        messages: List[Dict[str, str]] = [{
            "role": "user",
            "content": task + (f"\n\nContext: {json.dumps(context)}" if context else ""),
        }]

        for step in range(self.max_steps):
            resp = self.llm.complete(self.system, messages, tools=self._tool_schemas)

            if resp.content:
                trace.append(TraceStep("thought", resp.content))

            if resp.finish_reason == "tool_use" and resp.tool_calls:
                call = resp.tool_calls[0]
                trace.append(TraceStep("action", {"tool": call["name"], "args": call["arguments"]}))
                tool = self._tool_map.get(call["name"])
                observation = (
                    tool(**call["arguments"]) if tool
                    else {"error": f"unknown tool {call['name']}"}
                )
                trace.append(TraceStep("observation", observation))
                messages.append({"role": "assistant", "content": resp.content})
                messages.append({"role": "tool", "content": json.dumps(observation)})
                continue

            # finish_reason == "stop"
            trace.append(TraceStep("final", resp.content))
            return ReActResult(final_answer=resp.content, trace=trace, steps=step + 1)

        trace.append(TraceStep("final", "[max_steps reached without final answer]"))
        return ReActResult(final_answer="[max_steps reached]", trace=trace, steps=self.max_steps)
