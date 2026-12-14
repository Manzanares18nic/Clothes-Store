import uuid

from sqlalchemy import Boolean, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Faq(Base):
    """Preguntas frecuentes visibles en acordeón cuando tienen respuesta y están activas."""

    __tablename__ = "faq"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    pregunta: Mapped[str] = mapped_column(Text, nullable=False)
    respuesta: Mapped[str] = mapped_column(Text, nullable=False, server_default="")
    orden: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    activa: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true"
    )
