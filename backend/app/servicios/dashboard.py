"""Métricas del dashboard calculadas con consultas agregadas en SQL."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.configuracion import Configuracion
from app.db.models.evento_publico import EventoPublico
from app.db.models.prenda import Prenda
from app.db.models.venta import Venta
from app.schemas.ventas import (
    CalendarioMes,
    ComparativaPeriodo,
    DashboardVentas,
    DiaCalendario,
    PuntoSerie,
    PrendaSinVenta,
    TotalesPeriodo,
    TotalCategoria,
    TotalSexo,
)
from app.servicios.horarios import zona_horaria
from app.servicios.periodos import (
    fin_dia_exclusivo,
    fin_mes_exclusivo,
    hoy_local,
    inicio_dia,
    inicio_mes,
    inicio_semana,
    mes_anterior,
    rango_fechas,
)

ADVERTENCIA = (
    "Estas cifras solo incluyen la ropa registrada en el sistema. "
    "No incluyen las ventas de la pulpería."
)
DIAS_INVENTARIO_PARADO = 60


def _zona() -> str:
    return zona_horaria().key


def _local(expresion):
    """Convierte un timestamptz a la hora local del negocio dentro de SQL."""
    return func.timezone(_zona(), expresion)


def _filtro_ventas(desde: datetime, hasta: datetime) -> list:
    return [
        Venta.anulada.is_(False),
        Venta.fecha_hora >= desde,
        Venta.fecha_hora < hasta,
    ]


def _fecha_inicio_uso(db: Session) -> date:
    valor = db.scalar(
        select(Configuracion.valor).where(
            Configuracion.clave == "fecha_inicio_uso"
        )
    )
    if isinstance(valor, str):
        return date.fromisoformat(valor)
    if isinstance(valor, date):
        return valor
    return hoy_local()


def _total_vacio() -> TotalesPeriodo:
    return TotalesPeriodo(total=0, ventas=0)


def _totales(db: Session, desde: datetime, hasta: datetime) -> TotalesPeriodo:
    total, ventas = db.execute(
        select(
            func.coalesce(func.sum(Venta.monto), 0),
            func.count(Venta.id),
        ).where(*_filtro_ventas(desde, hasta))
    ).one()
    total = int(total or 0)
    ventas = int(ventas or 0)
    return TotalesPeriodo(total=total, ventas=ventas)


def _totales_fechas(
    db: Session, desde: date, hasta: date, fecha_inicio: date
) -> TotalesPeriodo:
    desde = max(desde, fecha_inicio)
    if hasta < fecha_inicio or desde > hasta:
        return _total_vacio()
    inicio, fin = rango_fechas(desde, hasta)
    return _totales(db, inicio, fin)


def _variacion(actual: int, anterior: int) -> float | None:
    if anterior == 0:
        return None
    return round((actual - anterior) / anterior * 100, 1)


def _comparativa(
    db: Session,
    etiqueta: str,
    desde_actual: date,
    hasta_actual: date,
    desde_anterior: date,
    hasta_anterior: date,
    fecha_inicio: date,
) -> ComparativaPeriodo:
    actual = _totales_fechas(
        db, desde_actual, hasta_actual, fecha_inicio
    )
    anterior = _totales_fechas(
        db, desde_anterior, hasta_anterior, fecha_inicio
    )
    return ComparativaPeriodo(
        etiqueta=etiqueta,
        total_actual=actual.total,
        total_anterior=anterior.total,
        ventas_actual=actual.ventas,
        ventas_anterior=anterior.ventas,
        variacion_porcentaje=_variacion(actual.total, anterior.total),
    )


def _dias_entre(desde: date, hasta: date) -> Iterable[date]:
    cursor = desde
    while cursor <= hasta:
        yield cursor
        cursor += timedelta(days=1)


def _puntos_dia(
    db: Session, desde: date, hasta: date
) -> list[PuntoSerie]:
    etiqueta = cast(func.date(_local(Venta.fecha_hora)), Date).label("dia")
    filas = db.execute(
        select(
            etiqueta,
            func.coalesce(func.sum(Venta.monto), 0),
            func.count(Venta.id),
        )
        .where(*_filtro_ventas(inicio_dia(desde), fin_dia_exclusivo(hasta)))
        .group_by(etiqueta)
        .order_by(etiqueta)
    ).all()
    por_dia = {
        (fila[0] if isinstance(fila[0], date) else fila[0].date()): (
            int(fila[1] or 0),
            int(fila[2] or 0),
        )
        for fila in filas
    }
    return [
        PuntoSerie(
            etiqueta=dia.isoformat(),
            desde=dia,
            hasta=dia,
            total=por_dia.get(dia, (0, 0))[0],
            ventas=por_dia.get(dia, (0, 0))[1],
        )
        for dia in _dias_entre(desde, hasta)
    ]


def _puntos_semana(
    db: Session, desde: date, hasta: date
) -> list[PuntoSerie]:
    etiqueta = cast(
        func.date_trunc("week", _local(Venta.fecha_hora)), Date
    ).label("semana")
    filas = db.execute(
        select(
            etiqueta,
            func.coalesce(func.sum(Venta.monto), 0),
            func.count(Venta.id),
        )
        .where(*_filtro_ventas(inicio_dia(desde), fin_dia_exclusivo(hasta)))
        .group_by(etiqueta)
        .order_by(etiqueta)
    ).all()
    por_semana = {
        (fila[0] if isinstance(fila[0], date) else fila[0].date()): (
            int(fila[1] or 0),
            int(fila[2] or 0),
        )
        for fila in filas
    }

    puntos: list[PuntoSerie] = []
    cursor = inicio_semana(desde)
    while cursor <= hasta:
        fin_semana = cursor + timedelta(days=6)
        inicio_tramo = max(cursor, desde)
        fin_tramo = min(fin_semana, hasta)
        total, ventas = por_semana.get(cursor, (0, 0))
        puntos.append(
            PuntoSerie(
                etiqueta=cursor.isoformat(),
                desde=inicio_tramo,
                hasta=fin_tramo,
                total=total,
                ventas=ventas,
            )
        )
        cursor += timedelta(days=7)
    return puntos


def _puntos_mes(
    db: Session, desde: date, hasta: date
) -> list[PuntoSerie]:
    etiqueta = cast(
        func.date_trunc("month", _local(Venta.fecha_hora)), Date
    ).label("mes")
    filas = db.execute(
        select(
            etiqueta,
            func.coalesce(func.sum(Venta.monto), 0),
            func.count(Venta.id),
        )
        .where(*_filtro_ventas(inicio_dia(desde), fin_dia_exclusivo(hasta)))
        .group_by(etiqueta)
        .order_by(etiqueta)
    ).all()
    por_mes = {
        (fila[0] if isinstance(fila[0], date) else fila[0].date()): (
            int(fila[1] or 0),
            int(fila[2] or 0),
        )
        for fila in filas
    }

    puntos: list[PuntoSerie] = []
    cursor = inicio_mes(desde.year, desde.month)
    while cursor <= hasta:
        siguiente = fin_mes_exclusivo(cursor.year, cursor.month)
        inicio_tramo = max(cursor, desde)
        fin_tramo = min(siguiente - timedelta(days=1), hasta)
        total, ventas = por_mes.get(cursor, (0, 0))
        puntos.append(
            PuntoSerie(
                etiqueta=f"{cursor.year:04d}-{cursor.month:02d}",
                desde=inicio_tramo,
                hasta=fin_tramo,
                total=total,
                ventas=ventas,
            )
        )
        cursor = siguiente
    return puntos


def _categorias(
    db: Session, desde: datetime, hasta: datetime
) -> list[TotalCategoria]:
    filas = db.execute(
        select(
            Prenda.categoria,
            func.coalesce(func.sum(Venta.monto), 0),
            func.count(Venta.id),
        )
        .join(Prenda, Prenda.id == Venta.prenda_id)
        .where(*_filtro_ventas(desde, hasta))
        .group_by(Prenda.categoria)
        .order_by(func.count(Venta.id).desc(), func.sum(Venta.monto).desc())
    ).all()
    return [
        TotalCategoria(
            categoria=fila[0], total=int(fila[1] or 0), ventas=int(fila[2] or 0)
        )
        for fila in filas
    ]


def _sexos(db: Session, desde: datetime, hasta: datetime) -> list[TotalSexo]:
    filas = db.execute(
        select(
            Prenda.sexo,
            func.coalesce(func.sum(Venta.monto), 0),
            func.count(Venta.id),
        )
        .join(Prenda, Prenda.id == Venta.prenda_id)
        .where(*_filtro_ventas(desde, hasta))
        .group_by(Prenda.sexo)
        .order_by(func.count(Venta.id).desc(), func.sum(Venta.monto).desc())
    ).all()
    return [
        TotalSexo(
            sexo=fila[0], total=int(fila[1] or 0), ventas=int(fila[2] or 0)
        )
        for fila in filas
    ]





def _prendas_sin_venta(db: Session) -> list[PrendaSinVenta]:
    ahora = datetime.now(timezone.utc)
    fecha_inicio = _fecha_inicio_uso(db)
    inicio = datetime.combine(
        fecha_inicio, datetime.min.time(), tzinfo=zona_horaria()
    ).astimezone(timezone.utc)
    limite = ahora - timedelta(days=DIAS_INVENTARIO_PARADO)
    if ahora - inicio < timedelta(days=DIAS_INVENTARIO_PARADO):
        return []
    ultima_venta = (
        select(
            Venta.prenda_id.label("prenda_id"),
            func.max(Venta.fecha_hora).label("ultima_venta"),
        )
        .where(Venta.anulada.is_(False))
        .group_by(Venta.prenda_id)
        .subquery()
    )
    filas = db.execute(
        select(
            Prenda.id,
            Prenda.codigo,
            Prenda.nombre,
            Prenda.estado,
            Prenda.precio,
            ultima_venta.c.ultima_venta,
        )
        .outerjoin(ultima_venta, ultima_venta.c.prenda_id == Prenda.id)
        .where(
            Prenda.estado.in_(("disponible", "apartada")),
            Prenda.creada_en < limite,
            (ultima_venta.c.ultima_venta.is_(None))
            | (ultima_venta.c.ultima_venta < limite),
        )
        .order_by(ultima_venta.c.ultima_venta.asc().nullsfirst(), Prenda.codigo)
        .limit(50)
    ).all()

    resultado: list[PrendaSinVenta] = []
    for fila in filas:
        ultima = fila[5]
        dias = None
        if ultima is not None:
            if ultima.tzinfo is None:
                ultima = ultima.replace(tzinfo=timezone.utc)
            dias = (ahora - ultima).days
        resultado.append(
            PrendaSinVenta(
                prenda_id=fila[0],
                codigo=fila[1],
                nombre=fila[2],
                estado=fila[3],
                precio=fila[4],
                ultima_venta=ultima,
                dias_sin_venta=dias,
            )
        )
    return resultado


def _interes_whatsapp(
    db: Session, desde: datetime, hasta: datetime
) -> int:
    return int(
        db.scalar(
            select(func.count(EventoPublico.id)).where(
                EventoPublico.tipo == "pedir_whatsapp",
                EventoPublico.fecha_hora >= desde,
                EventoPublico.fecha_hora < hasta,
            )
        )
        or 0
    )


def dashboard_ventas(
    db: Session,
    *,
    desde: date | None = None,
    hasta: date | None = None,
    vista: str = "dia",
) -> DashboardVentas:
    """Calcula totales, comparativas, series y métricas del rango solicitado."""
    hoy = hoy_local()
    fecha_inicio = _fecha_inicio_uso(db)
    if hasta is None:
        hasta = hoy
    if desde is None:
        desde = inicio_mes(hasta.year, hasta.month)
    if desde > hasta:
        raise ValueError("La fecha inicial no puede ser posterior a la final.")
    desde = max(desde, fecha_inicio)
    if desde > hasta:
        desde = hasta

    if hasta < fecha_inicio:
        inicio_rango = fin_rango = datetime.now(timezone.utc)
        serie: list[PuntoSerie] = []
    else:
        desde = max(desde, fecha_inicio)
        inicio_rango, fin_rango = rango_fechas(desde, hasta)
        if vista == "semana":
            serie = _puntos_semana(db, desde, hasta)
        elif vista == "mes":
            serie = _puntos_mes(db, desde, hasta)
        else:
            serie = _puntos_dia(db, desde, hasta)

    inicio_semana_actual = inicio_semana(hoy)
    inicio_mes_actual = inicio_mes(hoy.year, hoy.month)
    fin_mes_actual = fin_mes_exclusivo(hoy.year, hoy.month) - timedelta(days=1)

    anio_anterior, mes_anterior_num = mes_anterior(hoy.year, hoy.month)
    inicio_mes_anterior = inicio_mes(anio_anterior, mes_anterior_num)
    fin_mes_anterior = (
        fin_mes_exclusivo(anio_anterior, mes_anterior_num) - timedelta(days=1)
    )
    comparativas = [
        _comparativa(
            db,
            "Este mes contra el mes anterior",
            inicio_mes_actual,
            fin_mes_actual,
            inicio_mes_anterior,
            fin_mes_anterior,
            fecha_inicio,
        ),
    ]

    return DashboardVentas(
        desde=desde,
        hasta=hasta,
        vista=vista if vista in ("dia", "semana", "mes") else "dia",
        hoy=_totales_fechas(db, hoy, hoy, fecha_inicio),
        semana=_totales_fechas(db, inicio_semana_actual, hoy, fecha_inicio),
        mes=_totales_fechas(db, inicio_mes_actual, hoy, fecha_inicio),
        comparativas=comparativas,
        serie=serie,
        categorias=_categorias(db, inicio_rango, fin_rango),
        sexos=_sexos(db, inicio_rango, fin_rango),
        sin_venta_60_dias=_prendas_sin_venta(db),
        interes_whatsapp=_interes_whatsapp(db, inicio_rango, fin_rango),
        advertencia=ADVERTENCIA,
    )


def calendario_mes(db: Session, anio: int, mes: int) -> CalendarioMes:
    """Total por cada día del mes, incluyendo los días sin ventas."""
    inicio = inicio_mes(anio, mes)
    fin = fin_mes_exclusivo(anio, mes)
    ultimo_dia = fin - timedelta(days=1)
    fecha_inicio = _fecha_inicio_uso(db)
    inicio_consulta = max(inicio, fecha_inicio)
    etiqueta = cast(func.date(_local(Venta.fecha_hora)), Date).label("dia")
    filas = db.execute(
        select(
            etiqueta,
            func.coalesce(func.sum(Venta.monto), 0),
            func.count(Venta.id),
        )
        .where(
            *_filtro_ventas(
                inicio_dia(inicio_consulta),
                fin_dia_exclusivo(ultimo_dia),
            )
        )
        .group_by(etiqueta)
        .order_by(etiqueta)
    ).all()
    por_dia = {
        (fila[0] if isinstance(fila[0], date) else fila[0].date()): (
            int(fila[1] or 0),
            int(fila[2] or 0),
        )
        for fila in filas
    }

    dias = [
        DiaCalendario(
            fecha=dia,
            total=por_dia.get(dia, (0, 0))[0],
            ventas=por_dia.get(dia, (0, 0))[1],
        )
        for dia in _dias_entre(inicio, ultimo_dia)
    ]
    return CalendarioMes(
        anio=anio,
        mes=mes,
        total=sum(dia.total for dia in dias),
        ventas=sum(dia.ventas for dia in dias),
        dias=dias,
    )
