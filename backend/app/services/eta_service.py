"""Honest delivery ETA estimator with configurable speed/buffer and city-centre fallback."""

from __future__ import annotations

import math
from dataclasses import dataclass

# Configurable delivery assumptions (documented in docs/PHASE_04_COMMERCE_API.md)
DEFAULT_AVG_SPEED_KMH: float = 22.0
DEFAULT_HANDOFF_BUFFER_MINUTES: int = 5
DEFAULT_CITY_CENTRE_TRAVEL_MINUTES: int = 15

# Documented city-centre coordinates for the six dataset cities
CITY_CENTRES: dict[str, tuple[float, float]] = {
    "Bengaluru": (12.9716, 77.5946),
    "Chennai": (13.0827, 80.2707),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Mumbai": (19.0760, 72.8777),
    "Pune": (18.5204, 73.8567),
}


@dataclass(frozen=True)
class EtaEstimate:
    prep_minutes: int
    travel_minutes: int
    buffer_minutes: int
    total_eta_minutes: int
    distance_km: float | None
    eta_is_estimated: bool
    coordinate_source: str


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS-84 points."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return r * c


def estimate_delivery_eta(
    *,
    restaurant_lat: float,
    restaurant_lng: float,
    city: str,
    prep_minutes: int,
    customer_lat: float | None = None,
    customer_lng: float | None = None,
    avg_speed_kmh: float = DEFAULT_AVG_SPEED_KMH,
    buffer_minutes: int = DEFAULT_HANDOFF_BUFFER_MINUTES,
) -> EtaEstimate:
    """Estimate delivery ETA honestly.

    - Uses customer coordinates only when BOTH ``customer_lat`` and ``customer_lng``
      are supplied (``eta_is_estimated=False``).
    - Otherwise falls back to the documented city-centre coordinate
      (``eta_is_estimated=True``).
    """
    safe_prep = max(1, int(prep_minutes))
    safe_speed = max(1.0, float(avg_speed_kmh))
    safe_buffer = max(0, int(buffer_minutes))

    if customer_lat is not None and customer_lng is not None:
        dist = haversine_km(restaurant_lat, restaurant_lng, customer_lat, customer_lng)
        travel = max(5, math.ceil((dist / safe_speed) * 60.0))
        return EtaEstimate(
            prep_minutes=safe_prep,
            travel_minutes=travel,
            buffer_minutes=safe_buffer,
            total_eta_minutes=safe_prep + travel + safe_buffer,
            distance_km=round(dist, 2),
            eta_is_estimated=False,
            coordinate_source="customer_coordinates",
        )

    centre = CITY_CENTRES.get(city)
    if centre is not None:
        dist = haversine_km(restaurant_lat, restaurant_lng, centre[0], centre[1])
        travel = max(5, math.ceil((dist / safe_speed) * 60.0))
        return EtaEstimate(
            prep_minutes=safe_prep,
            travel_minutes=travel,
            buffer_minutes=safe_buffer,
            total_eta_minutes=safe_prep + travel + safe_buffer,
            distance_km=round(dist, 2),
            eta_is_estimated=True,
            coordinate_source="city_centre_fallback",
        )

    return EtaEstimate(
        prep_minutes=safe_prep,
        travel_minutes=DEFAULT_CITY_CENTRE_TRAVEL_MINUTES,
        buffer_minutes=safe_buffer,
        total_eta_minutes=safe_prep + DEFAULT_CITY_CENTRE_TRAVEL_MINUTES + safe_buffer,
        distance_km=None,
        eta_is_estimated=True,
        coordinate_source="default_fallback",
    )
