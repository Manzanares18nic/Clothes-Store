"""Clientes: normalización de teléfono, historial, marcas y retención."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.cliente import Cliente
from app.db.models.prenda import Prenda

MESES_RETENCION = 12
_SIN_CAMBIAR = object()


class TelefonoInvalido(ValueError):
    """El teléfono no tiene el formato de 8 dígitos que usa el negocio."""


@dataclass(frozen=True)
class HistorialCliente:
    """Resumen y apartados recientes de un cliente."""

    cliente: Cliente
    total_apartados: int
    recogidos: int
    vencidos: int
    no_llegaron: int
    alerta: str | None
    apartados: list[tuple[Apartado, Prenda]]


def normalizar_telefono(telefono: str) -> str:
    """Deja solo los 8 dígitos locales; acepta el prefijo de Nicaragua."""
    digitos = re.sub(r"\D", "", telefono or "")
    if len(digitos) == 11 and digitos.startswith("505"):
        digitos = digitos[3:]
    if len(digitos) != 8:
        raise TelefonoInvalido(
            "El teléfono debe tener 8 dígitos, por ejemplo 86352230."
        )
    return digitos


def obtener_o_crear_cliente(db: Session, telefono: str, nombre: str) -> Cliente:
    """Busca por teléfono y actualiza el último nombre, o crea el cliente."""
    cliente = db.scalar(
        select(Cliente).where(Cliente.telefono == telefono).with_for_update()
    )
    if cliente is not None:
        cliente.nombre_ultimo = nombre
        return cliente

    cliente = Cliente(telefono=telefono, nombre_ultimo=nombre)
    db.add(cliente)
    db.flush()
    return cliente


def obtener_cliente_por_telefono(
    db: Session, telefono: str
) -> Cliente | None:
    """Búsqueda exacta por teléfono normalizado."""
    return db.scalar(select(Cliente).where(Cliente.telefono == telefono))


def historial_cliente(db: Session, cliente: Cliente) -> HistorialCliente:
    """Cuenta estados y devuelve los apartados más recientes del cliente."""
    filas = db.execute(
        select(Apartado.estado, func.count(Apartado.id))
        .where(Apartado.cliente_id == cliente.id)
        .group_by(Apartado.estado)
    ).all()
    conteo = {estado: cantidad for estado, cantidad in filas}

    recogidos = conteo.get("recogida", 0)
    vencidos = conteo.get("vencida", 0)
    no_llegaron = conteo.get("no_llego", 0)
    incumplidos = vencidos + no_llegaron
    alerta = (
        f"Esta persona tuvo {incumplidos} apartados vencidos. Considerar anticipo."
        if incumplidos >= 2
        else None
    )

    apartados = db.execute(
        select(Apartado, Prenda)
        .join(Prenda, Prenda.id == Apartado.prenda_id)
        .where(Apartado.cliente_id == cliente.id)
        .order_by(Apartado.creado_en.desc())
        .limit(50)
    ).all()

    return HistorialCliente(
        cliente=cliente,
        total_apartados=sum(conteo.values()),
        recogidos=recogidos,
        vencidos=vencidos,
        no_llegaron=no_llegaron,
        alerta=alerta,
        apartados=list(apartados),
    )


def actualizar_cliente(
    db: Session,
    cliente: Cliente,
    *,
    requiere_anticipo: bool | None = None,
    notas: str | None | object = _SIN_CAMBIAR,
) -> Cliente:
    """Marca o desmarca el anticipo y edita las notas internas."""
    if requiere_anticipo is not None:
        cliente.requiere_anticipo = requiere_anticipo
    if notas is not _SIN_CAMBIAR:
        cliente.notas = (str(notas).strip() or None) if notas is not None else None
    return cliente


def borrar_cliente(db: Session, cliente_id: uuid.UUID) -> bool:
    """Borra el historial de un teléfono. Las ventas quedan con apartado nulo."""
    cliente = db.get(Cliente, cliente_id)
    if cliente is None:
        return False
    db.delete(cliente)
    db.flush()
    return True


def purgar_clientes_inactivos(
    db: Session, meses: int = MESES_RETENCION
) -> int:
    """Elimina teléfonos cuyo último apartado supera la retención de 12 meses.

    La clave foránea borra en cascada los apartados y deja ``apartado_id`` en
    nulo dentro de ``ventas``, por lo que las ventas se conservan.
    """
    limite = datetime.now(timezone.utc) - timedelta(
        days=365 * meses // 12
    )
    ultimos = (
        select(
            Apartado.cliente_id,
            func.max(Apartado.creado_en).label("ultimo_apartado"),
        )
        .group_by(Apartado.cliente_id)
        .subquery()
    )
    ids = list(
        db.scalars(
            select(ultimos.c.cliente_id).where(
                ultimos.c.ultimo_apartado < limite
            )
        ).all()
    )
    if not ids:
        return 0

    resultado = db.execute(delete(Cliente).where(Cliente.id.in_(ids)))
    return resultado.rowcount or 0
