"""Traçabilité des sources, imports, corrections et actions d'administration.

Deux exigences que ces tables servent :

- **L'attribution des sources est due dès la démo** (RG-23 / CA-16). C'est une
  condition de licence des métadonnées, pas une formalité de production.
- **Q-10 : seul un super admin corrige une métadonnée fausse**, et la
  correction est tracée par champ pour survivre à un rafraîchissement.
  Le cas arrivera : les maquettes rangeaient déjà un film de Bergman en
  « Livre ».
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
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import UUIDPrimaryKey


class ExternalSource(Base):
    """Une source de métadonnées et la mention d'attribution qu'elle exige."""

    __tablename__ = "external_source"

    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    # Rendue sur les fiches et dans l'écran « À propos ». Ne dépend pas du
    # choix hotlink/copie locale : elle est due dans tous les cas.
    attribution_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )


class ExternalRef(UUIDPrimaryKey, Base):
    """Rattachement d'une entité locale à son identifiant chez la source."""

    __tablename__ = "external_ref"

    source_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("external_source.code"), nullable=False
    )
    # Exclusif : une référence pointe une œuvre OU une personne, jamais les
    # deux, jamais aucune. La contrainte CHECK ci-dessous le garantit —
    # sans elle, une ligne orpheline passerait inaperçue.
    work_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("work.id", ondelete="CASCADE")
    )
    person_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("person.id", ondelete="CASCADE")
    )
    external_id: Mapped[str] = mapped_column(String(100), nullable=False)
    synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    stale_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Détecte qu'une source n'a rien changé, sans re-parcourir le contenu.
    payload_hash: Mapped[str | None] = mapped_column(String(64))
    http_etag: Mapped[str | None] = mapped_column(String(200))
    # Conserver la charge brute permet de re-mapper HORS LIGNE le jour où le
    # mapping évolue, sans rappeler la source. Précieux en mode `frozen`.
    raw_payload: Mapped[dict | None] = mapped_column(JSONB)
    last_error_code: Mapped[str | None] = mapped_column(String(50))

    __table_args__ = (
        CheckConstraint(
            "(work_id IS NOT NULL) <> (person_id IS NOT NULL)",
            name="ck_external_ref_cible_exclusive",
        ),
        UniqueConstraint(
            "source_code", "external_id", name="uq_external_ref_source_id"
        ),
        Index("ix_external_ref_work", "work_id"),
        Index("ix_external_ref_person", "person_id"),
    )


class GenreMapping(UUIDPrimaryKey, Base):
    """Correspondance entre le vocabulaire d'une source et nos genres.

    Risque B-09 du plan, signalé comme le plus sous-estimé : TMDB a un
    vocabulaire fermé, OpenLibrary des sujets en texte libre. Aucun
    automatisme n'est fiable — ces entrées sont **éditoriales et manuelles**.
    En démo, le mapping est borné au jeu de données (quelques dizaines
    d'entrées, faisable à la main).

    ``genre_id`` NULL signifie « valeur source ignorée volontairement » : on
    distingue ainsi le choix conscient de l'oubli.
    """

    __tablename__ = "genre_mapping"

    source_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("external_source.code"), nullable=False
    )
    source_value: Mapped[str] = mapped_column(String(200), nullable=False)
    genre_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("genre.id", ondelete="SET NULL")
    )

    __table_args__ = (
        UniqueConstraint(
            "source_code", "source_value", name="uq_genre_mapping_source_value"
        ),
    )


class WorkFieldOverride(UUIDPrimaryKey, Base):
    """Correction manuelle d'un champ, protégée du rafraîchissement (Q-10)."""

    __tablename__ = "work_field_override"

    work_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("work.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Chemin du champ : « title », ou « attributes.isbn ».
    field_path: Mapped[str] = mapped_column(String(100), nullable=False)
    value: Mapped[dict] = mapped_column(JSONB, nullable=False)
    set_by_admin_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("admin_account.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("work_id", "field_path", name="uq_override_work_field"),
    )


class ImportRun(UUIDPrimaryKey, Base):
    """Trace d'un cycle d'import. Sans PII, sans trace technique brute."""

    __tablename__ = "import_run"

    source_code: Mapped[str] = mapped_column(
        String(30), ForeignKey("external_source.code"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    items_ok: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    items_failed: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    # Trouvées sans certitude : laissées de côté, à choisir à la main.
    items_a_verifier: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    # Un code, jamais une stack trace : les journaux ne doivent pas devenir
    # une surface de fuite.
    error_code: Mapped[str | None] = mapped_column(String(50))
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "kind IN ('lazy', 'admin_refresh', 'bootstrap')",
            name="ck_import_run_kind",
        ),
        CheckConstraint(
            "status IN ('running', 'ok', 'partial', 'failed')",
            name="ck_import_run_status",
        ),
    )


class Report(UUIDPrimaryKey, Base):
    """Signalement d'un avis.

    F-15 : **schéma conçu, interface reportée** au GATE PRODUCTION. En démo,
    il n'y a pas de contenu public de tiers, donc pas d'obligation DSA. La
    table existe pour que l'activation ne coûte pas une migration.
    """

    __tablename__ = "report"

    review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("review.id", ondelete="CASCADE"),
        nullable=False,
    )
    reporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    reason_code: Mapped[str] = mapped_column(String(50), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'ouvert'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "status IN ('ouvert', 'retire', 'rejete')", name="ck_report_status"
        ),
    )


class AdminActionLog(UUIDPrimaryKey, Base):
    """Journal de l'administration : qui a fait quoi, quand (AD1).

    L'acteur est un compte ADMIN, jamais un compte Personae. Le rôle de base de
    la console n'a que INSERT et SELECT ici : une ligne écrite ne se modifie pas.
    """

    __tablename__ = "admin_action_log"

    # NULL = action automatique (effacement après 30 jours de corbeille).
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("admin_account.id", ondelete="RESTRICT")
    )
    action_code: Mapped[str] = mapped_column(String(50), nullable=False)
    target_type: Mapped[str] = mapped_column(String(30), nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # Titre d'une œuvre, pour rester lisible après son effacement. Jamais le nom
    # d'un membre : le journal n'a pas à le conserver.
    target_label: Mapped[str | None] = mapped_column(String(500))
    motive: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_admin_log_created", "created_at"),)
