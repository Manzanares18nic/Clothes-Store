"""Rutas del panel administrativo. Todas exigen sesión válida."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.db.models.administradora import Administradora
from app.db.models.apartado import Apartado
from app.db.models.cliente import Cliente
from app.db.models.prenda import Prenda
from app.db.session import get_db
from app.dependencias import requiere_admin
from app.schemas.admin import (
    ApartadoActivoResumen,
    ApartadoAdmin,
    ApartadoCreate,
    ApartadoHistorial,
    CerrarApartado,
    ClienteHistorial,
    ClienteUpdate,
    PrendaAdmin,
)
from app.servicios.apartados import (
    ESTADOS_ACTIVOS,
    ApartadoNoActivo,
    ApartadoNoEncontrado,
    ErrorApartado,
    LimiteExtension,
    PrendaNoDisponible,
    PrendaNoEncontrada,
    cerrar_apartado,
    crear_apartado,
    extender_apartado,
    listar_apartados_activos,
    marcar_anticipo_recibido,
)
from app.servicios.busqueda import columna_normalizada, patron_busqueda
from app.servicios.clientes import (
    HistorialCliente,
    TelefonoInvalido,
    actualizar_cliente,
    borrar_cliente,
    historial_cliente,
    normalizar_telefono,
    obtener_cliente_por_telefono,
)
from app.servicios.configuracion import obtener_reglas_negocio
from app.servicios.mantenimiento import ejecutar_mantenimiento

router = APIRouter(
    prefix="/api/admin",
    tags=["administración"],
    dependencies=[Depends(requiere_admin), Depends(ejecutar_mantenimiento)],
)


def _foto(prenda: Prenda) -> str | None:
    """Misma prioridad que el catálogo: foto en base antes que URL externa."""
    if prenda.foto_data is not None:
        return f"/api/publico/prendas/{prenda.id}/foto"
    return prenda.foto_url


def _prenda_admin(
    prenda: Prenda, apartado: Apartado | None, cliente: Cliente | None
) -> PrendaAdmin:
    resumen = None
    if apartado is not None and cliente is not None:
        resumen = ApartadoActivoResumen(
            id=apartado.id,
            nombre_cliente=apartado.nombre_cliente,
            telefono=cliente.telefono,
            estado=apartado.estado,
            vence_en=apartado.vence_en,
            extensiones=apartado.extensiones,
            anticipo_recibido=apartado.anticipo_recibido,
        )

    return PrendaAdmin(
        id=prenda.id,
        codigo=prenda.codigo,
        nombre=prenda.nombre,
        talla=prenda.talla,
        precio=prenda.precio,
        categoria=prenda.categoria,
        sexo=prenda.sexo,
        estado=prenda.estado,
        foto_url=_foto(prenda),
        apartado=resumen,
    )


def _apartado_admin(
    apartado: Apartado, prenda: Prenda, cliente: Cliente
) -> ApartadoAdmin:
    return ApartadoAdmin(
        id=apartado.id,
        prenda_id=prenda.id,
        prenda_codigo=prenda.codigo,
        prenda_nombre=prenda.nombre,
        cliente_id=cliente.id,
        telefono=cliente.telefono,
        nombre_cliente=apartado.nombre_cliente,
        estado=apartado.estado,
        inicio=apartado.inicio,
        vence_en=apartado.vence_en,
        extensiones=apartado.extensiones,
        anticipo_recibido=apartado.anticipo_recibido,
        origen=apartado.origen,
        creado_en=apartado.creado_en,
        cerrado_en=apartado.cerrado_en,
    )


def _cliente_historial(historial: HistorialCliente) -> ClienteHistorial:
    cliente = historial.cliente
    return ClienteHistorial(
        id=cliente.id,
        telefono=cliente.telefono,
        nombre_ultimo=cliente.nombre_ultimo,
        requiere_anticipo=cliente.requiere_anticipo,
        notas=cliente.notas,
        creado_en=cliente.creado_en,
        total_apartados=historial.total_apartados,
        recogidos=historial.recogidos,
        vencidos=historial.vencidos,
        no_llegaron=historial.no_llegaron,
        alerta=historial.alerta,
        apartados=[
            ApartadoHistorial(
                id=apartado.id,
                prenda_codigo=prenda.codigo,
                prenda_nombre=prenda.nombre,
                estado=apartado.estado,
                inicio=apartado.inicio,
                vence_en=apartado.vence_en,
                anticipo_recibido=apartado.anticipo_recibido,
                creado_en=apartado.creado_en,
            )
            for apartado, prenda in historial.apartados
        ],
    )


def _cargar_apartado(
    db: Session, apartado_id: UUID
) -> tuple[Apartado, Prenda, Cliente] | None:
    fila = db.execute(
        select(Apartado, Prenda, Cliente)
        .join(Prenda, Prenda.id == Apartado.prenda_id)
        .join(Cliente, Cliente.id == Apartado.cliente_id)
        .where(Apartado.id == apartado_id)
    ).first()
    if fila is None:
        return None
    return fila[0], fila[1], fila[2]


def _error_de_apartado(error: ErrorApartado) -> HTTPException:
    if isinstance(error, (PrendaNoEncontrada, ApartadoNoEncontrado)):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(error)
        )
    if isinstance(
        error,
        (
            PrendaNoDisponible,
            ApartadoNoActivo,
            LimiteExtension,
        ),
    ):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        )
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)
    )


@router.get("/estado")
def estado(administradora: Administradora = Depends(requiere_admin)) -> dict[str, str]:
    """Confirma que la sesión es válida y devuelve el correo autenticado."""
    return {"estado": "autenticada", "correo": administradora.correo}


@router.get("/prendas", response_model=list[PrendaAdmin])
def listar_prendas(
    q: str | None = Query(default=None, max_length=80),
    estado: Literal["disponible", "apartada", "vendida"] | None = None,
    db: Session = Depends(get_db),
) -> list[PrendaAdmin]:
    """Buscador único por código o nombre, con el apartado vigente si existe."""
    consulta = (
        select(Prenda, Apartado, Cliente)
        .outerjoin(
            Apartado,
            and_(
                Apartado.prenda_id == Prenda.id,
                Apartado.estado.in_(ESTADOS_ACTIVOS),
            ),
        )
        .outerjoin(Cliente, Cliente.id == Apartado.cliente_id)
    )

    if q and q.strip():
        patron = patron_busqueda(q)
        consulta = consulta.where(
            or_(
                columna_normalizada(Prenda.codigo).like(patron, escape="\\"),
                columna_normalizada(Prenda.nombre).like(patron, escape="\\"),
            )
        )
    if estado is not None:
        consulta = consulta.where(Prenda.estado == estado)

    filas = db.execute(consulta.order_by(Prenda.codigo).limit(100)).all()
    return [
        _prenda_admin(prenda, apartado, cliente)
        for prenda, apartado, cliente in filas
    ]


@router.get("/apartados", response_model=list[ApartadoAdmin])
def listar_apartados(db: Session = Depends(get_db)) -> list[ApartadoAdmin]:
    """Apartados pendientes y confirmados, ordenados por vencimiento."""
    return [
        _apartado_admin(apartado, prenda, cliente)
        for apartado, prenda, cliente in listar_apartados_activos(db)
    ]


@router.post(
    "/apartados",
    response_model=ApartadoAdmin,
    status_code=status.HTTP_201_CREATED,
)
def crear(
    datos: ApartadoCreate, db: Session = Depends(get_db)
) -> ApartadoAdmin:
    """Crea el apartado después de confirmar por WhatsApp."""
    reglas = obtener_reglas_negocio(db)
    try:
        apartado = crear_apartado(
            db,
            prenda_id=datos.prenda_id,
            telefono=datos.telefono,
            nombre=datos.nombre,
            origen=datos.origen,
            apartado_horas=reglas.configuracion.apartado_horas,
            horario=reglas.configuracion.horario,
            anticipo_requerido_general=reglas.anticipo_requerido_general,
            anticipo_recibido=datos.anticipo_recibido,
        )
    except ErrorApartado as error:
        raise _error_de_apartado(error) from error

    prenda = db.get(Prenda, apartado.prenda_id)
    cliente = db.get(Cliente, apartado.cliente_id)
    assert prenda is not None and cliente is not None
    return _apartado_admin(apartado, prenda, cliente)


@router.post("/apartados/{apartado_id}/extender", response_model=ApartadoAdmin)
def extender(
    apartado_id: UUID, db: Session = Depends(get_db)
) -> ApartadoAdmin:
    """Suma otro plazo de apartado sin pasar el cierre permitido."""
    reglas = obtener_reglas_negocio(db)
    try:
        extender_apartado(
            db,
            apartado_id,
            apartado_horas=reglas.configuracion.apartado_horas,
            horario=reglas.configuracion.horario,
        )
    except ErrorApartado as error:
        raise _error_de_apartado(error) from error

    cargado = _cargar_apartado(db, apartado_id)
    if cargado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El apartado no existe.",
        )
    return _apartado_admin(*cargado)


@router.post(
    "/apartados/{apartado_id}/anticipo", response_model=ApartadoAdmin
)
def anticipo(
    apartado_id: UUID, db: Session = Depends(get_db)
) -> ApartadoAdmin:
    """Marca el anticipo recibido y confirma el apartado pendiente."""
    try:
        marcar_anticipo_recibido(db, apartado_id)
    except ErrorApartado as error:
        raise _error_de_apartado(error) from error

    cargado = _cargar_apartado(db, apartado_id)
    if cargado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El apartado no existe.",
        )
    return _apartado_admin(*cargado)


@router.post("/apartados/{apartado_id}/cerrar", response_model=ApartadoAdmin)
def cerrar(
    apartado_id: UUID,
    datos: CerrarApartado,
    db: Session = Depends(get_db),
) -> ApartadoAdmin:
    """Cierra como cancelado o no llegado y libera la prenda."""
    try:
        cerrar_apartado(db, apartado_id, datos.estado)
    except ErrorApartado as error:
        raise _error_de_apartado(error) from error

    cargado = _cargar_apartado(db, apartado_id)
    if cargado is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El apartado no existe.",
        )
    return _apartado_admin(*cargado)


@router.get("/clientes/{telefono}", response_model=ClienteHistorial)
def consultar_cliente(
    telefono: str, db: Session = Depends(get_db)
) -> ClienteHistorial:
    """Historial por teléfono: conteos, alerta de anticipo, notas y apartados."""
    try:
        normalizado = normalizar_telefono(telefono)
    except TelefonoInvalido as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

    cliente = obtener_cliente_por_telefono(db, normalizado)
    if cliente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No hay historial para este teléfono.",
        )

    return _cliente_historial(historial_cliente(db, cliente))


@router.patch("/clientes/{cliente_id}", response_model=ClienteHistorial)
def editar_cliente(
    cliente_id: UUID,
    datos: ClienteUpdate,
    db: Session = Depends(get_db),
) -> ClienteHistorial:
    """Marca o quita el anticipo y guarda las notas internas."""
    cliente = db.get(Cliente, cliente_id)
    if cliente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El cliente no existe.",
        )

    campos = datos.model_fields_set
    cambios: dict[str, object] = {}
    if "requiere_anticipo" in campos:
        cambios["requiere_anticipo"] = datos.requiere_anticipo
    if "notas" in campos:
        cambios["notas"] = datos.notas

    actualizar_cliente(db, cliente, **cambios)
    db.flush()
    return _cliente_historial(historial_cliente(db, cliente))


@router.delete("/clientes/{cliente_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_cliente(
    cliente_id: UUID, db: Session = Depends(get_db)
) -> Response:
    """Borra manualmente el historial del teléfono; las ventas se conservan."""
    if not borrar_cliente(db, cliente_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El cliente no existe.",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
