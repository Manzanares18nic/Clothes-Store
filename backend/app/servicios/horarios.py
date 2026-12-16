"""Cálculo de vencimientos según el horario de atención configurado."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Mapping
from zoneinfo import ZoneInfo

from app.config import settings

DIAS_SEMANA = (
    "lunes",
    "martes",
    "miercoles",
    "jueves",
    "viernes",
    "sabado",
    "domingo",
)

Horario = Mapping[str, Mapping[str, str]]


def zona_horaria() -> ZoneInfo:
    """Zona del negocio. Las fechas se guardan en UTC, pero se calculan acá."""
    return ZoneInfo(settings.timezone)


def _hora(texto: str) -> time | None:
    """Convierte ``HH:MM`` en una hora, o devuelve ``None`` si no es válida."""
    try:
        return time.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def cierre_del_dia(dia: date, horario: Horario) -> datetime | None:
    """Cierre configurado para una fecha, en hora local del negocio.

    Devuelve ``None`` cuando ese día no tiene horario válido o está cerrado.
    """
    clave = DIAS_SEMANA[dia.weekday()]
    tramo = horario.get(clave)
    if not tramo:
        return None

    abre = _hora(tramo.get("abre", ""))
    cierra = _hora(tramo.get("cierra", ""))
    if abre is None or cierra is None or cierra <= abre:
        return None

    return datetime.combine(dia, cierra, tzinfo=zona_horaria())


def cierre_dia_siguiente(inicio: datetime, horario: Horario) -> datetime | None:
    """Cierre del día calendario siguiente, tal como lo pide la regla del apartado."""
    local = _a_local(inicio)
    return cierre_del_dia(local.date() + timedelta(days=1), horario)


def calcular_vencimiento(
    inicio: datetime, apartado_horas: int, horario: Horario
) -> datetime:
    """Aplica ``menor(inicio + horas, cierre del día siguiente)``.

    Si el día siguiente no tiene horario válido, se usa solo el plazo.
    """
    limite = _a_utc(inicio) + timedelta(hours=max(1, apartado_horas))
    cierre = cierre_dia_siguiente(inicio, horario)
    if cierre is None:
        return limite
    return min(limite, _a_utc(cierre))


def calcular_extension(
    inicio_original: datetime,
    vence_actual: datetime,
    apartado_horas: int,
    horario: Horario,
) -> datetime | None:
    """Extiende el apartado sin pasar el cierre del día siguiente al inicio.

    Devuelve ``None`` cuando ya no es posible extender porque se alcanzó el tope.
    """
    limite = _a_utc(vence_actual) + timedelta(hours=max(1, apartado_horas))
    cierre = cierre_dia_siguiente(inicio_original, horario)
    nuevo = min(limite, _a_utc(cierre)) if cierre else limite
    if nuevo <= _a_utc(vence_actual):
        return None
    return nuevo


def _a_local(momento: datetime) -> datetime:
    """Normaliza una fecha a la zona del negocio."""
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=timezone.utc)
    return momento.astimezone(zona_horaria())


def _a_utc(momento: datetime) -> datetime:
    """Convierte una fecha con zona a UTC para guardarla en PostgreSQL."""
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=zona_horaria())
    return momento.astimezone(timezone.utc)
