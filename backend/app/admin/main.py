"""Point d'entrée de l'API de la console (processus ``admin-api``)."""

from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import DBAPIError

from app.admin.auth import Admin, Session
from app.admin.auth import router as auth_router
from app.admin.commun import Jour
from app.admin.comptes import router as comptes_router
from app.admin.config import get_reglages
from app.admin.createurs import router as createurs_router
from app.admin.db import get_moteur, nouvelle_session
from app.admin.oeuvres import purger
from app.admin.oeuvres import router as oeuvres_router
from app.admin.organisation import router as organisation_router
from app.admin.personnes import router as personnes_router
from app.admin.rangement import router as rangement_router
from app.admin.tableau import router as tableau_router
from app.core.exploitation import Exploitation
from app.core.http import erreur_base
from app.core.schema import revision_attendue
from app.models import AdminAccount, AdminActionLog, ErreurApp, Review
from app.schemas.common import Base

CORPS_MAX = 64 * 1024
PAR_PAGE = 25
GARDE_ERREURS = 30  # jours

router = APIRouter()


class ActionOut(Base):
    id: uuid.UUID
    moment: datetime
    acteur: str
    action: str
    cible: str | None
    cible_type: str
    cible_id: uuid.UUID
    # Auteur de l'avis concerné, pour ouvrir sa fiche. Jamais son nom.
    cible_compte: uuid.UUID | None
    motif: str | None


class ActeurOut(Base):
    id: uuid.UUID
    nom: str


class JournalOut(Base):
    items: list[ActionOut]
    total: int
    admins: list[ActeurOut]


@router.get("/health")
async def sante(response: Response, session: Session) -> dict:
    try:
        en_base = (
            await session.execute(text("SELECT version_num FROM alembic_version"))
        ).scalar_one_or_none()
    except DBAPIError:
        en_base = None
    sain = en_base == revision_attendue()
    if not sain:
        response.status_code = 503
    return {"service": "personae-admin", "status": "ok" if sain else "degraded"}


# Une action se range d'après ce qu'elle touche.
CATEGORIES = {
    "securite": ("admin_account",),
    "communaute": ("app_user", "review"),
    "catalogue": ("work", "person", "genre", "theme", "import_run"),
    "equipe": ("equipe_projet", "equipe_lot", "equipe_tache", "equipe_note"),
}


@router.get("/journal", response_model=JournalOut)
async def journal(
    session: Session,
    _: Admin,
    acteur: uuid.UUID | None = None,
    automatique: bool = False,
    categorie: Literal["securite", "communaute", "catalogue", "equipe"] | None = None,
    du: Jour | None = None,
    au: Jour | None = None,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> JournalOut:
    conditions = []
    if automatique:
        conditions.append(AdminActionLog.actor_id.is_(None))
    elif acteur:
        conditions.append(AdminActionLog.actor_id == acteur)
    if categorie:
        conditions.append(AdminActionLog.target_type.in_(CATEGORIES[categorie]))
    # Jours de France : « le 28 » n'est pas le 28 à Londres.
    jour = func.date(func.timezone("Europe/Paris", AdminActionLog.created_at))
    if du:
        conditions.append(jour >= du)
    if au:
        conditions.append(jour <= au)
    total = await session.scalar(
        select(func.count(AdminActionLog.id)).where(*conditions)
    )
    lignes = await session.execute(
        select(AdminActionLog, AdminAccount.nom, Review.user_id)
        .outerjoin(AdminAccount, AdminAccount.id == AdminActionLog.actor_id)
        .outerjoin(
            Review,
            (AdminActionLog.target_type == "review")
            & (Review.id == AdminActionLog.target_id),
        )
        .where(*conditions)
        .order_by(AdminActionLog.created_at.desc(), AdminActionLog.id)
        .limit(PAR_PAGE)
        .offset((page - 1) * PAR_PAGE)
    )
    admins = await session.execute(
        select(AdminAccount.id, AdminAccount.nom).order_by(AdminAccount.nom)
    )
    return JournalOut(
        total=total,
        admins=[ActeurOut(id=i, nom=nom) for i, nom in admins],
        items=[
            ActionOut(
                id=a.id,
                moment=a.created_at,
                acteur=nom or "Automatique",
                action=a.action_code,
                cible=a.target_label,
                cible_type=a.target_type,
                cible_id=a.target_id,
                cible_compte=auteur,
                motif=a.motive,
            )
            for a, nom, auteur in lignes
        ],
    )


async def _purge_horaire(exploitation: Exploitation) -> None:
    while True:
        try:
            async with nouvelle_session() as session:
                await purger(session)
                await session.execute(
                    delete(ErreurApp).where(
                        ErreurApp.jour < func.current_date() - GARDE_ERREURS
                    )
                )
                await session.commit()
            await exploitation.battre(purge=True)
        except Exception as erreur:  # noqa: BLE001 — base coupée : on réessaie plus tard
            logging.getLogger("personae.admin").error(
                "Purge de la corbeille impossible : %s", type(erreur).__name__
            )
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_reglages()  # refuse de démarrer si un secret manque
    tache = asyncio.create_task(_purge_horaire(app.state.exploitation))
    async with app.state.exploitation.en_marche():
        yield
    tache.cancel()
    await get_moteur().dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Personae — administration",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.add_exception_handler(DBAPIError, erreur_base)
    Exploitation("personae-admin", get_moteur).brancher(app)

    @app.exception_handler(RequestValidationError)
    async def saisie_refusee(_: Request, e: RequestValidationError) -> JSONResponse:
        # Sans la valeur reçue, que FastAPI renvoie d'habitude : elle peut être un
        # mot de passe, ou un texte impossible à renvoyer.
        detail = [{"type": d["type"], "msg": d["msg"]} for d in e.errors()]
        return JSONResponse(status_code=422, content={"detail": detail})

    @app.middleware("http")
    async def gardes(request: Request, call_next):
        """Origine OBLIGATOIRE sur toute écriture (l'API publique, elle, tolère
        son absence), corps borné, réponses jamais mises en cache."""
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origine = request.headers.get("origin")
            if not origine or urlsplit(origine).netloc != request.headers.get("host"):
                return JSONResponse(
                    status_code=403, content={"detail": "Origine refusée."}
                )
            longueur = request.headers.get("content-length", "")
            if not (longueur.isascii() and longueur.isdigit()):
                if request.method != "DELETE" or "transfer-encoding" in request.headers:
                    return JSONResponse(
                        status_code=411,
                        content={"detail": "Longueur de requête requise."},
                    )
            elif int(longueur) > CORPS_MAX:
                return JSONResponse(
                    status_code=413, content={"detail": "Requête trop volumineuse."}
                )
        reponse = await call_next(request)
        reponse.headers["Cache-Control"] = "no-store"
        return reponse

    app.include_router(auth_router, prefix="/api")
    app.include_router(router, prefix="/api")
    # `oeuvres` d'abord : « /personnes/suggestions » passe avant « /personnes/{id} ».
    app.include_router(oeuvres_router, prefix="/api")
    app.include_router(comptes_router, prefix="/api")
    app.include_router(createurs_router, prefix="/api")
    app.include_router(personnes_router, prefix="/api")
    app.include_router(rangement_router, prefix="/api")
    app.include_router(organisation_router, prefix="/api")
    app.include_router(tableau_router, prefix="/api")
    return app


app = create_app()
