"""Synthetic fleet, telematics, supplier, customer and market data."""
from __future__ import annotations
import random
from functools import lru_cache
from typing import Any, Dict, List

random.seed(7)

_FLEET = {
    "VIN-001": {"model": "Sedan-A", "year": 2022, "mileage_km": 78_500,
                "owner_id": "C-100", "lease_end": "2026-08-01"},
    "VIN-002": {"model": "SUV-B",   "year": 2021, "mileage_km": 112_300,
                "owner_id": "C-101", "lease_end": "2026-05-15"},
    "VIN-003": {"model": "EV-C",    "year": 2024, "mileage_km": 22_900,
                "owner_id": "C-102", "lease_end": "2027-09-30"},
    "VIN-004": {"model": "Truck-D", "year": 2020, "mileage_km": 168_400,
                "owner_id": "C-103", "lease_end": "2026-04-30"},
}


_CUSTOMERS = {
    "C-100": {"name": "Alex Tan", "preferred_segment": "sedan",
              "annual_km_pref": 18_000, "channel": "email", "loyalty_years": 4,
              "service_pref": "weekend", "price_sensitivity": "medium"},
    "C-101": {"name": "Priya Rao", "preferred_segment": "suv",
              "annual_km_pref": 24_000, "channel": "sms", "loyalty_years": 2,
              "service_pref": "weekday-evening", "price_sensitivity": "low"},
    "C-102": {"name": "Jordan Lee", "preferred_segment": "ev",
              "annual_km_pref": 12_000, "channel": "app", "loyalty_years": 1,
              "service_pref": "mobile-service", "price_sensitivity": "high"},
    "C-103": {"name": "Sam O'Neill", "preferred_segment": "truck",
              "annual_km_pref": 40_000, "channel": "phone", "loyalty_years": 7,
              "service_pref": "weekday-morning", "price_sensitivity": "low"},
}


_SUPPLIERS = [
    {"name": "AutoParts Co",     "lead_time": 3, "parts": ["brake_pad", "oil_filter", "battery"],
     "price": {"brake_pad": 42, "oil_filter": 12, "battery": 180}},
    {"name": "GlobalGear",       "lead_time": 5, "parts": ["brake_pad", "tire", "wiper"],
     "price": {"brake_pad": 38, "tire": 110, "wiper": 22}},
    {"name": "EVSpecialists",    "lead_time": 7, "parts": ["battery", "ev_module", "charger"],
     "price": {"battery": 1450, "ev_module": 920, "charger": 380}},
    {"name": "FastFit Distributors", "lead_time": 2, "parts": ["oil_filter", "wiper", "tire"],
     "price": {"oil_filter": 14, "wiper": 19, "tire": 118}},
]


_MARKET_PRICES = {
    "Sedan-A": [{"competitor": "AlphaMotors", "price": 19500},
                {"competitor": "BetaAuto",     "price": 18900},
                {"competitor": "GammaCars",    "price": 20100}],
    "SUV-B":   [{"competitor": "AlphaMotors", "price": 28400},
                {"competitor": "DeltaWheels",  "price": 27900}],
    "EV-C":    [{"competitor": "ElectricNow", "price": 41500},
                {"competitor": "VoltDrive",    "price": 42250}],
    "Truck-D": [{"competitor": "HaulPro",     "price": 33200},
                {"competitor": "BigRig",       "price": 34800}],
}


_AUCTION = {
    "Sedan-A": [{"sold_for": 11200}, {"sold_for": 11800}, {"sold_for": 10900}, {"sold_for": 12100}],
    "SUV-B":   [{"sold_for": 17800}, {"sold_for": 18500}, {"sold_for": 17200}],
    "EV-C":    [{"sold_for": 31200}, {"sold_for": 32400}],
    "Truck-D": [{"sold_for": 19800}, {"sold_for": 20400}, {"sold_for": 19100}, {"sold_for": 21000}],
}


def _make_telematics(vehicle_id: str, n_trips: int = 30) -> List[Dict[str, Any]]:
    rng = random.Random(hash(vehicle_id) & 0xFFFFFFFF)
    rows = []
    # Inject some anomalies for VIN-002 and VIN-004
    aggressive = vehicle_id in ("VIN-002", "VIN-004")
    for i in range(n_trips):
        base = rng.gauss(72 if not aggressive else 92, 8)
        rows.append({
            "trip_id": f"{vehicle_id}-T{i:03d}",
            "avg_speed": round(max(20, base), 1),
            "max_speed": round(base + rng.uniform(10, 35), 1),
            "hard_brakes": rng.randint(0, 2 if not aggressive else 5),
            "harsh_accel": rng.randint(0, 1 if not aggressive else 4),
            "night": 1 if rng.random() < (0.15 if not aggressive else 0.45) else 0,
            "distance_km": round(rng.uniform(8, 80), 1),
        })
    return rows


@lru_cache(maxsize=1)
def fleet() -> Dict[str, Dict[str, Any]]:
    return _FLEET


@lru_cache(maxsize=1)
def customers() -> Dict[str, Dict[str, Any]]:
    return _CUSTOMERS


@lru_cache(maxsize=1)
def suppliers() -> List[Dict[str, Any]]:
    return _SUPPLIERS


def market_prices(model: str) -> List[Dict[str, Any]]:
    return _MARKET_PRICES.get(model, [])


def auction_history(model: str) -> List[Dict[str, Any]]:
    return _AUCTION.get(model, [])


@lru_cache(maxsize=8)
def telematics(vehicle_id: str) -> List[Dict[str, Any]]:
    if vehicle_id not in _FLEET:
        return []
    return _make_telematics(vehicle_id)
