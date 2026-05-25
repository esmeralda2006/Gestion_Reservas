from typing import Optional

from datetime import datetime, timezone

from sqlmodel import SQLModel, Field


def now_utc():
    return datetime.now(timezone.utc)


class Incident(SQLModel, table=True):

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    photo: Optional[str] = Field(
        default=None
    )

    reporter_id: int = Field(
        foreign_key="users.id"
    )

    space_id: Optional[int] = Field(
        default=None,
        foreign_key="spaces.id"
    )

    reservation_id: Optional[int] = Field(
        default=None,
        foreign_key="reservations.id"
    )

    title: str = Field(
        index=True
    )

    description: str

    status: str = Field(
        default="abierta"
    )

    priority: str = Field(
        default="media"
    )

    created_at: datetime = Field(
        default_factory=now_utc
    )

    updated_at: datetime = Field(
        default_factory=now_utc
    )

    resolved_at: Optional[datetime] = Field(
        default=None
    )

    deleted_at: Optional[datetime] = Field(
        default=None
    )