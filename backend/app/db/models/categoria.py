from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Categoria(Base):
    """Categoría de prendas administrable."""

    __tablename__ = "categorias"

    nombre: Mapped[str] = mapped_column(String(40), primary_key=True)
    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
