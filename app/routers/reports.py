from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from .. import models
from ..database import get_db
from ..deps import get_current_user

router = APIRouter(prefix="/api/reports", tags=["Reports / ሪፖርት"])


@router.get("/summary")
def summary(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """ለ Dashboard KPI ካርዶች የሚውል አጠቃላይ ድምር"""
    total_terminals = db.query(models.Terminal).filter(models.Terminal.is_deleted.is_(False)).count()
    total_shelters = db.query(models.Shelter).filter(models.Shelter.is_deleted.is_(False)).count()

    terminals_needing_attention = db.query(models.Terminal).filter(
        models.Terminal.is_deleted.is_(False),
        models.Terminal.status == models.AssetStatusEnum.needs_attention).count()
    shelters_needing_attention = db.query(models.Shelter).filter(
        models.Shelter.is_deleted.is_(False),
        models.Shelter.status == models.AssetStatusEnum.needs_attention).count()

    open_issues = db.query(models.Issue).filter(models.Issue.status == models.IssueStatusEnum.open).count()
    in_review_issues = db.query(models.Issue).filter(models.Issue.status == models.IssueStatusEnum.in_review).count()
    resolved_issues = db.query(models.Issue).filter(models.Issue.status == models.IssueStatusEnum.resolved).count()

    by_subcity_terminals = dict(
        db.query(models.Terminal.sub_city, func.count(models.Terminal.id))
        .filter(models.Terminal.is_deleted.is_(False))
        .group_by(models.Terminal.sub_city).all()
    )
    by_subcity_shelters = dict(
        db.query(models.Shelter.sub_city, func.count(models.Shelter.id))
        .filter(models.Shelter.is_deleted.is_(False))
        .group_by(models.Shelter.sub_city).all()
    )

    return {
        "total_terminals": total_terminals,
        "total_shelters": total_shelters,
        "terminals_needing_attention": terminals_needing_attention,
        "shelters_needing_attention": shelters_needing_attention,
        "open_issues": open_issues,
        "in_review_issues": in_review_issues,
        "resolved_issues": resolved_issues,
        "by_subcity_terminals": by_subcity_terminals,
        "by_subcity_shelters": by_subcity_shelters,
    }


@router.get("/scientific")
def scientific_report(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    """
    ለውሳኔ አሰጣጥ የሚያግዝ ዝርዝር ትንታኔ፦
    - የመሰረተ ልማት ድክመት ምጣኔ በክ/ከተማ
    - አፈፃፀም እና ችግር አዝማሚያ
    """
    total_t = db.query(models.Terminal).filter(models.Terminal.is_deleted.is_(False)).count() or 1
    total_s = db.query(models.Shelter).filter(models.Shelter.is_deleted.is_(False)).count() or 1

    fence_missing = db.query(models.Terminal).filter(
        models.Terminal.is_deleted.is_(False), models.Terminal.has_fence == "X").count()
    toilet_missing = db.query(models.Terminal).filter(
        models.Terminal.is_deleted.is_(False), models.Terminal.has_toilet == "X").count()
    lighting_missing = db.query(models.Terminal).filter(
        models.Terminal.is_deleted.is_(False), models.Terminal.has_lighting == "X").count()

    shelters_needing_attention = db.query(models.Shelter).filter(
        models.Shelter.is_deleted.is_(False),
        models.Shelter.status == models.AssetStatusEnum.needs_attention).count()

    recommendations = []
    if fence_missing / total_t > 0.3:
        recommendations.append("ከ30% በላይ ተርሚናሎች አጥር የላቸውም — የደህንነት ስጋት ስላለው የማጠር ስራ ቅድሚያ ይስጠው።")
    if toilet_missing / total_t > 0.3:
        recommendations.append("በርካታ ተርሚናሎች የመፀዳጃ ቤት አገልግሎት ስለሌላቸው የንፅህና መሰረተ ልማት መታከል አለበት።")
    if lighting_missing / total_t > 0.3:
        recommendations.append("የመብራት እጥረት ባለባቸው ተርሚናሎች የደህንነት ስጋት ከፍ ያለ ነው — የመብራት ዝርጋታ ይታሰብበት።")
    if shelters_needing_attention / total_s > 0.1:
        recommendations.append("ከ10% በላይ መጠለያዎች ጉዳት ደርሶባቸው/መነሳት ያለባቸው በመሆኑ የጥገና/የምትክ ዕቅድ ያስፈልጋል።")
    if not recommendations:
        recommendations.append("በአሁኑ ወቅት መሰረተ ልማቶች በአጠቃላይ በመልካም ሁኔታ ላይ ይገኛሉ።")

    return {
        "fence_missing_pct": round(fence_missing / total_t * 100, 1),
        "toilet_missing_pct": round(toilet_missing / total_t * 100, 1),
        "lighting_missing_pct": round(lighting_missing / total_t * 100, 1),
        "shelters_needing_attention_pct": round(shelters_needing_attention / total_s * 100, 1),
        "recommendations": recommendations,
    }
