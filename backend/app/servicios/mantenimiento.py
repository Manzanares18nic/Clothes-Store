"""Mantenimiento que se ejecuta dentro de las peticiones, sin tareas programadas."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.servicios.apartados import vencer_apartados
from app.servicios.clientes import purgar_clientes_inactivos


def ejecutar_mantenimiento(
    db: Session = Depends(get_db),
) -> Generator[None, None, None]:
    """Vence apartados y purga teléfonos inactivos antes de cada ruta admin."""
    vencer_apartados(db)
    purgar_clientes_inactivos(db)
    try:
        yield
    except Exception:
        db.rollback()
        raise
    else:
        db.commit()
