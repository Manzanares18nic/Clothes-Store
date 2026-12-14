"""Esquemas de entrada y salida para autenticación."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.servicios.seguridad import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH


def _normalizar_correo(valor: str) -> str:
    correo = valor.strip().lower()
    if len(correo) > 255 or correo.count("@") != 1:
        raise ValueError("Ingresá un correo válido.")
    local, dominio = correo.split("@", 1)
    if not local or "." not in dominio or dominio.startswith(".") or dominio.endswith("."):
        raise ValueError("Ingresá un correo válido.")
    return correo


class LoginRequest(BaseModel):
    """Credenciales de la única cuenta administradora."""

    correo: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)

    @field_validator("correo")
    @classmethod
    def validar_correo(cls, valor: str) -> str:
        return _normalizar_correo(valor)


class RecuperarRequest(BaseModel):
    """Correo al que se enviará el enlace de recuperación."""

    correo: str = Field(min_length=3, max_length=255)

    @field_validator("correo")
    @classmethod
    def validar_correo(cls, valor: str) -> str:
        return _normalizar_correo(valor)


class RestablecerRequest(BaseModel):
    """Token de un solo uso y contraseña nueva."""

    token: str = Field(min_length=16, max_length=200)
    password: str = Field(
        min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )


class SesionResponse(BaseModel):
    """Datos mínimos de la sesión activa."""

    correo: str


class MensajeResponse(BaseModel):
    """Respuesta genérica que no revela información sensible."""

    mensaje: str
