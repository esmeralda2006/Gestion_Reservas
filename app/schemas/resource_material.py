from typing import Optional

from datetime import datetime

from sqlmodel import SQLModel, Field


class ResourceMaterialBase(SQLModel):
    name: str
    category: str
    identifier: str
    state: str


class ResourceMaterialCreate(ResourceMaterialBase):
    pass


class ResourceMaterialRead(ResourceMaterialBase):
    id: int
    is_active: bool
    created_at: datetime


class ResourceMaterialUpdateAdmin(SQLModel):
    name: Optional[str] = None
    category: Optional[str] = None
    identifier: Optional[str] = None
    state: Optional[str] = None
    is_active: Optional[bool] = None