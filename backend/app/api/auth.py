"""Endpoints de acceso al panel: login, logout y recuperación de contraseña."""

from __future__ import annotations

import os

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models.administradora import Administradora
from app.db.session import get_db
from app.dependencias import requiere_admin
from app.limite import limiter
from app.schemas.auth import (
    LoginRequest,
    MensajeResponse,
    RecuperarRequest,
    RestablecerRequest,
    SesionResponse,
)
from app.servicios import seguridad
from app.servicios.correo import enviar_correo_recuperacion

router = APIRouter(prefix="/api/auth", tags=["autenticación"])

_MENSAJE_RECUPERACION = (
    "Si el correo está registrado, te enviamos un enlace para restablecer la contraseña."
)
_MENSAJE_TOKEN_INVALIDO = "El enlace no es válido o ya venció. Solicitá uno nuevo."


def _configurar_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
    )


def _borrar_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
    )


@router.post("/login", response_model=SesionResponse)
@limiter.limit("10/minute")
def login(
    request: Request,
    response: Response,
    datos: LoginRequest,
    db: Session = Depends(get_db),
) -> SesionResponse:
    """Valida correo y contraseña y emite la cookie de sesión administrativa."""
    administradora = db.scalar(
        select(Administradora).where(Administradora.correo == datos.correo)
    )

    if administradora is None:
        seguridad.verify_password_timing_safe(datos.password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos.",
        )

    if not seguridad.verify_password(administradora.password_hash, datos.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contraseña incorrectos.",
        )

    if seguridad.password_requiere_rehash(administradora.password_hash):
        administradora.password_hash = seguridad.hash_password(datos.password)
        db.commit()

    token = seguridad.crear_sesion(db, administradora)
    _configurar_cookie(response, token)
    return SesionResponse(correo=administradora.correo)


@router.post("/logout", response_model=MensajeResponse)
def logout(
    request: Request, response: Response, db: Session = Depends(get_db)
) -> MensajeResponse:
    """Cierra la sesión actual en el backend y elimina la cookie."""
    token = request.cookies.get(settings.session_cookie_name)
    seguridad.cerrar_sesion(db, token)
    _borrar_cookie(response)
    return MensajeResponse(mensaje="Sesión cerrada.")


@router.get("/sesion", response_model=SesionResponse)
def sesion_actual(
    administradora: Administradora = Depends(requiere_admin),
) -> SesionResponse:
    """Devuelve los datos mínimos de la sesión activa."""
    return SesionResponse(correo=administradora.correo)


@router.post("/recuperar", response_model=MensajeResponse)
@limiter.limit("3/minute")
def recuperar(
    request: Request,
    datos: RecuperarRequest,
    tareas: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MensajeResponse:
    """Envía un enlace de un solo uso sin revelar si el correo existe."""
    administradora = db.scalar(
        select(Administradora).where(Administradora.correo == datos.correo)
    )

    if administradora is not None:
        token = seguridad.crear_token_recuperacion(db, administradora)
        if os.getenv("VERCEL"):
            # En serverless el proceso puede congelarse tras enviar la respuesta.
            enviar_correo_recuperacion(administradora.correo, token)
        else:
            tareas.add_task(enviar_correo_recuperacion, administradora.correo, token)

    return MensajeResponse(mensaje=_MENSAJE_RECUPERACION)


@router.post("/restablecer", response_model=MensajeResponse)
@limiter.limit("5/minute")
def restablecer(
    request: Request,
    datos: RestablecerRequest,
    db: Session = Depends(get_db),
) -> MensajeResponse:
    """Cambia la contraseña usando un token vigente de un solo uso."""
    solicitud = seguridad.obtener_recuperacion_valida(db, datos.token)
    if solicitud is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_MENSAJE_TOKEN_INVALIDO,
        )

    seguridad.restablecer_password(db, solicitud, datos.password)
    return MensajeResponse(
        mensaje="Contraseña actualizada. Ya podés entrar con la nueva contraseña."
    )
