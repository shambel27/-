from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import require_roles

router = APIRouter(prefix="/api/audit", tags=["Audit / ኦዲት"])


@router.get("", response_model=list[schemas.AuditLogOut])
def list_audit_logs(
    entity_type: Optional[str] = None,
    username: Optional[str] = None,
    limit: int = 200,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_roles("admin", "central")),
):
    """
    ሙሉ ኦዲት ታሪክ — ይህ ገፅ ያለ 'admin' ወይም 'central' ሚና ሊታይ አይችልም።
    ይህ ዝርዝር append-only ነው፤ በ API በኩል ምንም edit/delete endpoint አልተሰጠውም (ፀረ-ማጭበርበር ዋስትና)።
    """
    q = db.query(models.AuditLog)
    if entity_type:
        q = q.filter(models.AuditLog.entity_type == entity_type)
    if username:
        q = q.filter(models.AuditLog.username == username)
    return q.order_by(models.AuditLog.created_at.desc()).limit(limit).all()
