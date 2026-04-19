"""
Demo runner for the Operations Agentic AI.

Runs four representative scenarios — one per workflow pattern — and writes
a combined JSON log to ./logs/run.json that the dashboard consumes.
"""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

# Ensure the project root is importable regardless of where python is invoked.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from operations_orchestrator import OperationsAgenticAI


def banner(title: str):
    print("\n" + "=" * 72)
    print(f" {title}")
    print("=" * 72)


def main():
    ops = OperationsAgenticAI()
    runs = []

    # 1) ROUTING — single-domain request
    banner("[1] ROUTING — single-domain request")
    r1 = ops.route(
        "What should we set the listing price at for this sedan?",
        context={"vehicle_id": "VIN-001", "customer_id": "C-100"},
    )
    runs.append(ops.to_dict(r1))
    print(f"Routed to: {r1.metadata['route']} (confidence={r1.metadata['confidence']:.2f})")
    print(json.dumps({k: v for k, v in r1.outcomes[0].items() if k != 'trace'}, indent=2, default=str))

    # 2) ORCHESTRATOR-WORKERS — multi-domain goal
    banner("[2] ORCHESTRATOR-WORKERS — multi-domain goal")
    r2 = ops.orchestrate(
        "End of lease for VIN-002 — handle service, parts, remarket and pricing.",
        context={"vehicle_id": "VIN-002"},
    )
    runs.append(ops.to_dict(r2))
    print(f"Dispatched to {r2.metadata['worker_count']} workers.")
    for out in r2.outcomes:
        print(f"  -> {out.get('agent')}: {list(out.keys())}")

    # 3) PARALLELIZATION — fleet-wide scan
    banner("[3] PARALLELIZATION — fleet-wide anomaly scan")
    r3 = ops.fleet_health_scan()
    runs.append(ops.to_dict(r3))
    for p in r3.anomalies:
        flag = "  FLAG" if p["risk_score"] >= 0.55 or p["anomalies"] else "      "
        print(f"{flag} {p['vehicle_id']} style={p['driving_style']:<10} "
              f"risk={p['risk_score']:.2f} anomalies={len(p['anomalies'])}")

    # 4) PROMPT CHAINING — lease-return end-to-end
    banner("[4] PROMPT CHAINING — full lease-return pipeline for VIN-004")
    r4 = ops.lease_return_pipeline("VIN-004")
    runs.append(ops.to_dict(r4))
    for out in r4.outcomes:
        summary = {k: v for k, v in out.items() if k in
                   ('agent', 'recommended_channel', 'urgency', 'list_price_usd',
                    'estimated_total_usd')}
        print(f"  {out['agent']:<14} -> {summary}")

    # Persist for the dashboard
    out_dir = Path(__file__).parent / "logs"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / "run.json"
    out_file.write_text(json.dumps(runs, indent=2, default=str))
    print(f"\n[OK] Wrote {out_file}")

    # Also emit JS for the dashboard
    js_file = Path(__file__).parent / "dashboard_data.js"
    js_file.write_text("window.RUN_DATA = " + json.dumps(runs, default=str) + ";")
    print(f"[OK] Wrote {js_file}")


if __name__ == "__main__":
    main()
