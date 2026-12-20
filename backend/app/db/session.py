import os
from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings

engine_kwargs: dict[str, Any] = {}
if "-pooler" in settings.database_url or os.getenv("VERCEL"):
    # PgBouncer/Neon en modo transacción no conserva prepared statements entre conexiones.
    engine_kwargs["connect_args"] = {"prepare_threshold": None}

if os.getenv("VERCEL"):
    # En serverless evita retener conexiones abiertas en instancias congeladas.
    engine_kwargs["poolclass"] = NullPool
else:
    # pool_pre_ping evita fallos cuando Neon suspende conexiones inactivas
    engine_kwargs["pool_pre_ping"] = True

engine = create_engine(settings.database_url, **engine_kwargs)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    """Provee una sesión de base de datos por petición HTTP."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
