"""Pruebas de integración de autenticación contra PostgreSQL real."""

from __future__ import annotations

import os
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models.recuperacion_password import RecuperacionPassword
from app.db.models.sesion import Sesion
from app.servicios.seguridad import ahora, hash_token

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Definí TEST_DATABASE_URL para correr pruebas de integración.",
)

CREDENCIALES = {"correo": "admin@example.com", "password": "clave-segura-123"}


def test_login_emite_cookie_httponly_y_sesion_valida(
    client: TestClient, administradora, db: Session
) -> None:
    respuesta = client.post("/api/auth/login", json=CREDENCIALES)

    assert respuesta.status_code == 200
    assert respuesta.json() == {"correo": "admin@example.com"}

    cookie = respuesta.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert "max-age=2592000" in cookie

    token = client.cookies.get(settings.session_cookie_name)
    assert token
    sesion = db.scalar(select(Sesion))
    assert sesion is not None
    assert sesion.token_hash == hash_token(token)
    assert sesion.token_hash != token

    sesion_actual = client.get("/api/auth/sesion")
    assert sesion_actual.status_code == 200
    assert sesion_actual.json() == {"correo": "admin@example.com"}


@pytest.mark.parametrize(
    "credenciales",
    [
        {"correo": "admin@example.com", "password": "incorrecta"},
        {"correo": "nadie@example.com", "password": "clave-segura-123"},
    ],
)
def test_login_rechaza_credenciales_invalidas(
    client: TestClient, administradora, credenciales: dict[str, str]
) -> None:
    respuesta = client.post("/api/auth/login", json=credenciales)

    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "Correo o contraseña incorrectos."}
    assert settings.session_cookie_name not in client.cookies


def test_logout_borra_cookie_y_sesion_en_backend(
    client: TestClient, administradora, db: Session
) -> None:
    assert client.post("/api/auth/login", json=CREDENCIALES).status_code == 200
    assert db.scalar(select(func.count()).select_from(Sesion)) == 1

    respuesta = client.post("/api/auth/logout")

    assert respuesta.status_code == 200
    assert settings.session_cookie_name not in client.cookies
    assert db.scalar(select(func.count()).select_from(Sesion)) == 0
    assert client.get("/api/auth/sesion").status_code == 401


def test_rutas_admin_exigen_sesion(client: TestClient, administradora) -> None:
    assert client.get("/api/admin/estado").status_code == 401

    assert client.post("/api/auth/login", json=CREDENCIALES).status_code == 200

    respuesta = client.get("/api/admin/estado")
    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "estado": "autenticada",
        "correo": "admin@example.com",
    }


def test_recuperacion_envia_enlace_solo_si_el_correo_existe(
    client: TestClient, administradora, db: Session, monkeypatch
) -> None:
    enviados: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "app.api.auth.enviar_correo_recuperacion",
        lambda correo, token: enviados.append((correo, token)),
    )

    respuesta = client.post(
        "/api/auth/recuperar", json={"correo": "admin@example.com"}
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["mensaje"].startswith("Si el correo está registrado")
    assert len(enviados) == 1
    assert enviados[0][0] == "admin@example.com"
    assert db.scalar(select(func.count()).select_from(RecuperacionPassword)) == 1

    desconocido = client.post(
        "/api/auth/recuperar", json={"correo": "nadie@example.com"}
    )
    assert desconocido.status_code == 200
    assert desconocido.json() == respuesta.json()
    assert len(enviados) == 1


def test_restablecer_cambia_password_e_invalida_sesiones_y_token(
    client: TestClient, administradora, db: Session, monkeypatch
) -> None:
    assert client.post("/api/auth/login", json=CREDENCIALES).status_code == 200

    capturado: dict[str, str] = {}
    monkeypatch.setattr(
        "app.api.auth.enviar_correo_recuperacion",
        lambda correo, token: capturado.update({"token": token}),
    )
    assert (
        client.post(
            "/api/auth/recuperar", json={"correo": administradora.correo}
        ).status_code
        == 200
    )
    token = capturado["token"]

    respuesta = client.post(
        "/api/auth/restablecer",
        json={"token": token, "password": "nueva-clave-456"},
    )

    assert respuesta.status_code == 200
    assert db.scalar(select(func.count()).select_from(Sesion)) == 0
    assert client.get("/api/auth/sesion").status_code == 401

    assert client.post("/api/auth/login", json=CREDENCIALES).status_code == 401
    assert (
        client.post(
            "/api/auth/login",
            json={"correo": administradora.correo, "password": "nueva-clave-456"},
        ).status_code
        == 200
    )

    repetido = client.post(
        "/api/auth/restablecer",
        json={"token": token, "password": "otra-clave-789"},
    )
    assert repetido.status_code == 400


def test_restablecer_rechaza_token_vencido(
    client: TestClient, administradora, db: Session
) -> None:
    solicitud = RecuperacionPassword(
        administradora_id=administradora.id,
        token_hash=hash_token("token-vencido-de-prueba"),
        expira_en=ahora() - timedelta(minutes=1),
    )
    db.add(solicitud)
    db.commit()

    respuesta = client.post(
        "/api/auth/restablecer",
        json={"token": "token-vencido-de-prueba", "password": "nueva-clave-456"},
    )

    assert respuesta.status_code == 400


def test_login_respeta_limite_de_frecuencia(
    client: TestClient, administradora
) -> None:
    for _ in range(10):
        assert client.post("/api/auth/login", json=CREDENCIALES).status_code == 200

    respuesta = client.post("/api/auth/login", json=CREDENCIALES)

    assert respuesta.status_code == 429


def test_recuperacion_respeta_limite_de_frecuencia(
    client: TestClient, administradora, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.api.auth.enviar_correo_recuperacion", lambda correo, token: None
    )

    for _ in range(3):
        assert (
            client.post(
                "/api/auth/recuperar", json={"correo": administradora.correo}
            ).status_code
            == 200
        )

    respuesta = client.post(
        "/api/auth/recuperar", json={"correo": administradora.correo}
    )

    assert respuesta.status_code == 429
