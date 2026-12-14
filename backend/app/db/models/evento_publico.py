import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class EventoPublico(Base):
    """Eventos anónimos de interés del catálogo y FAQ (sin teléfonos, nombres ni IP)."""

    __tablename__ = "eventos_publicos"
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('ver_prenda', 'pedir_whatsapp', 'faq_abierta')",
            name="chk_eventos_publicos_tipo",
        ),
        CheckConstraint(
            "origen IN ('wa', 'qr', 'directo')",
            name="chk_eventos_publicos_origen",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tipo: Mapped[str] = mapped_column(String(30), nullable=False)
    prenda_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("prendas.id", ondelete="SET NULL"),
        nullable=True,
    )
    origen: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="directo"
    )
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
