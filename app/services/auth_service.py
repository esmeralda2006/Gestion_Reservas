from datetime import (
    datetime,
    timedelta,
    timezone
)

from fastapi import (
    HTTPException
)

from sqlmodel import (
    Session,
    select
)

from app.models.users import (
    User
)

from app.models.password_reset_token import (
    PasswordResetToken
)

from app.models.refresh_token import (
    RefreshToken
)

from app.schemas.user import (
    UserCreate
)

from app.schemas.auth import (
    LoginRequest,
    RefreshRequest
)

from app.core.security import (
    hashed_password,
    verify_password,
    create_password_reset_token,
    create_access_token,
    create_refresh_token
)
from app.db import engine


# AUTHENTICATE USER
def authenticate_user(
    session: Session,
    email: str,
    password: str
):

    user = session.exec(
        select(User).where(
            User.email == email
        )
    ).first()

    if not user:
        return None

    if not verify_password(
        password,
        user.hashed_password
    ):
        return None

    return user


# CREATE TOKENS
def create_tokens(
    session: Session,
    user_id: int
):

    access_token = create_access_token(
        {
            "sub": str(user_id)
        }
    )

    refresh_token = create_refresh_token()

    refresh_token_db = RefreshToken(
        token=refresh_token,
        user_id=user_id,
        expires_at=(
            datetime.now(timezone.utc)
            +
            timedelta(days=7)
        )
    )

    session.add(refresh_token_db)
    session.commit()

    return access_token, refresh_token


# REGISTER
def register_user_service(
    session: Session,
    user_in: UserCreate
):

    existing_user = session.exec(
        select(User).where(
            User.email == user_in.email
        )
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="El email ya existe"
        )

    user = User(
        email=user_in.email,
        name=user_in.name,
        hashed_password=hashed_password(
            user_in.password
        )
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return user


# LOGIN
def login_user_service(
    session: Session,
    request: LoginRequest
):

    user = authenticate_user(
        session=session,
        email=request.email,
        password=request.password
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Credenciales inválidas"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Usuario inactivo"
        )

    if user.deleted_at:
        raise HTTPException(
            status_code=403,
            detail="Usuario eliminado"
        )

    access_token, refresh_token = create_tokens(
        session=session,
        user_id=user.id
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer"
    }


# REFRESH ACCESS TOKEN
def refresh_access_token(
    session: Session,
    refresh_token: str
):

    token_db = session.exec(
        select(RefreshToken).where(
            RefreshToken.token == refresh_token
        )
    ).first()

    if not token_db:
        raise HTTPException(
            status_code=401,
            detail="Refresh token inválido"
        )

    if token_db.is_revoked():
        raise HTTPException(
            status_code=401,
            detail="Refresh token revocado"
        )

    if token_db.is_expired():
        raise HTTPException(
            status_code=401,
            detail="Refresh token expirado"
        )

    return create_access_token(
        {
            "sub": str(token_db.user_id)
        }
    )


# REFRESH TOKEN
def refresh_token_service(
    session: Session,
    request: RefreshRequest
):

    new_access_token = refresh_access_token(
        session=session,
        refresh_token=request.refresh_token
    )

    return {
        "access_token": new_access_token,
        "refresh_token": request.refresh_token,
        "token_type": "bearer"
    }


# REVOKE TOKEN
def revoke_refresh_token(
    session: Session,
    refresh_token: str
):

    token_db = session.exec(
        select(RefreshToken).where(
            RefreshToken.token == refresh_token
        )
    ).first()

    if not token_db:
        raise HTTPException(
            status_code=404,
            detail="Token no encontrado"
        )

    token_db.revoked_at = datetime.now(timezone.utc)

    session.add(token_db)
    session.commit()


# LOGOUT
def logout_user_service(
    session: Session,
    request: RefreshRequest
):

    revoke_refresh_token(
        session=session,
        refresh_token=request.refresh_token
    )

    return {
        "detail":
        "Sesión cerrada"
    }


# FORGOT PASSWORD
def forgot_password_service(
    session: Session,
    email: str
):

    user = session.exec(
        select(User).where(
            User.email == email
        )
    ).first()

    if not user:
        return {
            "detail":
            "Si el email existe se enviará un enlace"
        }

    token = create_password_reset_token()

    reset_token = PasswordResetToken(
        token=token,
        user_id=user.id,
        expires_at=(
            datetime.now(timezone.utc)
            +
            timedelta(minutes=5)
        )
    )

    session.add(reset_token)
    session.commit()

    return {
        "reset_token":
        token
    }


# RESET PASSWORD
def reset_password_service(
    session: Session,
    token: str,
    new_password: str
):

    token_db = session.exec(
        select(PasswordResetToken).where(
            PasswordResetToken.token == token
        )
    ).first()

    if not token_db:
        raise HTTPException(
            status_code=404,
            detail="Token inválido"
        )

    if token_db.used:
        raise HTTPException(
            status_code=400,
            detail="Token ya usado"
        )

    if token_db.is_expired():
        raise HTTPException(
            status_code=400,
            detail="Token expirado"
        )

    user = session.get(
        User,
        token_db.user_id
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    user.hashed_password = hashed_password(
        new_password
    )

    token_db.used = True

    # Revocar todos los tokens activos anteriores al restablecer contraseña
    active_tokens = session.exec(
        select(RefreshToken).where(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked_at == None
        )
    ).all()
    for active_token in active_tokens:
        active_token.revoked_at = datetime.now(timezone.utc)
        session.add(active_token)

    session.add(user)
    session.add(token_db)

    session.commit()

    return {
        "detail":
        "Contraseña actualizada"
    }




def create_admin_user():

    with Session(engine) as session:

        admin = session.exec(
            select(User).where(
                User.email == "admin@example.com"
            )
        ).first()

        if not admin:

            user = User(
                email="admin@example.com",
                name="Administrador",
                hashed_password=hashed_password(
                    "admin123"
                ),
                role="administrador",
                is_active=True
            )

            session.add(user)
            session.commit()

            print(
                "Admin creado"
            )
            