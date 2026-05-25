# routers/spaces.py

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlmodel import (
    Session,
    select
)

from datetime import (
    datetime,
    timezone
)

from app.db import get_session

from app.models.space import (
    Space
)

from app.models.users import (
    User
)

from app.schemas.space import (
    SpaceCreate,
    SpaceRead,
    SpaceUpdateAdmin
)

from app.dependencies.auth import (
    get_current_user
)

router = APIRouter(
)


# CREAR ESPACIO
@router.post(
    "/spaces",
    response_model=SpaceRead
)
def create_space(
    space_in: SpaceCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    if current_user.role != "administrador":
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    space = Space(
        name=space_in.name,
        type=space_in.type,
        capacity=space_in.capacity,
        ubication=space_in.ubication
    )

    session.add(space)
    session.commit()
    session.refresh(space)

    return space


# LISTAR ESPACIOS
@router.get(
    "/spaces",
    response_model=list[SpaceRead]
)
def list_spaces(
    session: Session = Depends(get_session)
):

    spaces = session.exec(
        select(Space).where(
            Space.is_active == True,
            Space.deleted_at == None
        )
    ).all()

    return spaces


# VER DETALLE DE UN ESPACIO
@router.get(
    "/spaces/{space_id}",
    response_model=SpaceRead
)
def get_space(
    space_id: int,
    session: Session = Depends(get_session)
):

    space = session.get(
        Space,
        space_id
    )

    if not space:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    if space.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    return space


#EDITAR ESPACIO
@router.patch(
    "/spaces/{space_id}",
    response_model=SpaceRead
)
def update_space(
    space_id: int,
    space_in: SpaceUpdateAdmin,
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    if current_user.role != "administrador":
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    space = session.get(
        Space,
        space_id
    )

    if not space:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    if space.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    update_data = space_in.model_dump(
        exclude_unset=True
    )

    space.sqlmodel_update(
        update_data
    )

    session.add(space)
    session.commit()
    session.refresh(space)

    return space


#ELIMINAR ESPACIO SI ESTA NO PERMTE NUEVAS RESERVAS SI ESTA INACTIVO
@router.delete("/spaces/{space_id}")
def delete_space(
    space_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    if current_user.role != "administrador":
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    space = session.get(
        Space,
        space_id
    )

    if not space:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    space.is_active = False

    space.deleted_at = datetime.now(
        timezone.utc
    )

    session.add(space)
    session.commit()

    return {
        "detail":
        "Espacio eliminado"
    }


# RESTAURAR ESPACIO
@router.patch(
    "/spaces/{space_id}/restore",
    response_model=SpaceRead
)
def restore_space(
    space_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(
        get_current_user
    )
):

    if current_user.role != "administrador":
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    space = session.get(
        Space,
        space_id
    )

    if not space:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    if space.deleted_at is None:
        raise HTTPException(
            status_code=400,
            detail="El espacio no está eliminado"
        )

    space.is_active = True
    space.deleted_at = None

    session.add(space)
    session.commit()
    session.refresh(space)

    return space