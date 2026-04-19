"""
Pattern + anomaly detection that runs *across* the fleet, combining
driving-habit telematics with individual-preference signals.

Mix of classic statistics (z-score, IQR) so the demo produces stable,
explainable output without heavy ML dependencies. The interface stays
model-agnostic so a swap-in of IsolationForest / LOF is trivial.
"""
from __future__ import annotations
import statistics
from dataclasses import dataclass, field
from typing import Any, Dict, List

from data.synthetic_data import fleet, telematics, customers


@dataclass
class DriverPattern:
    vehicle_id: str
    customer_id: str
    driving_style: str         # "calm" | "balanced" | "aggressive"
    risk_score: float          # 0-1
    anomalies: List[Dict[str, Any]] = field(default_factory=list)
    preference_alignment: Dict[str, Any] = field(default_factory=dict)


def _style(avg_speed: float, harsh_per_trip: float, brakes_per_trip: float) -> str:
    score = max(0, avg_speed - 60) * 0.8 + harsh_per_trip * 10 + brakes_per_trip * 8
    if score > 30:
        return "aggressive"
    if score > 14:
        return "balanced"
    return "calm"


def _risk(avg_speed: float, harsh_per_trip: float, brakes_per_trip: float,
          night_pct: float) -> float:
    """Normalised 0-1 composite risk using per-trip rates."""
    raw = (max(0, avg_speed - 75)) * 1.2 + harsh_per_trip * 12 + \
          brakes_per_trip * 9 + night_pct * 25
    return round(min(1.0, raw / 50.0), 2)


def analyse_vehicle(vehicle_id: str) -> DriverPattern:
    veh = fleet().get(vehicle_id, {})
    rows = telematics(vehicle_id)
    if not rows:
        return DriverPattern(vehicle_id, veh.get("owner_id", "?"), "unknown", 0.0)

    speeds = [r["avg_speed"] for r in rows]
    mu, sigma = statistics.mean(speeds), statistics.pstdev(speeds) or 1.0
    harsh_total = sum(r["harsh_accel"] for r in rows)
    brakes_total = sum(r["hard_brakes"] for r in rows)
    harsh_pt = harsh_total / len(rows)
    brakes_pt = brakes_total / len(rows)
    night_pct = sum(r["night"] for r in rows) / len(rows)

    anomalies = []
    for r in rows:
        z = (r["avg_speed"] - mu) / sigma
        if abs(z) > 1.8:
            anomalies.append({"trip": r["trip_id"], "metric": "avg_speed",
                              "z_score": round(z, 2)})
    if harsh_pt > 2.0:
        anomalies.append({"metric": "harsh_acceleration_rate",
                          "value": round(harsh_pt, 2),
                          "note": "per-trip rate well above fleet norm"})
    if night_pct > 0.35:
        anomalies.append({"metric": "night_driving_share", "value": round(night_pct, 2),
                          "note": "elevated night driving"})

    # Preference alignment
    cust = customers().get(veh.get("owner_id", ""), {})
    annual_pref = cust.get("annual_km_pref", 0)
    observed_annual = sum(r["distance_km"] for r in rows) * (365 / 30)  # rough
    alignment = {
        "customer_id": veh.get("owner_id"),
        "annual_km_preferred": annual_pref,
        "annual_km_observed_est": round(observed_annual, 0),
        "over_preference_pct": round(
            ((observed_annual - annual_pref) / annual_pref * 100) if annual_pref else 0.0, 1),
        "service_pref": cust.get("service_pref"),
        "price_sensitivity": cust.get("price_sensitivity"),
    }

    return DriverPattern(
        vehicle_id=vehicle_id,
        customer_id=veh.get("owner_id", "?"),
        driving_style=_style(mu, harsh_pt, brakes_pt),
        risk_score=_risk(mu, harsh_pt, brakes_pt, night_pct),
        anomalies=anomalies,
        preference_alignment=alignment,
    )


def fleet_scan() -> List[DriverPattern]:
    return [analyse_vehicle(vid) for vid in fleet().keys()]


def flag_outliers(patterns: List[DriverPattern], threshold: float = 0.55) -> List[DriverPattern]:
    return [p for p in patterns if p.risk_score >= threshold or p.anomalies]
