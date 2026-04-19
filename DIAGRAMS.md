# Operations Agentic AI — Diagrams

Mermaid diagrams below render natively on GitHub.

## 1. System Architecture

```mermaid
flowchart TB
  UI[CLI / Dashboard UI]
  ORC[OperationsAgenticAI<br/>top-level orchestrator]
  subgraph Patterns [Workflow Patterns]
    P1[Routing]
    P2[Orchestrator-Workers]
    P3[Parallelization]
    P4[Prompt Chaining]
    P5[Evaluator-Optimiser]
  end
  subgraph Agents [Specialist Agent Groups]
    A1[Remarketing Agent]
    A2[Service & Ops Agent]
    A3[Procurement Agent]
    A4[Sales & Pricing Agent]
  end
  subgraph Core [Shared Core]
    C1[ReAct Engine]
    C2[Tool Registry]
    C3[LLM Client - Mock / Anthropic]
  end
  subgraph Data [Data & Analysis]
    D1[Synthetic Data]
    D2[Pattern Analyzer]
  end
  UI --> ORC
  ORC --> Patterns
  Patterns --> Agents
  Agents --> Core
  Agents --> Data
  D2 --> Agents
  D1 --> D2
```

## 2. Routing Pattern

```mermaid
flowchart LR
  Q[User task] --> R{Router keyword score}
  R -- listing / price --> SP[Sales & Pricing]
  R -- service / repair --> SO[Service & Ops]
  R -- supplier / part --> PR[Procurement]
  R -- lease end / resell --> RM[Remarketing]
  SP --> OUT[Outcome JSON]
  SO --> OUT
  PR --> OUT
  RM --> OUT
```

## 3. Orchestrator-Workers Pattern

```mermaid
flowchart TB
  G[Multi-domain goal] --> ORC[Orchestrator]
  ORC --> W1[Remarketing]
  ORC --> W2[Service Ops]
  ORC --> W3[Procurement]
  ORC --> W4[Sales Pricing]
  W1 --> M[Merge]
  W2 --> M
  W3 --> M
  W4 --> M
```

## 4. Parallelization Pattern

```mermaid
flowchart LR
  Fleet --> Scan[Pattern Analyzer]
  Scan --> Flag[Flag outliers]
  Flag --> Pool[ThreadPool fan-out]
  Pool --> T1[Triage VIN-002]
  Pool --> T2[Triage VIN-004]
  T1 --> Agg
  T2 --> Agg
```

## 5. Prompt-Chaining Pipeline

```mermaid
flowchart LR
  S0[Start] --> S1[Remarketing]
  S1 --> S2[Service Ops]
  S2 --> S3[Procurement]
  S3 --> S4[Sales Pricing]
  S4 --> END[Final result]
```

## 6. ReAct Loop

```mermaid
sequenceDiagram
  participant User
  participant Agent
  participant LLM
  participant Tool
  User->>Agent: task + context
  loop up to max_steps
    Agent->>LLM: prompt
    LLM-->>Agent: Thought + Action
    Agent->>Tool: invoke
    Tool-->>Agent: Observation
  end
  Agent->>LLM: Final?
  LLM-->>Agent: Final Answer
  Agent-->>User: outcome + trace
```

## 7. Lease-Return Sequence

```mermaid
sequenceDiagram
  participant User
  participant Ops
  participant RM as Remarketing
  participant SO as ServiceOps
  participant PR as Procurement
  participant SP as SalesPricing
  User->>Ops: lease_return_pipeline(VIN)
  Ops->>RM: assess disposition
  RM-->>Ops: channel
  Ops->>SO: inspect
  SO-->>Ops: urgency + parts
  Ops->>PR: source parts
  PR-->>Ops: plan + cost
  Ops->>SP: price
  SP-->>Ops: list + offer
```
