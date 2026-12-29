"""créateurs référencés (lot CR)

Revision ID: c7d15a92e0b4
Revises: b6e19d04f3a8
Create Date: 2026-12-29 18:00:00

- `createur_demande` (le membre), `fiche_createur` et `createur_accord` (la console) ;
- `admin_account.fondateur`, posé en ligne de commande.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "c7d15a92e0b4"
down_revision: str | None = "b6e19d04f3a8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UUID = postgresql.UUID(as_uuid=True)


def _dates() -> list[sa.Column]:
    return [
        sa.Column(
            nom,
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        )
        for nom in ("created_at", "updated_at")
    ]


def _compte() -> sa.Column:
    return sa.Column(
        "user_id",
        UUID,
        sa.ForeignKey("app_user.id", ondelete="CASCADE"),
        primary_key=True,
    )


def upgrade() -> None:
    op.add_column(
        "admin_account",
        sa.Column(
            "fondateur", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )
    op.create_table(
        "createur_demande",
        _compte(),
        sa.Column("nom", sa.String(80), nullable=False),
        sa.Column("texte", sa.String(400)),
        sa.Column("lien", sa.String(300), nullable=False),
        sa.Column("domaines", postgresql.JSONB(), nullable=False),
        sa.Column("message", sa.String(500)),
        sa.Column("code", sa.String(30), nullable=False),
        sa.Column("code_expire", sa.DateTime(timezone=True), nullable=False),
        *_dates(),
    )
    op.create_table(
        "fiche_createur",
        _compte(),
        sa.Column("person_id", UUID, sa.ForeignKey("person.id"), unique=True),
        sa.Column("person_id_validee", UUID, sa.ForeignKey("person.id"), unique=True),
        sa.Column("adresse", sa.String(80), unique=True),
        sa.Column("nom", sa.String(80)),
        sa.Column("texte", sa.String(400)),
        sa.Column("lien", sa.String(300)),
        sa.Column("domaines", postgresql.JSONB()),
        sa.Column("empreinte_validee", sa.String(32)),
        sa.Column("validee_le", sa.DateTime(timezone=True)),
        sa.Column("decision", sa.String(10)),
        sa.Column("decision_empreinte", sa.String(32)),
        sa.Column("motif", sa.Text()),
        sa.Column("decidee_le", sa.DateTime(timezone=True)),
        *_dates(),
        sa.CheckConstraint(
            "decision IN ('refusee', 'revoquee')", name="ck_fiche_createur_decision"
        ),
        sa.CheckConstraint(
            "validee_le IS NULL OR (adresse IS NOT NULL AND nom IS NOT NULL"
            " AND lien IS NOT NULL AND domaines IS NOT NULL"
            " AND empreinte_validee IS NOT NULL)",
            name="ck_fiche_createur_en_ligne",
        ),
    )
    op.create_table(
        "createur_accord",
        _compte(),
        sa.Column(
            "admin_id",
            UUID,
            sa.ForeignKey("admin_account.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("empreinte", sa.String(32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("createur_accord")
    op.drop_table("fiche_createur")
    op.drop_table("createur_demande")
    op.drop_column("admin_account", "fondateur")
