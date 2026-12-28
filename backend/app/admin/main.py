"""Point d'entrée de l'API de la console (processus ``admin-api``)."""

from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from urllib.parse import urlsplit

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import DBAPIError

from app.admin.auth import Admin, Entree, Session, journaliser
from app.admin.auth import router as auth_router
from app.admin.config import get_reglages
from app.admin.db import get_moteur, nouvelle_session
from app.admin.oeuvres import purger
from app.admin.oeuvres import router as oeuvres_router
from app.admin.personnes import router as personnes_router
from app.admin.rangement import router as rangement_router
from app.core.http import erreur_base
from app.core.schema import revision_attendue
from app.models import AdminAccount, AdminActionLog, AppUser, AvatarImage, BanniereImage
from app.schemas.common import Base

CORPS_MAX = 64 * 1024

router = APIRouter()


class MotifIn(Entree):
    motif: str = Field(min_length=3, max_length=500)


class ActionOut(Base):
    id: uuid.UUID
    moment: datetime
    acteur: str
    action: str
    cible: str | None
    motif: str | None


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


@router.get("/journal", response_model=list[ActionOut])
async def journal(session: Session, _: Admin) -> list[ActionOut]:
    """Les vingt dernières actions. Filtres et pages : lot AD3."""
    lignes = await session.execute(
        select(AdminActionLog, AdminAccount.nom)
        .outerjoin(AdminAccount, AdminAccount.id == AdminActionLog.actor_id)
        .order_by(AdminActionLog.created_at.desc(), AdminActionLog.id)
        .limit(20)
    )
    return [
        ActionOut(
            id=a.id,
            moment=a.created_at,
            acteur=nom or "Automatique",
            action=a.action_code,
            cible=a.target_label,
            motif=a.motive,
        )
        for a, nom in lignes
    ]


async def _retirer_image(
    session: Session, admin: AdminAccount, compte: uuid.UUID, motif: str, quoi: str
) -> None:
    """Retire la photo ou la bannière importée d'un compte, avec motif. Le compte
    revient à son dessin par défaut."""
    if quoi == "avatar":
        modele, condition = AvatarImage, AppUser.avatar == "image"
        valeurs, action = {"avatar": None, "avatar_version": None}, "avatar_retire"
    else:
        modele, condition = BanniereImage, AppUser.banniere_version.is_not(None)
        valeurs, action = {"banniere_version": None}, "banniere_retiree"
    touche = (
        await session.execute(
            update(AppUser)
            .where(AppUser.id == compte, condition)
            .values(**valeurs, updated_at=func.now())
            .returning(AppUser.id)
            .execution_options(synchronize_session=False)
        )
    ).scalar_one_or_none()
    if touche is None:
        raise HTTPException(status_code=404, detail="Aucune image à retirer.")
    await session.execute(delete(modele).where(modele.user_id == compte))
    journaliser(session, admin.id, action, ("app_user", compte), motif)
    await session.commit()


@router.delete("/comptes/{compte}/avatar", status_code=204, response_model=None)
async def retirer_avatar(
    compte: uuid.UUID, donnees: MotifIn, session: Session, admin: Admin
) -> None:
    await _retirer_image(session, admin, compte, donnees.motif, "avatar")


@router.delete("/comptes/{compte}/banniere", status_code=204, response_model=None)
async def retirer_banniere(
    compte: uuid.UUID, donnees: MotifIn, session: Session, admin: Admin
) -> None:
    await _retirer_image(session, admin, compte, donnees.motif, "banniere")


async def _purge_horaire() -> None:
    while True:
        try:
            async with nouvelle_session() as session:
                await purger(session)
        except Exception as erreur:  # noqa: BLE001 — base coupée : on réessaie plus tard
            logging.getLogger("personae.admin").error(
                "Purge de la corbeille impossible : %s", type(erreur).__name__
            )
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_reglages()  # refuse de démarrer si un secret manque
    tache = asyncio.create_task(_purge_horaire())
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
    app.include_router(personnes_router, prefix="/api")
    app.include_router(rangement_router, prefix="/api")
    return app


app = create_app()
