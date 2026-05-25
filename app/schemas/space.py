from typing import Optional

from datetime import datetime

from sqlmodel import SQLModel


class SpaceBase(SQLModel):
    name: str
    type: str
    capacity: int
    ubication: str


class SpaceCreate(SpaceBase):
    pass


class SpaceRead(SpaceBase):
    id: int
    is_active: bool
    created_at: datetime


class SpaceUpdateAdmin(SQLModel):
    name: Optional[str] = None
    type: Optional[str] = None
    capacity: Optional[int] = None
    ubication: Optional[str] = None
    is_active: Optional[bool] = None
    