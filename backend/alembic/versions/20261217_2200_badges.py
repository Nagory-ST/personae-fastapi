"""badges épinglés et qualifications (lot K)

Revision ID: 9b3f6d2e8a17
Revises: 7c1e2a9b5d40
Create Date: 2026-12-17 22:00:00

- `badge_epingle` : 5 badges affichés en tête de profil.
- `qualification` : première fois qu'une œuvre devient « terminée et notée »
  pour un compte, en AJOUT SEUL (date infalsifiable pour le classement du mois).
  Les lignes de l'historique existant sont créées ici, datées du dernier des
  deux gestes (avis, passage à « terminée »).

`downgrade()` supprime les deux tables : on perd le choix des épingles et les
dates de première qualification (recréées depuis l'historique à la remontée,
mais alors re-datables).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "9b3f6d2e8a17"
down_revision: str | None = "7c1e2a9b5d40"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "badge_epingle",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.CheckConstraint(
            "position BETWEEN 1 AND 5", name="ck_badge_epingle_position"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "code", name="pk_badge_epingle"),
        sa.UniqueConstraint("user_id", "position", name="uq_badge_epingle_position"),
    )

    op.create_table(
        "qualification",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("premiere_fois", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["work_id"], ["work.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "work_id", name="pk_qualification"),
    )
    op.execute(
        """
        INSERT INTO qualification (user_id, work_id, premiere_fois)
        SELECT r.user_id, r.work_id, greatest(r.created_at, c.consumed_at)
        FROM review r
        JOIN collection_entry c
          ON c.user_id = r.user_id AND c.work_id = r.work_id AND c.status = 'consumed'
        WHERE r.status = 'publie'
        ON CONFLICT DO NOTHING
        """
    )


def downgrade() -> None:
    op.drop_table("qualification")
    op.drop_table("badge_epingle")
