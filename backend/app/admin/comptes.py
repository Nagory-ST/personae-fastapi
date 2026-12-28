"""Comptes des membres et modération des avis (lot AD3).

Règles : l'adresse e-mail n'est servie que sur demande, et la demande est
journalisée ; un profil privé reste privé (des compteurs, pas de liste) ; le
journal ne cite jamais un membre par son nom, il renvoie vers sa fiche.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import and_, case, delete, func, or_, select, update

from app.admin.auth import Admin, Entree, Session, journaliser
from app.admin.commun import (
    HistoriqueOut,
    Texte,
    echapper,
    empreinte,
    historique,
    une_ligne,
)
from app.models import (
    AdminActionLog,
    AppUser,
    AvatarImage,
    BanniereImage,
    CollectionEntry,
    Review,
    Work,
)

PAR_PAGE = 25

router = APIRouter()


class MotifIn(Entree):
    motif: str = Field(max_length=500)

    @field_validator("motif")
    @classmethod
    def _ecrit(cls, v: str) -> str:
        # Sans caractère invisible : l'auteur d'un avis lira ce texte.
        v = "\n".join(une_ligne(x) or "" for x in v.splitlines()).strip()
        if sum(c.isalnum() for c in v) < 3:
            raise ValueError("Écrivez un motif.")
        return v


class MotifImageIn(MotifIn):
    # L'image que l'admin a jugée, pas celle qui l'aurait remplacée depuis.
    version: str = Field(max_length=16)


class MotifAvisIn(MotifIn):
    # Le texte et la note que l'admin a lus.
    empreinte: str = Field(max_length=32)


class LigneCompteOut(BaseModel):
    id: uuid.UUID
    pseudo: str
    nom: str | None
    formule: str
    profil: str
    actif: bool
    avis: int
    collection: int
    inscrit_le: datetime


class PageComptesOut(BaseModel):
    items: list[LigneCompteOut]
    total: int
    actifs: int
    desactives: int


class CompteOut(LigneCompteOut):
    avis_retires: int
    # Version de l'image importée, ou rien.
    photo: str | None
    banniere: str | None
    lien_console: bool
    historique: list[HistoriqueOut]


# `load_only` ne suffirait pas : le rôle de base n'a pas le droit de lire toutes
# les colonnes d'un compte. On nomme celles qu'on lit, une fois.
def _comptes(*plus):
    def nombre(modele, *conditions):
        return (
            select(func.count(modele.id))
            .where(modele.user_id == AppUser.id, *conditions)
            .correlate(AppUser)
            .scalar_subquery()
        )

    return select(
        AppUser.id,
        AppUser.pseudo,
        AppUser.display_name.label("nom"),
        AppUser.formule,
        AppUser.visibilite.label("profil"),
        AppUser.is_active.label("actif"),
        AppUser.created_at.label("inscrit_le"),
        nombre(Review, Review.status == "publie").label("avis"),
        nombre(Review, Review.status == "retire").label("avis_retires"),
        nombre(CollectionEntry).label("collection"),
        *plus,
    )


@router.get("/comptes", response_model=PageComptesOut)
async def lister(
    session: Session,
    _: Admin,
    q: Annotated[str, Query(max_length=100), Texte] = "",
    etat: Literal["actif", "desactive"] | None = None,
    formule: Literal["gratuite", "prime"] | None = None,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> PageComptesOut:
    conditions = []
    if q.strip():
        motif = f"%{echapper(q.strip())}%"
        conditions.append(
            or_(
                AppUser.pseudo.ilike(motif, escape="\\"),
                AppUser.display_name.ilike(motif, escape="\\"),
            )
        )
    if formule:
        conditions.append(AppUser.formule == formule)
    par_etat = dict(
        (
            await session.execute(
                select(AppUser.is_active, func.count(AppUser.id))
                .where(*conditions)
                .group_by(AppUser.is_active)
            )
        ).all()
    )
    actifs, desactives = par_etat.get(True, 0), par_etat.get(False, 0)
    if etat:
        conditions.append(AppUser.is_active.is_(etat == "actif"))
    lignes = await session.execute(
        _comptes()
        .where(*conditions)
        .order_by(func.lower(AppUser.pseudo), AppUser.id)
        .limit(PAR_PAGE)
        .offset((page - 1) * PAR_PAGE)
    )
    return PageComptesOut(
        items=[LigneCompteOut(**x) for x in lignes.mappings()],
        total={"actif": actifs, "desactive": desactives}.get(etat, actifs + desactives),
        actifs=actifs,
        desactives=desactives,
    )


class EmailIn(Entree):
    email: str = Field(max_length=320)


class CompteTrouveOut(BaseModel):
    id: uuid.UUID


@router.post("/comptes/par-email", response_model=CompteTrouveOut)
async def par_email(
    donnees: EmailIn, session: Session, admin: Admin
) -> CompteTrouveOut:
    """Adresse exacte, dans le corps : une adresse dans l'URL finirait dans les
    journaux du serveur."""
    compte = await session.scalar(
        select(AppUser.id).where(
            func.lower(AppUser.email) == donnees.email.strip().lower()
        )
    )
    if compte is None:
        # Noté aussi, sans l'adresse : essayer des adresses laisse une trace.
        journaliser(session, admin.id, "membre_introuvable")
        await session.commit()
        raise HTTPException(status_code=404, detail="Aucun compte à cette adresse.")
    journaliser(session, admin.id, "membre_cherche", ("app_user", compte))
    await session.commit()
    return CompteTrouveOut(id=compte)


async def _fiche(session: Session, compte: uuid.UUID) -> CompteOut:
    ligne = (
        (
            await session.execute(
                _comptes(
                    case((AppUser.avatar == "image", AppUser.avatar_version)).label(
                        "photo"
                    ),
                    AppUser.banniere_version.label("banniere"),
                    AppUser.lien_console,
                ).where(AppUser.id == compte)
            )
        )
        .mappings()
        .one_or_none()
    )
    if ligne is None:
        raise HTTPException(status_code=404, detail="Ce compte n’existe plus.")
    return CompteOut(
        **ligne,
        historique=await historique(
            session,
            "app_user",
            compte,
            and_(
                AdminActionLog.target_type == "review",
                AdminActionLog.target_id.in_(
                    select(Review.id).where(Review.user_id == compte)
                ),
            ),
        ),
    )


@router.get("/comptes/{compte}", response_model=CompteOut)
async def fiche(compte: uuid.UUID, session: Session, _: Admin) -> CompteOut:
    return await _fiche(session, compte)


class AdresseOut(BaseModel):
    email: str


@router.post("/comptes/{compte}/email", response_model=AdresseOut)
async def voir_email(compte: uuid.UUID, session: Session, admin: Admin) -> AdresseOut:
    email = await session.scalar(select(AppUser.email).where(AppUser.id == compte))
    if email is None:
        raise HTTPException(status_code=404, detail="Ce compte n’existe plus.")
    journaliser(session, admin.id, "membre_email", ("app_user", compte))
    await session.commit()
    return AdresseOut(email=email)


async def _changer(session: Session, compte: uuid.UUID, condition, **valeurs) -> bool:
    """Écrit seulement si l'état est encore celui que l'admin a vu."""
    return (
        await session.execute(
            update(AppUser)
            .where(AppUser.id == compte, condition)
            .values(**valeurs, updated_at=func.now())
            .returning(AppUser.id)
            .execution_options(synchronize_session=False)
        )
    ).scalar_one_or_none() is not None


async def _refus(session: Session, compte: uuid.UUID) -> HTTPException:
    if await session.scalar(select(AppUser.id).where(AppUser.id == compte)) is None:
        return HTTPException(status_code=404, detail="Ce compte n’existe plus.")
    return HTTPException(
        status_code=409, detail="Ce compte a changé entre-temps. Rechargez la page."
    )


@router.post("/comptes/{compte}/desactiver", response_model=CompteOut)
async def desactiver(
    compte: uuid.UUID, donnees: MotifIn, session: Session, admin: Admin
) -> CompteOut:
    """Réversible. Sessions ouvertes coupées à la requête suivante, profil fermé,
    avis masqués et hors des moyennes. Rien n'est effacé."""
    if not await _changer(
        session, compte, AppUser.is_active.is_(True), is_active=False
    ):
        raise await _refus(session, compte)
    journaliser(
        session, admin.id, "membre_desactive", ("app_user", compte), donnees.motif
    )
    await session.commit()
    return await _fiche(session, compte)


@router.post("/comptes/{compte}/reactiver", response_model=CompteOut)
async def reactiver(
    compte: uuid.UUID, donnees: MotifIn, session: Session, admin: Admin
) -> CompteOut:
    if not await _changer(
        session, compte, AppUser.is_active.is_(False), is_active=True
    ):
        raise await _refus(session, compte)
    journaliser(
        session, admin.id, "membre_reactive", ("app_user", compte), donnees.motif
    )
    await session.commit()
    return await _fiche(session, compte)


class FormuleIn(Entree):
    formule: Literal["gratuite", "prime"]


@router.post("/comptes/{compte}/formule", response_model=CompteOut)
async def changer_formule(
    compte: uuid.UUID, donnees: FormuleIn, session: Session, admin: Admin
) -> CompteOut:
    if not await _changer(
        session, compte, AppUser.formule != donnees.formule, formule=donnees.formule
    ):
        raise await _refus(session, compte)
    journaliser(
        session,
        admin.id,
        "membre_formule",
        ("app_user", compte),
        f"formule {donnees.formule}",
    )
    await session.commit()
    return await _fiche(session, compte)


@router.post("/comptes/{compte}/{image}/retirer", response_model=CompteOut)
async def retirer_image(
    compte: uuid.UUID,
    image: Literal["avatar", "banniere"],
    donnees: MotifImageIn,
    session: Session,
    admin: Admin,
) -> CompteOut:
    """Photo ou bannière importée : effacée. Le compte revient à son dessin par
    défaut et peut en importer une autre."""
    if image == "avatar":
        modele = AvatarImage
        condition = and_(
            AppUser.avatar == "image", AppUser.avatar_version == donnees.version
        )
        valeurs, action = {"avatar": None, "avatar_version": None}, "avatar_retire"
    else:
        modele, condition = BanniereImage, AppUser.banniere_version == donnees.version
        valeurs, action = {"banniere_version": None}, "banniere_retiree"
    if not await _changer(session, compte, condition, **valeurs):
        raise HTTPException(
            status_code=409,
            detail="Cette image n’est plus là, ou le membre l’a remplacée. Rechargez la page.",
        )
    await session.execute(delete(modele).where(modele.user_id == compte))
    journaliser(session, admin.id, action, ("app_user", compte), donnees.motif)
    await session.commit()
    return await _fiche(session, compte)


# --- Avis --------------------------------------------------------------------------


class AvisOut(BaseModel):
    id: uuid.UUID
    compte_id: uuid.UUID
    pseudo: str
    compte_actif: bool
    oeuvre_id: uuid.UUID
    oeuvre: str
    corbeille: bool
    empreinte: str
    note: float
    texte: str | None
    publie_le: datetime
    retire: bool
    motif: str | None


class PageAvisOut(BaseModel):
    items: list[AvisOut]
    total: int
    publies: int
    retires: int


def _avis():
    return (
        select(
            Review.id,
            Review.user_id.label("compte_id"),
            AppUser.pseudo,
            AppUser.is_active.label("compte_actif"),
            Work.id.label("oeuvre_id"),
            Work.title.label("oeuvre"),
            Work.deleted_at.is_not(None).label("corbeille"),
            Review.rating.label("note"),
            Review.body.label("texte"),
            Review.created_at.label("publie_le"),
            (Review.status == "retire").label("retire"),
            Review.removal_reason.label("motif"),
        )
        .join(AppUser, AppUser.id == Review.user_id)
        .join(Work, Work.id == Review.work_id)
    )


def _vue(x) -> AvisOut:
    return AvisOut(**x, empreinte=empreinte(str(x["note"]), x["texte"]))


@router.get("/avis", response_model=PageAvisOut)
async def lister_avis(
    session: Session,
    _: Admin,
    q: Annotated[str, Query(max_length=100), Texte] = "",
    etat: Literal["publie", "retire"] | None = None,
    compte: uuid.UUID | None = None,
    avec_texte: bool = False,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> PageAvisOut:
    conditions = []
    if q.strip():
        motif = f"%{echapper(q.strip())}%"
        conditions.append(
            or_(
                Review.body.ilike(motif, escape="\\"),
                Work.title.ilike(motif, escape="\\"),
            )
        )
    if avec_texte:
        conditions.append(func.coalesce(Review.body, "") != "")
    if compte:
        visibilite = await session.scalar(
            select(AppUser.visibilite).where(AppUser.id == compte)
        )
        if visibilite is None:
            raise HTTPException(status_code=404, detail="Ce compte n’existe plus.")
        if visibilite != "public":
            # Chacun de ses avis est public sur la fiche de l'œuvre ; leur liste
            # réunie, non. La console n'ouvre pas ce que le membre a fermé.
            raise HTTPException(
                status_code=403,
                detail="Ce profil est privé : ses avis ne se listent pas.",
            )
        conditions.append(Review.user_id == compte)
    par_etat = dict(
        (
            await session.execute(
                select(Review.status, func.count(Review.id))
                .join(Work, Work.id == Review.work_id)
                .where(*conditions)
                .group_by(Review.status)
            )
        ).all()
    )
    if etat:
        conditions.append(Review.status == etat)
    lignes = await session.execute(
        _avis()
        .where(*conditions)
        .order_by(Review.created_at.desc(), Review.id)
        .limit(PAR_PAGE)
        .offset((page - 1) * PAR_PAGE)
    )
    return PageAvisOut(
        items=[_vue(x) for x in lignes.mappings()],
        total=par_etat.get(etat, 0) if etat else sum(par_etat.values()),
        publies=par_etat.get("publie", 0),
        retires=par_etat.get("retire", 0),
    )


async def _statuer(
    session: Session, admin, avis: uuid.UUID, de: str, vers: str, donnees: MotifAvisIn
) -> None:
    lu = (
        await session.execute(
            select(Review.rating, Review.body, Review.status, Work.title)
            .join(Work, Work.id == Review.work_id)
            .where(Review.id == avis)
            .with_for_update(of=Review)
        )
    ).one_or_none()
    if lu is None:
        raise HTTPException(status_code=404, detail="Cet avis n’existe plus.")
    if lu.status != de or empreinte(str(lu.rating), lu.body) != donnees.empreinte:
        raise HTTPException(
            status_code=409,
            detail="Cet avis a changé entre-temps. Relisez-le avant de décider.",
        )
    await session.execute(
        update(Review)
        .where(Review.id == avis)
        .values(
            status=vers,
            removal_reason=donnees.motif if vers == "retire" else None,
            updated_at=func.now(),
        )
        .execution_options(synchronize_session=False)
    )
    journaliser(
        session,
        admin.id,
        "avis_retire" if vers == "retire" else "avis_republie",
        ("review", avis),
        donnees.motif,
        lu.title,
    )
    await session.commit()


@router.post("/avis/{avis}/retirer", status_code=204, response_model=None)
async def retirer_avis(
    avis: uuid.UUID, donnees: MotifAvisIn, session: Session, admin: Admin
) -> None:
    """Masqué partout et hors des moyennes. Son auteur le relit avec le motif, et ne
    peut pas le publier à nouveau."""
    await _statuer(session, admin, avis, "publie", "retire", donnees)


@router.post("/avis/{avis}/republier", status_code=204, response_model=None)
async def republier_avis(
    avis: uuid.UUID, donnees: MotifAvisIn, session: Session, admin: Admin
) -> None:
    await _statuer(session, admin, avis, "retire", "publie", donnees)
