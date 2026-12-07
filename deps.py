from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .database import get_db
from .auth import decode_access_token
from . import models

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> models.User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="ማረጋገጥ አልተቻለም (Could not validate credentials)",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    user = db.query(models.User).filter(models.User.id == int(user_id)).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_roles(*roles: str):
    """የተወሰኑ ሚናዎች ብቻ እንዲደርሱ የሚገድብ dependency"""
    def checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role.value not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="ይህን ተግባር ለማከናወን በቂ ስልጣን የለህም (Insufficient permissions)",
            )
        return user
    return checker


def get_client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def write_audit(
    db: Session,
    user: models.User | None,
    action: str,
    entity_type: str | None = None,
    entity_id: int | None = None,
    before_data: dict | None = None,
    after_data: dict | None = None,
    ip_address: str | None = None,
):
    """
    ፀረ-ማጭበርበር መዝገብ መፃፊያ — ማንም (admin ጭምር) ከዚህ ውጪ ታሪክን ሊቀይር አይችልም፤
    ይህ ፈንክሽን ብቻ ወደ audit_logs ይፅፋል፣ ምንም update/delete endpoint ለዚህ ሠንጠረዥ የለም።
    """
    log = models.AuditLog(
        user_id=user.id if user else None,
        username=user.username if user else "system",
        role=user.role.value if user else None,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_data=before_data,
        after_data=after_data,
        ip_address=ip_address,
    )
    db.add(log)
    db.commit()


def notify_central(db: Session, title: str, message: str, related_issue_id=None,
                    related_entity_type=None, related_entity_id=None):
    """ለ central እና admin ሚና ባለቤቶች ማንቂያ (notification) መፍጠሪያ"""
    notif = models.Notification(
        target_role=models.RoleEnum.central,
        title=title,
        message=message,
        related_issue_id=related_issue_id,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
    )
    db.add(notif)
    db.commit()
