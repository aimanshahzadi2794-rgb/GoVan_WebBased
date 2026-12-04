from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import (
    ensure_organization_access,
    is_platform_admin,
    require_organization_manager,
    require_role,
    get_current_user,
)
from .trips import _recurring_manifest
from ..notification_service import (
    notify_passenger_and_guardians,
    notify_trip_audience,
    notify_users,
)

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/", response_model=List[schemas.AlertOut])
def list_alerts(db: Session = Depends(get_db), admin: models.User = Depends(require_organization_manager())):
    query = db.query(models.EmergencyAlert)
    if not is_platform_admin(admin):
        if admin.organization_id is None:
            return []
        query = query.outerjoin(models.Trip, models.EmergencyAlert.trip_id == models.Trip.id)
        query = query.outerjoin(models.Route, models.Trip.route_id == models.Route.id)
        query = query.join(models.User, models.EmergencyAlert.raised_by_id == models.User.id)
        query = query.filter(or_(
            models.User.organization_id == admin.organization_id,
            models.Route.organization_id == admin.organization_id,
        ))
    return query.order_by(models.EmergencyAlert.id.desc()).all()


@router.get("/mine", response_model=List[schemas.AlertOut])
def list_my_alerts(
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("driver", "passenger")),
):
    return db.query(models.EmergencyAlert).filter(
        models.EmergencyAlert.raised_by_id == user.id
    ).order_by(models.EmergencyAlert.created_at.desc(), models.EmergencyAlert.id.desc()).all()


@router.post("/", response_model=schemas.AlertOut, status_code=201)
def raise_alert(
    payload: schemas.AlertCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("driver", "passenger")),
):
    trip = None
    if payload.trip_id is not None:
        trip = db.get(models.Trip, payload.trip_id)
        if not trip or trip.status != "active":
            raise HTTPException(status_code=400, detail="SOS trip must be active")
        recurring = _recurring_manifest(trip, db, [user.id]) if user.role == models.UserRole.passenger else []
        if user.organization_id != trip.route.organization_id and not recurring:
            raise HTTPException(status_code=404, detail="Trip not found")
        if user.role == models.UserRole.driver and trip.driver_id != user.id:
            raise HTTPException(status_code=403, detail="You can only raise an SOS for your own trip")
        if user.role == models.UserRole.passenger:
            if trip.service_date is None:
                raise HTTPException(status_code=403, detail="You are not booked on this trip")
            booking = db.query(models.Booking.id).filter(
                models.Booking.passenger_id == user.id,
                models.Booking.trip_id == trip.id,
                models.Booking.service_date == trip.service_date,
                models.Booking.service_date.is_not(None),
                models.Booking.status == "confirmed",
                models.Booking.is_synthetic.is_(False),
            ).first()
            if not booking and not recurring:
                raise HTTPException(status_code=403, detail="You are not booked on this trip")

    alert = models.EmergencyAlert(raised_by_id=user.id, **payload.model_dump())
    db.add(alert)
    db.commit()
    db.refresh(alert)
    if trip:
        notify_trip_audience(
            db,
            trip,
            event_key=f"alert:{alert.id}:sos",
            title="SOS emergency alert",
            message=f"An SOS alert was raised for {trip.route.name}.",
            event_type="sos",
            include_driver=True,
            alert_id=alert.id,
        )
    if trip:
        dated_children = {pid for (pid,) in db.query(models.Booking.passenger_id).filter_by(
            trip_id=trip.id, service_date=trip.service_date, status="confirmed", is_synthetic=False)}
        for row in _recurring_manifest(trip, db):
            if row.passenger_id not in dated_children:
                notify_passenger_and_guardians(
                    db, row.passenger_id, event_key=f"alert:{alert.id}:recurring:{row.passenger_id}",
                    title="SOS emergency alert", message=f"An SOS alert was raised for {trip.route.name}.",
                    event_type="sos", trip_id=trip.id, alert_id=alert.id,
                )
    if user.role == models.UserRole.passenger and trip is None:
        notify_passenger_and_guardians(
            db,
            user.id,
            event_key=f"alert:{alert.id}:sos-raiser",
            title="SOS emergency alert",
            message=f"{user.name} has raised an SOS alert.",
            event_type="sos",
            trip_id=trip.id if trip else None,
            alert_id=alert.id,
        )
    alert_organization_id = trip.route.organization_id if trip else user.organization_id
    admin_ids = {
        admin_id
        for (admin_id,) in db.query(models.User.id).filter(
            models.User.role.in_([
                models.UserRole.super_admin,
                models.UserRole.organization_admin,
                models.UserRole.fleet_manager,
            ]),
            models.User.is_active.is_(True),
            or_(
                models.User.role == models.UserRole.super_admin,
                models.User.organization_id == alert_organization_id,
            ),
        ).all()
    }
    notify_users(
        db,
        admin_ids,
        event_key=f"alert:{alert.id}:admin-sos",
        title="SOS emergency alert",
        message=f"{user.name} raised an emergency alert.",
        event_type="sos",
        trip_id=trip.id if trip else None,
        alert_id=alert.id,
    )
    db.commit()
    return alert


@router.patch("/{alert_id}/acknowledge", response_model=schemas.AlertOut)
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db),
                      admin: models.User = Depends(require_organization_manager())):
    alert = db.get(models.EmergencyAlert, alert_id)
    if not alert:
        raise HTTPException(404, "Alert not found")
    ensure_organization_access(admin, alert.trip.route.organization_id if alert.trip else alert.raised_by.organization_id)
    if alert.status == "resolved":
        raise HTTPException(409, "Alert is already resolved")
    db.query(models.EmergencyAlert).filter_by(id=alert_id, status="open").update({"status": "acknowledged"})
    db.commit()
    db.refresh(alert)
    return alert


@router.patch("/{alert_id}/resolve", response_model=schemas.AlertOut)
def resolve_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_organization_manager()),
):
    alert = db.get(models.EmergencyAlert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert_organization_id = (
        alert.trip.route.organization_id if alert.trip is not None
        else alert.raised_by.organization_id
    )
    ensure_organization_access(admin, alert_organization_id)
    alert.status = "resolved"
    db.commit()
    db.refresh(alert)
    return alert
