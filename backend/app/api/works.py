"""Catalogue : liste, fiche Œuvre, exploration par genre."""

from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import utilisateur_optionnel
from app.db import get_session
from app.models import (
    AppUser,
    CollectionEntry,
    Credit,
    Genre,
    Person,
    Review,
    Vitrine,
    Work,
    WorkGenre,
    WorkType,
)
from app.schemas.catalog import AvisOut, RelationOut, WorkDetailOut
from app.schemas.common import GenreOut, PersonBrefOut, WorkBrefOut
from app.services import catalogue, createurs, notation, sources
from app.services import profil as profil_service
from app.services.couverture import couvertures

router = APIRouter(tags=["catalogue"])

AVIS_PAR_PAGE = 30


@router.get("/types")
async def types(session: AsyncSession = Depends(get_session)) -> list[dict]:
    """Types d'œuvre affichables.

    ``is_enabled`` filtre ici : c'est ce qui permet de préparer un domaine sans
    l'exposer tant qu'il n'est pas prêt (risque B-09 sur le mapping des genres).
    """
    lignes = (
        (
            await session.execute(
                select(WorkType)
                .where(WorkType.is_enabled)
                .order_by(WorkType.sort_order)
            )
        )
        .scalars()
        .all()
    )
    return [{"code": t.code, "label": t.label} for t in lignes]


@router.get("/genres", response_model=list[GenreOut])
async def genres(
    type_oeuvre: str | None = Query(default=None, alias="type"),
    session: AsyncSession = Depends(get_session),
) -> list[Genre]:
    """Genres réellement utilisés, éventuellement restreints à un type.

    On ne renvoie que les genres **portés par au moins une œuvre** : un filtre
    qui ne ramène jamais rien est pire qu'un filtre absent.
    """
    requete = (
        select(Genre)
        .join(WorkGenre, WorkGenre.genre_id == Genre.id)
        .join(Work, Work.id == WorkGenre.work_id)
    )
    if type_oeuvre:
        requete = requete.where(Work.work_type_code == type_oeuvre)
    requete = requete.group_by(Genre.id).order_by(Genre.sort_order)
    return list((await session.execute(requete)).scalars().all())


def _filtres(
    requete,
    type_oeuvre: str | None,
    genre: str | None,
    decennie: int | None,
):
    """Mêmes filtres que ``/works`` ; chacun est optionnel."""
    if type_oeuvre:
        requete = requete.where(Work.work_type_code == type_oeuvre)
    if genre:
        requete = requete.where(
            Work.id.in_(
                select(WorkGenre.work_id)
                .join(Genre, Genre.id == WorkGenre.genre_id)
                .where(Genre.slug == genre)
            )
        )
    if decennie is not None:
        requete = requete.where(
            (Work.release_date >= date(decennie, 1, 1))
            & (Work.release_date < date(decennie + 10, 1, 1))
        )
    return requete


@router.get("/works", response_model=dict)
async def lister(
    type_oeuvre: str | None = Query(default=None, alias="type"),
    genre: str | None = None,
    tri: str = Query(
        default="recent", pattern="^(recent|ancien|titre|titre_desc|note)$"
    ),
    decennie: int | None = Query(default=None, ge=1800, le=2100),
    limite: int = Query(default=24, ge=1, le=100),
    decalage: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> dict:
    if decennie is not None and decennie % 10:
        raise HTTPException(status_code=422, detail="Une décennie s'écrit 1950, 1960…")
    requete = _filtres(select(Work), type_oeuvre, genre, decennie)
    compte = _filtres(select(func.count(Work.id)), type_oeuvre, genre, decennie)

    if tri == "recent":
        requete = requete.order_by(Work.release_date.desc().nulls_last())
    elif tri == "ancien":
        requete = requete.order_by(Work.release_date.asc().nulls_last())
    elif tri == "titre":
        requete = requete.order_by(Work.title_norm)
    elif tri == "titre_desc":
        requete = requete.order_by(Work.title_norm.desc())
    else:
        # Tri par note : la moyenne n'est pas stockée, elle se calcule. Les
        # œuvres sans avis passent en dernier plutôt que de disparaître.
        moyenne = (
            select(Work.id.label("wid"), func.avg(Review.rating).label("moy"))
            .join(Review, Review.work_id == Work.id)
            .join(AppUser, AppUser.id == Review.user_id)
            .where(notation.avis_comptabilises())
            .group_by(Work.id)
            .subquery()
        )
        requete = requete.outerjoin(moyenne, moyenne.c.wid == Work.id).order_by(
            moyenne.c.moy.desc().nulls_last()
        )

    # Départage stable : à date ou note égale, l'ordre ne doit pas changer
    # d'un chargement à l'autre (sinon la pagination saute ou répète).
    requete = requete.order_by(Work.title_norm, Work.id)
    total = (await session.execute(compte)).scalar_one()
    oeuvres = list(
        (await session.execute(requete.limit(limite).offset(decalage))).scalars().all()
    )
    return {
        "items": await catalogue.cartes(session, oeuvres),
        "total": total,
        "limite": limite,
        "decalage": decalage,
    }


@router.get("/facettes", response_model=dict)
async def facettes(
    type_oeuvre: str | None = Query(default=None, alias="type"),
    genre: str | None = None,
    decennie: int | None = Query(default=None, ge=1800, le=2100),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Lot Y — comptes de la colonne de filtres d'Explorer, en un appel.

    Chaque facette est comptée avec les AUTRES filtres en cours, pas le sien :
    les domaines disent combien d'œuvres on aurait en changeant de domaine,
    les genres combien en changeant de genre. Rien n'est proposé à zéro.
    """
    if decennie is not None and decennie % 10:
        raise HTTPException(status_code=422, detail="Une décennie s'écrit 1950, 1960…")

    t = _filtres(
        select(WorkType.code, WorkType.label, func.count(Work.id))
        .join(Work, Work.work_type_code == WorkType.code)
        .where(WorkType.is_enabled)
        .group_by(WorkType.code, WorkType.label, WorkType.sort_order)
        .order_by(WorkType.sort_order),
        None,
        genre,
        decennie,
    )
    g = _filtres(
        select(Genre.slug, Genre.label, func.count(Work.id))
        .join(WorkGenre, WorkGenre.genre_id == Genre.id)
        .join(Work, Work.id == WorkGenre.work_id)
        .group_by(Genre.slug, Genre.label, Genre.sort_order)
        .order_by(func.count(Work.id).desc(), Genre.sort_order),
        type_oeuvre,
        None,
        decennie,
    )
    d_expr = (func.floor(func.extract("year", Work.release_date) / 10) * 10).label("d")
    d = _filtres(
        select(d_expr, func.count(Work.id))
        .where(Work.release_date.is_not(None))
        .group_by(d_expr)
        .having(d_expr >= 1800)
        .having(d_expr <= 2100)
        .order_by(d_expr),
        type_oeuvre,
        genre,
        None,
    )
    total = select(func.count(Work.id))
    return {
        "total": (await session.execute(total)).scalar_one(),
        "types": [
            {"code": c, "label": lab, "nombre": n}
            for c, lab, n in await session.execute(t)
        ],
        "genres": [
            {"slug": s, "label": lab, "nombre": n}
            for s, lab, n in await session.execute(g)
        ],
        "decennies": [
            {"decennie": int(x), "nombre": n} for x, n in await session.execute(d)
        ],
    }


async def _avis(
    session: AsyncSession, oeuvre: uuid.UUID, tranche: int | None = None, decalage=0
) -> list[AvisOut]:
    """Les plus récents d'abord. Par pages : une œuvre populaire en a des milliers."""
    requete = (
        select(Review, AppUser)
        .join(AppUser, AppUser.id == Review.user_id)
        .where(Review.work_id == oeuvre, notation.avis_comptabilises())
        .order_by(Review.created_at.desc(), Review.id)
        .limit(AVIS_PAR_PAGE)
        .offset(decalage)
    )
    if tranche is not None:
        requete = requete.where(func.floor(Review.rating) == tranche)
    lignes = (await session.execute(requete)).all()
    pages = await createurs.adresses_publiques(session, (u.id for _, u in lignes))
    return [
        AvisOut(
            id=r.id,
            rating=r.rating,
            body=r.body,
            created_at=r.created_at.date(),
            auteur_pseudo=u.pseudo,
            auteur_id=u.id,
            auteur_createur=pages.get(u.id),
        )
        for r, u in lignes
    ]


@router.get("/works/{slug}/avis", response_model=list[AvisOut])
async def suite_des_avis(
    slug: str,
    tranche: int | None = Query(default=None, ge=0, le=10),
    decalage: int = Query(default=0, ge=0, le=1_000_000),
    session: AsyncSession = Depends(get_session),
) -> list[AvisOut]:
    oeuvre = await session.scalar(select(Work.id).where(Work.slug == slug))
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")
    return await _avis(session, oeuvre, tranche, decalage)


@router.get("/works/{slug}", response_model=WorkDetailOut)
async def fiche(
    slug: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser | None = Depends(utilisateur_optionnel),
) -> WorkDetailOut:
    oeuvre = (
        await session.execute(select(Work).where(Work.slug == slug))
    ).scalar_one_or_none()
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")

    libelles = await catalogue.libelles_types(session)
    moyenne, nombre = await notation.note_oeuvre(session, oeuvre.id)

    credits = (
        await session.execute(
            select(Person, Credit)
            .join(Credit, Credit.person_id == Person.id)
            .where(Credit.work_id == oeuvre.id)
            .order_by(Credit.display_order)
        )
    ).all()

    relations = await catalogue.relations_de(session, oeuvre.id)
    oeuvres_liees = await catalogue.cartes(session, [o for _, o in relations], libelles)

    avis = await _avis(session, oeuvre.id)

    provenance, resume = await sources.de_l_oeuvre(session, oeuvre.id, oeuvre.synopsis)

    # État personnel : ce que l'utilisateur connecté a déjà dit de cette œuvre.
    ma_note = mon_avis = mon_avis_retire = mon_statut = None
    dans_vitrine = vitrine_pleine = sienne = False
    if utilisateur is not None:
        propre = (
            await session.execute(
                select(Review).where(
                    Review.work_id == oeuvre.id, Review.user_id == utilisateur.id
                )
            )
        ).scalar_one_or_none()
        if propre is not None:
            ma_note, mon_avis = propre.rating, propre.body
            if propre.status != notation.STATUT_COMPTABILISE:
                mon_avis_retire = propre.removal_reason or "Motif non précisé."
        sienne = await notation.est_sa_propre_oeuvre(session, utilisateur.id, oeuvre.id)
        entree = (
            await session.execute(
                select(CollectionEntry).where(
                    CollectionEntry.work_id == oeuvre.id,
                    CollectionEntry.user_id == utilisateur.id,
                )
            )
        ).scalar_one_or_none()
        mon_statut = entree.status if entree else None
        # Une requête : les œuvres de la vitrine du compte, dont on déduit les deux
        # informations de la fiche.
        epinglees = set(
            (
                await session.execute(
                    select(Vitrine.work_id).where(Vitrine.user_id == utilisateur.id)
                )
            )
            .scalars()
            .all()
        )
        dans_vitrine = oeuvre.id in epinglees
        vitrine_pleine = len(epinglees) >= profil_service.VITRINE_MAX

    return WorkDetailOut(
        id=oeuvre.id,
        slug=slug,
        title=oeuvre.title,
        original_title=oeuvre.original_title,
        type=oeuvre.work_type_code,
        type_label=libelles.get(oeuvre.work_type_code, oeuvre.work_type_code),
        couverture=(await couvertures(session, [oeuvre]))[0][oeuvre.id],
        synopsis=oeuvre.synopsis,
        release_date=oeuvre.release_date,
        date_precision=oeuvre.attributes.get("date_precision", "day"),
        date_libelle=oeuvre.date_libelle,
        original_language=oeuvre.original_language,
        runtime_minutes=oeuvre.runtime_minutes,
        attributes={
            c: v for c, v in oeuvre.attributes.items() if c != "date_precision"
        },
        genres=[
            GenreOut(slug=g.slug, label=g.label)
            for g in await catalogue.genres_de(session, oeuvre.id)
        ],
        credits=[
            PersonBrefOut(
                id=p.id,
                full_name=p.full_name,
                role=c.credit_role_code,
                character_name=c.character_name,
            )
            for p, c in credits
        ],
        relations=[
            RelationOut(label=label, work=carte)
            for (label, _), carte in zip(relations, oeuvres_liees, strict=True)
        ],
        similaires=await catalogue.cartes(
            session, await catalogue.similaires(session, oeuvre), libelles
        ),
        avis=avis,
        rating_average=moyenne,
        rating_count=nombre,
        distribution=await notation.distribution(session, oeuvre.id),
        sources=provenance,
        resume=resume,
        ma_note=ma_note,
        mon_avis=mon_avis,
        mon_avis_retire=mon_avis_retire,
        ma_propre_oeuvre=sienne,
        mon_statut_collection=mon_statut,
        dans_ma_vitrine=dans_vitrine,
        vitrine_pleine=vitrine_pleine,
    )


@router.get("/works/{slug}/similaires", response_model=list[WorkBrefOut])
async def oeuvres_similaires(
    slug: str, session: AsyncSession = Depends(get_session)
) -> list:
    oeuvre = (
        await session.execute(select(Work).where(Work.slug == slug))
    ).scalar_one_or_none()
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")
    return await catalogue.cartes(session, await catalogue.similaires(session, oeuvre))
