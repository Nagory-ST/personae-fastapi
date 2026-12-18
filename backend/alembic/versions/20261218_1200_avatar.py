"""avatar du compte (lot U)

Revision ID: 4e7a1c9d2b60
Revises: 9b3f6d2e8a17
Create Date: 2026-12-18 12:00:00

- `app_user.avatar` : NULL (motif par défaut), code d'un motif dessiné, ou
  « image » ; `app_user.avatar_version` : empreinte de la photo (cache).
- `avatar_image` : la photo réencodée (WebP 256 × 256, sans métadonnées),
  effacée avec le compte (cascade).
- contrainte `ck_app_user_avatar` ; suppression de `avatar_path`, jamais utilisée.

`downgrade()` supprime les photos importées : elles ne sont pas récupérables.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "4e7a1c9d2b60"
down_revision: str | None = "9b3f6d2e8a17"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("app_user", sa.Column("avatar", sa.String(length=30), nullable=True))
    op.add_column(
        "app_user", sa.Column("avatar_version", sa.String(length=16), nullable=True)
    )
    op.create_check_constraint(
        "ck_app_user_avatar",
        "app_user",
        "avatar IS NULL OR avatar IN ('masque', 'bobine', 'plume', 'vinyle', 'clap', 'loupe',"
        " 'lune', 'coeur', 'casque', 'camera', 'image')",
    )
    # Colonne du schéma initial jamais utilisée, remplacée par ce mécanisme.
    op.drop_column("app_user", "avatar_path")
    op.create_table(
        "avatar_image",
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
    op.add_column("app_user", sa.Column("avatar_path", sa.String(length=255), nullable=True))
    op.drop_table("avatar_image")
    op.drop_constraint("ck_app_user_avatar", "app_user", type_="check")
    op.drop_column("app_user", "avatar_version")
    op.drop_column("app_user", "avatar")
