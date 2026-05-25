from typing import Optional
from datetime import datetime,timezone
from sqlmodel import SQLModel, Field

def now_utc():
    return datetime.now(timezone.utc)

class Reservation(SQLModel, table=True):
    __tablename__ = "reservations"
    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    user_id: int = Field(foreign_key="users.id")

    space_id: Optional[int] = Field(
        default=None,
        foreign_key="spaces.id")
    
    resource_id: Optional[int] = Field(
        default=None,
        foreign_key="resource_materials.id"
    )
    
    start_at: datetime
    end_at: datetime

    # Estados: pendiente, aprobada, rechazada, cancelada, finalizada
    status: str = Field(default="pendiente")
    reason: str

    created_at: datetime = Field(
        default_factory=now_utc 
    )

    cancelled_at: Optional[datetime] = Field(
        default=None
    )

    deleted_at: Optional[datetime] = Field(
        default=None
    )

    updated_at: datetime = Field(
        default_factory=now_utc
    )
