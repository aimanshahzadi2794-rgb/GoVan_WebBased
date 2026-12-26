"""Public search of organization routes by ordered pickup and drop-off stops."""
from datetime import date, timedelta
from functools import lru_cache
from math import asin, cos, radians, sin, sqrt
from threading import Lock
from time import monotonic, sleep
from types import SimpleNamespace

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload, selectinload

from ..database import get_db
from ..models import Organization, Route

router = APIRouter(prefix="/route-discovery", tags=["route discovery"])
NEARBY_KM = 2.0
_geocoder_lock = Lock()
_last_lookup = 0.0


@lru_cache(maxsize=256)
def locate_place(name: str):
    """Look up places absent from the route stops using the map provider."""
    global _last_lookup
    with _geocoder_lock:
        sleep(max(0, 1 - (monotonic() - _last_lookup)))
        try:
            _last_lookup = monotonic()
            response = httpx.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": name, "format": "json", "limit": 1},
                headers={"User-Agent": "GoVan-FYP/1.0 (admin@govan.dev)"}, timeout=5.0,
            )
            response.raise_for_status()
            rows = response.json()
            return SimpleNamespace(lat=float(rows[0]["lat"]), lng=float(rows[0]["lon"])) if rows else None
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            raise HTTPException(503, "Location lookup is temporarily unavailable. Try a named route stop.")


def normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def distance_km(a, b) -> float:
    lat1, lat2 = radians(a.lat), radians(b.lat)
    delta_lat, delta_lng = lat2 - lat1, radians(b.lng - a.lng)
    h = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lng / 2) ** 2
    return 6371 * 2 * asin(min(1, sqrt(h)))


def matching_stops(stops, query, references):
    result = []
    for stop in stops:
        name = normalized(stop.name)
        if query in name or (len(name) >= 3 and name in query):
            result.append((stop, 0.0, "name"))
        elif references:
            distance = min(distance_km(stop, reference) for reference in references)
            if distance <= NEARBY_KM:
                result.append((stop, distance, "nearby"))
    return result


def schedule_conflict(route, today):
    """Whether the remaining date range contains no selected operating day."""
    days = route.days_of_week or []
    if not days or route.valid_to is None:
        return False
    start = max(today, route.valid_from or today)
    remaining = (route.valid_to - start).days
    return remaining < 0 or not any(
        (start + timedelta(days=offset)).weekday() in days
        for offset in range(min(remaining + 1, 7))
    )


@router.get("")
def search_routes(
    pickup: str = Query(..., min_length=2, max_length=160),
    dropoff: str = Query(..., min_length=2, max_length=160),
    db: Session = Depends(get_db),
):
    pickup, dropoff = normalized(pickup), normalized(dropoff)
    if len(pickup) < 2 or len(dropoff) < 2:
        return []
    today = date.today()
    routes = (db.query(Route).join(Organization)
              .filter(Organization.is_active.is_(True), Organization.verification_status == "approved",
                      or_(Route.valid_to.is_(None), Route.valid_to >= today))
              .options(joinedload(Route.organization), selectinload(Route.stops))
              .order_by(Route.id).all())
    all_stops = [stop for route in routes for stop in route.stops]
    # A named stop supplies coordinates for matching other nearby stops.
    pickup_refs = [s for s in all_stops if pickup in normalized(s.name)]
    dropoff_refs = [s for s in all_stops if dropoff in normalized(s.name)]
    if not routes:
        return []
    if not pickup_refs:
        place = locate_place(pickup)
        if not place:
            raise HTTPException(422, "Pickup location could not be found. Include the city name.")
        pickup_refs = [place]
    if not dropoff_refs:
        place = locate_place(dropoff)
        if not place:
            raise HTTPException(422, "Drop-off location could not be found. Include the city name.")
        dropoff_refs = [place]
    results = []
    for route in routes:
        starts = matching_stops(route.stops, pickup, pickup_refs)
        ends = matching_stops(route.stops, dropoff, dropoff_refs)
        pairs = [(a, b) for a in starts for b in ends if a[0].sequence < b[0].sequence]
        if not pairs:
            continue
        start, end = min(pairs, key=lambda pair: (sum(x[1] for x in pair),
                            sum(x[2] == "nearby" for x in pair), pair[0][0].sequence))
        results.append({"route_id": route.id, "route_name": route.name,
                        "organization_id": route.organization_id,
                        "organization_name": route.organization.name,
                        "pickup_stop": start[0].name, "dropoff_stop": end[0].name,
                        "pickup_match": start[2], "dropoff_match": end[2],
                        "pickup_distance_km": round(start[1], 2),
                        "dropoff_distance_km": round(end[1], 2),
                        "valid_from": route.valid_from, "valid_to": route.valid_to,
                        "upcoming": bool(route.valid_from and route.valid_from > today),
                        "schedule_conflict": schedule_conflict(route, today),
                        "pickup_time": route.pickup_time, "drop_time": route.drop_time})
    return sorted(results, key=lambda r: (r["pickup_distance_km"] + r["dropoff_distance_km"],
                                          r["organization_name"], r["route_name"]))
