"""Lot Y — facettes d'Explorer et paires d'adaptation de l'accueil."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


async def _total(client: AsyncClient, **params: str) -> int:
    return (await client.get("/works", params={**params, "limite": 1})).json()["total"]


async def test_facettes_sans_filtre(client: AsyncClient) -> None:
    f = (await client.get("/facettes")).json()
    assert f["total"] == await _total(client)
    # Chaque domaine annonce exactement ce que la liste renverra.
    for t in f["types"]:
        assert t["nombre"] == await _total(client, type=t["code"])
    assert sum(t["nombre"] for t in f["types"]) == f["total"]
    assert all(g["nombre"] > 0 for g in f["genres"])
    assert [d["decennie"] for d in f["decennies"]] == sorted(
        d["decennie"] for d in f["decennies"]
    )


async def test_chaque_facette_ignore_son_propre_filtre(client: AsyncClient) -> None:
    f = (
        await client.get("/facettes", params={"type": "film", "genre": "drame"})
    ).json()
    # Domaines : comptés avec le genre seulement.
    for t in f["types"]:
        assert t["nombre"] == await _total(client, type=t["code"], genre="drame")
    # Genres : comptés avec le domaine seulement.
    for g in f["genres"]:
        assert g["nombre"] == await _total(client, type="film", genre=g["slug"])
    # Décennies : avec domaine ET genre.
    for d in f["decennies"]:
        assert d["nombre"] == await _total(
            client, type="film", genre="drame", decennie=str(d["decennie"])
        )


async def test_decennie_filtre_les_autres_facettes(client: AsyncClient) -> None:
    f = (await client.get("/facettes", params={"decennie": 2010})).json()
    for t in f["types"]:
        assert t["nombre"] == await _total(client, type=t["code"], decennie="2010")
    assert f["total"] == await _total(client)


@pytest.mark.parametrize(
    "params", [{"decennie": 1955}, {"decennie": 1700}, {"decennie": "abc"}]
)
async def test_decennie_invalide(client: AsyncClient, params: dict) -> None:
    assert (await client.get("/facettes", params=params)).status_code == 422


async def test_filtre_inconnu_ne_casse_rien(client: AsyncClient) -> None:
    f = (
        await client.get("/facettes", params={"genre": "<script>", "type": "inconnu"})
    ).json()
    assert f["genres"] == [] and f["decennies"] == []
    assert all(t["nombre"] == 0 for t in f["types"]) or f["types"] == []


async def test_paires_adaptation_de_l_accueil(client: AsyncClient) -> None:
    selections = {
        s["slug"]: s for s in (await client.get("/accueil")).json()["selections"]
    }
    livre = selections["du-livre-a-l-ecran"]
    assert livre["paires"] == [
        ["dune-livre", "dune-2021"],
        ["androides-moutons-electriques", "blade-runner"],
        ["shining-livre", "shining-film"],
    ]
    assert livre["description"].startswith("Trois livres")
    # Chaque œuvre des paires est bien dans la sélection.
    slugs = {o["slug"] for o in livre["oeuvres"]}
    assert all(a in slugs and b in slugs for a, b in livre["paires"])
    # Une sélection sans adaptation n'en invente pas.
    assert selections["dystopies"]["paires"] == []
