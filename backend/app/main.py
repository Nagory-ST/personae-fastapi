"""Point d'entrée de l'API Personae."""

import logging
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

from app.api.accueil import router as accueil_router
from app.api.annulations import router as annulations_router
from app.api.auth import router as auth_router
from app.api.collection import router as collection_router
from app.api.health import router as health_router
from app.api.moi import router as moi_router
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


CORPS_MAX = 64 * 1024
CORPS_MAX_AVATAR = 3 * 1024 * 1024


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

    @app.exception_handler(DBAPIError)
    async def erreur_base(request: Request, erreur: DBAPIError) -> JSONResponse:
        """Journalise une erreur de base SANS son message.

        `hide_parameters` ne suffit pas : asyncpg recopie la valeur fautive dans
        son propre message (« invalid input for query argument $1: '…' ») et
        PostgreSQL fait de même sur une violation d'unicité (« Key (email)=(…) »).
        Seuls le type et le code SQLSTATE sortent dans les logs — de quoi
        diagnostiquer, rien de personnel. Prouvé par tests/test_securite.py.
        """
        origine = erreur.orig
        logging.getLogger("personae.db").error(
            "Erreur base %s sqlstate=%s sur %s %s",
            type(origine).__name__,
            getattr(origine, "sqlstate", None),
            request.method,
            request.url.path,
        )
        return JSONResponse(
            status_code=500, content={"detail": "Une erreur est survenue."}
        )

    @app.middleware("http")
    async def limite_corps(request: Request, call_next):
        """Taille de corps bornée AVANT lecture (audit du lot U, doc 02 §… :
        64 Ko partout, 3 Mo pour l'import d'une photo ou d'une bannière). Le proxy Caddy pose la
        même limite ; celle-ci tient si l'API est jointe sans lui. Une écriture
        sans Content-Length (envoi par morceaux) est refusée : les navigateurs
        en envoient toujours un pour un corps JSON."""
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            plafond = (
                CORPS_MAX_AVATAR
                if request.url.path.endswith(("/moi/avatar/image", "/moi/banniere/image"))
                else CORPS_MAX
            )
            longueur = request.headers.get("content-length")
            if longueur is None or not longueur.isdigit():
                # DELETE sans corps : rien à borner.
                if request.method == "DELETE" and request.headers.get("transfer-encoding") is None:
                    return await call_next(request)
                return JSONResponse(status_code=411, content={"detail": "Longueur de requête requise."})
            if int(longueur) > plafond:
                return JSONResponse(status_code=413, content={"detail": "Requête trop volumineuse."})
        return await call_next(request)

    @app.middleware("http")
    async def controle_origine(request: Request, call_next):
        """Défense CSRF en profondeur (condition du ruling ADR §0.2).

        Le cookie `SameSite=Lax` bloque déjà l'envoi inter-site, mais deux
        sous-domaines d'un même domaine sont « same-site » pour le navigateur.
        Toute écriture portant un en-tête `Origin` étranger à l'hôte servi est
        donc refusée. Sans `Origin` (client non navigateur), on laisse passer :
        un tel client ne porte pas le cookie de la victime.
        """
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origine = request.headers.get("origin")
            if origine is not None and urlsplit(origine).netloc != request.headers.get(
                "host"
            ):
                return JSONResponse(
                    status_code=403, content={"detail": "Origine refusée."}
                )
        return await call_next(request)

    for routeur in (
        health_router,
        annulations_router,
        moi_router,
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
