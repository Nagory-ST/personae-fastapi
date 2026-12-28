"""organisation de l'équipe : projets, lots, tâches, notes (lot AD4)

Revision ID: d94c7be15a20
Revises: b6e02d94f1a8
Create Date: 2026-12-28 18:00:00

Remplit une fois le projet « Bêta Personae » d'après docs/PLAN-BETA.md (28/12).
Ensuite, tout se modifie dans la console : rien ne le réécrit.
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "d94c7be15a20"
down_revision: str | None = "b6e02d94f1a8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UID = sa.UUID()
DATE = sa.DateTime(timezone=True)
MAINTENANT = sa.text("now()")

LOTS = [
    ("Socle et interface", "Navigation, accueil, explorer, profil, badges, réglages", "fait", None),
    ("Console d’administration", "Connexion, catalogue, comptes, organisation, tableau de bord", "en_cours", None),
    ("Créateurs", "Double validation, badge, page publique, type Vidéo", "a_venir", None),
    ("Propositions de la communauté", "Proposer une œuvre, voter, décider", "a_venir", None),
    ("Comptes réels", "Invitations à usage unique, âge minimum, consentement, e-mails", "a_venir", None),
    ("Données personnelles", "Export et effacement par le membre, registre", "a_venir", None),
    ("Modération", "Signalement, retrait motivé, recours, blocage, suppléant", "a_venir", None),
    ("Catalogue réel", "Wikidata, MusicBrainz, OpenLibrary : 2 000 à 5 000 œuvres", "a_venir", None),
    ("Social", "Abonnements, fil, visibilité, profil d’autrui", "a_venir", None),
    ("Documents légaux", "Confidentialité, cookies, CGU, mentions légales", "a_venir", None),
    ("Hébergement OVH", "Serveur, sauvegardes restaurées, surveillance", "a_venir", None),
    ("Audit final et ouverture", "Essais sur de vrais téléphones, puis ouverture", "a_venir", "avril 2027 (estimé)"),
]
# (titre, description, lot, bloque l'ouverture)
TACHES = [
    ("Désigner l’éditeur légal et le responsable de traitement", "Avant juin 2027 : société en formation, ou Kévin en nom propre. À faire valider par l’expert-comptable ou l’avocat.", 9, True),
    ("Obtenir un écrit du client sur la propriété intellectuelle et la marque", "Le devis ne couvre que le projet et la livraison. Y ajouter les rôles RGPD.", 9, True),
    ("Nommer le modérateur suppléant", "Avec un délai de traitement écrit.", 6, True),
    ("Rechercher si le nom « Personae » est déjà déposé", "INPI et EUIPO, avant d’acheter le domaine.", 9, True),
    ("Prévenir le membre quand son compte est désactivé ou son image retirée", "Motif et recours envoyés par e-mail.", 6, True),
    ("Permettre à l’auteur d’effacer le texte d’un avis retiré", None, 5, True),
    ("Créer le compte de l’associé sur la console", "Sans lui, aucun créateur ne pourra être validé.", 1, False),
    ("Tester l’accès de l’associé par Tailscale", None, 1, False),
]


def upgrade() -> None:
    def commun() -> list[sa.Column]:
        return [
            sa.Column("created_at", DATE, server_default=MAINTENANT, nullable=False),
            sa.Column("updated_at", DATE, server_default=MAINTENANT, nullable=False),
        ]

    projet = op.create_table(
        "equipe_projet",
        sa.Column("id", UID, primary_key=True),
        sa.Column("nom", sa.String(120), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("echeance", sa.String(60)),
        sa.Column("archive", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        *commun(),
    )
    lot = op.create_table(
        "equipe_lot",
        sa.Column("id", UID, primary_key=True),
        sa.Column("projet_id", UID, sa.ForeignKey("equipe_projet.id", ondelete="CASCADE"), nullable=False),
        sa.Column("nom", sa.String(120), nullable=False),
        sa.Column("description", sa.String(500)),
        sa.Column("etat", sa.String(10), server_default=sa.text("'a_venir'"), nullable=False),
        sa.Column("echeance", sa.String(60)),
        sa.Column("position", sa.Integer(), nullable=False),
        *commun(),
        sa.CheckConstraint("etat IN ('a_venir', 'en_cours', 'fait')", name="ck_equipe_lot_etat"),
    )
    op.create_index("ix_equipe_lot_projet_id", "equipe_lot", ["projet_id"])
    tache = op.create_table(
        "equipe_tache",
        sa.Column("id", UID, primary_key=True),
        sa.Column("titre", sa.String(200), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("lot_id", UID, sa.ForeignKey("equipe_lot.id", ondelete="SET NULL")),
        sa.Column("statut", sa.String(10), server_default=sa.text("'a_faire'"), nullable=False),
        sa.Column("priorite", sa.String(10), server_default=sa.text("'normale'"), nullable=False),
        sa.Column("bloquant", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("responsable_id", UID, sa.ForeignKey("admin_account.id", ondelete="SET NULL")),
        sa.Column("echeance", sa.Date()),
        sa.Column("fait_le", DATE),
        *commun(),
        sa.CheckConstraint("statut IN ('a_faire', 'en_cours', 'a_verifier', 'fait')", name="ck_equipe_tache_statut"),
        sa.CheckConstraint("priorite IN ('haute', 'normale', 'basse')", name="ck_equipe_tache_priorite"),
        sa.CheckConstraint("(statut = 'fait') = (fait_le IS NOT NULL)", name="ck_equipe_tache_fait"),
    )
    op.create_index("ix_equipe_tache_lot_id", "equipe_tache", ["lot_id"])
    op.create_index("ix_equipe_tache_echeance", "equipe_tache", ["echeance"])
    op.create_table(
        "equipe_note",
        sa.Column("id", UID, primary_key=True),
        sa.Column("titre", sa.String(200), nullable=False),
        sa.Column("texte", sa.Text()),
        sa.Column("etiquette", sa.String(40)),
        sa.Column("auteur_id", UID, sa.ForeignKey("admin_account.id", ondelete="SET NULL")),
        sa.Column("tache_id", UID, sa.ForeignKey("equipe_tache.id", ondelete="SET NULL")),
        *commun(),
    )

    beta = uuid.uuid4()
    op.bulk_insert(projet, [{"id": beta, "nom": "Bêta Personae", "description": "Première version de production, gratuite et sur invitation.", "echeance": "avril 2027 (estimé)"}])
    ids = [uuid.uuid4() for _ in LOTS]
    op.bulk_insert(
        lot,
        [
            {"id": i, "projet_id": beta, "nom": n, "description": d, "etat": e, "echeance": q, "position": p}
            for p, (i, (n, d, e, q)) in enumerate(zip(ids, LOTS, strict=True))
        ],
    )
    op.bulk_insert(
        tache,
        [
            {"id": uuid.uuid4(), "titre": t, "description": d, "lot_id": ids[n], "bloquant": b, "priorite": "haute" if b else "normale"}
            for t, d, n, b in TACHES
        ],
    )


def downgrade() -> None:
    for table in ("equipe_note", "equipe_tache", "equipe_lot", "equipe_projet"):
        op.drop_table(table)
