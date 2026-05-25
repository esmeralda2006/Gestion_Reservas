from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session, select
from typing import Optional
import jwt
from app.db import get_session
from app.models.users import User
from app.core.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

class RedirectException(Exception):
    def __init__(self, location: str):
        self.location = location

def get_token_from_request(request: Request) -> Optional[str]:
    # 1. Authorization header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        return auth_header.split(" ")[1]
    
    # 2. Cookie
    cookie_token = request.cookies.get("access_token")
    if cookie_token:
        return cookie_token
        
    # 3. Session
    if "token" in request.session:
        return request.session["token"]
        
    return None

#USUARIO VERIFICADO
def get_current_user(
    request: Request,
    session: Session = Depends(get_session),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = get_token_from_request(request)
    
    if not token:
        # Si es ruta web, redirigir
        if request.url.path.startswith("/web") and request.url.path not in ["/web/login", "/web/register", "/web/forgot-password"]:
            raise RedirectException(location="/web/login")
        raise credentials_exception

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            if request.url.path.startswith("/web"):
                raise RedirectException(location="/web/login")
            raise credentials_exception
    except jwt.PyJWTError:
        if request.url.path.startswith("/web"):
            raise RedirectException(location="/web/login")
        raise credentials_exception
    
    user = session.get(
        User,
        int(user_id)
    )

    if not user:
        if request.url.path.startswith("/web"):
            raise RedirectException(location="/web/login")
        raise credentials_exception

    # USUARIO DESACTIVADO
    if not user.is_active:
        if request.url.path.startswith("/web"):
            request.session.clear()
            raise RedirectException(location="/web/login?error=Usuario%20inactivo")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )

    # USUARIO ELIMINADO LOGICAMENTE
    if user.deleted_at:
        if request.url.path.startswith("/web"):
            request.session.clear()
            raise RedirectException(location="/web/login?error=Usuario%20eliminado")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario eliminado"
        )

    return user

#USUARIO ADMIN
def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != "administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sin permisos de administrador"
        )
    return current_user


