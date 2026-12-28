"""Schémas partagés.

Principe (ADR §3) : **rien ne sort de la base sans passer par un schéma
explicite**. Sérialiser directement un modèle SQLAlchemy exposerait tôt ou tard
une empreinte de mot de passe ou une adresse électronique — pas par malveillance,
par ajout d'un champ que personne n'a repensé à filtrer.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class Base(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Page(Base):
    """Enveloppe de pagination, identique sur toutes les listes."""

    total: int
    limite: int
    decalage: int


class GenreOut(Base):
    slug: str
    label: str


class SourceOut(Base):
    code: str
    label: str
    # Mention exigée par la licence de la source. Affichée sur la fiche et dans
    # « À propos » — c'est une condition d'usage, pas une politesse (RG-23).
    attribution_text: str
    url: str | None = None


class ResumeOut(Base):
    """Ce que CC BY-SA oblige à dire sous un résumé tiré de Wikipédia."""

    langue: str
    article: str
    url: str
    licence_url: str
    raccourci: bool
    modifie: bool


class SourceUtiliseeOut(SourceOut):
    """Source citée dans le pied de page : seulement si une fiche l'utilise."""

    nb_oeuvres: int


class PersonBrefOut(Base):
    id: uuid.UUID
    full_name: str
    # Rôle tenu sur l'œuvre depuis laquelle on regarde cette personne.
    role: str | None = None
    character_name: str | None = None


class CouvertureOut(Base):
    """De quoi dessiner une couverture, partout de la même façon."""

    # Image de medias/ambiances/, sans l'extension : « desert-2 ».
    ambiance: str
    createur: str | None = None
    annee: str | None = None
    documentaire: bool = False


class WorkBrefOut(Base):
    """Œuvre en version carte — ce que `WorkCard` a besoin de connaître."""

    id: uuid.UUID
    slug: str
    title: str
    type: str
    type_label: str
    release_year: int | None
    # « 431 av. J.-C. », quand l'année ne s'écrit pas en date.
    date_libelle: str | None = None
    # Premier genre de l'œuvre dans l'ordre éditorial : il choisit la couleur
    # d'accent. Nul si l'œuvre n'a aucun genre.
    genre: str | None = None
    couverture: CouvertureOut
    # Calculées, jamais stockées : c'est la parade au défaut des maquettes,
    # où les compteurs étaient écrits en dur et se contredisaient d'un écran
    # à l'autre.
    rating_average: Decimal | None = None
    rating_count: int = 0


class NoteDistribution(Base):
    """Répartition des notes d'une œuvre, par tranche entière."""

    tranche: int = Field(ge=0, le=10)
    nombre: int


class MessageOut(Base):
    message: str


__all__ = [
    "Base",
    "GenreOut",
    "MessageOut",
    "NoteDistribution",
    "Page",
    "PersonBrefOut",
    "ResumeOut",
    "SourceOut",
    "WorkBrefOut",
    "date",
    "datetime",
]
