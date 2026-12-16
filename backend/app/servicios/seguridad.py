"""Utilidades de contraseñas, tokens y sesiones de la administradora."""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models.administradora import Administradora
from app.db.models.recuperacion_password import RecuperacionPassword
from app.db.models.sesion import Sesion

_hasher = PasswordHasher()

# Hash fijo usado para verificar incluso cuando el correo no existe, de modo que
# el tiempo de respuesta no revele si una cuenta está registrada.
_DUMMY_HASH = (
    "$argon2id$v=19$m=65536,t=3,p=4$gVzk7JXg/88YkPik5yzX/A"
    "$hg/JM/AQeoai6aIQ7lui67POIRM6wIWowHyCR5eI7rU"
)

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def hash_password(password: str) -> str:
    """Devuelve el hash Argon2id de una contraseña."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Compara una contraseña con su hash sin lanzar excepciones."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_password_timing_safe(password: str) -> None:
    """Consume el mismo tiempo que una verificación real cuando no hay cuenta."""
    try:
        _hasher.verify(_DUMMY_HASH, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        pass


def password_requiere_rehash(password_hash: str) -> bool:
    """Indica si un hash fue creado con parámetros distintos a los actuales."""
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return False


def ahora() -> datetime:
    """Fecha y hora actual en UTC con zona horaria."""
    return datetime.now(timezone.utc)


def generar_token() -> str:
    """Genera un token opaco de alta entropía para cookies o enlaces."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Guarda solo el hash SHA-256 del token, nunca el token en claro."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def crear_sesion(db: Session, administradora: Administradora) -> str:
    """Crea una sesión de 30 días y devuelve el token que va en la cookie."""
    token = generar_token()
    db.add(
        Sesion(
            administradora_id=administradora.id,
            token_hash=hash_token(token),
            expira_en=ahora() + timedelta(days=settings.session_days),
        )
    )
    db.commit()
    return token


def obtener_sesion_valida(db: Session, token: str | None) -> Sesion | None:
    """Devuelve la sesión si existe, no venció y su token coincide."""
    if not token:
        return None
    return db.scalar(
        select(Sesion).where(
            Sesion.token_hash == hash_token(token),
            Sesion.expira_en > ahora(),
        )
    )


def cerrar_sesion(db: Session, token: str | None) -> None:
    """Elimina del backend la sesión asociada al token entregado."""
    if not token:
        return
    db.execute(delete(Sesion).where(Sesion.token_hash == hash_token(token)))
    db.commit()


def crear_token_recuperacion(
    db: Session, administradora: Administradora
) -> str:
    """Crea un token de recuperación de un solo uso con vencimiento corto."""
    token = generar_token()
    db.execute(
        delete(RecuperacionPassword).where(
            RecuperacionPassword.administradora_id == administradora.id,
            RecuperacionPassword.usado_en.is_(None),
        )
    )
    solicitud = RecuperacionPassword(
        administradora_id=administradora.id,
        token_hash=hash_token(token),
        expira_en=ahora() + timedelta(minutes=settings.recovery_token_minutes),
    )
    db.add(solicitud)
    db.commit()
    return token


def obtener_recuperacion_valida(
    db: Session, token: str
) -> RecuperacionPassword | None:
    """Devuelve un token de recuperación vigente y sin usar."""
    if not token:
        return None
    return db.scalar(
        select(RecuperacionPassword).where(
            RecuperacionPassword.token_hash == hash_token(token),
            RecuperacionPassword.usado_en.is_(None),
            RecuperacionPassword.expira_en > ahora(),
        )
    )


def restablecer_password(
    db: Session, solicitud: RecuperacionPassword, nueva_password: str
) -> None:
    """Cambia la contraseña, marca el token como usado y cierra todas las sesiones."""
    administradora = db.get(Administradora, solicitud.administradora_id)
    if administradora is None:
        raise ValueError("La cuenta asociada al token ya no existe.")

    administradora.password_hash = hash_password(nueva_password)
    solicitud.usado_en = ahora()
    db.execute(
        delete(Sesion).where(Sesion.administradora_id == administradora.id)
    )
    db.commit()
