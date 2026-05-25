from datetime import (
    datetime
)

from fastapi import (
    APIRouter,
    Depends,
    UploadFile,
    File,
    Query
)

from sqlmodel import (
    Session
)

from app.db import get_session

from app.models.users import (
    User
)

from app.schemas.incident import (
    IncidentCreate,
    IncidentRead,
    IncidentUpdateAdmin,
    IncidentUpdateUser
)

from app.dependencies.auth import (
    get_current_user
)

from app.dependencies.permissions import (
    require_staff
)

from app.services.incident_service import (
    create_incident_service,
    list_my_incidents_service,
    list_all_incidents_service,
    get_incident_service,
    update_incident_user_service,
    update_incident_admin_service,
    upload_incident_photo_service,
    delete_incident_service,
    restore_incident_service
)

router = APIRouter()


# CREAR INCIDENCIA
@router.post(
    "/incidents",
    response_model=IncidentRead
)
def create_incident(
    incident_in: IncidentCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return create_incident_service(
        session=session,
        current_user=current_user,
        incident_in=incident_in
    )


# MIS INCIDENCIAS
@router.get(
    "/my-incidents",
    response_model=list[IncidentRead]
)
def list_my_incidents(
    query: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    order_by: str = Query(
        default="recent",
        pattern="^(recent|priority)$"
    ),
    skip: int = 0,
    limit: int = 20,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return list_my_incidents_service(
        session=session,
        current_user=current_user,
        query=query,
        status=status,
        priority=priority,
        order_by=order_by,
        skip=skip,
        limit=limit
    )


# TODAS LAS INCIDENCIAS
@router.get(
    "/incidents",
    response_model=list[IncidentRead]
)
def list_all_incidents(
    query: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    include_deleted: bool = False,
    order_by: str = Query(
        default="recent",
        pattern="^(recent|priority)$"
    ),
    skip: int = 0,
    limit: int = 20,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return list_all_incidents_service(
        session=session,
        query=query,
        status=status,
        priority=priority,
        include_deleted=include_deleted,
        order_by=order_by,
        skip=skip,
        limit=limit
    )


# OBTENER INCIDENCIA
@router.get(
    "/incidents/{incident_id}/",
    response_model=IncidentRead
)
def get_incident(
    incident_id: int,
    session: Session = Depends(get_session)
):

    return get_incident_service(
        session=session,
        incident_id=incident_id
    )


# EDITAR INCIDENCIA USUARIO
@router.patch(
    "/incidents/{incident_id}",
    response_model=IncidentRead
)
def update_incident_user(
    incident_id: int,
    incident_in: IncidentUpdateUser,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return update_incident_user_service(
        session=session,
        current_user=current_user,
        incident_id=incident_id,
        incident_in=incident_in
    )


# EDITAR INCIDENCIA STAFF
@router.patch(
    "/incidents/{incident_id}/status",
    response_model=IncidentRead
)
def update_incident_admin(
    incident_id: int,
    incident_in: IncidentUpdateAdmin,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return update_incident_admin_service(
        session=session,
        incident_id=incident_id,
        incident_in=incident_in
    )


# SUBIR FOTO
@router.post("/incidents/{incident_id}/photo")
def upload_incident_photo(
    incident_id: int,
    photo: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return upload_incident_photo_service(
        session=session,
        current_user=current_user,
        incident_id=incident_id,
        photo=photo
    )


# ELIMINAR
@router.delete("/incidents/{incident_id}")
def delete_incident(
    incident_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return delete_incident_service(
        session=session,
        current_user=current_user,
        incident_id=incident_id
    )


# RESTAURAR
@router.patch(
    "/incidents/{incident_id}/restore",
    response_model=IncidentRead
)
def restore_incident(
    incident_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return restore_incident_service(
        session=session,
        incident_id=incident_id
    )