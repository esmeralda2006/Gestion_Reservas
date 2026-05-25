from fastapi import (
    Depends,
    HTTPException
)

from app.dependencies.auth import (
    get_current_user
)

from app.models.users import User

#USUARIO ADMIN
def require_admin(
    current_user: User = Depends(
        get_current_user
    )
):

    if current_user.role != "administrador":
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    return current_user

#USUARIO SOLICITANTE
def require_staff(
    current_user: User = Depends(
        get_current_user
    )
):

    if current_user.role != "administrador":
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    return current_user