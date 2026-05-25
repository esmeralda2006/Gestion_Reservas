from datetime import (
    datetime
)

from fastapi import (
    HTTPException
)

from fastapi.responses import (
    RedirectResponse
)

from sqlmodel import (
    Session,
    select
)

from app.models.users import (
    User
)

from app.models.space import (
    Space
)

from app.models.resource_material import (
    ResourceMaterial
)

from app.models.reservation import (
    Reservation
)

from app.models.incident import (
    Incident
)


# DASHBOARD
def admin_dashboard_service(
    session: Session,
    current_admin: User
):

    users = session.exec(
        select(User).where(
            User.deleted_at == None
        )
    ).all()

    spaces = session.exec(
        select(Space).where(
            Space.deleted_at == None
        )
    ).all()

    materials = session.exec(
        select(ResourceMaterial).where(
            ResourceMaterial.deleted_at == None
        )
    ).all()

    reservations = session.exec(
        select(Reservation).where(
            Reservation.deleted_at == None
        )
    ).all()

    incidents = session.exec(
        select(Incident).where(
            Incident.deleted_at == None
        )
    ).all()

    return {
        "current_user": current_admin,
        "total_users": len(users),
        "total_spaces": len(spaces),
        "total_materials": len(materials),
        "total_reservations": len(reservations),
        "total_incidents": len(incidents)
    }


# LISTAR USUARIOS
def admin_users_service(
    session: Session,
    current_admin: User,
    query: str | None = None,
    is_active: bool | None = None,
    include_deleted: bool = False,
    order_by: str = "recent",
    skip: int = 0,
    limit: int = 10
):

    limit = min(limit, 100)

    statement = select(User)

    if query:

        statement = statement.where(
            (
                User.name.contains(query)
            )
            |
            (
                User.email.contains(query)
            )
        )

    if is_active is not None:

        statement = statement.where(
            User.is_active == is_active
        )

    if not include_deleted:

        statement = statement.where(
            User.deleted_at == None
        )

    if order_by == "recent":

        statement = statement.order_by(
            User.created_at.desc()
        )

    elif order_by == "oldest":

        statement = statement.order_by(
            User.created_at.asc()
        )

    users = session.exec(
        statement.offset(skip).limit(limit)
    ).all()

    return {
        "users": users,
        "current_user": current_admin,
        "filters": {
            "query": query,
            "is_active": is_active,
            "include_deleted": include_deleted,
            "order_by": order_by
        }
    }


# ACTIVAR/DESACTIVAR USUARIO
def toggle_user_active_service(
    session: Session,
    current_admin: User,
    user_id: int
):

    user = session.get(
        User,
        user_id
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    if user.id == current_admin.id:
        raise HTTPException(
            status_code=400,
            detail="No puedes desactivarte"
        )

    user.is_active = not user.is_active

    session.add(user)
    session.commit()
    session.refresh(user)

    return RedirectResponse(
        url="/admin/users",
        status_code=303
    )


# RESTAURAR USUARIO
def restore_user_service(
    session: Session,
    current_admin: User,
    user_id: int
):

    user = session.get(
        User,
        user_id
    )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    if user.deleted_at is None:
        raise HTTPException(
            status_code=400,
            detail="El usuario no está eliminado"
        )

    user.deleted_at = None
    user.is_active = True

    session.add(user)
    session.commit()
    session.refresh(user)

    return {
        "detail":
        "Usuario restaurado"
    }


# LISTAR ESPACIOS
def admin_spaces_service(
    session: Session,
    current_admin: User,
    query: str | None = None,
    type: str | None = None,
    min_capacity: int | None = None,
    include_deleted: bool = False,
    order_by: str = "name",
    skip: int = 0,
    limit: int = 10
):

    limit = min(limit, 100)

    statement = select(Space)

    if query:

        statement = statement.where(
            (
                Space.name.contains(query)
            )
            |
            (
                Space.ubication.contains(query)
            )
        )

    if type:

        statement = statement.where(
            Space.type == type
        )

    if min_capacity:

        statement = statement.where(
            Space.capacity >= min_capacity
        )

    if not include_deleted:

        statement = statement.where(
            Space.deleted_at == None
        )

    if order_by == "name":

        statement = statement.order_by(
            Space.name.asc()
        )

    spaces = session.exec(
        statement.offset(skip).limit(limit)
    ).all()

    return {
        "spaces": spaces,
        "current_user": current_admin,
        "filters": {
            "query": query,
            "type": type,
            "min_capacity": min_capacity,
            "include_deleted": include_deleted,
            "order_by": order_by
        }
    }


# LISTAR MATERIALES
def admin_materials_service(
    session: Session,
    current_admin: User,
    include_deleted: bool = False,
    skip: int = 0,
    limit: int = 10
):

    limit = min(limit, 100)

    statement = select(ResourceMaterial)

    if not include_deleted:

        statement = statement.where(
            ResourceMaterial.deleted_at == None
        )

    materials = session.exec(
        statement.offset(skip).limit(limit)
    ).all()

    return {
        "materials": materials,
        "current_user": current_admin,
        "filters": {
            "include_deleted": include_deleted
        }
    }


# LISTAR RESERVAS
def admin_reservations_service(
    session: Session,
    current_admin: User,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    order_by: str = "nearest",
    include_deleted: bool = False,
    skip: int = 0,
    limit: int = 10
):

    limit = min(limit, 100)

    statement = select(Reservation)

    if status:

        statement = statement.where(
            Reservation.status == status
        )

    if start_date:

        statement = statement.where(
            Reservation.start_at >= datetime.fromisoformat(start_date)
        )

    if end_date:

        statement = statement.where(
            Reservation.end_at <= datetime.fromisoformat(end_date)
        )

    if not include_deleted:

        statement = statement.where(
            Reservation.deleted_at == None
        )

    if order_by == "nearest":

        statement = statement.order_by(
            Reservation.start_at.asc()
        )

    elif order_by == "recent":

        statement = statement.order_by(
            Reservation.created_at.desc()
        )

    reservations = session.exec(
        statement.offset(skip).limit(limit)
    ).all()

    return {
        "reservations": reservations,
        "current_user": current_admin
    }


# RESTAURAR ESPACIO
def restore_space_service(
    session: Session,
    current_admin: User,
    space_id: int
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

    return RedirectResponse(
        url="/web/admin/deleted",
        status_code=303
    )


# RESTAURAR MATERIAL
def restore_material_service(
    session: Session,
    current_admin: User,
    material_id: int
):

    material = session.get(
        ResourceMaterial,
        material_id
    )

    if not material:
        raise HTTPException(
            status_code=404,
            detail="Material no encontrado"
        )

    if material.deleted_at is None:
        raise HTTPException(
            status_code=400,
            detail="El material no está eliminado"
        )

    material.is_available = True
    material.deleted_at = None

    session.add(material)
    session.commit()
    session.refresh(material)

    return RedirectResponse(
        url="/web/admin/deleted",
        status_code=303
    )


# RESTAURAR RESERVA
def restore_reservation_service(
    session: Session,
    current_admin: User,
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

    return RedirectResponse(
        url="/web/admin/deleted",
        status_code=303
    )

    return {
        "reservations": reservations,
        "current_user": current_admin,
        "filters": {
            "status": status,
            "start_date": start_date,
            "end_date": end_date,
            "include_deleted": include_deleted,
            "order_by": order_by
        }
    }


# LISTAR INCIDENCIAS
def admin_incidents_service(
    session: Session,
    current_admin: User,
    query: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    include_deleted: bool = False,
    order_by: str = "priority",
    skip: int = 0,
    limit: int = 10
):

    limit = min(limit, 100)

    statement = select(Incident)

    if query:

        statement = statement.where(
            (
                Incident.title.contains(query)
            )
            |
            (
                Incident.description.contains(query)
            )
        )

    if status:

        statement = statement.where(
            Incident.status == status
        )

    if priority:

        statement = statement.where(
            Incident.priority == priority
        )

    if not include_deleted:

        statement = statement.where(
            Incident.deleted_at == None
        )

    incidents = session.exec(
        statement.offset(skip).limit(limit)
    ).all()

    return {
        "incidents": incidents,
        "current_user": current_admin,
        "filters": {
            "query": query,
            "status": status,
            "priority": priority,
            "include_deleted": include_deleted,
            "order_by": order_by
        }
    }


# DESACTIVAR CUENTA
def deactivate_account_service(
    session: Session,
    current_admin: User,
    user_id: int
):

    user_db = session.get(
        User,
        user_id
    )

    if not user_db:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    if user_db.id == current_admin.id:
        raise HTTPException(
            status_code=400,
            detail="No puedes desactivarte a ti mismo"
        )

    user_db.is_active = False

    session.add(user_db)
    session.commit()
    session.refresh(user_db)

    return {
        "detail":
        "Cuenta desactivada"
    }