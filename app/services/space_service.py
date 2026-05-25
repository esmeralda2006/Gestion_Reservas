from fastapi import (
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

from app.models.space import (
    Space
)

from app.schemas.space import (
    SpaceCreate,
    SpaceUpdateAdmin
)


# CREAR ESPACIO
def create_space_service(
    session: Session,
    space_in: SpaceCreate
):

    existing_space = session.exec(
        select(Space).where(
            Space.name == space_in.name,
            Space.deleted_at == None
        )
    ).first()

    if existing_space:
        raise HTTPException(
            status_code=400,
            detail="El espacio ya existe"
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
def list_spaces_service(
    session: Session,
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

    statement = statement.where(
        Space.is_active == True
    )

    if order_by == "name":

        statement = statement.order_by(
            Space.name.asc()
        )

    elif order_by == "capacity":

        statement = statement.order_by(
            Space.capacity.desc()
        )

    spaces = session.exec(
        statement.offset(skip).limit(limit)
    ).all()

    return spaces


# OBTENER ESPACIO
def get_space_service(
    session: Session,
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

    if space.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    return space


# EDITAR ESPACIO
def update_space_service(
    session: Session,
    space_id: int,
    space_in: SpaceUpdateAdmin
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

    update_data = space_in.model_dump(
        exclude_unset=True
    )

    if "name" in update_data:

        existing_space = session.exec(
            select(Space).where(
                Space.name == update_data["name"],
                Space.id != space.id,
                Space.deleted_at == None
            )
        ).first()

        if existing_space:
            raise HTTPException(
                status_code=400,
                detail="El nombre ya existe"
            )

    space.sqlmodel_update(
        update_data
    )

    session.add(space)
    session.commit()
    session.refresh(space)

    return space


# DESACTIVAR ESPACIO
def deactivate_space_service(
    session: Session,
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

    if space.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    space.is_active = False

    session.add(space)
    session.commit()
    session.refresh(space)

    return space


# ELIMINAR ESPACIO
def delete_space_service(
    session: Session,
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

    if space.deleted_at:
        raise HTTPException(
            status_code=400,
            detail="Espacio ya eliminado"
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


# VER ESPACIOS ELIMINADOS
def get_deleted_spaces_service(
    session: Session
):

    spaces = session.exec(
        select(Space).where(
            Space.deleted_at != None
        )
    ).all()

    return spaces


# RESTAURAR ESPACIO
def restore_space_service(
    session: Session,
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

    return space


# MANTENIMIENTO
def maintenance_space_service(
    session: Session,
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

    if space.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    space.is_active = False

    session.add(space)
    session.commit()
    session.refresh(space)

    return space


# DISPONIBLE
def available_space_service(
    session: Session,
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

    if space.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    space.is_active = True

    session.add(space)
    session.commit()
    session.refresh(space)

    return space