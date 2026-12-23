"""Profil et personnalisation : statistiques de goûts, vitrine, suggestions.

Aucune donnée n'est stockée ici : tout est recalculé depuis les avis, la
collection et les relations du catalogue. Les suggestions sont EXPLICABLES par
construction : chacune porte la phrase qui la justifie.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    AppUser,
    CollectionEntry,
    Genre,
    Review,
    Vitrine,
    Work,
    WorkGenre,
    WorkRelationType,
    WorkType,
)
from app.schemas.social import GenreGout, StatsGouts, SuggestionOut
from app.services import catalogue, notation

SEUIL_AIME = 7.5  # une note à partir de laquelle on considère qu'on a aimé
MAX_SUGGESTIONS = 8
VITRINE_MAX = 4  # quatre places, garanti aussi par la base (CHECK position 1..4)


def visible_par(titulaire: AppUser, visiteur: AppUser | None) -> bool:
    """Seule règle d'accès au profil — un seul endroit pour la changer."""
    return titulaire.visibilite == "public" or (
        visiteur is not None and visiteur.id == titulaire.id
    )


def _note(valeur) -> str:
    return f"{float(valeur):.1f}".replace(".", ",")


async def vitrine(session: AsyncSession, user_id: uuid.UUID) -> list[Work]:
    return list(
        (
            await session.execute(
                select(Work)
                .join(Vitrine, Vitrine.work_id == Work.id)
                .where(Vitrine.user_id == user_id)
                .order_by(Vitrine.position)
            )
        )
        .scalars()
        .all()
    )


async def stats_gouts(session: AsyncSession, user_id: uuid.UUID) -> StatsGouts:
    avis_du_compte = (Review.user_id == user_id) & (
        Review.status == notation.STATUT_COMPTABILISE
    )

    genres = (
        await session.execute(
            select(
                Genre.slug,
                Genre.label,
                func.count(Review.id),
                func.round(func.avg(Review.rating), 1),
            )
            .join(WorkGenre, WorkGenre.genre_id == Genre.id)
            .join(Review, Review.work_id == WorkGenre.work_id)
            .where(avis_du_compte)
            .group_by(Genre.slug, Genre.label)
            .order_by(
                func.count(Review.id).desc(), func.avg(Review.rating).desc(), Genre.slug
            )
            .limit(6)
        )
    ).all()

    tranches = dict(
        (
            await session.execute(
                select(func.floor(Review.rating), func.count(Review.id))
                .where(avis_du_compte)
                .group_by(func.floor(Review.rating))
            )
        ).all()
    )

    # Décennies de ce qu'on a noté OU mis en collection (une œuvre comptée une fois).
    touchees = (
        (select(Review.work_id.label("wid")).where(avis_du_compte))
        .union(
            select(CollectionEntry.work_id).where(CollectionEntry.user_id == user_id)
        )
        .subquery()
    )
    decennie = (func.floor(func.extract("year", Work.release_date) / 10) * 10).label(
        "d"
    )
    decennies = (
        await session.execute(
            select(decennie, func.count(Work.id))
            .join(touchees, touchees.c.wid == Work.id)
            .where(Work.release_date.is_not(None))
            .group_by(decennie)
            # Série complète, sans top N : la frise du profil comble les trous
            # entre décennies, une décennie coupée y apparaîtrait à 0 (audit 17/12).
            .order_by(decennie)
        )
    ).all()

    # Activité des 12 derniers mois, mois vides compris (une courbe à trous ment).
    aujourdhui = datetime.now(UTC).date()
    mois = []
    a, m = aujourdhui.year, aujourdhui.month
    for _ in range(12):
        mois.append(f"{a:04d}-{m:02d}")
        a, m = (a, m - 1) if m > 1 else (a - 1, 12)
    mois.reverse()
    debut = date(int(mois[0][:4]), int(mois[0][5:]), 1)
    cle_mois = func.to_char(Review.created_at, "YYYY-MM")
    par_mois = dict(
        (
            await session.execute(
                select(cle_mois, func.count(Review.id))
                .where(avis_du_compte, Review.created_at >= debut)
                .group_by(cle_mois)
            )
        ).all()
    )

    return StatsGouts(
        genres=[
            GenreGout(slug=s, label=lab, nombre=n, moyenne=moy)
            for s, lab, n, moy in genres
        ],
        notes=[{"tranche": t, "nombre": int(tranches.get(t, 0))} for t in range(11)],
        decennies=[{"decennie": int(d), "nombre": n} for d, n in decennies],
        activite=[{"mois": cle, "nombre": int(par_mois.get(cle, 0))} for cle in mois],
    )


async def suggestions(
    session: AsyncSession, utilisateur: AppUser
) -> list[SuggestionOut]:
    """Suggestions expliquées, dans cet ordre de confiance :

    1. une œuvre LIÉE à une œuvre aimée (adaptation, bande originale…) ;
    2. une œuvre qui partage un genre avec une œuvre aimée ;
    3. à défaut (peu de notes), les genres et domaines DÉCLARÉS dans les goûts,
       parmi les œuvres les mieux notées par la communauté.
    Jamais une œuvre déjà notée ou déjà en collection.
    """
    deja = set(
        (
            await session.execute(
                select(Review.work_id).where(Review.user_id == utilisateur.id)
            )
        )
        .scalars()
        .all()
    ) | set(
        (
            await session.execute(
                select(CollectionEntry.work_id).where(
                    CollectionEntry.user_id == utilisateur.id
                )
            )
        )
        .scalars()
        .all()
    )

    aimees = (
        await session.execute(
            select(Work, Review.rating)
            .join(Review, Review.work_id == Work.id)
            .where(
                Review.user_id == utilisateur.id,
                Review.status == notation.STATUT_COMPTABILISE,
                Review.rating >= SEUIL_AIME,
            )
            .order_by(Review.rating.desc(), Review.created_at.desc(), Work.id)
            .limit(20)
        )
    ).all()

    choisies: dict[uuid.UUID, tuple[Work, str]] = {}

    def retenir(oeuvre: Work, raison: str) -> None:
        if oeuvre.id not in deja and oeuvre.id not in choisies:
            choisies[oeuvre.id] = (oeuvre, raison)

    # 1. Liens directs. Le libellé est lu du point de vue de l'œuvre SUGGÉRÉE :
    # « Adapté de « Dune », que vous avez noté 8,8 » (et non « Adapté en »).
    types = (await session.execute(select(WorkRelationType))).scalars().all()
    par_code = {t.code: t.label for t in types}
    inverse = {t.label: par_code.get(t.inverse_code, t.label) for t in types}
    for oeuvre, note in aimees:
        for libelle, liee in await catalogue.relations_de(session, oeuvre.id):
            retenir(
                liee,
                f"{inverse.get(libelle, libelle)} « {oeuvre.title} », que vous avez noté {_note(note)}",
            )

    # 2. Genres partagés, à partir des six œuvres les mieux notées seulement :
    # au-delà, le lien de goût devient trop lâche pour être une raison.
    for oeuvre, note in aimees[:6]:
        if len(choisies) >= MAX_SUGGESTIONS:
            break
        genre = (
            await session.execute(
                select(Genre.label)
                .join(WorkGenre, WorkGenre.genre_id == Genre.id)
                .where(WorkGenre.work_id == oeuvre.id)
                .order_by(Genre.sort_order)
                .limit(1)
            )
        ).scalar_one_or_none()
        for proche in await catalogue.similaires(session, oeuvre, limite=4):
            retenir(
                proche,
                f"Même genre ({(genre or '').lower()}) que « {oeuvre.title} », noté {_note(note)} par vous",
            )

    # 3. Goûts déclarés, pour un compte qui a encore peu noté.
    gouts = utilisateur.gouts or {}
    if len(choisies) < MAX_SUGGESTIONS and (gouts.get("genres") or gouts.get("types")):
        moyenne = (
            select(Review.work_id.label("wid"), func.avg(Review.rating).label("moy"))
            .join(AppUser, AppUser.id == Review.user_id)
            .where(notation.avis_comptabilises())
            .group_by(Review.work_id)
            .subquery()
        )
        requete = (
            select(Work, moyenne.c.moy, Genre.label, WorkType.label)
            .join(moyenne, moyenne.c.wid == Work.id)
            .join(WorkType, WorkType.code == Work.work_type_code)
            .join(WorkGenre, WorkGenre.work_id == Work.id)
            .join(Genre, Genre.id == WorkGenre.genre_id)
        )
        if gouts.get("genres"):
            requete = requete.where(Genre.slug.in_(gouts["genres"]))
        if gouts.get("types"):
            requete = requete.where(Work.work_type_code.in_(gouts["types"]))
        for oeuvre, moy, genre, domaine in (
            await session.execute(
                requete.order_by(moyenne.c.moy.desc(), Work.id).limit(30)
            )
        ).all():
            quoi = genre.lower() if gouts.get("genres") else domaine.lower()
            retenir(
                oeuvre, f"Vous aimez : {quoi} — {_note(moy)} de moyenne sur Personae"
            )

    retenues = list(choisies.values())[:MAX_SUGGESTIONS]
    cartes = await catalogue.cartes(session, [o for o, _ in retenues])
    return [
        SuggestionOut(work=c, raison=r)
        for c, (_, r) in zip(cartes, retenues, strict=True)
    ]
