from datetime import datetime, timezone
import os
from statistics import median
from types import SimpleNamespace
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, or_, text
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..database import get_db
from ..deps import (
    ensure_organization_access,
    log_activity,
    require_organization_manager,
    require_role,
    get_current_user,
)
from ..geo import haversine_distance_km
from ..routing import route_metrics
from ..notification_service import (
    notify_if_trip_delayed,
    notify_passenger_and_guardians,
    notify_trip_audience,
)

router = APIRouter(prefix="/trips", tags=["trips"])
STOP_RADIUS_KM = 0.05


def _utc_timestamp(value):
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _trip_response(trip: models.Trip):
    detail = trip.dataset_detail
    label = trip.label
    return {
        "id": trip.id, "route_id": trip.route_id, "driver_id": trip.driver_id,
        "service_date": trip.service_date,
        "status": trip.status, "created_at": trip.created_at,
        "started_at": trip.started_at, "ended_at": trip.ended_at,
        "last_lat": trip.last_lat, "last_lng": trip.last_lng,
        "last_accuracy": trip.last_accuracy, "last_location_at": _utc_timestamp(trip.last_location_at),
        "is_simulated": trip.is_simulated,
        "scheduled_start_at": detail.scheduled_start_at if detail else None,
        "simulated_actual_start_at": detail.simulated_actual_start_at if detail else None,
        "simulated_actual_arrival_at": detail.simulated_actual_arrival_at if detail else None,
        "simulation_data_source": detail.data_source if detail else None,
        "label_duration_minutes": label.duration_minutes if label else None,
        "label_delay_minutes": label.delay_minutes if label else None,
        "label_route_distance_km": label.route_distance_km if label else None,
        "label_peak_period": label.peak_period if label else None,
        "label_day_of_week": label.day_of_week if label else None,
    }


def _recurring_manifest(trip, db, passenger_ids=None):
    if not trip.service_date or not trip.route.vehicle_id or trip.is_simulated:
        return []
    # Free-text requests match only unambiguous, ordered named stops on a single
    # non-simulated vehicle run for that date. Never infer an assignment from GPS.
    peers = db.query(models.Trip.id).join(models.Route).filter(
        models.Route.vehicle_id == trip.route.vehicle_id,
        models.Trip.service_date == trip.service_date,
        models.Trip.is_simulated.is_(False),
    ).limit(2).all()
    if len(peers) != 1:
        return []
    listing = models.ProviderServiceListing
    arrangement = models.TransportArrangement
    query = db.query(arrangement, listing, models.User).join(
        listing, listing.id == arrangement.listing_id
    ).join(models.User, models.User.id == arrangement.passenger_id).filter(
        arrangement.status == "accepted", arrangement.start_date <= trip.service_date,
        listing.vehicle_id == trip.route.vehicle_id,
        models.User.is_active.is_(True), models.User.role == models.UserRole.passenger,
    )
    if trip.route.organization_id is None:
        query = query.filter(listing.owner_user_id == trip.driver_id)
    else:
        query = query.filter(listing.organization_id == trip.route.organization_id)
    if passenger_ids is not None:
        query = query.filter(arrangement.passenger_id.in_(passenger_ids))
    weekday = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[trip.service_date.weekday()]
    result = []
    for row, offer, passenger in query:
        if weekday not in offer.service_days.split(","):
            continue
        pickup = [stop for stop in trip.route.stops if stop.name.strip().casefold() == row.pickup.strip().casefold()]
        drop = [stop for stop in trip.route.stops if stop.name.strip().casefold() == row.destination.strip().casefold()]
        if len(pickup) == len(drop) == 1 and pickup[0].sequence < drop[0].sequence:
            result.append(SimpleNamespace(passenger_id=passenger.id, passenger=passenger,
                boarding_stop=pickup[0], boarding_stop_id=pickup[0].id, dropoff_stop_id=drop[0].id))
    return result


def _manifest(trip, db):
    rows = db.query(models.Booking).filter(
        models.Booking.trip_id == trip.id, models.Booking.service_date == trip.service_date,
        models.Booking.status.in_(["confirmed", "completed"]),
        models.Booking.is_synthetic.is_(False),
    ).order_by(models.Booking.id).all() if trip.service_date else []
    return {row.passenger_id: row for row in [*_recurring_manifest(trip, db), *rows]}


def _ensure_trip_read_access(trip: models.Trip, user: models.User, db: Session):
    if user.role == models.UserRole.super_admin:
        return
    if user.role in {models.UserRole.organization_admin, models.UserRole.fleet_manager}:
        ensure_organization_access(user, trip.route.organization_id)
        return
    if user.role == models.UserRole.driver:
        if trip.driver_id != user.id:
            raise HTTPException(status_code=404, detail="Trip not found")
        return
    if user.role not in {models.UserRole.guardian, models.UserRole.passenger}:
        raise HTTPException(status_code=403, detail="Role is not permitted to view trip history")
    if trip.service_date is None:
        raise HTTPException(status_code=404, detail="Trip not found")

    if user.role == models.UserRole.guardian:
        student_ids = db.query(models.GuardianLink.passenger_id).join(
            models.User, models.User.id == models.GuardianLink.passenger_id
        ).filter(
            models.GuardianLink.guardian_id == user.id,
            models.User.role == models.UserRole.passenger,
            models.User.is_active.is_(True),
            models.User.organization_id == user.organization_id,
        )
    else:
        student_ids = db.query(models.User.id).filter(models.User.id == user.id)

    allocated_booking = db.query(models.Booking.id).filter(
        models.Booking.passenger_id.in_(student_ids),
        models.Booking.trip_id == trip.id,
        models.Booking.service_date == trip.service_date,
        models.Booking.status.in_(["confirmed", "completed"]),
    ).first()
    if allocated_booking is None and not _recurring_manifest(trip, db, student_ids):
        raise HTTPException(status_code=404, detail="Trip not found")


@router.get("/", response_model=List[schemas.TripOut], summary="List authorized trips")
def list_trips(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), user: models.User = Depends(get_current_user),
):
    """Admins see every trip. Drivers see only their own. Passenger and
    Guardian trip records require an allocated booking for the exact run/date."""
    q = db.query(models.Trip).options(
        joinedload(models.Trip.dataset_detail), joinedload(models.Trip.label)
    )
    if user.role == models.UserRole.driver:
        q = q.filter(models.Trip.driver_id == user.id)
    elif user.role == models.UserRole.passenger:
        assigned_trip_ids = db.query(models.Booking.trip_id).filter(
            models.Booking.passenger_id == user.id,
            models.Booking.trip_id == models.Trip.id,
            models.Booking.trip_id.is_not(None),
            models.Booking.service_date.is_not(None),
            models.Booking.service_date == models.Trip.service_date,
            models.Booking.status.in_(["confirmed", "completed"]),
        )
        q = q.join(models.Route).filter(
            models.Route.organization_id == user.organization_id,
            models.Trip.id.in_(assigned_trip_ids),
            models.Trip.service_date.is_not(None),
        )
    elif user.role == models.UserRole.guardian:
        linked_ids = db.query(models.GuardianLink.passenger_id).join(
            models.User, models.User.id == models.GuardianLink.passenger_id
        ).filter(
            models.GuardianLink.guardian_id == user.id,
            models.User.role == models.UserRole.passenger,
            models.User.is_active.is_(True),
            models.User.organization_id == user.organization_id,
        )
        assigned_trip_ids = db.query(models.Booking.trip_id).filter(
            models.Booking.passenger_id.in_(linked_ids),
            models.Booking.trip_id == models.Trip.id,
            models.Booking.trip_id.is_not(None),
            models.Booking.service_date.is_not(None),
            models.Booking.service_date == models.Trip.service_date,
            models.Booking.status.in_(["confirmed", "completed"]),
        )
        q = q.join(models.Route).filter(
            models.Route.organization_id == user.organization_id,
            models.Trip.id.in_(assigned_trip_ids),
            models.Trip.service_date.is_not(None),
        )
    elif user.role == models.UserRole.super_admin:
        pass
    elif user.role in {models.UserRole.organization_admin, models.UserRole.fleet_manager}:
        if user.organization_id is None:
            return []
        q = q.join(models.Route).filter(models.Route.organization_id == user.organization_id)
    else:
        raise HTTPException(status_code=403, detail="Role is not permitted to view trips")
    trips = q.order_by(models.Trip.id.desc()).offset(offset).limit(limit).all()
    return [_trip_response(trip) for trip in trips]


def _historical_route_speed(db, route):
    history = db.query(models.Trip.started_at, models.Trip.ended_at).filter(
        models.Trip.route_id == route.id, models.Trip.status == "completed",
        models.Trip.is_simulated.is_(False), models.Trip.started_at.is_not(None), models.Trip.ended_at.is_not(None),
    ).order_by(models.Trip.id.desc()).limit(20).all()
    stops = sorted(route.stops, key=lambda stop: stop.sequence)
    distance = sum(haversine_distance_km(a.lat, a.lng, b.lat, b.lng) for a, b in zip(stops, stops[1:]))
    if distance <= 0:
        return None
    speeds = [distance * 3600 / elapsed for start, end in history
              if (elapsed := (end - start).total_seconds()) >= 120]
    plausible = [speed for speed in speeds if 5 <= speed <= 90]
    return median(plausible) if len(plausible) >= 5 else None


@router.get(
    "/active-for-me",
    response_model=List[schemas.ActiveTripForPassengerOut],
)
def active_trips_for_passenger(
    passenger_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("passenger", "guardian")),
):
    if user.role == models.UserRole.passenger:
        if passenger_id is not None and passenger_id != user.id:
            raise HTTPException(status_code=403, detail="You can only view your own trips")
        passenger_ids = [user.id]
    else:
        linked_ids = {
            passenger_id_value
            for (passenger_id_value,) in db.query(models.GuardianLink.passenger_id)
            .join(models.User, models.User.id == models.GuardianLink.passenger_id)
            .filter(
                models.GuardianLink.guardian_id == user.id,
                models.User.role == models.UserRole.passenger,
                models.User.is_active.is_(True),
                models.User.organization_id == user.organization_id,
            ).all()
        }
        if passenger_id is not None:
            if passenger_id not in linked_ids:
                raise HTTPException(status_code=403, detail="Passenger is not linked to this guardian")
            passenger_ids = [passenger_id]
        else:
            passenger_ids = list(linked_ids)

    if not passenger_ids:
        return []

    rows = (
        db.query(models.Trip, models.Booking)
        .join(models.Route, models.Route.id == models.Trip.route_id)
        .join(
            models.Booking,
            and_(
                models.Booking.trip_id == models.Trip.id,
                models.Booking.service_date == models.Trip.service_date,
            ),
        )
        .options(
            joinedload(models.Trip.route).joinedload(models.Route.vehicle),
            joinedload(models.Trip.route).joinedload(models.Route.stops),
            joinedload(models.Trip.driver),
            joinedload(models.Booking.passenger),
            joinedload(models.Booking.boarding_stop),
        )
        .filter(
            models.Trip.status == "active",
            models.Trip.service_date.is_not(None),
            models.Route.organization_id == user.organization_id,
            models.Booking.status == "confirmed",
            models.Booking.service_date.is_not(None),
            models.Booking.is_synthetic.is_(False),
            models.Booking.passenger_id.in_(passenger_ids),
            models.Booking.passenger.has(
                and_(
                    models.User.is_active.is_(True),
                    models.User.role == models.UserRole.passenger,
                )
            ),
        )
        .order_by(models.Trip.id.desc(), models.Booking.id.desc())
        .all()
    )

    recurring_trips = db.query(models.Trip).filter(
        models.Trip.status == "active", models.Trip.service_date.is_not(None)
    ).order_by(models.Trip.id.desc()).all()
    rows.extend((trip, row) for trip in recurring_trips
                for row in _recurring_manifest(trip, db, passenger_ids))

    trip_ids = {trip.id for trip, _ in rows}
    events_by_trip = {}
    if trip_ids:
        events = db.query(models.TripStopEvent).filter(
            models.TripStopEvent.trip_id.in_(trip_ids)
        ).all()
        for event in events:
            events_by_trip.setdefault(event.trip_id, set()).add(event.stop_id)

    result = []
    seen_trip_passengers = set()
    speeds = {}
    for trip, booking in rows:
        trip_passenger_key = (trip.id, booking.passenger_id)
        if trip_passenger_key in seen_trip_passengers:
            continue
        seen_trip_passengers.add(trip_passenger_key)

        stops = list(trip.route.stops)
        stop_events = events_by_trip.get(trip.id, set())
        passed_sequence = max(
            (
                stop.sequence
                for stop in stops
                if stop.id in stop_events
            ),
            default=None,
        )
        next_stop = next(
            (
                stop for stop in stops
                if passed_sequence is None or stop.sequence > passed_sequence
            ),
            None,
        )
        boarding_stop = booking.boarding_stop or next_stop
        boarding_stop_reached = (
            booking.boarding_stop_id is not None
            and booking.boarding_stop_id in stop_events
        )
        eta_minutes = None
        eta_method = None
        if (
            boarding_stop is not None
            and not boarding_stop_reached
            and trip.last_lat is not None
            and trip.last_lng is not None
        ):
            if trip.route_id not in speeds:
                speeds[trip.route_id] = _historical_route_speed(db, trip.route)
            speed = speeds[trip.route_id]
            if speed is not None:
                distance = haversine_distance_km(trip.last_lat, trip.last_lng, boarding_stop.lat, boarding_stop.lng)
                eta_minutes = round(60 * distance / speed)
                eta_method = "historical median speed estimate"
            else:
                _, eta_minutes, _, _, _, _ = route_metrics([
                    SimpleNamespace(lat=trip.last_lat, lng=trip.last_lng),
                    boarding_stop,
                ])
                eta_method = "routing estimate"


        result.append({
            "id": trip.id,
            "route_id": trip.route_id,
            "service_date": trip.service_date,
            "route_name": trip.route.name,
            "driver_id": trip.driver_id,
            "driver_name": trip.driver.name,
            "vehicle_plate": trip.route.vehicle.plate_number if trip.route.vehicle else None,
            "passenger_id": booking.passenger_id,
            "passenger_name": booking.passenger.name,
            "status": trip.status,
            "last_lat": trip.last_lat,
            "last_lng": trip.last_lng,
            "last_location_at": _utc_timestamp(trip.last_location_at),
            "boarding_stop_id": boarding_stop.id if boarding_stop else None,
            "boarding_stop_name": boarding_stop.name if boarding_stop else None,
            "next_stop_name": next_stop.name if next_stop else None,
            "eta_minutes": eta_minutes,
            "eta_method": eta_method,
            "is_simulated": trip.is_simulated,
            "stops": stops,
        })
    return result


@router.get("/{trip_id}", response_model=schemas.TripOut, summary="Get an authorized trip")
def get_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    trip = db.query(models.Trip).options(
        joinedload(models.Trip.route), joinedload(models.Trip.dataset_detail), joinedload(models.Trip.label)
    ).filter(models.Trip.id == trip_id).first()
    if trip is None:
        raise HTTPException(status_code=404, detail="Trip not found")
    _ensure_trip_read_access(trip, user, db)
    return _trip_response(trip)


@router.post("/", response_model=schemas.TripOut, status_code=201)
def create_trip(
    payload: schemas.TripCreate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_organization_manager()),
):
    route = db.get(models.Route, payload.route_id)
    driver = db.query(models.User).filter(
        models.User.id == payload.driver_id, models.User.role == models.UserRole.driver
    ).first()
    if not route or not driver:
        raise HTTPException(status_code=404, detail="Route or driver not found")
    ensure_organization_access(admin, route.organization_id)
    if driver.organization_id != route.organization_id:
        raise HTTPException(status_code=404, detail="Route or driver not found")
    if route.vehicle and route.vehicle.status != "active":
        raise HTTPException(status_code=400, detail="Route vehicle is not active")
    if route.vehicle and route.vehicle.compliance_status == "blocked":
        raise HTTPException(status_code=400, detail="Route vehicle is blocked by fleet compliance policy")
    trip = models.Trip(
        route_id=payload.route_id,
        driver_id=payload.driver_id,
        service_date=payload.service_date,
        status="scheduled",
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    log_activity(
        db, admin, "trip.scheduled", "trip", trip.id,
        organization_id=route.organization_id,
        details={"route_id": route.id, "driver_id": driver.id},
    )
    db.commit()
    return trip


def _get_own_trip(trip_id: int, driver: models.User, db: Session) -> models.Trip:
    trip = db.get(models.Trip, trip_id)
    if not trip or trip.driver_id != driver.id:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip


@router.post("/{trip_id}/start", response_model=schemas.TripOut)
def start_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    driver: models.User = Depends(require_role("driver")),
):
    trip = _get_own_trip(trip_id, driver, db)
    if trip.status != "scheduled":
        raise HTTPException(status_code=400, detail="Only scheduled trips can be started")
    started_at = datetime.now(timezone.utc)
    trip.status = "active"
    trip.started_at = started_at
    notify_trip_audience(
        db,
        trip,
        event_key=f"trip:{trip.id}:started",
        title="Trip started",
        message=f"{trip.route.name} has started.",
        event_type="trip_started",
    )
    notify_if_trip_delayed(db, trip, started_at)
    db.commit()
    db.refresh(trip)
    log_activity(
        db, driver, "trip.started", "trip", trip.id,
        organization_id=trip.route.organization_id,
        details={"route_id": trip.route_id},
    )
    db.commit()
    return trip


@router.post("/{trip_id}/location", response_model=schemas.TripOut)
def update_location(
    trip_id: int,
    payload: schemas.LocationUpdate,
    db: Session = Depends(get_db),
    driver: models.User = Depends(require_role("driver")),
):
    """The high-frequency endpoint from the architecture diagram's
    'Tracking' module -- kept as a plain REST call for the MVP; a
    production build would upgrade this path to WebSocket/MQTT."""
    trip = _get_own_trip(trip_id, driver, db)
    if trip.status != "active":
        raise HTTPException(status_code=400, detail="Trip is not active")
    recorded_at = datetime.now(timezone.utc)
    trip.last_lat = payload.lat
    trip.last_lng = payload.lng
    trip.last_accuracy = payload.accuracy
    trip.last_location_at = recorded_at
    db.add(models.TripLocation(
        trip_id=trip.id,
        lat=payload.lat,
        lng=payload.lng,
        recorded_at=recorded_at,
    ))

    notify_if_trip_delayed(db, trip, recorded_at)
    approaching_bookings = [row for row in _manifest(trip, db).values()
                             if row.boarding_stop_id is not None]
    boarding_stop_ids = {booking.boarding_stop_id for booking in approaching_bookings}
    for stop in trip.route.stops:
        if stop.id not in boarding_stop_ids:
            continue
        distance_km = haversine_distance_km(payload.lat, payload.lng, stop.lat, stop.lng)
        if distance_km <= 0.5:
            for booking in approaching_bookings:
                if booking.boarding_stop_id != stop.id:
                    continue
                notify_passenger_and_guardians(
                    db,
                    booking.passenger_id,
                    event_key=f"trip:{trip.id}:approaching:{stop.id}:passenger:{booking.passenger_id}",
                    title="Vehicle approaching your stop",
                    message=f"{trip.route.name} is within 500 m of {stop.name}.",
                    event_type="vehicle_approaching",
                    trip_id=trip.id,
                )

    from ..tracking_intelligence import route_offset_km
    offset = route_offset_km(payload.lat, payload.lng, trip.route.stops)
    try:
        threshold = max(0.05, float(os.getenv("GOVAN_ROUTE_DEVIATION_KM", "1.0")))
    except ValueError:
        threshold = 1.0
    if not trip.is_simulated and offset is not None and offset > threshold:
        recent = db.query(models.ActivityLog.id).filter_by(
            action="trip.route_deviation", entity_type="trip", entity_id=trip.id
        ).first()
        if not recent:
            log_activity(db, driver, "trip.route_deviation", "trip", trip.id,
                         organization_id=trip.route.organization_id, details={"offset_km": round(offset, 2)})
            from ..notification_service import notify_users
            managers = [uid for (uid,) in db.query(models.User.id).filter(
                models.User.is_active.is_(True), or_(
                    models.User.role == models.UserRole.super_admin,
                    and_(models.User.organization_id == trip.route.organization_id,
                         models.User.role.in_([models.UserRole.organization_admin, models.UserRole.fleet_manager])),
                )).all()]
            notify_users(db, managers, event_key=f"trip:{trip.id}:deviation",
                         title="Possible route deviation", message=f"{trip.route.name} moved outside its stop corridor.",
                         event_type="route_deviation", trip_id=trip.id)

    open_events = db.query(models.TripStopEvent).filter(
        models.TripStopEvent.trip_id == trip.id,
        models.TripStopEvent.departed_at.is_(None),
    ).all()
    open_events_by_stop = {event.stop_id: event for event in open_events}

    for stop in trip.route.stops:
        distance_km = haversine_distance_km(payload.lat, payload.lng, stop.lat, stop.lng)
        event = open_events_by_stop.get(stop.id)
        if distance_km <= STOP_RADIUS_KM and event is None:
            db.add(models.TripStopEvent(
                trip_id=trip.id,
                stop_id=stop.id,
                arrived_at=recorded_at,
            ))
        elif distance_km > STOP_RADIUS_KM and event is not None:
            event.departed_at = recorded_at

    db.commit()
    db.refresh(trip)
    return _trip_response(trip)


def _attendance_events(db, trip_id):
    return db.query(models.ActivityLog).filter(
        models.ActivityLog.entity_type == "trip_attendance",
        models.ActivityLog.entity_id == trip_id,
    ).order_by(models.ActivityLog.id).all()


@router.get("/{trip_id}/manifest")
def trip_manifest(trip_id: int, db: Session = Depends(get_db),
                  user: models.User = Depends(require_role("driver", "fleet_manager", "organization_admin", "super_admin"))):
    trip = db.get(models.Trip, trip_id)
    if not trip:
        raise HTTPException(404, "Trip not found")
    _ensure_trip_read_access(trip, user, db)
    states = {event.details["passenger_id"]: event.action for event in _attendance_events(db, trip_id)}
    return [{"passenger_id": row.passenger_id, "name": row.passenger.name,
             "pickup_stop_id": row.boarding_stop_id, "dropoff_stop_id": row.dropoff_stop_id,
             "attendance": states.get(row.passenger_id, "waiting")}
            for row in _manifest(trip, db).values()]


@router.post("/{trip_id}/attendance/{passenger_id}/{event}")
def mark_attendance(trip_id: int, passenger_id: int, event: str, db: Session = Depends(get_db),
                    driver: models.User = Depends(require_role("driver"))):
    if event not in {"picked_up", "dropped_off", "absent"}:
        raise HTTPException(422, "Invalid attendance event")
    if db.get_bind().dialect.name == "sqlite":
        db.rollback()
        db.execute(text("BEGIN IMMEDIATE"))
    trip = _get_own_trip(trip_id, driver, db)
    if trip.status != "active":
        raise HTTPException(409, "Trip is not active")
    if passenger_id not in _manifest(trip, db):
        raise HTTPException(404, "Passenger is not assigned to this trip")
    prior = [entry.action for entry in _attendance_events(db, trip_id)
             if entry.details["passenger_id"] == passenger_id]
    if prior and prior[-1] == event:
        return {"attendance": event}
    allowed = {"picked_up", "absent"} if not prior else (
        {"dropped_off"} if prior[-1] == "picked_up" else set())
    if event not in allowed:
        raise HTTPException(409, "Attendance transition is not permitted")
    log_activity(db, driver, event, "trip_attendance", trip_id,
                 organization_id=trip.route.organization_id, details={"passenger_id": passenger_id})
    if event != "absent":
        notify_passenger_and_guardians(
            db, passenger_id, event_key=f"trip:{trip_id}:attendance:{passenger_id}:{event}",
            title="Passenger picked up" if event == "picked_up" else "Passenger dropped off",
            message=f"Attendance recorded on {trip.route.name}.",
            event_type=event, trip_id=trip_id,
        )
    db.commit()
    return {"attendance": event}


@router.get("/{trip_id}/path", response_model=List[schemas.TripLocationOut], summary="Get a bounded trip GPS path")
def get_trip_path(
    trip_id: int,
    limit: int = Query(500, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    start_at: Optional[datetime] = Query(None),
    end_at: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    if start_at and end_at and start_at > end_at:
        raise HTTPException(status_code=422, detail="start_at must be before or equal to end_at")
    trip = db.query(models.Trip).options(
        joinedload(models.Trip.route), joinedload(models.Trip.dataset_detail)
    ).filter(models.Trip.id == trip_id).first()
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    _ensure_trip_read_access(trip, user, db)
    query = db.query(models.TripLocation).filter(models.TripLocation.trip_id == trip.id)
    if start_at is not None:
        query = query.filter(models.TripLocation.recorded_at >= start_at)
    if end_at is not None:
        query = query.filter(models.TripLocation.recorded_at <= end_at)
    points = query.order_by(models.TripLocation.recorded_at, models.TripLocation.id).offset(offset).limit(limit).all()
    detail = trip.dataset_detail
    return [{
        "id": point.id, "trip_id": point.trip_id, "lat": point.lat, "lng": point.lng,
        "recorded_at": point.recorded_at, "speed_kmh": point.speed_kmh,
        "heading": point.heading, "road_segment_id": point.road_segment_id,
        "distance_remaining_km": point.distance_remaining_km,
        "is_simulated": point.is_simulated or trip.is_simulated,
        "operational_started_at": trip.started_at, "operational_ended_at": trip.ended_at,
        "scheduled_start_at": detail.scheduled_start_at if detail else None,
        "simulated_actual_start_at": detail.simulated_actual_start_at if detail else None,
        "simulated_actual_arrival_at": detail.simulated_actual_arrival_at if detail else None,
    } for point in points]


@router.get("/{trip_id}/stops", response_model=List[schemas.TripStopEventOut])
def get_trip_stops(
    trip_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    trip = db.get(models.Trip, trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    _ensure_trip_read_access(trip, user, db)

    events = db.query(models.TripStopEvent).filter(
        models.TripStopEvent.trip_id == trip.id
    ).order_by(models.TripStopEvent.arrived_at, models.TripStopEvent.id).all()
    return [
        {
            "id": event.id,
            "trip_id": event.trip_id,
            "stop_id": event.stop_id,
            "stop_name": event.stop.name if event.stop else None,
            "arrived_at": event.arrived_at,
            "departed_at": event.departed_at,
            "dwell_seconds": event.dwell_seconds,
            "long_stop": event.long_stop,
        }
        for event in events
    ]


@router.post("/{trip_id}/stops/{stop_id}/reached", response_model=schemas.TripStopEventOut, status_code=201)
def mark_trip_stop_reached(
    trip_id: int,
    stop_id: int,
    db: Session = Depends(get_db),
    driver: models.User = Depends(require_role("driver")),
):
    trip = _get_own_trip(trip_id, driver, db)
    if trip.status != "active":
        raise HTTPException(status_code=400, detail="Stops can only be marked on an active trip")
    stop = db.get(models.Stop, stop_id)
    if not stop or stop.route_id != trip.route_id:
        raise HTTPException(status_code=404, detail="Stop not found on this trip route")
    existing = db.query(models.TripStopEvent).filter(
        models.TripStopEvent.trip_id == trip.id,
        models.TripStopEvent.stop_id == stop.id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Stop has already been marked as reached")
    event = models.TripStopEvent(
        trip_id=trip.id,
        stop_id=stop.id,
        arrived_at=datetime.now(timezone.utc),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return {
        "id": event.id,
        "trip_id": event.trip_id,
        "stop_id": event.stop_id,
        "stop_name": stop.name,
        "arrived_at": event.arrived_at,
        "departed_at": event.departed_at,
        "dwell_seconds": event.dwell_seconds,
        "long_stop": event.long_stop,
    }


@router.post("/{trip_id}/end", response_model=schemas.TripOut)
def end_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    driver: models.User = Depends(require_role("driver")),
):
    trip = _get_own_trip(trip_id, driver, db)
    if trip.status != "active":
        raise HTTPException(status_code=400, detail="Only active trips can be ended")
    trip.status = "completed"
    trip.ended_at = datetime.now(timezone.utc)
    notify_trip_audience(
        db,
        trip,
        event_key=f"trip:{trip.id}:ended",
        title="Trip ended",
        message=f"{trip.route.name} has ended.",
        event_type="trip_ended",
    )
    completed_bookings = db.query(models.Booking).filter(
        models.Booking.trip_id == trip.id, models.Booking.status == "confirmed"
    ).all()
    for booking in completed_bookings:
        booking.status = "completed"
        booking.completed_at = trip.ended_at
    db.commit()
    db.refresh(trip)
    log_activity(
        db, driver, "trip.completed", "trip", trip.id,
        organization_id=trip.route.organization_id,
        details={"route_id": trip.route_id},
    )
    db.commit()
    return trip
