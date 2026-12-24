"""corbeille, slug en colonne, version de fiche (lot AD2)

Revision ID: e7a42b9c1d35
Revises: c5d81f3a7e90
Create Date: 2026-12-24 12:00:00

- `work.slug` : vraie colonne unique (il vivait dans `attributes`, sans unicité) ;
- `work.deleted_at`, `work.version` ;
- `work_field_override` : auteur = compte admin (table jamais utilisée jusqu'ici) ;
- journal : acteur facultatif (action automatique), titre de l'œuvre.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e7a42b9c1d35"
down_revision: str | None = "c5d81f3a7e90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _auteur_override(ancien: str, nouveau: str, table: str, regle: str | None) -> None:
    op.execute("DELETE FROM work_field_override")
    op.drop_constraint(f"work_field_override_{ancien}_fkey", "work_field_override", type_="foreignkey")
    op.alter_column("work_field_override", ancien, new_column_name=nouveau)
    op.create_foreign_key(
        f"work_field_override_{nouveau}_fkey", "work_field_override", table, [nouveau], ["id"], ondelete=regle
    )


def upgrade() -> None:
    op.add_column("work", sa.Column("slug", sa.String(160)))
    op.execute("UPDATE work SET slug = coalesce(nullif(attributes->>'slug', ''), id::text), attributes = attributes - 'slug'")
    op.alter_column("work", "slug", nullable=False)
    op.create_unique_constraint("work_slug_key", "work", ["slug"])
    op.add_column("work", sa.Column("deleted_at", sa.DateTime(timezone=True)))
    op.add_column("work", sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False))
    _auteur_override("set_by_user_id", "set_by_admin_id", "admin_account", "RESTRICT")
    op.alter_column("admin_action_log", "actor_id", nullable=True)
    op.add_column("admin_action_log", sa.Column("target_label", sa.String(500)))


def downgrade() -> None:
    op.drop_column("admin_action_log", "target_label")
    op.execute("DELETE FROM admin_action_log WHERE actor_id IS NULL")
    op.alter_column("admin_action_log", "actor_id", nullable=False)
    _auteur_override("set_by_admin_id", "set_by_user_id", "app_user", None)
    # Sans la colonne, une œuvre en corbeille redeviendrait visible : mieux vaut
    # s'arrêter et laisser choisir (restaurer ou effacer) dans la console.
    if op.get_bind().execute(sa.text("SELECT count(*) FROM work WHERE deleted_at IS NOT NULL")).scalar():
        raise RuntimeError("Des œuvres sont en corbeille : les restaurer ou les effacer d'abord.")
    op.drop_column("work", "version")
    op.drop_column("work", "deleted_at")
    op.execute("UPDATE work SET attributes = attributes || jsonb_build_object('slug', slug)")
    op.drop_constraint("work_slug_key", "work", type_="unique")
    op.drop_column("work", "slug")
