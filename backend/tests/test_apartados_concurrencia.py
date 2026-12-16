"""Concurrencia real: dos apartados simultáneos sobre la misma prenda."""

from __future__ import annotations

import os
import threading
from uuid import uuid4

import pytest
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db.defaults import DEFAULT_HORARIO
from app.db.models.apartado import Apartado
from app.db.models.cliente import Cliente
from app.db.models.prenda import Prenda
from app.servicios.apartados import PrendaNoDisponible, crear_apartado

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Definí TEST_DATABASE_URL para correr pruebas de integración.",
)


def test_dos_apartados_simultaneos_solo_uno_gana(engine: Engine) -> None:
    codigo = f"CVH-{uuid4().hex[:8].upper()}"
    telefonos = [
        str(uuid4().int)[:8],
        str(uuid4().int)[:8],
    ]

    with Session(engine) as setup:
        prenda = Prenda(
            codigo=codigo,
            nombre="Prenda concurrente",
            talla="M",
            precio=500,
            categoria="camisas",
            sexo="hombre",
            estado="disponible",
        )
        setup.add(prenda)
        setup.commit()
        prenda_id = prenda.id

    barrera = threading.Barrier(2)
    resultados: list[str] = []
    cerrojo = threading.Lock()

    def intentar(telefono: str) -> None:
        with Session(engine) as sesion:
            try:
                barrera.wait(timeout=10)
                crear_apartado(
                    sesion,
                    prenda_id=prenda_id,
                    telefono=telefono,
                    nombre=f"Cliente {telefono}",
                    origen="wa",
                    apartado_horas=4,
                    horario=DEFAULT_HORARIO,
                    anticipo_requerido_general=False,
                )
                sesion.commit()
                resultado = "creado"
            except PrendaNoDisponible:
                sesion.rollback()
                resultado = "conflicto"
            with cerrojo:
                resultados.append(resultado)

    hilos = [
        threading.Thread(target=intentar, args=(telefono,))
        for telefono in telefonos
    ]
    try:
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join(timeout=20)

        assert sorted(resultados) == ["conflicto", "creado"]

        with Session(engine) as verificacion:
            activos = verificacion.scalar(
                select(func.count())
                .select_from(Apartado)
                .where(
                    Apartado.prenda_id == prenda_id,
                    Apartado.estado.in_(("pendiente", "confirmada")),
                )
            )
            assert activos == 1
            assert verificacion.get(Prenda, prenda_id).estado == "apartada"
    finally:
        with Session(engine) as limpieza:
            for apartado in limpieza.scalars(
                select(Apartado).where(Apartado.prenda_id == prenda_id)
            ).all():
                limpieza.delete(apartado)
            limpieza.flush()
            for cliente in limpieza.scalars(
                select(Cliente).where(Cliente.telefono.in_(telefonos))
            ).all():
                limpieza.delete(cliente)
            prenda_guardada = limpieza.get(Prenda, prenda_id)
            if prenda_guardada is not None:
                limpieza.delete(prenda_guardada)
            limpieza.commit()
