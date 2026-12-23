"""Lot R du 17/12/2026 — retours de Kévin sur les captures.

- le pied de page cite les sources RÉELLEMENT utilisées, calculées en base ;
- chaque carte porte son genre principal (il choisit le dessin de la jaquette).
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.integration


async def test_sources_utilisees_seulement(
    client: AsyncClient, session: AsyncSession
) -> None:
    # Négatif : une source déclarée mais rattachée à AUCUNE fiche ne doit pas
    # apparaître. Elle est créée pour le test, puis retirée.
    await session.execute(
        text(
            "INSERT INTO external_source (code, label, attribution_text, is_enabled) "
            "VALUES ('essai-inutilisee', 'Essai', 'Mention qui ne doit pas sortir.', true)"
        )
    )
    await session.commit()
    try:
        reponse = await client.get("/sources")
        assert reponse.status_code == 200
        codes = {s["code"]: s["nb_oeuvres"] for s in reponse.json()}
        # Témoins positifs : les sources du jeu de démonstration sont citées.
        assert codes.get("openlibrary", 0) > 0
        assert codes.get("manuel", 0) > 0
        assert "essai-inutilisee" not in codes
    finally:
        await session.execute(
            text("DELETE FROM external_source WHERE code = 'essai-inutilisee'")
        )
        await session.commit()


async def test_sources_comptes_coherents(
    client: AsyncClient, session: AsyncSession
) -> None:
    attendu = dict(
        (
            await session.execute(
                text(
                    "SELECT source_code, count(DISTINCT work_id) FROM external_ref "
                    "WHERE work_id IS NOT NULL GROUP BY source_code"
                )
            )
        ).all()
    )
    obtenu = {s["code"]: s["nb_oeuvres"] for s in (await client.get("/sources")).json()}
    assert obtenu == attendu


async def test_carte_porte_genre_principal(
    client: AsyncClient, session: AsyncSession
) -> None:
    attendu = dict(
        (
            await session.execute(
                text(
                    "SELECT DISTINCT ON (wg.work_id) w.attributes->>'slug', g.slug "
                    "FROM work_genre wg JOIN genre g ON g.id = wg.genre_id "
                    "JOIN work w ON w.id = wg.work_id "
                    "ORDER BY wg.work_id, g.sort_order, g.slug"
                )
            )
        ).all()
    )
    cartes = (await client.get("/works", params={"limite": 100})).json()["items"]
    assert len(cartes) > 0
    for carte in cartes:
        assert carte["genre"] == attendu.get(carte["slug"]), carte["slug"]


# --- « Annuler » fidèle (défaut trouvé par l'empreinte du jeu, 17/12) --------
# Défaire = remettre la ligne À L'IDENTIQUE : même identifiant, mêmes dates,
# mêmes coups de cœur, même statut de modération.

COLLECTION = (
    "SELECT c.id, c.status, c.is_favorite, c.is_highlight, c.added_at, c.consumed_at "
    "FROM collection_entry c JOIN work w ON w.id = c.work_id "
    "JOIN app_user u ON u.id = c.user_id "
    "WHERE w.attributes->>'slug' = :slug AND u.email = 'alexandre@example.org'"
)
AVIS = (
    "SELECT r.id, r.rating, r.body, r.status, r.created_at, r.updated_at FROM review r "
    "JOIN work w ON w.id = r.work_id JOIN app_user u ON u.id = r.user_id "
    "WHERE w.attributes->>'slug' = :slug AND u.email = 'alexandre@example.org'"
)


async def _ligne(session: AsyncSession, requete: str, slug: str):
    await session.rollback()
    return (await session.execute(text(requete), {"slug": slug})).one_or_none()


async def test_changer_statut_garde_coups_de_coeur_et_s_annule(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    # whiplash : vu, favori ET coup de cœur dans le jeu de démonstration.
    origine = await _ligne(session, COLLECTION, "whiplash")
    assert (
        origine is not None and origine[2] and origine[3]
    ), "témoin : favori + coup de cœur"
    r = await client_connecte.put(
        "/works/whiplash/collection", json={"statut": "to_consume"}
    )
    assert r.status_code == 200
    apres = await _ligne(session, COLLECTION, "whiplash")
    assert (
        apres[2] and apres[3]
    ), "changer de statut ne doit pas effacer les coups de cœur"
    assert apres[5] is None
    a = await client_connecte.post(
        "/annulations", json={"jeton": r.json()["jeton_annulation"]}
    )
    assert a.status_code == 200
    assert await _ligne(session, COLLECTION, "whiplash") == origine


async def test_retrait_collection_annule_a_l_identique(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    origine = await _ligne(session, COLLECTION, "whiplash")
    r = await client_connecte.delete("/works/whiplash/collection")
    assert r.status_code == 200
    assert await _ligne(session, COLLECTION, "whiplash") is None
    a = await client_connecte.post(
        "/annulations", json={"jeton": r.json()["jeton_annulation"]}
    )
    assert a.status_code == 200
    assert await _ligne(session, COLLECTION, "whiplash") == origine


async def test_retrait_avis_annule_a_l_identique(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    origine = await _ligne(session, AVIS, "dune-livre")
    assert origine is not None, "témoin : alexandre a noté Dune"
    r = await client_connecte.delete("/works/dune-livre/avis")
    assert r.status_code == 200
    a = await client_connecte.post(
        "/annulations", json={"jeton": r.json()["jeton_annulation"]}
    )
    assert a.status_code == 200
    # Même id, même date : l'avis ne remonte pas en tête du fil des abonnés.
    assert await _ligne(session, AVIS, "dune-livre") == origine


async def test_jeton_annulation_falsifie_ou_d_un_autre_compte(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    origine = await _ligne(session, COLLECTION, "whiplash")
    r = await client_connecte.put(
        "/works/whiplash/collection", json={"statut": "dropped"}
    )
    jeton = r.json()["jeton_annulation"]
    entete, charge, signature = jeton.split(".")
    falsifie = f"{entete}.{charge}.{signature[:-2]}AA"
    assert (
        await client_connecte.post("/annulations", json={"jeton": falsifie})
    ).status_code == 400
    # Témoin positif : le vrai jeton passe (et remet l'état d'origine).
    assert (
        await client_connecte.post("/annulations", json={"jeton": jeton})
    ).status_code == 200
    assert await _ligne(session, COLLECTION, "whiplash") == origine
    # Un autre compte ne peut pas s'en servir.
    await client_connecte.post("/auth/deconnexion")
    autre = await client_connecte.post(
        "/auth/connexion",
        json={"email": "margaux@example.org", "mot_de_passe": "demo-personae-2026"},
    )
    assert autre.status_code == 200
    assert (
        await client_connecte.post("/annulations", json={"jeton": jeton})
    ).status_code == 400


async def test_jeton_annulation_n_ouvre_pas_de_session(
    client: AsyncClient, client_connecte: AsyncClient
) -> None:
    r = await client_connecte.put(
        "/works/whiplash/collection", json={"statut": "consumed"}
    )
    jeton = r.json()["jeton_annulation"]
    await client_connecte.post("/auth/deconnexion")
    from app.config import get_settings
    from app.core.security import lire_jeton

    # Il porte l'identité du compte mais n'est PAS un jeton de session.
    assert lire_jeton(jeton, get_settings()) is None
