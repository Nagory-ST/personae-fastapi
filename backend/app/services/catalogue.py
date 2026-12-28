"""Construction des objets du catalogue à partir de la base.

Regroupe ici ce que plusieurs routes ont besoin de faire de la même façon :
transformer une ``Work`` en carte, résoudre un lien entre œuvres dans le bon
sens, trouver des œuvres similaires.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Genre, Work, WorkGenre, WorkRelation, WorkRelationType, WorkType
from app.schemas.common import WorkBrefOut
from app.services.notation import notes_par_oeuvre

# Profondeur de parcours des relations, bornée en dur (ADR §2.1). La table est
# auto-référentielle : sans borne, une chaîne de relations mal saisie pourrait
# faire boucler l'affichage.
PROFONDEUR_RELATIONS = 1


async def libelles_types(session: AsyncSession) -> dict[str, str]:
    lignes = (await session.execute(select(WorkType.code, WorkType.label))).all()
    return dict(lignes)


async def cartes(
    session: AsyncSession, oeuvres: list[Work], types: dict[str, str] | None = None
) -> list[WorkBrefOut]:
    """Transforme des œuvres en cartes, notes comprises.

    Les notes sont chargées **en une requête pour toute la liste** : c'est le
    seul endroit où une carte obtient sa moyenne, ce qui garantit qu'un écran
    ne peut pas afficher un chiffre différent d'un autre (CA-D3).
    """
    if not oeuvres:
        return []
    types = types or await libelles_types(session)
    notes = await notes_par_oeuvre(session, [o.id for o in oeuvres])
    genres = await genre_principal_par_oeuvre(session, [o.id for o in oeuvres])

    resultat = []
    for o in oeuvres:
        moyenne, nombre = notes[o.id]
        resultat.append(
            WorkBrefOut(
                id=o.id,
                slug=o.slug,
                title=o.title,
                type=o.work_type_code,
                type_label=types.get(o.work_type_code, o.work_type_code),
                release_year=o.release_date.year if o.release_date else None,
                date_libelle=o.date_libelle,
                genre=genres.get(o.id),
                rating_average=moyenne,
                rating_count=nombre,
            )
        )
    return resultat


async def genre_principal_par_oeuvre(
    session: AsyncSession, ids: list[uuid.UUID]
) -> dict[uuid.UUID, str]:
    """Premier genre de chaque œuvre (ordre éditorial), en une seule requête."""
    lignes = (
        await session.execute(
            select(WorkGenre.work_id, Genre.slug)
            .join(Genre, Genre.id == WorkGenre.genre_id)
            .where(WorkGenre.work_id.in_(ids))
            .distinct(WorkGenre.work_id)
            .order_by(WorkGenre.work_id, Genre.sort_order, Genre.slug)
        )
    ).all()
    return {work_id: slug for work_id, slug in lignes}


async def relations_de(
    session: AsyncSession, work_id: uuid.UUID
) -> list[tuple[str, Work]]:
    """Toutes les relations d'une œuvre, lues dans le bon sens.

    Le lien n'est stocké qu'une fois, dans un seul sens. Depuis le film on doit
    lire « Adapté de », depuis le livre « Adapté en » — c'est ``inverse_code``
    qui le permet, et c'est ce qui rend le pivot navigable **dans les deux
    sens** sans dupliquer une ligne.
    """
    sortantes = (
        await session.execute(
            select(WorkRelationType.label, Work)
            .join(WorkRelation, WorkRelation.to_work_id == Work.id)
            .join(
                WorkRelationType,
                WorkRelationType.code == WorkRelation.relation_type_code,
            )
            .where(WorkRelation.from_work_id == work_id)
        )
    ).all()

    # Sens inverse : on remonte les relations qui POINTENT vers cette œuvre et
    # on affiche le libellé du type inverse.
    TypeInverse = WorkRelationType.__table__.alias("type_inverse")
    entrantes = (
        await session.execute(
            select(TypeInverse.c.label, Work)
            .join(WorkRelation, WorkRelation.from_work_id == Work.id)
            .join(
                WorkRelationType,
                WorkRelationType.code == WorkRelation.relation_type_code,
            )
            .join(TypeInverse, TypeInverse.c.code == WorkRelationType.inverse_code)
            .where(WorkRelation.to_work_id == work_id)
        )
    ).all()

    return [(label, oeuvre) for label, oeuvre in [*sortantes, *entrantes]]


async def similaires(
    session: AsyncSession, oeuvre: Work, limite: int = 6
) -> list[Work]:
    """Œuvres proches, par genres partagés (F-10).

    Similarité par métadonnées, **zéro apprentissage automatique** : on compte
    les genres en commun et on privilégie la proximité d'époque à égalité. Une
    reco explicable vaut mieux qu'une reco impressionnante qu'on ne peut pas
    justifier devant le commanditaire.
    """
    genres_ids = (
        (
            await session.execute(
                select(WorkGenre.genre_id).where(WorkGenre.work_id == oeuvre.id)
            )
        )
        .scalars()
        .all()
    )
    if not genres_ids:
        return []

    communs = func.count(WorkGenre.genre_id).label("communs")
    requete = (
        select(Work, communs)
        .join(WorkGenre, WorkGenre.work_id == Work.id)
        .where(WorkGenre.genre_id.in_(genres_ids), Work.id != oeuvre.id)
        .group_by(Work.id)
        .order_by(communs.desc(), Work.release_date.desc().nulls_last(), Work.id)
        .limit(limite)
    )
    return [ligne[0] for ligne in (await session.execute(requete)).all()]


async def genres_de(session: AsyncSession, work_id: uuid.UUID) -> list[Genre]:
    return list(
        (
            await session.execute(
                select(Genre)
                .join(WorkGenre, WorkGenre.genre_id == Genre.id)
                .where(WorkGenre.work_id == work_id)
                .order_by(Genre.sort_order)
            )
        )
        .scalars()
        .all()
    )
