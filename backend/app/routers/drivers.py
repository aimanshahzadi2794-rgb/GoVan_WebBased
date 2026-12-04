from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from .. import models, schemas
from ..database import get_db
from ..deps import (
    ensure_organization_access,
    log_activity,
    require_organization_manager,
    require_role,
    scope_organization_query,
    get_current_user,
)

router = APIRouter(prefix="/drivers", tags=["drivers"])


@router.patch("/me/profile", response_model=schemas.UserOut)
def update_driver_profile(
    payload: schemas.DriverProfileUpdate,
    db: Session = Depends(get_db),
    driver: models.User = Depends(require_role("driver")),
):
    if getattr(driver, "_govan_independent_driver", False):
        raise HTTPException(status_code=409, detail="Use the independent driver onboarding profile")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(driver, field, value)
    db.commit()
    db.refresh(driver)
    return driver


@router.get("/", response_model=List[schemas.UserOut], summary="List authorized drivers")
def list_drivers(
    limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
    db: Session = Depends(get_db), user: models.User = Depends(get_current_user),
):
    query = db.query(models.User).filter(models.User.role == models.UserRole.driver).options(
        joinedload(models.User.driver_dataset_profile)
    )
    drivers = scope_organization_query(query, models.User, user).order_by(
        models.User.id
    ).offset(offset).limit(limit).all()
    result = []
    for driver in drivers:
        output = schemas.UserOut.model_validate(driver).model_dump()
        if driver.driver_dataset_profile:
            output["dataset_license_status"] = driver.driver_dataset_profile.license_status
            output["dataset_availability_status"] = driver.driver_dataset_profile.availability_status
        result.append(output)
    return result


@router.patch("/{driver_id}/assign", response_model=schemas.UserOut)
def assign_vehicle(
    driver_id: int,
    payload: schemas.DriverAssign,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_organization_manager()),
):
    driver = db.query(models.User).filter(
        models.User.id == driver_id, models.User.role == models.UserRole.driver
    ).first()
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    ensure_organization_access(admin, driver.organization_id)
    if payload.vehicle_id is not None:
        vehicle = db.get(models.Vehicle, payload.vehicle_id)
        if not vehicle:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        ensure_organization_access(admin, vehicle.organization_id)
        if driver.organization_id != vehicle.organization_id:
            raise HTTPException(status_code=400, detail="Driver and vehicle must belong to the same organization")
    driver.vehicle_id = payload.vehicle_id
    db.commit()
    db.refresh(driver)
    log_activity(
        db, admin, "driver.vehicle_assigned", "user", driver.id,
        organization_id=driver.organization_id, details={"vehicle_id": driver.vehicle_id},
    )
    db.commit()
    return driver
