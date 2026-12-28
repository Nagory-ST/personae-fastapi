"""Import du catalogue (F1) et état de l'application (AD5).

- ``work.date_libelle`` : date qu'un champ date ne sait pas écrire (« 431 av. J.-C. ») ;
- ``import_run.items_a_verifier`` : œuvres laissées de côté faute de certitude ;
- ``service_etat`` : signe de vie de chaque API ;
- ``erreur_app`` : erreurs comptées par jour, sans message ni compte ;
- ``ix_review_created`` : le fil d'accueil, lent à 100 000 avis.

Revision ID: a3f58c21d7e4
Revises: d94c7be15a20
"""

import sqlalchemy as sa

from alembic import op

revision = "a3f58c21d7e4"
down_revision = "d94c7be15a20"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_review_created", "review", ["created_at"])
    op.add_column("work", sa.Column("date_libelle", sa.String(40)))
    op.add_column(
        "import_run",
        sa.Column(
            "items_a_verifier", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
    )
    op.create_table(
        "service_etat",
        sa.Column("service", sa.String(30), primary_key=True),
        sa.Column("revision", sa.String(40), nullable=False),
        sa.Column("demarre_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("vu_le", sa.DateTime(timezone=True), nullable=False),
        sa.Column("purge_le", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "erreur_app",
        sa.Column("jour", sa.Date(), primary_key=True),
        sa.Column("service", sa.String(30), primary_key=True),
        sa.Column("methode", sa.String(10), primary_key=True),
        sa.Column("route", sa.String(200), primary_key=True),
        sa.Column("type", sa.String(100), primary_key=True),
        sa.Column("nombre", sa.Integer(), nullable=False),
        sa.Column("premiere", sa.DateTime(timezone=True), nullable=False),
        sa.Column("derniere", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_index("ix_review_created", table_name="review")
    op.drop_table("erreur_app")
    op.drop_table("service_etat")
    op.drop_column("import_run", "items_a_verifier")
    op.drop_column("work", "date_libelle")
