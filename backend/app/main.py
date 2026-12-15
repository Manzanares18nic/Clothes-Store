from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api import admin, auth, configuracion, publico, ventas
from app.config import settings
from app.limite import limiter


def create_app() -> FastAPI:
    """Construye y configura la instancia principal de FastAPI."""
    app = FastAPI(title="Pulpería Ciber Villa Holanda API", version="0.1.0")

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(admin.router)
    app.include_router(ventas.router)
    app.include_router(configuracion.router)
    app.include_router(publico.router)

    @app.get("/api/health", tags=["sistema"])
    def health() -> dict[str, str]:
        """Verifica que la API está en ejecución."""
        return {"status": "ok"}

    return app


app = create_app()
