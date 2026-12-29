"""Rôles PostgreSQL et droits — ``python -m app.admin.roles`` (lot AD1).

Trois rôles :
- le propriétaire (``POSTGRES_USER``) : migrations, jeu de démonstration ;
- ``personae_app`` : l'API publique. **Aucun droit** sur les tables de la
  console : une faille de l'API publique n'y donne pas accès ;
- ``personae_admin`` : la console. Ne lit aucun mot de passe de membre ; le
  journal est en ajout seul.

Lancé par le service ``migrate`` après chaque migration, donc rejouable : tout
est retiré puis redonné.
"""

from __future__ import annotations

import asyncio
import os

from sqlalchemy.ext.asyncio import AsyncConnection

import app.models  # noqa: F401 — remplit Base.metadata
from app.db import Base, get_engine

ROLE_APP, ROLE_ADMIN = "personae_app", "personae_admin"
# Toute table est dans UNE des quatre listes (vérifié par tests/test_admin.py). Une
# table oubliée n'est donnée à personne : l'erreur se voit, elle ne fuit pas.
TABLES_CONSOLE = {
    "admin_account",
    "admin_session",
    "admin_code_secours",
    "admin_essai",
    "admin_action_log",
    "equipe_projet",
    "equipe_lot",
    "equipe_tache",
    "equipe_note",
    # Sauf deux colonnes, voir `droits_app`.
    "createur_accord",
}
# L'API publique ne fait que LIRE le catalogue : seule la console l'écrit.
TABLES_APP_LECTURE = {
    "credit",
    "credit_role",
    "external_ref",
    "external_source",
    "fiche_createur",
    "genre",
    "genre_mapping",
    "import_run",
    "person",
    "theme",
    "work",
    "work_field_override",
    "work_genre",
    "work_relation",
    "work_relation_type",
    "work_subtype",
    "work_theme",
    "work_type",
}
TABLES_APP_ECRITURE = {
    "app_user",
    "avatar_image",
    "badge_epingle",
    "banniere_image",
    "collection_entry",
    "createur_demande",
    "erasure_log",
    "follow",
    "qualification",
    "report",
    "review",
    "user_consent",
    "vitrine",
}
# Signes de vie et erreurs comptées (AD5) : chaque API y ajoute, la console purge.
TABLES_EXPLOITATION = {"erreur_app", "service_etat"}

# Au plus juste : chaque lot ajoute ici ce dont il a besoin, rien d'avance.
DROITS_ADMIN = [
    "SELECT ON alembic_version",
    "SELECT, INSERT, UPDATE ON admin_account",
    "SELECT, INSERT, UPDATE, DELETE ON admin_session",
    "SELECT, INSERT, UPDATE, DELETE ON admin_code_secours",
    "SELECT, INSERT, DELETE ON admin_essai",
    # AD4 — l'organisation de l'équipe, que la console seule connaît.
    "SELECT, INSERT, UPDATE, DELETE ON"
    " equipe_projet, equipe_lot, equipe_tache, equipe_note",
    "SELECT, INSERT ON admin_action_log",
    # Ni mot de passe, ni biographie, ni réglages, ni goûts.
    "SELECT (id, pseudo, display_name, email, is_active, visibilite, formule,"
    " created_at, avatar, avatar_version, banniere_version, lien_console) ON app_user",
    "UPDATE (avatar, avatar_version, banniere_version, lien_console, is_active,"
    " formule, updated_at) ON app_user",
    "SELECT (user_id), DELETE ON avatar_image",
    "SELECT (user_id), DELETE ON banniere_image",
    # AD2 — catalogue
    "SELECT, INSERT, UPDATE, DELETE ON work",
    "SELECT, INSERT, DELETE ON credit, work_genre, work_relation, work_theme",
    "SELECT, INSERT, DELETE, UPDATE (full_name, full_name_norm, bio, birth_date,"
    " death_date, attributes, updated_at) ON person",
    "SELECT, INSERT, UPDATE ON work_field_override",
    # DELETE : un résumé entièrement réécrit ne cite plus Wikipédia (F1).
    "SELECT, INSERT, DELETE ON external_ref",
    "SELECT ON work_type, credit_role, work_relation_type",
    # CR — la demande appartient au membre, l'accord et la version en ligne à la console.
    "SELECT ON createur_demande",
    "SELECT, INSERT, UPDATE ON fiche_createur",
    "SELECT, INSERT, UPDATE, DELETE ON createur_accord",
    "SELECT (user_id, purpose, granted_at, revoked_at) ON user_consent",
    # AD5
    "SELECT ON import_run, external_source",
    "SELECT, INSERT, UPDATE ON service_etat",
    "SELECT, INSERT, UPDATE, DELETE ON erreur_app",
    # AD2b — une fusion rattache équipe et sources à la personne gardée.
    "UPDATE (person_id, display_order) ON credit",
    "UPDATE (person_id) ON external_ref",
    "SELECT, UPDATE (label, sort_order) ON genre",
    "SELECT, INSERT, DELETE, UPDATE (label, description, is_published, sort_order)"
    " ON theme",
    # Collections : de quoi compter, ni statut ni favoris. Avis : le contenu, public, pour le modérer (AD3).
    "SELECT (id, user_id, work_id) ON collection_entry",
    "SELECT, UPDATE (status, removal_reason, updated_at) ON review",
    "SELECT, DELETE, UPDATE (position) ON vitrine",
]


def droits_app() -> list[str]:
    tables = TABLES_APP_ECRITURE - {"app_user", "review"}
    # Lisibles, jamais écrites par l'API publique.
    colonnes = ", ".join(
        c.name
        for c in Base.metadata.tables["app_user"].columns
        if c.name not in ("lien_console", "formule")
    )
    return [
        "SELECT ON alembic_version",
        f"SELECT ON {', '.join(sorted(TABLES_APP_LECTURE))}",
        f"SELECT, INSERT, UPDATE, DELETE ON {', '.join(sorted(tables))}",
        f"SELECT, INSERT, UPDATE ON {', '.join(sorted(TABLES_EXPLOITATION))}",
        # Le membre voit qu'un premier accord est donné, jamais par qui.
        "SELECT (user_id, empreinte) ON createur_accord",
        # Lever une sanction (compte désactivé, avis retiré) : la console seule.
        "SELECT, INSERT, DELETE, UPDATE (rating, body, updated_at) ON review",
        f"SELECT, DELETE, INSERT ({colonnes}),"
        f" UPDATE ({colonnes.replace('is_active, ', '')}) ON app_user",
    ]


async def _role(connexion: AsyncConnection, nom: str, mot_de_passe: str) -> None:
    existe = (
        await connexion.exec_driver_sql(
            "SELECT 1 FROM pg_roles WHERE rolname = $1", (nom,)
        )
    ).scalar_one_or_none()
    if existe is None:
        await connexion.exec_driver_sql(f"CREATE ROLE {nom}")
    # `format(%L)` côté serveur : le mot de passe est échappé par PostgreSQL.
    ordre = (
        await connexion.exec_driver_sql(
            f"SELECT format('ALTER ROLE {nom} LOGIN NOSUPERUSER NOCREATEDB"
            " NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', $1::text)",
            (mot_de_passe,),
        )
    ).scalar_one()
    await connexion.exec_driver_sql(ordre)
    await connexion.exec_driver_sql(
        f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {nom}"
    )
    await connexion.exec_driver_sql(f"GRANT USAGE ON SCHEMA public TO {nom}")


async def appliquer(mdp_app: str, mdp_admin: str) -> None:
    async with get_engine().begin() as connexion:
        for nom, mdp, droits in (
            (ROLE_APP, mdp_app, droits_app()),
            (ROLE_ADMIN, mdp_admin, DROITS_ADMIN),
        ):
            await _role(connexion, nom, mdp)
            for droit in droits:
                await connexion.exec_driver_sql(f"GRANT {droit} TO {nom}")


async def _principal(mdps: list[str]) -> None:
    await appliquer(*mdps)
    await get_engine().dispose()


def main() -> None:
    mdps = [
        os.environ.get(v, "")
        for v in ("POSTGRES_APP_PASSWORD", "POSTGRES_ADMIN_PASSWORD")
    ]
    if any(len(m) < 24 for m in mdps):
        raise SystemExit(
            "POSTGRES_APP_PASSWORD et POSTGRES_ADMIN_PASSWORD : 24 caractères"
            " minimum. Lancer : bash scripts/env-admin.sh"
        )
    asyncio.run(_principal(mdps))
    print(f"Rôles {ROLE_APP} et {ROLE_ADMIN} à jour.")


if __name__ == "__main__":
    main()
