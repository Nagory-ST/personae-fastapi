"""Catalogue : œuvres, personnes, crédits, genres, relations, thèmes.

Le cœur de Personae. Deux partis pris structurants de l'ADR :

- **D-05 — polymorphie par table unique + JSONB discriminé.** Un film, une
  série et un livre partagent 80 % de leurs champs ; les 20 % restants vivent
  dans ``attributes``, validé par Pydantic selon le type. Trois tables
  séparées auraient triplé chaque requête transverse — or le transverse est
  précisément la promesse du produit.
- **D-06 — énumérations en tables de référence**, pas en ``ENUM``
  PostgreSQL : ajouter « musique » un jour doit être un INSERT, pas une
  migration de type.

``WORK_RELATION`` porte le pivot livre ↔ adaptation : c'est l'étape 5 du
scénario de démonstration, et ce que ni Letterboxd ni Goodreads ne font.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import Computed

from app.db import Base
from app.models.base import Timestamps, UUIDPrimaryKey

# --------------------------------------------------------------------------
# Tables de référence
# --------------------------------------------------------------------------


class WorkType(Base):
    """Type d'œuvre : film, série, livre. Musique et podcast : plus tard."""

    __tablename__ = "work_type"

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    # Permet de préparer un type sans l'exposer dans l'interface — c'est ce
    # qui tient le filtre Explorer Livres masqué tant que son mapping de
    # genres n'est pas jugé suffisant (risque B-09 du plan).
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )


class WorkSubtype(Base):
    """Sous-type léger (facette), pas une catégorie à part entière.

    Le brief demande explicitement de ne pas alourdir l'arborescence.
    """

    __tablename__ = "work_subtype"

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    work_type_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("work_type.code"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )


class CreditRole(Base):
    """Rôle d'une personne sur une œuvre : réalisateur, acteur, auteur."""

    __tablename__ = "credit_role"

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    # NULL = le rôle s'applique à tous les types d'œuvre.
    applies_to_type: Mapped[str | None] = mapped_column(
        String(30), ForeignKey("work_type.code")
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )


class WorkRelationType(Base):
    """Type de lien entre deux œuvres : adapté_de, suite_de, contient."""

    __tablename__ = "work_relation_type"

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    # Permet d'afficher le lien dans les deux sens sans stocker deux lignes :
    # « adapté_de » ↔ « adapté_en ». Le pivot de la démo se lit donc du film
    # vers le livre ET du livre vers le film.
    inverse_code: Mapped[str | None] = mapped_column(String(30))


class Genre(UUIDPrimaryKey, Base):
    __tablename__ = "genre"

    slug: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )


class Theme(UUIDPrimaryKey, Base):
    """Regroupement éditorial (« sélection de la semaine » de l'accueil)."""

    __tablename__ = "theme"

    slug: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_published: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )


# --------------------------------------------------------------------------
# Entités principales
# --------------------------------------------------------------------------


class Work(UUIDPrimaryKey, Timestamps, Base):
    """Une œuvre : film, série ou livre."""

    __tablename__ = "work"

    # Adresse publique de la fiche. Unique corbeille comprise, et jamais
    # recalculée quand le titre change : un lien partagé doit rester bon.
    slug: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    work_type_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("work_type.code"), nullable=False, index=True
    )
    work_subtype_code: Mapped[str | None] = mapped_column(
        String(30), ForeignKey("work_subtype.code")
    )

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    # Normalisé côté application (minuscules, accents retirés) : c'est ce que
    # l'index trigram indexe, pour que « la la land » trouve « La La Land ».
    title_norm: Mapped[str] = mapped_column(String(500), nullable=False)
    original_title: Mapped[str | None] = mapped_column(String(500))
    # Précision variable assumée : un livre peut n'avoir qu'une année.
    release_date: Mapped[date | None] = mapped_column(Date)
    # Ce qu'un champ date ne sait pas écrire : « 431 av. J.-C. ».
    date_libelle: Mapped[str | None] = mapped_column(String(40))
    original_language: Mapped[str | None] = mapped_column(String(8))
    # Écrit maison, ou extrait de Wikipédia : dans ce cas une référence
    # `wikipedia` existe et la fiche cite l'article (RG-27, amendée le 28/12/2026).
    synopsis: Mapped[str | None] = mapped_column(Text)

    # Image d'ambiance choisie dans la console. Nulle : tirée de la table ou des
    # genres (app/services/couverture.py).
    ambiance: Mapped[str | None] = mapped_column(String(20))

    # Pour les vraies affiches, une fois les licences signées (docs/VISUELS.md).
    # D'ici là, rien ne les lit.
    poster_url: Mapped[str | None] = mapped_column(String(1000))
    poster_path: Mapped[str | None] = mapped_column(String(500))

    runtime_minutes: Mapped[int | None] = mapped_column(Integer)
    # Champs propres au type : nb de pages et ISBN pour un livre, nb de
    # saisons pour une série. Validé par Pydantic à l'écriture.
    attributes: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )

    # Colonne générée par PostgreSQL : impossible de la désynchroniser du
    # contenu, contrairement à un trigger ou à une mise à jour applicative.
    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('french', coalesce(title, '') || ' ' "
            "|| coalesce(original_title, '') || ' ' || coalesce(synopsis, ''))",
            persisted=True,
        ),
    )

    is_manual: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )

    # --- Console (lot AD2) ---
    # Date de mise à la corbeille. L'API publique ne voit JAMAIS ces œuvres :
    # filtre unique dans app/core/corbeille.py.
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Augmente à chaque enregistrement de la fiche, genres et crédits compris
    # (`updated_at` ne bouge que si la ligne `work` change) : c'est ce qui
    # détecte que deux personnes modifient la même fiche.
    version: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("1")
    )

    genres: Mapped[list["WorkGenre"]] = relationship(
        back_populates="work", cascade="all, delete-orphan"
    )
    credits: Mapped[list["Credit"]] = relationship(
        back_populates="work", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_work_search_vector", "search_vector", postgresql_using="gin"),
        Index(
            "ix_work_title_norm_trgm",
            "title_norm",
            postgresql_using="gin",
            postgresql_ops={"title_norm": "gin_trgm_ops"},
        ),
        Index("ix_work_type_release", "work_type_code", "release_date"),
    )


class Person(UUIDPrimaryKey, Timestamps, Base):
    """Une personne : acteur ou auteur.

    ``photo_url`` / ``photo_path`` restent NULL en démo : **zéro photo réelle
    de personne** (droit à l'image, CDC §8). Les fiches s'appuient sur la
    typographie et les initiales, comme les maquettes le font déjà.
    """

    __tablename__ = "person"

    full_name: Mapped[str] = mapped_column(String(300), nullable=False)
    full_name_norm: Mapped[str] = mapped_column(String(300), nullable=False)
    bio: Mapped[str | None] = mapped_column(Text)
    birth_date: Mapped[date | None] = mapped_column(Date)
    death_date: Mapped[date | None] = mapped_column(Date)
    photo_url: Mapped[str | None] = mapped_column(String(1000))
    photo_path: Mapped[str | None] = mapped_column(String(500))
    attributes: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb")
    )
    search_vector: Mapped[str | None] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('french', coalesce(full_name, '') || ' ' "
            "|| coalesce(bio, ''))",
            persisted=True,
        ),
    )

    credits: Mapped[list["Credit"]] = relationship(back_populates="person")

    __table_args__ = (
        Index("ix_person_search_vector", "search_vector", postgresql_using="gin"),
        Index(
            "ix_person_name_norm_trgm",
            "full_name_norm",
            postgresql_using="gin",
            postgresql_ops={"full_name_norm": "gin_trgm_ops"},
        ),
        CheckConstraint(
            "death_date IS NULL OR birth_date IS NULL OR death_date >= birth_date",
            name="ck_person_dates_coherentes",
        ),
    )


class Credit(UUIDPrimaryKey, Base):
    """Participation d'une personne à une œuvre."""

    __tablename__ = "credit"

    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        nullable=False,
    )
    person_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("person.id", ondelete="CASCADE"),
        nullable=False,
    )
    credit_role_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("credit_role.code"), nullable=False
    )
    character_name: Mapped[str | None] = mapped_column(String(200))
    display_order: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )

    work: Mapped["Work"] = relationship(back_populates="credits")
    person: Mapped["Person"] = relationship(back_populates="credits")

    __table_args__ = (
        # Une même personne peut être actrice ET réalisatrice d'un film, mais
        # pas deux fois actrice du même film pour le même personnage.
        UniqueConstraint(
            "work_id",
            "person_id",
            "credit_role_code",
            "character_name",
            name="uq_credit_unique",
        ),
        Index("ix_credit_person_role", "person_id", "credit_role_code"),
        Index("ix_credit_work_order", "work_id", "display_order"),
    )


class WorkGenre(Base):
    __tablename__ = "work_genre"

    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        primary_key=True,
    )
    genre_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("genre.id", ondelete="CASCADE"),
        primary_key=True,
    )

    work: Mapped["Work"] = relationship(back_populates="genres")
    genre: Mapped["Genre"] = relationship()


class WorkTheme(Base):
    __tablename__ = "work_theme"

    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        primary_key=True,
    )
    theme_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("theme.id", ondelete="CASCADE"),
        primary_key=True,
    )
    position: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )


class WorkRelation(UUIDPrimaryKey, Base):
    """Lien entre deux œuvres — le pivot livre ↔ adaptation.

    Table auto-référentielle : rien n'empêche naturellement un cycle
    (A contient B contient A). D'où la contrainte ``from <> to``, l'unicité du
    triplet, et une profondeur de parcours **bornée en dur côté application**
    (2 niveaux). Aucun ``WITH RECURSIVE`` sans limite.
    """

    __tablename__ = "work_relation"

    from_work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        nullable=False,
    )
    to_work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        nullable=False,
    )
    relation_type_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("work_relation_type.code"), nullable=False
    )
    position: Mapped[int | None] = mapped_column(Integer)

    __table_args__ = (
        CheckConstraint(
            "from_work_id <> to_work_id", name="ck_work_relation_pas_de_boucle"
        ),
        UniqueConstraint(
            "from_work_id",
            "to_work_id",
            "relation_type_code",
            name="uq_work_relation",
        ),
        Index("ix_work_relation_from", "from_work_id"),
        Index("ix_work_relation_to", "to_work_id"),
    )
