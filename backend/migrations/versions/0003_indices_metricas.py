"""Índices para ventas, eventos y auditoría de configuración.

Revision ID: 0003_indices_metricas
Revises: 0002_sesiones_recuperacion
Create Date: 2026-12-15
"""

from typing import Sequence, Union

from alembic import op

revision: str = "0003_indices_metricas"
down_revision: Union[str, None] = "0002_sesiones_recuperacion"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_ventas_fecha_hora", "ventas", ["fecha_hora"], unique=False
    )
    op.create_index(
        "ix_ventas_prenda_id", "ventas", ["prenda_id"], unique=False
    )
    op.create_index(
        "ix_eventos_publicos_tipo_fecha",
        "eventos_publicos",
        ["tipo", "fecha_hora"],
        unique=False,
    )
    op.create_index(
        "ix_configuracion_historial_clave_fecha",
        "configuracion_historial",
        ["clave", "cambiado_en"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_configuracion_historial_clave_fecha",
        table_name="configuracion_historial",
    )
    op.drop_index("ix_eventos_publicos_tipo_fecha", table_name="eventos_publicos")
    op.drop_index("ix_ventas_prenda_id", table_name="ventas")
    op.drop_index("ix_ventas_fecha_hora", table_name="ventas")
