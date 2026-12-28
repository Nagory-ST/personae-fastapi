"""formule d'un compte (lot AD3)

Revision ID: b6e02d94f1a8
Revises: e7a42b9c1d35
Create Date: 2026-12-28 12:00:00

- `app_user.formule` : « gratuite » ou « prime ». Aucun paiement ici.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b6e02d94f1a8"
down_revision: str | None = "e7a42b9c1d35"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "app_user",
        sa.Column(
            "formule",
            sa.String(10),
            server_default=sa.text("'gratuite'"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_app_user_formule", "app_user", "formule IN ('gratuite', 'prime')"
    )


def downgrade() -> None:
    op.drop_column("app_user", "formule")
