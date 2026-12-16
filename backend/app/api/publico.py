"""API pública: catálogo, fotos, FAQ, configuración y eventos anónimos."""

from __future__ import annotations

import hashlib
import logging
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.defaults import DEFAULT_CONFIG
from app.db.models.evento_publico import EventoPublico
from app.db.models.faq import Faq
from app.db.models.prenda import Prenda
from app.db.session import get_db
from app.limite import limiter
from app.schemas.publico import (
    ConfiguracionPublica,
    EventoPublicoCreate,
    FaqPublica,
    PrendaPublica,
)
from app.servicios.apartados import ejecutar_vencimientos
from app.servicios.busqueda import columna_normalizada, patron_busqueda
from app.servicios.configuracion import obtener_configuracion

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/publico",
    tags=["público"],
    dependencies=[Depends(ejecutar_vencimientos)],
)

Talla = Literal["S", "M", "L", "XL"]
Categoria = Literal[
    "niños",
    "navideña",
    "shorts",
    "camisas",
    "pantalones",
    "vestidos",
    "gorras",
    "zapatos",
]
Sexo = Literal["mujer", "hombre", "niño", "niña", "unisex"]
Disponibilidad = Literal["todas", "disponible", "apartada"]
Origen = Literal["wa", "qr", "directo"]


def _foto_publica(
    prenda_id: UUID, tiene_foto: bool, foto_url: str | None
) -> str | None:
    """Prefiere la foto almacenada en Neon sobre cualquier URL externa."""
    if tiene_foto:
        return f"/api/publico/prendas/{prenda_id}/foto"
    return foto_url


def _prenda_publica(prenda: Prenda) -> PrendaPublica:
    """Convierte una prenda sin exponer campos internos ni datos de clientes."""
    return PrendaPublica(
        id=prenda.id,
        codigo=prenda.codigo,
        nombre=prenda.nombre,
        talla=prenda.talla,
        precio=prenda.precio,
        categoria=prenda.categoria,
        sexo=prenda.sexo,
        estado=prenda.estado,  # el catálogo solo consulta disponible y apartada
        foto_url=_foto_publica(
            prenda.id, prenda.foto_data is not None, prenda.foto_url
        ),
    )


@router.get("/prendas", response_model=list[PrendaPublica])
def listar_prendas(
    talla: Talla | None = None,
    categoria: Categoria | None = None,
    sexo: Sexo | None = None,
    disponibilidad: Disponibilidad = "todas",
    q: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
) -> list[PrendaPublica]:
    """Catálogo público con filtros. Nunca incluye prendas vendidas."""
    # No se cargan los bytes de las fotos: solo se consulta si existen.
    consulta = select(
        Prenda.id,
        Prenda.codigo,
        Prenda.nombre,
        Prenda.talla,
        Prenda.precio,
        Prenda.categoria,
        Prenda.sexo,
        Prenda.estado,
        Prenda.foto_url,
        Prenda.foto_data.is_not(None).label("tiene_foto"),
    ).where(Prenda.estado.in_(("disponible", "apartada")))

    if talla is not None:
        consulta = consulta.where(Prenda.talla == talla)
    if categoria is not None:
        consulta = consulta.where(Prenda.categoria == categoria)
    if sexo is not None:
        consulta = consulta.where(Prenda.sexo == sexo)
    if disponibilidad != "todas":
        consulta = consulta.where(Prenda.estado == disponibilidad)
    if q and q.strip():
        consulta = consulta.where(
            columna_normalizada(Prenda.nombre).like(
                patron_busqueda(q), escape="\\"
            )
        )

    filas = db.execute(consulta.order_by(Prenda.codigo)).all()
    return [
        PrendaPublica(
            id=fila.id,
            codigo=fila.codigo,
            nombre=fila.nombre,
            talla=fila.talla,
            precio=fila.precio,
            categoria=fila.categoria,
            sexo=fila.sexo,
            estado=fila.estado,
            foto_url=_foto_publica(fila.id, fila.tiene_foto, fila.foto_url),
        )
        for fila in filas
    ]


@router.get("/prendas/{prenda_id}", response_model=PrendaPublica)
def obtener_prenda(
    prenda_id: UUID, db: Session = Depends(get_db)
) -> PrendaPublica:
    """Detalle público de una prenda visible en el catálogo."""
    prenda = db.get(Prenda, prenda_id)
    if prenda is None or prenda.estado == "vendida":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prenda no encontrada.",
        )
    return _prenda_publica(prenda)


@router.get("/prendas/{prenda_id}/foto")
def obtener_foto(prenda_id: UUID, request: Request, db: Session = Depends(get_db)):
    """Sirve la foto almacenada en la base con caché HTTP y ETag."""
    prenda = db.get(Prenda, prenda_id)
    if (
        prenda is None
        or prenda.estado == "vendida"
        or not prenda.foto_data
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Foto no encontrada.",
        )

    etag = f'"{hashlib.sha256(prenda.foto_data).hexdigest()}"'
    if request.headers.get("if-none-match") == etag:
        return Response(
            status_code=status.HTTP_304_NOT_MODIFIED,
            headers={"ETag": etag, "Cache-Control": "public, max-age=3600"},
        )

    return Response(
        content=prenda.foto_data,
        media_type=prenda.foto_mime or "application/octet-stream",
        headers={"ETag": etag, "Cache-Control": "public, max-age=3600"},
    )


@router.get("/faq", response_model=list[FaqPublica])
def listar_faq(db: Session = Depends(get_db)) -> list[FaqPublica]:
    """Preguntas activas y con respuesta, en el orden definido en el panel."""
    preguntas = db.scalars(
        select(Faq)
        .where(
            Faq.activa.is_(True),
            func.length(func.trim(Faq.respuesta)) > 0,
        )
        .order_by(Faq.orden, Faq.pregunta)
    ).all()
    return [FaqPublica.model_validate(pregunta) for pregunta in preguntas]


@router.get("/configuracion", response_model=ConfiguracionPublica)
def configuracion_publica(
    db: Session = Depends(get_db),
) -> ConfiguracionPublica:
    """Datos de negocio necesarios para el catálogo, sin información sensible."""
    valores = obtener_configuracion(db)
    try:
        return ConfiguracionPublica.model_validate(valores)
    except ValidationError:
        # Una configuración inválida nunca debe tumbar el catálogo público.
        logger.exception("Configuración pública inválida; se usan los respaldos")
        return ConfiguracionPublica.model_validate(DEFAULT_CONFIG)


@router.post("/eventos", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("30/minute")
def registrar_evento(
    request: Request,
    datos: EventoPublicoCreate,
    src: Origen | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    """Registra un evento anónimo. No guarda teléfonos, nombres ni direcciones IP."""
    if datos.tipo in ("ver_prenda", "pedir_whatsapp") and datos.prenda_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Este evento requiere una prenda.",
        )

    if datos.prenda_id is not None:
        prenda = db.get(Prenda, datos.prenda_id)
        if prenda is None or prenda.estado == "vendida":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Prenda no encontrada.",
            )

    db.add(
        EventoPublico(
            tipo=datos.tipo,
            prenda_id=datos.prenda_id,
            origen=src or datos.origen,
        )
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
