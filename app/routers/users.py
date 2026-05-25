from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File
)

from sqlmodel import (
    Session
)

from app.db import get_session

from app.models.users import (
    User
)

from app.schemas.user import (
    UserRead,
    UserUpdate,
    UserPasswordUpdate
)

from app.dependencies.auth import (
    get_current_user
)

from app.services.user_service import (
    get_profile_service,
    update_profile_service,
    update_password_service,
    upload_avatar_service,
    delete_profile_service
)

router = APIRouter(

)


# VER PERFIL
@router.get(
    "/users/profile",
    response_model=UserRead
)
def get_profile(
    current_user: User = Depends(
        get_current_user
    )
):

    return get_profile_service(
        current_user=current_user
    )


# EDITAR PERFIL
@router.patch(
    "/users/profile",
    response_model=UserRead
)
def update_profile(
    user_in: UserUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    return update_profile_service(
        session=session,
        current_user=current_user,
        user_in=user_in
    )


# CAMBIAR CONTRASEÑA
@router.patch("/users/password")
def update_password(
    password_in: UserPasswordUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    return update_password_service(
        session=session,
        current_user=current_user,
        password_in=password_in
    )


# SUBIR AVATAR
#Debe permitir todo tipo de archivos imagen

@router.patch("/users/avatar")
def upload_avatar(
    avatar: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    return upload_avatar_service(
        session=session,
        current_user=current_user,
        avatar=avatar
    )


# ELIMINAR PERFIL
@router.delete("/users/profile")
def delete_profile(
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    return delete_profile_service(
        session=session,
        current_user=current_user
    )