"""Rutas del panel administrativo. Todas exigen sesión válida."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.db.models.administradora import Administradora
from app.dependencias import requiere_admin

router = APIRouter(
    prefix="/api/admin",
    tags=["administración"],
    dependencies=[Depends(requiere_admin)],
)


@router.get("/estado")
def estado(administradora: Administradora = Depends(requiere_admin)) -> dict[str, str]:
    """Confirma que la sesión es válida y devuelve el correo autenticado."""
    return {"estado": "autenticada", "correo": administradora.correo}
