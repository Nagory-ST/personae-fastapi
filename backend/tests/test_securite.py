"""Lot A du 17/12/2026 — durcissements du socle avant la bêta.

Chaque garde a son contrôle négatif : un test qui ne peut pas échouer ne
prouve rien (règle d'or n°3 de la charte).
"""

from __future__ import annotations

import logging

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

import app.api.health as health
from app.config import get_settings
from app.core import limites
from app.db import get_engine
from app.main import create_app

pytestmark = pytest.mark.integration

SECRET = "TEXTE-PRIVE-QUI-NE-DOIT-PAS-FUITER"


# --- Défaut A : la sonde vérifie le schéma ---------------------------------


async def test_sante_schema_a_jour(client: AsyncClient) -> None:
    reponse = await client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["schema"] == "a_jour"


async def test_sante_schema_en_retard_donne_503(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(health, "revision_attendue", lambda: "revision-future")
    reponse = await client.get("/health")
    assert reponse.status_code == 503
    assert reponse.json()["schema"] == "en_retard"


async def test_sante_base_jamais_migree_donne_503(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Le cas réel du 23/09 : une base sans table de version."""
    await session.execute(text("ALTER TABLE alembic_version RENAME TO av_test"))
    await session.commit()
    try:
        reponse = await client.get("/health")
        assert reponse.status_code == 503
        assert reponse.json()["schema"] == "absent"
        assert reponse.json()["database"] == "up"
    finally:
        await session.execute(text("ALTER TABLE av_test RENAME TO alembic_version"))
        await session.commit()


# --- hide_parameters : les paramètres liés ne fuient pas --------------------


async def _message_erreur(moteur) -> str:
    try:
        async with moteur.connect() as conn:
            await conn.execute(text("SELECT CAST(:x AS integer)"), {"x": SECRET})
    except DBAPIError as erreur:
        return str(erreur)
    raise AssertionError("la requête aurait dû échouer")


async def test_resume_sqlalchemy_masque() -> None:
    assert "[SQL parameters hidden" in await _message_erreur(get_engine())


async def test_controle_negatif_sans_masquage_le_resume_montre_le_secret() -> None:
    moteur = create_async_engine(get_settings().database_url, hide_parameters=False)
    try:
        assert "[parameters:" in await _message_erreur(moteur)
    finally:
        await moteur.dispose()


async def test_le_pilote_recopie_quand_meme_la_valeur() -> None:
    """Pourquoi le gestionnaire ci-dessous existe : hide_parameters ne suffit pas."""
    assert SECRET in await _message_erreur(get_engine())


async def test_gestionnaire_ne_journalise_pas_la_valeur(
    caplog: pytest.LogCaptureFixture,
) -> None:
    application = create_app()

    async def route_fautive() -> None:
        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT CAST(:x AS integer)"), {"x": SECRET})

    application.add_api_route("/api/test-erreur", route_fautive)
    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        with caplog.at_level(logging.ERROR):
            reponse = await c.get("/api/test-erreur")
    assert reponse.status_code == 500
    assert SECRET not in reponse.text
    assert "sqlstate=" in caplog.text  # témoin positif : la ligne a bien été écrite
    assert SECRET not in caplog.text


# --- Limitation des tentatives de connexion --------------------------------


@pytest.fixture(autouse=True)
def _compteurs_vierges():
    limites._echecs.clear()
    yield
    limites._echecs.clear()


async def _tenter(client: AsyncClient, email: str) -> int:
    reponse = await client.post(
        "/auth/connexion", json={"email": email, "mot_de_passe": "faux-mot-de-passe"}
    )
    return reponse.status_code


@pytest.mark.parametrize("email", ["inconnu@example.org", "alexandre@example.org"])
async def test_sixieme_echec_bloque_existant_ou_non(
    client: AsyncClient, email: str
) -> None:
    codes = [await _tenter(client, email) for _ in range(6)]
    assert codes == [401] * 5 + [429]


async def test_controle_negatif_cinq_tentatives_restent_permises(
    client: AsyncClient,
) -> None:
    codes = [await _tenter(client, "inconnu@example.org") for _ in range(5)]
    assert 429 not in codes


async def test_blocage_annonce_un_delai(client: AsyncClient) -> None:
    for _ in range(5):
        await _tenter(client, "inconnu@example.org")
    reponse = await client.post(
        "/auth/connexion",
        json={"email": "INCONNU@example.org", "mot_de_passe": "peu-importe"},
    )
    assert reponse.status_code == 429
    assert int(reponse.headers["retry-after"]) > 0


def test_le_compteur_expire_apres_la_fenetre() -> None:
    for _ in range(5):
        limites.noter_echec("a@example.org", maintenant=0.0)
    assert limites.secondes_avant_nouvel_essai("a@example.org", maintenant=1.0) > 0
    apres = limites.FENETRE_SECONDES + 1.0
    assert limites.secondes_avant_nouvel_essai("a@example.org", maintenant=apres) == 0


# --- Contrôle d'origine sur les écritures ----------------------------------


async def test_ecriture_depuis_une_origine_etrangere_refusee(
    client: AsyncClient,
) -> None:
    reponse = await client.put(
        "/works/dune-livre/avis",
        json={"rating": 9.0},
        headers={"Origin": "https://autre.netsystemsgroup.fr"},
    )
    assert reponse.status_code == 403


async def test_controle_negatif_meme_origine_acceptee(client: AsyncClient) -> None:
    # Même hôte que celui servi : la garde laisse passer, l'auth répond 401.
    reponse = await client.put(
        "/works/dune-livre/avis",
        json={"rating": 9.0},
        headers={"Origin": "http://test"},
    )
    assert reponse.status_code == 401


# --- RG-12 : un compte désactivé sort des moyennes --------------------------


async def test_compte_desactive_sort_des_moyennes(
    client: AsyncClient, session: AsyncSession
) -> None:
    slug, auteur = (
        await session.execute(
            text(
                """SELECT w.attributes->>'slug', r.user_id FROM review r
                   JOIN work w ON w.id = r.work_id
                   JOIN app_user u ON u.id = r.user_id
                   WHERE u.email <> 'alexandre@example.org'
                   ORDER BY w.attributes->>'slug', r.user_id LIMIT 1"""
            )
        )
    ).one()
    avant = (await client.get(f"/works/{slug}")).json()["rating_count"]
    await session.execute(
        text("UPDATE app_user SET is_active = false WHERE id = :u"), {"u": auteur}
    )
    await session.commit()
    try:
        fiche = (await client.get(f"/works/{slug}")).json()
        assert fiche["rating_count"] == avant - 1
        # Depuis le lot P : un compte désactivé est introuvable, comme son profil.
        assert (await client.get(f"/users/{auteur}/avis")).status_code == 404
    finally:
        await session.execute(
            text("UPDATE app_user SET is_active = true WHERE id = :u"), {"u": auteur}
        )
        await session.commit()
    assert (await client.get(f"/works/{slug}")).json()["rating_count"] == avant


# --- Trous trouvés par le casse-tests du 17/12 -------------------------------


async def test_connexion_reussie_remet_le_compteur_a_zero(client: AsyncClient) -> None:
    email = "alexandre@example.org"
    for _ in range(4):
        assert await _tenter(client, email) == 401
    reussie = await client.post(
        "/auth/connexion", json={"email": email, "mot_de_passe": "demo-personae-2026"}
    )
    assert reussie.status_code == 200
    # Sans remise à zéro, le 2e échec ci-dessous serait le 6e : 429.
    assert [await _tenter(client, email) for _ in range(5)] == [401] * 5


async def test_origine_meme_hote_autre_port_refusee(client: AsyncClient) -> None:
    reponse = await client.put(
        "/works/dune-livre/avis",
        json={"rating": 9.0},
        headers={"Origin": "http://test:9999"},
    )
    assert reponse.status_code == 403


@pytest.fixture
async def un_seul_compte_actif(session: AsyncSession):
    """Désactive tous les comptes sauf un, puis restaure l'état exact."""
    garde = (
        await session.execute(
            text("SELECT id FROM app_user WHERE email = 'alexandre@example.org'")
        )
    ).scalar_one()
    actifs = [
        r
        for (r,) in await session.execute(
            text("SELECT id FROM app_user WHERE is_active AND id <> :g"), {"g": garde}
        )
    ]
    await session.execute(
        text("UPDATE app_user SET is_active = false WHERE id = ANY(:ids)"),
        {"ids": actifs},
    )
    await session.commit()
    try:
        yield garde
    finally:
        await session.execute(
            text("UPDATE app_user SET is_active = true WHERE id = ANY(:ids)"),
            {"ids": actifs},
        )
        await session.commit()


async def test_tri_par_note_ignore_les_comptes_desactives(
    client: AsyncClient, session: AsyncSession, un_seul_compte_actif
) -> None:
    attendu = [
        s
        for (s,) in await session.execute(
            text(
                """SELECT w.attributes->>'slug' FROM review r JOIN work w ON w.id = r.work_id
                   WHERE r.user_id = :g AND r.status = 'publie'
                   GROUP BY w.id ORDER BY avg(r.rating) DESC, w.id LIMIT 5"""
            ),
            {"g": un_seul_compte_actif},
        )
    ]
    items = (await client.get("/works", params={"tri": "note", "limite": 5})).json()[
        "items"
    ]
    notes = [i["rating_average"] for i in items]
    # Les 5 premières sont exactement les œuvres notées par le seul compte actif,
    # avec ses notes à lui — pas la moyenne de tous les comptes.
    assert sorted(i["slug"] for i in items) == sorted(attendu)
    assert notes == sorted(notes, reverse=True)


async def test_decouverte_accueil_ignore_les_comptes_desactives(
    client: AsyncClient, un_seul_compte_actif
) -> None:
    # La découverte exige deux avis par œuvre : avec un seul compte actif,
    # aucune œuvre n'y a droit.
    assert (await client.get("/accueil")).json()["decouverte"] == []
