"""Esquemas de configuración editable y preguntas frecuentes."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.servicios.horarios import DIAS_SEMANA

PATRON_HORA = r"^([01]\d|2[0-3]):[0-5]\d$"


class DiaHorario(BaseModel):
    """Apertura y cierre de un día de la semana."""

    abre: str = Field(pattern=PATRON_HORA)
    cierra: str = Field(pattern=PATRON_HORA)

    @model_validator(mode="after")
    def _orden_de_horas(self) -> "DiaHorario":
        if self.cierra <= self.abre:
            raise ValueError("La hora de cierre debe ser mayor que la de apertura.")
        return self


class ConfiguracionAdmin(BaseModel):
    """Todos los valores de negocio editables desde el panel."""

    apartado_horas: int = Field(gt=0, le=168)
    horario: dict[str, DiaHorario]
    anticipo_requerido_general: bool
    texto_politica_devoluciones: str = Field(max_length=2000)
    telefono_whatsapp: str = Field(pattern=r"^\d{8,15}$")
    direccion: str = Field(min_length=1, max_length=300)

    @field_validator("horario")
    @classmethod
    def _todos_los_dias(
        cls, valor: dict[str, DiaHorario]
    ) -> dict[str, DiaHorario]:
        faltantes = [dia for dia in DIAS_SEMANA if dia not in valor]
        sobrantes = [dia for dia in valor if dia not in DIAS_SEMANA]
        if faltantes or sobrantes:
            raise ValueError(
                "El horario debe incluir exactamente los siete días de la semana."
            )
        return valor

    @field_validator("direccion")
    @classmethod
    def _direccion_limpia(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("La dirección no puede estar vacía.")
        return limpio

    @field_validator("texto_politica_devoluciones")
    @classmethod
    def _politica_limpia(cls, valor: str) -> str:
        return valor.strip()


class HistorialConfiguracion(BaseModel):
    """Cambio auditado de un valor de configuración."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    clave: str
    valor_anterior: Any | None
    valor_nuevo: Any
    cambiado_en: datetime


class FaqAdmin(BaseModel):
    """Pregunta frecuente completa, incluida la que aún no tiene respuesta."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    pregunta: str
    respuesta: str
    orden: int
    activa: bool


class FaqCreate(BaseModel):
    """Nueva pregunta frecuente desde el panel."""

    pregunta: str = Field(min_length=1, max_length=500)
    respuesta: str = Field(default="", max_length=5000)
    orden: int | None = Field(default=None, ge=0)
    activa: bool = True

    @field_validator("pregunta")
    @classmethod
    def _pregunta_limpia(cls, valor: str) -> str:
        limpio = valor.strip()
        if not limpio:
            raise ValueError("La pregunta no puede estar vacía.")
        return limpio

    @field_validator("respuesta")
    @classmethod
    def _respuesta_limpia(cls, valor: str) -> str:
        return valor.strip()


class FaqUpdate(BaseModel):
    """Cambios parciales sobre una pregunta frecuente."""

    pregunta: str | None = Field(default=None, min_length=1, max_length=500)
    respuesta: str | None = Field(default=None, max_length=5000)
    orden: int | None = Field(default=None, ge=0)
    activa: bool | None = None

    @field_validator("pregunta")
    @classmethod
    def _pregunta_limpia(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpio = valor.strip()
        if not limpio:
            raise ValueError("La pregunta no puede estar vacía.")
        return limpio

    @field_validator("respuesta")
    @classmethod
    def _respuesta_limpia(cls, valor: str | None) -> str | None:
        return valor.strip() if valor is not None else None
