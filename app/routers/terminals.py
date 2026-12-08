from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, require_roles, write_audit, get_client_ip

router = APIRouter(prefix="/api/terminals", tags=["Terminals / ተርሚናል"])


def _check_subcity_scope(user: models.User, sub_city: Optional[str]):
    """data_entry ተጠቃሚ የራሱን ክ/ከተማ ብቻ መቀየር/መፍጠር ይችላል"""
    if user.role == models.RoleEnum.data_entry:
        if user.sub_city and sub_city and user.sub_city != sub_city:
            raise HTTPException(403, "የራስህን ክ/ከተማ መረጃ ብቻ ነው ማስገባት የምትችለው")


@router.get("", response_model=list[schemas.TerminalOut])
def list_terminals(
    sub_city: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    q: Optional[str] = None,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    query = db.query(models.Terminal).filter(models.Terminal.is_deleted.is_(False))
    if sub_city:
        query = query.filter(models.Terminal.sub_city == sub_city)
    if status_filter:
        query = query.filter(models.Terminal.status == status_filter)
    if q:
        query = query.filter(models.Terminal.name.ilike(f"%{q}%"))
    return query.order_by(models.Terminal.id).all()


@router.get("/{terminal_id}", response_model=schemas.TerminalOut)
def get_terminal(terminal_id: int, db: Session = Depends(get_db),
                  user: models.User = Depends(get_current_user)):
    t = db.query(models.Terminal).filter(models.Terminal.id == terminal_id,
                                          models.Terminal.is_deleted.is_(False)).first()
    if not t:
        raise HTTPException(404, "ተርሚናል አልተገኘም")
    return t


@router.post("", response_model=schemas.TerminalOut, status_code=201)
def create_terminal(payload: schemas.TerminalCreate, request: Request,
                     db: Session = Depends(get_db),
                     user: models.User = Depends(require_roles("admin", "central", "data_entry"))):
    _check_subcity_scope(user, payload.sub_city)
    t = models.Terminal(**payload.model_dump(), created_by_id=user.id, updated_by_id=user.id)
    db.add(t)
    db.commit()
    db.refresh(t)
    write_audit(db, user, "create", "terminal", t.id, after_data=payload.model_dump(mode="json"),
                ip_address=get_client_ip(request))
    return t


@router.put("/{terminal_id}", response_model=schemas.TerminalOut)
def update_terminal(terminal_id: int, payload: schemas.TerminalUpdate, request: Request,
                     db: Session = Depends(get_db),
                     user: models.User = Depends(require_roles("admin", "central", "data_entry"))):
    t = db.query(models.Terminal).filter(models.Terminal.id == terminal_id,
                                          models.Terminal.is_deleted.is_(False)).first()
    if not t:
        raise HTTPException(404, "ተርሚናል አልተገኘም")
    _check_subcity_scope(user, t.sub_city)
    before = schemas.TerminalOut.model_validate(t).model_dump(mode="json")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(t, k, v)
    t.updated_by_id = user.id
    db.commit()
    db.refresh(t)
    after = schemas.TerminalOut.model_validate(t).model_dump(mode="json")
    write_audit(db, user, "update", "terminal", t.id, before_data=before, after_data=after,
                ip_address=get_client_ip(request))
    return t


@router.delete("/{terminal_id}", status_code=204)
def delete_terminal(terminal_id: int, request: Request, db: Session = Depends(get_db),
                     user: models.User = Depends(require_roles("admin", "central"))):
    """Soft-delete ብቻ — መረጃ ፈፅሞ ከዳታቤዝ አይጠፋም፣ ለኦዲት ይቀመጣል (ፀረ-ማጭበርበር)"""
    t = db.query(models.Terminal).filter(models.Terminal.id == terminal_id).first()
    if not t:
        raise HTTPException(404, "ተርሚናል አልተገኘም")
    t.is_deleted = True
    db.commit()
    write_audit(db, user, "delete", "terminal", t.id, before_data={"name": t.name},
                ip_address=get_client_ip(request))
    return None


@router.get("/{terminal_id}/history", response_model=list[schemas.AuditLogOut])
def terminal_history(terminal_id: int, db: Session = Depends(get_db),
                      user: models.User = Depends(get_current_user)):
    return (db.query(models.AuditLog)
            .filter(models.AuditLog.entity_type == "terminal",
                    models.AuditLog.entity_id == terminal_id)
            .order_by(models.AuditLog.created_at.desc()).all())
