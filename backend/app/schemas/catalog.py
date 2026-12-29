"""Schémas du catalogue : œuvres, personnes, recherche."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from app.schemas.common import (
    Base,
    CouvertureOut,
    GenreOut,
    NoteDistribution,
    PersonBrefOut,
    ResumeOut,
    SourceOut,
    WorkBrefOut,
)


class RelationOut(Base):
    """Lien vers une autre œuvre — le pivot livre ↔ adaptation.

    ``label`` porte le sens dans le SENS DE LECTURE : depuis le film on lit
    « Adapté de », depuis le livre « Adapté en ». Le lien n'est stocké qu'une
    fois ; c'est l'affichage qui l'inverse (``work_relation_type.inverse_code``).
    """

    label: str
    work: WorkBrefOut


class AvisOut(Base):
    id: uuid.UUID
    rating: Decimal
    body: str | None
    created_at: date
    auteur_pseudo: str
    auteur_id: uuid.UUID
    # Adresse de sa page de créateur, si elle est en ligne et son profil public.
    auteur_createur: str | None = None


class WorkDetailOut(Base):
    id: uuid.UUID
    slug: str
    title: str
    original_title: str | None
    type: str
    type_label: str
    couverture: CouvertureOut
    synopsis: str | None
    release_date: date | None
    # `day` ou `year` : l'affichage ne doit pas inventer un jour pour un livre
    # dont on ne connaît que l'année.
    date_precision: str
    date_libelle: str | None
    original_language: str | None
    runtime_minutes: int | None
    attributes: dict

    genres: list[GenreOut]
    credits: list[PersonBrefOut]
    relations: list[RelationOut]
    similaires: list[WorkBrefOut]
    avis: list[AvisOut]

    rating_average: Decimal | None
    rating_count: int
    distribution: list[NoteDistribution]

    sources: list[SourceOut]
    # Nul si le synopsis est de nous.
    resume: ResumeOut | None

    # État de l'utilisateur connecté sur cette œuvre, si quelqu'un l'est.
    ma_note: Decimal | None = None
    mon_avis: str | None = None
    # Motif du retrait par la modération, servi à l'auteur seul (AD3).
    mon_avis_retire: str | None = None
    # Créateur crédité sur cette œuvre : il ne la note pas (lot CR).
    ma_propre_oeuvre: bool = False
    mon_statut_collection: str | None = None
    dans_ma_vitrine: bool = False
    # Vitrine à 4 œuvres : la fiche le dit AVANT le clic plutôt que d'essuyer un refus.
    vitrine_pleine: bool = False


class PersonDetailOut(Base):
    id: uuid.UUID
    full_name: str
    bio: str | None
    birth_date: date | None
    death_date: date | None
    # Groupées par rôle : « Réalisation », « Interprétation », « Écriture ».
    # C'est ce qui rend le croisement lisible pour quelqu'un qui écrit ET
    # réalise, ou qui joue dans un film tiré du livre d'un autre.
    filmographie: dict[str, list[WorkBrefOut]]
    nb_oeuvres: int


class ResultatRecherche(Base):
    oeuvres: list[WorkBrefOut]
    personnes: list[PersonBrefOut]
    total: int
