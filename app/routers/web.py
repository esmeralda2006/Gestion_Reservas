from fastapi import (
    APIRouter,
    Request,
    Depends,
    HTTPException,
    Form,
    File,
    UploadFile
)
from sqlmodel import Session, select
from typing import Optional
from datetime import datetime
import os
import shutil

from app.db import get_session
from app.models.space import Space
from app.models.reservation import Reservation
from app.models.resource_material import ResourceMaterial
from app.models.incident import Incident
from app.models.users import User

from fastapi.responses import (
    HTMLResponse,
    RedirectResponse
)

from fastapi.templating import (
    Jinja2Templates
)

from app.dependencies.auth import (
    get_current_user
)

from app.core.security import hashed_password
from app.core.config import settings
from app.services.auth_service import authenticate_user, create_tokens

router = APIRouter(
)

templates = Jinja2Templates(
    directory="app/templates"
)


# INICIO
@router.get(
    "/web"
)
def home(
    request: Request,
    current_user: User = Depends(
        get_current_user
    )
):
    return RedirectResponse(
        url="/web/dashboard",
        status_code=303
    )


# LOGIN
@router.get(
    "/web/login",
    response_class=HTMLResponse
)
def login_page(
    request: Request,
    error: Optional[str] = None,
    success: Optional[str] = None
):

    return templates.TemplateResponse(
        request,
        "login.html",
        {
            "request": request,
            "error": error,
            "success": success
        }
    )


# REGISTER
@router.get(
    "/web/register",
    response_class=HTMLResponse
)
def register_page(
    request: Request
):

    return templates.TemplateResponse(
        request,
        "register.html",
        {
            "request": request
        }
    )


# FORGOT PASSWORD
@router.get(
    "/web/forgot-password",
    response_class=HTMLResponse
)
def forgot_password_page(
    request: Request,
    error: Optional[str] = None,
    success: Optional[str] = None
):

    return templates.TemplateResponse(
        request,
        "forgot_password.html",
        {
            "request": request,
            "error": error,
            "success": success
        }
    )


# FORGOT PASSWORD POST
@router.post("/web/forgot-password")
def web_forgot_password(
    request: Request,
    email: str = Form(...),
    session: Session = Depends(get_session)
):
    from app.services.auth_service import forgot_password_service
    try:
        res = forgot_password_service(session=session, email=email)
        if "reset_token" in res:
            token = res["reset_token"]
            success_msg = "El correo electrónico es válido. Puedes ingresar tu nueva contraseña."
            return RedirectResponse(
                url=f"/web/reset-password?token={token}&success={success_msg}",
                status_code=303
            )
        else:
            error_msg = "No se puede recuperar la contraseña porque el correo no está en la base de datos."
            return RedirectResponse(
                url=f"/web/forgot-password?error={error_msg}",
                status_code=303
            )
    except Exception as e:
        detail = getattr(e, "detail", str(e))
        return RedirectResponse(
            url=f"/web/forgot-password?error={detail}",
            status_code=303
        )


# RESET PASSWORD GET
@router.get(
    "/web/reset-password",
    response_class=HTMLResponse
)
def web_reset_password_page(
    request: Request,
    token: str,
    error: Optional[str] = None,
    success: Optional[str] = None,
    session: Session = Depends(get_session)
):
    from app.models.password_reset_token import PasswordResetToken
    token_db = session.exec(
        select(PasswordResetToken).where(
            PasswordResetToken.token == token
        )
    ).first()

    if not token_db or token_db.is_used() or token_db.is_expired():
        # Redirigir a login con un error si el token es inválido, usado o expirado
        return RedirectResponse(
            url="/web/login?error=El%20token%20de%20recuperaci%C3%B3n%20es%20inv%C3%A1lido%20o%20ha%20expirado",
            status_code=303
        )

    return templates.TemplateResponse(
        request,
        "reset_password.html",
        {
            "request": request,
            "token": token,
            "error": error,
            "success": success
        }
    )


# RESET PASSWORD POST
@router.post("/web/reset-password")
def web_reset_password(
    request: Request,
    token: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    session: Session = Depends(get_session)
):
    from app.schemas.user import UserPasswordUpdate
    from app.services.auth_service import reset_password_service
    
    if new_password != confirm_password:
        return RedirectResponse(
            url=f"/web/reset-password?token={token}&error=Las%20contraseñas%20no%20coinciden",
            status_code=303
        )

    try:
        # Validar la contraseña usando el esquema Pydantic para asegurar que cumple las reglas
        # Usamos UserPasswordUpdate que tiene el validador (min 8 chars, 1 mayúscula, 1 número)
        # Pasamos el current_password como vacío temporalmente ya que el validador sólo aplica a new_password
        password_schema = UserPasswordUpdate(current_password="dummy", new_password=new_password)
        
        # Guardar en base de datos usando el servicio de autenticación
        reset_password_service(session=session, token=token, new_password=password_schema.new_password)
        
        return RedirectResponse(
            url="/web/login?success=Contraseña%20restablecida%20con%20éxito.%20Por%20favor%20inicia%20sesión.",
            status_code=303
        )
    except Exception as e:
        detail = getattr(e, "detail", str(e))
        return RedirectResponse(
            url=f"/web/reset-password?token={token}&error={detail}",
            status_code=303
        )


# DASHBOARD
@router.get(
    "/web/dashboard",
    response_class=HTMLResponse
)
def dashboard(
    request: Request,
    current_user: User = Depends(
        get_current_user
    ),
    session: Session = Depends(get_session)
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    # Fetch total active spaces count
    spaces_count = len(session.exec(select(Space).where(Space.deleted_at == None)).all())

    # Fetch total active reservations count for current user (or all if staff)
    if current_user.role == "administrador":
        reservations_count = len(session.exec(select(Reservation).where(Reservation.deleted_at == None)).all())
    else:
        reservations_count = len(session.exec(select(Reservation).where(Reservation.user_id == current_user.id, Reservation.deleted_at == None)).all())

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "request": request,
            "current_user": current_user,
            "spaces_count": spaces_count,
            "reservations_count": reservations_count
        }
    )


# PERFIL
@router.get(
    "/web/profile",
    response_class=HTMLResponse
)
def profile_page(
    request: Request,
    error: Optional[str] = None,
    success: Optional[str] = None,
    current_user: User = Depends(
        get_current_user
    )
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    return templates.TemplateResponse(
        request,
        "profile.html",
        {
            "request": request,
            "current_user": current_user,
            "error": error,
            "success": success
        }
    )


# SUBIR AVATAR WEB
@router.post("/web/users/avatar")
def web_upload_avatar(
    avatar: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    from app.services.user_service import upload_avatar_service
    try:
        upload_avatar_service(session=session, current_user=current_user, avatar=avatar)
    except Exception as e:
        detail = getattr(e, "detail", str(e))
        return RedirectResponse(url=f"/web/profile?error={detail}", status_code=303)
    return RedirectResponse(url="/web/profile?success=Avatar%20actualizado", status_code=303)


# EDITAR PERFIL WEB
@router.post("/web/users/profile")
def web_update_profile(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    from app.schemas.user import UserUpdate
    from app.services.user_service import update_profile_service
    user_in = UserUpdate(name=name, email=email)
    try:
        update_profile_service(session=session, current_user=current_user, user_in=user_in)
    except Exception as e:
        detail = getattr(e, "detail", str(e))
        return RedirectResponse(url=f"/web/profile?error={detail}", status_code=303)
    return RedirectResponse(url="/web/profile?success=Datos%20personales%20actualizados", status_code=303)


# CAMBIAR CONTRASEÑA WEB
@router.post("/web/users/password")
def web_update_password(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    from app.schemas.user import UserPasswordUpdate
    from app.services.user_service import update_password_service
    try:
        password_in = UserPasswordUpdate(current_password=current_password, new_password=new_password)
        update_password_service(session=session, current_user=current_user, password_in=password_in)
    except Exception as e:
        detail = getattr(e, "detail", str(e))
        return RedirectResponse(url=f"/web/profile?error={detail}", status_code=303)
    return RedirectResponse(url="/web/profile?success=Contraseña%20actualizada%20exitosamente", status_code=303)


# ESPACIOS
@router.get(
    "/web/spaces",
    response_class=HTMLResponse
)
def spaces_page(
    request: Request,
    current_user: User = Depends(
        get_current_user
    ),
    session: Session = Depends(get_session)
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )
        
    spaces = session.exec(select(Space).where(Space.deleted_at == None)).all()

    return templates.TemplateResponse(
        request,
        "spaces_list.html",
        {
            "request": request,
            "current_user": current_user,
            "spaces": spaces
        }
    )


@router.get(
    "/web/spaces/new",
    response_class=HTMLResponse
)
def new_space_page(
    request: Request,
    current_user: User = Depends(
        get_current_user
    )
):
    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )
        
    return templates.TemplateResponse(
        request,
        "spaces.form.html",
        {
            "request": request,
            "current_user": current_user
        }
    )


# REGISTRO ESPACIO POST
@router.post("/registro_espacio")
def web_registro_espacio(
    request: Request,
    nombre: str = Form(...),
    Tipo: str = Form(...),
    capacidad: int = Form(...),
    ubicacion: str = Form(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    space = Space(
        name=nombre,
        type=Tipo,
        capacity=capacidad,
        ubication=ubicacion,
        is_active=True
    )
    session.add(space)
    session.commit()
    return RedirectResponse(url="/web/spaces", status_code=303)


# EDITAR ESPACIO GET
@router.get("/web/spaces/edit/{space_id}", response_class=HTMLResponse)
def edit_space_page(
    space_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    space = session.get(Space, space_id)
    if not space or space.deleted_at:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
        
    return templates.TemplateResponse(
        request,
        "spaces.form.html",
        {
            "request": request,
            "current_user": current_user,
            "space": space
        }
    )


# EDITAR ESPACIO POST
@router.post("/spaces/edit/{space_id}")
def web_update_space(
    space_id: int,
    nombre: str = Form(...),
    Tipo: str = Form(...),
    capacidad: int = Form(...),
    ubicacion: str = Form(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    space = session.get(Space, space_id)
    if not space or space.deleted_at:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
        
    space.name = nombre
    space.type = Tipo
    space.capacity = capacidad
    space.ubication = ubicacion
    
    session.add(space)
    session.commit()
    return RedirectResponse(url="/web/spaces", status_code=303)


# RESERVAS
@router.get(
    "/web/reservations",
    response_class=HTMLResponse
)
def reservations_page(
    request: Request,
    current_user: User = Depends(
        get_current_user
    ),
    session: Session = Depends(get_session)
):

    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    reservations = session.exec(select(Reservation).where(Reservation.user_id == current_user.id)).all()

    return templates.TemplateResponse(
        request,
        "reservation_list_user.html",
        {
            "request": request,
            "current_user": current_user,
            "reservations": reservations
        }
    )


@router.get(
    "/web/reservations/new",
    response_class=HTMLResponse
)
def new_reservation_page(
    request: Request,
    space_id: Optional[int] = None,
    material_id: Optional[int] = None,
    current_user: User = Depends(
        get_current_user
    ),
    session: Session = Depends(get_session)
):
    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )
        
    espacios = session.exec(select(Space).where(Space.is_active == True, Space.deleted_at == None)).all()
    materiales = session.exec(select(ResourceMaterial).where(ResourceMaterial.is_active == True, ResourceMaterial.deleted_at == None)).all()
        
    return templates.TemplateResponse(
        request,
        "reservation_form.html",
        {
            "request": request,
            "current_user": current_user,
            "espacios": espacios,
            "materiales": materiales,
            "selected_space_id": space_id,
            "selected_material_id": material_id
        }
    )


# INCIDENCIAS
@router.get(
    "/web/incidents",
    response_class=HTMLResponse
)
def incidents_page(
    request: Request,
    prioridad: Optional[str] = None,
    estado: Optional[str] = None,
    current_user: User = Depends(
        get_current_user
    ),
    session: Session = Depends(get_session)
):
    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    query = select(Incident).where(Incident.deleted_at == None)
    
    # Segregación de Roles: Solicitante ve sólo las suyas, Admin/Responsable ve todas
    if current_user.role == 'solicitante':
        query = query.where(Incident.reporter_id == current_user.id)
        
    # Filtros
    if prioridad:
        query = query.where(Incident.priority == prioridad.lower())
    if estado:
        query = query.where(Incident.status == estado.lower())
        
    query = query.order_by(Incident.id.desc())
    incidents = session.exec(query).all()

    return templates.TemplateResponse(
        request,
        "incident_list.html",
        {
            "request": request,
            "current_user": current_user,
            "incidents": incidents,
            "prioridad": prioridad,
            "estado": estado
        }
    )


@router.get(
    "/web/incidents/new",
    response_class=HTMLResponse
)
def new_incident_page(
    request: Request,
    error: Optional[str] = None,
    current_user: User = Depends(
        get_current_user
    ),
    session: Session = Depends(get_session)
):
    if current_user.deleted_at:
        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )
        
    espacios = session.exec(select(Space).where(Space.is_active == True, Space.deleted_at == None)).all()
    
    if current_user.role == "administrador":
        reservas = session.exec(select(Reservation).where(Reservation.deleted_at == None)).all()
    else:
        reservas = session.exec(select(Reservation).where(Reservation.user_id == current_user.id, Reservation.deleted_at == None)).all()
        
    return templates.TemplateResponse(
        request,
        "incident_form.html",
        {
            "request": request,
            "current_user": current_user,
            "espacios": espacios,
            "reservas": reservas,
            "error": error
        }
    )


# REVISION DE RESERVAS (ADMIN/RESPONSABLE)
@router.get(
    "/web/revision_reservas",
    response_class=HTMLResponse
)
def revision_reservas_page(
    request: Request,
    current_user: User = Depends(
        get_current_user
    ),
    session: Session = Depends(get_session)
):

    if current_user.deleted_at or current_user.role != "administrador":
        raise HTTPException(
            status_code=403,
            detail="No tienes permisos para acceder a esta página"
        )

    # Obtenemos todas las reservas. Podríamos ordenar por recientes.
    reservations = session.exec(select(Reservation).order_by(Reservation.id.desc())).all()

    return templates.TemplateResponse(
        request,
        "revision_reservas.html",
        {
            "request": request,
            "current_user": current_user,
            "reservations": reservations
        }
    )


# =========================================================================
# 1. CORE AUTH WEB FORM POST HANDLERS
# =========================================================================

# WEB LOGIN POST
@router.post("/login")
def web_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    session: Session = Depends(get_session)
):
    user = authenticate_user(session, email, password)
    if not user:
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "request": request,
                "error": "Credenciales inválidas"
            }
        )
    if not user.is_active:
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "request": request,
                "error": "Usuario inactivo"
            }
        )
    if user.deleted_at:
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "request": request,
                "error": "Usuario eliminado"
            }
        )
    
    access_token, _ = create_tokens(session, user.id)
    request.session["token"] = access_token
    response = RedirectResponse(url="/web/dashboard", status_code=303)
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    return response


# WEB REGISTER POST
@router.post("/register")
def web_register(
    request: Request,
    email: str = Form(...),
    nombre: str = Form(...),
    password: str = Form(...),
    session: Session = Depends(get_session)
):
    existing = session.exec(select(User).where(User.email == email)).first()
    if existing:
        return templates.TemplateResponse(
            request,
            "register.html",
            {
                "request": request,
                "error": "El email ya existe"
            }
        )
    
    new_user = User(
        email=email,
        name=nombre,
        role="solicitante",
        hashed_password=hashed_password(password),
        is_active=True
    )
    session.add(new_user)
    session.commit()
    return RedirectResponse(url="/web/login?success=Usuario%20registrado", status_code=303)


# WEB LOGOUT
@router.get("/web/logout")
def web_logout(request: Request):
    request.session.clear()
    response = RedirectResponse(url="/web/login", status_code=303)
    response.delete_cookie("access_token")
    return response


# =========================================================================
# 2. USER ACTIONS (RESERVATIONS & INCIDENTS)
# =========================================================================

# CREAR RESERVA POST
@router.post("/registro_reserva")
def web_registro_reserva(
    request: Request,
    inicio_reserva: str = Form(...),
    fin_reserva: str = Form(...),
    espacio: int = Form(...),
    material: Optional[str] = Form(None),
    Motivo: str = Form(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    espacios = session.exec(select(Space).where(Space.is_active == True, Space.deleted_at == None)).all()
    materiales = session.exec(select(ResourceMaterial).where(ResourceMaterial.is_active == True, ResourceMaterial.deleted_at == None)).all()
    
    try:
        start_at = datetime.fromisoformat(inicio_reserva)
        end_at = datetime.fromisoformat(fin_reserva)
    except ValueError:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "espacios": espacios,
                "materiales": materiales,
                "error": "Formato de fecha inválido"
            }
        )

    if start_at >= end_at:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "espacios": espacios,
                "materiales": materiales,
                "error": "La fecha de inicio debe ser anterior a la de fin"
            }
        )

    space = session.get(Space, espacio)
    if not space or not space.is_active or space.deleted_at:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "espacios": espacios,
                "materiales": materiales,
                "error": "El espacio seleccionado no existe o está inactivo"
            }
        )

    resource_id = None
    if material and material.strip() != "":
        try:
            material_int = int(material)
            res = session.get(ResourceMaterial, material_int)
            if not res or not res.is_active or res.deleted_at:
                raise ValueError()
            if res.state in ["prestado", "mantenimiento"]:
                raise TypeError(f"El material no está disponible (Estado actual: {res.state})")
            resource_id = res.id
        except (ValueError, TypeError) as e:
            return templates.TemplateResponse(
                request,
                "reservation_form.html",
                {
                    "request": request,
                    "current_user": current_user,
                    "espacios": espacios,
                    "materiales": materiales,
                    "error": "El material seleccionado no existe o está inactivo"
                }
            )

    # Chequeo solapamiento
    from app.services.reservation_service import validate_reservation_overlap
    reservations = session.exec(
        select(Reservation).where(
            Reservation.space_id == espacio,
            Reservation.deleted_at == None
        )
    ).all()
    
    try:
        validate_reservation_overlap(reservations, start_at, end_at)
    except HTTPException as e:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "espacios": espacios,
                "materiales": materiales,
                "error": f"Error de solapamiento: {e.detail}"
            }
        )

    reservation = Reservation(
        user_id=current_user.id,
        space_id=espacio,
        resource_id=resource_id,
        start_at=start_at,
        end_at=end_at,
        reason=Motivo,
        status="pendiente"
    )
    session.add(reservation)
    session.commit()
    return RedirectResponse(url="/web/reservations", status_code=303)


# EDITAR RESERVA PAGE GET
@router.get("/web/reservations/edit/{reservation_id}", response_class=HTMLResponse)
def edit_reservation_page(
    reservation_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    reservation = session.get(Reservation, reservation_id)
    if not reservation or reservation.deleted_at:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
        
    if reservation.user_id != current_user.id and current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    if reservation.status != "pendiente":
        raise HTTPException(status_code=400, detail="Solo se pueden editar reservas pendientes")
        
    espacios = session.exec(select(Space).where(Space.is_active == True, Space.deleted_at == None)).all()
    materiales = session.exec(select(ResourceMaterial).where(ResourceMaterial.is_active == True, ResourceMaterial.deleted_at == None)).all()
    
    return templates.TemplateResponse(
        request,
        "reservation_form.html",
        {
            "request": request,
            "current_user": current_user,
            "reservation": reservation,
            "espacios": espacios,
            "materiales": materiales
        }
    )


# EDITAR RESERVA POST
@router.post("/reservations/edit/{reservation_id}")
def web_update_reservation(
    reservation_id: int,
    request: Request,
    inicio_reserva: str = Form(...),
    fin_reserva: str = Form(...),
    espacio: int = Form(...),
    material: Optional[str] = Form(None),
    Motivo: str = Form(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    reservation = session.get(Reservation, reservation_id)
    if not reservation or reservation.deleted_at:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
        
    if reservation.user_id != current_user.id and current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    if reservation.status != "pendiente":
        raise HTTPException(status_code=400, detail="Solo se pueden editar reservas pendientes")
        
    espacios = session.exec(select(Space).where(Space.is_active == True, Space.deleted_at == None)).all()
    materiales = session.exec(select(ResourceMaterial).where(ResourceMaterial.is_active == True, ResourceMaterial.deleted_at == None)).all()
    
    try:
        start_at = datetime.fromisoformat(inicio_reserva)
        end_at = datetime.fromisoformat(fin_reserva)
    except ValueError:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "reservation": reservation,
                "espacios": espacios,
                "materiales": materiales,
                "error": "Formato de fecha inválido"
            }
        )

    if start_at >= end_at:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "reservation": reservation,
                "espacios": espacios,
                "materiales": materiales,
                "error": "La fecha de inicio debe ser anterior a la de fin"
            }
        )

    space = session.get(Space, espacio)
    if not space or not space.is_active or space.deleted_at:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "reservation": reservation,
                "espacios": espacios,
                "materiales": materiales,
                "error": "El espacio seleccionado no existe o está inactivo"
            }
        )

    resource_id = None
    if material and material.strip() != "":
        try:
            material_int = int(material)
            res = session.get(ResourceMaterial, material_int)
            if not res or not res.is_active or res.deleted_at:
                raise ValueError()
            if res.state in ["prestado", "mantenimiento"]:
                raise TypeError(f"El material no está disponible (Estado actual: {res.state})")
            resource_id = res.id
        except (ValueError, TypeError) as e:
            return templates.TemplateResponse(
                request,
                "reservation_form.html",
                {
                    "request": request,
                    "current_user": current_user,
                    "reservation": reservation,
                    "espacios": espacios,
                    "materiales": materiales,
                    "error": str(e) if isinstance(e, TypeError) else "El material seleccionado no existe o está inactivo"
                }
            )

    # Chequeo solapamiento
    from app.services.reservation_service import validate_reservation_overlap
    reservations = session.exec(
        select(Reservation).where(
            Reservation.space_id == espacio,
            Reservation.id != reservation_id,
            Reservation.deleted_at == None
        )
    ).all()
    
    try:
        validate_reservation_overlap(reservations, start_at, end_at)
    except HTTPException as e:
        return templates.TemplateResponse(
            request,
            "reservation_form.html",
            {
                "request": request,
                "current_user": current_user,
                "reservation": reservation,
                "espacios": espacios,
                "materiales": materiales,
                "error": f"Error de solapamiento: {e.detail}"
            }
        )

    reservation.space_id = espacio
    reservation.resource_id = resource_id
    reservation.start_at = start_at
    reservation.end_at = end_at
    reservation.reason = Motivo
    session.add(reservation)
    session.commit()
    return RedirectResponse(url="/web/reservations", status_code=303)


# CANCELAR RESERVA POST
@router.post("/reservations/{reservation_id}/cancel")
def web_cancel_reservation(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    reservation = session.get(Reservation, reservation_id)
    if not reservation or reservation.deleted_at:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
        
    if reservation.user_id != current_user.id and current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    if reservation.status in ["finalizada", "cancelada"]:
        raise HTTPException(status_code=400, detail="La reserva ya está finalizada o cancelada")
        
    reservation.status = "cancelada"
    reservation.cancelled_at = datetime.now()
    session.add(reservation)
    session.commit()
    return RedirectResponse(url="/web/reservations", status_code=303)


# ELIMINAR RESERVA LOGICA POST
@router.post("/reservations/{reservation_id}/delete")
def web_delete_reservation(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    reservation = session.get(Reservation, reservation_id)
    if not reservation:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
        
    if reservation.user_id != current_user.id and current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    reservation.deleted_at = datetime.now()
    session.add(reservation)
    session.commit()
    return RedirectResponse(url="/web/reservations", status_code=303)


# REPORTAR INCIDENCIA POST
@router.post("/registro_incidencia")
def web_registro_incidencia(
    request: Request,
    titulo: str = Form(...),
    descripcion: str = Form(...),
    espacio: Optional[str] = Form(None),
    reserva: Optional[str] = Form(None),
    Prioridad: str = Form(...),
    estado: str = Form(...),
    archivo_incidencia: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    photo_path = None
    if archivo_incidencia and archivo_incidencia.filename:
        # 1. Validar extensión de imagen
        extension = os.path.splitext(archivo_incidencia.filename)[1].lower()
        allowed_extensions = [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"]
        if extension not in allowed_extensions:
            return RedirectResponse(
                url=f"/web/incidents/new?error=Formato%20no%20permitido.%20Solo%20se%20permiten%20im%C3%A1genes%20({',%20'.join(allowed_extensions)})",
                status_code=303
            )

        # 2. Validar tamaño del archivo según settings.MAX_UPLOAD_MB
        archivo_incidencia.file.seek(0, 2)
        size = archivo_incidencia.file.tell()
        archivo_incidencia.file.seek(0)
        if size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            return RedirectResponse(
                url=f"/web/incidents/new?error=El%20archivo%20supera%20el%20tama%C3%B1o%20m%C3%A1ximo%20permitido%20de%20{settings.MAX_UPLOAD_MB}MB",
                status_code=303
            )

        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        filename = f"{datetime.now().timestamp()}_{archivo_incidencia.filename}"
        dest_path = os.path.join(settings.UPLOAD_DIR, filename)
        with open(dest_path, "wb") as buffer:
            shutil.copyfileobj(archivo_incidencia.file, buffer)
        photo_path = f"/uploads/{filename}"

    espacio_id = None
    if espacio and espacio.strip() != "":
        try:
            espacio_id = int(espacio)
        except ValueError:
            pass

    reserva_id = None
    if reserva and reserva.strip() != "":
        try:
            reserva_id = int(reserva)
        except ValueError:
            pass

    if espacio_id is None and reserva_id is None:
        return RedirectResponse(
            url="/web/incidents/new?error=Debes%20seleccionar%20al%20menos%20un%20espacio%20o%20una%20reserva",
            status_code=303
        )

    incident = Incident(
        title=titulo,
        description=descripcion,
        space_id=espacio_id,
        reservation_id=reserva_id,
        reporter_id=current_user.id,
        priority=Prioridad.lower(),
        status=estado.lower(),
        photo=photo_path
    )
    session.add(incident)
    session.commit()
    return RedirectResponse(url="/web/incidents", status_code=303)


# =========================================================================
# 3. ADMIN PANEL & AUDIT FLOWS (USERS, SPACES, MATERIALS, RESTORE)
# =========================================================================

# ADMIN USUARIOS LIST
@router.get("/web/admin/users", response_class=HTMLResponse)
def admin_users_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    # Get all non-deleted users
    users = session.exec(select(User).where(User.deleted_at == None)).all()
    return templates.TemplateResponse(
        request,
        "admin_users.html",
        {
            "request": request,
            "current_user": current_user,
            "users": users
        }
    )


# TOGGLE ACTIVE USUARIO
@router.post("/admin/users/{user_id}/toggle-active")
def toggle_user_active(
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="No puedes desactivarte a ti mismo")
        
    user.is_active = not user.is_active
    session.add(user)
    session.commit()
    return RedirectResponse(url="/web/admin/users", status_code=303)


# CAMBIAR ROL USUARIO
@router.post("/admin/users/{user_id}/role")
def change_user_role(
    user_id: int,
    role: str = Form(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="No puedes cambiar tu propio rol")
        
    user.role = role
    session.add(user)
    session.commit()
    return RedirectResponse(url="/web/admin/users", status_code=303)


# ELIMINAR USUARIO LOGICO
@router.post("/admin/users/{user_id}/delete")
def delete_user_logical(
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="No puedes eliminarte a ti mismo")
        
    user.deleted_at = datetime.now()
    session.add(user)
    session.commit()
    return RedirectResponse(url="/web/admin/users", status_code=303)


# RESTAURAR USUARIO LOGICO
@router.post("/admin/users/{user_id}/restore")
def restore_user_logical(
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
        
    user.deleted_at = None
    session.add(user)
    session.commit()
    return RedirectResponse(url="/web/admin/users", status_code=303)


# LISTAR MATERIALES
@router.get("/web/materials", response_class=HTMLResponse)
def materials_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    materials = session.exec(select(ResourceMaterial).where(ResourceMaterial.deleted_at == None)).all()
    return templates.TemplateResponse(
        request,
        "materials_list.html",
        {
            "request": request,
            "current_user": current_user,
            "materials": materials
        }
    )


# CREAR MATERIAL GET
@router.get("/web/materials/new", response_class=HTMLResponse)
def new_material_page(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    return templates.TemplateResponse(
        request,
        "materials_form.html",
        {
            "request": request,
            "current_user": current_user
        }
    )


# EDITAR MATERIAL GET
@router.get("/web/materials/edit/{material_id}", response_class=HTMLResponse)
def edit_material_page(
    material_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    material = session.get(ResourceMaterial, material_id)
    if not material or material.deleted_at:
        raise HTTPException(status_code=404, detail="Material no encontrado")
        
    return templates.TemplateResponse(
        request,
        "materials_form.html",
        {
            "request": request,
            "current_user": current_user,
            "material": material
        }
    )


# REGISTRO/EDIT MATERIAL POST
@router.post("/registro_material")
def web_registro_material(
    request: Request,
    id: Optional[int] = Form(None),
    nombre: str = Form(...),
    categoria: str = Form(...),
    identificador: str = Form(...),
    estado: str = Form(...),
    is_active: bool = Form(True),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    if id:
        material = session.get(ResourceMaterial, id)
        if not material or material.deleted_at:
            raise HTTPException(status_code=404, detail="Material no encontrado")
        material.name = nombre
        material.category = categoria
        material.identifier = identificador
        material.state = estado.lower()
        material.is_active = is_active
    else:
        material = ResourceMaterial(
            name=nombre,
            category=categoria,
            identifier=identificador,
            state=estado.lower(),
            is_active=is_active
        )
        
    session.add(material)
    session.commit()
    return RedirectResponse(url="/web/materials", status_code=303)


# TOGGLE ACTIVE MATERIAL
@router.post("/materials/{material_id}/toggle-active")
def toggle_material_active(
    material_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    material = session.get(ResourceMaterial, material_id)
    if not material or material.deleted_at:
        raise HTTPException(status_code=404, detail="Material no encontrado")
        
    material.is_active = not material.is_active
    session.add(material)
    session.commit()
    return RedirectResponse(url="/web/materials", status_code=303)


# ELIMINAR MATERIAL LOGICO
@router.post("/materials/{material_id}/delete")
def delete_material_logical(
    material_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    material = session.get(ResourceMaterial, material_id)
    if not material:
        raise HTTPException(status_code=404, detail="Material no encontrado")
        
    material.deleted_at = datetime.now()
    session.add(material)
    session.commit()
    return RedirectResponse(url="/web/materials", status_code=303)


# TOGGLE ACTIVE ESPACIO
@router.post("/spaces/{space_id}/toggle-active")
def toggle_space_active(
    space_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    space = session.get(Space, space_id)
    if not space or space.deleted_at:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
        
    space.is_active = not space.is_active
    session.add(space)
    session.commit()
    return RedirectResponse(url="/web/spaces", status_code=303)


# ELIMINAR ESPACIO LOGICO
@router.post("/spaces/{space_id}/delete")
def delete_space_logical(
    space_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    space = session.get(Space, space_id)
    if not space:
        raise HTTPException(status_code=404, detail="Espacio no encontrado")
        
    space.deleted_at = datetime.now()
    session.add(space)
    session.commit()
    return RedirectResponse(url="/web/spaces", status_code=303)


# CAMBIAR ESTADO INCIDENCIA POST
@router.post("/incidents/{incident_id}/status")
def change_incident_status(
    incident_id: int,
    estado: str = Form(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    incident = session.get(Incident, incident_id)
    if not incident or incident.deleted_at:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
        
    incident.status = estado.lower()
    session.add(incident)
    session.commit()
    return RedirectResponse(url="/web/incidents", status_code=303)


# ELIMINAR INCIDENCIA LOGICA POST
@router.post("/incidents/{incident_id}/delete")
def delete_incident_logical(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    incident = session.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
        
    incident.deleted_at = datetime.now()
    session.add(incident)
    session.commit()
    return RedirectResponse(url="/web/incidents", status_code=303)


# EDITAR INCIDENCIA PAGE GET
@router.get("/web/incidents/edit/{incident_id}", response_class=HTMLResponse)
def edit_incident_page(
    incident_id: int,
    request: Request,
    error: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    incident = session.get(Incident, incident_id)
    if not incident or incident.deleted_at:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
        
    if incident.reporter_id != current_user.id and current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    espacios = session.exec(select(Space).where(Space.is_active == True, Space.deleted_at == None)).all()
    
    if current_user.role == "administrador":
        reservas = session.exec(select(Reservation).where(Reservation.deleted_at == None)).all()
    else:
        reservas = session.exec(select(Reservation).where(Reservation.user_id == current_user.id, Reservation.deleted_at == None)).all()
        
    return templates.TemplateResponse(
        request,
        "incident_form.html",
        {
            "request": request,
            "current_user": current_user,
            "incident": incident,
            "espacios": espacios,
            "reservas": reservas,
            "error": error
        }
    )


# EDITAR INCIDENCIA POST
@router.post("/incidents/edit/{incident_id}")
def web_update_incident(
    incident_id: int,
    request: Request,
    titulo: str = Form(...),
    descripcion: str = Form(...),
    espacio: Optional[str] = Form(None),
    reserva: Optional[str] = Form(None),
    Prioridad: str = Form(...),
    estado: str = Form(...),
    archivo_incidencia: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    incident = session.get(Incident, incident_id)
    if not incident or incident.deleted_at:
        raise HTTPException(status_code=404, detail="Incidencia no encontrada")
        
    if incident.reporter_id != current_user.id and current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
    
    # Actualizar datos básicos
    incident.title = titulo
    incident.description = descripcion
    incident.priority = Prioridad.lower()
    incident.status = estado.lower()
    
    # Procesar espacio
    if espacio and espacio.strip() != "":
        try:
            incident.space_id = int(espacio)
        except ValueError:
            incident.space_id = None
    else:
        incident.space_id = None
    
    # Procesar reserva
    if reserva and reserva.strip() != "":
        try:
            incident.reservation_id = int(reserva)
        except ValueError:
            incident.reservation_id = None
    else:
        incident.reservation_id = None

    if incident.space_id is None and incident.reservation_id is None:
        return RedirectResponse(
            url=f"/web/incidents/edit/{incident_id}?error=Debes%20seleccionar%20al%20menos%20un%20espacio%20o%20una%20reserva",
            status_code=303
        )
    
    # Procesar foto si se carga una nueva
    if archivo_incidencia and archivo_incidencia.filename:
        # 1. Validar extensión de imagen
        extension = os.path.splitext(archivo_incidencia.filename)[1].lower()
        allowed_extensions = [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"]
        if extension not in allowed_extensions:
            return RedirectResponse(
                url=f"/web/incidents/edit/{incident_id}?error=Formato%20no%20permitido.%20Solo%20se%20permiten%20im%C3%A1genes%20({',%20'.join(allowed_extensions)})",
                status_code=303
            )

        # 2. Validar tamaño del archivo según settings.MAX_UPLOAD_MB
        archivo_incidencia.file.seek(0, 2)
        size = archivo_incidencia.file.tell()
        archivo_incidencia.file.seek(0)
        if size > settings.MAX_UPLOAD_MB * 1024 * 1024:
            return RedirectResponse(
                url=f"/web/incidents/edit/{incident_id}?error=El%20archivo%20supera%20el%20tama%C3%B1o%20m%C3%A1ximo%20permitido%20de%20{settings.MAX_UPLOAD_MB}MB",
                status_code=303
            )

        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        filename = f"{datetime.now().timestamp()}_{archivo_incidencia.filename}"
        dest_path = os.path.join(settings.UPLOAD_DIR, filename)
        with open(dest_path, "wb") as buffer:
            shutil.copyfileobj(archivo_incidencia.file, buffer)
        incident.photo = f"/uploads/{filename}"
    
    session.add(incident)
    session.commit()
    return RedirectResponse(url="/web/incidents", status_code=303)


# PANEL DE ELEMENTOS ELIMINADOS LOGICAMENTE
@router.get("/web/admin/deleted", response_class=HTMLResponse)
def deleted_elements_page(
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    users = session.exec(select(User).where(User.deleted_at != None)).all()
    spaces = session.exec(select(Space).where(Space.deleted_at != None)).all()
    materials = session.exec(select(ResourceMaterial).where(ResourceMaterial.deleted_at != None)).all()
    reservations = session.exec(select(Reservation).where(Reservation.deleted_at != None)).all()
    incidents = session.exec(select(Incident).where(Incident.deleted_at != None)).all()
    
    return templates.TemplateResponse(
        request,
        "deleted_elements.html",
        {
            "request": request,
            "current_user": current_user,
            "users": users,
            "spaces": spaces,
            "materials": materials,
            "reservations": reservations,
            "incidents": incidents
        }
    )


# RESTAURAR ELEMENTO ELIMINADO LOGICAMENTE
@router.post("/admin/restore/{type}/{item_id}")
def restore_deleted_item(
    type: str,
    item_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
        
    if type == "user":
        item = session.get(User, item_id)
    elif type == "space":
        item = session.get(Space, item_id)
    elif type == "material":
        item = session.get(ResourceMaterial, item_id)
    elif type == "reservation":
        item = session.get(Reservation, item_id)
    elif type == "incident":
        item = session.get(Incident, item_id)
    else:
        raise HTTPException(status_code=400, detail="Tipo de elemento inválido")
        
    if not item:
        raise HTTPException(status_code=404, detail="Elemento no encontrado")
        
    item.deleted_at = None
    session.add(item)
    session.commit()
    return RedirectResponse(url="/web/admin/deleted", status_code=303)


# APROBAR RESERVA POST
@router.post("/web/reservations/{reservation_id}/approve")
def web_approve_reservation(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
    from app.services.reservation_service import approve_reservation_service
    approve_reservation_service(session=session, reservation_id=reservation_id)
    return RedirectResponse(url="/web/revision_reservas", status_code=303)


# RECHAZAR RESERVA POST
@router.post("/web/reservations/{reservation_id}/reject")
def web_reject_reservation(
    reservation_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    if current_user.role != "administrador":
        raise HTTPException(status_code=403, detail="Sin permisos")
    from app.services.reservation_service import reject_reservation_service
    reject_reservation_service(session=session, reservation_id=reservation_id)
    return RedirectResponse(url="/web/revision_reservas", status_code=303)

