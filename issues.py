from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, require_roles, write_audit, get_client_ip, notify_central

router = APIRouter(prefix="/api/issues", tags=["Issues / ስህተት ሪፖርት"])


@router.get("", response_model=list[schemas.IssueOut])
def list_issues(status_filter: Optional[str] = None, db: Session = Depends(get_db),
                 user: models.User = Depends(get_current_user)):
    q = db.query(models.Issue)
    if status_filter:
        q = q.filter(models.Issue.status == status_filter)
    return q.order_by(models.Issue.reported_at.desc()).all()


@router.post("", response_model=schemas.IssueOut, status_code=201)
def report_issue(payload: schemas.IssueCreate, request: Request,
                  db: Session = Depends(get_db),
                  user: models.User = Depends(get_current_user)):
    """
    ማንኛውም ተጠቃሚ (data_entry ጨምሮ) በተርሚናል ወይም በመጠለያ ላይ ያለን ስህተት/ጉድለት ሊያሳውቅ ይችላል።
    ይህ ወዲያውኑ ለ central ተቆጣጣሪዎች notification ይልካል (አላርም)።
    """
    entity_name = None
    if payload.entity_type == "terminal":
        obj = db.query(models.Terminal).filter(models.Terminal.id == payload.entity_id).first()
        entity_name = obj.name if obj else None
    elif payload.entity_type == "shelter":
        obj = db.query(models.Shelter).filter(models.Shelter.id == payload.entity_id).first()
        entity_name = obj.name if obj else None
    else:
        raise HTTPException(400, "entity_type must be 'terminal' or 'shelter'")

    issue = models.Issue(
        entity_type=payload.entity_type,
        entity_id=payload.entity_id,
        entity_name=entity_name,
        description=payload.description,
        severity=payload.severity,
        reported_by_id=user.id,
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)

    write_audit(db, user, "report_issue", payload.entity_type, payload.entity_id,
                after_data={"description": payload.description, "severity": payload.severity},
                ip_address=get_client_ip(request))

    notify_central(
        db,
        title=f"አዲስ ስህተት ሪፖርት፦ {entity_name or payload.entity_type}",
        message=f"{user.full_name} ({user.username}) በ{payload.entity_type} #{payload.entity_id} ላይ "
                f"[{payload.severity}] ደረጃ ችግር ሪፖርት አድርጓል፦ {payload.description}",
        related_issue_id=issue.id,
        related_entity_type=payload.entity_type,
        related_entity_id=payload.entity_id,
    )
    return issue


@router.put("/{issue_id}/resolve", response_model=schemas.IssueOut)
def resolve_issue(issue_id: int, payload: schemas.IssueResolve, request: Request,
                   db: Session = Depends(get_db),
                   user: models.User = Depends(require_roles("admin", "central"))):
    """ሴንትራል ባለሞያ ብቻ ሪፖርት የተደረገን ስህተት መዝጋት/ማፅደቅ ይችላል"""
    issue = db.query(models.Issue).filter(models.Issue.id == issue_id).first()
    if not issue:
        raise HTTPException(404, "ይህ ሪፖርት አልተገኘም")
    before = {"status": issue.status.value}
    issue.status = payload.status
    issue.resolution_note = payload.resolution_note
    issue.resolved_by_id = user.id
    import datetime as dt
    issue.resolved_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(issue)
    write_audit(db, user, "resolve_issue", issue.entity_type, issue.entity_id,
                before_data=before, after_data={"status": issue.status.value,
                                                 "resolution_note": payload.resolution_note},
                ip_address=get_client_ip(request))
    return issue
