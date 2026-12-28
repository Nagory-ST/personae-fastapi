"""Organisation de l'équipe : projets, lots, tâches, notes (lot AD4).

Tables de la console seule : le rôle de l'API publique n'y a aucun droit.
« Ce qui bloque l'ouverture » n'est pas une table : c'est une tâche marquée
``bloquant`` et pas encore faite.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import Timestamps, UUIDPrimaryKey


def _vers(cible: str, suppression: str, **plus):
    return mapped_column(
        UUID(as_uuid=True), ForeignKey(cible, ondelete=suppression), **plus
    )


class EquipeProjet(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "equipe_projet"

    nom: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    # Texte libre : « avril 2027 (estimé) » n'est pas une date.
    echeance: Mapped[str | None] = mapped_column(String(60))
    archive: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false"), default=False
    )


class EquipeLot(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "equipe_lot"

    projet_id: Mapped[uuid.UUID] = _vers(
        "equipe_projet.id", "CASCADE", nullable=False, index=True
    )
    nom: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    etat: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=text("'a_venir'"), default="a_venir"
    )
    echeance: Mapped[str | None] = mapped_column(String(60))
    position: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "etat IN ('a_venir', 'en_cours', 'fait')", name="ck_equipe_lot_etat"
        ),
    )


class EquipeTache(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "equipe_tache"

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    lot_id: Mapped[uuid.UUID | None] = _vers("equipe_lot.id", "SET NULL", index=True)
    statut: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=text("'a_faire'"), default="a_faire"
    )
    priorite: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=text("'normale'"), default="normale"
    )
    bloquant: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false"), default=False
    )
    responsable_id: Mapped[uuid.UUID | None] = _vers("admin_account.id", "SET NULL")
    echeance: Mapped[date | None] = mapped_column(Date, index=True)
    fait_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "statut IN ('a_faire', 'en_cours', 'a_verifier', 'fait')",
            name="ck_equipe_tache_statut",
        ),
        CheckConstraint(
            "priorite IN ('haute', 'normale', 'basse')", name="ck_equipe_tache_priorite"
        ),
        CheckConstraint(
            "(statut = 'fait') = (fait_le IS NOT NULL)", name="ck_equipe_tache_fait"
        ),
    )


class EquipeNote(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "equipe_note"

    titre: Mapped[str] = mapped_column(String(200), nullable=False)
    texte: Mapped[str | None] = mapped_column(Text)
    etiquette: Mapped[str | None] = mapped_column(String(40))
    auteur_id: Mapped[uuid.UUID | None] = _vers("admin_account.id", "SET NULL")
    # La tâche tirée de la note : la note reste, avec son lien.
    tache_id: Mapped[uuid.UUID | None] = _vers("equipe_tache.id", "SET NULL")
