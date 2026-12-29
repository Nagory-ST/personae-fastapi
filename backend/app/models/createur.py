"""Créateurs référencés (lot CR). Trois tables, pour que chaque API n'écrive que
ce qui la regarde :

- ``createur_demande`` : ce que le membre propose. Écrite par l'API publique ;
- ``fiche_createur`` : la version EN LIGNE et la dernière décision. Console seule ;
- ``createur_accord`` : les accords des fondateurs. Console seule.

L'état affiché n'est jamais stocké : il se déduit (``app/services/createurs.py``).
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import Timestamps


def _compte() -> Mapped[uuid.UUID]:
    return mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        primary_key=True,
    )


class CreateurDemande(Timestamps, Base):
    __tablename__ = "createur_demande"

    user_id: Mapped[uuid.UUID] = _compte()
    nom: Mapped[str] = mapped_column(String(80), nullable=False)
    texte: Mapped[str | None] = mapped_column(String(400))
    lien: Mapped[str] = mapped_column(String(300), nullable=False)
    domaines: Mapped[list] = mapped_column(JSONB, nullable=False)
    # Pour les fondateurs seulement, jamais publié.
    message: Mapped[str | None] = mapped_column(String(500))
    # À afficher sur la page officielle. Prouve le contrôle du lien, rien de plus.
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    code_expire: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class FicheCreateur(Timestamps, Base):
    __tablename__ = "fiche_createur"

    user_id: Mapped[uuid.UUID] = _compte()
    # Personne du catalogue proposée par la console, puis celle de la version en
    # ligne. Pas de cascade : une personne reliée ne se supprime pas.
    person_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("person.id"), unique=True
    )
    person_id_validee: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("person.id"), unique=True
    )
    # La version en ligne. `validee_le` vide = rien en ligne.
    adresse: Mapped[str | None] = mapped_column(String(80), unique=True)
    nom: Mapped[str | None] = mapped_column(String(80))
    texte: Mapped[str | None] = mapped_column(String(400))
    lien: Mapped[str | None] = mapped_column(String(300))
    domaines: Mapped[list | None] = mapped_column(JSONB(none_as_null=True))
    empreinte_validee: Mapped[str | None] = mapped_column(String(32))
    validee_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Dernier refus ou dernière révocation, et la demande qu'elle visait : une
    # demande modifiée depuis redevient une demande.
    decision: Mapped[str | None] = mapped_column(String(10))
    decision_empreinte: Mapped[str | None] = mapped_column(String(32))
    motif: Mapped[str | None] = mapped_column(Text)
    decidee_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "decision IN ('refusee', 'revoquee')", name="ck_fiche_createur_decision"
        ),
        CheckConstraint(
            "validee_le IS NULL OR (adresse IS NOT NULL AND nom IS NOT NULL"
            " AND lien IS NOT NULL AND domaines IS NOT NULL"
            " AND empreinte_validee IS NOT NULL)",
            name="ck_fiche_createur_en_ligne",
        ),
    )


class CreateurAccord(Base):
    """Un fondateur, une voix : garanti par la clé."""

    __tablename__ = "createur_accord"

    user_id: Mapped[uuid.UUID] = _compte()
    admin_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admin_account.id", ondelete="CASCADE"),
        primary_key=True,
    )
    empreinte: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
