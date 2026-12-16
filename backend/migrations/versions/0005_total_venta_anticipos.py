"""Guarda el precio total de cada venta para representar anticipos.

Revision ID: 0005_total_venta_anticipos
Revises: 0004_categorias_inicio_uso
Create Date: 2026-12-16
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_total_venta_anticipos"
down_revision: Union[str, None] = "0004_categorias_inicio_uso"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "ventas",
        sa.Column("monto_total", sa.Integer(), nullable=True),
    )
    op.execute("UPDATE ventas SET monto_total = monto")
    op.alter_column("ventas", "monto_total", nullable=False)
    op.create_check_constraint(
        "chk_ventas_monto_total",
        "ventas",
        "monto_total >= monto AND monto_total > 0",
    )


def downgrade() -> None:
    op.drop_constraint("chk_ventas_monto_total", "ventas", type_="check")
    op.drop_column("ventas", "monto_total")
