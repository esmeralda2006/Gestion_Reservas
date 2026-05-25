from datetime import (
    datetime,
    timezone
)

import os
import secrets
import shutil

from fastapi import (
    HTTPException,
    UploadFile
)

from sqlmodel import (
    Session,
    select
)

from app.models.users import (
    User
)

from app.schemas.user import (
    UserUpdate,
    UserPasswordUpdate
)

from app.core.security import (
    verify_password,
    hashed_password
)


# VER PERFIL
def get_profile_service(
    current_user: User
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    return current_user


# EDITAR PERFIL
def update_profile_service(
    session: Session,
    current_user: User,
    user_in: UserUpdate
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    update_data = user_in.model_dump(
        exclude_unset=True
    )

    if "email" in update_data:

        existing_user = session.exec(
            select(User).where(
                User.email == update_data["email"],
                User.id != current_user.id,
                User.deleted_at == None
            )
        ).first()

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="El email ya existe"
            )

    current_user.sqlmodel_update(
        update_data
    )

    session.add(current_user)
    session.commit()
    session.refresh(current_user)

    return current_user


# CAMBIAR CONTRASEÑA
def update_password_service(
    session: Session,
    current_user: User,
    password_in: UserPasswordUpdate
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    if not verify_password(
        password_in.current_password,
        current_user.hashed_password
    ):
        raise HTTPException(
            status_code=400,
            detail="Contraseña incorrecta"
        )

    if verify_password(
        password_in.new_password,
        current_user.hashed_password
    ):
        raise HTTPException(
            status_code=400,
            detail="La nueva contraseña no puede ser igual"
        )

    current_user.hashed_password = hashed_password(
        password_in.new_password
    )

    # Revocar todos los tokens activos anteriores al cambiar la contraseña (Regla 33)
    from app.models.refresh_token import RefreshToken
    active_tokens = session.exec(
        select(RefreshToken).where(
            RefreshToken.user_id == current_user.id,
            RefreshToken.revoked_at == None
        )
    ).all()
    for active_token in active_tokens:
        active_token.revoked_at = datetime.now(timezone.utc)
        session.add(active_token)

    session.add(current_user)
    session.commit()
    session.refresh(current_user)

    return {
        "detail":
        "Contraseña actualizada"
    }


# SUBIR AVATAR
#DEBE PERMITIR MAYORIA TIPO DE IMAGENES

def upload_avatar_service(
    session: Session,
    current_user: User,
    avatar: UploadFile
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    if not avatar.filename:
        raise HTTPException(
            status_code=400,
            detail="Archivo inválido"
        )

    # Validar tamaño máximo de subida
    from app.core.config import settings
    avatar.file.seek(0, 2)
    size = avatar.file.tell()
    avatar.file.seek(0)
    if size > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"El archivo supera el tamaño máximo permitido de {settings.MAX_UPLOAD_MB}MB"
        )

    if not avatar.content_type.startswith(
        "image/"
    ):
        raise HTTPException(
            status_code=400,
            detail="Archivo inválido"
        )

    allowed_extensions = [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
        ".bmp",
        ".svg",
        ".gif"
    ]

    extension = os.path.splitext(
        avatar.filename
    )[1].lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Formato no permitido"
        )

    # Guardar en app/static/upload/avatars/ (servido en /static/upload/avatars/)
    avatars_dir = os.path.join("app", "static", "upload", "avatars")
    os.makedirs(
        avatars_dir,
        exist_ok=True
    )

    # ELIMINAR AVATAR ANTERIOR
    if current_user.avatar_path:
        old_file = os.path.join("app", "static", current_user.avatar_path)
        if os.path.exists(old_file):
            os.remove(old_file)

    filename = (
        f"{secrets.token_hex(16)}"
        f"{extension}"
    )

    # Ruta relativa guardada en BD: 'upload/avatars/filename.ext'
    # El template construirá: /static/upload/avatars/filename.ext
    relative_path = os.path.join("upload", "avatars", filename).replace("\\", "/")
    file_path = os.path.join(avatars_dir, filename)

    with open(
        file_path,
        "wb"
    ) as buffer:

        shutil.copyfileobj(
            avatar.file,
            buffer
        )

    current_user.avatar_path = relative_path

    session.add(current_user)
    session.commit()
    session.refresh(current_user)

    return {
        "avatar": relative_path
    }


# ELIMINAR PERFIL
def delete_profile_service(
    session: Session,
    current_user: User
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=400,
            detail="Usuario ya eliminado"
        )

    current_user.is_active = False

    current_user.deleted_at = datetime.now(
        timezone.utc
    )

    session.add(current_user)
    session.commit()

    return {
        "detail":
        "Cuenta eliminada"
    }


# RESTAURAR PERFIL
def restore_profile_service(
    session: Session,
    current_user: User
):

    if current_user.deleted_at is None:
        raise HTTPException(
            status_code=400,
            detail="La cuenta no está eliminada"
        )

    current_user.deleted_at = None

    current_user.is_active = True

    session.add(current_user)
    session.commit()
    session.refresh(current_user)

    return current_user