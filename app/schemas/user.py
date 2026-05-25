from typing import Optional

from datetime import datetime

from pydantic import EmailStr, field_validator

from sqlmodel import SQLModel, Field


class UserBase(SQLModel):
    email: EmailStr = Field(index=True)
    name: str = Field(min_length=2, max_length=100)


class UserCreate(UserBase):
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str):

        if not any(c.isupper() for c in value):
            raise ValueError(
                "Debe tener al menos una mayúscula"
            )

        if not any(c.isdigit() for c in value):
            raise ValueError(
                "Debe tener al menos un número"
            )

        return value


class UserRead(UserBase):
    id: int
    role: str
    is_active: bool
    created_at: datetime
    avatar_path: Optional[str] = None


class UserUpdate(SQLModel):
    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    email: Optional[EmailStr] = None


class UserPasswordUpdate(SQLModel):
    current_password: str
    new_password: str = Field(min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(
        cls,
        value: str
    ):

        if not any(c.isupper() for c in value):
            raise ValueError(
                "Debe tener al menos una mayúscula"
            )

        if not any(c.isdigit() for c in value):
            raise ValueError(
                "Debe tener al menos un número"
            )

        return value