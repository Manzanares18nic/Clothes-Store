"""Rangos de fechas en la zona horaria del negocio."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from app.servicios.horarios import zona_horaria


def hoy_local() -> date:
    """Fecha actual en America/Managua."""
    return datetime.now(timezone.utc).astimezone(zona_horaria()).date()


def inicio_dia(fecha: date) -> datetime:
    """Medianoche local convertida a UTC para comparar con timestamptz."""
    return datetime.combine(fecha, time.min, tzinfo=zona_horaria()).astimezone(
        timezone.utc
    )


def fin_dia_exclusivo(fecha: date) -> datetime:
    """Medianoche del día siguiente, límite exclusivo del rango."""
    return inicio_dia(fecha + timedelta(days=1))


def rango_fechas(desde: date, hasta: date) -> tuple[datetime, datetime]:
    """Rango inclusivo de fechas locales como límites UTC."""
    return inicio_dia(desde), fin_dia_exclusivo(hasta)


def inicio_semana(fecha: date) -> date:
    """Lunes de la semana que contiene la fecha."""
    return fecha - timedelta(days=fecha.weekday())


def inicio_mes(anio: int, mes: int) -> date:
    """Primer día del mes."""
    return date(anio, mes, 1)


def fin_mes_exclusivo(anio: int, mes: int) -> date:
    """Primer día del mes siguiente."""
    if mes == 12:
        return date(anio + 1, 1, 1)
    return date(anio, mes + 1, 1)


def mes_anterior(anio: int, mes: int) -> tuple[int, int]:
    """Año y mes anteriores."""
    if mes == 1:
        return anio - 1, 12
    return anio, mes - 1


def fecha_local(momento: datetime) -> date:
    """Convierte un timestamptz guardado en UTC a fecha local."""
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(zona_horaria()).date()
