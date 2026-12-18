"""Lot T — thème de profil assorti à la bannière.

Chaque test qui modifie l'état le remet tel quel : l'empreinte du seed le
vérifie après la suite.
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


def _profil_alexandre(s: dict, theme: str | None = None) -> dict:
    corps = {
        "display_name": s["display_name"],
        "bio": s["bio"],
        "banniere_genre": s["banniere_genre"],
        "visibilite": s["visibilite"],
    }
    if theme is not None:
        corps["theme_profil"] = theme
    return corps


async def test_theme_seed_lu_par_un_visiteur(
    client: AsyncClient, session: AsyncSession
) -> None:
    # Théo a choisi le thème assorti (jeu de démo) ; Alexandre garde le défaut.
    # Un visiteur anonyme voit le thème du titulaire.
    await client.post("/auth/deconnexion")
    theo = (await client.get(f"/users/{await _id(session, 'Theo')}/profil")).json()
    alexandre = (
        await client.get(f"/users/{await _id(session, 'Alexandre')}/profil")
    ).json()
    assert theo["theme_profil"] == "banniere"
    assert theo["banniere_genre"] == "fantasy"
    assert alexandre["theme_profil"] == "personae"


async def test_theme_enregistre_relu_et_conserve(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    session_avant = (await client_connecte.get("/auth/session")).json()
    uid = session_avant["id"]
    try:
        # Choisir le thème assorti : relu dans la session et sur le profil.
        r = await client_connecte.put(
            "/moi/profil", json=_profil_alexandre(session_avant, "banniere")
        )
        assert r.status_code == 200
        assert r.json()["reglages"]["theme_profil"] == "banniere"
        assert (await client_connecte.get(f"/users/{uid}/profil")).json()[
            "theme_profil"
        ] == "banniere"
        # Les autres réglages ne bougent pas.
        autres = {k: v for k, v in r.json()["reglages"].items() if k != "theme_profil"}
        assert autres == {
            k: v for k, v in session_avant["reglages"].items() if k != "theme_profil"
        }
        # Un client qui n'envoie pas le thème ne l'efface pas.
        r = await client_connecte.put(
            "/moi/profil", json=_profil_alexandre(session_avant)
        )
        assert r.json()["reglages"]["theme_profil"] == "banniere"
        # Valeur inconnue refusée.
        assert (
            await client_connecte.put(
                "/moi/profil", json=_profil_alexandre(session_avant, "neon")
            )
        ).status_code == 422
        # Le PUT des réglages d'affichage qui renvoie tout le dict le conserve aussi.
        reglages = (await client_connecte.get("/auth/session")).json()["reglages"]
        r = await client_connecte.put(
            "/moi/reglages", json={**reglages, "densite": "compacte"}
        )
        assert r.json()["reglages"]["theme_profil"] == "banniere"
        await client_connecte.put("/moi/reglages", json={**reglages})
    finally:
        await client_connecte.put(
            "/moi/profil", json=_profil_alexandre(session_avant, "personae")
        )
    assert (await client_connecte.get("/auth/session")).json()[
        "reglages"
    ] == session_avant["reglages"]


async def test_theme_reserve_au_titulaire(client: AsyncClient) -> None:
    await client.post("/auth/deconnexion")
    r = await client.put(
        "/moi/profil",
        json={
            "display_name": None,
            "bio": None,
            "banniere_genre": None,
            "visibilite": "prive",
            "theme_profil": "banniere",
        },
    )
    assert r.status_code == 401


async def test_theme_d_un_profil_prive_non_expose(
    client: AsyncClient, session: AsyncSession
) -> None:
    # Nadia est privée (jeu de démo). Même avec un thème choisi, un tiers ne lit
    # que l'identité : thème par défaut et aucune bannière (audit T).
    avant = (
        await session.execute(
            text("SELECT reglages::text FROM app_user WHERE pseudo = 'Nadia'")
        )
    ).scalar_one()
    try:
        await session.execute(
            text(
                'UPDATE app_user SET reglages = reglages || \'{"theme_profil": "banniere"}\'::jsonb'
                " WHERE pseudo = 'Nadia'"
            )
        )
        await session.commit()
        await client.post("/auth/deconnexion")
        nadia = (
            await client.get(f"/users/{await _id(session, 'Nadia')}/profil")
        ).json()
        assert nadia["prive"] is True
        assert nadia["theme_profil"] == "personae"
        assert nadia["banniere_genre"] is None
    finally:
        await session.execute(
            text(
                "UPDATE app_user SET reglages = CAST(:r AS jsonb) WHERE pseudo = 'Nadia'"
            ),
            {"r": avant},
        )
        await session.commit()


async def test_reglages_d_affichage_conservent_le_theme(
    client_connecte: AsyncClient,
) -> None:
    # Un client qui envoie les réglages d'affichage sans le thème ne l'efface pas.
    s = (await client_connecte.get("/auth/session")).json()
    try:
        await client_connecte.put("/moi/profil", json=_profil_alexandre(s, "banniere"))
        r = await client_connecte.put("/moi/reglages", json={"echelle": "cinq"})
        assert r.json()["reglages"]["theme_profil"] == "banniere"
        # Et cette route ne peut pas l'écrire.
        r = await client_connecte.put(
            "/moi/reglages", json={**s["reglages"], "theme_profil": "personae"}
        )
        assert r.json()["reglages"]["theme_profil"] == "banniere"
    finally:
        await client_connecte.put("/moi/reglages", json=s["reglages"])
        await client_connecte.put("/moi/profil", json=_profil_alexandre(s, "personae"))
    assert (await client_connecte.get("/auth/session")).json()["reglages"] == s[
        "reglages"
    ]
