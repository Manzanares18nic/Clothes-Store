"""Esquema inicial de Pulpería Ciber Villa Holanda, configuración y FAQ iniciales.

Revision ID: 0001_esquema_inicial
Revises:
Create Date: 2026-12-13
"""

import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from app.db.defaults import DEFAULT_CONFIG, DEFAULT_FAQS

revision: str = "0001_esquema_inicial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "CREATE SEQUENCE IF NOT EXISTS prendas_codigo_seq START WITH 1 INCREMENT BY 1;"
    )

    op.create_table(
        "administradora",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("correo", sa.String(length=255), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_table(
        "prendas",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("codigo", sa.String(length=16), nullable=False, unique=True),
        sa.Column("nombre", sa.String(length=160), nullable=False),
        sa.Column("talla", sa.String(length=10), nullable=False),
        sa.Column("precio", sa.Integer(), nullable=False),
        sa.Column("categoria", sa.String(length=30), nullable=False),
        sa.Column("sexo", sa.String(length=20), nullable=False),
        sa.Column(
            "estado",
            sa.String(length=20),
            server_default=sa.text("'disponible'"),
            nullable=False,
        ),
        sa.Column("foto_url", sa.String(length=500), nullable=True),
        sa.Column("foto_data", sa.LargeBinary(), nullable=True),
        sa.Column("foto_mime", sa.String(length=50), nullable=True),
        sa.Column(
            "creada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "actualizada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("talla IN ('S', 'M', 'L', 'XL')", name="chk_prendas_talla"),
        sa.CheckConstraint("precio > 0", name="chk_prendas_precio_positivo"),
        sa.CheckConstraint(
            "categoria IN ('niños', 'navideña', 'shorts', 'camisas', 'pantalones', 'vestidos', 'gorras', 'zapatos')",
            name="chk_prendas_categoria",
        ),
        sa.CheckConstraint(
            "sexo IN ('mujer', 'hombre', 'niño', 'niña', 'unisex')",
            name="chk_prendas_sexo",
        ),
        sa.CheckConstraint(
            "estado IN ('disponible', 'apartada', 'vendida')",
            name="chk_prendas_estado",
        ),
    )
    op.create_index("ix_prendas_nombre", "prendas", ["nombre"])

    op.create_table(
        "clientes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("telefono", sa.String(length=8), nullable=False, unique=True),
        sa.Column("nombre_ultimo", sa.String(length=120), nullable=False),
        sa.Column(
            "requiere_anticipo",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "telefono ~ '^[0-9]{8}$'", name="chk_clientes_telefono_8_digitos"
        ),
    )

    op.create_table(
        "apartados",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "prenda_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("prendas.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "cliente_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clientes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("nombre_cliente", sa.String(length=120), nullable=False),
        sa.Column(
            "estado",
            sa.String(length=20),
            server_default=sa.text("'pendiente'"),
            nullable=False,
        ),
        sa.Column("inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("vence_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "extensiones", sa.Integer(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column(
            "anticipo_recibido",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "origen",
            sa.String(length=20),
            server_default=sa.text("'desconocido'"),
            nullable=False,
        ),
        sa.Column(
            "creado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("cerrado_en", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'confirmada', 'recogida', 'vencida', 'cancelada', 'no_llego')",
            name="chk_apartados_estado",
        ),
        sa.CheckConstraint(
            "extensiones >= 0", name="chk_apartados_extensiones_no_negativas"
        ),
        sa.CheckConstraint(
            "origen IN ('wa', 'qr', 'directo', 'desconocido')",
            name="chk_apartados_origen",
        ),
    )
    op.create_index(
        "uq_apartados_prenda_activa",
        "apartados",
        ["prenda_id"],
        unique=True,
        postgresql_where=sa.text("estado IN ('pendiente', 'confirmada')"),
    )
    op.create_index(
        "ix_apartados_activos_vence_en",
        "apartados",
        ["vence_en"],
        postgresql_where=sa.text("estado IN ('pendiente', 'confirmada')"),
    )

    op.create_table(
        "ventas",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "prenda_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("prendas.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "apartado_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("apartados.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("monto", sa.Integer(), nullable=False),
        sa.Column(
            "fecha_hora",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "anulada", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("anulada_motivo", sa.Text(), nullable=True),
        sa.CheckConstraint("monto > 0", name="chk_ventas_monto_positivo"),
    )

    op.create_table(
        "eventos_publicos",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("tipo", sa.String(length=30), nullable=False),
        sa.Column(
            "prenda_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("prendas.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "origen",
            sa.String(length=20),
            server_default=sa.text("'directo'"),
            nullable=False,
        ),
        sa.Column(
            "fecha_hora",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "tipo IN ('ver_prenda', 'pedir_whatsapp', 'faq_abierta')",
            name="chk_eventos_publicos_tipo",
        ),
        sa.CheckConstraint(
            "origen IN ('wa', 'qr', 'directo')",
            name="chk_eventos_publicos_origen",
        ),
    )

    op.create_table(
        "configuracion",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("clave", sa.String(length=64), nullable=False, unique=True),
        sa.Column("valor", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "actualizada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_table(
        "configuracion_historial",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("clave", sa.String(length=64), nullable=False),
        sa.Column(
            "valor_anterior", postgresql.JSONB(astext_type=sa.Text()), nullable=True
        ),
        sa.Column("valor_nuevo", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "cambiado_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.create_table(
        "faq",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("pregunta", sa.Text(), nullable=False),
        sa.Column(
            "respuesta", sa.Text(), server_default=sa.text("''"), nullable=False
        ),
        sa.Column("orden", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "activa", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
    )

    config_table = sa.table(
        "configuracion",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("clave", sa.String),
        sa.column("valor", postgresql.JSONB),
    )
    op.bulk_insert(
        config_table,
        [
            {
                "id": uuid.uuid5(uuid.NAMESPACE_DNS, f"cvh-config-{clave}"),
                "clave": clave,
                "valor": valor,
            }
            for clave, valor in DEFAULT_CONFIG.items()
        ],
    )

    faq_table = sa.table(
        "faq",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("pregunta", sa.Text),
        sa.column("respuesta", sa.Text),
        sa.column("orden", sa.Integer),
        sa.column("activa", sa.Boolean),
    )
    op.bulk_insert(
        faq_table,
        [
            {
                "id": uuid.UUID(item["id"]),
                "pregunta": item["pregunta"],
                "respuesta": item["respuesta"],
                "orden": item["orden"],
                "activa": item["activa"],
            }
            for item in DEFAULT_FAQS
        ],
    )


def downgrade() -> None:
    op.drop_table("faq")
    op.drop_table("configuracion_historial")
    op.drop_table("configuracion")
    op.drop_table("eventos_publicos")
    op.drop_table("ventas")
    op.drop_index("ix_apartados_activos_vence_en", table_name="apartados")
    op.drop_index("uq_apartados_prenda_activa", table_name="apartados")
    op.drop_table("apartados")
    op.drop_table("clientes")
    op.drop_index("ix_prendas_nombre", table_name="prendas")
    op.drop_table("prendas")
    op.drop_table("administradora")
    op.execute("DROP SEQUENCE IF EXISTS prendas_codigo_seq;")
