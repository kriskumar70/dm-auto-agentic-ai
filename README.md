# Operations Agentic AI

A demonstration of four integrated agent groups coordinated by a top-level orchestrator
using the **ReAct** paradigm and five classic **agentic workflow patterns**.

## Agent groups

- **Remarketing** — end-of-lease disposition, channel selection (wholesale / CPO retail / online auction)
- **Service & Ops** — maintenance urgency, pre-sale inspection, parts to pre-order
- **Procurement** — supplier selection optimising price + urgency-weighted lead time
- **Sales & Pricing** — listing price and personalised offer (driving-risk + loyalty adjusted)

## Workflow patterns

1. **Routing** — single-domain request dispatched by keyword classifier
2. **Orchestrator-Workers** — multi-domain goal decomposed across all four specialists
3. **Parallelization** — fleet-wide driving-habit + anomaly scan
4. **Prompt Chaining** — end-to-end lease-return pipeline
5. **Evaluator-Optimiser** — pricing plans passed through a critic

Every specialist is itself a **ReAct** agent with its own tool subset (principle of least privilege)
and exposes its full Thought/Action/Observation trace in the output.

## Project layout

```
operations_agentic_ai/
├─ agents/                 # 4 specialist ReAct agents
├─ analysis/               # pattern + anomaly detector
├─ core/                   # ReAct engine, tool registry, workflow patterns, LLM client
├─ data/                   # synthetic fleet / customers / suppliers / market
├─ logs/                   # produced at runtime
├─ main.py                 # demo runner (4 scenarios)
├─ operations_orchestrator.py
├─ dashboard.html          # rich UI to view agent runs + ReAct traces
├─ diagrams.html           # architecture + workflow diagrams (Mermaid)
├─ DIAGRAMS.md             # same diagrams, GitHub-rendered
├─ run.bat                 # one-click Windows launcher
├─ run.ps1                 # PowerShell launcher
└─ README.md
```

## Run on Windows

**Option A — one click**
Double-click `run.bat`. It runs the demo, then opens `dashboard.html` and `diagrams.html` in your browser.

**Option B — manual**
```
cd operations_agentic_ai
python main.py
start dashboard.html
```

## Run on macOS / Linux

```
cd operations_agentic_ai
python3 main.py
open dashboard.html   # or: xdg-open dashboard.html
```

## Requirements

- Python 3.9+ (tested on 3.11)
- No third-party packages required for the default `MockLLM` mode.
- Optional: set `ANTHROPIC_API_KEY` and `pip install anthropic` to swap in a live LLM.

## Expected output

The demo runs four scenarios and writes:

- `logs/run.json` — structured run log
- `dashboard_data.js` — loaded by `dashboard.html`

The dashboard shows per-run KPIs, agent cards, the full ReAct trace, a fleet anomaly table,
and the raw JSON.

## Notes on anomaly / driving-habit detection

The analyser converts raw telematics into per-trip rates (harsh accel/100km, hard brakes/100km, night %),
classifies a driving style (`cautious` / `balanced` / `aggressive`), and computes a composite risk score
`[0,1]`. Outliers (`risk ≥ 0.55` or any statistical anomaly flags) are routed through Service & Ops.

Customer preference alignment is computed from annual-km delta, service-window preference, price
sensitivity and loyalty years — feeding into the Sales & Pricing personalisation adjustment.
# dm-auto-agentic-ai
