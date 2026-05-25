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

from app.models.resource_material import (
    ResourceMaterial
)

from app.schemas.resource_material import (
    ResourceMaterialCreate,
    ResourceMaterialUpdateAdmin
)


# CREAR MATERIAL
def create_material_service(
    session: Session,
    material_in: ResourceMaterialCreate
):

    existing_material = session.exec(
        select(ResourceMaterial).where(
            ResourceMaterial.identifier
            ==
            material_in.identifier
        )
    ).first()

    if existing_material:
        raise HTTPException(
            status_code=400,
            detail="El identificador ya existe"
        )

    material = ResourceMaterial(
        name=material_in.name,
        category=material_in.category,
        identifier=material_in.identifier,
        state=material_in.state
    )

    session.add(material)
    session.commit()
    session.refresh(material)

    return material


# LISTAR MATERIALES
def list_materials_service(
    session: Session
):

    materials = session.exec(
        select(ResourceMaterial).where(
            ResourceMaterial.is_active == True,
            ResourceMaterial.deleted_at == None
        )
    ).all()

    return materials


# OBTENER MATERIAL
def get_material_service(
    session: Session,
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

    if material.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Material no encontrado"
        )

    return material


# EDITAR MATERIAL
def update_material_service(
    session: Session,
    material_id: int,
    material_in: ResourceMaterialUpdateAdmin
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

    if material.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Material no encontrado"
        )

    update_data = material_in.model_dump(
        exclude_unset=True
    )

    material.sqlmodel_update(
        update_data
    )

    session.add(material)
    session.commit()
    session.refresh(material)

    return material


# CAMBIAR ESTADO MATERIAL
def change_material_state_service(
    session: Session,
    material_id: int,
    state: str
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

    if material.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Material no encontrado"
        )

    material.state = state

    session.add(material)
    session.commit()
    session.refresh(material)

    return material


# ELIMINAR MATERIAL
def delete_material_service(
    session: Session,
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

    if material.deleted_at:
        raise HTTPException(
            status_code=400,
            detail="Material ya eliminado"
        )

    material.is_active = False

    material.deleted_at = datetime.now(
        timezone.utc
    )

    session.add(material)
    session.commit()

    return {
        "detail":
        "Material eliminado"
    }


# VER MATERIALES ELIMINADOS
def get_deleted_materials_service(
    session: Session
):

    materials = session.exec(
        select(ResourceMaterial).where(
            ResourceMaterial.deleted_at != None
        )
    ).all()

    return materials


# RESTAURAR MATERIAL
def restore_material_service(
    session: Session,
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

    material.is_active = True

    material.deleted_at = None

    session.add(material)
    session.commit()
    session.refresh(material)

    return material