"""profil et personnalisation (lot P)

Revision ID: 7c1e2a9b5d40
Revises: 4d6074f85400
Create Date: 2026-12-17 15:00:00

Visibilité du profil (privée par défaut), genre de bannière, réglages
d'affichage et goûts déclarés sur `app_user` ; table `vitrine` (4 œuvres
épinglées). Réversible pour le SCHÉMA : `downgrade()` retire exactement ce
qui est ajouté — et donc DÉTRUIT les données correspondantes (vitrines,
réglages, goûts, visibilités). Sauvegarder avant un retour arrière en prod.

Les comptes EXISTANTS passent en « privé » : on ne rend jamais public, par une
migration, ce que personne n'a choisi de publier.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "7c1e2a9b5d40"
down_revision: Union[str, None] = "4d6074f85400"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "app_user",
        sa.Column("visibilite", sa.String(length=10), server_default=sa.text("'prive'"), nullable=False),
    )
    op.add_column("app_user", sa.Column("banniere_genre", sa.String(length=50), nullable=True))
    op.add_column(
        "app_user",
        sa.Column("reglages", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
    )
    op.add_column(
        "app_user",
        sa.Column("gouts", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
    )
    op.create_check_constraint(
        "ck_app_user_visibilite", "app_user", "visibilite IN ('prive', 'public')"
    )
    op.create_table(
        "vitrine",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.CheckConstraint("position BETWEEN 1 AND 4", name="ck_vitrine_position"),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["work_id"], ["work.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "work_id", name="pk_vitrine"),
        sa.UniqueConstraint("user_id", "position", name="uq_vitrine_position"),
    )


def downgrade() -> None:
    op.drop_table("vitrine")
    op.drop_constraint("ck_app_user_visibilite", "app_user", type_="check")
    op.drop_column("app_user", "gouts")
    op.drop_column("app_user", "reglages")
    op.drop_column("app_user", "banniere_genre")
    op.drop_column("app_user", "visibilite")
