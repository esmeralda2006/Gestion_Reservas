from datetime import (
    datetime,timezone
)

from fastapi import (
    HTTPException
)

from sqlmodel import (
    Session,
    select
)

from app.models.reservation import (
    Reservation
)

from app.models.space import (
    Space
)

from app.models.resource_material import (
    ResourceMaterial
)

from app.models.users import (
    User
)

from app.schemas.reservation import (
    ReservationCreate,
    ReservationUpdate
)


# VALIDAR SOLAPAMIENTO
def validate_reservation_overlap(
    reservations,
    start_at,
    end_at
):

    for reservation_db in reservations:

        if reservation_db.status not in ["aprobada", "pendiente"]:
            continue

        if (
            start_at < reservation_db.end_at
            and
            end_at > reservation_db.start_at
        ):
            raise HTTPException(
                status_code=400,
                detail="Horario ocupado"
            )


# CREAR RESERVA
def create_reservation_service(
    session: Session,
    current_user: User,
    reservation_in: ReservationCreate
):

    if reservation_in.start_at >= reservation_in.end_at:
        raise HTTPException(
            status_code=400,
            detail="Fechas inválidas"
        )

    space = session.get(
        Space,
        reservation_in.space_id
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

    if not space.is_active:
        raise HTTPException(
            status_code=400,
            detail="Espacio inactivo"
        )

    if reservation_in.resource_id:

        resource = session.get(
            ResourceMaterial,
            reservation_in.resource_id
        )

        if not resource:
            raise HTTPException(
                status_code=404,
                detail="Material no encontrado"
            )

        if resource.deleted_at:
            raise HTTPException(
                status_code=404,
                detail="Material no encontrado"
            )

        if not resource.is_active:
            raise HTTPException(
                status_code=400,
                detail="Material inactivo"
            )

        if resource.state in ["prestado", "mantenimiento"]:
            raise HTTPException(
                status_code=400,
                detail=f"Material no disponible (Estado actual: {resource.state})"
            )

    reservations = session.exec(
        select(Reservation).where(
            Reservation.space_id
            ==
            reservation_in.space_id,

            Reservation.deleted_at
            ==
            None
        )
    ).all()

    validate_reservation_overlap(
        reservations,
        reservation_in.start_at,
        reservation_in.end_at
    )

    reservation = Reservation(
        user_id=current_user.id,
        space_id=reservation_in.space_id,
        resource_id=reservation_in.resource_id,
        start_at=reservation_in.start_at,
        end_at=reservation_in.end_at,
        reason=reservation_in.reason,
        status="pendiente"
    )

    session.add(reservation)
    session.commit()
    session.refresh(reservation)

    return reservation


# APROBAR RESERVA
def approve_reservation_service(
    session: Session,
    reservation_id: int
):

    reservation = session.get(
        Reservation,
        reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.status != "pendiente":
        raise HTTPException(
            status_code=400,
            detail="Solo reservas pendientes"
        )

    reservations = session.exec(
        select(Reservation).where(
            Reservation.space_id
            ==
            reservation.space_id,

            Reservation.id
            !=
            reservation.id,

            Reservation.deleted_at
            ==
            None
        )
    ).all()

    validate_reservation_overlap(
        reservations,
        reservation.start_at,
        reservation.end_at
    )

    reservation.status = "aprobada"

    session.add(reservation)
    session.commit()
    session.refresh(reservation)

    return reservation


# RECHAZAR RESERVA
def reject_reservation_service(
    session: Session,
    reservation_id: int
):

    reservation = session.get(
        Reservation,
        reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.status != "pendiente":
        raise HTTPException(
            status_code=400,
            detail="Solo reservas pendientes"
        )

    reservation.status = "rechazada"

    session.add(reservation)
    session.commit()
    session.refresh(reservation)

    return reservation


# LISTAR MIS RESERVAS
def list_my_reservations_service(
    session: Session,
    current_user: User
):

    reservations = session.exec(
        select(Reservation).where(
            Reservation.user_id
            ==
            current_user.id,

            Reservation.deleted_at
            ==
            None
        ).order_by(
            Reservation.start_at.asc()
        )
    ).all()

    return reservations


# LISTAR TODAS LAS RESERVAS
def list_all_reservations_service(
    session: Session,
    skip: int = 0,
    limit: int = 10,
    order_by: str = "recent"
):

    query = select(Reservation).where(
        Reservation.deleted_at
        ==
        None
    )

    if order_by == "recent":

        query = query.order_by(
            Reservation.created_at.desc()
        )

    elif order_by == "upcoming":

        query = query.order_by(
            Reservation.start_at.asc()
        )

    reservations = session.exec(
        query.offset(skip).limit(limit)
    ).all()

    return reservations


# BUSCAR RESERVAS
def search_reservations_service(
    session: Session,
    reason: str,
    skip: int = 0,
    limit: int = 10
):

    reservations = session.exec(
        select(Reservation).where(
            Reservation.reason.contains(reason),

            Reservation.deleted_at
            ==
            None
        ).offset(skip).limit(limit)
    ).all()

    return reservations


# FILTRAR RESERVAS
def filter_reservations_service(
    session: Session,
    current_user: User,
    status: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    include_deleted: bool = False,
    skip: int = 0,
    limit: int = 10
):

    query = select(Reservation)

    if not include_deleted:

        query = query.where(
            Reservation.deleted_at
            ==
            None
        )

    else:

        if current_user.role != "administrador":
            raise HTTPException(
                status_code=403,
                detail="Solo admin puede ver eliminados"
            )

    if status:

        query = query.where(
            Reservation.status
            ==
            status
        )

    if start_date:

        query = query.where(
            Reservation.start_at
            >=
            start_date
        )

    if end_date:

        query = query.where(
            Reservation.end_at
            <=
            end_date
        )

    query = query.order_by(
        Reservation.start_at.asc()
    )

    reservations = session.exec(
        query.offset(skip).limit(limit)
    ).all()

    return reservations


# OBTENER RESERVA
def get_reservation_service(
    session: Session,
    reservation_id: int
):

    reservation = session.get(
        Reservation,
        reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    return reservation


# EDITAR RESERVA
def update_reservation_service(
    session: Session,
    current_user: User,
    reservation_id: int,
    reservation_in: ReservationUpdate
):

    reservation = session.get(
        Reservation,
        reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if (
        reservation.user_id != current_user.id
        and
        current_user.role != "administrador"
    ):
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    if reservation.status != "pendiente":
        raise HTTPException(
            status_code=400,
            detail="Solo reservas pendientes"
        )

    update_data = reservation_in.model_dump(
        exclude_unset=True
    )

    new_start = update_data.get(
        "start_at",
        reservation.start_at
    )

    new_end = update_data.get(
        "end_at",
        reservation.end_at
    )

    if new_start >= new_end:
        raise HTTPException(
            status_code=400,
            detail="Fechas inválidas"
        )

    reservations = session.exec(
        select(Reservation).where(
            Reservation.space_id
            ==
            reservation.space_id,

            Reservation.id
            !=
            reservation.id,

            Reservation.deleted_at
            ==
            None
        )
    ).all()

    validate_reservation_overlap(
        reservations,
        new_start,
        new_end
    )

    reservation.sqlmodel_update(
        update_data
    )

    session.add(reservation)
    session.commit()
    session.refresh(reservation)

    return reservation


# CANCELAR RESERVA
def cancel_reservation_service(
    session: Session,
    current_user: User,
    reservation_id: int
):

    reservation = session.get(
        Reservation,
        reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if (
        reservation.user_id != current_user.id
        and
        current_user.role != "administrador"
    ):
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    if reservation.status in [
        "finalizada",
        "cancelada"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Reserva ya finalizada o cancelada"
        )

    reservation.status = "cancelada"

    reservation.cancelled_at = datetime.now(
        timezone.utc
    )

    session.add(reservation)
    session.commit()

    return {
        "detail":
        "Reserva cancelada"
    }


# ELIMINAR RESERVA
def delete_reservation_service(
    session: Session,
    current_user: User,
    reservation_id: int
):

    reservation = session.get(
        Reservation,
        reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if (
        reservation.user_id != current_user.id
        and
        current_user.role != "administrador"
    ):
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    reservation.deleted_at = datetime.now(
        timezone.utc
    )

    session.add(reservation)
    session.commit()

    return {
        "detail":
        "Reserva eliminada"
    }


# RESTAURAR RESERVA
def restore_reservation_service(
    session: Session,
    reservation_id: int
):

    reservation = session.get(
        Reservation,
        reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.deleted_at is None:
        raise HTTPException(
            status_code=400,
            detail="La reserva no está eliminada"
        )

    reservation.deleted_at = None

    session.add(reservation)
    session.commit()
    session.refresh(reservation)

    return reservation