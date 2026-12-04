import logging
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError

from .. import models, schemas
from ..email_service import send_action_link
from .driver_marketplace import _limit
from ..database import get_db
from ..auth import hash_action_token, hash_password, verify_password, create_access_token
from ..deps import get_current_user, log_activity

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)
PASSWORD_RESET_EXPIRE_MINUTES = 30
ADMIN_BOOTSTRAP_TOKEN_ENV = "GOVAN_ADMIN_BOOTSTRAP_TOKEN"
ADMIN_BOOTSTRAP_MIN_TOKEN_LENGTH = 32


def _password_reset_hash(token: str) -> str:
    return hash_action_token(token)


def _admin_bootstrap_token() -> str | None:
    token = os.getenv(ADMIN_BOOTSTRAP_TOKEN_ENV, "").strip()
    if len(token) < ADMIN_BOOTSTRAP_MIN_TOKEN_LENGTH:
        return None
    return token


def _lock_admin_bootstrap(db: Session) -> None:
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        # Serialize the empty-database check and insert across connections.
        db.execute(text("BEGIN IMMEDIATE"))
    elif dialect == "postgresql":
        # The transaction lock is shared by every backend worker/process.
        db.execute(text("SELECT pg_advisory_xact_lock(:namespace, :resource)"), {
            "namespace": 0x4756,
            "resource": 0x41444D,
        })
    else:
        raise HTTPException(
            status_code=503,
            detail="Administrator bootstrap is not supported by this database backend",
        )


@router.get("/bootstrap-status")
def bootstrap_status(db: Session = Depends(get_db)):
    has_super_admin = db.query(models.User.id).filter(
        models.User.role == models.UserRole.super_admin
    ).first() is not None
    legacy_admin_present = db.query(models.User.id).filter(
        models.User.role == models.UserRole.admin
    ).first() is not None
    return {
        "needs_first_admin": not has_super_admin,
        "admin_bootstrap_enabled": bool(_admin_bootstrap_token()),
        "legacy_admin_present": legacy_admin_present,
    }


@router.post("/bootstrap-admin", response_model=schemas.UserOut, status_code=201)
def bootstrap_admin(
    payload: schemas.AdminBootstrapCreate,
    db: Session = Depends(get_db),
    bootstrap_token: str | None = Header(default=None, alias="X-GoVan-Bootstrap-Token"),
):
    configured_token = _admin_bootstrap_token()
    if configured_token is None:
        raise HTTPException(
            status_code=503,
            detail="Initial administrator setup is disabled; configure GOVAN_ADMIN_BOOTSTRAP_TOKEN",
        )
    if bootstrap_token is None or not secrets.compare_digest(
        configured_token.encode("utf-8"), bootstrap_token.strip().encode("utf-8")
    ):
        raise HTTPException(status_code=403, detail="Invalid administrator bootstrap token")

    _lock_admin_bootstrap(db)
    existing_admin = db.query(models.User.id).filter(
        models.User.role == models.UserRole.super_admin
    ).first()
    if existing_admin:
        raise HTTPException(status_code=403, detail="The first Super Admin has already been created")

    existing_email = db.query(models.User.id).filter(
        models.User.email == payload.email
    ).first()
    if existing_email:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = models.User(
        name=payload.name,
        email=str(payload.email),
        hashed_password=hash_password(payload.password),
        role=models.UserRole.super_admin,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/organization-options", response_model=list[schemas.OrganizationSignupOptionOut])
def organization_signup_options(db: Session = Depends(get_db)):
    return (
        db.query(models.Organization)
        .filter(models.Organization.is_active.is_(True))
        .order_by(models.Organization.name, models.Organization.id)
        .all()
    )


@router.post("/member-signup", response_model=schemas.OrganizationMemberRequestOut, status_code=202)
def request_organization_membership(payload: schemas.OrganizationMemberSignup, db: Session = Depends(get_db)):
    organization = db.get(models.Organization, payload.organization_id)
    if organization is None or not organization.is_active:
        raise HTTPException(status_code=404, detail="Active organization not found")
    email = str(payload.email).lower()
    if db.query(models.User.id).filter(func.lower(models.User.email) == email).first():
        raise HTTPException(status_code=409, detail="This email already has a GoVan account. Sign in instead.")
    if db.query(models.OrganizationMemberRequest.id).filter(
        func.lower(models.OrganizationMemberRequest.email) == email,
        models.OrganizationMemberRequest.status == "pending",
    ).first():
        raise HTTPException(status_code=409, detail="A signup request for this email is already awaiting approval.")
    request = models.OrganizationMemberRequest(
        name=payload.name.strip(), email=email, password_hash=hash_password(payload.password),
        role=payload.role, organization_id=organization.id,
    )
    db.add(request)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="A signup request for this email is already awaiting approval.") from exc
    db.refresh(request)
    return request


@router.post(
    "/organization-admin-signup",
    response_model=schemas.OrganizationAdminSignupOut,
    status_code=201,
)
def create_organization_admin_account(
    payload: schemas.OrganizationAdminSignup,
    db: Session = Depends(get_db),
):
    organization = db.get(models.Organization, payload.organization_id)
    if organization is None or not organization.is_active:
        raise HTTPException(status_code=404, detail="Active organization not found")

    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Name cannot be empty")
    email = str(payload.email).lower()
    applications = db.query(models.OrganizationApplication).filter(
        func.lower(models.OrganizationApplication.contact_email) == email
    )
    approved_application = applications.filter(
        models.OrganizationApplication.status == "approved",
        models.OrganizationApplication.organization_id == organization.id,
    ).order_by(models.OrganizationApplication.reviewed_at.desc()).first()

    if approved_application is None:
        approved_for_another_org = applications.filter(
            models.OrganizationApplication.status == "approved"
        ).first()
        if approved_for_another_org:
            raise HTTPException(
                status_code=403,
                detail="This email was approved for a different organization. Select the organization from its approved application.",
            )
        if applications.filter(models.OrganizationApplication.status == "pending").first():
            raise HTTPException(
                status_code=403,
                detail="This organization application is still awaiting Super Admin approval.",
            )
        if applications.filter(models.OrganizationApplication.status == "rejected").first():
            raise HTTPException(
                status_code=403,
                detail="This email was not approved by the Super Admin.",
            )
        raise HTTPException(
            status_code=403,
            detail="This email is not approved by the Super Admin for the selected organization.",
        )

    existing_user = db.query(models.User).filter(
        func.lower(models.User.email) == email
    ).first()
    reused_pending_account = False
    if existing_user:
        reusable_admin_request = (
            existing_user.role == models.UserRole.organization_admin
            and existing_user.organization_id in (None, organization.id)
            and not existing_user.is_active
        )
        reusable_provisioned_contact = (
            existing_user.role == models.UserRole.fleet_manager
            and existing_user.organization_id in (None, organization.id)
            and not existing_user.is_active
        )
        if reusable_admin_request or reusable_provisioned_contact:
            existing_user.name = name
            existing_user.hashed_password = hash_password(payload.password)
            existing_user.role = models.UserRole.organization_admin
            existing_user.is_active = True
            existing_user.organization_id = organization.id
            existing_user.phone = approved_application.contact_phone
            if reusable_provisioned_contact:
                db.query(models.OrganizationApplicationWorkflow).filter(
                    models.OrganizationApplicationWorkflow.fleet_manager_id == existing_user.id
                ).update(
                    {
                        models.OrganizationApplicationWorkflow.fleet_manager_id: None,
                        models.OrganizationApplicationWorkflow.provisioned_at: None,
                        models.OrganizationApplicationWorkflow.provisioned_by_id: None,
                    },
                    synchronize_session=False,
                )
                db.query(models.OrganizationApplicationToken).filter(
                    models.OrganizationApplicationToken.user_id == existing_user.id,
                    models.OrganizationApplicationToken.purpose == "fleet_manager_activation",
                    models.OrganizationApplicationToken.used_at.is_(None),
                    models.OrganizationApplicationToken.revoked_at.is_(None),
                ).update(
                    {models.OrganizationApplicationToken.revoked_at: datetime.now(timezone.utc)},
                    synchronize_session=False,
                )
            user = existing_user
            reused_pending_account = True
        elif (
            existing_user.role == models.UserRole.organization_admin
            and existing_user.organization_id == organization.id
            and existing_user.is_active
        ):
            raise HTTPException(
                status_code=409,
                detail="An active account already exists for this email. Sign in instead.",
            )
        else:
            raise HTTPException(
                status_code=409,
                detail="This email already has a GoVan account. Sign in or contact the Super Admin.",
            )
    else:
        user = models.User(
            name=name,
            email=email,
            hashed_password=hash_password(payload.password),
            role=models.UserRole.organization_admin,
            organization_id=organization.id,
            is_active=True,
            phone=approved_application.contact_phone,
        )
        db.add(user)
        db.flush()

    log_activity(
        db,
        user,
        "organization_admin_account.created_from_approved_application",
        "user",
        user.id,
        organization_id=organization.id,
        details={
            "application_reference": approved_application.reference,
            "reused_pending_account": reused_pending_account,
        },
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This email already has a GoVan account") from exc

    return schemas.OrganizationAdminSignupOut(
        message="Organization Admin account created. You can sign in now."
    )


@router.post("/register", response_model=schemas.UserOut, status_code=201)
def register(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    if payload.role in {"admin", "super_admin"}:
        raise HTTPException(
            status_code=403,
            detail="Platform administrators must be created through the authorized bootstrap flow",
        )
    if payload.role in {"passenger", "driver", "guardian"}:
        raise HTTPException(
            status_code=403,
            detail="Choose an organization and submit a signup request for its admin approval",
        )
    if payload.role in {"organization_admin", "fleet_manager"}:
        raise HTTPException(
            status_code=403,
            detail="Organization administrators and fleet managers must use their approval or provisioning flow",
        )

    if payload.organization_id is not None:
        raise HTTPException(
            status_code=403,
            detail="Organization assignment must be performed by an administrator",
        )

    existing = db.query(models.User).filter(models.User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = models.User(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=models.UserRole(payload.role),
        organization_id=payload.organization_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # OAuth2PasswordRequestForm uses "username" as the field name; we treat it as email.
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        pending = db.query(models.OrganizationMemberRequest).filter(
            func.lower(models.OrganizationMemberRequest.email) == form_data.username.lower(),
            models.OrganizationMemberRequest.status == "pending",
        ).first()
        if pending and pending.password_hash and verify_password(form_data.password, pending.password_hash):
            raise HTTPException(status_code=403, detail="Your signup request is awaiting organization admin approval.")
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account is inactive")
    if user.role == models.UserRole.driver:
        driver_profile = db.get(models.DriverVerificationProfile, user.id)
        if driver_profile is not None and driver_profile.email_verified_at is None:
            raise HTTPException(status_code=403, detail="Verify your email before signing in")
    if user.organization_id is not None:
        organization = db.get(models.Organization, user.organization_id)
        if organization is None or not organization.is_active:
            raise HTTPException(status_code=403, detail="This organization is suspended")
    token = create_access_token(subject=str(user.id), role=user.role.value)
    return schemas.Token(access_token=token, user=user)


@router.post("/forgot-password")
def forgot_password(payload: schemas.ForgotPasswordRequest, request: Request, db: Session = Depends(get_db)):
    _limit(request, "password_reset", 20, 3600)
    user = db.query(models.User).filter(
        models.User.email == payload.email,
        models.User.is_active.is_(True),
    ).first()
    if user:
        now = datetime.now(timezone.utc)
        reset_token = secrets.token_urlsafe(32)
        db.query(models.PasswordResetToken).filter(
            models.PasswordResetToken.user_id == user.id,
            models.PasswordResetToken.used_at.is_(None),
        ).update(
            {models.PasswordResetToken.used_at: now},
            synchronize_session=False,
        )
        db.add(models.PasswordResetToken(
            user_id=user.id,
            token_hash=_password_reset_hash(reset_token),
            expires_at=now + timedelta(minutes=PASSWORD_RESET_EXPIRE_MINUTES),
        ))
        db.commit()
        send_action_link(kind="password_reset", recipient=user.email, reference=str(user.id),
                         token=reset_token, contact_name=user.name)

    return {"message": "If an active account exists for that email, a password reset link has been generated."}


@router.post("/reset-password")
def reset_password(payload: schemas.ResetPasswordRequest, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    reset_record = db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.token_hash == _password_reset_hash(payload.token),
        models.PasswordResetToken.used_at.is_(None),
        models.PasswordResetToken.expires_at > now,
    ).first()
    if not reset_record or not reset_record.user.is_active:
        raise HTTPException(status_code=400, detail="Invalid or expired password reset token")

    reset_record.user.hashed_password = hash_password(payload.password)
    reset_record.used_at = now
    db.commit()
    return {"message": "Password has been reset successfully."}


@router.get("/me", response_model=schemas.UserOut)
def me(current_user: models.User = Depends(get_current_user)):
    return current_user
