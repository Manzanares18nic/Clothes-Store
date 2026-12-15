"""Configuración editable: lectura con valores de respaldo."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.defaults import DEFAULT_CONFIG
from app.db.models.configuracion import Configuracion, ConfiguracionHistorial
from app.db.models.faq import Faq
from app.schemas.configuracion import (
    ConfiguracionAdmin,
    FaqCreate,
    FaqUpdate,
)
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


def guardar_configuracion(
    db: Session, datos: ConfiguracionAdmin
) -> dict[str, Any]:
    """Guarda solo los valores que cambiaron y audita cada cambio."""
    nuevos = datos.model_dump()
    actuales = obtener_configuracion(db)

    for clave, valor_nuevo in nuevos.items():
        valor_anterior = actuales.get(clave)
        if valor_anterior == valor_nuevo:
            continue

        fila = db.scalar(
            select(Configuracion).where(Configuracion.clave == clave)
        )
        if fila is None:
            db.add(Configuracion(clave=clave, valor=valor_nuevo))
        else:
            fila.valor = valor_nuevo

        db.add(
            ConfiguracionHistorial(
                clave=clave,
                valor_anterior=valor_anterior,
                valor_nuevo=valor_nuevo,
            )
        )

    db.flush()
    return obtener_configuracion(db)


def listar_historial_configuracion(
    db: Session, *, clave: str | None = None, limite: int = 100
) -> list[ConfiguracionHistorial]:
    """Cambios de configuración, del más reciente al más antiguo."""
    consulta = select(ConfiguracionHistorial)
    if clave:
        consulta = consulta.where(ConfiguracionHistorial.clave == clave)
    return list(
        db.scalars(
            consulta.order_by(ConfiguracionHistorial.cambiado_en.desc()).limit(
                limite
            )
        ).all()
    )


def listar_faqs(db: Session) -> list[Faq]:
    """Todas las preguntas, incluidas las inactivas o sin respuesta."""
    return list(
        db.scalars(select(Faq).order_by(Faq.orden, Faq.pregunta)).all()
    )


def crear_faq(db: Session, datos: FaqCreate) -> Faq:
    """Crea una pregunta; si no se indica orden, la coloca al final."""
    orden = datos.orden
    if orden is None:
        maximo = db.scalar(select(func.max(Faq.orden)))
        orden = int(maximo or 0) + 1

    faq = Faq(
        pregunta=datos.pregunta,
        respuesta=datos.respuesta,
        orden=orden,
        activa=datos.activa,
    )
    db.add(faq)
    db.flush()
    return faq


def actualizar_faq(db: Session, faq: Faq, datos: FaqUpdate) -> Faq:
    """Aplica cambios parciales sobre una pregunta existente."""
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(faq, campo, valor)
    db.flush()
    return faq


def eliminar_faq(db: Session, faq: Faq) -> None:
    """Borra definitivamente una pregunta frecuente."""
    db.delete(faq)
    db.flush()
