from typing import Optional

from datetime import datetime

from sqlmodel import SQLModel


class ReservationBase(SQLModel):
    space_id: Optional[int]=None
    resource_id: Optional[int] = None
    start_at: datetime
    end_at: datetime
    reason: str


class ReservationCreate(ReservationBase):
    pass


class ReservationRead(ReservationBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    cancelled_at: Optional[datetime] = None


class ReservationUpdate(SQLModel):
    space_id: Optional[int] = None
    resource_id: Optional[int] = None
    start_at: Optional[datetime] = None
    end_at: Optional[datetime] = None
    reason: Optional[str] = None