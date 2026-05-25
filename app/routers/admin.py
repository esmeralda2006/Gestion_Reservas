from fastapi import (
    APIRouter,
    Depends,
    Query
)

from sqlmodel import (
    Session
)

from app.db import get_session

from app.models.users import (
    User
)

from app.dependencies.auth import (
    get_current_user
)

from app.dependencies.permissions import (
    require_admin
)

from app.services.admin_service import (
    admin_dashboard_service,
    admin_users_service,
    toggle_user_active_service,
    restore_user_service,
    admin_spaces_service,
    admin_materials_service,
    admin_reservations_service,
    admin_incidents_service,
    deactivate_account_service,
    restore_space_service,
    restore_material_service,
    restore_reservation_service
)

router = APIRouter(
    dependencies=[Depends(require_admin)]
)


# DASHBOARD
@router.get("/admin/dashboard")
def admin_dashboard(
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return admin_dashboard_service(
        session=session,
        current_admin=current_admin
    )


# USUARIOS
@router.get("/admin/users")
def list_admin_users(
    query: str | None = None,
    is_active: bool | None = None,
    include_deleted: bool = False,
    order_by: str = "recent",
    skip: int = 0,
    limit: int = 10,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return admin_users_service(
        session=session,
        current_admin=current_admin,
        query=query,
        is_active=is_active,
        include_deleted=include_deleted,
        order_by=order_by,
        skip=skip,
        limit=limit
    )


# TOGGLE ACTIVE
@router.post("/admin/users/{user_id}/toggle-active")
def toggle_user_active(
    user_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return toggle_user_active_service(
        session=session,
        current_admin=current_admin,
        user_id=user_id
    )


# RESTAURAR USUARIO
@router.post("/admin/users/{user_id}/restore")
def restore_user(
    user_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return restore_user_service(
        session=session,
        current_admin=current_admin,
        user_id=user_id
    )


# RESTAURAR ESPACIO (ruta Web)
@router.post("/admin/restore/space/{space_id}")
def restore_space_web(
    space_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return restore_space_service(
        session=session,
        current_admin=current_admin,
        space_id=space_id
    )


# RESTAURAR MATERIAL (ruta Web)
@router.post("/admin/restore/material/{material_id}")
def restore_material_web(
    material_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return restore_material_service(
        session=session,
        current_admin=current_admin,
        material_id=material_id
    )


# RESTAURAR RESERVA (ruta Web)
@router.post("/admin/restore/reservation/{reservation_id}")
def restore_reservation_web(
    reservation_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return restore_reservation_service(
        session=session,
        current_admin=current_admin,
        reservation_id=reservation_id
    )


# RESTAURAR USUARIO (ruta Web)
@router.post("/admin/restore/user/{user_id}")
def restore_user_web(
    user_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    from fastapi.responses import RedirectResponse
    restore_user_service(
        session=session,
        current_admin=current_admin,
        user_id=user_id
    )
    return RedirectResponse(
        url="/web/admin/deleted",
        status_code=303
    )


# ESPACIOS
@router.get("/admin/spaces")
def list_admin_spaces(
    query: str | None = None,
    type: str | None = None,
    min_capacity: int | None = None,
    include_deleted: bool = False,
    order_by: str = "name",
    skip: int = 0,
    limit: int = 10,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return admin_spaces_service(
        session=session,
        current_admin=current_admin,
        query=query,
        type=type,
        min_capacity=min_capacity,
        include_deleted=include_deleted,
        order_by=order_by,
        skip=skip,
        limit=limit
    )


# MATERIALES
@router.get("/admin/materials")
def list_admin_materials(
    include_deleted: bool = False,
    skip: int = 0,
    limit: int = 10,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return admin_materials_service(
        session=session,
        current_admin=current_admin,
        include_deleted=include_deleted,
        skip=skip,
        limit=limit
    )


# RESERVAS
@router.get("/admin/reservations")
def list_admin_reservations(
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    order_by: str = "nearest",
    include_deleted: bool = False,
    skip: int = 0,
    limit: int = 10,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return admin_reservations_service(
        session=session,
        current_admin=current_admin,
        status=status,
        start_date=start_date,
        end_date=end_date,
        order_by=order_by,
        include_deleted=include_deleted,
        skip=skip,
        limit=limit
    )


# INCIDENCIAS
@router.get("/admin/incidents")
def list_admin_incidents(
    query: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    include_deleted: bool = False,
    order_by: str = "priority",
    skip: int = 0,
    limit: int = 10,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return admin_incidents_service(
        session=session,
        current_admin=current_admin,
        query=query,
        status=status,
        priority=priority,
        include_deleted=include_deleted,
        order_by=order_by,
        skip=skip,
        limit=limit
    )


# DESACTIVAR CUENTA
@router.post("/admin/users/{user_id}/deactivate")
def deactivate_account(
    user_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return deactivate_account_service(
        session=session,
        current_admin=current_admin,
        user_id=user_id
    )

#CAMBIAR ROL DE USUARIO

@router.post("/admin/users/{user_id}/toggle-role")
def toggle_user_role_service(
    user_id: int,
    session: Session = Depends(get_session),
    current_admin: User = Depends(get_current_user)
):
    return toggle_user_role_service(
        session=session,
        current_admin=current_admin,
        user_id=user_id
    )