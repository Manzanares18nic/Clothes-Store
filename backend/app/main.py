from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings


def create_app() -> FastAPI:
    """Construye y configura la instancia principal de FastAPI."""
    app = FastAPI(title="Pulpería Ciber Villa Holanda API", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health", tags=["sistema"])
    def health() -> dict[str, str]:
        """Verifica que la API está en ejecución."""
        return {"status": "ok"}

    return app


app = create_app()
