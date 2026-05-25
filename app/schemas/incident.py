from typing import Optional

from datetime import datetime

from sqlmodel import SQLModel


class IncidentBase(SQLModel):
    title: str
    description: str


class IncidentCreate(IncidentBase):
    space_id: int
    reservation_id: int
    photo: Optional[str] = None


class IncidentRead(IncidentBase):
    id: int
    reporter_id: int
    space_id: int
    reservation_id: int
    status: str
    priority: str
    photo: Optional[str] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None


class IncidentUpdateAdmin(SQLModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    resolved_at: Optional[datetime] = None


class IncidentUpdateUser(SQLModel):
    description: Optional[str] = None
    photo: Optional[str] = None