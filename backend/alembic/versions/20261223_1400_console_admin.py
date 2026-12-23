"""console d'administration : comptes, sessions, codes de secours (lot AD1)

Revision ID: c5d81f3a7e90
Revises: a3f19c6e7b42
Create Date: 2026-12-23 14:00:00

- quatre tables propres à la console, sans lien avec `app_user` ;
- `admin_action_log.actor_id` désigne désormais un compte ADMIN. Les lignes
  existantes (jeu fictif, aucune mise en service) sont supprimées : leur acteur
  est un compte Personae, sans équivalent. Même chose au retour arrière ;
- `app_user.is_superadmin` devient `lien_console` : il n'ouvre plus aucun droit.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c5d81f3a7e90"
down_revision: str | None = "a3f19c6e7b42"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

MAINTENANT = sa.text("now()")
DATE = sa.DateTime(timezone=True)


def _compte() -> sa.Column:
    return sa.Column(
        "account_id",
        sa.UUID(),
        sa.ForeignKey("admin_account.id", ondelete="CASCADE"),
        nullable=False,
    )


def upgrade() -> None:
    op.create_table(
        "admin_account",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("nom", sa.String(60), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("totp_secret", sa.LargeBinary(), nullable=False),
        sa.Column("totp_dernier_pas", sa.BigInteger()),
        sa.Column("active_le", DATE),
        sa.Column("activation_avant", DATE, nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", DATE, server_default=MAINTENANT, nullable=False),
        sa.Column("updated_at", DATE, server_default=MAINTENANT, nullable=False),
    )
    op.create_index("uq_admin_account_email", "admin_account", [sa.text("lower(email)")], unique=True)
    op.create_table(
        "admin_session",
        sa.Column("id", sa.UUID(), primary_key=True),
        _compte(),
        sa.Column("jeton_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("etat", sa.String(12), nullable=False),
        sa.Column("vue_le", DATE, server_default=MAINTENANT, nullable=False),
        sa.Column("expire_le", DATE, nullable=False),
        sa.CheckConstraint("etat IN ('activation', 'code', 'ouverte')", name="ck_admin_session_etat"),
    )
    op.create_index("ix_admin_session_account_id", "admin_session", ["account_id"])
    op.create_table(
        "admin_code_secours",
        sa.Column("id", sa.UUID(), primary_key=True),
        _compte(),
        sa.Column("code_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("utilise_le", DATE),
    )
    op.create_index("ix_admin_code_secours_account_id", "admin_code_secours", ["account_id"])
    op.create_table(
        "admin_essai",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("cle", sa.String(64), nullable=False),
        sa.Column("moment", DATE, server_default=MAINTENANT, nullable=False),
    )
    op.create_index("ix_admin_essai_cle", "admin_essai", ["cle", "moment"])

    op.execute("DELETE FROM admin_action_log")
    op.drop_constraint("admin_action_log_actor_id_fkey", "admin_action_log", type_="foreignkey")
    op.create_foreign_key(
        "admin_action_log_actor_id_fkey", "admin_action_log", "admin_account",
        ["actor_id"], ["id"], ondelete="RESTRICT",
    )
    op.alter_column("app_user", "is_superadmin", new_column_name="lien_console")


def downgrade() -> None:
    op.alter_column("app_user", "lien_console", new_column_name="is_superadmin")
    op.execute("DELETE FROM admin_action_log")
    op.drop_constraint("admin_action_log_actor_id_fkey", "admin_action_log", type_="foreignkey")
    op.create_foreign_key(
        "admin_action_log_actor_id_fkey", "admin_action_log", "app_user", ["actor_id"], ["id"]
    )
    for table in ("admin_essai", "admin_code_secours", "admin_session", "admin_account"):
        op.drop_table(table)
