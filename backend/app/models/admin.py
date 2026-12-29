"""Comptes de la console d'administration (lot AD1).

Aucun lien avec ``app_user`` : perdre son compte Personae ne donne rien ici, et
l'inverse non plus. Le rôle de base de l'API publique n'a **aucun** droit sur
ces tables (``app/admin/roles.py``).
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import Timestamps, UUIDPrimaryKey


class AdminAccount(UUIDPrimaryKey, Timestamps, Base):
    __tablename__ = "admin_account"

    email: Mapped[str] = mapped_column(String(320), nullable=False)
    nom: Mapped[str] = mapped_column(String(60), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # Secret OTP chiffré (AES-GCM, clé d'environnement) : une copie de la base
    # ne suffit pas à fabriquer des codes.
    totp_secret: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    # Dernier intervalle de 30 s accepté : un code ne sert qu'une fois.
    totp_dernier_pas: Mapped[int | None] = mapped_column(BigInteger)
    # NULL = compte créé mais jamais activé (mot de passe provisoire).
    active_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    activation_avant: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true"), default=True
    )

    # Lot CR : deux fondateurs distincts valident un créateur. Posé en ligne de
    # commande seulement ; aucune route ne l'écrit.
    fondateur: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("false"), default=False
    )

    __table_args__ = (Index("uq_admin_account_email", func.lower(email), unique=True),)


class AdminSession(UUIDPrimaryKey, Base):
    """Session opaque : la base garde l'empreinte du jeton, jamais le jeton."""

    __tablename__ = "admin_session"

    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admin_account.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    jeton_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    # `activation` et `code` : mot de passe accepté, rien d'autre d'ouvert.
    etat: Mapped[str] = mapped_column(String(12), nullable=False)
    vue_le: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expire_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "etat IN ('activation', 'code', 'ouverte')", name="ck_admin_session_etat"
        ),
    )


class AdminCodeSecours(UUIDPrimaryKey, Base):
    """Code de secours à usage unique (80 bits), haché."""

    __tablename__ = "admin_code_secours"

    account_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admin_account.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    utilise_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AdminEssai(UUIDPrimaryKey, Base):
    """Échec récent. En base et non en mémoire : redémarrer ne rend pas d'essais.
    ``cle`` est une empreinte, pas l'e-mail saisi."""

    __tablename__ = "admin_essai"

    cle: Mapped[str] = mapped_column(String(64), nullable=False)
    moment: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_admin_essai_cle", "cle", "moment"),)
