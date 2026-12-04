from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, StringConstraints
from sqlalchemy import or_, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..notification_service import notify_users
from ..deps import get_current_user, require_role
from ..models import (ActivityLog, Booking, DriverVerificationProfile, GuardianLink, Organization,
                      ProviderServiceListing as Listing, Route, TransportArrangement as Arrangement,
                      User, UserRole, Vehicle)

router = APIRouter(prefix="/marketplace", tags=["recurring transport"])


def lock_capacity(db):
    if db.get_bind().dialect.name != "sqlite":
        raise HTTPException(503, "Recurring transport currently requires SQLite")
    db.rollback()
    db.execute(text("BEGIN IMMEDIATE"))


def reserved(db, vehicle_id):
    return db.query(Arrangement).join(Listing, Listing.id == Arrangement.listing_id).filter(
        Listing.vehicle_id == vehicle_id, Arrangement.status == "accepted")


def dated(db, vehicle_id, day):
    return db.query(Booking).join(Route, Route.id == Booking.route_id).filter(
        Route.vehicle_id == vehicle_id, Booking.status == "confirmed",
        or_(Booking.service_date == day, Booking.service_date.is_(None)))


def check_dated_capacity(db, vehicle, day, passenger_id):
    recurring = reserved(db, vehicle.id).filter(Arrangement.start_date <= day)
    if recurring.filter(Arrangement.passenger_id == passenger_id).first():
        raise HTTPException(409, "This child already has recurring transport on this vehicle")
    count = recurring.count()
    if count and count + dated(db, vehicle.id, day).count() >= vehicle.capacity:
        raise HTTPException(409, "Vehicle capacity is reserved")


def eligible(db, row):
    vehicle = db.get(Vehicle, row.vehicle_id) if row.vehicle_id else None
    if row.status != "active" or not vehicle or vehicle.status != "active":
        return None
    if row.owner_user_id:
        owner = db.get(User, row.owner_user_id)
        profile = db.get(DriverVerificationProfile, row.owner_user_id)
        if (owner and owner.is_active and owner.role == UserRole.driver and profile
                and profile.status == "verified" and profile.email_verified_at
                and owner.license_expiry and owner.license_expiry >= date.today()
                and vehicle.owner_user_id == owner.id and vehicle.organization_id is None):
            return owner.name, vehicle
    else:
        org = db.get(Organization, row.organization_id)
        if org and org.is_active and org.verification_status == "approved" and vehicle.organization_id == org.id:
            return org.name, vehicle
    return None


def remaining(db, row, vehicle, start):
    # Reserve across the vehicle, conservatively treating all service days as overlapping.
    future = db.query(Booking.service_date).join(Route, Route.id == Booking.route_id).filter(
        Route.vehicle_id == vehicle.id, Booking.status == "confirmed",
        Booking.service_date >= start).distinct().all()
    peak = max((dated(db, vehicle.id, day).count() for (day,) in future),
               default=dated(db, vehicle.id, None).count())
    return max(0, min(row.available_seats - reserved(db, vehicle.id).filter(
        Arrangement.listing_id == row.id).count(), vehicle.capacity - peak - reserved(db, vehicle.id).count()))


@router.get("/discovery")
def discover(pickup: str = Query("", max_length=160), destination: str = Query("", max_length=160),
             min_fare: float = Query(0, ge=0), max_fare: float = Query(100000000, ge=0),
             seats: int = Query(1, ge=1),
             service_day: Literal["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] | None = None,
             offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    if min_fare > max_fare:
        raise HTTPException(422, "Minimum fare exceeds maximum fare")
    rows = db.query(Listing).filter(
        Listing.status == "active", Listing.pickup_area.icontains(pickup, autoescape=True),
        Listing.destination_area.icontains(destination, autoescape=True),
        Listing.monthly_fare.between(min_fare, max_fare)).order_by(Listing.id).offset(offset).limit(100)
    results = []
    for row in rows:
        provider = eligible(db, row)
        if not provider:
            continue
        name, vehicle = provider
        free = remaining(db, row, vehicle, date.today())
        if free >= seats and (service_day is None or service_day in row.service_days.split(",")):
            results.append(dict(id=row.id, title=row.title, provider_name=name, verification_status="verified",
                                pickup=row.pickup_area, destination=row.destination_area, monthly_fare=row.monthly_fare,
                                available_seats=free, vehicle_model=vehicle.model, vehicle_type=vehicle.vehicle_type,
                                service_days=row.service_days.split(","), departure_time=row.departure_time,
                                return_time=row.return_time, distance_km=row.distance_km))
    def rank(row):
        exact = int(bool(pickup) and row["pickup"].casefold() == pickup.casefold())
        exact += int(bool(destination) and row["destination"].casefold() == destination.casefold())
        return (-exact, row["monthly_fare"], row["distance_km"], -row["available_seats"],
                -len(row["service_days"]), row["id"])

    return sorted(results, key=rank)


class RequestTransport(BaseModel):
    listing_id: int
    passenger_id: int
    pickup: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
    destination: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=160)]
    start_date: date


class Transition(BaseModel):
    status: Literal["accepted", "rejected", "cancelled"]


def linked(db, guardian, child):
    return db.query(GuardianLink).join(User, User.id == GuardianLink.passenger_id).filter(
        GuardianLink.guardian_id == guardian, GuardianLink.passenger_id == child,
        User.role == UserRole.passenger, User.is_active.is_(True)).first() is not None


def provider_owns(user, row):
    return ((user.role == UserRole.driver and row.owner_user_id == user.id)
            or (user.role in {UserRole.organization_admin, UserRole.fleet_manager}
                and user.organization_id is not None and user.organization_id == row.organization_id))


def _notify_arrangement(db, row, listing):
    roles = [UserRole.organization_admin, UserRole.fleet_manager]
    recipients = {row.guardian_id}
    if listing.owner_user_id:
        recipients.add(listing.owner_user_id)
    elif listing.organization_id:
        recipients.update(uid for (uid,) in db.query(User.id).filter(
            User.organization_id == listing.organization_id, User.role.in_(roles),
            User.is_active.is_(True),
        ))
    notify_users(
        db, recipients, event_key=f"arrangement:{row.id}:{row.status}",
        title=f"Transport request {row.status}",
        message=f"{listing.title}: the recurring transport request is {row.status}.",
        event_type=f"arrangement_{row.status}",
    )


def output(row, listing):
    return dict(id=row.id, title=listing.title, pickup=row.pickup, destination=row.destination,
                start_date=row.start_date, status=row.status)


@router.post("/arrangements", status_code=201)
def request_transport(payload: RequestTransport, db: Session = Depends(get_db),
                      user: User = Depends(require_role("guardian"))):
    lock_capacity(db)
    if not linked(db, user.id, payload.passenger_id):
        raise HTTPException(404, "Linked child not found")
    listing = db.get(Listing, payload.listing_id)
    if not listing or not eligible(db, listing):
        raise HTTPException(404, "Listing not found")
    if payload.start_date < date.today():
        raise HTTPException(422, "Choose a current or future start date")
    row = Arrangement(**payload.model_dump(), guardian_id=user.id, status="pending")
    db.add(row)
    try:
        db.flush()
        _notify_arrangement(db, row, listing)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "This child already has an open arrangement") from exc
    return output(row, listing)


@router.get("/arrangements")
def my_arrangements(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = db.query(Arrangement, Listing).join(Listing, Listing.id == Arrangement.listing_id)
    if user.role == UserRole.guardian:
        query = query.filter(Arrangement.guardian_id == user.id)
    elif user.role == UserRole.driver:
        query = query.filter(Listing.owner_user_id == user.id)
    elif user.role in {UserRole.organization_admin, UserRole.fleet_manager}:
        query = query.filter(Listing.organization_id == user.organization_id)
    else:
        raise HTTPException(403, "Transport arrangements are unavailable for this role")
    result = []
    for row, listing in query.order_by(Arrangement.id.desc()):
        item = output(row, listing)
        if row.status == "accepted" and provider_owns(user, listing):
            passenger = db.get(User, row.passenger_id)
            item["passenger_name"] = passenger.name if passenger else None
        result.append(item)
    return result


@router.get("/arrangements/student")
def student_arrangements(db: Session = Depends(get_db), user: User = Depends(require_role("passenger"))):
    rows = db.query(Arrangement, Listing).join(Listing, Listing.id == Arrangement.listing_id).filter(
        Arrangement.passenger_id == user.id, Arrangement.status == "accepted",
    )
    result = []
    for row, listing in rows:
        provider = eligible(db, listing)
        item = output(row, listing)
        item.update({
            "provider_name": provider[0] if provider else None,
            "vehicle_model": provider[1].model if provider else None,
            "service_days": listing.service_days.split(","),
            "departure_time": listing.departure_time,
            "return_time": listing.return_time,
        })
        result.append(item)
    return result


@router.patch("/arrangements/{arrangement_id}")
def transition(arrangement_id: int, payload: Transition, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    lock_capacity(db)
    row = db.get(Arrangement, arrangement_id)
    listing = db.get(Listing, row.listing_id) if row else None
    guardian = row and user.role == UserRole.guardian and row.guardian_id == user.id
    owns = listing and provider_owns(user, listing)
    if not guardian and not owns:
        raise HTTPException(404, "Arrangement not found")
    if payload.status == "cancelled":
        if row.status not in {"pending", "accepted"}:
            raise HTTPException(409, "Arrangement is already closed")
    elif not owns or row.status != "pending":
        raise HTTPException(409, "Only the provider can decide a pending request")
    elif payload.status == "accepted":
        provider = eligible(db, listing)
        if not provider or not linked(db, row.guardian_id, row.passenger_id):
            raise HTTPException(409, "Provider or child is no longer eligible")
        vehicle = provider[1]
        start = max(row.start_date, date.today())
        existing = db.query(Booking.id).join(Route, Route.id == Booking.route_id).filter(
            Route.vehicle_id == vehicle.id, Booking.passenger_id == row.passenger_id,
            Booking.status == "confirmed", or_(Booking.service_date >= start, Booking.service_date.is_(None))).first()
        if existing or not remaining(db, listing, vehicle, start):
            raise HTTPException(409, "No compatible seat is available")
    row.status = payload.status
    _notify_arrangement(db, row, listing)
    db.commit()
    return output(row, listing)

class SupportReport(BaseModel):
    listing_id: int | None = None
    arrangement_id: int | None = None
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=1000)]


def _report_output(row, include_message=False):
    result = {"id": row.id, "created_at": row.created_at, "listing_id": row.details["listing_id"],
              "arrangement_id": row.details.get("arrangement_id"), "status": "submitted"}
    if include_message:
        result["message"] = row.details["message"]
    return result


@router.post("/support-reports", status_code=201)
def create_support_report(payload: SupportReport, db: Session = Depends(get_db),
                          user: User = Depends(require_role("guardian"))):
    if (payload.listing_id is None) == (payload.arrangement_id is None):
        raise HTTPException(422, "Select one listing or arrangement")
    if payload.arrangement_id is not None:
        arrangement = db.query(Arrangement).filter_by(id=payload.arrangement_id, guardian_id=user.id).first()
        if arrangement is None:
            raise HTTPException(404, "Arrangement not found")
        listing = db.get(Listing, arrangement.listing_id)
    else:
        listing = db.get(Listing, payload.listing_id)
        if not listing or eligible(db, listing) is None:
            raise HTTPException(404, "Listing not found")
    row = ActivityLog(actor_id=user.id, action="marketplace.support_submitted",
                      entity_type="marketplace_support", entity_id=listing.id,
                      organization_id=listing.organization_id, details={
                          "listing_id": listing.id, "arrangement_id": payload.arrangement_id,
                          "message": payload.message,
                      })
    db.add(row)
    db.commit()
    db.refresh(row)
    return _report_output(row)


@router.get("/support-reports")
def list_support_reports(db: Session = Depends(get_db),
                         user: User = Depends(require_role("guardian", "super_admin"))):
    query = db.query(ActivityLog).filter_by(entity_type="marketplace_support")
    if user.role == UserRole.guardian:
        query = query.filter_by(actor_id=user.id)
    return [_report_output(row, include_message=True)
            for row in query.order_by(ActivityLog.id.desc()).limit(100)]
