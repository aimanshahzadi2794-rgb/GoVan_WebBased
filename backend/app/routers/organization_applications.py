from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import secrets
from threading import Lock
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..auth import generate_action_token, hash_action_token, hash_password
from ..database import get_db
from ..deps import log_activity, require_super_admin
from ..email_service import email_delivery_configured, send_action_link

router = APIRouter(prefix="/organization-applications", tags=["organization applications"])
status_bearer = HTTPBearer(auto_error=False)
EMAIL_VERIFICATION_TTL = timedelta(hours=24)
FLEET_MANAGER_ACTIVATION_TTL = timedelta(hours=24)
APPLICANT_STATUS_TTL = timedelta(days=30)


class _PublicRateLimiter:
    """Small per-process first layer; production should also limit at the edge."""

    def __init__(self):
        self._attempts = defaultdict(deque)
        self._lock = Lock()

    def clear(self):
        with self._lock:
            self._attempts.clear()

    def enforce(self, request: Request, action: str, *, limit: int, window_seconds: int):
        client_ip = request.client.host if request.client else "unknown"
        key = (action, client_ip)
        now = time.monotonic()
        with self._lock:
            attempts = self._attempts[key]
            while attempts and now - attempts[0] >= window_seconds:
                attempts.popleft()
            if len(attempts) >= limit:
                retry_after = max(1, int(window_seconds - (now - attempts[0])))
                raise HTTPException(
                    status_code=429,
                    detail="Too many requests. Try again later.",
                    headers={"Retry-After": str(retry_after)},
                )
            attempts.append(now)


public_rate_limiter = _PublicRateLimiter()


def _get_application(db: Session, application_id: int) -> models.OrganizationApplication:
    application = db.get(models.OrganizationApplication, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Organization application not found")
    return application


def _new_application_token(
    db: Session,
    application: models.OrganizationApplication,
    purpose: str,
    expires_at: datetime,
    *,
    user_id: int | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    db.query(models.OrganizationApplicationToken).filter(
        models.OrganizationApplicationToken.application_id == application.id,
        models.OrganizationApplicationToken.purpose == purpose,
        models.OrganizationApplicationToken.used_at.is_(None),
        models.OrganizationApplicationToken.revoked_at.is_(None),
    ).update(
        {models.OrganizationApplicationToken.revoked_at: now},
        synchronize_session=False,
    )
    token = generate_action_token()
    db.add(models.OrganizationApplicationToken(
        application_id=application.id,
        user_id=user_id,
        purpose=purpose,
        token_hash=hash_action_token(token),
        expires_at=expires_at,
    ))
    return token


def _delivery_response_message(configured: bool) -> str:
    if not configured:
        return (
            "Request processed. Email delivery is not configured, so email verification "
            "cannot be completed end-to-end until a real provider is configured."
        )
    return (
        "Request processed. Email delivery is configured; if the application can be processed, "
        "watch the submitted email for verification instructions. This response does not confirm delivery."
    )


def _deliver_verification(application: models.OrganizationApplication, token: str):
    return send_action_link(
        kind="organization_verification",
        recipient=application.contact_email,
        reference=application.reference,
        token=token,
        contact_name=application.contact_person_name,
    )


def _public_status(application: models.OrganizationApplication):
    return schemas.PublicOrganizationApplicationStatus(
        reference=application.reference,
        status=application.status,
        submitted_at=application.submitted_at,
        last_status_update=application.reviewed_at or application.submitted_at,
    )


def _generic_token_error():
    return HTTPException(status_code=401, detail="Unable to access this application")


@router.post(
    "/",
    response_model=schemas.OrganizationApplicationSubmissionOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def submit_organization_application(
    payload: schemas.OrganizationApplicationCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    public_rate_limiter.enforce(request, "submit", limit=10, window_seconds=3600)

    application = db.query(models.OrganizationApplication).filter(
        func.lower(models.OrganizationApplication.organization_name)
        == payload.organization_name.lower(),
        func.lower(models.OrganizationApplication.contact_email) == str(payload.contact_email).lower(),
        models.OrganizationApplication.status == "pending",
    ).first()

    existing_organization = db.query(models.Organization.id).filter(
        func.lower(models.Organization.name) == payload.organization_name.lower(),
        models.Organization.type == payload.organization_type,
    ).first()

    raw_token = None
    if not existing_organization:
        if application is None:
            application = models.OrganizationApplication(
                reference=str(uuid.uuid4()),
                organization_name=payload.organization_name,
                organization_type=payload.organization_type,
                contact_person_name=payload.contact_person_name,
                contact_email=str(payload.contact_email).lower(),
                contact_phone=payload.contact_phone,
                city=payload.city,
                address=payload.address,
                description=payload.description,
                status="pending",
            )
            db.add(application)
            try:
                db.flush()
                db.add(models.ActivityLog(
                    actor_id=None,
                    organization_id=None,
                    action="organization_application.submitted",
                    entity_type="organization_application",
                    entity_id=application.id,
                    details={"reference": application.reference},
                ))
            except IntegrityError:
                db.rollback()
                application = db.query(models.OrganizationApplication).filter(
                    func.lower(models.OrganizationApplication.organization_name)
                    == payload.organization_name.lower(),
                    func.lower(models.OrganizationApplication.contact_email)
                    == str(payload.contact_email).lower(),
                    models.OrganizationApplication.status == "pending",
                ).first()
        if application is not None and application.email_verified_at is None:
            raw_token = _new_application_token(
                db,
                application,
                "email_verification",
                datetime.now(timezone.utc) + EMAIL_VERIFICATION_TTL,
            )
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                # Keep a uniform public response to avoid confirming an existing
                # organization or application to an unverified caller.
                raw_token = None
            if raw_token is not None:
                db.refresh(application)
                _deliver_verification(application, raw_token)
        else:
            db.rollback()

    configured = email_delivery_configured("organization_verification")
    return schemas.OrganizationApplicationSubmissionOut(
        message=_delivery_response_message(configured),
        email_delivery_configured=configured,
    )


@router.post(
    "/verification/resend",
    response_model=schemas.OrganizationApplicationSubmissionOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def resend_application_verification(
    payload: schemas.ApplicantVerificationResendRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    public_rate_limiter.enforce(request, "verification_resend", limit=3, window_seconds=3600)
    application = db.query(models.OrganizationApplication).outerjoin(
        models.OrganizationApplication.workflow_state
    ).filter(
        models.OrganizationApplication.reference == payload.reference,
        func.lower(models.OrganizationApplication.contact_email) == str(payload.email).lower(),
        models.OrganizationApplication.status == "pending",
        or_(
            models.OrganizationApplicationWorkflow.application_id.is_(None),
            models.OrganizationApplicationWorkflow.email_verified_at.is_(None),
        ),
    ).first()
    if application is not None:
        token = _new_application_token(
            db,
            application,
            "email_verification",
            datetime.now(timezone.utc) + EMAIL_VERIFICATION_TTL,
        )
        try:
            db.commit()
            db.refresh(application)
            _deliver_verification(application, token)
        except IntegrityError:
            db.rollback()
    configured = email_delivery_configured("organization_verification")
    return schemas.OrganizationApplicationSubmissionOut(
        message=_delivery_response_message(configured),
        email_delivery_configured=configured,
    )


@router.post("/verify-email", response_model=schemas.ApplicantVerificationOut)
def verify_application_email(
    payload: schemas.ApplicantVerificationRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    public_rate_limiter.enforce(request, "email_verification", limit=10, window_seconds=300)
    now = datetime.now(timezone.utc)
    verification = db.query(models.OrganizationApplicationToken).filter(
        models.OrganizationApplicationToken.token_hash == hash_action_token(payload.token),
        models.OrganizationApplicationToken.purpose == "email_verification",
        models.OrganizationApplicationToken.used_at.is_(None),
        models.OrganizationApplicationToken.revoked_at.is_(None),
        models.OrganizationApplicationToken.expires_at > now,
    ).with_for_update().first()
    if verification is None:
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    application = db.get(models.OrganizationApplication, verification.application_id)
    if application is None or application.status != "pending":
        raise HTTPException(status_code=400, detail="Invalid or expired verification token")

    verification.used_at = now
    application.email_verified_at = application.email_verified_at or now
    status_token = _new_application_token(
        db,
        application,
        "applicant_status",
        now + APPLICANT_STATUS_TTL,
    )
    db.add(models.ActivityLog(
        actor_id=None,
        organization_id=None,
        action="organization_application.email_verified",
        entity_type="organization_application",
        entity_id=application.id,
        details={"reference": application.reference},
    ))
    db.commit()
    return schemas.ApplicantVerificationOut(
        status_access_token=status_token,
        expires_at=now + APPLICANT_STATUS_TTL,
        application=_public_status(application),
    )


@router.get("/{reference}/status", response_model=schemas.PublicOrganizationApplicationStatus)
def get_public_application_status(
    reference: str,
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(status_bearer),
    db: Session = Depends(get_db),
):
    public_rate_limiter.enforce(request, "application_status", limit=60, window_seconds=60)
    if credentials is None:
        raise _generic_token_error()
    now = datetime.now(timezone.utc)
    access = db.query(models.OrganizationApplicationToken).filter(
        models.OrganizationApplicationToken.token_hash == hash_action_token(credentials.credentials),
        models.OrganizationApplicationToken.purpose == "applicant_status",
        models.OrganizationApplicationToken.used_at.is_(None),
        models.OrganizationApplicationToken.revoked_at.is_(None),
        models.OrganizationApplicationToken.expires_at > now,
    ).first()
    application = db.get(models.OrganizationApplication, access.application_id) if access else None
    if application is None or application.reference != reference:
        raise _generic_token_error()
    return _public_status(application)


@router.post("/{application_id}/provision-fleet-manager", response_model=schemas.FleetManagerProvisionOut)
def provision_fleet_manager(
    application_id: int,
    db: Session = Depends(get_db),
    super_admin: models.User = Depends(require_super_admin()),
):
    application = db.query(models.OrganizationApplication).filter(
        models.OrganizationApplication.id == application_id
    ).with_for_update().first()
    if application is None:
        raise HTTPException(status_code=404, detail="Organization application not found")
    if application.status != "approved" or application.email_verified_at is None:
        raise HTTPException(status_code=409, detail="Only verified, approved applications can be provisioned")
    if application.organization_id is None:
        raise HTTPException(status_code=409, detail="Approved application has no linked organization")
    organization = db.get(models.Organization, application.organization_id)
    if organization is None or not organization.is_active:
        raise HTTPException(status_code=409, detail="The linked organization is unavailable")

    user = db.get(models.User, application.fleet_manager_id) if application.fleet_manager_id else None
    first_provision = user is None
    if user is not None:
        if (
            user.role != models.UserRole.fleet_manager
            or user.organization_id != application.organization_id
            or user.email.lower() != application.contact_email.lower()
        ):
            raise HTTPException(status_code=409, detail="Existing provisioning does not match this application")
        if user.is_active:
            return schemas.FleetManagerProvisionOut(
                application_reference=application.reference,
                user_id=user.id,
                email=user.email,
                role="fleet_manager",
                organization_id=organization.id,
                is_active=True,
                activation_email_status="already_active",
            )
    else:
        email_conflict = db.query(models.User.id).filter(
            func.lower(models.User.email) == application.contact_email.lower()
        ).first()
        if email_conflict:
            raise HTTPException(status_code=409, detail="The contact email is already assigned to a GoVan account")
        user = models.User(
            name=application.contact_person_name,
            email=application.contact_email.lower(),
            # Unpredictable password material is discarded. The inactive user
            # cannot log in until activation replaces this hash.
            hashed_password=hash_password(secrets.token_urlsafe(64)),
            role=models.UserRole.fleet_manager,
            is_active=False,
            organization_id=organization.id,
            phone=application.contact_phone,
        )
        db.add(user)
        db.flush()
        application.fleet_manager_id = user.id
        application.provisioned_at = datetime.now(timezone.utc)
        application.provisioned_by_id = super_admin.id

    activation_token = _new_application_token(
        db,
        application,
        "fleet_manager_activation",
        datetime.now(timezone.utc) + FLEET_MANAGER_ACTIVATION_TTL,
        user_id=user.id,
    )
    log_activity(
        db,
        super_admin,
        "organization_application.fleet_manager_provisioned" if first_provision else "fleet_manager.activation_resent",
        "organization_application",
        application.id,
        organization_id=organization.id,
        details={"reference": application.reference, "user_id": user.id},
    )
    try:
        db.commit()
        db.refresh(user)
        db.refresh(application)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Provisioning conflicted with another account request; retry") from exc

    delivery = send_action_link(
        kind="fleet_manager_activation",
        recipient=user.email,
        reference=application.reference,
        token=activation_token,
        contact_name=user.name,
    )
    log_activity(
        db,
        super_admin,
        "fleet_manager.activation_email_delivery",
        "organization_application",
        application.id,
        organization_id=organization.id,
        details={"reference": application.reference, "delivery_status": delivery.status},
    )
    db.commit()
    return schemas.FleetManagerProvisionOut(
        application_reference=application.reference,
        user_id=user.id,
        email=user.email,
        role="fleet_manager",
        organization_id=organization.id,
        is_active=False,
        activation_email_status=delivery.status,
    )


@router.post("/activate-fleet-manager")
def activate_fleet_manager(
    payload: schemas.FleetManagerActivationRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    public_rate_limiter.enforce(request, "manager_activation", limit=10, window_seconds=300)
    now = datetime.now(timezone.utc)
    token_record = db.query(models.OrganizationApplicationToken).filter(
        models.OrganizationApplicationToken.token_hash == hash_action_token(payload.token),
        models.OrganizationApplicationToken.purpose == "fleet_manager_activation",
        models.OrganizationApplicationToken.used_at.is_(None),
        models.OrganizationApplicationToken.revoked_at.is_(None),
        models.OrganizationApplicationToken.expires_at > now,
    ).with_for_update().first()
    if token_record is None:
        raise HTTPException(status_code=400, detail="Invalid or expired activation token")
    application = db.get(models.OrganizationApplication, token_record.application_id)
    user = db.get(models.User, token_record.user_id) if token_record.user_id else None
    if (
        application is None
        or user is None
        or application.status != "approved"
        or application.fleet_manager_id != user.id
        or user.role != models.UserRole.fleet_manager
        or user.organization_id != application.organization_id
        or user.is_active
    ):
        raise HTTPException(status_code=400, detail="Invalid or expired activation token")

    token_record.used_at = now
    user.hashed_password = hash_password(payload.password)
    user.is_active = True
    db.query(models.OrganizationApplicationToken).filter(
        models.OrganizationApplicationToken.user_id == user.id,
        models.OrganizationApplicationToken.purpose == "fleet_manager_activation",
        models.OrganizationApplicationToken.id != token_record.id,
        models.OrganizationApplicationToken.used_at.is_(None),
        models.OrganizationApplicationToken.revoked_at.is_(None),
    ).update(
        {models.OrganizationApplicationToken.revoked_at: now},
        synchronize_session=False,
    )
    log_activity(
        db,
        user,
        "fleet_manager.activated",
        "organization_application",
        application.id,
        organization_id=application.organization_id,
        details={"reference": application.reference, "user_id": user.id},
    )
    db.commit()
    return {"message": "Fleet Manager account activated. Sign in using the password you just set."}


@router.get("/", response_model=list[schemas.OrganizationApplicationOut])
def list_organization_applications(
    application_status: str | None = Query(default=None, alias="status", pattern="^(pending|approved|rejected)$"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    reviewer: models.User = Depends(require_super_admin()),
):
    query = db.query(models.OrganizationApplication)
    if application_status is not None:
        query = query.filter(models.OrganizationApplication.status == application_status)
    return query.order_by(
        models.OrganizationApplication.submitted_at.desc(),
        models.OrganizationApplication.id.desc(),
    ).offset(offset).limit(limit).all()


@router.get("/{application_id}", response_model=schemas.OrganizationApplicationOut)
def get_organization_application(
    application_id: int,
    db: Session = Depends(get_db),
    reviewer: models.User = Depends(require_super_admin()),
):
    return _get_application(db, application_id)


@router.post("/{application_id}/approve", response_model=schemas.OrganizationApplicationOut)
def approve_organization_application(
    application_id: int,
    db: Session = Depends(get_db),
    reviewer: models.User = Depends(require_super_admin()),
):
    application = _get_application(db, application_id)
    if application.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending applications can be approved")
    if application.email_verified_at is None:
        raise HTTPException(status_code=409, detail="Applicant email must be verified before approval")

    existing = db.query(models.Organization.id).filter(
        func.lower(models.Organization.name) == application.organization_name.lower(),
        models.Organization.type == application.organization_type,
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="An organization with this name and type already exists; reconcile it before approval",
        )

    now = datetime.now(timezone.utc)
    transitioned = db.query(models.OrganizationApplication).filter(
        models.OrganizationApplication.id == application.id,
        models.OrganizationApplication.status == "pending",
    ).update(
        {
            models.OrganizationApplication.status: "approved",
            models.OrganizationApplication.reviewed_at: now,
            models.OrganizationApplication.reviewed_by_id: reviewer.id,
        },
        synchronize_session=False,
    )
    if transitioned != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Only pending applications can be approved")
    db.expire(application)
    application = db.get(models.OrganizationApplication, application_id)

    organization = models.Organization(
        name=application.organization_name,
        type=application.organization_type,
        contact_email=application.contact_email,
        verification_status="approved",
    )
    db.add(organization)
    db.flush()
    application.organization_id = organization.id
    log_activity(
        db,
        reviewer,
        "organization.created_from_application",
        "organization",
        organization.id,
        organization_id=organization.id,
        details={"application_reference": application.reference},
    )
    log_activity(
        db,
        reviewer,
        "organization_application.approved",
        "organization_application",
        application.id,
        organization_id=organization.id,
        details={"reference": application.reference, "organization_id": organization.id},
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This application conflicts with an existing organization or review",
        ) from exc
    db.refresh(application)
    return application


@router.post("/{application_id}/reject", response_model=schemas.OrganizationApplicationOut)
def reject_organization_application(
    application_id: int,
    payload: schemas.OrganizationApplicationReject,
    db: Session = Depends(get_db),
    reviewer: models.User = Depends(require_super_admin()),
):
    application = _get_application(db, application_id)
    if application.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending applications can be rejected")

    now = datetime.now(timezone.utc)
    transitioned = db.query(models.OrganizationApplication).filter(
        models.OrganizationApplication.id == application.id,
        models.OrganizationApplication.status == "pending",
    ).update(
        {
            models.OrganizationApplication.status: "rejected",
            models.OrganizationApplication.reviewed_at: now,
            models.OrganizationApplication.reviewed_by_id: reviewer.id,
            models.OrganizationApplication.rejection_reason: payload.rejection_reason,
        },
        synchronize_session=False,
    )
    if transitioned != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Only pending applications can be rejected")
    db.expire(application)
    application = db.get(models.OrganizationApplication, application_id)
    log_activity(
        db,
        reviewer,
        "organization_application.rejected",
        "organization_application",
        application.id,
        details={"reference": application.reference, "reason": payload.rejection_reason},
    )
    db.commit()
    db.refresh(application)
    return application
