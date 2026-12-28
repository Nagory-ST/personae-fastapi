"""Couvertures (lot V1) : quelle image pour quelle œuvre, et ce que l'API en dit."""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine
from app.models import Work
from app.services import catalogue
from app.services import couverture as c

IMAGES = Path(
    os.environ.get("AMBIANCES", Path(__file__).parents[2] / "medias" / "ambiances")
)


def test_ordre_des_choix(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(c, "TABLE", {"dans-la-table": "phare", "table-perimee": "zzz"})
    assert c.ambiance("dans-la-table", "film", ["drame"], "train")[:-2] == "train"
    assert c.ambiance("dans-la-table", "film", ["drame"], None)[:-2] == "phare"
    # Un nom disparu ne donne jamais une image absente.
    assert c.ambiance("dans-la-table", "film", [], "zzz")[:-2] == "phare"
    assert c.ambiance("table-perimee", "album", ["folk"], None)[:-2] == "guitare"


def test_du_plus_parlant_au_plus_vague() -> None:
    western = c.ambiance("x", "film", ["drame", "western"], None)[:-2]
    assert western in ("desert", "route")
    # Les mêmes genres ne donnent pas la même famille d'images à un album.
    assert c.ambiance("x", "album", ["jazz", "pop"], None)[:-2] in (
        "trompette",
        "piano",
    )
    assert c.ambiance("x", "film", [], None)[:-2] in ("horizon", "projecteur")
    assert c.ambiance("x", "inconnu", [], None)[:-2] == "horizon"


def test_stable_et_variee() -> None:
    noms = [f"oeuvre-{n}" for n in range(300)]
    un, deux = ([c.ambiance(n, "film", ["thriller"], None) for n in noms] for _ in "ab")
    assert un == deux
    assert len(set(un)) == 9  # trois ambiances, trois lumières


@pytest.mark.skipif(not IMAGES.is_dir(), reason="medias/ non monté")
def test_chaque_ambiance_a_ses_images() -> None:
    attendues = {f"{a}-{v}.webp" for a in c.AMBIANCES for v in (1, 2, 3, "large")}
    assert {x.name for x in IMAGES.iterdir()} == attendues


def test_tables_coherentes() -> None:
    citees = " ".join(
        [*c._PAR_GENRE.values(), *c._PAR_MUSIQUE.values(), *c._PAR_TYPE.values()]
    ).split()
    assert set(citees) | set(c.TABLE.values()) <= set(c.AMBIANCES)
    lignes = Path(c.__file__).with_name("ambiances.tsv").read_text().splitlines()[1:]
    assert len(lignes) == len(c.TABLE) == len(set(lignes))
    assert all(re.fullmatch(r"[a-z0-9-]+\t[a-z]+", x) for x in lignes)


@pytest.mark.integration
async def test_api_carte_et_fiche(client: AsyncClient) -> None:
    fiche = (await client.get("/works/whiplash")).json()
    assert fiche["couverture"] == {
        "ambiance": c.ambiance("whiplash", "film", [], None),
        "createur": "Damien Chazelle",
        "annee": "2014",
        "documentaire": False,
    }
    cartes = (await client.get("/works?limite=100")).json()["items"]
    par_slug = {x["slug"]: x["couverture"] for x in cartes}
    # Une carte et sa fiche ne peuvent pas se contredire.
    assert par_slug["whiplash"] == fiche["couverture"]
    assert par_slug["jodorowskys-dune"]["documentaire"] is True
    # Sans créateur connu : rien, jamais le nom d’un acteur.
    assert {x["createur"] for x in par_slug.values()} >= {None, "Frank Herbert"}


@pytest.mark.integration
async def test_nombre_de_requetes_constant(session: AsyncSession) -> None:
    oeuvres = list(await session.scalars(select(Work).limit(40)))
    moteur = get_engine().sync_engine
    comptes = []
    for n in (2, 40):
        vues = []

        def noter(*_, vues=vues) -> None:
            vues.append(1)

        event.listen(moteur, "before_cursor_execute", noter)
        await catalogue.cartes(session, oeuvres[:n], {})
        event.remove(moteur, "before_cursor_execute", noter)
        comptes.append(len(vues))
    assert comptes[0] == comptes[1]
