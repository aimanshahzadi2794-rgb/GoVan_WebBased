from collections import defaultdict, deque
from datetime import date, datetime, timedelta, timezone
import os
import secrets
import time
from threading import Lock

from jose import JWTError, jwt

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models
from ..auth import ALGORITHM, SECRET_KEY, generate_action_token, hash_action_token, hash_password
from ..database import get_db
from .transport_arrangements import lock_capacity
from ..deps import get_current_user, log_activity, require_organization_manager, require_role, require_super_admin
from ..email_service import send_action_link

router = APIRouter(tags=["driver marketplace"])
EMAIL_TTL = timedelta(hours=24)
_rate_lock = Lock()
_rate_events = defaultdict(deque)


def _limit(request: Request, bucket: str, limit: int, window: int):
    now = time.monotonic()
    key = (request.client.host if request.client else "unknown", bucket)
    with _rate_lock:
        events = _rate_events[key]
        while events and now - events[0] >= window:
            events.popleft()
        if len(events) >= limit:
            raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")
        events.append(now)


class GuardianEmail(BaseModel):
    email: EmailStr


class GuardianEnrollment(BaseModel):
    token: str = Field(min_length=24, max_length=2048)
    name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=10, max_length=72)


@router.post("/guardian-onboarding/request", status_code=202)
def request_guardian_email(payload: GuardianEmail, request: Request, db: Session = Depends(get_db)):
    _limit(request, "guardian_register", 5, 3600)
    email = str(payload.email).lower()
    if not db.query(models.User.id).filter(func.lower(models.User.email) == email).first():
        token = jwt.encode({"aud": "guardian-enrollment", "email": email,
                            "exp": datetime.now(timezone.utc) + EMAIL_TTL}, SECRET_KEY, algorithm=ALGORITHM)
        send_action_link(kind="guardian_enrollment", recipient=email, reference="guardian",
                         token=token, contact_name="parent or guardian")
    return {"message": "If eligible, check your email to finish creating your guardian account."}


@router.post("/guardian-onboarding/complete", status_code=201)
def complete_guardian(payload: GuardianEnrollment, request: Request, db: Session = Depends(get_db)):
    _limit(request, "guardian_complete", 10, 300)
    try:
        claims = jwt.decode(payload.token, SECRET_KEY, algorithms=[ALGORITHM], audience="guardian-enrollment",
                            options={"require_aud": True, "require_exp": True})
        email = claims["email"]
    except (JWTError, KeyError):
        raise HTTPException(status_code=400, detail="Invalid or expired guardian enrollment link")
    if len(payload.password.encode()) > 72 or len(payload.name.strip()) < 2:
        raise HTTPException(status_code=422, detail="Check your name and password length")
    if db.query(models.User.id).filter(func.lower(models.User.email) == email).first():
        raise HTTPException(status_code=409, detail="This account already exists. Please sign in.")
    db.add(models.User(name=payload.name.strip(), email=email, hashed_password=hash_password(payload.password),
                       role=models.UserRole.guardian, organization_id=None, is_active=True))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This account already exists. Please sign in.")
    return {"message": "Guardian account created. You can sign in."}


class DriverSignup(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=10)
    phone: str = Field(min_length=7, max_length=32)


class DriverVerificationResendInput(BaseModel):
    email: EmailStr


class DriverVerificationInput(BaseModel):
    token: str = Field(min_length=24, max_length=256)


class DriverProfileInput(BaseModel):
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    license_number: str | None = Field(default=None, min_length=3, max_length=80)
    license_expiry: date | None = None
    service_area: str | None = Field(default=None, max_length=160)


class DriverReviewInput(BaseModel):
    decision: str
    reason: str | None = Field(default=None, max_length=500)
    identity_checked: bool = False
    license_checked: bool = False
    vehicle_checked: bool = False


class MembershipInviteInput(BaseModel):
    email: EmailStr
    can_view_assigned_work: bool = True
    can_manage_vehicles: bool = False


class MembershipDecisionInput(BaseModel):
    accept: bool


def _issue_driver_verification(db: Session, user: models.User):
    now = datetime.now(timezone.utc)
    db.query(models.DriverEmailVerificationToken).filter(
        models.DriverEmailVerificationToken.user_id == user.id,
        models.DriverEmailVerificationToken.used_at.is_(None),
        models.DriverEmailVerificationToken.revoked_at.is_(None),
    ).update({models.DriverEmailVerificationToken.revoked_at: now}, synchronize_session=False)
    token = generate_action_token()
    db.add(models.DriverEmailVerificationToken(
        user_id=user.id,
        token_hash=hash_action_token(token),
        expires_at=now + EMAIL_TTL,
        created_at=now,
    ))
    db.flush()
    return token


@router.post("/driver-onboarding/register", status_code=202)
def register_independent_driver(payload: DriverSignup, request: Request, db: Session = Depends(get_db)):
    _limit(request, "driver_register", 5, 3600)
    email = str(payload.email).lower()
    exists = db.query(models.User.id).filter(func.lower(models.User.email) == email).first()
    if not exists:
        user = models.User(
            name=payload.name.strip(), email=email, hashed_password=hash_password(payload.password),
            role=models.UserRole.driver, is_active=True, organization_id=None, phone=payload.phone.strip(),
        )
        db.add(user)
        db.flush()
        db.add(models.DriverVerificationProfile(user_id=user.id, status="email_pending"))
        token = _issue_driver_verification(db, user)
        db.commit()
        # Delivery is optional; never return or log the one-time token.
        send_action_link(
            kind="driver_email_verification", recipient=email, reference=str(user.id),
            token=token, contact_name=user.name,
        )
    return {"message": "If this address can be registered, verification instructions will be sent."}


@router.post("/driver-onboarding/verify-email")
def verify_driver_email(payload: DriverVerificationInput, request: Request, db: Session = Depends(get_db)):
    _limit(request, "driver_verify", 10, 300)
    now = datetime.now(timezone.utc)
    token_row = db.query(models.DriverEmailVerificationToken).filter(
        models.DriverEmailVerificationToken.token_hash == hash_action_token(payload.token),
        models.DriverEmailVerificationToken.used_at.is_(None),
        models.DriverEmailVerificationToken.revoked_at.is_(None),
        models.DriverEmailVerificationToken.expires_at > now,
    ).with_for_update().first()
    if token_row is None:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    profile = db.get(models.DriverVerificationProfile, token_row.user_id)
    if profile is None:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")
    token_row.used_at = now
    profile.email_verified_at = now
    profile.status = "profile_incomplete"
    db.commit()
    return {"email_verified": True, "next_step": "complete_profile"}


@router.post("/driver-onboarding/verification-resend", status_code=202)
def resend_driver_verification(payload: DriverVerificationResendInput, request: Request, db: Session = Depends(get_db)):
    _limit(request, "driver_resend", 3, 3600)
    email = str(payload.email).lower()
    user = db.query(models.User).filter(func.lower(models.User.email) == email).first()
    if user and user.role == models.UserRole.driver:
        profile = db.get(models.DriverVerificationProfile, user.id)
        if profile and profile.email_verified_at is None:
            token = _issue_driver_verification(db, user)
            db.commit()
            send_action_link(kind="driver_email_verification", recipient=user.email, reference=str(user.id), token=token, contact_name=user.name)
    return {"message": "If verification is still needed, instructions will be sent."}


@router.get("/driver-onboarding/me")
def driver_onboarding_status(db: Session = Depends(get_db), driver: models.User = Depends(require_role("driver"))):
    profile = db.get(models.DriverVerificationProfile, driver.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Independent driver onboarding profile not found")
    return {
        "user_id": driver.id, "name": driver.name, "email": driver.email,
        "phone": driver.phone, "license_number": driver.license_number,
        "license_expiry": driver.license_expiry, "service_area": profile.service_area,
        "email_verified": profile.email_verified_at is not None, "status": profile.status,
        "review_reason": profile.review_reason if profile.status in {"rejected", "suspended"} else None,
    }


@router.patch("/driver-onboarding/me/profile")
def update_driver_onboarding_profile(payload: DriverProfileInput, db: Session = Depends(get_db), driver: models.User = Depends(require_role("driver"))):
    profile = db.get(models.DriverVerificationProfile, driver.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Independent driver onboarding profile not found")
    if profile.status not in {"profile_incomplete", "rejected"}:
        raise HTTPException(status_code=409, detail="Profile is locked during and after review")
    values = payload.model_dump(exclude_unset=True)
    for key in ("phone", "license_number", "license_expiry"):
        if key in values:
            setattr(driver, key, values[key])
    if "service_area" in values:
        profile.service_area = values["service_area"]
    if profile.status in {"rejected", "profile_incomplete"}:
        profile.status = "profile_incomplete"
    profile.review_reason = None
    db.commit()
    return driver_onboarding_status(db, driver)


@router.post("/driver-onboarding/me/submit")
def submit_driver_for_review(db: Session = Depends(get_db), driver: models.User = Depends(require_role("driver"))):
    profile = db.get(models.DriverVerificationProfile, driver.id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Independent driver onboarding profile not found")
    if profile.email_verified_at is None:
        raise HTTPException(status_code=409, detail="Verify your email before submitting")
    if not driver.phone or not driver.license_number or not driver.license_expiry or not profile.service_area:
        raise HTTPException(status_code=422, detail="Complete phone, license, expiry date and service area first")
    if profile.status not in {"profile_incomplete", "rejected"}:
        raise HTTPException(status_code=409, detail="Profile cannot be submitted in its current state")
    if driver.license_expiry < date.today():
        raise HTTPException(status_code=422, detail="A current driver license is required")
    profile.status = "pending_review"
    profile.submitted_at = datetime.now(timezone.utc)
    profile.review_reason = None
    db.commit()
    log_activity(db, driver, "driver.verification_submitted", "driver_profile", driver.id)
    db.commit()
    return driver_onboarding_status(db, driver)


@router.get("/admin/driver-reviews")
def list_driver_reviews(status: str = "pending_review", db: Session = Depends(get_db), _admin: models.User = Depends(require_super_admin())):
    allowed = {"pending_review", "verified", "rejected", "suspended"}
    if status not in allowed:
        raise HTTPException(status_code=422, detail="Unsupported review status")
    rows = db.query(models.DriverVerificationProfile).filter(models.DriverVerificationProfile.status == status).order_by(models.DriverVerificationProfile.submitted_at).all()
    result = []
    for profile in rows:
        user = db.get(models.User, profile.user_id)
        if user:
            result.append({"user_id": user.id, "name": user.name, "email": user.email, "phone": user.phone,
                           "license_number": user.license_number, "license_expiry": user.license_expiry,
                           "service_area": profile.service_area, "status": profile.status,
                           "submitted_at": profile.submitted_at})
    return result


@router.post("/admin/driver-reviews/{user_id}")
def review_driver(user_id: int, payload: DriverReviewInput, db: Session = Depends(get_db), admin: models.User = Depends(require_super_admin())):
    if payload.decision not in {"approve", "reject"}:
        raise HTTPException(status_code=422, detail="Decision must be approve or reject")
    profile = db.get(models.DriverVerificationProfile, user_id)
    user = db.get(models.User, user_id)
    if profile is None or user is None or profile.status != "pending_review":
        raise HTTPException(status_code=404, detail="Pending driver review not found")
    if profile.email_verified_at is None or not user.license_number or not user.license_expiry:
        raise HTTPException(status_code=409, detail="Verified email and license details are required")
    if payload.decision == "approve" and not all((payload.identity_checked, payload.license_checked, payload.vehicle_checked)):
        raise HTTPException(status_code=409, detail="Confirm identity, license and vehicle evidence review before approval")
    if payload.decision == "reject" and not (payload.reason or "").strip():
        raise HTTPException(status_code=422, detail="A rejection reason is required")
    profile.status = "verified" if payload.decision == "approve" else "rejected"
    profile.reviewed_at = datetime.now(timezone.utc)
    profile.reviewed_by_id = admin.id
    profile.review_reason = (payload.reason or "").strip() or None
    profile.identity_checked = payload.identity_checked
    profile.license_checked = payload.license_checked
    profile.vehicle_checked = payload.vehicle_checked
    log_activity(db, admin, f"driver.verification_{payload.decision}d", "driver_profile", user.id, details={"decision": payload.decision})
    db.commit()
    return {"user_id": user.id, "status": profile.status, "reviewed_at": profile.reviewed_at}


@router.post("/organizations/{organization_id}/driver-invitations", status_code=201)
def invite_driver(organization_id: int, payload: MembershipInviteInput, db: Session = Depends(get_db), manager: models.User = Depends(require_organization_manager())):
    if manager.organization_id != organization_id and manager.role != models.UserRole.super_admin:
        raise HTTPException(status_code=404, detail="Organization not found")
    organization = db.get(models.Organization, organization_id)
    if organization is None or not organization.is_active:
        raise HTTPException(status_code=404, detail="Organization not found")
    driver = db.query(models.User).filter(func.lower(models.User.email) == str(payload.email).lower(), models.User.role == models.UserRole.driver, models.User.is_active.is_(True)).first()
    if driver is None:
        raise HTTPException(status_code=404, detail="Driver account not found")
    membership = db.query(models.OrganizationDriverMembership).filter_by(organization_id=organization_id, driver_user_id=driver.id).first()
    if membership and membership.status in {"invited", "active"}:
        raise HTTPException(status_code=409, detail="A current invitation or membership already exists")
    if membership:
        membership.status = "invited"
        membership.invited_by_id = manager.id
        membership.can_view_assigned_work = payload.can_view_assigned_work
        membership.can_manage_vehicles = payload.can_manage_vehicles
        membership.created_at = datetime.now(timezone.utc)
        membership.decided_at = None
        membership.updated_at = datetime.now(timezone.utc)
    else:
        membership = models.OrganizationDriverMembership(
            organization_id=organization_id, driver_user_id=driver.id, invited_by_id=manager.id,
            status="invited", can_view_assigned_work=payload.can_view_assigned_work,
            can_manage_vehicles=payload.can_manage_vehicles,
        )
        db.add(membership)
    db.commit()
    db.refresh(membership)
    return {"id": membership.id, "organization_id": organization_id, "driver_user_id": driver.id, "status": membership.status}


@router.get("/driver-memberships/me")
def my_driver_memberships(db: Session = Depends(get_db), driver: models.User = Depends(require_role("driver"))):
    rows = db.query(models.OrganizationDriverMembership).filter_by(driver_user_id=driver.id).all()
    return [{"id": m.id, "organization_id": m.organization_id, "organization_name": db.get(models.Organization, m.organization_id).name,
             "status": m.status, "can_view_assigned_work": m.can_view_assigned_work, "can_manage_vehicles": m.can_manage_vehicles} for m in rows]


@router.post("/driver-memberships/me/{membership_id}/respond")
def respond_to_membership(membership_id: int, payload: MembershipDecisionInput, db: Session = Depends(get_db), driver: models.User = Depends(require_role("driver"))):
    membership = db.query(models.OrganizationDriverMembership).filter_by(id=membership_id, driver_user_id=driver.id, status="invited").first()
    if membership is None:
        raise HTTPException(status_code=404, detail="Invitation not found")
    membership.status = "active" if payload.accept else "rejected"
    membership.decided_at = datetime.now(timezone.utc)
    membership.updated_at = membership.decided_at
    db.commit()
    return {"id": membership.id, "status": membership.status, "organization_id": membership.organization_id}


@router.get("/organizations/{organization_id}/driver-memberships")
def organization_driver_memberships(organization_id: int, db: Session = Depends(get_db), manager: models.User = Depends(require_organization_manager())):
    if manager.organization_id != organization_id and manager.role != models.UserRole.super_admin:
        raise HTTPException(status_code=404, detail="Organization not found")
    rows = db.query(models.OrganizationDriverMembership).filter_by(organization_id=organization_id).all()
    return [{"id": m.id, "driver_user_id": m.driver_user_id, "driver_name": db.get(models.User, m.driver_user_id).name,
             "status": m.status, "can_view_assigned_work": m.can_view_assigned_work, "can_manage_vehicles": m.can_manage_vehicles} for m in rows]


@router.post("/organizations/{organization_id}/driver-memberships/{membership_id}/revoke")
def revoke_driver_membership(organization_id: int, membership_id: int, db: Session = Depends(get_db), manager: models.User = Depends(require_organization_manager())):
    if manager.organization_id != organization_id and manager.role != models.UserRole.super_admin:
        raise HTTPException(status_code=404, detail="Organization not found")
    membership = db.query(models.OrganizationDriverMembership).filter_by(id=membership_id, organization_id=organization_id, status="active").first()
    if membership is None:
        raise HTTPException(status_code=404, detail="Active membership not found")
    membership.status = "revoked"
    membership.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": membership.id, "status": membership.status}


class IndependentVehicleInput(BaseModel):
    plate_number: str = Field(min_length=2, max_length=32)
    model: str = Field(min_length=2, max_length=120)
    vehicle_type: str = Field(default="van", max_length=32)
    capacity: int = Field(gt=0, le=100)

class ServiceListingInput(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    organization_id: int | None = Field(default=None, gt=0)
    vehicle_id: int
    pickup_area: str = Field(min_length=2, max_length=160)
    destination_area: str = Field(min_length=2, max_length=160)
    distance_km: float = Field(gt=0, le=1000)
    available_seats: int = Field(gt=0, le=100)
    service_days: list[str] = Field(min_length=1, max_length=7)
    departure_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    return_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    monthly_fare: float = Field(ge=0, le=100000000)

class ListingStatusInput(BaseModel):
    status: str

class FareRecommendationInput(BaseModel):
    distance_km: float = Field(gt=0, le=1000)
    service_days_per_week: int = Field(ge=1, le=7)
    base_rate_per_km: float | None = Field(default=None, gt=0, le=100000)

@router.post("/marketplace/vehicles", status_code=201)
def create_independent_vehicle(payload: IndependentVehicleInput, db: Session = Depends(get_db), driver: models.User = Depends(require_role("driver"))):
    if db.get(models.DriverVerificationProfile, driver.id) is None:
        raise HTTPException(status_code=403, detail="Independent driver onboarding is required")
    vehicle = models.Vehicle(plate_number=payload.plate_number.strip().upper(), model=payload.model.strip(), vehicle_type=payload.vehicle_type, ownership_type="external", capacity=payload.capacity, organization_id=None, owner_user_id=driver.id, status="active")
    db.add(vehicle)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This vehicle plate is already registered") from exc
    db.refresh(vehicle)
    return {"id": vehicle.id, "plate_number": vehicle.plate_number, "model": vehicle.model, "vehicle_type": vehicle.vehicle_type, "capacity": vehicle.capacity, "status": vehicle.status}

@router.get("/marketplace/vehicles")
def list_marketplace_vehicles(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    if user.role == models.UserRole.driver:
        rows = db.query(models.Vehicle).filter_by(owner_user_id=user.id).order_by(models.Vehicle.id).all()
    elif user.role in {models.UserRole.organization_admin, models.UserRole.fleet_manager} and user.organization_id:
        rows = db.query(models.Vehicle).filter_by(organization_id=user.organization_id).order_by(models.Vehicle.id).all()
    else:
        raise HTTPException(status_code=403, detail="A driver or organization manager account is required")
    return [{"id": v.id, "plate_number": v.plate_number, "model": v.model, "vehicle_type": v.vehicle_type, "capacity": v.capacity, "status": v.status} for v in rows]

def _listing_owner(db, user, organization_id):
    if user.role == models.UserRole.driver and organization_id is None:
        if db.get(models.DriverVerificationProfile, user.id) is None:
            raise HTTPException(status_code=403, detail="Independent driver onboarding is required")
        return user.id, None
    if user.role not in {models.UserRole.super_admin, models.UserRole.organization_admin, models.UserRole.fleet_manager}:
        raise HTTPException(status_code=403, detail="Organization manager access is required")
    target = organization_id if user.role == models.UserRole.super_admin else user.organization_id
    if target is None or (organization_id is not None and target != organization_id):
        raise HTTPException(status_code=404, detail="Organization not found")
    organization = db.get(models.Organization, target)
    if organization is None or not organization.is_active:
        raise HTTPException(status_code=404, detail="Organization not found")
    return None, target

def _check_listing_vehicle(db, vehicle_id, owner_user_id, organization_id):
    vehicle = db.get(models.Vehicle, vehicle_id)
    if vehicle is None or (owner_user_id is not None and vehicle.owner_user_id != owner_user_id) or (organization_id is not None and vehicle.organization_id != organization_id):
        raise HTTPException(status_code=404, detail="Vehicle not found")
    if vehicle.status != "active":
        raise HTTPException(status_code=409, detail="Vehicle is inactive")
    return vehicle

def _listing_out(row):
    return {"id": row.id, "title": row.title, "owner_user_id": row.owner_user_id, "organization_id": row.organization_id, "vehicle_id": row.vehicle_id, "pickup_area": row.pickup_area, "destination_area": row.destination_area, "distance_km": row.distance_km, "available_seats": row.available_seats, "service_days": row.service_days.split(","), "departure_time": row.departure_time, "return_time": row.return_time, "monthly_fare": row.monthly_fare, "status": row.status}

@router.post("/marketplace/service-listings", status_code=201)
def create_service_listing(payload: ServiceListingInput, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    owner_user_id, organization_id = _listing_owner(db, user, payload.organization_id)
    vehicle = _check_listing_vehicle(db, payload.vehicle_id, owner_user_id, organization_id)
    if payload.available_seats > vehicle.capacity:
        raise HTTPException(status_code=422, detail="Available seats exceed vehicle capacity")
    allowed_days = {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}
    if any(day not in allowed_days for day in payload.service_days) or len(set(payload.service_days)) != len(payload.service_days):
        raise HTTPException(status_code=422, detail="Service days must be unique weekday abbreviations")
    row = models.ProviderServiceListing(owner_user_id=owner_user_id, organization_id=organization_id, vehicle_id=vehicle.id, title=payload.title.strip(), pickup_area=payload.pickup_area.strip(), destination_area=payload.destination_area.strip(), distance_km=payload.distance_km, available_seats=payload.available_seats, service_days=",".join(payload.service_days), departure_time=payload.departure_time, return_time=payload.return_time, monthly_fare=payload.monthly_fare, status="draft")
    db.add(row); db.commit(); db.refresh(row)
    return _listing_out(row)

@router.get("/marketplace/service-listings/mine")
def list_my_service_listings(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    if user.role == models.UserRole.driver:
        rows = db.query(models.ProviderServiceListing).filter_by(owner_user_id=user.id).order_by(models.ProviderServiceListing.id).all()
    elif user.role in {models.UserRole.organization_admin, models.UserRole.fleet_manager} and user.organization_id:
        rows = db.query(models.ProviderServiceListing).filter_by(organization_id=user.organization_id).order_by(models.ProviderServiceListing.id).all()
    else:
        raise HTTPException(status_code=403, detail="A provider account is required")
    return [_listing_out(row) for row in rows]

def _owned_listing(db, user, listing_id):
    row = db.get(models.ProviderServiceListing, listing_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Listing not found")
    if row.owner_user_id is not None:
        if user.role != models.UserRole.driver or user.id != row.owner_user_id:
            raise HTTPException(status_code=404, detail="Listing not found")
    elif user.role not in {models.UserRole.super_admin, models.UserRole.organization_admin, models.UserRole.fleet_manager} or (user.role != models.UserRole.super_admin and user.organization_id != row.organization_id):
        raise HTTPException(status_code=404, detail="Listing not found")
    return row


@router.patch("/marketplace/service-listings/{listing_id}")
def update_service_listing(listing_id: int, payload: ServiceListingInput,
                           db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    lock_capacity(db)
    row = _owned_listing(db, user, listing_id)
    if payload.organization_id not in {None, row.organization_id}:
        raise HTTPException(404, "Listing not found")
    values = payload.model_dump(exclude={"organization_id"})
    for field in ("title", "pickup_area", "destination_area"):
        values[field] = values[field].strip()
        if not values[field]:
            raise HTTPException(422, f"{field} cannot be blank")
    days = values["service_days"]
    if len(set(days)) != len(days) or not set(days) <= {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}:
        raise HTTPException(422, "Service days must be unique weekday abbreviations")
    values["service_days"] = ",".join(days)
    protected = set(values) - {"title"}
    if any(values[field] != getattr(row, field) for field in protected):
        open_request = db.query(models.TransportArrangement.id).filter(
            models.TransportArrangement.listing_id == row.id,
            models.TransportArrangement.status.in_(["pending", "accepted"]),
        ).first()
        if open_request:
            raise HTTPException(409, "Only the title can change while this listing has open arrangements")
    vehicle = _check_listing_vehicle(db, payload.vehicle_id, row.owner_user_id, row.organization_id)
    if payload.available_seats > vehicle.capacity:
        raise HTTPException(422, "Available seats exceed vehicle capacity")
    for field, value in values.items():
        setattr(row, field, value)
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return _listing_out(row)


@router.patch("/marketplace/service-listings/{listing_id}/status")
def change_listing_status(listing_id: int, payload: ListingStatusInput, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    if payload.status not in {"active", "inactive", "draft"}:
        raise HTTPException(status_code=422, detail="Unsupported listing status")
    row = _owned_listing(db, user, listing_id)
    if payload.status == "active":
        _check_listing_vehicle(db, row.vehicle_id, row.owner_user_id, row.organization_id)
        if row.owner_user_id is not None:
            profile = db.get(models.DriverVerificationProfile, row.owner_user_id)
            if profile is None or profile.status != "verified" or profile.email_verified_at is None:
                raise HTTPException(status_code=403, detail="Driver verification is required before publishing")
        else:
            org = db.get(models.Organization, row.organization_id)
            if org is None or not org.is_active or org.verification_status != "approved":
                raise HTTPException(status_code=403, detail="Organization approval is required before publishing")
    row.status = payload.status; row.updated_at = datetime.now(timezone.utc)
    db.commit(); db.refresh(row)
    return _listing_out(row)

@router.post("/marketplace/fare-recommendation")
def recommend_monthly_fare(payload: FareRecommendationInput, user: models.User = Depends(get_current_user)):
    if user.role not in {models.UserRole.driver, models.UserRole.organization_admin, models.UserRole.fleet_manager, models.UserRole.super_admin}:
        raise HTTPException(status_code=403, detail="A provider account is required")
    rate = payload.base_rate_per_km or float(os.getenv("GOVAN_MARKETPLACE_RATE_PER_KM", "50"))
    monthly = round(payload.distance_km * 2 * payload.service_days_per_week * 4.33 * rate, 2)
    return {"recommended_monthly_fare": monthly, "currency": "PKR", "advisory_only": True, "formula": "one_way_distance_km × 2 trips/day × service_days/week × 4.33 weeks/month × rate_per_km", "assumptions": {"rate_per_km": rate, "weeks_per_month": 4.33, "round_trips_per_day": 1}}
