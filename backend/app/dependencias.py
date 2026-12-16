"""Dependencias compartidas: sesión administrativa y bloqueo de rutas privadas."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models.administradora import Administradora
from app.db.session import get_db
from app.servicios.seguridad import obtener_sesion_valida


def requiere_admin(
    request: Request, db: Session = Depends(get_db)
) -> Administradora:
    """Exige una cookie de sesión válida emitida por el backend."""
    token = request.cookies.get(settings.session_cookie_name)
    sesion = obtener_sesion_valida(db, token)
    if sesion is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión no válida o vencida.",
        )

    administradora = db.get(Administradora, sesion.administradora_id)
    if administradora is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión no válida o vencida.",
        )

    # Estructura preparada para agregar roles en el futuro sin implementarlos ahora.
    request.state.administradora_id = administradora.id
    request.state.sesion_id = sesion.id
    return administradora
