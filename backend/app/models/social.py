"""Contribution et social minimal : avis, collection, follows.

Frontière SOURCÉ / COMMUNAUTAIRE (ADR D-10) : tout ce qui se trouve ici est
**écrit par un humain** et n'est jamais écrasé par un import. Un
rafraîchissement de métadonnées ne touche pas une seule ligne de ce fichier.
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.base import Timestamps, UUIDPrimaryKey


class Review(UUIDPrimaryKey, Timestamps, Base):
    """Note et avis d'un utilisateur sur une œuvre.

    Échelle **/10 au pas de 0,1** (Q-06) : c'est ce que les maquettes de
    Kévin affichent déjà (9.2, 9.0, 8.9). ``NUMERIC(3,1)`` est exact — un
    ``float`` ferait dériver les moyennes, et une moyenne fausse devant le
    commanditaire est exactement ce qu'on veut éviter.

    Le passage à des étoiles resterait possible depuis /10 ; l'inverse non.
    """

    __tablename__ = "review"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        nullable=False,
    )
    rating: Mapped[Decimal] = mapped_column(Numeric(3, 1), nullable=False)
    # Texte BRUT. L'échappement est fait au rendu, jamais au stockage
    # (ADR §3.7) : stocker de l'HTML échappé rend le contenu inexploitable
    # et masque les injections au lieu de les neutraliser.
    body: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'publie'")
    )
    # Visible par l'auteur : un retrait sans motif est incompréhensible.
    removal_reason: Mapped[str | None] = mapped_column(Text)

    user: Mapped["AppUser"] = relationship(back_populates="reviews")  # noqa: F821

    __table_args__ = (
        # RG : un seul avis par utilisateur et par œuvre, modifiable.
        UniqueConstraint("user_id", "work_id", name="uq_review_user_work"),
        CheckConstraint("rating >= 0 AND rating <= 10", name="ck_review_rating_bornes"),
        CheckConstraint("status IN ('publie', 'retire')", name="ck_review_status"),
        CheckConstraint(
            "body IS NULL OR length(body) <= 5000", name="ck_review_body_taille"
        ),
        # Sert le calcul des moyennes et des distributions par œuvre : c'est
        # la requête la plus fréquente de la fiche.
        Index("ix_review_work_status", "work_id", "status"),
        Index("ix_review_user_created", "user_id", "created_at"),
        # Fil d'accueil : les derniers avis, sans trier tous ceux des comptes suivis.
        Index("ix_review_created", "created_at"),
    )


class CollectionEntry(UUIDPrimaryKey, Base):
    """Entrée de collection : vu / à voir, favori, coup de cœur.

    ``status``, ``is_favorite`` et ``is_highlight`` sont trois dimensions
    **distinctes** : un livre peut être « à lire » ET coup de cœur (offert par
    quelqu'un dont on suit les goûts). Les fondre en un seul champ aurait
    forcé des choix absurdes à l'usage.
    """

    __tablename__ = "collection_entry"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'to_consume'")
    )
    is_favorite: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    is_highlight: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("user_id", "work_id", name="uq_collection_user_work"),
        CheckConstraint(
            "status IN ('to_consume', 'consumed', 'dropped')",
            name="ck_collection_status",
        ),
        # Une entrée « consommée » sans date, ou une date sans le statut,
        # produirait des statistiques de profil incohérentes.
        CheckConstraint(
            "(status = 'consumed') = (consumed_at IS NOT NULL)",
            name="ck_collection_consumed_coherent",
        ),
        Index("ix_collection_user_status", "user_id", "status"),
    )


class Follow(Base):
    """Suivi d'un compte par un autre. Non réciproque (F-13)."""

    __tablename__ = "follow"

    follower_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        primary_key=True,
    )
    followee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        primary_key=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("follower_id <> followee_id", name="ck_follow_pas_soi_meme"),
        # Le fil d'accueil lit « qui suit ce compte » dans ce sens-là.
        Index("ix_follow_followee", "followee_id"),
    )
