from sqlalchemy import UniqueConstraint

from app.db.base import Base
from app.db.defaults import DEFAULT_CONFIG, DEFAULT_FAQS
from app.db.models import Apartado, Cliente, Prenda, Venta


def test_default_config_values() -> None:
    """Verifica los valores iniciales de respaldo de configuración."""
    assert DEFAULT_CONFIG["apartado_horas"] == 4
    assert DEFAULT_CONFIG["anticipo_requerido_general"] is False
    assert DEFAULT_CONFIG["telefono_whatsapp"] == "50586352230"
    assert DEFAULT_CONFIG["horario"]["lunes"] == {"abre": "08:00", "cierra": "21:30"}
    assert DEFAULT_CONFIG["horario"]["domingo"] == {"abre": "10:00", "cierra": "21:00"}


def test_default_faqs_count_and_non_empty() -> None:
    """La política de devoluciones se conserva, pero no se publica como FAQ."""
    assert len(DEFAULT_FAQS) == 9
    assert [faq["orden"] for faq in DEFAULT_FAQS] == list(range(1, 10))
    assert all(faq["pregunta"].strip() and faq["respuesta"].strip() for faq in DEFAULT_FAQS)
    devoluciones = next(
        faq for faq in DEFAULT_FAQS if faq["pregunta"] == "¿Puedo devolver una prenda?"
    )
    assert devoluciones["activa"] is False


def test_metadata_tables_and_cascades() -> None:
    """Verifica tablas registradas, restricciones clave y cascadas de borrado."""
    expected = {
        "administradora",
        "prendas",
        "clientes",
        "apartados",
        "ventas",
        "eventos_publicos",
        "configuracion",
        "configuracion_historial",
        "faq",
        "categorias",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))

    cliente_fks = list(Apartado.__table__.c.cliente_id.foreign_keys)
    assert len(cliente_fks) == 1
    assert cliente_fks[0].ondelete == "CASCADE"

    apartado_fks = list(Venta.__table__.c.apartado_id.foreign_keys)
    assert len(apartado_fks) == 1
    assert apartado_fks[0].ondelete == "SET NULL"

    index_names = {idx.name for idx in Apartado.__table__.indexes}
    assert "uq_apartados_prenda_activa" in index_names
    assert "ix_apartados_activos_vence_en" in index_names

    prenda_uniques = {
        col.name
        for c in Prenda.__table__.constraints
        if isinstance(c, UniqueConstraint)
        for col in c.columns
    }
    assert "codigo" in prenda_uniques
    assert Cliente.__table__.c.telefono.unique is True
