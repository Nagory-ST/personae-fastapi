"""Lot P du 17/12/2026 — profil et personnalisation.

Règle d'accès : un profil PRIVÉ ne livre que l'identité à un tiers. Chaque
test d'écriture remet l'état d'origine (l'empreinte du jeu les surveille).
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.integration

MDP = "demo-personae-2026"


async def _id(session: AsyncSession, pseudo: str) -> str:
    return str(
        (
            await session.execute(
                text("SELECT id FROM app_user WHERE pseudo = :p"), {"p": pseudo}
            )
        ).scalar_one()
    )


async def _connecter(client: AsyncClient, email: str) -> None:
    await client.post("/auth/deconnexion")
    r = await client.post("/auth/connexion", json={"email": email, "mot_de_passe": MDP})
    assert r.status_code == 200


async def test_decennies_serie_complete(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Audit 17/12 : la frise comble les trous entre décennies ; un top N côté
    API y aurait affiché « 0 œuvre » pour des décennies réellement fournies."""
    for pseudo in ("Alexandre", "Margaux", "Theo"):
        uid = await _id(session, pseudo)
        dec = (await client.get(f"/users/{uid}/profil")).json()["gouts"]["decennies"]
        attendu = (
            await session.execute(
                text(
                    """
                    SELECT count(*) FROM work w WHERE w.release_date IS NOT NULL AND w.id IN (
                      SELECT work_id FROM review WHERE user_id = :u AND status = 'publie'
                      UNION SELECT work_id FROM collection_entry WHERE user_id = :u)
                    """
                ),
                {"u": uid},
            )
        ).scalar_one()
        assert sum(d["nombre"] for d in dec) == attendu, pseudo
        assert [d["decennie"] for d in dec] == sorted(
            d["decennie"] for d in dec
        ), pseudo


# --- Visibilité ---------------------------------------------------------------


async def test_profil_prive_ne_livre_que_l_identite(
    client: AsyncClient, session: AsyncSession
) -> None:
    nadia = await _id(session, "Nadia")
    p = (await client.get(f"/users/{nadia}/profil")).json()
    assert p["prive"] is True and p["pseudo"] == "Nadia"
    assert (
        p["nb_avis"] == 0
        and p["gouts"] is None
        and p["vitrine"] == []
        and p["bio"] is None
    )
    assert (await client.get(f"/users/{nadia}/avis")).status_code == 403
    # Témoin : un profil public livre tout.
    alex = (await client.get(f"/users/{await _id(session, 'Alexandre')}/profil")).json()
    assert alex["prive"] is False and alex["nb_avis"] > 0 and alex["gouts"]["genres"]


async def test_le_titulaire_voit_son_profil_prive(
    client: AsyncClient, session: AsyncSession
) -> None:
    await _connecter(client, "nadia@example.org")
    nadia = await _id(session, "Nadia")
    p = (await client.get(f"/users/{nadia}/profil")).json()
    assert p["prive"] is False and p["est_moi"] is True and p["nb_avis"] > 0
    assert (await client.get(f"/users/{nadia}/avis")).status_code == 200
    # Un autre compte connecté ne la voit pas pour autant.
    await _connecter(client, "theo@example.org")
    assert (await client.get(f"/users/{nadia}/profil")).json()["prive"] is True


async def test_modifier_son_profil(client_connecte: AsyncClient) -> None:
    avant = (await client_connecte.get("/auth/session")).json()
    corps = {
        "display_name": "  Alex  ",
        "bio": "Nouvelle bio.",
        "banniere_genre": "jazz",
        "visibilite": "prive",
    }
    try:
        r = await client_connecte.put("/moi/profil", json=corps)
        assert r.status_code == 200
        moi = r.json()
        assert (
            moi["display_name"],
            moi["bio"],
            moi["banniere_genre"],
            moi["visibilite"],
        ) == ("Alex", "Nouvelle bio.", "jazz", "prive")
    finally:
        r = await client_connecte.put(
            "/moi/profil",
            json={
                k: avant[k]
                for k in ("display_name", "bio", "banniere_genre", "visibilite")
            },
        )
        assert r.status_code == 200


@pytest.mark.parametrize(
    "corps",
    [
        {"visibilite": "tout-le-monde"},
        {"visibilite": "public", "banniere_genre": "inexistant"},
        {"visibilite": "public", "bio": "x" * 281},
        {"visibilite": "public", "display_name": "x" * 61},
    ],
)
async def test_profil_refuse_les_valeurs_hors_regle(
    client_connecte: AsyncClient, corps: dict
) -> None:
    assert (await client_connecte.put("/moi/profil", json=corps)).status_code == 422


async def test_routes_moi_exigent_une_session(client: AsyncClient) -> None:
    await client.post("/auth/deconnexion")
    for methode, chemin in [
        ("put", "/moi/reglages"),
        ("get", "/moi/suggestions"),
        ("put", "/moi/vitrine/dune-livre"),
    ]:
        r = await getattr(client, methode)(
            chemin, **({"json": {}} if methode == "put" else {})
        )
        assert r.status_code == 401, chemin


# --- Réglages et goûts ---------------------------------------------------------


async def test_reglages_enregistres_et_relus(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    try:
        r = await client_connecte.put(
            "/moi/reglages",
            json={"echelle": "cinq", "mouvement": "reduit", "densite": "compacte"},
        )
        assert r.status_code == 200
        assert (await client_connecte.get("/auth/session")).json()["reglages"] == {
            "echelle": "cinq",
            "mouvement": "reduit",
            "densite": "compacte",
            "classement_amis": "auto",
            "theme_profil": "personae",
            "ambiance": "cinema",
            "position_barre": "haut",
            "raccourci_recherche": True,
        }
        assert (
            await client_connecte.put("/moi/reglages", json={"echelle": "cent"})
        ).status_code == 422
    finally:
        await client_connecte.put("/moi/reglages", json={})
    assert (await client_connecte.get("/auth/session")).json()["reglages"] == {
        "echelle": "dix",
        "mouvement": "systeme",
        "densite": "confortable",
        "classement_amis": "auto",
        "theme_profil": "personae",
        "ambiance": "cinema",
        "position_barre": "haut",
        "raccourci_recherche": True,
    }


async def test_compte_sans_reglages_lit_les_defauts(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    # Un compte créé avant le lot P a `{}` en base : il doit lire les défauts.
    avant = (
        await session.execute(
            text(
                "SELECT reglages::text FROM app_user WHERE email = 'alexandre@example.org'"
            )
        )
    ).scalar_one()
    try:
        await session.execute(
            text(
                "UPDATE app_user SET reglages = '{}'::jsonb WHERE email = 'alexandre@example.org'"
            )
        )
        await session.commit()
        assert (await client_connecte.get("/auth/session")).json()["reglages"] == {
            "echelle": "dix",
            "mouvement": "systeme",
            "densite": "confortable",
            "classement_amis": "auto",
            "theme_profil": "personae",
            "ambiance": "cinema",
            "position_barre": "haut",
            "raccourci_recherche": True,
        }
    finally:
        await session.execute(
            text(
                "UPDATE app_user SET reglages = CAST(:r AS jsonb) WHERE email = 'alexandre@example.org'"
            ),
            {"r": avant},
        )
        await session.commit()


async def test_gouts_valides(client_connecte: AsyncClient) -> None:
    avant = (await client_connecte.get("/auth/session")).json()["gouts"]
    try:
        assert (
            await client_connecte.put(
                "/moi/gouts", json={"types": ["album"], "genres": ["licorne"]}
            )
        ).status_code == 422
        r = await client_connecte.put(
            "/moi/gouts", json={"types": ["album", "album"], "genres": []}
        )
        assert r.json()["gouts"] == {"types": ["album"], "genres": []}
    finally:
        await client_connecte.put("/moi/gouts", json=avant)


# --- Vitrine -------------------------------------------------------------------


async def _vitrine(client: AsyncClient, session: AsyncSession) -> list[str]:
    p = (await client.get(f"/users/{await _id(session, 'Alexandre')}/profil")).json()
    return [w["slug"] for w in p["vitrine"]]


async def test_vitrine_quatre_places_sans_trou(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    origine = await _vitrine(client_connecte, session)
    assert len(origine) == 4, "témoin : la vitrine d'Alexandre est pleine dans le jeu"
    # Lot W : la date d'épinglage date le badge « Vitrine complète » ; remise à la fin.
    dates = (
        await session.execute(
            text(
                "SELECT v.work_id, v.created_at FROM vitrine v JOIN app_user u ON u.id = v.user_id"
                " WHERE u.pseudo = 'Alexandre'"
            )
        )
    ).all()
    r = await client_connecte.put("/moi/vitrine/parasite")
    assert r.status_code == 409 and "pleine" in r.json()["detail"]
    # Retirer la 2e place : les suivantes remontent, aucune place vide.
    r = await client_connecte.delete(f"/moi/vitrine/{origine[1]}")
    assert [w["slug"] for w in r.json()] == [origine[0], origine[2], origine[3]]
    positions = (
        (
            await session.execute(
                text(
                    "SELECT position FROM vitrine v JOIN app_user u ON u.id = v.user_id "
                    "WHERE u.pseudo = 'Alexandre' ORDER BY position"
                )
            )
        )
        .scalars()
        .all()
    )
    assert positions == [1, 2, 3]
    assert (
        await client_connecte.delete(f"/moi/vitrine/{origine[1]}")
    ).status_code == 404
    # Épingler deux fois ne crée pas de doublon.
    await client_connecte.put(f"/moi/vitrine/{origine[1]}")
    r = await client_connecte.put(f"/moi/vitrine/{origine[1]}")
    assert [w["slug"] for w in r.json()] == [
        origine[0],
        origine[2],
        origine[3],
        origine[1],
    ]
    # Remise dans l'ordre d'origine.
    for slug in origine[2:]:
        await client_connecte.delete(f"/moi/vitrine/{slug}")
        await client_connecte.put(f"/moi/vitrine/{slug}")
    assert await _vitrine(client_connecte, session) == origine
    for work_id, depuis in dates:
        await session.execute(
            text(
                "UPDATE vitrine SET created_at = :d WHERE work_id = :w"
                " AND user_id = (SELECT id FROM app_user WHERE pseudo = 'Alexandre')"
            ),
            {"d": depuis, "w": work_id},
        )
    await session.commit()
    fiche = (await client_connecte.get(f"/works/{origine[0]}")).json()
    assert fiche["dans_ma_vitrine"] is True
    parasite = (await client_connecte.get("/works/parasite")).json()
    assert parasite["dans_ma_vitrine"] is False and parasite["vitrine_pleine"] is True


# --- Suggestions ---------------------------------------------------------------


async def test_suggestions_expliquees_et_nouvelles(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    suggestions = (await client_connecte.get("/moi/suggestions")).json()
    assert 0 < len(suggestions) <= 8
    deja = set(
        (
            await session.execute(
                text(
                    "SELECT w.attributes->>'slug' FROM work w WHERE w.id IN ("
                    " SELECT work_id FROM review r JOIN app_user u ON u.id = r.user_id WHERE u.pseudo = 'Alexandre'"
                    " UNION SELECT work_id FROM collection_entry c JOIN app_user u ON u.id = c.user_id"
                    " WHERE u.pseudo = 'Alexandre')"
                )
            )
        )
        .scalars()
        .all()
    )
    slugs = [s["work"]["slug"] for s in suggestions]
    assert not set(slugs) & deja, "jamais une œuvre déjà notée ou en collection"
    assert len(slugs) == len(set(slugs))
    assert all(len(s["raison"]) > 15 for s in suggestions)
    # Les liens directs passent en premier, lus du point de vue de la suggestion.
    assert suggestions[0]["raison"].startswith("Bande originale de « Blade Runner »")


async def test_suggestions_suivent_les_gouts_declares(
    client_connecte: AsyncClient,
) -> None:
    avant = (await client_connecte.get("/auth/session")).json()["gouts"]
    try:
        await client_connecte.put("/moi/gouts", json={"types": ["album"], "genres": []})
        raisons = [
            s["raison"] for s in (await client_connecte.get("/moi/suggestions")).json()
        ]
        assert any(r.startswith("Vous aimez : musique") for r in raisons), raisons
    finally:
        await client_connecte.put("/moi/gouts", json=avant)


# --- Audit du lot P : un compte privé n'alimente aucun fil --------------------


async def test_fil_n_expose_pas_un_compte_prive(
    client: AsyncClient, session: AsyncSession
) -> None:
    # Margaux suit Alexandre (public) et Nadia (privée) dans le jeu.
    suit = (
        await session.execute(
            text(
                "SELECT count(*) FROM follow f JOIN app_user a ON a.id = f.follower_id "
                "JOIN app_user b ON b.id = f.followee_id WHERE a.pseudo = 'Margaux' AND b.pseudo = 'Nadia'"
            )
        )
    ).scalar_one()
    assert suit == 1, "témoin : Margaux suit Nadia"
    await _connecter(client, "margaux@example.org")
    auteurs = {
        a["auteur_pseudo"] for a in (await client.get("/accueil")).json()["activite"]
    }
    assert (
        "Alexandre" in auteurs
    ), "témoin : le compte public suivi alimente bien le fil"
    assert "Nadia" not in auteurs


async def test_on_ne_s_abonne_pas_a_un_compte_prive(
    client: AsyncClient, session: AsyncSession
) -> None:
    await _connecter(client, "alexandre@example.org")
    nadia = await _id(session, "Nadia")
    r = await client.put(f"/users/{nadia}/suivre")
    assert r.status_code == 403
