"""Tables de référence (types, rôles, genres, sources) : ajoute ce qui manque.

Le jeu de démonstration les remplit, mais il est interdit sur une base exposée.
Rejouable : ne modifie ni n'efface rien, un genre renommé dans la console le reste.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CreditRole,
    ExternalSource,
    Genre,
    WorkRelationType,
    WorkType,
)
from app.seed.seed import charger, uid


async def completer(session: AsyncSession) -> None:
    ref = charger("reference.json")
    for modele, cle in (
        (WorkType, "work_types"),
        (CreditRole, "credit_roles"),
        (WorkRelationType, "work_relation_types"),
        (ExternalSource, "external_sources"),
    ):
        colonnes = {c.name for c in modele.__table__.columns}
        lignes = [{k: v for k, v in x.items() if k in colonnes} for x in ref[cle]]
        await session.execute(insert(modele).values(lignes).on_conflict_do_nothing())
    # À la suite des genres existants : la console a pu changer leur ordre.
    connus = set(await session.scalars(select(Genre.slug)))
    fin = await session.scalar(select(func.coalesce(func.max(Genre.sort_order), 0)))
    nouveaux = [g for g in ref["genres"] if g["slug"] not in connus]
    session.add_all(
        Genre(
            id=uid("genre", g["slug"]), slug=g["slug"], label=g["label"], sort_order=n
        )
        for n, g in enumerate(nouveaux, fin + 1)
    )
    await session.flush()
