"""Búsqueda de texto sin distinguir mayúsculas ni tildes."""

from __future__ import annotations

from sqlalchemy import ColumnElement, func

_ACENTOS = "áéíóúüñ"
_SIN_ACENTOS = "aeiouun"


def normalizar_texto(texto: str) -> str:
    """Minúsculas y sin tildes, para comparar nombres y códigos."""
    return texto.strip().lower().translate(str.maketrans(_ACENTOS, _SIN_ACENTOS))


def columna_normalizada(columna: ColumnElement[str]) -> ColumnElement[str]:
    """Expresión SQL equivalente a normalizar_texto sobre una columna."""
    return func.translate(func.lower(columna), _ACENTOS, _SIN_ACENTOS)


def patron_busqueda(texto: str) -> str:
    """Patrón LIKE escapado para buscar coincidencias parciales."""
    limpio = normalizar_texto(texto)
    escapado = limpio.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escapado}%"
