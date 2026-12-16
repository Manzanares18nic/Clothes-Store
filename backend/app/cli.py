"""Comandos de administración de la cuenta única del sistema.

Uso:
    python -m app.cli crear-admin --correo admin@ejemplo.com
    python -m app.cli cambiar-password --correo admin@ejemplo.com
"""

from __future__ import annotations

import argparse
import getpass
import sys

from sqlalchemy import select

from app.db.models.administradora import Administradora
from app.db.session import SessionLocal
from app.servicios.seguridad import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    hash_password,
)


def _pedir_password() -> str:
    password = getpass.getpass("Contraseña nueva: ")
    if not (PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH):
        raise SystemExit(
            f"La contraseña debe tener entre {PASSWORD_MIN_LENGTH} y "
            f"{PASSWORD_MAX_LENGTH} caracteres."
        )
    if password != getpass.getpass("Repetí la contraseña: "):
        raise SystemExit("Las contraseñas no coinciden.")
    return password


def crear_admin(correo: str) -> None:
    correo = correo.strip().lower()
    with SessionLocal() as db:
        existente = db.scalar(
            select(Administradora).where(Administradora.correo == correo)
        )
        if existente is not None:
            raise SystemExit(f"Ya existe una cuenta con el correo {correo}.")

        db.add(
            Administradora(
                correo=correo,
                password_hash=hash_password(_pedir_password()),
            )
        )
        db.commit()
    print(f"Cuenta administradora creada: {correo}")


def cambiar_password(correo: str) -> None:
    correo = correo.strip().lower()
    with SessionLocal() as db:
        administradora = db.scalar(
            select(Administradora).where(Administradora.correo == correo)
        )
        if administradora is None:
            raise SystemExit(f"No existe una cuenta con el correo {correo}.")

        administradora.password_hash = hash_password(_pedir_password())
        db.commit()
    print(f"Contraseña actualizada para: {correo}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Administración de la cuenta única de Pulpería Ciber Villa Holanda"
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    crear = sub.add_parser("crear-admin", help="Crea la cuenta administradora")
    crear.add_argument("--correo", required=True)

    cambiar = sub.add_parser(
        "cambiar-password", help="Cambia la contraseña de una cuenta existente"
    )
    cambiar.add_argument("--correo", required=True)

    args = parser.parse_args(argv)

    if args.comando == "crear-admin":
        crear_admin(args.correo)
    elif args.comando == "cambiar-password":
        cambiar_password(args.correo)
    else:  # pragma: no cover - argparse impide llegar acá
        parser.print_help()
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
