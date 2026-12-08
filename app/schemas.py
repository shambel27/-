import datetime as dt
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict
from .models import RoleEnum, AssetStatusEnum, IssueStatusEnum


# ---------- Auth ----------
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class LoginIn(BaseModel):
    username: str
    password: str


# ---------- User ----------
class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str
    role: RoleEnum = RoleEnum.data_entry
    sub_city: Optional[str] = None


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[RoleEnum] = None
    sub_city: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: RoleEnum
    sub_city: Optional[str] = None
    is_active: bool
    created_at: dt.datetime
    last_login_at: Optional[dt.datetime] = None


# ---------- Terminal ----------
class TerminalBase(BaseModel):
    name: str
    sub_city: Optional[str] = None
    woreda: Optional[str] = None
    coordinates: Optional[str] = None
    area_sqm: Optional[str] = None
    bus_capacity: Optional[str] = None
    taxi_capacity: Optional[str] = None
    ground_condition: Optional[str] = None
    has_fence: Optional[str] = None
    has_toilet: Optional[str] = None
    has_lighting: Optional[str] = None
    damage_notes: Optional[str] = None
    status: AssetStatusEnum = AssetStatusEnum.active


class TerminalCreate(TerminalBase):
    pass


class TerminalUpdate(BaseModel):
    name: Optional[str] = None
    sub_city: Optional[str] = None
    woreda: Optional[str] = None
    coordinates: Optional[str] = None
    area_sqm: Optional[str] = None
    bus_capacity: Optional[str] = None
    taxi_capacity: Optional[str] = None
    ground_condition: Optional[str] = None
    has_fence: Optional[str] = None
    has_toilet: Optional[str] = None
    has_lighting: Optional[str] = None
    damage_notes: Optional[str] = None
    status: Optional[AssetStatusEnum] = None


class TerminalOut(TerminalBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: dt.datetime
    updated_at: dt.datetime
    created_by_id: Optional[int] = None
    updated_by_id: Optional[int] = None


# ---------- Shelter ----------
class ShelterBase(BaseModel):
    code: Optional[str] = None
    name: str
    sub_city: Optional[str] = None
    shelter_type: Optional[str] = None
    status_note: Optional[str] = None
    status: AssetStatusEnum = AssetStatusEnum.active


class ShelterCreate(ShelterBase):
    pass


class ShelterUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    sub_city: Optional[str] = None
    shelter_type: Optional[str] = None
    status_note: Optional[str] = None
    status: Optional[AssetStatusEnum] = None


class ShelterOut(ShelterBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: dt.datetime
    updated_at: dt.datetime
    created_by_id: Optional[int] = None
    updated_by_id: Optional[int] = None


# ---------- Issue ----------
class IssueCreate(BaseModel):
    entity_type: str  # "terminal" | "shelter"
    entity_id: int
    description: str
    severity: str = "medium"


class IssueResolve(BaseModel):
    resolution_note: str
    status: IssueStatusEnum = IssueStatusEnum.resolved


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    entity_type: str
    entity_id: int
    entity_name: Optional[str] = None
    description: str
    severity: str
    status: IssueStatusEnum
    reported_by_id: Optional[int] = None
    reported_at: dt.datetime
    resolved_by_id: Optional[int] = None
    resolved_at: Optional[dt.datetime] = None
    resolution_note: Optional[str] = None


# ---------- Notification ----------
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    message: Optional[str] = None
    related_issue_id: Optional[int] = None
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[int] = None
    is_read: bool
    created_at: dt.datetime


# ---------- Audit ----------
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None
    action: str
    entity_type: Optional[str] = None
    entity_id: Optional[int] = None
    before_data: Optional[Any] = None
    after_data: Optional[Any] = None
    ip_address: Optional[str] = None
    created_at: dt.datetime


Token.model_rebuild()
