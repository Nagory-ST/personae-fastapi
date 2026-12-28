"""Comptes, consentements, journal d'effacement.

RGPD (CDC §6bis, Q-08 tranchée : **suppression dure**). Le schéma d'effacement
se conçoit maintenant, même si l'activation self-service est reportée : le
rattraper plus tard coûterait une refonte, et ce report est inscrit au GATE
PRODUCTION, pas oublié.
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    PrimaryKeyConstraint,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import get_settings
from app.db import Base
from app.models.base import Timestamps, UUIDPrimaryKey

# Valeurs permises de `app_user.avatar` (lot U) : les motifs du service, et « image ».
AVATARS = (
    "masque",
    "bobine",
    "plume",
    "vinyle",
    "clap",
    "loupe",
    "lune",
    "coeur",
    "casque",
    "camera",
    "image",
)
AVATARS_SQL = ", ".join(f"'{a}'" for a in AVATARS)


class AppUser(UUIDPrimaryKey, Timestamps, Base):
    """Compte utilisateur.

    Nommé ``app_user`` et non ``user`` : ``USER`` est un mot réservé
    PostgreSQL (c'est une fonction), et ``SELECT * FROM user`` échoue.
    """

    __tablename__ = "app_user"

    email: Mapped[str] = mapped_column(String(320), nullable=False)
    pseudo: Mapped[str] = mapped_column(String(50), nullable=False)
    # bcrypt. N'est jamais exposé par un schéma de sortie, jamais journalisé.
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(100))
    bio: Mapped[str | None] = mapped_column(Text)
    # `server_default` et pas seulement `default` : `default` n'est appliqué
    # que par l'ORM. Sans valeur côté base, tout INSERT direct échoue — donc
    # le seed du jeu de démo, les migrations de données et le SQL d'exploitation.
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"), default=True
    )
    # AD1 : affiche le lien « Console » à côté du profil, RIEN d'autre. Aucun
    # droit n'en dépend ; posé en ligne de commande seulement (app/admin/cli.py).
    # Pas de `default` Python : le rôle de l'API publique n'a pas le droit
    # d'écrire cette colonne, l'INSERT ne doit donc pas la nommer.
    lien_console: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false")
    )

    # AD3 : abonnement. Changé seulement par la console (l'API publique n'a pas le
    # droit d'écrire la colonne) ; aucun paiement ici. « Créateur » n'est PAS une
    # formule : c'est un référencement validé par les deux fondateurs (lot CR).
    formule: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=text("'gratuite'")
    )

    # --- Profil et personnalisation (lot P, 17/12/2026) ---------------------
    # Privé PAR DÉFAUT (décision de Kévin pour la bêta) : rendre son profil
    # public est un geste explicite, jamais un réglage subi.
    visibilite: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=text("'prive'"), default="prive"
    )
    # Genre dont le profil emprunte la couleur et le motif. (Lot P : « aucune
    # image téléversée » ; décision renversée par Kévin le 18/12 pour l'avatar,
    # lot U — voir `avatar` ci-dessous et le GATE PRODUCTION.)
    banniere_genre: Mapped[str | None] = mapped_column(String(50))
    # Réglages d'affichage (échelle, mouvement, densité) et goûts déclarés
    # (domaines, genres). Côté serveur : ils suivent le compte d'un appareil
    # à l'autre, et rien n'est stocké dans le navigateur.
    reglages: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )
    gouts: Mapped[dict] = mapped_column(
        JSONB, nullable=False, server_default=text("'{}'::jsonb"), default=dict
    )

    # --- Avatar (lot U, 18/12/2026, demande de Kévin) -------------------------
    # None = motif par défaut (tiré de l'identifiant) ; un code de motif dessiné ;
    # ou « image » = photo importée, rangée dans `avatar_image`. La version
    # (empreinte du fichier) entre dans l'URL de l'image pour casser le cache.
    avatar: Mapped[str | None] = mapped_column(String(30))
    avatar_version: Mapped[str | None] = mapped_column(String(16))
    # Lot U2 : bannière importée (None = bannière dessinée du genre). Le genre
    # garde son rôle : couleurs du thème assorti et du halo.
    banniere_version: Mapped[str | None] = mapped_column(String(16))

    reviews: Mapped[list["Review"]] = relationship(  # noqa: F821
        back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def console_url(self) -> str | None:
        """Adresse de la console, pour les seuls comptes qui portent le lien."""
        return (get_settings().admin_url or None) if self.lien_console else None

    @property
    def avatar_vue(self) -> dict:
        """Ce que voit le titulaire (session) : son choix, ou le motif par défaut."""
        from app.services.avatar import vue_avatar

        return vue_avatar(self, visible=True)

    __table_args__ = (
        CheckConstraint(
            "visibilite IN ('prive', 'public')", name="ck_app_user_visibilite"
        ),
        CheckConstraint(
            f"avatar IS NULL OR avatar IN ({AVATARS_SQL})", name="ck_app_user_avatar"
        ),
        CheckConstraint("formule IN ('gratuite', 'prime')", name="ck_app_user_formule"),
        # Unicité insensible à la casse : « Kevin » et « kevin » sont le même
        # pseudo. Un index fonctionnel unique, pas une contrainte de colonne.
        Index("uq_app_user_email_lower", func.lower(email), unique=True),
        Index("uq_app_user_pseudo_lower", func.lower(pseudo), unique=True),
    )


class UserConsent(UUIDPrimaryKey, Base):
    """Traçabilité des consentements (RGPD — preuve du recueil)."""

    __tablename__ = "user_consent"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    purpose: Mapped[str] = mapped_column(String(50), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(20), nullable=False)
    granted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ErasureLog(UUIDPrimaryKey, Base):
    """Journal des effacements (Art. 17).

    Point délicat : prouver qu'un effacement a eu lieu sans conserver
    l'identifiant de la personne effacée — ce qui reviendrait à ne pas
    l'effacer. On stocke donc un **hachage** de l'identifiant, jamais
    l'identifiant lui-même.
    """

    __tablename__ = "erasure_log"

    subject_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    reviews_deleted: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    entries_deleted: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    follows_deleted: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    erased_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Vitrine(Base):
    """Les œuvres épinglées en tête du profil (« mes 4 », à la Letterboxd)."""

    __tablename__ = "vitrine"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("work.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    # Lot W : date du badge « Vitrine complète ». Conservée quand les places
    # sont renumérotées après un retrait.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        PrimaryKeyConstraint("user_id", "work_id", name="pk_vitrine"),
        # Une place = une œuvre, et quatre places au plus : garanti par la base,
        # pas seulement par l'API.
        UniqueConstraint("user_id", "position", name="uq_vitrine_position"),
        CheckConstraint("position BETWEEN 1 AND 4", name="ck_vitrine_position"),
    )


class BadgeEpingle(Base):
    """Les badges que le compte affiche en tête de profil (5 au plus, lot K).

    Seule donnée stockée du système de badges : l'obtention elle-même se
    déduit de l'historique (``app/services/badges.py``). Le code n'est pas une
    clé étrangère, les badges étant définis dans le code ; l'API refuse un code
    inconnu ou non obtenu.
    """

    __tablename__ = "badge_epingle"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    __table_args__ = (
        PrimaryKeyConstraint("user_id", "code", name="pk_badge_epingle"),
        UniqueConstraint("user_id", "position", name="uq_badge_epingle_position"),
        CheckConstraint("position BETWEEN 1 AND 5", name="ck_badge_epingle_position"),
    )


class Qualification(Base):
    """Première fois qu'une œuvre devient « terminée ET notée » pour un compte
    (lot K). Table en AJOUT SEUL : la ligne n'est jamais réécrite.

    Sans elle, la date se déduisait de colonnes que l'utilisateur réécrit
    (repasser une œuvre à « à voir » puis « terminée », supprimer puis recréer
    un avis) : on pouvait recompter tout son historique dans le mois en cours
    et prendre la tête du classement sans rien terminer (audit du lot K).
    """

    __tablename__ = "qualification"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("work.id", ondelete="CASCADE"), nullable=False
    )
    premiere_fois: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    __table_args__ = (
        PrimaryKeyConstraint("user_id", "work_id", name="pk_qualification"),
    )


class AvatarImage(Base):
    """Photo de profil importée (lot U) : WebP 256 × 256 réencodé par le serveur,
    sans métadonnées. Une par compte ; effacée avec lui (cascade)."""

    __tablename__ = "avatar_image"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        primary_key=True,
    )
    webp: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    empreinte: Mapped[str] = mapped_column(String(16), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class BanniereImage(Base):
    """Bannière importée (lot U2) : WebP 1500 × 500 réencodé, sans métadonnées.
    Une par compte ; effacée avec lui (cascade)."""

    __tablename__ = "banniere_image"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        primary_key=True,
    )
    webp: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    empreinte: Mapped[str] = mapped_column(String(16), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
