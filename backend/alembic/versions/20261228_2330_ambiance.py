"""Couvertures (lot V1) : ``work.ambiance``, le choix fait dans la console.

Nulle : l'image est tirée de la table ou des genres.

Revision ID: b6e19d04f3a8
Revises: a3f58c21d7e4
"""

import sqlalchemy as sa

from alembic import op

revision = "b6e19d04f3a8"
down_revision = "a3f58c21d7e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("work", sa.Column("ambiance", sa.String(20)))


def downgrade() -> None:
    op.drop_column("work", "ambiance")
