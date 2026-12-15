from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.errors import APIError
from app.models import Appointment, Service, User
from app.schemas import ServiceIn, ServiceOut, ServicePatch

router = APIRouter(prefix="/services", tags=["services"])


def _owned_service(db: Session, service_id: int, business_id: int) -> Service:
    service = db.scalar(
        select(Service).where(Service.id == service_id, Service.business_id == business_id)
    )
    if service is None:
        raise APIError(404, "NOT_FOUND", "Service not found.")
    return service


@router.get("", response_model=list[ServiceOut])
def list_services(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[Service]:
    return list(
        db.scalars(
            select(Service).where(Service.business_id == user.business_id).order_by(Service.id)
        ).all()
    )


@router.post("", response_model=ServiceOut, status_code=201)
def create_service(
    body: ServiceIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Service:
    service = Service(
        business_id=user.business_id,
        name=body.name,
        duration_min=body.duration_min,
        price=body.price,
    )
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.patch("/{service_id}", response_model=ServiceOut)
def update_service(
    service_id: int,
    body: ServicePatch,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Service:
    service = _owned_service(db, service_id, user.business_id)
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise APIError(400, "EMPTY_UPDATE", "Nothing to update.")
    for key, value in changes.items():
        setattr(service, key, value)
    db.commit()
    db.refresh(service)
    return service


@router.delete("/{service_id}", status_code=204)
def delete_service(
    service_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    service = _owned_service(db, service_id, user.business_id)
    in_use = db.scalar(
        select(func.count())
        .select_from(Appointment)
        .where(Appointment.service_id == service.id, Appointment.business_id == user.business_id)
    )
    if in_use:
        raise APIError(409, "SERVICE_IN_USE", "This service has appointments, so it can't be deleted.")
    db.delete(service)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise APIError(409, "SERVICE_IN_USE", "This service has appointments, so it can't be deleted.") from None
    return Response(status_code=204)
