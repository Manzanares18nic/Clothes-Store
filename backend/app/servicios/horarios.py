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
    """Cierre del día calendario siguiente."""
    local = _a_local(inicio)
    return cierre_del_dia(local.date() + timedelta(days=1), horario)


def proximo_inicio_apartado(inicio: datetime, horario: Horario) -> datetime:
    """Usa la hora actual durante la atención o la próxima apertura."""
    local = _a_local(inicio)
    for desplazamiento in range(len(DIAS_SEMANA) + 1):
        dia = local.date() + timedelta(days=desplazamiento)
        clave = DIAS_SEMANA[dia.weekday()]
        tramo = horario.get(clave)
        if not tramo:
            continue
        abre = _hora(tramo.get("abre", ""))
        cierre = cierre_del_dia(dia, horario)
        if abre is None or cierre is None:
            continue
        apertura = datetime.combine(dia, abre, tzinfo=zona_horaria())
        if desplazamiento == 0:
            if local < apertura:
                return apertura
            if local < cierre:
                return local
        else:
            return apertura
    return local


def calcular_vencimiento(
    inicio: datetime, apartado_horas: int, horario: Horario
) -> datetime:
    """Aplica el plazo sin permitir que venza fuera del horario del negocio.

    Si se crea fuera del horario, el plazo empieza en la próxima apertura.
    """
    inicio_local = proximo_inicio_apartado(inicio, horario)
    limite = inicio_local + timedelta(hours=max(1, apartado_horas))
    cierre = cierre_del_dia(inicio_local.date(), horario)
    if cierre is None:
        return _a_utc(limite)
    return _a_utc(min(limite, cierre))


def calcular_extension(
    inicio_original: datetime,
    vence_actual: datetime,
    apartado_horas: int,
    horario: Horario,
) -> datetime | None:
    """Extiende el apartado sin pasar el cierre del mismo día.

    Devuelve ``None`` cuando ya no es posible extender porque se alcanzó el tope.
    """
    limite = _a_utc(vence_actual) + timedelta(hours=max(1, apartado_horas))
    inicio_local = _a_local(inicio_original)
    cierre = cierre_del_dia(inicio_local.date(), horario)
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
