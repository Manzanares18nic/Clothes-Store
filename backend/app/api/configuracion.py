"""Rutas administrativas de configuración editable y preguntas frecuentes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.db.models.faq import Faq
from app.db.session import get_db
from app.dependencias import requiere_admin
from app.schemas.configuracion import (
    ConfiguracionAdmin,
    FaqAdmin,
    FaqCreate,
    FaqUpdate,
    HistorialConfiguracion,
)
from app.servicios.configuracion import (
    actualizar_faq,
    crear_faq,
    eliminar_faq,
    guardar_configuracion,
    listar_faqs,
    listar_historial_configuracion,
    obtener_configuracion,
)
from app.servicios.mantenimiento import ejecutar_mantenimiento

router = APIRouter(
    prefix="/api/admin",
    tags=["configuración"],
    dependencies=[Depends(requiere_admin), Depends(ejecutar_mantenimiento)],
)


def _configuracion(db: Session) -> ConfiguracionAdmin:
    return ConfiguracionAdmin.model_validate(obtener_configuracion(db))


@router.get("/configuracion", response_model=ConfiguracionAdmin)
def consultar_configuracion(db: Session = Depends(get_db)) -> ConfiguracionAdmin:
    """Valores actuales, completados con los respaldos si faltan filas."""
    return _configuracion(db)


@router.put("/configuracion", response_model=ConfiguracionAdmin)
def actualizar_configuracion(
    datos: ConfiguracionAdmin, db: Session = Depends(get_db)
) -> ConfiguracionAdmin:
    """Valida y guarda todos los valores, auditando cada cambio."""
    guardar_configuracion(db, datos)
    return _configuracion(db)


@router.get(
    "/configuracion/historial",
    response_model=list[HistorialConfiguracion],
)
def historial_configuracion(
    clave: str | None = Query(default=None, max_length=64),
    limite: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[HistorialConfiguracion]:
    """Cambios de configuración, del más reciente al más antiguo."""
    return [
        HistorialConfiguracion.model_validate(fila)
        for fila in listar_historial_configuracion(
            db, clave=clave, limite=limite
        )
    ]


@router.get("/faq", response_model=list[FaqAdmin])
def listar_preguntas(db: Session = Depends(get_db)) -> list[FaqAdmin]:
    """Todas las preguntas, incluidas las inactivas o sin respuesta."""
    return [FaqAdmin.model_validate(faq) for faq in listar_faqs(db)]


@router.post(
    "/faq", response_model=FaqAdmin, status_code=status.HTTP_201_CREATED
)
def crear_pregunta(
    datos: FaqCreate, db: Session = Depends(get_db)
) -> FaqAdmin:
    """Agrega una pregunta frecuente al final del acordeón."""
    return FaqAdmin.model_validate(crear_faq(db, datos))


@router.patch("/faq/{faq_id}", response_model=FaqAdmin)
def editar_pregunta(
    faq_id: UUID,
    datos: FaqUpdate,
    db: Session = Depends(get_db),
) -> FaqAdmin:
    """Edita pregunta, respuesta, orden o visibilidad."""
    faq = db.get(Faq, faq_id)
    if faq is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La pregunta no existe.",
        )
    return FaqAdmin.model_validate(actualizar_faq(db, faq, datos))


@router.delete("/faq/{faq_id}", status_code=status.HTTP_204_NO_CONTENT)
def borrar_pregunta(faq_id: UUID, db: Session = Depends(get_db)) -> Response:
    """Borra una pregunta frecuente."""
    faq = db.get(Faq, faq_id)
    if faq is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La pregunta no existe.",
        )
    eliminar_faq(db, faq)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
