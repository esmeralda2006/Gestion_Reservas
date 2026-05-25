from datetime import datetime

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

from app.schemas.reservation import (
    ReservationCreate,
    ReservationRead,
    ReservationUpdate
)

from app.dependencies.auth import (
    get_current_user
)

from app.dependencies.permissions import (
    require_admin,
    require_staff
)

from app.services.reservation_service import (
    create_reservation_service,
    approve_reservation_service,
    reject_reservation_service,
    list_my_reservations_service,
    list_all_reservations_service,
    get_reservation_service,
    update_reservation_service,
    cancel_reservation_service,
    delete_reservation_service,
    restore_reservation_service,
    search_reservations_service,
    filter_reservations_service
)

router = APIRouter(
)


# CREAR RESERVA
#TAMBIEN 
@router.post(
    "/reservations",
    response_model=ReservationRead
)
def create_reservation(
    reservation_in: ReservationCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return create_reservation_service(
        session=session,
        current_user=current_user,
        reservation_in=reservation_in
    )


# APROBAR RESERVA
@router.patch(
    "/reservations/{reservation_id}/approve",
    response_model=ReservationRead
)
def approve_reservation(
    reservation_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return approve_reservation_service(
        session=session,
        reservation_id=reservation_id
    )


# RECHAZAR RESERVA
@router.patch(
    "/reservations/{reservation_id}/reject",
    response_model=ReservationRead
)
def reject_reservation(
    reservation_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return reject_reservation_service(
        session=session,
        reservation_id=reservation_id
    )


# LISTAR MIS RESERVAS
@router.get(
    "/reservations/my",
    response_model=list[ReservationRead]
)
def list_my_reservations(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return list_my_reservations_service(
        session=session,
        current_user=current_user
    )


# LISTAR TODAS LAS RESERVAS
@router.get(
    "/reservations",
    response_model=list[ReservationRead]
)
def list_all_reservations(
    skip: int = 0,
    limit: int = Query(default=10, le=100),
    order_by: str = "recent",
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return list_all_reservations_service(
        session=session,
        skip=skip,
        limit=limit,
        order_by=order_by
    )


# BUSCAR RESERVAS
@router.get(
    "/reservations/search",
    response_model=list[ReservationRead]
)
def search_reservations(
    reason: str,
    skip: int = 0,
    limit: int = Query(default=10, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return search_reservations_service(
        session=session,
        reason=reason,
        skip=skip,
        limit=limit
    )


# FILTRAR RESERVAS
@router.get(
    "/reservations/filter",
    response_model=list[ReservationRead]
)
def filter_reservations(
    status: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    include_deleted: bool = False,
    skip: int = 0,
    limit: int = Query(default=10, le=100),
    session: Session = Depends(get_session),
    current_user: User = Depends(require_staff)
):

    return filter_reservations_service(
        session=session,
        current_user=current_user,
        status=status,
        start_date=start_date,
        end_date=end_date,
        include_deleted=include_deleted,
        skip=skip,
        limit=limit
    )


# OBTENER RESERVA
@router.get(
    "/reservations/{reservation_id}",
    response_model=ReservationRead
)
def get_reservation(
    reservation_id: int,
    session: Session = Depends(get_session)
):

    return get_reservation_service(
        session=session,
        reservation_id=reservation_id
    )


# EDITAR RESERVA
@router.patch(
    "/reservations/{reservation_id}",
    response_model=ReservationRead
)
def update_reservation(
    reservation_id: int,
    reservation_in: ReservationUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return update_reservation_service(
        session=session,
        current_user=current_user,
        reservation_id=reservation_id,
        reservation_in=reservation_in
    )


# CANCELAR RESERVA
@router.patch(
    "/reservations/{reservation_id}/cancel"
)
def cancel_reservation(
    reservation_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return cancel_reservation_service(
        session=session,
        current_user=current_user,
        reservation_id=reservation_id
    )


# ELIMINAR RESERVA
@router.delete(
    "/reservations/{reservation_id}"
)
def delete_reservation(
    reservation_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):

    return delete_reservation_service(
        session=session,
        current_user=current_user,
        reservation_id=reservation_id
    )


# RESTAURAR RESERVA
@router.patch(
    "/reservations/{reservation_id}/restore",
    response_model=ReservationRead
)
def restore_reservation(
    reservation_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(require_admin)
):

    return restore_reservation_service(
        session=session,
        reservation_id=reservation_id
    )