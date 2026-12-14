"""Fixtures de pruebas. Las de integración requieren PostgreSQL real."""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db import models as _models  # noqa: F401  # registra los modelos
from app.db.models.administradora import Administradora
from app.db.session import get_db
from app.limite import limiter
from app.main import app
from app.servicios.seguridad import hash_password

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

requiere_postgres = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="Definí TEST_DATABASE_URL para correr pruebas de integración.",
)


@pytest.fixture(autouse=True)
def _reiniciar_limitador() -> Generator[None, None, None]:
    """Evita que el límite en memoria se arrastre entre pruebas."""
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    """Aplica las migraciones Alembic sobre una base de pruebas real."""
    if not TEST_DATABASE_URL:
        pytest.skip("Definí TEST_DATABASE_URL para correr pruebas de integración.")

    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.upgrade(config, "head")

    motor = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    try:
        yield motor
    finally:
        command.downgrade(config, "base")
        motor.dispose()


@pytest.fixture()
def db(engine: Engine) -> Generator[Session, None, None]:
    """Sesión aislada: cada prueba termina con rollback de todo lo escrito."""
    conexion = engine.connect()
    transaccion = conexion.begin()
    session = Session(bind=conexion, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaccion.rollback()
        conexion.close()


@pytest.fixture()
def client(db: Session) -> Generator[TestClient, None, None]:
    """Cliente HTTP que comparte la sesión transaccional de la prueba."""

    def _obtener_db() -> Generator[Session, None, None]:
        yield db

    app.dependency_overrides[get_db] = _obtener_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def administradora(db: Session) -> Administradora:
    """Cuenta única de prueba con contraseña conocida."""
    cuenta = Administradora(
        correo="admin@example.com",
        password_hash=hash_password("clave-segura-123"),
    )
    db.add(cuenta)
    db.commit()
    return cuenta
