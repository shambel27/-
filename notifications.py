from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["Notifications / ማንቂያ"])


@router.get("", response_model=list[schemas.NotificationOut])
def list_notifications(unread_only: bool = False, db: Session = Depends(get_db),
                        user: models.User = Depends(get_current_user)):
    # admin ሁልጊዜ የ central ማንቂያዎችንም ማየት ይችላል (ከፍተኛ ተቆጣጣሪ ስለሆነ)
    role_filters = [models.Notification.target_role == user.role,
                     models.Notification.target_user_id == user.id]
    if user.role == models.RoleEnum.admin:
        role_filters.append(models.Notification.target_role == models.RoleEnum.central)

    q = db.query(models.Notification).filter(or_(*role_filters))
    if unread_only:
        q = q.filter(models.Notification.is_read.is_(False))
    return q.order_by(models.Notification.created_at.desc()).limit(200).all()


@router.put("/{notification_id}/read", response_model=schemas.NotificationOut)
def mark_read(notification_id: int, db: Session = Depends(get_db),
              user: models.User = Depends(get_current_user)):
    n = db.query(models.Notification).filter(models.Notification.id == notification_id).first()
    if not n:
        raise HTTPException(404, "ማንቂያ አልተገኘም")
    n.is_read = True
    db.commit()
    db.refresh(n)
    return n
