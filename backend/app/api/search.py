"""Recherche (F-08) — lexicale, jamais sémantique.

Deux mécanismes complémentaires, tous deux dans PostgreSQL (ADR D-09) :
- **plein texte** sur le vecteur généré, pour les mots entiers ;
- **trigramme** sur les titres normalisés, qui rattrape les fautes de frappe
  et les accents (« etranger » trouve « L'Étranger »).

**En mode `frozen` la recherche ne sort JAMAIS sur le réseau.** Une requête
sans résultat local renvoie une liste vide et un message honnête, jamais une
tentative d'appel distant : c'est ce qui rend la démonstration insensible au
réseau (ADR D-15 révisée).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Person, Work
from app.schemas.catalog import ResultatRecherche
from app.schemas.common import PersonBrefOut
from app.services import catalogue
from app.services.recherche import normaliser

router = APIRouter(tags=["catalogue"])

# En deçà de deux caractères, une recherche ramènerait la moitié du catalogue.
LONGUEUR_MINIMALE = 2
# Seuil de similarité trigramme. 0,2 est permissif : mieux vaut proposer un
# résultat approchant que de ne rien renvoyer sur une faute de frappe.
SEUIL_TRIGRAMME = 0.2
PROCHE = "%"  # opérateur de similarité : le seul que l'index trigramme serve


@router.get("/search", response_model=ResultatRecherche)
async def rechercher(
    q: str = Query(min_length=0, max_length=200),
    limite: int = Query(default=12, ge=1, le=50),
    session: AsyncSession = Depends(get_session),
) -> ResultatRecherche:
    terme = q.strip()
    if len(terme) < LONGUEUR_MINIMALE:
        return ResultatRecherche(oeuvres=[], personnes=[], total=0)

    normalise = normaliser(terme)
    # Seuil de `%`, pour cette transaction seulement.
    await session.execute(
        select(
            func.set_config("pg_trgm.similarity_threshold", str(SEUIL_TRIGRAMME), True)
        )
    )

    oeuvres = list(
        (
            await session.execute(
                select(Work)
                .where(
                    or_(
                        Work.search_vector.op("@@")(
                            func.plainto_tsquery("french", terme)
                        ),
                        Work.title_norm.op(PROCHE)(normalise),
                        Work.title_norm.like(f"%{normalise}%"),
                    )
                )
                .order_by(func.similarity(Work.title_norm, normalise).desc(), Work.id)
                .limit(limite)
            )
        )
        .scalars()
        .all()
    )

    personnes = list(
        (
            await session.execute(
                select(Person)
                .where(
                    or_(
                        Person.search_vector.op("@@")(
                            func.plainto_tsquery("french", terme)
                        ),
                        Person.full_name_norm.op(PROCHE)(normalise),
                        Person.full_name_norm.like(f"%{normalise}%"),
                    )
                )
                .order_by(
                    func.similarity(Person.full_name_norm, normalise).desc(), Person.id
                )
                .limit(limite)
            )
        )
        .scalars()
        .all()
    )

    return ResultatRecherche(
        oeuvres=await catalogue.cartes(session, oeuvres),
        personnes=[
            PersonBrefOut(
                id=p.id, full_name=p.full_name, role=None, character_name=None
            )
            for p in personnes
        ],
        total=len(oeuvres) + len(personnes),
    )
