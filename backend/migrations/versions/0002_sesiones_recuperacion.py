"""Sesiones administrativas y tokens de recuperación de contraseña.

Revision ID: 0002_sesiones_recuperacion
Revises: 0001_esquema_inicial
Create Date: 2026-12-13
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_sesiones_recuperacion"
down_revision: Union[str, None] = "0001_esquema_inicial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sesiones",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "administradora_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("administradora.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_sesiones_token_hash", "sesiones", ["token_hash"], unique=True
    )

    op.create_table(
        "recuperaciones_password",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "administradora_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("administradora.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_en", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_recuperaciones_token_hash",
        "recuperaciones_password",
        ["token_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_recuperaciones_token_hash", table_name="recuperaciones_password"
    )
    op.drop_table("recuperaciones_password")
    op.drop_index("ix_sesiones_token_hash", table_name="sesiones")
    op.drop_table("sesiones")
