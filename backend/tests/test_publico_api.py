"""Pruebas de integración de la API pública contra PostgreSQL real."""

from __future__ import annotations

import os
from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.cliente import Cliente
from app.db.models.configuracion import Configuracion
from app.db.models.evento_publico import EventoPublico
from app.db.models.faq import Faq
from app.db.models.prenda import Prenda
from app.servicios.apartados import ahora

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Definí TEST_DATABASE_URL para correr pruebas de integración.",
)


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


def crear_cliente(db: Session, telefono: str = "88888888") -> Cliente:
    cliente = Cliente(telefono=telefono, nombre_ultimo="María Cliente")
    db.add(cliente)
    db.commit()
    return cliente


def crear_apartado(
    db: Session,
    prenda: Prenda,
    cliente: Cliente,
    *,
    vence_en,
    estado: str = "confirmada",
) -> Apartado:
    apartado = Apartado(
        prenda_id=prenda.id,
        cliente_id=cliente.id,
        nombre_cliente=cliente.nombre_ultimo,
        estado=estado,
        inicio=ahora() - timedelta(hours=5),
        vence_en=vence_en,
        origen="wa",
    )
    db.add(apartado)
    db.commit()
    return apartado


def test_catalogo_muestra_disponibles_y_apartadas_pero_nunca_vendidas(
    client: TestClient, db: Session
) -> None:
    disponible = crear_prenda(
        db, codigo="CVH-0001", nombre="Camisa disponible"
    )
    apartada = crear_prenda(
        db, codigo="CVH-0002", nombre="Camisa apartada", estado="apartada"
    )
    crear_prenda(
        db, codigo="CVH-0003", nombre="Camisa vendida", estado="vendida"
    )

    respuesta = client.get("/api/publico/prendas")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert [item["id"] for item in datos] == [
        str(disponible.id),
        str(apartada.id),
    ]
    assert datos[0]["estado"] == "disponible"
    assert datos[1]["estado"] == "apartada"
    assert all(item["estado"] != "vendida" for item in datos)


def test_catalogo_filtra_por_talla_categoria_sexo_y_disponibilidad(
    client: TestClient, db: Session
) -> None:
    esperada = crear_prenda(
        db,
        nombre="Camisa formal",
        talla="M",
        categoria="camisas",
        sexo="hombre",
        estado="disponible",
    )
    crear_prenda(db, nombre="Vestido", talla="S", categoria="vestidos", sexo="mujer")
    crear_prenda(
        db,
        nombre="Camisa apartada",
        talla="M",
        categoria="camisas",
        sexo="hombre",
        estado="apartada",
    )

    respuesta = client.get(
        "/api/publico/prendas",
        params={
            "talla": "M",
            "categoria": "camisas",
            "sexo": "hombre",
            "disponibilidad": "disponible",
        },
    )

    assert respuesta.status_code == 200
    assert [item["id"] for item in respuesta.json()] == [str(esperada.id)]


def test_buscador_ignora_mayusculas_y_tildes(client: TestClient, db: Session) -> None:
    esperada = crear_prenda(db, nombre="Bebé navideño")
    crear_prenda(db, nombre="Gorra deportiva")

    respuesta = client.get("/api/publico/prendas", params={"q": "BEBE"})

    assert respuesta.status_code == 200
    assert [item["id"] for item in respuesta.json()] == [str(esperada.id)]


def test_lectura_publica_vence_apartados_y_libera_la_prenda(
    client: TestClient, db: Session
) -> None:
    cliente = crear_cliente(db)
    prenda = crear_prenda(db, estado="apartada")
    apartado = crear_apartado(
        db, prenda, cliente, vence_en=ahora() - timedelta(minutes=1)
    )

    respuesta = client.get("/api/publico/prendas")

    assert respuesta.status_code == 200
    assert respuesta.json()[0]["estado"] == "disponible"

    db.expire_all()
    assert db.get(Apartado, apartado.id).estado == "vencida"
    assert db.get(Prenda, prenda.id).estado == "disponible"


def test_lectura_publica_respeta_apartado_vigente(
    client: TestClient, db: Session
) -> None:
    cliente = crear_cliente(db)
    prenda = crear_prenda(db, estado="apartada")
    apartado = crear_apartado(
        db, prenda, cliente, vence_en=ahora() + timedelta(hours=1)
    )

    respuesta = client.get("/api/publico/prendas")

    assert respuesta.status_code == 200
    assert respuesta.json()[0]["estado"] == "apartada"
    db.expire_all()
    assert db.get(Apartado, apartado.id).estado == "confirmada"


def test_catalogo_no_expone_telefonos_ni_nombres_de_clientes(
    client: TestClient, db: Session
) -> None:
    cliente = crear_cliente(db, telefono="87654321")
    prenda = crear_prenda(db, estado="apartada")
    crear_apartado(
        db, prenda, cliente, vence_en=ahora() + timedelta(hours=1)
    )

    respuesta = client.get("/api/publico/prendas")

    assert respuesta.status_code == 200
    assert "87654321" not in respuesta.text
    assert "María Cliente" not in respuesta.text
    assert "telefono" not in respuesta.text


def test_faq_publica_solo_activas_con_respuesta_y_ordenadas(
    client: TestClient, db: Session
) -> None:
    db.add_all(
        [
            Faq(pregunta="Pregunta inactiva", respuesta="No debe salir", activa=False),
            Faq(pregunta="Pregunta vacía", respuesta="   ", activa=True),
            Faq(pregunta="Pregunta final", respuesta="Sí sale", orden=999, activa=True),
        ]
    )
    db.commit()

    respuesta = client.get("/api/publico/faq")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    preguntas = [item["pregunta"] for item in datos]
    assert "Pregunta inactiva" not in preguntas
    assert not any("devolv" in pregunta.casefold() for pregunta in preguntas)
    assert "Pregunta vacía" not in preguntas
    assert "Pregunta final" in preguntas
    assert all(item["respuesta"].strip() for item in datos)
    assert [item["orden"] for item in datos] == sorted(
        item["orden"] for item in datos
    )


def test_configuracion_publica_lee_valores_editables(
    client: TestClient, db: Session
) -> None:
    fila = db.scalar(
        select(Configuracion).where(Configuracion.clave == "direccion")
    )
    assert fila is not None
    fila.valor = "Dirección de prueba, Masaya"
    db.commit()

    respuesta = client.get("/api/publico/configuracion")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["direccion"] == "Dirección de prueba, Masaya"
    assert datos["telefono_whatsapp"] == "50586352230"
    assert datos["horario"]["domingo"] == {"abre": "10:00", "cierra": "21:00"}
    assert "anticipo_requerido_general" not in datos
    assert "texto_politica_devoluciones" not in datos


def test_catalogo_categorias_provee_las_categorias_configuradas(
    client: TestClient, db: Session
) -> None:
    crear_prenda(db, categoria="camisas")
    categorias = client.get("/api/publico/categorias")

    assert categorias.status_code == 200
    assert "camisas" in categorias.json()


def test_foto_se_sirve_con_cache_y_etag(client: TestClient, db: Session) -> None:
    contenido = b"\x89PNG\r\n\x1a\nfoto-de-prueba"
    prenda = crear_prenda(
        db, foto_data=contenido, foto_mime="image/png"
    )

    catalogo = client.get("/api/publico/prendas")
    foto_url = catalogo.json()[0]["foto_url"]
    assert foto_url == f"/api/publico/prendas/{prenda.id}/foto"

    respuesta = client.get(foto_url)

    assert respuesta.status_code == 200
    assert respuesta.content == contenido
    assert respuesta.headers["content-type"] == "image/png"
    assert respuesta.headers["cache-control"] == "public, max-age=3600"
    etag = respuesta.headers["etag"]

    sin_cambios = client.get(foto_url, headers={"If-None-Match": etag})
    assert sin_cambios.status_code == 304


def test_detalle_y_foto_ocultan_prendas_vendidas(
    client: TestClient, db: Session
) -> None:
    prenda = crear_prenda(db, estado="vendida", foto_data=b"foto")

    assert client.get(f"/api/publico/prendas/{prenda.id}").status_code == 404
    assert client.get(f"/api/publico/prendas/{prenda.id}/foto").status_code == 404


def test_eventos_son_anonimos_y_usan_origen_de_la_url(
    client: TestClient, db: Session
) -> None:
    prenda = crear_prenda(db)

    respuesta = client.post(
        "/api/publico/eventos",
        params={"src": "qr"},
        json={
            "tipo": "pedir_whatsapp",
            "prenda_id": str(prenda.id),
            "origen": "wa",
        },
    )

    assert respuesta.status_code == 204
    evento = db.scalar(select(EventoPublico))
    assert evento is not None
    assert evento.tipo == "pedir_whatsapp"
    assert evento.origen == "qr"
    assert evento.prenda_id == prenda.id
    assert not hasattr(evento, "telefono")
    assert not hasattr(evento, "ip")

    faq = client.post(
        "/api/publico/eventos", json={"tipo": "faq_abierta"}
    )
    assert faq.status_code == 204


def test_eventos_validan_la_prenda(client: TestClient, db: Session) -> None:
    prenda_vendida = crear_prenda(db, estado="vendida")

    sin_prenda = client.post(
        "/api/publico/eventos", json={"tipo": "pedir_whatsapp"}
    )
    assert sin_prenda.status_code == 422

    inexistente = client.post(
        "/api/publico/eventos",
        json={"tipo": "ver_prenda", "prenda_id": str(uuid4())},
    )
    assert inexistente.status_code == 404

    vendida = client.post(
        "/api/publico/eventos",
        json={"tipo": "ver_prenda", "prenda_id": str(prenda_vendida.id)},
    )
    assert vendida.status_code == 404


def test_eventos_respetan_limite_de_frecuencia(
    client: TestClient, db: Session
) -> None:
    prenda = crear_prenda(db)
    cuerpo = {"tipo": "ver_prenda", "prenda_id": str(prenda.id)}

    for _ in range(30):
        assert client.post("/api/publico/eventos", json=cuerpo).status_code == 204

    respuesta = client.post("/api/publico/eventos", json=cuerpo)

    assert respuesta.status_code == 429
