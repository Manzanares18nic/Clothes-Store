import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Venta(Base):
    """Venta registrada al entregar una prenda; se conserva aunque se anule o purgue el cliente."""

    __tablename__ = "ventas"
    __table_args__ = (
        CheckConstraint("monto > 0", name="chk_ventas_monto_positivo"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    prenda_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("prendas.id", ondelete="RESTRICT"),
        nullable=False,
    )
    apartado_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("apartados.id", ondelete="SET NULL"),
        nullable=True,
    )
    monto: Mapped[int] = mapped_column(Integer, nullable=False)
    fecha_hora: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    anulada: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    anulada_motivo: Mapped[str | None] = mapped_column(Text, nullable=True)
