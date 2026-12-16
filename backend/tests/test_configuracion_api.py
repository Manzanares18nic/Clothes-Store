"""Pruebas de configuración editable, historial y preguntas frecuentes."""

from __future__ import annotations

import copy
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.configuracion import ConfiguracionHistorial
from app.db.models.faq import Faq

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Definí TEST_DATABASE_URL para correr pruebas de integración.",
)

CREDENCIALES = {"correo": "admin@example.com", "password": "clave-segura-123"}


def iniciar_sesion(client: TestClient) -> None:
    assert client.post("/api/auth/login", json=CREDENCIALES).status_code == 200


def test_configuracion_guarda_cambios_y_audita_solo_los_distintos(
    client: TestClient, db: Session, administradora
) -> None:
    iniciar_sesion(client)
    actual = client.get("/api/admin/configuracion")
    assert actual.status_code == 200
    datos = actual.json()
    assert datos["apartado_horas"] == 4
    assert datos["anticipo_requerido_general"] is False
    assert set(datos["horario"]) == {
        "lunes",
        "martes",
        "miercoles",
        "jueves",
        "viernes",
        "sabado",
        "domingo",
    }

    cambios = copy.deepcopy(datos)
    cambios["apartado_horas"] = 6
    cambios["direccion"] = "Frente al parque central, Villa Holanda"
    cambios["anticipo_requerido_general"] = True
    respuesta = client.put("/api/admin/configuracion", json=cambios)
    assert respuesta.status_code == 200
    guardado = respuesta.json()
    assert guardado["apartado_horas"] == 6
    assert guardado["anticipo_requerido_general"] is True

    historial = client.get("/api/admin/configuracion/historial")
    assert historial.status_code == 200
    cambios_auditados = historial.json()
    assert len(cambios_auditados) == 3
    assert {item["clave"] for item in cambios_auditados} == {
        "apartado_horas",
        "direccion",
        "anticipo_requerido_general",
    }
    apartado = next(
        item for item in cambios_auditados if item["clave"] == "apartado_horas"
    )
    assert apartado["valor_anterior"] == 4
    assert apartado["valor_nuevo"] == 6

    sin_cambios = client.put("/api/admin/configuracion", json=guardado)
    assert sin_cambios.status_code == 200
    historial_2 = client.get("/api/admin/configuracion/historial").json()
    assert len(historial_2) == 3

    publica = client.get("/api/publico/configuracion")
    assert publica.status_code == 200
    assert publica.json()["apartado_horas"] == 6
    assert publica.json()["direccion"] == "Frente al parque central, Villa Holanda"
    assert "texto_politica_devoluciones" not in publica.json()

    db.expire_all()
    assert (
        db.scalar(
            select(ConfiguracionHistorial).where(
                ConfiguracionHistorial.clave == "apartado_horas"
            )
        )
        is not None
    )


def test_configuracion_rechaza_valores_invalidos(
    client: TestClient, administradora
) -> None:
    iniciar_sesion(client)
    base = client.get("/api/admin/configuracion").json()

    horas = copy.deepcopy(base)
    horas["apartado_horas"] = 0
    assert client.put("/api/admin/configuracion", json=horas).status_code == 422

    sin_dia = copy.deepcopy(base)
    del sin_dia["horario"]["lunes"]
    assert (
        client.put("/api/admin/configuracion", json=sin_dia).status_code == 422
    )

    horario_invertido = copy.deepcopy(base)
    horario_invertido["horario"]["lunes"] = {
        "abre": "20:00",
        "cierra": "08:00",
    }
    assert (
        client.put("/api/admin/configuracion", json=horario_invertido).status_code
        == 422
    )

    telefono = copy.deepcopy(base)
    telefono["telefono_whatsapp"] = "abc"
    assert (
        client.put("/api/admin/configuracion", json=telefono).status_code == 422
    )


def test_faq_admin_filtra_publicamente_las_inactivas_o_sin_respuesta(
    client: TestClient, db: Session, administradora
) -> None:
    iniciar_sesion(client)
    iniciales = client.get("/api/admin/faq")
    assert iniciales.status_code == 200
    assert len(iniciales.json()) >= 9

    oculta = client.post(
        "/api/admin/faq",
        json={
            "pregunta": "¿Pregunta sin respuesta?",
            "respuesta": "",
            "activa": True,
        },
    )
    assert oculta.status_code == 201
    assert oculta.json()["orden"] == 10

    visible = client.post(
        "/api/admin/faq",
        json={
            "pregunta": "¿Pregunta visible?",
            "respuesta": "Sí, esta respuesta se muestra.",
            "activa": True,
        },
    )
    assert visible.status_code == 201
    assert visible.json()["orden"] == 11

    publicas = client.get("/api/publico/faq")
    assert publicas.status_code == 200
    preguntas = [item["pregunta"] for item in publicas.json()]
    assert "¿Pregunta visible?" in preguntas
    assert "¿Pregunta sin respuesta?" not in preguntas

    editada = client.patch(
        f"/api/admin/faq/{visible.json()['id']}",
        json={"activa": False, "respuesta": "  respuesta actualizada  "},
    )
    assert editada.status_code == 200
    assert editada.json()["activa"] is False
    assert editada.json()["respuesta"] == "respuesta actualizada"

    publicas_2 = client.get("/api/publico/faq")
    assert "¿Pregunta visible?" not in [
        item["pregunta"] for item in publicas_2.json()
    ]

    borrada = client.delete(f"/api/admin/faq/{visible.json()['id']}")
    assert borrada.status_code == 204
    assert (
        client.delete(f"/api/admin/faq/{visible.json()['id']}").status_code
        == 404
    )
    db.expire_all()
    assert db.get(Faq, visible.json()["id"]) is None


def test_faq_rechaza_preguntas_vacias(
    client: TestClient, administradora
) -> None:
    iniciar_sesion(client)
    respuesta = client.post(
        "/api/admin/faq", json={"pregunta": "   ", "respuesta": "x"}
    )
    assert respuesta.status_code == 422
