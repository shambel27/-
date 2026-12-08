from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, require_roles, write_audit, get_client_ip

router = APIRouter(prefix="/api/shelters", tags=["Shelters / መጠለያ"])


def _check_subcity_scope(user: models.User, sub_city: Optional[str]):
    if user.role == models.RoleEnum.data_entry:
        if user.sub_city and sub_city and user.sub_city != sub_city:
            raise HTTPException(403, "የራስህን ክ/ከተማ መረጃ ብቻ ነው ማስገባት የምትችለው")


@router.get("", response_model=list[schemas.ShelterOut])
def list_shelters(
    sub_city: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    q: Optional[str] = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    query = db.query(models.Shelter).filter(models.Shelter.is_deleted.is_(False))
    if sub_city:
        query = query.filter(models.Shelter.sub_city == sub_city)
    if status_filter:
        query = query.filter(models.Shelter.status == status_filter)
    if q:
        query = query.filter(models.Shelter.name.ilike(f"%{q}%"))
    return query.order_by(models.Shelter.id).all()


@router.get("/{shelter_id}", response_model=schemas.ShelterOut)
def get_shelter(shelter_id: int, db: Session = Depends(get_db),
                 user: models.User = Depends(get_current_user)):
    s = db.query(models.Shelter).filter(models.Shelter.id == shelter_id,
                                         models.Shelter.is_deleted.is_(False)).first()
    if not s:
        raise HTTPException(404, "መጠለያ አልተገኘም")
    return s


@router.post("", response_model=schemas.ShelterOut, status_code=201)
def create_shelter(payload: schemas.ShelterCreate, request: Request,
                    db: Session = Depends(get_db),
                    user: models.User = Depends(require_roles("admin", "central", "data_entry"))):
    _check_subcity_scope(user, payload.sub_city)
    s = models.Shelter(**payload.model_dump(), created_by_id=user.id, updated_by_id=user.id)
    db.add(s)
    db.commit()
    db.refresh(s)
    write_audit(db, user, "create", "shelter", s.id, after_data=payload.model_dump(mode="json"),
                ip_address=get_client_ip(request))
    return s


@router.put("/{shelter_id}", response_model=schemas.ShelterOut)
def update_shelter(shelter_id: int, payload: schemas.ShelterUpdate, request: Request,
                    db: Session = Depends(get_db),
                    user: models.User = Depends(require_roles("admin", "central", "data_entry"))):
    s = db.query(models.Shelter).filter(models.Shelter.id == shelter_id,
                                         models.Shelter.is_deleted.is_(False)).first()
    if not s:
        raise HTTPException(404, "መጠለያ አልተገኘም")
    _check_subcity_scope(user, s.sub_city)
    before = schemas.ShelterOut.model_validate(s).model_dump(mode="json")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(s, k, v)
    s.updated_by_id = user.id
    db.commit()
    db.refresh(s)
    after = schemas.ShelterOut.model_validate(s).model_dump(mode="json")
    write_audit(db, user, "update", "shelter", s.id, before_data=before, after_data=after,
                ip_address=get_client_ip(request))
    return s


@router.delete("/{shelter_id}", status_code=204)
def delete_shelter(shelter_id: int, request: Request, db: Session = Depends(get_db),
                    user: models.User = Depends(require_roles("admin", "central"))):
    s = db.query(models.Shelter).filter(models.Shelter.id == shelter_id).first()
    if not s:
        raise HTTPException(404, "መጠለያ አልተገኘም")
    s.is_deleted = True
    db.commit()
    write_audit(db, user, "delete", "shelter", s.id, before_data={"name": s.name},
                ip_address=get_client_ip(request))
    return None


@router.get("/{shelter_id}/history", response_model=list[schemas.AuditLogOut])
def shelter_history(shelter_id: int, db: Session = Depends(get_db),
                     user: models.User = Depends(get_current_user)):
    return (db.query(models.AuditLog)
            .filter(models.AuditLog.entity_type == "shelter",
                    models.AuditLog.entity_id == shelter_id)
            .order_by(models.AuditLog.created_at.desc()).all())
