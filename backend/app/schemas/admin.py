"""Esquemas del panel administrativo: prendas, apartados y clientes."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.servicios.clientes import normalizar_telefono


def _nombre_sin_numeros(valor: str) -> str:
    limpio = valor.strip()
    if not limpio:
        raise ValueError("El nombre no puede estar vacío.")
    if any(caracter.isdigit() for caracter in limpio):
        raise ValueError("El nombre no puede contener números.")
    return limpio


class ApartadoActivoResumen(BaseModel):
    """Datos mínimos del apartado vigente que se muestran junto a la prenda."""

    id: UUID
    nombre_cliente: str
    telefono: str
    estado: str
    vence_en: datetime
    extensiones: int
    anticipo_recibido: bool


class PrendaAdmin(BaseModel):
    """Prenda vista desde el panel, con su apartado vigente si existe."""

    id: UUID
    codigo: str
    nombre: str
    talla: str
    precio: int
    categoria: str
    sexo: str
    estado: str
    foto_url: str | None
    apartado: ApartadoActivoResumen | None = None


class PrendaCreate(BaseModel):
    """Datos de una prenda nueva enviados desde el panel."""

    nombre: str = Field(min_length=1, max_length=160)
    talla: Literal["S", "M", "L", "XL"]
    precio: int = Field(gt=0, le=1_000_000)
    categoria: str = Field(min_length=1, max_length=40)
    sexo: Literal["mujer", "hombre", "niño", "niña", "unisex"]

    @field_validator("nombre")
    @classmethod
    def _nombre_limpio(cls, valor: str) -> str:
        return _nombre_sin_numeros(valor)

    @field_validator("categoria")
    @classmethod
    def _categoria_limpia(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("La categoría no puede estar vacía.")
        return limpio


class PrendaUpdate(BaseModel):
    """Campos editables de una prenda existente."""

    nombre: str = Field(min_length=1, max_length=160)
    talla: Literal["S", "M", "L", "XL"]
    precio: int = Field(gt=0, le=1_000_000)
    categoria: str = Field(min_length=1, max_length=40)
    sexo: Literal["mujer", "hombre", "niño", "niña", "unisex"]

    @field_validator("nombre", "categoria")
    @classmethod
    def _texto_limpio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("Este campo no puede estar vacío.")
        return limpio

    @field_validator("nombre")
    @classmethod
    def _nombre_sin_digitos(cls, valor: str) -> str:
        return _nombre_sin_numeros(valor)


class CategoriaCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=40)

    @field_validator("nombre")
    @classmethod
    def _nombre_limpio(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("La categoría no puede estar vacía.")
        return limpio


class CategoriaAdmin(BaseModel):
    nombre: str


class ClienteLista(BaseModel):
    id: UUID
    telefono: str
    nombre_ultimo: str
    requiere_anticipo: bool


class ClienteCreate(BaseModel):
    telefono: str = Field(min_length=8, max_length=8, pattern=r"^[0-9]{8}$")
    nombre: str = Field(min_length=1, max_length=120)

    @field_validator("telefono")
    @classmethod
    def _telefono_valido(cls, valor: str) -> str:
        return normalizar_telefono(valor)

    @field_validator("nombre")
    @classmethod
    def _nombre_limpio(cls, valor: str) -> str:
        return _nombre_sin_numeros(valor)


class ApartadoAdmin(BaseModel):
    """Apartado con los datos que necesita la administradora."""

    id: UUID
    prenda_id: UUID
    prenda_codigo: str
    prenda_nombre: str
    cliente_id: UUID
    telefono: str
    nombre_cliente: str
    estado: str
    inicio: datetime
    vence_en: datetime
    extensiones: int
    anticipo_recibido: bool
    origen: str
    creado_en: datetime
    cerrado_en: datetime | None


class ApartadoCreate(BaseModel):
    """Datos que ingresa la administradora después de confirmar por WhatsApp."""

    prenda_id: UUID
    telefono: str = Field(min_length=8, max_length=8, pattern=r"^[0-9]{8}$")
    nombre: str = Field(min_length=1, max_length=120)
    origen: Literal["wa", "qr", "directo", "desconocido"] = "wa"
    anticipo_recibido: bool = False

    @field_validator("telefono")
    @classmethod
    def _telefono_valido(cls, valor: str) -> str:
        return normalizar_telefono(valor)

    @field_validator("nombre")
    @classmethod
    def _nombre_limpio(cls, valor: str) -> str:
        return _nombre_sin_numeros(valor)


class CerrarApartado(BaseModel):
    """Cierre manual de un apartado que no terminó en venta."""

    estado: Literal["cancelada", "no_llego"]


class ApartadoHistorial(BaseModel):
    """Fila del historial de apartados de un cliente."""

    id: UUID
    prenda_codigo: str
    prenda_nombre: str
    estado: str
    inicio: datetime
    vence_en: datetime
    anticipo_recibido: bool
    creado_en: datetime


class ClienteResumen(BaseModel):
    """Ficha interna del cliente, solo visible con sesión administrativa."""

    id: UUID
    telefono: str
    nombre_ultimo: str
    requiere_anticipo: bool
    notas: str | None
    creado_en: datetime


class ClienteHistorial(ClienteResumen):
    """Resumen de comportamiento y apartados recientes."""

    total_apartados: int
    recogidos: int
    vencidos: int
    no_llegaron: int
    alerta: str | None
    apartados: list[ApartadoHistorial]


class ClienteUpdate(BaseModel):
    """Cambios manuales sobre la marca de anticipo y las notas."""

    requiere_anticipo: bool | None = None
    notas: str | None = None


class MensajeResponse(BaseModel):
    """Respuesta simple para acciones sin contenido adicional."""

    mensaje: str
