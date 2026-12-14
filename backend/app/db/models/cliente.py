import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Cliente(Base):
    """Historial y marca de anticipo por número de teléfono de 8 dígitos."""

    __tablename__ = "clientes"
    __table_args__ = (
        CheckConstraint("telefono ~ '^[0-9]{8}$'", name="chk_clientes_telefono_8_digitos"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    telefono: Mapped[str] = mapped_column(String(8), unique=True, nullable=False)
    nombre_ultimo: Mapped[str] = mapped_column(String(120), nullable=False)
    requiere_anticipo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
