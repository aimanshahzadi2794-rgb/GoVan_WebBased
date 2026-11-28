import re
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload, selectinload

from .. import models, schemas
from ..database import get_db
from ..deps import (
    ensure_organization_access,
    is_platform_admin,
    log_activity,
    require_organization_manager,
    scope_organization_query,
    get_current_user,
)
from ..routing import route_metrics


router = APIRouter(prefix="/routes", tags=["routes"])


def _ensure_organization_exists(db: Session, organization_id: int | None):
    if organization_id is not None and db.get(models.Organization, organization_id) is None:
        raise HTTPException(status_code=404, detail="Organization not found")


def _enrich(route: models.Route, confirmed_bookings: int = 0) -> models.Route:
    """
    Calculate and attach route distance and estimated duration.
    Use road-network metrics from a configured OSRM-compatible service,
    falling back to Haversine distance with an explicit source label.
    """
    detail = route.dataset_detail
    if detail is not None:
        # Dataset route estimates are static source data, never live traffic.
        distance = detail.distance_km
        duration = detail.estimated_duration_minutes
        # Preserve the legacy geometry coordinate order [latitude, longitude].
        geometry = [
            [point["latitude"], point["longitude"]]
            for point in _parse_wkt_linestring(detail.geometry_wkt)
        ]
        source = detail.data_source
        routing_duration = detail.estimated_duration_minutes
        traffic_scenario = None
    else:
        distance, duration, geometry, source, routing_duration, traffic_scenario = route_metrics(route.stops)
    route.distance_km = distance
    route.estimated_duration_min = duration
    route.geometry = geometry
    route.routing_source = source
    route.routing_duration_min = routing_duration
    route.traffic_scenario = traffic_scenario
    route.vehicle_capacity = route.vehicle.capacity if route.vehicle else None
    route.confirmed_bookings = confirmed_bookings
    route.seats_left = (
        max(route.vehicle.capacity - confirmed_bookings, 0)
        if route.vehicle
        else None
    )

    return route


def _parse_wkt_linestring(wkt: str):
    """Return WGS84 points as [{longitude, latitude}, ...] from route WKT."""
    match = re.fullmatch(r"\s*LINESTRING\s*\((.*)\)\s*", wkt, flags=re.IGNORECASE)
    if not match:
        return []
    points = []
    try:
        for item in match.group(1).split(","):
            longitude, latitude, *_ = (float(v) for v in item.strip().split())
            if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
                return []
            points.append({"longitude": longitude, "latitude": latitude})
    except (ValueError, TypeError):
        return []
    return points


def _route_response(route: models.Route, confirmed_bookings: int = 0):
    _enrich(route, confirmed_bookings)
    detail = route.dataset_detail
    stops = []
    for stop in route.stops:
        stop_detail = stop.dataset_detail if route.is_synthetic else None
        stops.append({
            "id": stop.id, "name": stop.name, "lat": stop.lat, "lng": stop.lng, "sequence": stop.sequence,
            "estimated_arrival_time": stop_detail.estimated_arrival_time if stop_detail else None,
            "estimated_departure_time": stop_detail.estimated_departure_time if stop_detail else None,
            "is_simulated": bool(stop_detail and route.is_synthetic),
            "simulated_boarding_count": stop_detail.simulated_boarding_count if stop_detail else None,
            "simulated_dropoff_count": stop_detail.simulated_dropoff_count if stop_detail else None,
            "data_source": stop_detail.data_source if stop_detail else None,
        })
    return {
        "id": route.id, "name": route.name, "stops": stops,
        "pickup_time": route.pickup_time, "drop_time": route.drop_time,
        "vehicle_id": route.vehicle_id, "days_of_week": route.days_of_week or [],
        "valid_from": route.valid_from, "valid_to": route.valid_to,
        "organization_id": route.organization_id,
        "vehicle_capacity": route.vehicle.capacity if route.vehicle else None,
        "confirmed_bookings": confirmed_bookings, "seats_left": route.seats_left,
        "distance_km": route.distance_km, "estimated_duration_min": route.estimated_duration_min,
        "geometry": route.geometry, "routing_source": route.routing_source,
        "routing_duration_min": route.routing_duration_min, "traffic_scenario": route.traffic_scenario,
        "route_geometry_wgs84": _parse_wkt_linestring(detail.geometry_wkt) if detail else [],
        "route_geometry_source": detail.data_source if detail else None,
        "route_geometry_crs": "EPSG:4326",
        "route_status": detail.route_status if detail else None,
        "trip_class": detail.trip_class if detail else None,
        "route_data_source": detail.data_source if detail else None,
        "is_synthetic": route.is_synthetic,
    }


def _confirmed_booking_counts(db: Session, route_ids: list[int]):
    if not route_ids:
        return {}
    return dict(db.query(models.Booking.route_id, func.count(models.Booking.id)).filter(
        models.Booking.route_id.in_(route_ids),
        models.Booking.status == "confirmed",
        (models.Booking.is_synthetic.is_(False))
        | ((models.Booking.trip_id.is_not(None)) & (models.Booking.service_date.is_not(None))),
    ).group_by(models.Booking.route_id).all())


@router.get("/", response_model=List[schemas.RouteOut], summary="List routes")
def list_routes(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    routes = scope_organization_query(db.query(models.Route), models.Route, user).options(
        joinedload(models.Route.vehicle),
        joinedload(models.Route.dataset_detail),
        selectinload(models.Route.stops).joinedload(models.Stop.dataset_detail),
    ).order_by(models.Route.id).offset(offset).limit(limit).all()
    confirmed_counts = _confirmed_booking_counts(db, [route.id for route in routes])
    return [
        _route_response(route, confirmed_counts.get(route.id, 0))
        for route in routes
    ]


@router.get("/{route_id}", response_model=schemas.RouteOut, summary="Get route and stops")
def get_route(
    route_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    route = scope_organization_query(db.query(models.Route), models.Route, user).filter(
        models.Route.id == route_id
    ).options(
        joinedload(models.Route.vehicle), joinedload(models.Route.dataset_detail),
        selectinload(models.Route.stops).joinedload(models.Stop.dataset_detail),
    ).first()
    if route is None:
        raise HTTPException(status_code=404, detail="Route not found")
    return _route_response(route, _confirmed_booking_counts(db, [route.id]).get(route.id, 0))


@router.post("/", response_model=schemas.RouteOut, status_code=201)
def create_route(
    payload: schemas.RouteCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_organization_manager()),
):
    organization_id = payload.organization_id
    if not is_platform_admin(admin):
        if admin.organization_id is None:
            raise HTTPException(status_code=403, detail="An organization must be assigned to this account")
        if organization_id is None:
            organization_id = admin.organization_id
    _ensure_organization_exists(db, organization_id)
    ensure_organization_access(admin, organization_id)
    if payload.vehicle_id is not None:
        vehicle = db.get(models.Vehicle, payload.vehicle_id)
        if not vehicle:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        if vehicle.organization_id != organization_id:
            raise HTTPException(status_code=400, detail="Route and vehicle must belong to the same organization")
    route = models.Route(
        name=payload.name,
        pickup_time=payload.pickup_time,
        drop_time=payload.drop_time,
        vehicle_id=payload.vehicle_id,
        days_of_week=payload.days_of_week,
        valid_from=payload.valid_from,
        valid_to=payload.valid_to,
        organization_id=organization_id,
    )
    db.add(route)
    db.flush()  # assigns route.id without committing yet

    for stop_data in payload.stops:
        db.add(models.Stop(route_id=route.id, **stop_data.model_dump()))

    db.commit()
    db.refresh(route)
    log_activity(
        db, admin, "route.created", "route", route.id,
        organization_id=route.organization_id, details={"name": route.name},
    )
    db.commit()

    return _enrich(route)


def _ensure_route_editable(db: Session, route: models.Route):
    active_trip = db.query(models.Trip.id).filter(
        models.Trip.route_id == route.id,
        models.Trip.status == "active",
    ).first()
    if active_trip:
        raise HTTPException(status_code=409, detail="Cannot edit or delete a route with an in-progress trip")


@router.patch("/{route_id}", response_model=schemas.RouteOut)
def update_route(
    route_id: int,
    payload: schemas.RouteUpdate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_organization_manager()),
):
    route = db.get(models.Route, route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    ensure_organization_access(admin, route.organization_id)
    _ensure_route_editable(db, route)

    updates = payload.model_dump(exclude_unset=True)
    if "organization_id" in updates:
        _ensure_organization_exists(db, updates["organization_id"])
        ensure_organization_access(admin, updates["organization_id"])
    valid_from = updates.get("valid_from", route.valid_from)
    valid_to = updates.get("valid_to", route.valid_to)
    if valid_from and valid_to and valid_from > valid_to:
        raise HTTPException(status_code=400, detail="valid_from must be on or before valid_to")

    stop_payloads = updates.pop("stops", None)
    effective_organization_id = updates.get("organization_id", route.organization_id)
    effective_vehicle_id = updates.get("vehicle_id", route.vehicle_id)
    if effective_vehicle_id is not None:
        vehicle = db.get(models.Vehicle, effective_vehicle_id)
        if not vehicle:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        if vehicle.organization_id != effective_organization_id:
            raise HTTPException(status_code=400, detail="Route and vehicle must belong to the same organization")
    for field, value in updates.items():
        setattr(route, field, value)

    if stop_payloads is not None:
        route.stops.clear()
        route.stops.extend(
            models.Stop(**stop_data) for stop_data in stop_payloads
        )

    db.commit()
    db.refresh(route)
    log_activity(
        db, admin, "route.updated", "route", route.id,
        organization_id=route.organization_id,
        details={"changed_fields": sorted(updates)},
    )
    db.commit()
    return _enrich(route)


@router.delete("/{route_id}", status_code=204)
def delete_route(
    route_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_organization_manager()),
):
    route = db.get(models.Route, route_id)

    if not route:
        raise HTTPException(
            status_code=404,
            detail="Route not found",
        )
    ensure_organization_access(admin, route.organization_id)

    _ensure_route_editable(db, route)
    log_activity(
        db, admin, "route.deleted", "route", route.id,
        organization_id=route.organization_id, details={"name": route.name},
    )
    db.delete(route)
    db.commit()

    return None
