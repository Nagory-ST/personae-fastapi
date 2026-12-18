"""bannière importée (lot U2)

Revision ID: 7d2b5e0a9c31
Revises: 4e7a1c9d2b60
Create Date: 2026-12-18 16:00:00

- `app_user.banniere_version` : empreinte de la bannière importée (NULL =
  bannière dessinée du genre).
- `banniere_image` : l'image réencodée (WebP 1500 × 500, sans métadonnées),
  effacée avec le compte (cascade).

`downgrade()` supprime les bannières importées : elles ne sont pas récupérables.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "7d2b5e0a9c31"
down_revision: str | None = "4e7a1c9d2b60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "app_user", sa.Column("banniere_version", sa.String(length=16), nullable=True)
    )
    op.create_table(
        "banniere_image",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("webp", sa.LargeBinary(), nullable=False),
        sa.Column("empreinte", sa.String(length=16), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["app_user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )


def downgrade() -> None:
    op.drop_table("banniere_image")
    op.drop_column("app_user", "banniere_version")
