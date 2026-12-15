"""Configuración editable: lectura con valores de respaldo."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.defaults import DEFAULT_CONFIG
from app.db.models.configuracion import Configuracion


def obtener_configuracion(db: Session) -> dict[str, Any]:
    """Combina los valores guardados con los respaldos de la primera carga."""
    valores = dict(DEFAULT_CONFIG)
    for fila in db.scalars(select(Configuracion)).all():
        valores[fila.clave] = fila.valor
    return valores
