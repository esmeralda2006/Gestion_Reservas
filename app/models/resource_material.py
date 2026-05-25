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


class ResourceMaterial(SQLModel, table=True):
    __tablename__ = "resource_materials"

    id: Optional[int] = Field(
        default=None,
        primary_key=True
    )

    name: str = Field(
        index=True
    )

    category: str

    identifier: str = Field(
        unique=True,
        index=True
    )

    state: str = Field(
        default="disponible"
    )

    image_path: Optional[str] = Field(
        default=None
    )

    is_active: bool = Field(
        default=True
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