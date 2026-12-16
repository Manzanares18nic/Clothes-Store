import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Configuracion(Base):
    """Parámetros clave-valor editables desde el panel administrativo."""

    __tablename__ = "configuracion"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    clave: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    valor: Mapped[Any] = mapped_column(JSONB, nullable=False)
    actualizada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class ConfiguracionHistorial(Base):
    """Auditoría de cambios de configuración con fecha, valor anterior y valor nuevo."""

    __tablename__ = "configuracion_historial"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    clave: Mapped[str] = mapped_column(String(64), nullable=False)
    valor_anterior: Mapped[Any | None] = mapped_column(JSONB, nullable=True)
    valor_nuevo: Mapped[Any] = mapped_column(JSONB, nullable=False)
    cambiado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
