"""Point d'entrée de l'API Personae."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router as health_router
from app.config import Environment, get_settings
from app.db import get_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Lire la configuration ICI fait échouer le démarrage si une variable
    # obligatoire manque (fail-fast) : l'erreur sort dans `docker logs`,
    # pas au milieu d'une requête pendant la démo.
    settings = get_settings()
    app.state.settings = settings
    yield
    await get_engine().dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    is_prod = settings.environment is Environment.PRODUCTION

    app = FastAPI(
        title="Personae API",
        version="0.1.0",
        # Documentation interactive fermée en production : elle expose la
        # cartographie complète de l'API. Ouverte en démo, c'est utile.
        docs_url=None if is_prod else "/api/docs",
        redoc_url=None,
        openapi_url=None if is_prod else "/api/openapi.json",
        lifespan=lifespan,
    )

    app.include_router(health_router, prefix="/api")
    return app


app = create_app()
