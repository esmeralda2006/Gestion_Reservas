from fastapi import (
    APIRouter,
    Depends
)

from sqlmodel import (
    Session
)

from app.db import get_session

from app.schemas.user import (
    UserCreate,
    UserRead
)

from app.schemas.auth import (
    LoginRequest,
    Token,
    RefreshRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest
)

from app.services.auth_service import (
    register_user_service,
    login_user_service,
    refresh_token_service,
    logout_user_service,
    forgot_password_service,
    reset_password_service
)

router = APIRouter(
)


# REGISTER
@router.post(
    "/auth/register",
    response_model=UserRead
)
def register_user(
    user_in: UserCreate,
    session: Session = Depends(get_session)
):

    return register_user_service(
        session=session,
        user_in=user_in
    )


# LOGIN
@router.post(
    "/auth/login",
    response_model=Token
)
def login(
    request: LoginRequest,
    session: Session = Depends(get_session)
):

    return login_user_service(
        session=session,
        request=request
    )


# REFRESH TOKEN
@router.post(
    "/auth/refresh",
    response_model=Token
)
def refresh_token(
    request: RefreshRequest,
    session: Session = Depends(get_session)
):

    return refresh_token_service(
        session=session,
        request=request
    )


# LOGOUT
@router.post("/auth/logout")
def logout(
    request: RefreshRequest,
    session: Session = Depends(get_session)
):

    return logout_user_service(
        session=session,
        request=request
    )


# FORGOT PASSWORD
@router.post("/auth/forgot-password")
def forgot_password(
    request: ForgotPasswordRequest,
    session: Session = Depends(get_session)
):

    return forgot_password_service(
        session=session,
        email=request.email
    )


# RESET PASSWORD
@router.post("/auth/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    session: Session = Depends(get_session)
):

    return reset_password_service(
        session=session,
        token=request.token,
        new_password=request.new_password
    )