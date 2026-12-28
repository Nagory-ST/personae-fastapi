"""Fiches Personne — le croisement inter-domaines (F-07).

C'est l'écran qui porte la promesse du produit : un auteur y montre ses livres
**et** les films qui en sont tirés, un acteur ses films et ses séries. La
filmographie est donc groupée par rôle, pas aplatie en une liste unique.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Credit, CreditRole, Person, Work
from app.schemas.catalog import PersonDetailOut
from app.services import catalogue

router = APIRouter(prefix="/persons", tags=["catalogue"])


@router.get("", response_model=dict)
async def lister(
    role: str | None = None,
    limite: int = Query(default=24, ge=1, le=100),
    decalage: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> dict:
    requete = select(Person)
    compte = select(func.count(func.distinct(Person.id)))
    if role:
        jointure = select(Credit.person_id).where(Credit.credit_role_code == role)
        requete = requete.where(Person.id.in_(jointure))
        compte = compte.where(Person.id.in_(jointure))

    total = (await session.execute(compte)).scalar_one()
    personnes = (
        (
            await session.execute(
                requete.order_by(Person.full_name_norm).limit(limite).offset(decalage)
            )
        )
        .scalars()
        .all()
    )
    return {
        "items": [
            {"id": p.id, "full_name": p.full_name, "role": None, "character_name": None}
            for p in personnes
        ],
        "total": total,
        "limite": limite,
        "decalage": decalage,
    }


@router.get("/{person_id}", response_model=PersonDetailOut)
async def fiche(
    person_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> PersonDetailOut:
    personne = (
        await session.execute(select(Person).where(Person.id == person_id))
    ).scalar_one_or_none()
    if personne is None:
        # Fiche fusionnée dans une autre (console) : l'ancien lien reste bon.
        personne = await session.scalar(
            select(Person).where(
                Person.attributes.contains({"anciens": [str(person_id)]})
            )
        )
    if personne is None:
        raise HTTPException(status_code=404, detail="Personne introuvable.")

    lignes = (
        await session.execute(
            select(CreditRole.label, Work)
            .join(Credit, Credit.work_id == Work.id)
            .join(CreditRole, CreditRole.code == Credit.credit_role_code)
            .where(Credit.person_id == personne.id)
            .order_by(
                CreditRole.sort_order, Work.release_date.desc().nulls_last(), Work.id
            )
        )
    ).all()

    libelles = await catalogue.libelles_types(session)
    par_role: dict[str, list] = {}
    for label_role, oeuvre in lignes:
        par_role.setdefault(label_role, []).append(oeuvre)

    filmographie = {
        label: await catalogue.cartes(session, oeuvres, libelles)
        for label, oeuvres in par_role.items()
    }

    return PersonDetailOut(
        id=personne.id,
        full_name=personne.full_name,
        bio=personne.bio,
        birth_date=personne.birth_date,
        death_date=personne.death_date,
        filmographie=filmographie,
        # Une œuvre où quelqu'un est à la fois acteur et réalisateur ne compte
        # qu'une fois : sinon le chiffre affiché contredirait la liste visible.
        nb_oeuvres=len({o.id for _, o in lignes}),
    )
