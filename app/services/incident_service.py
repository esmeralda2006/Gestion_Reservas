from fastapi import (
    HTTPException,
    UploadFile
)

from sqlmodel import (
    Session,
    select,
    or_
)

from datetime import (
    datetime,
    timezone
)

import os
import shutil
import secrets

from app.models.incident import (
    Incident
)

from app.models.space import (
    Space
)

from app.models.reservation import (
    Reservation
)

from app.models.users import (
    User
)

from app.schemas.incident import (
    IncidentCreate,
    IncidentUpdateAdmin,
    IncidentUpdateUser
)


# CREAR INCIDENCIA
def create_incident_service(
    session: Session,
    current_user: User,
    incident_in: IncidentCreate
):

    space = session.get(
        Space,
        incident_in.space_id
    )

    if not space:
        raise HTTPException(
            status_code=404,
            detail="Espacio no encontrado"
        )

    reservation = session.get(
        Reservation,
        incident_in.reservation_id
    )

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    if reservation.user_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Sin permisos"
        )

    incident = Incident(
        reporter_id=current_user.id,
        space_id=incident_in.space_id,
        reservation_id=incident_in.reservation_id,
        title=incident_in.title,
        description=incident_in.description,
        priority="media",
        status="abierta"
    )

    session.add(incident)
    session.commit()
    session.refresh(incident)

    return incident


# MIS INCIDENCIAS
def list_my_incidents_service(
    session: Session,
    current_user: User,
    query: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    order_by: str = "recent",
    skip: int = 0,
    limit: int = 20
):

    limit = min(limit, 100)

    statement = select(Incident).where(
        Incident.reporter_id == current_user.id,
        Incident.deleted_at == None
    )

    if query:
        statement = statement.where(
            or_(
                Incident.title.ilike(f"%{query}%"),
                Incident.description.ilike(f"%{query}%")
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

    if order_by == "priority":
        statement = statement.order_by(
            Incident.priority.asc()
        )

    else:
        statement = statement.order_by(
            Incident.created_at.desc()
        )

    statement = statement.offset(skip).limit(limit)

    return session.exec(statement).all()


# TODAS LAS INCIDENCIAS
def list_all_incidents_service(
    session: Session,
    query: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    include_deleted: bool = False,
    order_by: str = "recent",
    skip: int = 0,
    limit: int = 20
):

    limit = min(limit, 100)

    statement = select(Incident)

    if not include_deleted:
        statement = statement.where(
            Incident.deleted_at == None
        )

    if query:
        statement = statement.where(
            or_(
                Incident.title.ilike(f"%{query}%"),
                Incident.description.ilike(f"%{query}%")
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

    if order_by == "priority":
        statement = statement.order_by(
            Incident.priority.asc()
        )
    else:
        statement = statement.order_by(
            Incident.created_at.desc()
        )

    statement = statement.offset(skip).limit(limit)

    return session.exec(statement).all()


# OBTENER INCIDENCIA
def get_incident_service(
    session: Session,
    incident_id: int
):

    incident = session.get(Incident, incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incidencia no encontrada"
        )

    return incident


# EDITAR INCIDENCIA USUARIO
def update_incident_user_service(
    session: Session,
    current_user: User,
    incident_id: int,
    incident_in: IncidentUpdateUser
):

    incident = session.get(Incident, incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incidencia no encontrada"
        )

    if incident.reporter_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="No tienes permiso para editar esta incidencia"
        )

    if incident.status != "abierta":
        raise HTTPException(
            status_code=400,
            detail="Solo se pueden editar incidencias abiertas"
        )

    update_data = incident_in.model_dump(exclude_unset=True)
    incident.sqlmodel_update(update_data)

    session.add(incident)
    session.commit()
    session.refresh(incident)

    return incident


# EDITAR INCIDENCIA ADMIN
def update_incident_admin_service(
    session: Session,
    incident_id: int,
    incident_in: IncidentUpdateAdmin
):

    incident = session.get(Incident, incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incidencia no encontrada"
        )

    update_data = incident_in.model_dump(exclude_unset=True)
    incident.sqlmodel_update(update_data)

    session.add(incident)
    session.commit()
    session.refresh(incident)

    return incident


# SUBIR FOTO
def upload_incident_photo_service(
    session: Session,
    current_user: User,
    incident_id: int,
    photo: UploadFile
):

    incident = session.get(Incident, incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incidencia no encontrada"
        )

    if incident.reporter_id != current_user.id:
        # Aquí podrías permitir que el staff también suba fotos si es necesario
        raise HTTPException(
            status_code=403,
            detail="No tienes permiso"
        )

    if not photo.filename:
        raise HTTPException(
            status_code=400,
            detail="Archivo inválido"
        )

    # Validar tamaño máximo de subida
    from app.core.config import settings
    photo.file.seek(0, 2)
    size = photo.file.tell()
    photo.file.seek(0)
    if size > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"El archivo supera el tamaño máximo permitido de {settings.MAX_UPLOAD_MB}MB"
        )

    extension = os.path.splitext(photo.filename)[1].lower()
    if extension not in [".jpg", ".jpeg", ".png"]:
        raise HTTPException(
            status_code=400,
            detail="Formato no permitido"
        )

    os.makedirs("app/static/uploads/incidents", exist_ok=True)

    filename = f"{secrets.token_hex(16)}{extension}"
    file_path = f"app/static/uploads/incidents/{filename}"

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(photo.file, buffer)

    incident.photo_path = file_path

    session.add(incident)
    session.commit()
    session.refresh(incident)

    return {"photo_path": file_path}


# ELIMINAR INCIDENCIA
def delete_incident_service(
    session: Session,
    current_user: User,
    incident_id: int
):

    incident = session.get(Incident, incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incidencia no encontrada"
        )

    if incident.reporter_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="No tienes permiso"
        )

    incident.deleted_at = datetime.now(timezone.utc)

    session.add(incident)
    session.commit()

    return {"detail": "Incidencia eliminada"}


# RESTAURAR INCIDENCIA
def restore_incident_service(
    session: Session,
    incident_id: int
):

    incident = session.get(Incident, incident_id)

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incidencia no encontrada"
        )

    if incident.deleted_at is None:
        raise HTTPException(
            status_code=400,
            detail="La incidencia no está eliminada"
        )

    incident.deleted_at = None

    session.add(incident)
    session.commit()
    session.refresh(incident)

    return incident
