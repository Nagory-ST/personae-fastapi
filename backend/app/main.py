"""Point d'entrée de l'API Personae."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.accueil import router as accueil_router
from app.api.auth import router as auth_router
from app.api.collection import router as collection_router
from app.api.health import router as health_router
from app.api.persons import router as persons_router
from app.api.reviews import router as reviews_router
from app.api.search import router as search_router
from app.api.works import router as works_router
from app.config import get_settings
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

    app = FastAPI(
        title="Personae API",
        version="0.1.0",
        # Documentation interactive fermée dès que le service est exposé : elle
        # livre la cartographie complète de l'API à quiconque tombe dessus.
        # Ouverte sur la boucle locale, où elle est utile.
        docs_url=None if settings.is_exposed else "/api/docs",
        redoc_url=None,
        openapi_url=None if settings.is_exposed else "/api/openapi.json",
        lifespan=lifespan,
    )

    for routeur in (
        health_router,
        auth_router,
        accueil_router,
        works_router,
        persons_router,
        search_router,
        reviews_router,
        collection_router,
    ):
        app.include_router(routeur, prefix="/api")
    return app


app = create_app()
