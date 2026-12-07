"""
የዳታቤዝ ሞዴሎች (Database Models)
================================
- User            → ሲስተም ተጠቃሚዎች (admin / central / data_entry / viewer)
- Terminal        → የተርሚናል/ዴፖ መሰረተ ልማት መረጃ
- Shelter         → የመጠለያ (bus shelter) መረጃ
- Issue           → ስህተት/ችግር ሪፖርት እና የማስተካከያ ሂደት (central ይከታተለዋል)
- Notification    → ለሴንትራል/አድሚን የሚላክ ማንቂያ (alert)
- AuditLog        → ማንኛውም ለውጥ ማን፣ መቼ፣ ምን እንዳደረገ የሚመዘግብ (ፀረ-ማጭበርበር መዝገብ)
"""
import enum
import datetime as dt
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum, JSON
)
from sqlalchemy.orm import relationship
from .database import Base


def now():
    return dt.datetime.utcnow()


class RoleEnum(str, enum.Enum):
    admin = "admin"                 # ሙሉ ስልጣን ያለው አስተዳዳሪ
    central = "central"             # ሴንትራል ተቆጣጣሪ (ይገመግማል፣ ያፀድቃል/ይዘጋል)
    data_entry = "data_entry"       # በቅርንጫፍ/ክ.ከተማ ደረጃ መረጃ የሚሞላ
    viewer = "viewer"                # ለንባብ ብቻ


class AssetStatusEnum(str, enum.Enum):
    active = "active"
    needs_attention = "needs_attention"
    under_review = "under_review"
    closed = "closed"


class IssueStatusEnum(str, enum.Enum):
    open = "open"
    in_review = "in_review"
    resolved = "resolved"
    rejected = "rejected"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(128), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.data_entry)
    sub_city = Column(String(64), nullable=True)   # data_entry ተጠቃሚ የሚሰራበት ክ/ከተማ
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=now)
    last_login_at = Column(DateTime, nullable=True)


class Terminal(Base):
    __tablename__ = "terminals"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    sub_city = Column(String(64), index=True)
    woreda = Column(String(32), nullable=True)
    coordinates = Column(String(128), nullable=True)
    area_sqm = Column(String(32), nullable=True)
    bus_capacity = Column(String(32), nullable=True)
    taxi_capacity = Column(String(32), nullable=True)
    ground_condition = Column(String(64), nullable=True)
    has_fence = Column(String(16), nullable=True)
    has_toilet = Column(String(16), nullable=True)
    has_lighting = Column(String(16), nullable=True)
    damage_notes = Column(Text, nullable=True)
    status = Column(Enum(AssetStatusEnum), default=AssetStatusEnum.active)

    is_deleted = Column(Boolean, default=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=now)
    updated_at = Column(DateTime, default=now, onupdate=now)


class Shelter(Base):
    __tablename__ = "shelters"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(64), index=True, nullable=True)
    name = Column(String(255), nullable=False, index=True)
    sub_city = Column(String(64), index=True)
    shelter_type = Column(String(64), nullable=True)
    status_note = Column(String(128), nullable=True)
    status = Column(Enum(AssetStatusEnum), default=AssetStatusEnum.active)

    is_deleted = Column(Boolean, default=False)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=now)
    updated_at = Column(DateTime, default=now, onupdate=now)


class Issue(Base):
    """ስህተት/ጉድለት ሪፖርት — ሴንትራል የሚገመግመውና የሚዘጋው"""
    __tablename__ = "issues"

    id = Column(Integer, primary_key=True, index=True)
    entity_type = Column(String(32), nullable=False)   # "terminal" | "shelter"
    entity_id = Column(Integer, nullable=False)
    entity_name = Column(String(255), nullable=True)
    description = Column(Text, nullable=False)
    severity = Column(String(16), default="medium")     # low | medium | high | critical
    status = Column(Enum(IssueStatusEnum), default=IssueStatusEnum.open)

    reported_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    reported_at = Column(DateTime, default=now)

    resolved_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution_note = Column(Text, nullable=True)


class Notification(Base):
    """ለሴንትራል/አድሚን የሚላክ ማንቂያ"""
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    target_role = Column(Enum(RoleEnum), nullable=True)   # ለየትኛው ሚና እንደሚላክ (ለምሳሌ central)
    target_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=True)
    related_issue_id = Column(Integer, ForeignKey("issues.id"), nullable=True)
    related_entity_type = Column(String(32), nullable=True)
    related_entity_id = Column(Integer, nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=now)


class AuditLog(Base):
    """
    ፀረ-ማጭበርበር መዝገብ፦ ማንኛውንም CREATE/UPDATE/DELETE/LOGIN/RESOLVE ድርጊት
    ማን (user)፣ መቼ (timestamp)፣ ከየት (ip)፣ ምን ከምን ወደ ምን እንደተቀየረ (before/after) ይመዘግባል።
    ይህ መዝገብ በ API በኩል እንኳ ሊሰረዝ ወይም ሊስተካከል አይችልም (append-only)።
    """
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String(64), nullable=True)
    role = Column(String(32), nullable=True)
    action = Column(String(32), nullable=False)   # create | update | delete | login | resolve_issue | report_issue
    entity_type = Column(String(32), nullable=True)
    entity_id = Column(Integer, nullable=True)
    before_data = Column(JSON, nullable=True)
    after_data = Column(JSON, nullable=True)
    ip_address = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=now, index=True)
