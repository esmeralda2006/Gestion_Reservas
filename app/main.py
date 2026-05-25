import os

from fastapi import FastAPI

from fastapi.staticfiles import StaticFiles

from starlette.middleware.sessions import (
    SessionMiddleware
)

from app.services.auth_service import create_admin_user
from app.core.config import settings

from app.db import create_db_and_tables

from app import models

from app.routers import (
    auth,
    users,
    spaces,
    reservations,
    incidents,
    resource_material as materials,
    web,
    admin
)

from fastapi.responses import RedirectResponse
from app.dependencies.auth import RedirectException

app = FastAPI(
    title=settings.APP_NAME
)

@app.exception_handler(RedirectException)
def redirect_exception_handler(request, exc):
    return RedirectResponse(url=exc.location, status_code=303)

app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY
)

app.mount(
    "/static",
    StaticFiles(directory="app/static"),
    name="static"
)

app.mount(
    "/uploads",
    StaticFiles(directory=settings.UPLOAD_DIR),
    name="uploads"
)

if not os.path.exists(
    settings.UPLOAD_DIR
):
    os.makedirs(
        settings.UPLOAD_DIR,
        exist_ok=True
    )



@app.on_event("startup")
def on_startup():
    create_db_and_tables()


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(spaces.router)
app.include_router(reservations.router)
app.include_router(incidents.router)
app.include_router(materials.router)
app.include_router(web.router)
app.include_router(admin.router)


@app.get("/")
def home():
    return {
        "ok": True
    }

# Crear un usuario administrador por defecto si no existe
@app.on_event("startup")
def startup():
    create_db_and_tables()
    create_admin_user()

    