"""Reglas de apartados: vencimiento dentro de la API, sin tareas programadas."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import datetime, timezone

from fastapi import Depends
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.prenda import Prenda
from app.db.session import get_db

ESTADOS_ACTIVOS = ("pendiente", "confirmada")


def ahora() -> datetime:
    """Fecha y hora actual en UTC con zona horaria."""
    return datetime.now(timezone.utc)


def vencer_apartados(db: Session) -> list[uuid.UUID]:
    """Marca vencidos los apartados activos y libera sus prendas.

    Se ejecuta en la misma transacción que la lectura o escritura que la invoca.
    Devuelve los identificadores de las prendas liberadas.
    """
    momento = ahora()
    prendas_liberadas = list(
        db.scalars(
            update(Apartado)
            .where(
                Apartado.estado.in_(ESTADOS_ACTIVOS),
                Apartado.vence_en <= momento,
            )
            .values(estado="vencida", cerrado_en=momento)
            .returning(Apartado.prenda_id)
        ).all()
    )

    if prendas_liberadas:
        db.execute(
            update(Prenda)
            .where(
                Prenda.id.in_(prendas_liberadas),
                Prenda.estado == "apartada",
            )
            .values(estado="disponible")
        )

    return prendas_liberadas


def ejecutar_vencimientos(
    db: Session = Depends(get_db),
) -> Generator[None, None, None]:
    """Dependencia que vence apartados antes de atender la petición."""
    vencer_apartados(db)
    yield
    db.commit()
