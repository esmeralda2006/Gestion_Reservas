from fastapi import (
    APIRouter,
    Depends
)

from sqlmodel import (
    Session
)

from app.db import get_session

from app.models.users import (
    User
)

from app.schemas.resource_material import (
    ResourceMaterialCreate,
    ResourceMaterialRead,
    ResourceMaterialUpdateAdmin
)

from app.dependencies.auth import (
 get_current_user
)

from app.services.material_service import (
    create_material_service,
    list_materials_service,
    get_material_service,
    update_material_service,
    change_material_state_service,
    delete_material_service,
    get_deleted_materials_service,
    restore_material_service
)

router = APIRouter()


# CREAR MATERIAL
@router.post(
    "/materials",
    response_model=ResourceMaterialRead
)
def create_material(
    material_in: ResourceMaterialCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return create_material_service(
        session=session,
        current_user=current_user,
        material_in=material_in
    )


# LISTAR MATERIALES
@router.get(
    "/materials",
    response_model=list[ResourceMaterialRead]
)
def list_materials(
    session: Session = Depends(get_session)
):

    return list_materials_service(
        session=session
    )


# VER DETALLE MATERIAL
@router.get(
    "/materials/{material_id}",
    response_model=ResourceMaterialRead
)
def get_material(
    material_id: int,
    session: Session = Depends(get_session)
):

    return get_material_service(
        session=session,
        material_id=material_id
    )


# EDITAR MATERIAL
@router.patch(
    "/materials/{material_id}",
    response_model=ResourceMaterialRead
)
def update_material(
    material_id: int,
    material_in: ResourceMaterialUpdateAdmin,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return update_material_service(
        session=session,
        current_user=current_user,
        material_id=material_id,
        material_in=material_in
    )


# CAMBIAR ESTADO MATERIAL
@router.patch(
    "/materials/{material_id}/state",
    response_model=ResourceMaterialRead
)
def change_material_state(
    material_id: int,
    state: str,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return change_material_state_service(
        session=session,
        current_user=current_user,
        material_id=material_id,
        state=state
    )


# ELIMINAR MATERIAL
@router.delete("/materials/{material_id}")
def delete_material(
    material_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return delete_material_service(
        session=session,
        current_user=current_user,
        material_id=material_id
    )


# VER MATERIALES ELIMINADOS
@router.get(
    "/materials/deleted",
    response_model=list[ResourceMaterialRead]
)
def get_deleted_materials(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return get_deleted_materials_service(
        session=session,
        current_user=current_user
    )


# RESTAURAR MATERIAL
@router.patch(
    "/materials/{material_id}/restore",
    response_model=ResourceMaterialRead
)
def restore_material(
    material_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return restore_material_service(
        session=session,
        current_user=current_user,
        material_id=material_id
    )