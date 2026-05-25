from typing import Optional

from datetime import (
    datetime,
    timezone
)

from sqlmodel import (
    SQLModel,
    Field
)


def now_utc():
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    email: str = Field(
        unique=True,
        index=True
    )

    name: str = Field(
        index=True
    )

    hashed_password: str

    # solicitante | administrador
    role: str = Field(
        default="solicitante"
    )

    is_active: bool = Field(
        default=True
    )

    avatar_path: Optional[str] = Field(
        default=None
    )

    created_at: datetime = Field(
        default_factory=now_utc
    )

    updated_at: datetime = Field(
        default_factory=now_utc
    )

    deleted_at: Optional[datetime] = Field(
        default=None
    )