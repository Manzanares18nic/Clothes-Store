"""Configuración editable: lectura con valores de respaldo."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.defaults import DEFAULT_CONFIG
from app.db.models.configuracion import Configuracion
from app.schemas.publico import ConfiguracionPublica

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReglasNegocio:
    """Configuración ya validada que usan las reglas de apartado."""

    configuracion: ConfiguracionPublica
    anticipo_requerido_general: bool


def obtener_configuracion(db: Session) -> dict[str, Any]:
    """Combina los valores guardados con los respaldos de la primera carga."""
    valores = dict(DEFAULT_CONFIG)
    for fila in db.scalars(select(Configuracion)).all():
        valores[fila.clave] = fila.valor
    return valores


def obtener_reglas_negocio(db: Session) -> ReglasNegocio:
    """Valida la configuración y cae a los respaldos si está corrupta."""
    valores = obtener_configuracion(db)
    try:
        configuracion = ConfiguracionPublica.model_validate(valores)
    except ValidationError:
        logger.exception("Configuración inválida; se usan los valores de respaldo")
        configuracion = ConfiguracionPublica.model_validate(DEFAULT_CONFIG)

    return ReglasNegocio(
        configuracion=configuracion,
        anticipo_requerido_general=bool(
            valores.get("anticipo_requerido_general", False)
        ),
    )
