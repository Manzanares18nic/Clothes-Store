import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Apartado(Base):
    """Reserva de una prenda creada por la administradora para un cliente."""

    __tablename__ = "apartados"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('pendiente', 'confirmada', 'recogida', 'vencida', 'cancelada', 'no_llego')",
            name="chk_apartados_estado",
        ),
        CheckConstraint("extensiones >= 0", name="chk_apartados_extensiones_no_negativas"),
        CheckConstraint(
            "origen IN ('wa', 'qr', 'directo', 'desconocido')",
            name="chk_apartados_origen",
        ),
        Index(
            "uq_apartados_prenda_activa",
            "prenda_id",
            unique=True,
            postgresql_where=text("estado IN ('pendiente', 'confirmada')"),
        ),
        Index(
            "ix_apartados_activos_vence_en",
            "vence_en",
            postgresql_where=text("estado IN ('pendiente', 'confirmada')"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    prenda_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("prendas.id", ondelete="RESTRICT"),
        nullable=False,
    )
    cliente_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clientes.id", ondelete="CASCADE"),
        nullable=False,
    )
    nombre_cliente: Mapped[str] = mapped_column(String(120), nullable=False)
    estado: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="pendiente"
    )
    inicio: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    vence_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    extensiones: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="0"
    )
    anticipo_recibido: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    origen: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="desconocido"
    )
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    cerrado_en: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
