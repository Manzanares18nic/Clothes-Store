"""Rutas administrativas de ventas, anulaciones y dashboard."""

from __future__ import annotations

from datetime import date
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.prenda import Prenda
from app.db.models.venta import Venta
from app.db.session import get_db
from app.dependencias import requiere_admin
from app.schemas.ventas import (
    AnularVenta,
    CalendarioMes,
    DashboardVentas,
    VentaAdmin,
    VentaCreate,
)
from app.servicios.dashboard import calendario_mes, dashboard_ventas
from app.servicios.mantenimiento import ejecutar_mantenimiento
from app.servicios.periodos import fin_dia_exclusivo, inicio_dia
from app.servicios.ventas import (
    ApartadoIncompatible,
    ApartadoNoEncontradoVenta,
    ErrorVenta,
    PrendaNoEncontradaVenta,
    PrendaYaVendida,
    VentaNoEncontrada,
    VentaYaAnulada,
    anular_venta,
    cargar_venta,
    listar_ventas,
    registrar_venta,
)

router = APIRouter(
    prefix="/api/admin",
    tags=["ventas"],
    dependencies=[Depends(requiere_admin), Depends(ejecutar_mantenimiento)],
)


def _venta_admin(
    venta: Venta, prenda: Prenda, apartado: Apartado | None
) -> VentaAdmin:
    return VentaAdmin(
        id=venta.id,
        prenda_id=prenda.id,
        prenda_codigo=prenda.codigo,
        prenda_nombre=prenda.nombre,
        prenda_talla=prenda.talla,
        apartado_id=venta.apartado_id,
        cliente_nombre=apartado.nombre_cliente if apartado else None,
        monto=venta.monto,
        monto_total=venta.monto_total,
        anticipo_pendiente=venta.monto < venta.monto_total,
        fecha_hora=venta.fecha_hora,
        anulada=venta.anulada,
        anulada_motivo=venta.anulada_motivo,
    )


def _error_de_venta(error: ErrorVenta) -> HTTPException:
    if isinstance(
        error, (PrendaNoEncontradaVenta, ApartadoNoEncontradoVenta, VentaNoEncontrada)
    ):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(error)
        )
    if isinstance(
        error,
        (PrendaYaVendida, ApartadoIncompatible, VentaYaAnulada),
    ):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        )
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)
    )


@router.get("/ventas", response_model=list[VentaAdmin])
def listar(
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
    incluir_anuladas: bool = True,
    db: Session = Depends(get_db),
) -> list[VentaAdmin]:
    """Listado de ventas, con filtro opcional por fecha local."""
    if desde is not None and hasta is not None and desde > hasta:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="La fecha inicial no puede ser posterior a la final.",
        )

    filas = listar_ventas(
        db,
        desde=inicio_dia(desde) if desde else None,
        hasta=fin_dia_exclusivo(hasta) if hasta else None,
        incluir_anuladas=incluir_anuladas,
    )
    return [_venta_admin(*fila) for fila in filas]


@router.post(
    "/ventas",
    response_model=VentaAdmin,
    status_code=status.HTTP_201_CREATED,
)
def crear(datos: VentaCreate, db: Session = Depends(get_db)) -> VentaAdmin:
    """Registra la venta con el precio actual de la prenda."""
    try:
        venta = registrar_venta(
            db,
            prenda_id=datos.prenda_id,
            apartado_id=datos.apartado_id,
        )
    except ErrorVenta as error:
        raise _error_de_venta(error) from error

    cargada = cargar_venta(db, venta.id)
    if cargada is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La venta no existe.",
        )
    return _venta_admin(*cargada)


@router.post("/ventas/{venta_id}/anular", response_model=VentaAdmin)
def anular(
    venta_id: UUID,
    datos: AnularVenta,
    db: Session = Depends(get_db),
) -> VentaAdmin:
    """Anula una devolución sin borrar la venta y libera la prenda."""
    try:
        anular_venta(db, venta_id, datos.motivo)
    except ErrorVenta as error:
        raise _error_de_venta(error) from error

    cargada = cargar_venta(db, venta_id)
    if cargada is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La venta no existe.",
        )
    return _venta_admin(*cargada)


@router.get("/dashboard", response_model=DashboardVentas)
def dashboard(
    desde: date | None = Query(default=None),
    hasta: date | None = Query(default=None),
    vista: Literal["dia", "semana", "mes"] = "dia",
    db: Session = Depends(get_db),
) -> DashboardVentas:
    """Totales, series y métricas del periodo solicitado."""
    if desde is not None and hasta is not None:
        if desde > hasta:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="La fecha inicial no puede ser posterior a la final.",
            )
        if (hasta - desde).days > 366:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="El rango no puede superar 366 días.",
            )

    try:
        return dashboard_ventas(db, desde=desde, hasta=hasta, vista=vista)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.get("/dashboard/calendario", response_model=CalendarioMes)
def calendario(
    anio: int = Query(ge=2000, le=2100),
    mes: int = Query(ge=1, le=12),
    db: Session = Depends(get_db),
) -> CalendarioMes:
    """Totales diarios de un mes para el calendario."""
    return calendario_mes(db, anio, mes)
