"""Categorías editables y fecha de inicio de uso de la aplicación.

Revision ID: 0004_categorias_inicio_uso
Revises: 0003_indices_metricas
Create Date: 2026-12-15
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_categorias_inicio_uso"
down_revision: Union[str, None] = "0003_indices_metricas"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CATEGORIAS_INICIALES = (
    "niños",
    "navideña",
    "shorts",
    "camisas",
    "pantalones",
    "vestidos",
    "gorras",
    "zapatos",
)


def upgrade() -> None:
    op.create_table(
        "categorias",
        sa.Column("nombre", sa.String(length=40), primary_key=True),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    valores = ", ".join(f"('{nombre}')" for nombre in CATEGORIAS_INICIALES)
    op.execute(
        "INSERT INTO categorias (nombre) "
        f"SELECT DISTINCT categoria FROM prendas UNION SELECT nombre FROM "
        f"(VALUES {valores}) AS iniciales(nombre) "
        "ON CONFLICT (nombre) DO NOTHING"
    )
    op.drop_constraint("chk_prendas_categoria", "prendas", type_="check")
    op.create_foreign_key(
        "fk_prendas_categoria",
        "prendas",
        "categorias",
        ["categoria"],
        ["nombre"],
        ondelete="RESTRICT",
    )
    op.execute(
        """
        INSERT INTO configuracion (id, clave, valor, actualizada_en)
        VALUES (
            gen_random_uuid(),
            'fecha_inicio_uso',
            to_jsonb(timezone('America/Managua', now())::date::text),
            now()
        )
        ON CONFLICT (clave) DO NOTHING
        """
    )
    op.execute(
        "UPDATE faq SET activa = false "
        "WHERE pregunta = '¿Puedo devolver una prenda?'"
    )


def downgrade() -> None:
    op.execute("DELETE FROM configuracion WHERE clave = 'fecha_inicio_uso'")
    op.drop_constraint("fk_prendas_categoria", "prendas", type_="foreignkey")
    op.drop_table("categorias")
    op.create_check_constraint(
        "chk_prendas_categoria",
        "prendas",
        "categoria IN ('niños', 'navideña', 'shorts', 'camisas', "
        "'pantalones', 'vestidos', 'gorras', 'zapatos')",
    )
