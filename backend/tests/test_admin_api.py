"""Pruebas de integración del panel: apartados, clientes y búsqueda."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.apartado import Apartado
from app.db.models.cliente import Cliente
from app.db.models.configuracion import Configuracion
from app.db.models.prenda import Prenda
from app.db.models.venta import Venta
from app.db.defaults import DEFAULT_HORARIO
from app.servicios.horarios import calcular_vencimiento

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Definí TEST_DATABASE_URL para correr pruebas de integración.",
)

CREDENCIALES = {"correo": "admin@example.com", "password": "clave-segura-123"}


def iniciar_sesion(client: TestClient) -> None:
    respuesta = client.post("/api/auth/login", json=CREDENCIALES)
    assert respuesta.status_code == 200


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


def crear_cliente(
    db: Session,
    telefono: str,
    *,
    nombre: str = "María Cliente",
    requiere_anticipo: bool = False,
) -> Cliente:
    cliente = Cliente(
        telefono=telefono,
        nombre_ultimo=nombre,
        requiere_anticipo=requiere_anticipo,
    )
    db.add(cliente)
    db.commit()
    return cliente


def crear_apartado(
    db: Session,
    prenda: Prenda,
    cliente: Cliente,
    *,
    estado: str = "confirmada",
    creado_en: datetime | None = None,
) -> Apartado:
    inicio = datetime.now(timezone.utc) - timedelta(hours=2)
    apartado = Apartado(
        prenda_id=prenda.id,
        cliente_id=cliente.id,
        nombre_cliente=cliente.nombre_ultimo,
        estado=estado,
        inicio=inicio,
        vence_en=inicio + timedelta(hours=4),
        origen="wa",
    )
    if creado_en is not None:
        apartado.creado_en = creado_en
    db.add(apartado)
    db.commit()
    return apartado


def test_rutas_nuevas_del_panel_exigen_sesion(client: TestClient) -> None:
    assert client.get("/api/admin/prendas").status_code == 401
    assert client.get(f"/api/admin/prendas/{uuid4()}/foto").status_code == 401
    assert client.get("/api/admin/apartados").status_code == 401
    assert (
        client.post(
            "/api/admin/apartados",
            json={
                "prenda_id": str(uuid4()),
                "telefono": "88888888",
                "nombre": "Prueba",
            },
        ).status_code
        == 401
    )
    assert client.get("/api/admin/clientes/88888888").status_code == 401
    assert client.patch("/api/admin/clientes/" + str(uuid4())).status_code == 401
    assert client.delete("/api/admin/clientes/" + str(uuid4())).status_code == 401


def test_crear_prenda_con_foto_genera_codigo_y_la_publica(
    client: TestClient, db: Session, administradora
) -> None:
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/prendas",
        data={
            "nombre": "  Camisa azul  ",
            "talla": "M",
            "precio": "450",
            "categoria": "camisas",
            "sexo": "hombre",
        },
        files={"foto": ("camisa.jpg", b"\xff\xd8\xffimagen", "image/jpeg")},
    )

    assert respuesta.status_code == 201
    prenda = respuesta.json()
    assert prenda["codigo"].startswith("CVH-")
    assert prenda["nombre"] == "Camisa azul"
    assert prenda["estado"] == "disponible"
    assert prenda["foto_url"] == f"/api/admin/prendas/{prenda['id']}/foto"

    foto = client.get(prenda["foto_url"])
    assert foto.status_code == 200
    assert foto.headers["content-type"] == "image/jpeg"
    assert foto.content == b"\xff\xd8\xffimagen"

    prenda_db = db.get(Prenda, UUID(prenda["id"]))
    assert prenda_db is not None
    prenda_db.estado = "vendida"
    db.flush()
    foto_vendida = client.get(prenda["foto_url"])
    assert foto_vendida.status_code == 200
    assert foto_vendida.content == b"\xff\xd8\xffimagen"


def test_crear_prenda_rechaza_contenido_que_no_es_una_foto(
    client: TestClient, administradora
) -> None:
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/prendas",
        data={
            "nombre": "Camisa falsa",
            "talla": "M",
            "precio": "450",
            "categoria": "camisas",
            "sexo": "hombre",
        },
        files={"foto": ("camisa.jpg", b"no es jpeg", "image/jpeg")},
    )

    assert respuesta.status_code == 422


def test_crear_prenda_rechaza_nombres_con_numeros(
    client: TestClient, administradora
) -> None:
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/prendas",
        data={
            "nombre": "Camisa 2",
            "talla": "M",
            "precio": "450",
            "categoria": "camisas",
            "sexo": "hombre",
        },
        files={"foto": ("camisa.jpg", b"\xff\xd8\xffimagen", "image/jpeg")},
    )

    assert respuesta.status_code == 422


def test_admin_administra_categorias_y_protege_historial_de_prendas(
    client: TestClient, db: Session, administradora
) -> None:
    iniciar_sesion(client)

    categoria = client.post("/api/admin/categorias", json={"nombre": "Ropa formal"})
    assert categoria.status_code == 201
    assert categoria.json()["nombre"] == "Ropa formal"

    prenda = crear_prenda(db, categoria="Ropa formal")
    editada = client.put(
        f"/api/admin/prendas/{prenda.id}",
        data={
            "nombre": "Camisa elegante",
            "talla": "L",
            "precio": "700",
            "categoria": "Ropa formal",
            "sexo": "hombre",
        },
    )
    assert editada.status_code == 200
    assert editada.json()["nombre"] == "Camisa elegante"
    assert editada.json()["precio"] == 700

    usada = client.delete("/api/admin/categorias/Ropa%20formal")
    assert usada.status_code == 409
    assert client.delete(f"/api/admin/prendas/{prenda.id}").status_code == 204
    assert client.delete("/api/admin/categorias/Ropa%20formal").status_code == 204


def test_admin_no_edita_prenda_vendida(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db, estado="vendida")
    iniciar_sesion(client)

    respuesta = client.put(
        f"/api/admin/prendas/{prenda.id}",
        data={
            "nombre": "Camisa actualizada",
            "talla": "L",
            "precio": "700",
            "categoria": "camisas",
            "sexo": "hombre",
        },
    )

    assert respuesta.status_code == 409
    assert respuesta.json()["detail"] == "No se puede editar una prenda vendida."
    db.refresh(prenda)
    assert prenda.nombre == "Camisa de prueba"


def test_admin_no_elimina_prenda_con_ventas(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    db.add(
        Venta(
            prenda_id=prenda.id,
            monto=prenda.precio,
            monto_total=prenda.precio,
        )
    )
    db.commit()
    iniciar_sesion(client)

    respuesta = client.delete(f"/api/admin/prendas/{prenda.id}")

    assert respuesta.status_code == 409


def test_buscador_del_panel_encuentra_por_codigo_y_por_nombre(
    client: TestClient, db: Session, administradora
) -> None:
    crear_prenda(db, codigo="CVH-1001", nombre="Camisa azul")
    crear_prenda(db, codigo="CVH-1002", nombre="Bebé navideño")
    iniciar_sesion(client)

    por_codigo = client.get("/api/admin/prendas", params={"q": "1002"})
    assert por_codigo.status_code == 200
    assert [item["codigo"] for item in por_codigo.json()] == ["CVH-1002"]

    por_nombre = client.get("/api/admin/prendas", params={"q": "BEBE"})
    assert por_nombre.status_code == 200
    assert [item["codigo"] for item in por_nombre.json()] == ["CVH-1002"]


def test_crear_apartado_marca_la_prenda_y_acepta_telefono_local(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "86352230",
            "nombre": "  Juana Pérez  ",
            "origen": "wa",
        },
    )

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["estado"] == "confirmada"
    assert datos["telefono"] == "86352230"
    assert datos["nombre_cliente"] == "Juana Pérez"
    assert datos["prenda_codigo"] == prenda.codigo
    inicio = datetime.fromisoformat(datos["inicio"])
    vence_en = datetime.fromisoformat(datos["vence_en"])
    assert vence_en > inicio

    db.expire_all()
    assert db.get(Prenda, prenda.id).estado == "apartada"
    cliente = db.scalar(select(Cliente).where(Cliente.telefono == "86352230"))
    assert cliente is not None
    assert cliente.nombre_ultimo == "Juana Pérez"


@pytest.mark.parametrize(
    ("telefono", "nombre"),
    [
        ("8635abcd", "Juana Pérez"),
        ("50586352230", "Juana Pérez"),
        ("86352230", "Juana 2"),
    ],
)
def test_apartado_rechaza_telefono_o_nombre_invalidos(
    client: TestClient,
    db: Session,
    administradora,
    telefono: str,
    nombre: str,
) -> None:
    prenda = crear_prenda(db)
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": telefono,
            "nombre": nombre,
        },
    )

    assert respuesta.status_code == 422


def test_no_se_pueden_crear_dos_apartados_sobre_la_misma_prenda(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    iniciar_sesion(client)
    cuerpo = {
        "prenda_id": str(prenda.id),
        "telefono": "88880001",
        "nombre": "Primera Persona",
    }

    assert client.post("/api/admin/apartados", json=cuerpo).status_code == 201
    segundo = client.post(
        "/api/admin/apartados",
        json={**cuerpo, "telefono": "88880002", "nombre": "Segunda Persona"},
    )

    assert segundo.status_code == 409
    assert db.scalar(
        select(func.count())
        .select_from(Apartado)
        .where(
            Apartado.prenda_id == prenda.id,
            Apartado.estado.in_(("pendiente", "confirmada")),
        )
    ) == 1


def test_prenda_vendida_no_puede_apartarse(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db, estado="vendida")
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880003",
            "nombre": "Persona",
        },
    )

    assert respuesta.status_code == 409


def test_cliente_con_anticipo_queda_pendiente_hasta_marcarlo(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    crear_cliente(db, "88880004", requiere_anticipo=True)
    iniciar_sesion(client)

    creado = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880004",
            "nombre": "Cliente Con Anticipo",
        },
    )
    assert creado.status_code == 201
    assert creado.json()["estado"] == "pendiente"
    assert creado.json()["anticipo_recibido"] is False

    confirmado = client.post(
        f"/api/admin/apartados/{creado.json()['id']}/anticipo"
    )
    assert confirmado.status_code == 200
    assert confirmado.json()["estado"] == "confirmada"
    assert confirmado.json()["anticipo_recibido"] is True

    ventas = client.get("/api/admin/ventas").json()
    assert len(ventas) == 1
    anticipo = ventas[0]
    assert anticipo["monto"] == 225
    assert anticipo["monto_total"] == 450
    assert anticipo["anticipo_pendiente"] is True

    completa = client.post(
        "/api/admin/ventas",
        json={
            "prenda_id": str(prenda.id),
            "apartado_id": creado.json()["id"],
        },
    )
    assert completa.status_code == 201
    assert completa.json()["id"] == anticipo["id"]
    assert completa.json()["monto"] == 450
    assert completa.json()["monto_total"] == 450
    assert completa.json()["anticipo_pendiente"] is False


def test_anticipo_inicial_es_mitad_y_se_conserva_si_no_llegan(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db, precio=451)
    iniciar_sesion(client)

    apartado = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880015",
            "nombre": "Cliente Anticipo Inicial",
            "anticipo_recibido": True,
        },
    )
    assert apartado.status_code == 201

    ventas = client.get("/api/admin/ventas").json()
    assert len(ventas) == 1
    assert ventas[0]["monto"] == 226
    assert ventas[0]["monto_total"] == 451
    assert ventas[0]["anticipo_pendiente"] is True

    cerrado = client.post(
        f"/api/admin/apartados/{apartado.json()['id']}/cerrar",
        json={"estado": "no_llego"},
    )
    assert cerrado.status_code == 200
    ventas_despues = client.get("/api/admin/ventas").json()
    assert len(ventas_despues) == 1
    assert ventas_despues[0]["monto"] == 226
    assert ventas_despues[0]["anulada"] is False


def test_devolver_anticipo_anula_el_ingreso_sin_liberar_apartado(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db, precio=600)
    iniciar_sesion(client)
    apartado = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880016",
            "nombre": "Cliente con devolución",
            "anticipo_recibido": True,
        },
    )
    assert apartado.status_code == 201
    venta = client.get("/api/admin/ventas").json()[0]

    anulada = client.post(
        f"/api/admin/ventas/{venta['id']}/anular",
        json={"motivo": "Anticipo devuelto"},
    )

    assert anulada.status_code == 200
    assert anulada.json()["anulada"] is True
    db.expire_all()
    assert db.get(Prenda, prenda.id).estado == "apartada"
    apartado_db = db.get(Apartado, UUID(apartado.json()["id"]))
    assert apartado_db is not None
    assert apartado_db.anticipo_recibido is False


def test_anticipo_general_configurado_deja_pendiente(
    client: TestClient, db: Session, administradora
) -> None:
    fila = db.scalar(
        select(Configuracion).where(
            Configuracion.clave == "anticipo_requerido_general"
        )
    )
    assert fila is not None
    fila.valor = True
    db.commit()

    prenda = crear_prenda(db)
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880005",
            "nombre": "Cliente Nuevo",
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["estado"] == "pendiente"


def test_extender_apartado_incrementa_contador_y_vencimiento(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    iniciar_sesion(client)
    creado = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880006",
            "nombre": "Cliente Extensión",
        },
    ).json()

    extendido = client.post(f"/api/admin/apartados/{creado['id']}/extender")

    assert extendido.status_code == 200
    assert extendido.json()["extensiones"] == 1
    assert datetime.fromisoformat(extendido.json()["vence_en"]) > datetime.fromisoformat(
        creado["vence_en"]
    )


def test_cerrar_como_no_llego_libera_la_prenda(
    client: TestClient, db: Session, administradora
) -> None:
    prenda = crear_prenda(db)
    iniciar_sesion(client)
    creado = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880007",
            "nombre": "Cliente No Llegó",
        },
    ).json()

    cerrado = client.post(
        f"/api/admin/apartados/{creado['id']}/cerrar",
        json={"estado": "no_llego"},
    )

    assert cerrado.status_code == 200
    assert cerrado.json()["estado"] == "no_llego"
    db.expire_all()
    assert db.get(Prenda, prenda.id).estado == "disponible"

    historial = client.get("/api/admin/clientes/88880007")
    assert historial.status_code == 200
    assert historial.json()["no_llegaron"] == 1


def test_historial_de_cliente_alerta_con_dos_incumplidos(
    client: TestClient, db: Session, administradora
) -> None:
    cliente = crear_cliente(db, "88880008", nombre="Cliente Vencido")
    crear_apartado(db, crear_prenda(db), cliente, estado="vencida")
    crear_apartado(db, crear_prenda(db), cliente, estado="no_llego")
    crear_apartado(db, crear_prenda(db), cliente, estado="recogida")
    iniciar_sesion(client)

    respuesta = client.get("/api/admin/clientes/88880008")

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["total_apartados"] == 3
    assert datos["recogidos"] == 1
    assert datos["vencidos"] == 1
    assert datos["no_llegaron"] == 1
    assert datos["alerta"] == (
        "Esta persona tuvo 2 apartados vencidos. Considerar anticipo."
    )
    assert len(datos["apartados"]) == 3


def test_historial_inexistente_devuelve_404(
    client: TestClient, db: Session, administradora
) -> None:
    iniciar_sesion(client)
    assert client.get("/api/admin/clientes/89999999").status_code == 404
    assert client.get("/api/admin/clientes/123").status_code == 422


def test_crear_cliente_presencial_valida_nombre_y_telefono(
    client: TestClient, db: Session, administradora
) -> None:
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/clientes",
        json={"nombre": "  María Pérez  ", "telefono": "86352230"},
    )

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre_ultimo"] == "María Pérez"
    assert respuesta.json()["telefono"] == "86352230"
    assert (
        client.post(
            "/api/admin/clientes",
            json={"nombre": "Otra Persona", "telefono": "86352230"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/admin/clientes",
            json={"nombre": "Persona 2", "telefono": "123"},
        ).status_code
        == 422
    )


def test_marcar_anticipo_y_guardar_notas(
    client: TestClient, db: Session, administradora
) -> None:
    cliente = crear_cliente(db, "88880009", nombre="Cliente Notas")
    iniciar_sesion(client)

    respuesta = client.patch(
        f"/api/admin/clientes/{cliente.id}",
        json={
            "requiere_anticipo": True,
            "notas": "  Pagó anticipo antes  ",
        },
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["requiere_anticipo"] is True
    assert respuesta.json()["notas"] == "Pagó anticipo antes"
    db.expire_all()
    assert db.get(Cliente, cliente.id).requiere_anticipo is True

    sin_notas = client.patch(
        f"/api/admin/clientes/{cliente.id}", json={"notas": None}
    )
    assert sin_notas.status_code == 200
    assert sin_notas.json()["notas"] is None


def test_borrar_historial_conserva_la_venta_sin_apartado(
    client: TestClient, db: Session, administradora
) -> None:
    cliente = crear_cliente(db, "88880010")
    cliente_id = cliente.id
    prenda = crear_prenda(db, estado="vendida")
    apartado = crear_apartado(db, prenda, cliente, estado="recogida")
    apartado_id = apartado.id
    venta = Venta(
        prenda_id=prenda.id,
        apartado_id=apartado.id,
        monto=450,
        monto_total=450,
    )
    db.add(venta)
    db.commit()
    venta_id = venta.id
    iniciar_sesion(client)

    respuesta = client.delete(f"/api/admin/clientes/{cliente_id}")

    assert respuesta.status_code == 204
    db.expire_all()
    assert db.get(Cliente, cliente_id) is None
    assert db.get(Apartado, apartado_id) is None
    venta_guardada = db.get(Venta, venta_id)
    assert venta_guardada is not None
    assert venta_guardada.apartado_id is None


def test_retencion_borra_telefonos_con_mas_de_doce_meses(
    client: TestClient, db: Session, administradora
) -> None:
    antiguo = crear_cliente(db, "88880011", nombre="Cliente Antiguo")
    antiguo_id = antiguo.id
    reciente = crear_cliente(db, "88880012", nombre="Cliente Reciente")
    reciente_id = reciente.id
    apartado_antiguo = crear_apartado(
        db,
        crear_prenda(db),
        antiguo,
        estado="vencida",
        creado_en=datetime.now(timezone.utc) - timedelta(days=400),
    )
    apartado_antiguo_id = apartado_antiguo.id
    crear_apartado(
        db,
        crear_prenda(db),
        reciente,
        estado="recogida",
        creado_en=datetime.now(timezone.utc) - timedelta(days=10),
    )
    iniciar_sesion(client)

    # Cualquier lectura del panel ejecuta la retención antes de responder.
    assert client.get("/api/admin/prendas").status_code == 200

    db.expire_all()
    assert db.get(Cliente, antiguo_id) is None
    assert db.get(Apartado, apartado_antiguo_id) is None
    assert db.get(Cliente, reciente_id) is not None


def test_siguiente_apartado_usa_el_plazo_configurado(
    client: TestClient, db: Session, administradora
) -> None:
    fila = db.scalar(
        select(Configuracion).where(Configuracion.clave == "apartado_horas")
    )
    assert fila is not None
    fila.valor = 1
    db.commit()

    prenda = crear_prenda(db)
    iniciar_sesion(client)

    respuesta = client.post(
        "/api/admin/apartados",
        json={
            "prenda_id": str(prenda.id),
            "telefono": "88880013",
            "nombre": "Cliente Una Hora",
        },
    )

    assert respuesta.status_code == 201
    inicio = datetime.fromisoformat(respuesta.json()["inicio"])
    vence = datetime.fromisoformat(respuesta.json()["vence_en"])
    esperado = calcular_vencimiento(inicio, 1, DEFAULT_HORARIO)
    assert abs(vence - esperado) < timedelta(seconds=1)
