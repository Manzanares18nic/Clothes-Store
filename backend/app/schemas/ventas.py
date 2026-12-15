"""Esquemas de ventas, anulaciones y métricas del dashboard."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class VentaCreate(BaseModel):
    """Datos mínimos para registrar una venta; el monto sale del precio actual."""

    prenda_id: UUID
    apartado_id: UUID | None = None


class AnularVenta(BaseModel):
    """Motivo obligatorio de una devolución o anulación."""

    motivo: str = Field(min_length=1, max_length=500)

    @field_validator("motivo")
    @classmethod
    def _motivo_limpio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("El motivo no puede estar vacío.")
        return limpio


class VentaAdmin(BaseModel):
    """Venta visible en el panel, incluidas las anuladas."""

    id: UUID
    prenda_id: UUID
    prenda_codigo: str
    prenda_nombre: str
    prenda_talla: str
    apartado_id: UUID | None
    cliente_nombre: str | None
    monto: int
    fecha_hora: datetime
    anulada: bool
    anulada_motivo: str | None


class TotalesPeriodo(BaseModel):
    """Dinero y cantidad de ventas de un periodo."""

    total: int
    ventas: int
    ticket_promedio: float


class PuntoSerie(BaseModel):
    """Punto de la gráfica de barras por día, semana o mes."""

    etiqueta: str
    desde: date
    hasta: date
    total: int
    ventas: int


class ComparativaPeriodo(BaseModel):
    """Comparación de un mes contra otro periodo equivalente."""

    etiqueta: str
    total_actual: int
    total_anterior: int
    ventas_actual: int
    ventas_anterior: int
    variacion_porcentaje: float | None


class TotalCategoria(BaseModel):
    """Ventas agrupadas por categoría de prenda."""

    categoria: str
    total: int
    ventas: int


class TotalSexo(BaseModel):
    """Ventas agrupadas por sexo o público objetivo."""

    sexo: str
    total: int
    ventas: int


class PrendaVendida(BaseModel):
    """Prenda con más ventas dentro del rango consultado."""

    prenda_id: UUID
    codigo: str
    nombre: str
    ventas: int
    total: int


class PrendaSinVenta(BaseModel):
    """Prenda del inventario sin ventas recientes."""

    prenda_id: UUID
    codigo: str
    nombre: str
    estado: str
    precio: int
    ultima_venta: datetime | None
    dias_sin_venta: int | None


class DashboardVentas(BaseModel):
    """Respuesta completa del dashboard calculada con SQL en el backend."""

    desde: date
    hasta: date
    vista: Literal["dia", "semana", "mes"]
    hoy: TotalesPeriodo
    semana: TotalesPeriodo
    mes: TotalesPeriodo
    rango: TotalesPeriodo
    comparativas: list[ComparativaPeriodo]
    serie: list[PuntoSerie]
    categorias: list[TotalCategoria]
    sexos: list[TotalSexo]
    top_prendas: list[PrendaVendida]
    sin_venta_60_dias: list[PrendaSinVenta]
    interes_whatsapp: int
    advertencia: str


class DiaCalendario(BaseModel):
    """Total vendido en un día del calendario."""

    fecha: date
    total: int
    ventas: int


class CalendarioMes(BaseModel):
    """Calendario mensual con el total de cada día."""

    anio: int
    mes: int
    total: int
    ventas: int
    dias: list[DiaCalendario]
