from datetime import date, datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, or_, text
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..database import get_db
from ..deps import (
    ensure_organization_access,
    log_activity,
    require_role,
    get_current_user,
)
from ..notification_service import notify_passenger_and_guardians, notify_users

router = APIRouter(prefix="/bookings", tags=["bookings"])
from .transport_arrangements import check_dated_capacity

def _notify_booking_provider(db, booking):
    organization_id = booking.route.organization_id
    if organization_id is None:
        return
    ids = {uid for (uid,) in db.query(models.User.id).filter(
        models.User.organization_id == organization_id, models.User.is_active.is_(True),
        models.User.role.in_([models.UserRole.organization_admin, models.UserRole.fleet_manager]),
    )}
    notify_users(db, ids, event_key=f"booking:{booking.id}:provider:{booking.status}",
                 title=f"Booking {booking.status}", message=f"A transport booking is {booking.status}.",
                 event_type=f"booking_{booking.status}", trip_id=booking.trip_id)


BOOKING_STATES = {"pending", "confirmed", "rejected", "cancelled", "completed"}


@router.get("/", response_model=List[schemas.BookingOut], summary="List authorized bookings")
def list_bookings(
    limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), user: models.User = Depends(get_current_user),
):
    q = db.query(models.Booking)
    if user.role == models.UserRole.passenger:
        q = q.join(models.Route).filter(
            models.Booking.passenger_id == user.id,
            models.Route.organization_id == user.organization_id,
        )
    elif user.role == models.UserRole.guardian:
        q = q.join(
            models.GuardianLink,
            models.GuardianLink.passenger_id == models.Booking.passenger_id,
        ).filter(
            models.GuardianLink.guardian_id == user.id,
            models.Booking.passenger.has(
                and_(
                    models.User.role == models.UserRole.passenger,
                    models.User.is_active.is_(True),
                    models.User.organization_id == user.organization_id,
                )
            ),
        )
    elif user.role == models.UserRole.super_admin:
        pass
    elif user.role in {models.UserRole.organization_admin, models.UserRole.fleet_manager}:
        if user.organization_id is None:
            return []
        q = q.join(models.Route).filter(models.Route.organization_id == user.organization_id)
    else:
        raise HTTPException(status_code=403, detail="Role is not permitted to view bookings")
    bookings = q.options(
        joinedload(models.Booking.route),
        joinedload(models.Booking.boarding_stop),
        joinedload(models.Booking.dropoff_stop),
        joinedload(models.Booking.passenger),
        joinedload(models.Booking.requested_by),
    ).order_by(models.Booking.id.desc()).offset(offset).limit(limit).all()
    return [_booking_response(booking) for booking in bookings]


def _booking_response(booking: models.Booking):
    return {
        "id": booking.id,
        "passenger_id": booking.passenger_id,
        "route_id": booking.route_id,
        "route_name": booking.route.name,
        "boarding_stop_id": booking.boarding_stop_id,
        "boarding_stop_name": booking.boarding_stop.name if booking.boarding_stop else None,
        "dropoff_stop_id": booking.dropoff_stop_id,
        "dropoff_stop_name": booking.dropoff_stop.name if booking.dropoff_stop else None,
        "status": booking.status,
        "created_at": booking.created_at,
        "requested_by_user_id": booking.requested_by_user_id,
        "trip_id": booking.trip_id,
        "service_date": booking.service_date,
        "schedule_time": booking.schedule_time,
        "requested_pickup": booking.requested_pickup,
        "requested_dropoff": booking.requested_dropoff,
        "source_status": booking.source_status,
        "is_synthetic": booking.is_synthetic,
        "decision_at": booking.decision_at,
        "approved_by_user_id": booking.approved_by_user_id,
        "rejection_reason": booking.rejection_reason,
        "completed_at": booking.completed_at,
        "allocation_state": (
            "scheduled" if booking.trip_id is not None and booking.service_date is not None
            else "partially_allocated" if booking.trip_id is not None or booking.service_date is not None
            else "unallocated" if booking.is_synthetic
            else "legacy_route"
        ),
    }


def _guardian_booking_query(db, guardian):
    return db.query(models.Booking).join(
        models.GuardianLink, models.GuardianLink.passenger_id == models.Booking.passenger_id
    ).join(models.Route).filter(
        models.GuardianLink.guardian_id == guardian.id,
        models.Route.organization_id == guardian.organization_id,
        models.Booking.requested_by_user_id == guardian.id,
    )


@router.post("/requests", response_model=schemas.BookingOut, status_code=201)
def create_booking_request(
    payload: schemas.BookingRequestCreate,
    db: Session = Depends(get_db),
    requester: models.User = Depends(get_current_user),
):
    """Create a date-specific pending request for a passenger or their guardian.

    A passenger is always bound to their authenticated account. Guardians must
    name a linked passenger explicitly. The date is required for both roles.
    """
    if requester.role not in {models.UserRole.passenger, models.UserRole.guardian}:
        raise HTTPException(status_code=403, detail="Only passengers and guardians can submit booking requests")

    requester_id = requester.id
    requester_role = requester.role
    organization_id = requester.organization_id
    if requester_role == models.UserRole.passenger:
        if payload.student_id is not None and payload.student_id != requester_id:
            raise HTTPException(status_code=404, detail="Student not found")
    elif payload.student_id is None:
        raise HTTPException(status_code=422, detail="student_id is required for guardian requests")

    if db.get_bind().dialect.name == "sqlite":
        # Serialize duplicate-date checks and inserts on SQLite, just as the
        # approval/capacity path serializes its read-modify-write transaction.
        db.rollback()
        db.execute(text("BEGIN IMMEDIATE"))

    if requester_role == models.UserRole.passenger:
        student = db.query(models.User).filter(
            models.User.id == requester_id,
            models.User.role == models.UserRole.passenger,
            models.User.is_active.is_(True),
        ).first()
    else:
        student = db.query(models.User).join(
            models.GuardianLink,
            models.GuardianLink.passenger_id == models.User.id,
        ).filter(
            models.User.id == payload.student_id,
            models.User.role == models.UserRole.passenger,
            models.User.is_active.is_(True),
            models.User.organization_id == organization_id,
            models.GuardianLink.guardian_id == requester_id,
        ).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    if payload.service_date < date.today():
        raise HTTPException(status_code=422, detail="service_date must not be in the past")
    route = db.query(models.Route).filter(
        models.Route.id == payload.route_id,
        models.Route.organization_id == organization_id,
    ).first()
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    stops = {
        stop.id: stop
        for stop in db.query(models.Stop).filter(
            models.Stop.route_id == route.id,
            models.Stop.id.in_([payload.boarding_stop_id, payload.dropoff_stop_id]),
        ).all()
    }
    if (
        len(stops) != 2
        or stops[payload.dropoff_stop_id].sequence <= stops[payload.boarding_stop_id].sequence
    ):
        raise HTTPException(status_code=422, detail="Pickup and drop-off must be valid ordered stops on this route")
    duplicate = db.query(models.Booking.id).filter(
        models.Booking.passenger_id == student.id,
        models.Booking.service_date == payload.service_date,
        models.Booking.status.in_(["pending", "confirmed"]),
        models.Booking.is_synthetic.is_(False),
    ).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="Student already has an active booking for this service date")

    booking = models.Booking(
        passenger_id=student.id,
        requested_by_user_id=requester_id,
        route_id=route.id,
        service_date=payload.service_date,
        boarding_stop_id=payload.boarding_stop_id,
        dropoff_stop_id=payload.dropoff_stop_id,
        status="pending",
        is_synthetic=False,
    )
    db.add(booking)
    db.flush()
    notify_passenger_and_guardians(
        db,
        student.id,
        event_key=f"booking:{booking.id}:submitted",
        title="Booking request submitted",
        message=f"Your request for {route.name} is pending review.",
        event_type="booking_submitted",
    )
    actor = db.get(models.User, requester_id)
    log_activity(db, actor, "booking.submitted", "booking", booking.id, organization_id=route.organization_id)
    _notify_booking_provider(db, booking)
    db.commit()
    db.refresh(booking)
    return _booking_response(booking)


@router.get("/requests", response_model=List[schemas.BookingOut])
def list_guardian_requests(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0), db: Session = Depends(get_db), guardian: models.User = Depends(require_role("guardian"))):
    rows=_guardian_booking_query(db, guardian).options(joinedload(models.Booking.route), joinedload(models.Booking.boarding_stop), joinedload(models.Booking.dropoff_stop)).order_by(models.Booking.id.desc()).offset(offset).limit(limit).all()
    return [_booking_response(x) for x in rows]


@router.get("/management", response_model=List[schemas.BookingOut])
def list_management_bookings(status: Optional[str] = None, service_date: Optional[date] = None, route_id: Optional[int] = None,
    student_id: Optional[int] = None, limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), manager: models.User = Depends(require_role("fleet_manager", "organization_admin", "super_admin"))):
    q=db.query(models.Booking).join(models.Route)
    if manager.role != models.UserRole.super_admin:
        q=q.filter(models.Route.organization_id==manager.organization_id)
    if status: q=q.filter(models.Booking.status==status)
    if service_date: q=q.filter(models.Booking.service_date==service_date)
    if route_id: q=q.filter(models.Booking.route_id==route_id)
    if student_id: q=q.filter(models.Booking.passenger_id==student_id)
    rows=q.options(joinedload(models.Booking.route), joinedload(models.Booking.boarding_stop), joinedload(models.Booking.dropoff_stop)).order_by(models.Booking.id.desc()).offset(offset).limit(limit).all()
    return [_booking_response(x) for x in rows]


@router.post("/{booking_id}/approve", response_model=schemas.BookingOut)
def approve_booking(booking_id: int, payload: schemas.BookingDecision, db: Session = Depends(get_db), manager: models.User = Depends(require_role("fleet_manager", "organization_admin", "super_admin"))):
    if db.get_bind().dialect.name == "sqlite":
        db.rollback(); db.execute(text("BEGIN IMMEDIATE"))
    booking=db.query(models.Booking).filter(models.Booking.id==booking_id, models.Booking.is_synthetic.is_(False)).first()
    if not booking: raise HTTPException(status_code=404, detail="Booking not found")
    route=db.get(models.Route, booking.route_id)
    ensure_organization_access(manager, route.organization_id)
    if booking.status != "pending": raise HTTPException(status_code=409, detail="Only pending bookings can be approved")
    trip=db.query(models.Trip).filter(models.Trip.id==payload.trip_id, models.Trip.route_id==route.id, models.Trip.status=="scheduled").with_for_update().first()
    if not trip: raise HTTPException(status_code=422, detail="A scheduled trip on the requested route is required")
    service_date=payload.service_date or booking.service_date
    if service_date is None or service_date < date.today(): raise HTTPException(status_code=422, detail="A valid service_date is required")
    if trip.service_date is not None and trip.service_date != service_date:
        raise HTTPException(status_code=409, detail="Trip is assigned to a different service date")
    if trip.service_date is None:
        existing_dates = {
            existing_date
            for (existing_date,) in db.query(models.Booking.service_date).filter(
                models.Booking.trip_id == trip.id,
                models.Booking.service_date.is_not(None),
            ).distinct().all()
        }
        if existing_dates and existing_dates != {service_date}:
            raise HTTPException(status_code=409, detail="Trip has conflicting legacy service dates and requires reconciliation")
    if trip.driver_id is None or route.vehicle_id is None: raise HTTPException(status_code=409, detail="Trip requires an assigned driver and route vehicle")
    driver=db.get(models.User, trip.driver_id)
    if not driver or driver.role != models.UserRole.driver or driver.organization_id != route.organization_id:
        raise HTTPException(status_code=409, detail="Trip driver is not assigned to this organization")
    if driver.vehicle_id != route.vehicle_id:
        raise HTTPException(status_code=409, detail="Trip driver must be assigned to the route vehicle")
    pickup=db.get(models.Stop, booking.boarding_stop_id) if booking.boarding_stop_id else None
    dropoff=db.get(models.Stop, booking.dropoff_stop_id) if booking.dropoff_stop_id else None
    if not pickup or not dropoff or pickup.route_id != route.id or dropoff.route_id != route.id or dropoff.sequence <= pickup.sequence:
        raise HTTPException(status_code=422, detail="Booking pickup and drop-off must be ordered stops on the assigned route")
    vehicle=db.query(models.Vehicle).filter(models.Vehicle.id==route.vehicle_id).with_for_update().first()
    if not vehicle or vehicle.organization_id != route.organization_id or vehicle.status != "active": raise HTTPException(status_code=409, detail="Route vehicle is unavailable")
    count=db.query(models.Booking).filter(models.Booking.trip_id==trip.id, models.Booking.service_date==service_date,
        models.Booking.status=="confirmed", or_(models.Booking.is_synthetic.is_(False),
        and_(models.Booking.trip_id.is_not(None), models.Booking.service_date.is_not(None)))).count()
    check_dated_capacity(db, vehicle, service_date, booking.passenger_id)
    if count >= vehicle.capacity: raise HTTPException(status_code=409, detail="Trip is at capacity")
    conflict=db.query(models.Booking.id).filter(models.Booking.trip_id==trip.id, models.Booking.service_date==service_date,
        models.Booking.passenger_id==booking.passenger_id, models.Booking.status=="confirmed").first()
    if conflict: raise HTTPException(status_code=409, detail="Student is already assigned to this trip")
    now=datetime.now(timezone.utc); trip.service_date=service_date; booking.status="confirmed"; booking.trip_id=trip.id; booking.service_date=service_date; booking.decision_at=now; booking.approved_by_user_id=manager.id
    notify_passenger_and_guardians(db, booking.passenger_id, event_key=f"booking:{booking.id}:approved", title="Booking approved", message="Your transport booking was approved.", event_type="booking_approved", trip_id=trip.id)
    notify_passenger_and_guardians(db, booking.passenger_id, event_key=f"booking:{booking.id}:driver-assigned", title="Trip assigned", message="A driver and trip have been assigned.", event_type="booking_assignment_changed", trip_id=trip.id)
    log_activity(db, manager, "booking.approved", "booking", booking.id, organization_id=route.organization_id, details={"trip_id":trip.id,"service_date":service_date.isoformat()})
    _notify_booking_provider(db, booking)
    db.commit(); db.refresh(booking)
    return _booking_response(booking)


@router.post("/{booking_id}/reject", response_model=schemas.BookingOut)
def reject_booking(booking_id: int, payload: schemas.BookingDecision, db: Session = Depends(get_db), manager: models.User = Depends(require_role("fleet_manager", "organization_admin", "super_admin"))):
    if db.get_bind().dialect.name == "sqlite":
        db.rollback(); db.execute(text("BEGIN IMMEDIATE"))
    booking=db.query(models.Booking).filter(models.Booking.id==booking_id, models.Booking.is_synthetic.is_(False)).first()
    if not booking: raise HTTPException(status_code=404, detail="Booking not found")
    route=db.get(models.Route, booking.route_id); ensure_organization_access(manager, route.organization_id)
    if booking.status != "pending": raise HTTPException(status_code=409, detail="Only pending bookings can be rejected")
    reason=(payload.rejection_reason or "").strip()
    if len(reason) < 5: raise HTTPException(status_code=422, detail="rejection_reason must contain at least 5 characters")
    booking.status="rejected"; booking.rejection_reason=reason; booking.decision_at=datetime.now(timezone.utc); booking.approved_by_user_id=manager.id
    notify_passenger_and_guardians(db, booking.passenger_id, event_key=f"booking:{booking.id}:rejected", title="Booking rejected", message=reason, event_type="booking_rejected")
    log_activity(db, manager, "booking.rejected", "booking", booking.id, organization_id=route.organization_id, details={"reason":reason})
    _notify_booking_provider(db, booking)
    db.commit(); db.refresh(booking); return _booking_response(booking)


@router.patch("/requests/{booking_id}/cancel", response_model=schemas.BookingOut)
def cancel_guardian_request(booking_id: int, db: Session = Depends(get_db), guardian: models.User = Depends(require_role("guardian"))):
    booking=_guardian_booking_query(db,guardian).filter(models.Booking.id==booking_id).first()
    if not booking: raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status != "pending": raise HTTPException(status_code=409, detail="Only pending requests can be cancelled")
    booking.status="cancelled"; booking.decision_at=datetime.now(timezone.utc)
    notify_passenger_and_guardians(db, booking.passenger_id, event_key=f"booking:{booking.id}:cancelled", title="Booking cancelled", message="The guardian cancelled this request.", event_type="booking_cancelled")
    log_activity(db, guardian, "booking.cancelled", "booking", booking.id, organization_id=booking.route.organization_id)
    _notify_booking_provider(db, booking)
    db.commit(); db.refresh(booking); return _booking_response(booking)


@router.post("/{booking_id}/cancel", response_model=schemas.BookingOut)
def cancel_manager_request(booking_id: int, db: Session = Depends(get_db), manager: models.User = Depends(require_role("fleet_manager", "organization_admin", "super_admin"))):
    if db.get_bind().dialect.name == "sqlite":
        db.rollback(); db.execute(text("BEGIN IMMEDIATE"))
    booking=db.query(models.Booking).filter(models.Booking.id==booking_id, models.Booking.is_synthetic.is_(False)).first()
    if not booking: raise HTTPException(status_code=404, detail="Booking not found")
    route=db.get(models.Route, booking.route_id); ensure_organization_access(manager, route.organization_id)
    if booking.status not in {"pending", "confirmed"}: raise HTTPException(status_code=409, detail="Only pending or confirmed bookings can be cancelled")
    if booking.trip_id:
        trip=db.get(models.Trip, booking.trip_id)
        if trip and trip.status in {"active", "completed"}: raise HTTPException(status_code=409, detail="Started or completed trip bookings cannot be cancelled")
    booking.status="cancelled"; booking.decision_at=datetime.now(timezone.utc)
    notify_passenger_and_guardians(db, booking.passenger_id, event_key=f"booking:{booking.id}:cancelled", title="Booking cancelled", message="The fleet manager cancelled this booking.", event_type="booking_cancelled", trip_id=booking.trip_id)
    log_activity(db, manager, "booking.cancelled", "booking", booking.id, organization_id=route.organization_id)
    _notify_booking_provider(db, booking)
    db.commit(); db.refresh(booking); return _booking_response(booking)


@router.get("/driver/assignments", response_model=List[schemas.DriverBookingOut])
def driver_assignments(db: Session = Depends(get_db), driver: models.User = Depends(require_role("driver"))):
    rows=db.query(models.Booking).join(models.Trip, models.Trip.id==models.Booking.trip_id).filter(
        models.Trip.driver_id==driver.id,
        models.Trip.service_date.is_not(None),
        models.Booking.service_date.is_not(None),
        models.Booking.service_date==models.Trip.service_date,
        models.Booking.status=="confirmed",
        models.Booking.is_synthetic.is_(False),
    ).options(joinedload(models.Booking.passenger), joinedload(models.Booking.boarding_stop), joinedload(models.Booking.dropoff_stop), joinedload(models.Booking.trip)).order_by(models.Booking.trip_id, models.Booking.boarding_stop_id).all()
    return [{"booking_id":b.id,"trip_id":b.trip_id,"student_id":b.passenger_id,"student_name":b.passenger.name,
        "boarding_stop_id":b.boarding_stop_id,"boarding_stop_name":b.boarding_stop.name if b.boarding_stop else None,
        "dropoff_stop_id":b.dropoff_stop_id,"dropoff_stop_name":b.dropoff_stop.name if b.dropoff_stop else None,"status":b.status} for b in rows]


@router.post("/", response_model=schemas.BookingOut, status_code=201, deprecated=True)
def create_booking(
    payload: schemas.BookingCreate,
    db: Session = Depends(get_db),
    passenger: models.User = Depends(require_role("passenger")),
):
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        # SQLite has no row-level FOR UPDATE. Begin the write transaction before
        # reading capacity so concurrent workers serialize at the database file.
        # Auth dependencies may already have performed read-only SELECTs using
        # this session; discard that read transaction before issuing BEGIN.
        db.rollback()
        db.execute(text("BEGIN IMMEDIATE"))

    route = db.get(models.Route, payload.route_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    if route.organization_id != passenger.organization_id:
        raise HTTPException(status_code=404, detail="Route not found")
    if route.organization_id is not None:
        organization = db.get(models.Organization, route.organization_id)
        if organization is None or not organization.is_active:
            raise HTTPException(status_code=404, detail="Route not found")
    if payload.boarding_stop_id is not None:
        boarding_stop = db.get(models.Stop, payload.boarding_stop_id)
        if not boarding_stop or boarding_stop.route_id != route.id:
            raise HTTPException(status_code=400, detail="Boarding stop must belong to the selected route")
    else:
        boarding_stop = None
    if payload.dropoff_stop_id is not None:
        dropoff_stop = db.get(models.Stop, payload.dropoff_stop_id)
        if not dropoff_stop or dropoff_stop.route_id != route.id:
            raise HTTPException(status_code=400, detail="Drop-off stop must belong to the selected route")
    else:
        dropoff_stop = None
    if (
        boarding_stop is not None
        and dropoff_stop is not None
        and dropoff_stop.sequence <= boarding_stop.sequence
    ):
        raise HTTPException(status_code=400, detail="Drop-off stop must be after the boarding stop")

    booking = models.Booking(
        passenger_id=passenger.id,
        route_id=payload.route_id,
        boarding_stop_id=payload.boarding_stop_id,
        dropoff_stop_id=payload.dropoff_stop_id,
        status="pending",
        requested_by_user_id=passenger.id,
    )
    db.add(booking)
    db.flush()
    notify_passenger_and_guardians(db, passenger.id, event_key=f"booking:{booking.id}:submitted", title="Booking request submitted",
        message=f"Your request for {route.name} is pending review.", event_type="booking_submitted")
    log_activity(db, passenger, "booking.submitted", "booking", booking.id, organization_id=route.organization_id)
    _notify_booking_provider(db, booking)
    db.commit()
    db.refresh(booking)
    return _booking_response(booking)


@router.patch("/{booking_id}/cancel", response_model=schemas.BookingOut)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    passenger: models.User = Depends(require_role("passenger")),
):
    booking = db.query(models.Booking).filter(
        models.Booking.id == booking_id, models.Booking.passenger_id == passenger.id
    ).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending bookings can be cancelled by the passenger")
    booking.status = "cancelled"
    booking.decision_at=datetime.now(timezone.utc)
    notify_passenger_and_guardians(db, booking.passenger_id, event_key=f"booking:{booking.id}:cancelled", title="Booking cancelled", message="The passenger cancelled this request.", event_type="booking_cancelled")
    log_activity(db, passenger, "booking.cancelled", "booking", booking.id, organization_id=booking.route.organization_id)
    _notify_booking_provider(db, booking)
    db.commit()
    db.refresh(booking)
    return _booking_response(booking)
