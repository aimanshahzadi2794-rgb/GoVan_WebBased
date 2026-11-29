from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import log_activity, require_super_admin

router = APIRouter(prefix="/organization-applications", tags=["organization applications"])


def _get_application(db: Session, application_id: int) -> models.OrganizationApplication:
    application = db.get(models.OrganizationApplication, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Organization application not found")
    return application


@router.post(
    "/",
    response_model=schemas.OrganizationApplicationSubmissionOut,
    status_code=status.HTTP_201_CREATED,
)
def submit_organization_application(
    payload: schemas.OrganizationApplicationCreate,
    db: Session = Depends(get_db),
):
    duplicate_pending = db.query(models.OrganizationApplication.id).filter(
        func.lower(models.OrganizationApplication.organization_name)
        == payload.organization_name.lower(),
        func.lower(models.OrganizationApplication.contact_email) == str(payload.contact_email).lower(),
        models.OrganizationApplication.status == "pending",
    ).first()
    if duplicate_pending:
        raise HTTPException(
            status_code=409,
            detail="A pending application already exists for this organization and contact email",
        )

    existing_organization = db.query(models.Organization.id).filter(
        func.lower(models.Organization.name) == payload.organization_name.lower(),
        models.Organization.type == payload.organization_type,
    ).first()
    if existing_organization:
        raise HTTPException(
            status_code=409,
            detail="An organization with this name and type is already registered",
        )

    application = models.OrganizationApplication(
        reference=str(uuid.uuid4()),
        organization_name=payload.organization_name,
        organization_type=payload.organization_type,
        contact_person_name=payload.contact_person_name,
        contact_email=str(payload.contact_email),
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
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A pending application already exists for this organization and contact email",
        ) from exc
    db.refresh(application)
    return application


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
