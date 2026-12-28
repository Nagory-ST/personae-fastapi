"""Inventaire des images libres, sur un faux Commons."""

import csv
from pathlib import Path

import httpx
import pytest

from app.imports import images
from app.imports.wikimedia import ApiIndisponible, QuotaAtteint, Wikimedia

HAUT = "https://upload.wikimedia.org/"


@pytest.mark.parametrize(
    ("licence", "attendu"),
    [
        ("pd", True),
        ("cc0", True),
        ("cc-by-4.0", True),
        ("cc-by-sa-3.0-fr", True),
        ("CC-BY-SA-2.0", True),
        ("cc-by-nc-4.0", False),
        ("cc-by-nd-3.0", False),
        ("cc-by-nc-sa-4.0", False),
        ("fair use", False),
        ("gfdl", False),
        ("", False),
    ],
)
def test_licences(licence: str, attendu: bool) -> None:
    assert images.libre(licence) is attendu


def _declaration(nom: str, rang: str = "normal") -> dict:
    return {
        "rank": rang,
        "mainsnak": {"snaktype": "value", "datavalue": {"value": nom}},
    }


class FauxCommons:
    def __init__(self) -> None:
        self.recus: list[str] = []
        self.statut_image = 200
        self.fiches = {
            "Affiche_a.jpg": ("pd", "image/jpeg", f"{HAUT}a.jpg"),
            "Portrait.jpg": ("cc-by-sa-4.0", "image/jpeg", f"{HAUT}p.jpg"),
            "Couverture.jpg": ("cc-by-nc-4.0", "image/jpeg", f"{HAUT}c.jpg"),
            "Vignette.jpg": ("cc0", "image/jpeg", "https://vignettes.wikimedia.org/v"),
            "Trace.svg": ("cc0", "image/svg+xml", f"{HAUT}t.svg"),
            "Ailleurs.jpg": ("pd", "image/jpeg", "https://ailleurs.test/x.jpg"),
        }
        self.entites = {
            "Q1": {"P18": [_declaration("Portrait.jpg")]}
            | {"P3383": [_declaration("Affiche_a.jpg")]},
            "Q2": {"P18": [_declaration("Couverture.jpg")]},
            "Q3": {"P18": [_declaration("Trace.svg")]},
            "Q4": {"P18": [_declaration("Portrait.jpg", "deprecated")]},
            "Q6": {"P18": [_declaration("Vignette.jpg")]},
            "Q5": {"P18": [_declaration("Ailleurs.jpg")]},
        }

    def __call__(self, q: httpx.Request) -> httpx.Response:
        self.recus.append(str(q.url))
        if q.url.host in ("upload.wikimedia.org", "vignettes.wikimedia.org"):
            return httpx.Response(self.statut_image, content=b"image")
        p = q.url.params
        if p["action"] == "wbgetentities":
            ids = p["ids"].split("|")
            return httpx.Response(
                200,
                json={
                    "entities": {i: {"claims": self.entites.get(i, [])} for i in ids}
                },
            )
        pages, renvois = [], []
        for t in p["titles"].split("|"):
            licence, mime, url = self.fiches[t.removeprefix("File:")]
            vers = t.replace("_", " ")
            if vers != t:
                renvois.append({"from": t, "to": vers})
            info = {
                "mime": mime,
                "url": url,
                "thumburl": url,
                "width": 900,
                "height": 1300,
                "descriptionurl": "https://commons.wikimedia.org/wiki/x",
                "extmetadata": {
                    "License": {"value": licence},
                    "Artist": {"value": '<a href="x">=Ada &amp; Basile</a>'},
                },
            }
            pages.append({"title": vers, "imageinfo": [info]})
        return httpx.Response(
            200, json={"query": {"normalized": renvois, "pages": pages}}
        )


def _oeuvres() -> list[tuple]:
    return [(f"Q{n}", f"oeuvre-{n}", f"Œuvre {n}", "film") for n in range(1, 7)]


async def test_inventaire(tmp_path: Path) -> None:
    faux = FauxCommons()
    async with Wikimedia("a@b.c", None, httpx.MockTransport(faux), 0) as api:
        bilan = await images.inventorier(api, _oeuvres(), tmp_path)
    assert dict(bilan) == {
        "gardée": 2,
        "licence écartée": 1,
        "format écarté": 1,
        "sans image": 1,
        "échec : adresse inattendue (ailleurs.test)": 1,
    }
    # L'affiche passe avant l'image ; rien n'est demandé hors de Commons.
    assert [u for u in faux.recus if u.startswith(HAUT)] == [f"{HAUT}a.jpg"]
    assert not any("ailleurs" in u for u in faux.recus)
    assert sorted(x.name for x in tmp_path.iterdir()) == [
        "inventaire.csv",
        "oeuvre-1.jpg",
        "oeuvre-6.jpg",
    ]
    with (tmp_path / "inventaire.csv").open(encoding="utf-8-sig") as f:
        ligne = next(csv.DictReader(f, delimiter=";"))
    assert ligne["auteur"] == "'=Ada & Basile"


async def test_relance_ne_retelecharge_pas(tmp_path: Path) -> None:
    faux = FauxCommons()
    async with Wikimedia("a@b.c", None, httpx.MockTransport(faux), 0) as api:
        await images.inventorier(api, _oeuvres(), tmp_path)
        faux.recus.clear()
        await images.inventorier(api, _oeuvres(), tmp_path)
    assert not [u for u in faux.recus if u.startswith(HAUT)]


async def test_trop_de_demandes(tmp_path: Path) -> None:
    faux = FauxCommons()
    faux.statut_image = 429
    async with Wikimedia("a@b.c", None, httpx.MockTransport(faux), 0) as api:
        with pytest.raises(QuotaAtteint):
            await images.inventorier(api, _oeuvres(), tmp_path)
        with pytest.raises(ApiIndisponible):
            await api.image("http://upload.wikimedia.org/x.jpg")
        with pytest.raises(ApiIndisponible):
            await api.image("https://faux-wikimedia.org/x.jpg")


async def test_brut_jamais_sur_le_disque(tmp_path: Path) -> None:
    async with Wikimedia("a@b.c", tmp_path, None, 0) as api:
        with pytest.raises(ValueError, match="brute"):
            await api.lire("https://x.test", brut=True)
