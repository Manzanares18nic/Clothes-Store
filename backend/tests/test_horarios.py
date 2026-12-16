"""Pruebas del cálculo de vencimientos con el horario del negocio."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.db.defaults import DEFAULT_HORARIO
from app.servicios.horarios import (
    calcular_extension,
    calcular_vencimiento,
    cierre_del_dia,
    cierre_dia_siguiente,
    zona_horaria,
)

MANAGUA = ZoneInfo("America/Managua")


def local(anio: int, mes: int, dia: int, hora: int, minuto: int = 0) -> datetime:
    return datetime(anio, mes, dia, hora, minuto, tzinfo=MANAGUA)


def test_zona_horaria_del_negocio_es_managua() -> None:
    assert str(zona_horaria()) == "America/Managua"


def test_cierre_del_dia_usa_el_horario_configurado() -> None:
    lunes = cierre_del_dia(date(2026, 12, 14), DEFAULT_HORARIO)
    domingo = cierre_del_dia(date(2026, 12, 20), DEFAULT_HORARIO)

    assert lunes is not None and lunes.astimezone(MANAGUA).strftime("%H:%M") == "21:30"
    assert domingo is not None and domingo.astimezone(MANAGUA).strftime("%H:%M") == "21:00"


def test_apartado_de_cuatro_horas_usa_el_plazo_normal() -> None:
    inicio = local(2026, 12, 14, 10, 0)
    vence = calcular_vencimiento(inicio, 4, DEFAULT_HORARIO)

    assert vence.astimezone(MANAGUA) == local(2026, 12, 14, 14, 0)


def test_plazo_largo_se_corta_en_el_cierre_del_mismo_dia() -> None:
    inicio = local(2026, 12, 20, 19, 0)  # domingo
    vence = calcular_vencimiento(inicio, 30, DEFAULT_HORARIO)

    assert vence.astimezone(MANAGUA) == local(2026, 12, 20, 21, 0)


def test_apartado_de_cuatro_horas_se_corta_antes_del_cierre() -> None:
    inicio = local(2026, 12, 14, 19, 0)
    vence = calcular_vencimiento(inicio, 4, DEFAULT_HORARIO)

    assert vence.astimezone(MANAGUA) == local(2026, 12, 14, 21, 30)


def test_apartado_fuera_de_horario_empieza_en_la_proxima_apertura() -> None:
    inicio = local(2026, 12, 14, 23, 0)  # lunes, local cerrado
    vence = calcular_vencimiento(inicio, 4, DEFAULT_HORARIO)

    assert vence.astimezone(MANAGUA) == local(2026, 12, 15, 12, 0)
    assert cierre_dia_siguiente(inicio, DEFAULT_HORARIO).astimezone(MANAGUA) == local(
        2026, 12, 15, 21, 30
    )


def test_sin_horario_valido_solo_se_usa_el_plazo() -> None:
    inicio = local(2026, 12, 14, 10, 0)
    vence = calcular_vencimiento(inicio, 4, {})

    assert vence == inicio.astimezone(ZoneInfo("UTC")) + timedelta(hours=4)


def test_extension_suma_otro_plazo_y_respeta_el_cierre() -> None:
    inicio = local(2026, 12, 14, 10, 0)
    vence = calcular_vencimiento(inicio, 4, DEFAULT_HORARIO)

    extendido = calcular_extension(inicio, vence, 4, DEFAULT_HORARIO)

    assert extendido is not None
    assert extendido.astimezone(MANAGUA) == local(2026, 12, 14, 18, 0)


def test_extension_no_pasa_del_cierre_del_mismo_dia() -> None:
    inicio = local(2026, 12, 14, 10, 0)
    tope = local(2026, 12, 14, 21, 30)
    extendido = calcular_extension(inicio, tope, 4, DEFAULT_HORARIO)

    assert extendido is None


def test_extension_con_plazo_largo_se_corta_en_el_cierre() -> None:
    inicio = local(2026, 12, 14, 10, 0)
    vence = calcular_vencimiento(inicio, 40, DEFAULT_HORARIO)
    assert vence.astimezone(MANAGUA) == local(2026, 12, 14, 21, 30)

    assert calcular_extension(inicio, vence, 4, DEFAULT_HORARIO) is None
