"""Pruebas de ventas, anulaciones, dashboard y calendario."""

from __future__ import annotations

import os
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.cliente import Cliente
from app.db.models.configuracion import Configuracion
from app.db.models.evento_publico import EventoPublico
from app.db.models.prenda import Prenda
from app.db.models.venta import Venta
from app.servicios.periodos import hoy_local

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Definí TEST_DATABASE_URL para correr pruebas de integración.",
)

CREDENCIALES = {"correo": "admin@example.com", "password": "clave-segura-123"}


def iniciar_sesion(client: TestClient) -> None:
    assert client.post("/api/auth/login", json=CREDENCIALES).status_code == 200


def crear_prenda(db: Session, **cambios) -> Prenda:
    datos = {
        "codigo": f"CVH-{uuid4().hex[:8].upper()}",
        "nombre": "Camisa de prueba",
        "talla": "M",
        "precio": 450,
        "categoria": "camisas",
        "sexo": "hombre",
        "estado": "disponible",
    }
    datos.update(cambios)
    prenda = Prenda(**datos)
    db.add(prenda)
    db.commit()
    return prenda


def crear_apartado(
    db: Session, prenda: Prenda, *, estado: str = "confirmada"
) -> Apartado:
    cliente = Cliente(
        telefono=f"8{uuid4().int % 10_000_000:07d}",
        nombre_ultimo="Cliente de prueba",
    )
    db.add(cliente)
    db.flush()
    inicio = datetime.now(timezone.utc) - timedelta(hours=1)
    apartado = Apartado(
        prenda_id=prenda.id,
        cliente_id=cliente.id,
        nombre_cliente=cliente.nombre_ultimo,
        estado=estado,
        inicio=inicio,
        vence_en=inicio + timedelta(hours=4),
        origen="wa",
    )
    prenda.estado = "apartada"
    db.add(apartado)
    db.commit()
    return apartado


def crear_venta(
    db: Session,
    prenda: Prenda,
    *,
    monto: int | None = None,
    fecha_hora: datetime | None = None,
    anulada: bool = False,
) -> Venta:
    venta = Venta(
        prenda_id=prenda.id,
        monto=monto if monto is not None else prenda.precio,
        monto_total=monto if monto is not None else prenda.precio,
        fecha_hora=fecha_hora or datetime.now(timezone.utc),
        anulada=anulada,
    )
    prenda.estado = "disponible" if anulada else "vendida"
    db.add(venta)
    db.commit()
    return venta


def test_rutas_de_ventas_y_configuracion_exigen_sesion(
    client: TestClient,
) -> None:
    assert client.get("/api/admin/ventas").status_code == 401
    assert client.post("/api/admin/ventas", json={"prenda_id": str(uuid4())}).status_code == 401
    assert (
        client.post(
            f"/api/admin/ventas/{uuid4()}/anular", json={"motivo": "x"}
        ).status_code
        == 401
    )
    assert client.get("/api/admin/dashboard").status_code == 401
    assert (
        client.get(
            "/api/admin/dashboard/calendario", params={"anio": 2026, "mes": 1}
        ).status_code
        == 401
    )
    assert client.get("/api/admin/configuracion").status_code == 401
    assert client.put("/api/admin/configuracion", json={}).status_code == 401
    assert client.get("/api/admin/faq").status_code == 401


def test_venta_directa_copia_el_precio_y_marca_la_prenda(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db, precio=875)
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/ventas", json={"prenda_id": str(prenda.id)}
    )

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["monto"] == 875
    assert datos["anulada"] is False
    assert datos["apartado_id"] is None
    assert datos["prenda_codigo"] == prenda.codigo
    db.expire_all()
    assert db.get(Prenda, prenda.id).estado == "vendida"

    repetida = client.post(
        "/api/admin/ventas", json={"prenda_id": str(prenda.id)}
    )
    assert repetida.status_code == 409


def test_venta_de_apartado_lo_cierra_como_recogido(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db, precio=300)
    apartado = crear_apartado(db, prenda)
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/ventas",
        json={"prenda_id": str(prenda.id), "apartado_id": str(apartado.id)},
    )

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["apartado_id"] == str(apartado.id)
    assert datos["cliente_nombre"] == "Cliente de prueba"
    db.expire_all()
    assert db.get(Apartado, apartado.id).estado == "recogida"
    assert db.get(Prenda, prenda.id).estado == "vendida"


def test_venta_sin_apartado_explicito_cierra_el_vigente(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    apartado = crear_apartado(db, prenda)
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/ventas", json={"prenda_id": str(prenda.id)}
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["apartado_id"] == str(apartado.id)
    db.expire_all()
    assert db.get(Apartado, apartado.id).estado == "recogida"


def test_anular_venta_la_conserva_y_libera_la_prenda(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    venta = crear_venta(db, prenda)
    iniciar_sesion(client)

    respuesta = client.post(
        f"/api/admin/ventas/{venta.id}/anular",
        json={"motivo": "  Devolución por talla  "},
    )

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["anulada"] is True
    assert datos["anulada_motivo"] == "Devolución por talla"
    db.expire_all()
    assert db.get(Prenda, prenda.id).estado == "disponible"
    assert db.get(Venta, venta.id) is not None

    repetida = client.post(
        f"/api/admin/ventas/{venta.id}/anular", json={"motivo": "Otra vez"}
    )
    assert repetida.status_code == 409


def test_dashboard_calcula_totales_metricas_y_series(
    client: TestClient, db: Session, administradora
) -> None:
    config_inicio = db.scalar(
        select(Configuracion).where(Configuracion.clave == "fecha_inicio_uso")
    )
    assert config_inicio is not None
    config_inicio.valor = "2025-01-01"

    camisa = crear_prenda(
        db, codigo="CVH-2001", nombre="Camisa vendida", precio=500,
        categoria="camisas", sexo="hombre",
    )
    vestido = crear_prenda(
        db, codigo="CVH-2002", nombre="Vestido vendido", precio=800,
        categoria="vestidos", sexo="mujer",
    )
    disponible = crear_prenda(
        db, codigo="CVH-2003", nombre="Prenda sin venta", precio=200
    )
    disponible.creada_en = datetime(2024, 12, 31, tzinfo=timezone.utc)
    anulada = crear_prenda(
        db, codigo="CVH-2004", nombre="Venta anulada", precio=900
    )

    crear_venta(
        db, camisa, monto=500,
        fecha_hora=datetime(2026, 1, 5, 18, tzinfo=timezone.utc),
    )
    crear_venta(
        db, vestido, monto=800,
        fecha_hora=datetime(2026, 1, 6, 20, tzinfo=timezone.utc),
    )
    crear_venta(
        db, anulada, monto=900, anulada=True,
        fecha_hora=datetime(2026, 1, 6, 21, tzinfo=timezone.utc),
    )
    db.add_all(
        [
            EventoPublico(
                tipo="pedir_whatsapp",
                origen="wa",
                fecha_hora=datetime(2026, 1, 5, 16, tzinfo=timezone.utc),
            ),
            EventoPublico(
                tipo="faq_abierta",
                origen="directo",
                fecha_hora=datetime(2026, 1, 5, 17, tzinfo=timezone.utc),
            ),
        ]
    )
    db.commit()
    iniciar_sesion(client)

    respuesta = client.get(
        "/api/admin/dashboard",
        params={"desde": "2026-01-01", "hasta": "2026-01-31", "vista": "dia"},
    )

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["interes_whatsapp"] == 1
    assert len(datos["serie"]) == 31
    assert next(p for p in datos["serie"] if p["etiqueta"] == "2026-01-05")["total"] == 500
    assert len(datos["comparativas"]) == 1
    assert {c["categoria"] for c in datos["categorias"]} == {
        "camisas",
        "vestidos",
    }
    assert {s["sexo"] for s in datos["sexos"]} == {"hombre", "mujer"}
    assert any(
        p["codigo"] == disponible.codigo for p in datos["sin_venta_60_dias"]
    )
    assert "No incluyen las ventas de la pulpería" in datos["advertencia"]

    semanal = client.get(
        "/api/admin/dashboard",
        params={"desde": "2026-01-01", "hasta": "2026-01-31", "vista": "semana"},
    )
    assert semanal.status_code == 200
    assert sum(p["total"] for p in semanal.json()["serie"]) == 1300

    mensual = client.get(
        "/api/admin/dashboard",
        params={"desde": "2025-12-01", "hasta": "2026-01-31", "vista": "mes"},
    )
    assert mensual.status_code == 200
    assert [p["etiqueta"] for p in mensual.json()["serie"]] == [
        "2025-12",
        "2026-01",
    ]


def test_dashboard_ignora_ventas_anteriores_al_inicio_de_uso(
    client: TestClient, db: Session, administradora
) -> None:
    hoy = hoy_local()
    inicio = hoy - timedelta(days=30)
    config_inicio = db.scalar(
        select(Configuracion).where(Configuracion.clave == "fecha_inicio_uso")
    )
    assert config_inicio is not None
    config_inicio.valor = inicio.isoformat()

    prenda = crear_prenda(db)
    crear_venta(
        db,
        prenda,
        fecha_hora=datetime.combine(
            inicio - timedelta(days=1), datetime.min.time(), timezone.utc
        )
        + timedelta(hours=18),
    )
    iniciar_sesion(client)

    respuesta = client.get(
        "/api/admin/dashboard",
        params={
            "desde": (inicio - timedelta(days=10)).isoformat(),
            "hasta": hoy.isoformat(),
        },
    )

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["serie"][0]["desde"] == inicio.isoformat()
    assert datos["mes"]["total"] == 0
    assert datos["sin_venta_60_dias"] == []


def test_dashboard_rechaza_rangos_invertidos_o_muy_largos(
    client: TestClient, administradora
) -> None:
    iniciar_sesion(client)
    invertido = client.get(
        "/api/admin/dashboard",
        params={"desde": "2026-02-01", "hasta": "2026-01-01"},
    )
    assert invertido.status_code == 422

    largo = client.get(
        "/api/admin/dashboard",
        params={"desde": "2024-01-01", "hasta": "2026-01-01"},
    )
    assert largo.status_code == 422


def test_calendario_devuelve_cada_dia_del_mes(
    client: TestClient, db: Session, administradora
) -> None:
    config_inicio = db.scalar(
        select(Configuracion).where(Configuracion.clave == "fecha_inicio_uso")
    )
    assert config_inicio is not None
    config_inicio.valor = "2025-01-01"
    prenda = crear_prenda(db)
    crear_venta(
        db, prenda, monto=500,
        fecha_hora=datetime(2026, 3, 5, 18, tzinfo=timezone.utc),
    )
    iniciar_sesion(client)

    respuesta = client.get(
        "/api/admin/dashboard/calendario", params={"anio": 2026, "mes": 3}
    )

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["total"] == 500
    assert datos["ventas"] == 1
    assert len(datos["dias"]) == 31
    assert next(d for d in datos["dias"] if d["fecha"] == "2026-03-05")["total"] == 500
    assert next(d for d in datos["dias"] if d["fecha"] == "2026-03-06")["total"] == 0


def test_listado_de_ventas_filtra_por_fecha_y_anuladas(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    activa = crear_venta(
        db, prenda, fecha_hora=datetime(2026, 4, 10, 18, tzinfo=timezone.utc)
    )
    anulada_prenda = crear_prenda(db)
    anulada = crear_venta(
        db, anulada_prenda, anulada=True,
        fecha_hora=datetime(2026, 4, 11, 18, tzinfo=timezone.utc),
    )
    iniciar_sesion(client)

    todas = client.get(
        "/api/admin/ventas",
        params={"desde": "2026-04-10", "hasta": "2026-04-11"},
    )
    assert todas.status_code == 200
    assert {v["id"] for v in todas.json()} == {str(activa.id), str(anulada.id)}

    solo_activas = client.get(
        "/api/admin/ventas",
        params={
            "desde": "2026-04-10",
            "hasta": "2026-04-11",
            "incluir_anuladas": False,
        },
    )
    assert [v["id"] for v in solo_activas.json()] == [str(activa.id)]
