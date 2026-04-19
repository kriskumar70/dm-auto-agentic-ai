"""
Tool registry — the *Action* surface of the ReAct loop.
Each tool returns a JSON-serialisable observation grounded in synthetic data.
"""
from __future__ import annotations
import json
import statistics
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List

from data.synthetic_data import (
    fleet,
    telematics,
    customers,
    suppliers,
    market_prices,
    auction_history,
)


@dataclass
class Tool:
    name: str
    description: str
    schema: Dict[str, Any]
    fn: Callable[..., Dict[str, Any]]

    def to_anthropic_schema(self) -> Dict[str, Any]:
        return {"name": self.name, "description": self.description, "input_schema": self.schema}

    def __call__(self, **kwargs) -> Dict[str, Any]:
        try:
            return self.fn(**kwargs)
        except TypeError:  # forgive extra args from the mock LLM
            allowed = {k: v for k, v in kwargs.items() if k in self.schema.get("properties", {})}
            return self.fn(**allowed)


# --- Tool implementations --------------------------------------------------
def _telematics(vehicle_id: str = "VIN-001", **_) -> Dict[str, Any]:
    rows = telematics(vehicle_id)
    if not rows:
        return {"error": f"no telematics for {vehicle_id}"}
    speeds = [r["avg_speed"] for r in rows]
    hard_brakes = sum(r["hard_brakes"] for r in rows)
    return {
        "vehicle_id": vehicle_id,
        "trips": len(rows),
        "avg_speed_kmh": round(statistics.mean(speeds), 1),
        "max_speed_kmh": max(speeds),
        "hard_brakes_total": hard_brakes,
        "night_driving_pct": round(sum(r["night"] for r in rows) / len(rows) * 100, 1),
        "harsh_acceleration_events": sum(r["harsh_accel"] for r in rows),
    }


def _vehicle_history(vehicle_id: str = "VIN-001", **_) -> Dict[str, Any]:
    veh = fleet().get(vehicle_id, {})
    return {"vehicle_id": vehicle_id, **veh}


def _auction_price(vehicle_id: str = "VIN-001", **_) -> Dict[str, Any]:
    veh = fleet().get(vehicle_id, {})
    comps = auction_history(veh.get("model", ""))
    if not comps:
        return {"vehicle_id": vehicle_id, "estimate": None, "note": "no comparables"}
    estimate = round(statistics.median([c["sold_for"] for c in comps]), 0)
    return {
        "vehicle_id": vehicle_id,
        "model": veh.get("model"),
        "comparable_count": len(comps),
        "estimated_resale_usd": estimate,
        "low_high_band": [min(c["sold_for"] for c in comps), max(c["sold_for"] for c in comps)],
    }


def _maintenance_schedule(vehicle_id: str = "VIN-001", **_) -> Dict[str, Any]:
    veh = fleet().get(vehicle_id, {})
    mileage = veh.get("mileage_km", 0)
    next_service = ((mileage // 15000) + 1) * 15000
    overdue = mileage > next_service - 1000
    return {
        "vehicle_id": vehicle_id,
        "current_mileage_km": mileage,
        "next_service_km": next_service,
        "service_overdue": overdue,
        "recommended_actions": ["oil_change", "brake_inspection"] if overdue else ["routine_check"],
    }


def _supplier_catalog(part: str = "brake_pad", **_) -> Dict[str, Any]:
    matches = [s for s in suppliers() if part in s["parts"]]
    if not matches:
        return {"part": part, "results": []}
    cheapest = min(matches, key=lambda s: s["price"][part])
    return {
        "part": part,
        "supplier_count": len(matches),
        "cheapest_supplier": cheapest["name"],
        "unit_price_usd": cheapest["price"][part],
        "lead_time_days": cheapest["lead_time"],
    }


def _market_pricing(model: str = "Sedan-A", **_) -> Dict[str, Any]:
    rows = market_prices(model)
    if not rows:
        return {"model": model, "results": []}
    return {
        "model": model,
        "competitor_average_usd": round(statistics.mean(r["price"] for r in rows), 0),
        "our_recommended_listing_usd": round(statistics.mean(r["price"] for r in rows) * 0.97, 0),
        "competitor_count": len(rows),
    }


def _customer_profile(customer_id: str = "C-100", **_) -> Dict[str, Any]:
    return customers().get(customer_id, {"customer_id": customer_id, "found": False})


def _anomaly_detector(vehicle_id: str = "VIN-001", **_) -> Dict[str, Any]:
    rows = telematics(vehicle_id)
    if not rows:
        return {"vehicle_id": vehicle_id, "anomalies": []}
    speeds = [r["avg_speed"] for r in rows]
    mu, sigma = statistics.mean(speeds), statistics.pstdev(speeds) or 1
    anomalies = [
        {"trip": r["trip_id"], "z_score": round((r["avg_speed"] - mu) / sigma, 2),
         "reason": "speed_outlier"}
        for r in rows if abs((r["avg_speed"] - mu) / sigma) > 1.8
    ]
    if sum(r["hard_brakes"] for r in rows) > 12:
        anomalies.append({"trip": "aggregate", "reason": "excessive_hard_braking",
                          "value": sum(r["hard_brakes"] for r in rows)})
    return {"vehicle_id": vehicle_id, "anomaly_count": len(anomalies), "anomalies": anomalies}


# --- Registry --------------------------------------------------------------
REGISTRY: Dict[str, Tool] = {
    t.name: t for t in [
        Tool("telematics", "Pull driving-habit telematics for a vehicle.",
             {"type": "object", "properties": {"vehicle_id": {"type": "string"}}, "required": ["vehicle_id"]},
             _telematics),
        Tool("vehicle_history", "Lease history, mileage, ownership.",
             {"type": "object", "properties": {"vehicle_id": {"type": "string"}}, "required": ["vehicle_id"]},
             _vehicle_history),
        Tool("auction_price", "Estimate remarketing/auction value.",
             {"type": "object", "properties": {"vehicle_id": {"type": "string"}}, "required": ["vehicle_id"]},
             _auction_price),
        Tool("maintenance_schedule", "Next service window and recommended actions.",
             {"type": "object", "properties": {"vehicle_id": {"type": "string"}}, "required": ["vehicle_id"]},
             _maintenance_schedule),
        Tool("supplier_catalog", "Search parts suppliers by part name.",
             {"type": "object", "properties": {"part": {"type": "string"}}, "required": ["part"]},
             _supplier_catalog),
        Tool("market_pricing", "Competitor pricing for a vehicle model.",
             {"type": "object", "properties": {"model": {"type": "string"}}, "required": ["model"]},
             _market_pricing),
        Tool("customer_profile", "Individual preferences and history.",
             {"type": "object", "properties": {"customer_id": {"type": "string"}}, "required": ["customer_id"]},
             _customer_profile),
        Tool("anomaly_detector", "Statistical anomaly scan over driving telematics.",
             {"type": "object", "properties": {"vehicle_id": {"type": "string"}}, "required": ["vehicle_id"]},
             _anomaly_detector),
    ]
}


def get_tools(names: List[str]) -> List[Tool]:
    return [REGISTRY[n] for n in names if n in REGISTRY]
