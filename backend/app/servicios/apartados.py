"""Reglas de apartados: creación, extensión, cierre y vencimiento transaccional."""

from __future__ import annotations

import uuid
from collections.abc import Generator
from datetime import datetime, timezone

from fastapi import Depends
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.cliente import Cliente
from app.db.models.prenda import Prenda
from app.db.models.venta import Venta
from app.db.session import get_db
from app.servicios.clientes import obtener_o_crear_cliente
from app.servicios.horarios import (
    Horario,
    calcular_extension,
    calcular_vencimiento,
    proximo_inicio_apartado,
)

ESTADOS_ACTIVOS = ("pendiente", "confirmada")
ESTADOS_CIERRE_MANUAL = ("cancelada", "no_llego")


class ErrorApartado(Exception):
    """Error de negocio al operar sobre un apartado."""


class PrendaNoEncontrada(ErrorApartado):
    """La prenda solicitada no existe."""


class PrendaNoDisponible(ErrorApartado):
    """La prenda ya está apartada o vendida."""


class ApartadoNoEncontrado(ErrorApartado):
    """El apartado solicitado no existe."""


class ApartadoNoActivo(ErrorApartado):
    """El apartado ya fue cerrado y no admite cambios."""


class LimiteExtension(ErrorApartado):
    """La extensión alcanzó el cierre máximo permitido."""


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
    try:
        yield
    except Exception:
        db.rollback()
        raise
    else:
        db.commit()


def crear_apartado(
    db: Session,
    *,
    prenda_id: uuid.UUID,
    telefono: str,
    nombre: str,
    origen: str,
    apartado_horas: int,
    horario: Horario,
    anticipo_requerido_general: bool,
    anticipo_recibido: bool = False,
) -> Apartado:
    """Bloquea la prenda y crea el apartado en una sola transacción."""
    # El bloqueo serializa dos intentos simultáneos sobre la misma prenda.
    prenda = db.scalar(
        select(Prenda).where(Prenda.id == prenda_id).with_for_update()
    )
    if prenda is None:
        raise PrendaNoEncontrada("La prenda no existe.")

    if prenda.estado != "disponible":
        raise PrendaNoDisponible(
            "La prenda ya está apartada o vendida."
        )

    apartado_vigente = db.scalar(
        select(Apartado).where(
            Apartado.prenda_id == prenda_id,
            Apartado.estado.in_(ESTADOS_ACTIVOS),
        )
    )
    if apartado_vigente is not None:
        raise PrendaNoDisponible("La prenda ya tiene un apartado vigente.")

    cliente = obtener_o_crear_cliente(db, telefono=telefono, nombre=nombre)
    inicio = proximo_inicio_apartado(ahora(), horario)
    vence_en = calcular_vencimiento(inicio, apartado_horas, horario)

    requiere_anticipo = (
        anticipo_requerido_general or cliente.requiere_anticipo
    )
    estado = (
        "confirmada"
        if anticipo_recibido or not requiere_anticipo
        else "pendiente"
    )

    apartado = Apartado(
        prenda_id=prenda.id,
        cliente_id=cliente.id,
        nombre_cliente=nombre,
        estado=estado,
        inicio=inicio,
        vence_en=vence_en,
        anticipo_recibido=anticipo_recibido,
        origen=origen,
    )
    prenda.estado = "apartada"
    db.add(apartado)
    db.flush()
    if anticipo_recibido:
        db.add(
            Venta(
                prenda_id=prenda.id,
                apartado_id=apartado.id,
                monto=(prenda.precio + 1) // 2,
                monto_total=prenda.precio,
                fecha_hora=ahora(),
            )
        )
        db.flush()
    return apartado


def _bloquear_apartado(db: Session, apartado_id: uuid.UUID) -> Apartado:
    apartado = db.scalar(
        select(Apartado).where(Apartado.id == apartado_id).with_for_update()
    )
    if apartado is None:
        raise ApartadoNoEncontrado("El apartado no existe.")
    if apartado.estado not in ESTADOS_ACTIVOS:
        raise ApartadoNoActivo("El apartado ya está cerrado.")
    return apartado


def extender_apartado(
    db: Session,
    apartado_id: uuid.UUID,
    *,
    apartado_horas: int,
    horario: Horario,
) -> Apartado:
    """Suma otro plazo sin pasar el cierre del día de inicio."""
    apartado = _bloquear_apartado(db, apartado_id)
    nuevo_vencimiento = calcular_extension(
        apartado.inicio,
        apartado.vence_en,
        apartado_horas,
        horario,
    )
    if nuevo_vencimiento is None:
        raise LimiteExtension(
            "El apartado ya alcanzó el cierre del día de inicio."
        )

    apartado.vence_en = nuevo_vencimiento
    apartado.extensiones += 1
    db.flush()
    return apartado


def marcar_anticipo_recibido(
    db: Session, apartado_id: uuid.UUID
) -> Apartado:
    """Marca el anticipo y confirma un apartado que estaba pendiente."""
    prenda_id = db.scalar(
        select(Apartado.prenda_id).where(Apartado.id == apartado_id)
    )
    if prenda_id is None:
        raise ApartadoNoEncontrado("El apartado no existe.")
    prenda = db.scalar(
        select(Prenda).where(Prenda.id == prenda_id).with_for_update()
    )
    if prenda is None:
        raise PrendaNoEncontrada("La prenda no existe.")
    apartado = _bloquear_apartado(db, apartado_id)
    existe_anticipo = db.scalar(
        select(Venta.id)
        .where(
            Venta.apartado_id == apartado.id,
            Venta.anulada.is_(False),
            Venta.monto < Venta.monto_total,
        )
        .limit(1)
    )
    if existe_anticipo is None:
        db.add(
            Venta(
                prenda_id=prenda.id,
                apartado_id=apartado.id,
                monto=(prenda.precio + 1) // 2,
                monto_total=prenda.precio,
                fecha_hora=ahora(),
            )
        )
    apartado.anticipo_recibido = True
    if apartado.estado == "pendiente":
        apartado.estado = "confirmada"
    db.flush()
    return apartado


def cerrar_apartado(
    db: Session, apartado_id: uuid.UUID, estado: str
) -> Apartado:
    """Cierra como cancelado o no llegado y devuelve la prenda al catálogo."""
    if estado not in ESTADOS_CIERRE_MANUAL:
        raise ErrorApartado("Estado de cierre no permitido.")

    prenda_id = db.scalar(
        select(Apartado.prenda_id).where(Apartado.id == apartado_id)
    )
    if prenda_id is None:
        raise ApartadoNoEncontrado("El apartado no existe.")
    prenda = db.scalar(
        select(Prenda).where(Prenda.id == prenda_id).with_for_update()
    )
    if prenda is None:
        raise PrendaNoEncontrada("La prenda no existe.")

    apartado = _bloquear_apartado(db, apartado_id)
    apartado.estado = estado
    apartado.cerrado_en = ahora()

    if prenda.estado == "apartada":
        prenda.estado = "disponible"

    db.flush()
    return apartado


def listar_apartados_activos(
    db: Session,
) -> list[tuple[Apartado, Prenda, Cliente]]:
    """Apartados pendientes o confirmados con su prenda y su cliente."""
    filas = db.execute(
        select(Apartado, Prenda, Cliente)
        .join(Prenda, Prenda.id == Apartado.prenda_id)
        .join(Cliente, Cliente.id == Apartado.cliente_id)
        .where(Apartado.estado.in_(ESTADOS_ACTIVOS))
        .order_by(Apartado.vence_en, Apartado.creado_en)
    ).all()
    return [(apartado, prenda, cliente) for apartado, prenda, cliente in filas]
