"""date d'épinglage dans la vitrine (lot W)

Revision ID: a3f19c6e7b42
Revises: 7d2b5e0a9c31
Create Date: 2026-12-20 10:00:00

- `vitrine.created_at` : jour où l'œuvre a été épinglée. Sert à dater le badge
  « Vitrine complète ». Les lignes existantes prennent l'heure de la migration.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a3f19c6e7b42"
down_revision: str | None = "7d2b5e0a9c31"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "vitrine",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("vitrine", "created_at")
