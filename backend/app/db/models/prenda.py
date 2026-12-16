import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, LargeBinary, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Prenda(Base):
    """Prenda disponible, apartada o vendida en el catálogo."""

    __tablename__ = "prendas"
    __table_args__ = (
        CheckConstraint("talla IN ('S', 'M', 'L', 'XL')", name="chk_prendas_talla"),
        CheckConstraint("precio > 0", name="chk_prendas_precio_positivo"),
        CheckConstraint(
            "categoria IN ('niños', 'navideña', 'shorts', 'camisas', 'pantalones', 'vestidos', 'gorras', 'zapatos')",
            name="chk_prendas_categoria",
        ),
        CheckConstraint(
            "sexo IN ('mujer', 'hombre', 'niño', 'niña', 'unisex')",
            name="chk_prendas_sexo",
        ),
        CheckConstraint(
            "estado IN ('disponible', 'apartada', 'vendida')",
            name="chk_prendas_estado",
        ),
        Index("ix_prendas_nombre", "nombre"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    codigo: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    nombre: Mapped[str] = mapped_column(String(160), nullable=False)
    talla: Mapped[str] = mapped_column(String(10), nullable=False)
    precio: Mapped[int] = mapped_column(Integer, nullable=False)
    categoria: Mapped[str] = mapped_column(String(30), nullable=False)
    sexo: Mapped[str] = mapped_column(String(20), nullable=False)
    estado: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="disponible"
    )
    foto_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    foto_data: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    foto_mime: Mapped[str | None] = mapped_column(String(50), nullable=True)
    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    actualizada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
