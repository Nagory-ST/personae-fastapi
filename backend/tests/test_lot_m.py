"""Lot M du 17/12/2026 — musique, documentaires, filtres par période et tris.

Chaque contrôle a un témoin : un filtre qui renverrait tout passerait un test
qui ne vérifie que « ça répond 200 ».
"""

from __future__ import annotations

import unicodedata

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.integration


def _cle(titre: str) -> str:
    sans_accents = (
        unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode()
    )
    return sans_accents.lower()


async def _tout(client: AsyncClient, **params) -> list[dict]:
    r = await client.get("/works", params={"limite": 100, **params})
    assert r.status_code == 200, r.text
    return r.json()["items"]


async def test_musique_est_un_domaine(client: AsyncClient) -> None:
    types = {t["code"]: t["label"] for t in (await client.get("/types")).json()}
    assert types.get("album") == "Musique"
    albums = await _tout(client, type="album")
    assert len(albums) == 5
    assert {a["type_label"] for a in albums} == {"Musique"}
    # Témoin : le filtre de type exclut bien le reste du catalogue.
    assert len(await _tout(client)) > len(albums)


async def test_genres_de_la_musique(client: AsyncClient) -> None:
    genres = {
        g["slug"]
        for g in (await client.get("/genres", params={"type": "album"})).json()
    }
    assert {"bande-originale", "jazz"} <= genres
    assert "roman" not in genres  # un genre de livre ne doit pas être proposé


async def test_documentaire_est_un_genre_de_film(client: AsyncClient) -> None:
    docs = await _tout(client, genre="documentaire")
    assert {d["slug"] for d in docs} == {
        "jodorowskys-dune",
        "les-glaneurs-et-la-glaneuse",
    }
    assert {d["type"] for d in docs} == {"film"}


@pytest.mark.parametrize(
    ("depuis", "libelle", "vers"),
    [
        ("dune-2021", "Bande originale", "dune-2021-bo"),
        ("dune-2021-bo", "Bande originale de", "dune-2021"),
        ("jodorowskys-dune", "Porte sur", "dune-livre"),
        ("dune-livre", "Évoqué dans", "jodorowskys-dune"),
    ],
)
async def test_pivots_musique_et_documentaire(
    client: AsyncClient, depuis: str, libelle: str, vers: str
) -> None:
    fiche = (await client.get(f"/works/{depuis}")).json()
    liens = {(r["label"], r["work"]["slug"]) for r in fiche["relations"]}
    assert (libelle, vers) in liens, liens


async def test_fiche_album_credite_le_compositeur(client: AsyncClient) -> None:
    fiche = (await client.get("/works/blade-runner-bo")).json()
    assert [(c["full_name"], c["role"]) for c in fiche["credits"]] == [
        ("Vangelis", "compositeur")
    ]
    assert fiche["sources"][0]["code"] == "manuel"


async def test_filtre_par_decennie(client: AsyncClient) -> None:
    annees = [w["release_year"] for w in await _tout(client, decennie=1990)]
    assert annees and all(1990 <= a <= 1999 for a in annees)
    # Témoin : sans filtre, le catalogue déborde de la décennie.
    assert any(not (1990 <= w["release_year"] <= 1999) for w in await _tout(client))
    assert (await client.get("/works", params={"decennie": 1995})).status_code == 422


async def test_decennies_proposees_coherentes(client: AsyncClient) -> None:
    for params in ({}, {"type": "album"}, {"genre": "jazz"}):
        # Lot Y : les décennies proposées viennent de /facettes.
        decennies = (await client.get("/facettes", params=params)).json()["decennies"]
        assert decennies, params
        for d in decennies:
            n = len(await _tout(client, decennie=d["decennie"], **params))
            assert n == d["nombre"] > 0, (params, d)
        total = len([w for w in await _tout(client, **params) if w["release_year"]])
        assert sum(d["nombre"] for d in decennies) == total


async def test_tri_alphabetique_dans_les_deux_sens(client: AsyncClient) -> None:
    a_z = [w["title"] for w in await _tout(client, tri="titre")]
    z_a = [w["title"] for w in await _tout(client, tri="titre_desc")]
    assert [_cle(t) for t in a_z] == sorted(_cle(t) for t in a_z)
    assert z_a == list(reversed(a_z))


@pytest.mark.parametrize(
    ("tri", "cle", "inverse"),
    [
        ("titre", "titre", False),
        ("titre_desc", "titre", True),
        ("sortie_recente", "annee", True),
        ("sortie_ancienne", "annee", False),
    ],
)
async def test_tris_de_la_collection(
    client_connecte: AsyncClient, tri: str, cle: str, inverse: bool
) -> None:
    r = await client_connecte.get("/collection", params={"tri": tri})
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) > 3
    valeurs = [
        _cle(e["work"]["title"]) if cle == "titre" else (e["work"]["release_year"] or 0)
        for e in items
    ]
    assert valeurs == sorted(valeurs, reverse=inverse), tri
