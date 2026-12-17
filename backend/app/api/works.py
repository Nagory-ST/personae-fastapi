"""Catalogue : liste, fiche Œuvre, exploration par genre."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import utilisateur_optionnel
from app.db import get_session
from app.models import (
    Vitrine,
    AppUser,
    CollectionEntry,
    Credit,
    ExternalRef,
    ExternalSource,
    Genre,
    Person,
    Review,
    Work,
    WorkGenre,
    WorkType,
)
from app.schemas.catalog import RelationOut, WorkDetailOut
from app.schemas.common import GenreOut, PersonBrefOut, SourceOut, WorkBrefOut
from app.services import profil as profil_service
from app.services import catalogue, notation

router = APIRouter(tags=["catalogue"])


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


@router.get("/works", response_model=dict)
async def lister(
    type_oeuvre: str | None = Query(default=None, alias="type"),
    genre: str | None = None,
    tri: str = Query(default="recent", pattern="^(recent|ancien|titre|titre_desc|note)$"),
    decennie: int | None = Query(default=None, ge=1800, le=2100),
    limite: int = Query(default=24, ge=1, le=100),
    decalage: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> dict:
    requete = select(Work)
    compte = select(func.count(Work.id))

    if type_oeuvre:
        requete = requete.where(Work.work_type_code == type_oeuvre)
        compte = compte.where(Work.work_type_code == type_oeuvre)
    if genre:
        jointure = (
            select(WorkGenre.work_id)
            .join(Genre, Genre.id == WorkGenre.genre_id)
            .where(Genre.slug == genre)
        )
        requete = requete.where(Work.id.in_(jointure))
        compte = compte.where(Work.id.in_(jointure))
    if decennie is not None:
        if decennie % 10:
            raise HTTPException(status_code=422, detail="Une décennie s'écrit 1950, 1960…")
        periode = (Work.release_date >= date(decennie, 1, 1)) & (
            Work.release_date < date(decennie + 10, 1, 1)
        )
        requete = requete.where(periode)
        compte = compte.where(periode)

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


@router.get("/decennies", response_model=list[dict])
async def decennies(
    type_oeuvre: str | None = Query(default=None, alias="type"),
    genre: str | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    """Décennies réellement présentes (avec les filtres en cours), de la plus récente.

    Comme pour les genres : on ne propose jamais un filtre qui mène à une
    liste vide.
    """
    decennie = (func.floor(func.extract("year", Work.release_date) / 10) * 10).label("d")
    requete = select(decennie, func.count(Work.id)).where(Work.release_date.is_not(None))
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
    # Mêmes bornes que le filtre de /works : on ne propose pas une décennie
    # que la liste refuserait ensuite (422).
    requete = requete.group_by(decennie).having(decennie >= 1800).having(decennie <= 2100)
    lignes = (await session.execute(requete.order_by(decennie.desc()))).all()
    return [{"decennie": int(d), "nombre": n} for d, n in lignes]


@router.get("/works/{slug}", response_model=WorkDetailOut)
async def fiche(
    slug: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser | None = Depends(utilisateur_optionnel),
) -> WorkDetailOut:
    oeuvre = (
        await session.execute(
            select(Work).where(Work.attributes["slug"].astext == slug)
        )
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

    avis = (
        await session.execute(
            select(Review, AppUser)
            .join(AppUser, AppUser.id == Review.user_id)
            .where(
                Review.work_id == oeuvre.id,
                notation.avis_comptabilises(),
            )
            .order_by(Review.created_at.desc())
        )
    ).all()

    source = (
        await session.execute(
            select(ExternalSource)
            .join(ExternalRef, ExternalRef.source_code == ExternalSource.code)
            .where(ExternalRef.work_id == oeuvre.id)
        )
    ).scalar_one_or_none()

    # État personnel : ce que l'utilisateur connecté a déjà dit de cette œuvre.
    ma_note = mon_avis = mon_statut = None
    dans_vitrine = False
    vitrine_pleine = False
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
            ).scalars().all()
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
        synopsis=oeuvre.synopsis,
        release_date=oeuvre.release_date,
        date_precision=oeuvre.attributes.get("date_precision", "day"),
        original_language=oeuvre.original_language,
        runtime_minutes=oeuvre.runtime_minutes,
        attributes={
            c: v
            for c, v in oeuvre.attributes.items()
            if c not in ("slug", "date_precision")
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
        avis=[
            {
                "id": r.id,
                "rating": r.rating,
                "body": r.body,
                "created_at": r.created_at.date(),
                "auteur_pseudo": u.pseudo,
                "auteur_id": u.id,
            }
            for r, u in avis
        ],
        rating_average=moyenne,
        rating_count=nombre,
        distribution=await notation.distribution(session, oeuvre.id),
        source=SourceOut.model_validate(source) if source else None,
        ma_note=ma_note,
        mon_avis=mon_avis,
        mon_statut_collection=mon_statut,
        dans_ma_vitrine=dans_vitrine,
        vitrine_pleine=vitrine_pleine,
    )


@router.get("/works/{slug}/similaires", response_model=list[WorkBrefOut])
async def oeuvres_similaires(
    slug: str, session: AsyncSession = Depends(get_session)
) -> list:
    oeuvre = (
        await session.execute(
            select(Work).where(Work.attributes["slug"].astext == slug)
        )
    ).scalar_one_or_none()
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")
    return await catalogue.cartes(session, await catalogue.similaires(session, oeuvre))
