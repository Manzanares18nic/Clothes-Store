"""Esquemas de la API pública: catálogo, FAQ, configuración y eventos."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PrendaPublica(BaseModel):
    """Datos de una prenda visibles sin sesión. Nunca incluye datos de clientes."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    codigo: str
    nombre: str
    talla: str
    precio: int
    categoria: str
    sexo: str
    estado: Literal["disponible", "apartada"]
    foto_url: str | None


class FaqPublica(BaseModel):
    """Pregunta frecuente activa y con respuesta."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pregunta: str
    respuesta: str
    orden: int


class ConfiguracionPublica(BaseModel):
    """Datos de negocio que el catálogo necesita para funcionar."""

    telefono_whatsapp: str
    direccion: str
    horario: dict[str, dict[str, str]]
    texto_politica_devoluciones: str
    apartado_horas: int = Field(gt=0, le=168)


class EventoPublicoCreate(BaseModel):
    """Evento anónimo del catálogo. No admite teléfonos, nombres ni IP."""

    tipo: Literal["ver_prenda", "pedir_whatsapp", "faq_abierta"]
    prenda_id: UUID | None = None
    origen: Literal["wa", "qr", "directo"] = "directo"
