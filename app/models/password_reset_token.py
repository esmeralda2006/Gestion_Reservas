from typing import Optional

from datetime import datetime, timezone

from sqlmodel import SQLModel, Field


def now_utc():
    return datetime.now(timezone.utc)


class PasswordResetToken(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)

    token: str = Field(unique=True, index=True)

    user_id: int = Field(foreign_key="users.id")

    expires_at: datetime

    used: bool = Field(default=False)

    def is_expired(self) -> bool:
        if self.expires_at.tzinfo is None:
            return datetime.utcnow() >= self.expires_at
        return datetime.now(timezone.utc) >= self.expires_at

    def is_used(self) -> bool:
        return self.used
    
    created_at: datetime = Field(
    default_factory=now_utc
)

    


