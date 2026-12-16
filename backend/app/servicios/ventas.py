"""Registro y anulación de ventas con bloqueo de la prenda."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.prenda import Prenda
from app.db.models.venta import Venta
from app.servicios.apartados import ESTADOS_ACTIVOS, ahora


class ErrorVenta(Exception):
    """Error de negocio al operar sobre una venta."""


class PrendaNoEncontradaVenta(ErrorVenta):
    """La prenda indicada no existe."""


class PrendaYaVendida(ErrorVenta):
    """La prenda ya tiene una venta activa."""


class ApartadoNoEncontradoVenta(ErrorVenta):
    """El apartado indicado no existe."""


class ApartadoIncompatible(ErrorVenta):
    """El apartado no corresponde a la prenda o ya fue cerrado."""


class VentaNoEncontrada(ErrorVenta):
    """La venta indicada no existe."""


class VentaYaAnulada(ErrorVenta):
    """La venta ya fue anulada y no se puede anular dos veces."""


def _bloquear_prenda(db: Session, prenda_id: uuid.UUID) -> Prenda:
    prenda = db.scalar(
        select(Prenda).where(Prenda.id == prenda_id).with_for_update()
    )
    if prenda is None:
        raise PrendaNoEncontradaVenta("La prenda no existe.")
    return prenda


def registrar_venta(
    db: Session,
    *,
    prenda_id: uuid.UUID,
    apartado_id: uuid.UUID | None = None,
) -> Venta:
    """Copia el precio actual, marca la prenda vendida y cierra el apartado."""
    prenda = _bloquear_prenda(db, prenda_id)
    if prenda.estado == "vendida":
        raise PrendaYaVendida("La prenda ya está vendida.")

    apartado: Apartado | None = None
    if apartado_id is not None:
        apartado = db.scalar(
            select(Apartado)
            .where(Apartado.id == apartado_id)
            .with_for_update()
        )
        if apartado is None:
            raise ApartadoNoEncontradoVenta("El apartado no existe.")
        if apartado.prenda_id != prenda.id:
            raise ApartadoIncompatible(
                "El apartado no corresponde a esta prenda."
            )
        if apartado.estado not in ESTADOS_ACTIVOS:
            raise ApartadoIncompatible("El apartado ya está cerrado.")
    elif prenda.estado == "apartada":
        # La venta desde la ficha de la prenda cierra el apartado vigente.
        apartado = db.scalar(
            select(Apartado)
            .where(
                Apartado.prenda_id == prenda.id,
                Apartado.estado.in_(ESTADOS_ACTIVOS),
            )
            .with_for_update()
        )

    venta = None
    if apartado is not None:
        venta = db.scalar(
            select(Venta)
            .where(
                Venta.apartado_id == apartado.id,
                Venta.anulada.is_(False),
                Venta.monto < Venta.monto_total,
            )
            .with_for_update()
        )
    if venta is None:
        venta = Venta(
            prenda_id=prenda.id,
            apartado_id=apartado.id if apartado is not None else None,
            monto=prenda.precio,
            monto_total=prenda.precio,
        )
        db.add(venta)
    else:
        venta.monto = prenda.precio
        venta.monto_total = prenda.precio
        venta.fecha_hora = ahora()

    prenda.estado = "vendida"
    if apartado is not None:
        apartado.estado = "recogida"
        apartado.cerrado_en = ahora()

    db.flush()
    return venta


def anular_venta(
    db: Session, venta_id: uuid.UUID, motivo: str
) -> Venta:
    """Anula una venta sin borrarla y devuelve la prenda al catálogo."""
    referencia = db.execute(
        select(Venta.prenda_id, Venta.apartado_id).where(Venta.id == venta_id)
    ).first()
    if referencia is None:
        raise VentaNoEncontrada("La venta no existe.")

    prenda = _bloquear_prenda(db, referencia.prenda_id)
    apartado = None
    if referencia.apartado_id is not None:
        apartado = db.scalar(
            select(Apartado)
            .where(Apartado.id == referencia.apartado_id)
            .with_for_update()
        )

    venta = db.scalar(
        select(Venta).where(Venta.id == venta_id).with_for_update()
    )
    if venta is None:
        raise VentaNoEncontrada("La venta no existe.")
    if venta.anulada:
        raise VentaYaAnulada("La venta ya está anulada.")

    es_anticipo = venta.monto < venta.monto_total
    venta.anulada = True
    venta.anulada_motivo = motivo.strip()

    if es_anticipo and apartado is not None:
        apartado.anticipo_recibido = False
    otra_venta_activa = db.scalar(
        select(Venta.id)
        .where(
            Venta.prenda_id == prenda.id,
            Venta.id != venta.id,
            Venta.anulada.is_(False),
        )
        .limit(1)
    )
    if prenda.estado == "vendida" and otra_venta_activa is None:
        prenda.estado = "disponible"

    db.flush()
    return venta


def cargar_venta(
    db: Session, venta_id: uuid.UUID
) -> tuple[Venta, Prenda, Apartado | None] | None:
    """Venta con su prenda y el apartado asociado, si todavía existe."""
    fila = db.execute(
        select(Venta, Prenda, Apartado)
        .join(Prenda, Prenda.id == Venta.prenda_id)
        .outerjoin(Apartado, Apartado.id == Venta.apartado_id)
        .where(Venta.id == venta_id)
    ).first()
    if fila is None:
        return None
    return fila[0], fila[1], fila[2]


def listar_ventas(
    db: Session,
    *,
    desde: datetime | None = None,
    hasta: datetime | None = None,
    incluir_anuladas: bool = True,
    limite: int = 200,
) -> list[tuple[Venta, Prenda, Apartado | None]]:
    """Ventas más recientes, con filtro opcional por rango y anuladas."""
    consulta = (
        select(Venta, Prenda, Apartado)
        .join(Prenda, Prenda.id == Venta.prenda_id)
        .outerjoin(Apartado, Apartado.id == Venta.apartado_id)
    )
    if desde is not None:
        consulta = consulta.where(Venta.fecha_hora >= desde)
    if hasta is not None:
        consulta = consulta.where(Venta.fecha_hora < hasta)
    if not incluir_anuladas:
        consulta = consulta.where(Venta.anulada.is_(False))

    filas = db.execute(
        consulta.order_by(Venta.fecha_hora.desc()).limit(limite)
    ).all()
    return [(venta, prenda, apartado) for venta, prenda, apartado in filas]
