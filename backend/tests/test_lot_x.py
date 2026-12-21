"""Lot X — ambiance et position de la barre de navigation (réglages du compte)."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def test_valeurs_par_defaut(client_connecte: AsyncClient) -> None:
    r = (await client_connecte.get("/auth/session")).json()["reglages"]
    assert r["ambiance"] == "cinema" and r["position_barre"] == "haut"
    assert r["raccourci_recherche"] is True


async def test_enregistrer_puis_relire(client_connecte: AsyncClient) -> None:
    avant = (await client_connecte.get("/auth/session")).json()["reglages"]
    try:
        r = await client_connecte.put(
            "/moi/reglages",
            json={
                **avant,
                "ambiance": "series",
                "position_barre": "gauche",
                "raccourci_recherche": False,
            },
        )
        assert r.status_code == 200
        relu = (await client_connecte.get("/auth/session")).json()["reglages"]
        assert relu["ambiance"] == "series" and relu["position_barre"] == "gauche"
        assert relu["raccourci_recherche"] is False
        # Les autres réglages ne bougent pas, le thème du profil non plus.
        for cle in (
            "echelle",
            "mouvement",
            "densite",
            "classement_amis",
            "theme_profil",
        ):
            assert relu[cle] == avant[cle]
    finally:
        await client_connecte.put("/moi/reglages", json=avant)
    assert (await client_connecte.get("/auth/session")).json()["reglages"] == avant


@pytest.mark.parametrize(
    "champ,valeur",
    [
        ("ambiance", "jeux"),
        ("position_barre", "milieu"),
        ("ambiance", ""),
        ("raccourci_recherche", "peut-etre"),
    ],
)
async def test_valeurs_refusees(
    client_connecte: AsyncClient, champ: str, valeur: object
) -> None:
    avant = (await client_connecte.get("/auth/session")).json()["reglages"]
    r = await client_connecte.put("/moi/reglages", json={**avant, champ: valeur})
    assert r.status_code == 422
    assert (await client_connecte.get("/auth/session")).json()["reglages"] == avant


async def test_ancien_compte_sans_les_cles(client_connecte: AsyncClient) -> None:
    """Un client qui n'envoie pas les nouvelles clés obtient les valeurs par défaut,
    pas les anciennes valeurs du compte (on part de valeurs non par défaut)."""
    avant = (await client_connecte.get("/auth/session")).json()["reglages"]
    nouvelles = ("ambiance", "position_barre", "raccourci_recherche")
    sans = {k: v for k, v in avant.items() if k not in nouvelles}
    try:
        await client_connecte.put(
            "/moi/reglages",
            json={
                **avant,
                "ambiance": "lecture",
                "position_barre": "bas",
                "raccourci_recherche": False,
            },
        )
        assert (
            await client_connecte.put("/moi/reglages", json=sans)
        ).status_code == 200
        relu = (await client_connecte.get("/auth/session")).json()["reglages"]
        assert relu["ambiance"] == "cinema" and relu["position_barre"] == "haut"
        assert relu["raccourci_recherche"] is True
    finally:
        await client_connecte.put("/moi/reglages", json=avant)
