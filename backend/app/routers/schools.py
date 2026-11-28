"""Authenticated school catalog and tenant/guardian-scoped student profiles."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user

router = APIRouter(tags=["schools and student transport"])


@router.get("/schools", response_model=schemas.SchoolPageOut, summary="List schools")
def list_schools(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: str | None = Query(None, max_length=120),
    db: Session = Depends(get_db),
    _user: models.User = Depends(get_current_user),
):
    """Return the authenticated user's paginated school catalog."""
    query = db.query(models.School)
    if search:
        query = query.filter(models.School.name.ilike(f"%{search.strip()}%"))
    total = query.count()
    items = query.order_by(models.School.name, models.School.id).offset(offset).limit(limit).all()
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/schools/{school_id}", response_model=schemas.SchoolOut, summary="Get school details")
def get_school(
    school_id: int,
    db: Session = Depends(get_db),
    _user: models.User = Depends(get_current_user),
):
    school = db.get(models.School, school_id)
    if school is None:
        raise HTTPException(status_code=404, detail="School not found")
    return school


def _profile_query(db: Session, user: models.User):
    query = db.query(models.StudentTransportProfile).join(
        models.User, models.User.id == models.StudentTransportProfile.user_id
    ).options(
        joinedload(models.StudentTransportProfile.user),
        joinedload(models.StudentTransportProfile.school),
        joinedload(models.StudentTransportProfile.assigned_operator),
        joinedload(models.StudentTransportProfile.assigned_vehicle),
        joinedload(models.StudentTransportProfile.assigned_route),
    ).filter(models.User.role == models.UserRole.passenger, models.User.is_active.is_(True))

    if user.role in {models.UserRole.admin, models.UserRole.super_admin}:
        return query
    if user.role in {models.UserRole.organization_admin, models.UserRole.fleet_manager}:
        if user.organization_id is None:
            return query.filter(models.StudentTransportProfile.assigned_operator_id == -1)
        return query.filter(models.StudentTransportProfile.assigned_operator_id == user.organization_id)
    if user.role == models.UserRole.guardian:
        return query.join(
            models.GuardianLink,
            models.GuardianLink.passenger_id == models.StudentTransportProfile.user_id,
        ).filter(models.GuardianLink.guardian_id == user.id)
    if user.role == models.UserRole.passenger:
        return query.filter(models.StudentTransportProfile.user_id == user.id)
    raise HTTPException(status_code=403, detail="Role is not permitted to view student profiles")


def _profile_out(profile: models.StudentTransportProfile):
    return {
        "student_id": profile.user_id,
        "student_name": profile.user.name,
        "school": profile.school,
        "pickup_latitude": profile.pickup_latitude,
        "pickup_longitude": profile.pickup_longitude,
        "pickup_area": profile.pickup_area,
        "destination_latitude": profile.destination_latitude,
        "destination_longitude": profile.destination_longitude,
        "destination_area": profile.destination_area,
        "preferred_pickup_time": profile.preferred_pickup_time,
        "preferred_dropoff_time": profile.preferred_dropoff_time,
        "student_status": profile.student_status,
        "assigned_operator_id": profile.assigned_operator_id,
        "assigned_operator_name": profile.assigned_operator.name,
        "assigned_vehicle_id": profile.assigned_vehicle_id,
        "assigned_vehicle_plate": profile.assigned_vehicle.plate_number,
        "assigned_route_id": profile.assigned_route_id,
        "assigned_route_name": profile.assigned_route.name,
        "is_synthetic": profile.is_synthetic,
    }


@router.get(
    "/students/transport-profiles",
    response_model=schemas.StudentTransportProfilePageOut,
    summary="List authorized student transport profiles",
)
def list_student_transport_profiles(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    student_id: int | None = Query(None, ge=1),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    query = _profile_query(db, user)
    if student_id is not None:
        query = query.filter(models.StudentTransportProfile.user_id == student_id)
    total = query.count()
    profiles = query.order_by(models.StudentTransportProfile.user_id).offset(offset).limit(limit).all()
    return {"items": [_profile_out(p) for p in profiles], "total": total, "limit": limit, "offset": offset}


@router.get(
    "/students/transport-profiles/{student_id}",
    response_model=schemas.StudentTransportProfileOut,
    summary="Get one authorized student transport profile",
)
def get_student_transport_profile(
    student_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    profile = _profile_query(db, user).filter(
        models.StudentTransportProfile.user_id == student_id
    ).first()
    if profile is None:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return _profile_out(profile)
