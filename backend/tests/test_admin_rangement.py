"""Personnes, genres et sélections de la console (lot AD2b).

Chaque test travaille sur des fiches « Test AD2 … » qu'il crée, ou remet le jeu
dans son état : `refuser_si_travail` et l'empreinte finale le vérifient.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.seed import seed
from tests.test_admin import (  # noqa: F401 — fixtures
    base_admin,
    console,
    heure_figee,
    nouveau_client,
)
from tests.test_admin_oeuvres import _pour_ecrire, admin, corps  # noqa: F401

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture(autouse=True)
async def _referentiels(session: AsyncSession) -> AsyncGenerator[None, None]:
    """Remet genres et sélections du jeu exactement comme avant."""
    copies = {}
    for table in ("genre", "theme", "work_theme"):
        r = await session.execute(text(f"SELECT * FROM {table}"))  # noqa: S608
        copies[table] = [dict(x) for x in r.mappings()]
    await session.commit()
    yield
    await session.rollback()
    for g in copies["genre"]:
        await session.execute(
            text(
                "UPDATE genre SET label = :label, sort_order = :sort_order WHERE id = :id"
            ),
            g,
        )
    await session.execute(text("DELETE FROM theme"))
    for table in ("theme", "work_theme"):
        for x in copies[table]:
            await session.execute(
                text(f"INSERT INTO {table} ({', '.join(x)}) VALUES (:{', :'.join(x)})"),  # noqa: S608
                x,
            )
    await session.commit()


async def _oeuvre(c: AsyncClient, titre: str, *credits: dict) -> dict:
    r = await c.post("/oeuvres", json=corps(titre, credits=list(credits)))
    assert r.status_code == 201, r.text
    return r.json()


def _role(nom: str, role: str = "acteur", personnage: str | None = None) -> dict:
    return {"nom": nom, "role": role, "personnage": personnage}


async def _personne(c: AsyncClient, i: str) -> dict:
    r = await c.get(f"/personnes/{i}")
    assert r.status_code == 200, r.text
    return r.json()


def _ecrire(p: dict, **plus) -> dict:
    champs = ("nom", "bio", "naissance", "deces", "empreinte")
    return {k: p[k] for k in champs} | plus


# --- Personnes ----------------------------------------------------------------------


async def test_corriger_une_personne(admin: AsyncClient, client: AsyncClient) -> None:  # noqa: F811
    w = await _oeuvre(admin, "Test AD2 film", _role("Test AD2 Zoe"))
    pid = w["credits"][0]["personne_id"]
    p = await _personne(admin, pid)
    r = await admin.put(
        f"/personnes/{pid}",
        json=_ecrire(
            p,
            nom="Test AD2  Zoé Ünal",
            bio=" Une vie. ",
            naissance="1950",
            deces="1950-03-02",
        ),
    )
    assert r.status_code == 200, r.text
    lu = r.json()
    assert (lu["nom"], lu["bio"]) == ("Test AD2 Zoé Ünal", "Une vie.")
    # L'année seule reste une année : aucun 1er janvier inventé.
    assert (lu["naissance"], lu["deces"]) == ("1950", "1950-03-02")
    assert "avant : Test AD2 Zoe" in lu["historique"][0]["detail"]

    public = (await client.get(f"/persons/{pid}")).json()
    assert public["full_name"] == "Test AD2 Zoé Ünal" and public["bio"] == "Une vie."
    # La recherche sans accent suit le nouveau nom.
    page = (await admin.get("/personnes", params={"q": "unal zoe"})).json()
    assert [x["id"] for x in page["items"]] == [pid]

    # Enregistrer sans rien changer n'écrit rien au journal.
    r = await admin.put(f"/personnes/{pid}", json=_ecrire(lu))
    assert len(r.json()["historique"]) == 1
    # Fiche lue avant la correction : refusée, rien n'est écrasé.
    r = await admin.put(f"/personnes/{pid}", json=_ecrire(p, bio="Vieux texte"))
    assert r.status_code == 409
    assert (await _personne(admin, pid))["bio"] == "Une vie."


@pytest.mark.parametrize(
    "faux",
    [
        {"nom": "  "},
        {"naissance": "1961-02-30"},
        {"naissance": "0000"},
        {"naissance": "2101"},
        {"naissance": "31/10/1961"},
        {"naissance": "1961-05-02", "deces": "1961-05-01"},
        {"naissance": "1961", "deces": "1960-12-31"},
        {"nom": "½" * 200},
        {"bio": "a\x00b"},
        {"slug": "x"},
    ],
)
async def test_saisie_refusee(admin: AsyncClient, faux: dict) -> None:  # noqa: F811
    w = await _oeuvre(admin, "Test AD2 film", _role("Test AD2 Zoe"))
    pid = w["credits"][0]["personne_id"]
    p = await _personne(admin, pid)
    r = await admin.put(f"/personnes/{pid}", json=_ecrire(p, **faux))
    assert r.status_code == 422, r.text


async def test_deces_connu_a_l_annee_la_meme_annee(admin: AsyncClient) -> None:  # noqa: F811
    w = await _oeuvre(admin, "Test AD2 film", _role("Test AD2 Zoe"))
    pid = w["credits"][0]["personne_id"]
    p = await _personne(admin, pid)
    r = await admin.put(
        f"/personnes/{pid}", json=_ecrire(p, naissance="1950-06-01", deces="1950")
    )
    assert r.status_code == 200, r.text
    assert (r.json()["naissance"], r.json()["deces"]) == ("1950-06-01", "1950")


async def test_filtres(admin: AsyncClient) -> None:  # noqa: F811
    await _oeuvre(
        admin,
        "Test AD2 film",
        _role("Test AD2 Ada Morel"),
        _role("Test AD2 Morel Ada", "realisateur"),
    )

    async def noms(**f) -> list[str]:
        r = await admin.get("/personnes", params={"q": "test ad2", **f})
        assert r.status_code == 200, r.text
        return [x["nom"] for x in r.json()["items"]]

    deux = ["Test AD2 Ada Morel", "Test AD2 Morel Ada"]
    assert await noms() == deux
    assert await noms(role="realisateur") == deux[1:]
    assert await noms(a_completer=True) == deux
    # Prénom et nom inversés : signalés l'un et l'autre.
    assert await noms(doubles=True) == deux
    tous = (await admin.get("/personnes")).json()
    assert len(tous["items"]) == 25 and tous["total"] == 80
    assert (await admin.get("/personnes", params={"doubles": True})).json()[
        "total"
    ] == 2


async def test_reunir_un_double(
    admin: AsyncClient,  # noqa: F811
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    un = await _oeuvre(admin, "Test AD2 un", _role("Test AD2 Garde"))
    gid = un["credits"][0]["personne_id"]
    # Le double joue aussi dans « un » (avec le personnage), et seul dans « deux ».
    un = (
        await admin.put(
            f"/oeuvres/{un['id']}",
            json=_pour_ecrire(un)
            | {
                "credits": [
                    {"personne_id": gid, "role": "acteur"},
                    _role("Test AD2 Double", "acteur", "Le roi"),
                ]
            },
        )
    ).json()
    did = un["credits"][1]["personne_id"]
    deux = await _oeuvre(
        admin, "Test AD2 deux", {"personne_id": did, "role": "realisateur"}
    )
    d = await _personne(admin, did)
    r = await admin.put(
        f"/personnes/{did}", json=_ecrire(d, bio="Bio du double.", naissance="1950")
    )
    d = r.json()
    g = await _personne(admin, gid)
    await session.execute(
        text(
            "INSERT INTO external_ref (id, source_code, person_id, external_id)"
            " VALUES (gen_random_uuid(), 'manuel', :p, 'test-ad2')"
        ),
        {"p": did},
    )
    await session.commit()

    lot = {
        "double": did,
        "empreinte": g["empreinte"],
        "empreinte_double": d["empreinte"],
    }
    perime = lot | {"empreinte_double": "0" * 32}
    assert (
        await admin.post(f"/personnes/{gid}/fusionner", json=perime)
    ).status_code == 409
    r = await admin.post(f"/personnes/{gid}/fusionner", json=lot)
    assert r.status_code == 200, r.text
    f = r.json()
    # Une seule ligne dans « un », la plus précise ; « deux » a suivi.
    assert {(x["titre"], x["role"], x["personnage"]) for x in f["participations"]} == {
        ("Test AD2 un", "Interprétation", "Le roi"),
        ("Test AD2 deux", "Réalisation", None),
    }
    assert (f["bio"], f["naissance"]) == ("Bio du double.", "1950")
    assert (await _personne(admin, did))["id"] == gid  # l'ancienne adresse suit
    assert (
        await session.scalar(
            text("SELECT person_id FROM external_ref WHERE external_id = 'test-ad2'")
        )
    ) == uuid.UUID(gid)

    # L'ancienne adresse publique mène à la fiche gardée.
    ancien = (await client.get(f"/persons/{did}")).json()
    assert ancien["id"] == gid and ancien["nb_oeuvres"] == 2
    # La fiche d'une œuvre ouverte avant la fusion ne peut plus l'écraser.
    r = await admin.put(f"/oeuvres/{deux['id']}", json=_pour_ecrire(deux))
    assert r.status_code == 409
    r = await admin.post(
        f"/personnes/{gid}/fusionner",
        json={
            "double": gid,
            "empreinte": f["empreinte"],
            "empreinte_double": f["empreinte"],
        },
    )
    assert r.status_code == 422


async def test_fusions_croisees_en_meme_temps(admin: AsyncClient) -> None:  # noqa: F811
    """A absorbe B pendant que B absorbe A : une seule passe, l'autre est prévenue."""
    w = await _oeuvre(admin, "Test AD2 un", _role("Test AD2 Aa"), _role("Test AD2 Bb"))
    a, b = [await _personne(admin, c["personne_id"]) for c in w["credits"]]

    def fusion(x, y):
        return admin.post(
            f"/personnes/{x['id']}/fusionner",
            json={
                "double": y["id"],
                "empreinte": x["empreinte"],
                "empreinte_double": y["empreinte"],
            },
        )

    codes = sorted(
        r.status_code for r in await asyncio.gather(fusion(a, b), fusion(b, a))
    )
    assert codes in ([200, 404], [200, 409]), codes


async def test_supprimer_seulement_une_fiche_sans_oeuvre(
    admin: AsyncClient,  # noqa: F811
    client: AsyncClient,
) -> None:
    w = await _oeuvre(admin, "Test AD2 un", _role("Test AD2 Seule"))
    pid = w["credits"][0]["personne_id"]
    p = await _personne(admin, pid)
    url = f"/personnes/{pid}/supprimer"
    assert (
        await admin.post(url, json={"empreinte": p["empreinte"]})
    ).status_code == 409
    # À la corbeille, l'œuvre peut encore revenir : la personne reste nécessaire.
    await admin.post("/oeuvres/corbeille", json={"ids": [w["id"]]})
    assert (
        await admin.post(url, json={"empreinte": p["empreinte"]})
    ).status_code == 409
    await admin.post("/oeuvres/restaurer", json={"ids": [w["id"]]})
    w = (await admin.get(f"/oeuvres/{w['id']}")).json()
    await admin.put(f"/oeuvres/{w['id']}", json=_pour_ecrire(w) | {"credits": []})
    # Fiche lue quand elle avait une œuvre : à relire d'abord.
    assert (
        await admin.post(url, json={"empreinte": p["empreinte"]})
    ).status_code == 409
    p = await _personne(admin, pid)
    assert not p["visible"]
    assert (await client.get(f"/persons/{pid}")).status_code == 404
    assert (
        await admin.post(url, json={"empreinte": p["empreinte"]})
    ).status_code == 204
    assert (await admin.get(f"/personnes/{pid}")).status_code == 404


# --- Genres --------------------------------------------------------------------------


async def test_genres_nom_et_ordre(admin: AsyncClient, client: AsyncClient) -> None:  # noqa: F811
    async def couleur() -> str:
        r = (await client.get("/search", params={"q": "dune"})).json()
        return next(o["genre"] for o in r["oeuvres"] if o["slug"] == "dune-livre")

    lu = (await admin.get("/genres")).json()
    genres = [{"code": g["code"], "label": g["label"]} for g in lu["genres"]]
    assert len(genres) == 20 and sum(g["oeuvres"] for g in lu["genres"]) > 47
    avant = await couleur()
    # Un autre genre de la même œuvre passe en tête : la couverture change de couleur.
    fiche = (await admin.get("/oeuvres", params={"q": "dune 1965"})).json()["items"][0]
    siens = (await admin.get(f"/oeuvres/{fiche['id']}")).json()["genres"]
    autre = next(s for s in siens if s != avant)
    voulus = sorted(genres, key=lambda g: g["code"] != autre)
    voulus[0]["label"] = "Test AD2 genre"
    r = await admin.put(
        "/genres", json={"genres": voulus, "empreinte": lu["empreinte"]}
    )
    assert r.status_code == 200, r.text
    assert await couleur() == autre
    assert "Test AD2 genre" in (await client.get("/works/dune-livre")).text

    r = await admin.put(
        "/genres", json={"genres": genres, "empreinte": lu["empreinte"]}
    )
    assert r.status_code == 409
    lu = r = (await admin.get("/genres")).json()
    for faux in (
        genres[1:],
        [*genres, genres[0]],
        [
            {**g, "label": "Drâme"}
            if g["code"] == "action"
            else {**g, "label": "drame"}
            if g["code"] == "drame"
            else g
            for g in genres
        ],
        [{**g, "label": " "} for g in genres],
    ):
        r = await admin.put(
            "/genres", json={"genres": faux, "empreinte": lu["empreinte"]}
        )
        assert r.status_code == 422, faux[:2]


# --- Sélections ------------------------------------------------------------------------


async def _accueil(client: AsyncClient) -> dict[str, list[str]]:
    r = (await client.get("/accueil")).json()
    return {s["label"]: [o["title"] for o in s["oeuvres"]] for s in r["selections"]}


async def test_vie_d_une_selection(admin: AsyncClient, client: AsyncClient) -> None:  # noqa: F811
    un = await _oeuvre(admin, "Test AD2 un")
    deux = await _oeuvre(admin, "Test AD2 deux")
    r = await admin.post(
        "/selections", json={"label": "Dystopies", "description": " A  b "}
    )
    assert r.status_code == 201, r.text
    s = r.json()
    # Même nom qu'une autre : adresse distincte, masquée, en dernière place.
    assert s["code"] == "dystopies-2" and not s["publiee"] and s["description"] == "A b"
    url = "/selections/dystopies-2"

    def ecrire(s: dict, **plus) -> dict:
        return {
            "label": s["label"],
            "description": s["description"],
            "publiee": s["publiee"],
            "oeuvres": [o["id"] for o in s["oeuvres"]],
            "empreinte": s["empreinte"],
        } | plus

    # Publiée mais vide : l'accueil ne montre pas un cadre vide.
    r = await admin.put(url, json=ecrire(s, label="Test AD2 choix", publiee=True))
    s = r.json()
    assert "Test AD2 choix" not in await _accueil(client)
    r = await admin.put(url, json=ecrire(s, oeuvres=[deux["id"], un["id"]]))
    assert r.status_code == 200, r.text
    assert (await _accueil(client))["Test AD2 choix"] == [
        "Test AD2 deux",
        "Test AD2 un",
    ]
    # Les fiches ouvertes avant cet ajout ne peuvent plus le défaire en silence.
    for w in (un, deux):
        r2 = await admin.put(f"/oeuvres/{w['id']}", json=_pour_ecrire(w))
        assert r2.status_code == 409

    # L'autre sens : retirée depuis la fiche de l'œuvre, la sélection est périmée.
    s = r.json()
    w = (await admin.get(f"/oeuvres/{un['id']}")).json()
    assert w["selections"] == ["dystopies-2"]
    await admin.put(f"/oeuvres/{un['id']}", json=_pour_ecrire(w) | {"selections": []})
    assert (await admin.put(url, json=ecrire(s, label="Test AD2 x"))).status_code == 409
    s = (await admin.get(url)).json()
    assert [o["titre"] for o in s["oeuvres"]] == ["Test AD2 deux"]

    # Corbeille : signalée ici, absente là-bas, et de retour à sa place.
    await admin.post("/oeuvres/corbeille", json={"ids": [deux["id"]]})
    assert (await admin.get(url)).json()["oeuvres"][0]["corbeille"]
    assert "Test AD2 choix" not in await _accueil(client)
    await admin.post("/oeuvres/restaurer", json={"ids": [deux["id"]]})
    assert "Test AD2 choix" in await _accueil(client)

    for faux in (
        {"oeuvres": [deux["id"], deux["id"]]},
        {"oeuvres": [str(uuid.uuid4())]},
        {"label": ""},
        {"code": "x"},
    ):
        assert (await admin.put(url, json=ecrire(s, **faux))).status_code == 422

    supprimer = f"{url}/supprimer"
    assert (await admin.post(supprimer, json={"empreinte": "0"})).status_code == 409
    r = await admin.post(supprimer, json={"empreinte": s["empreinte"]})
    assert r.status_code == 204
    assert (await admin.get(url)).status_code == 404
    assert (await admin.get(f"/oeuvres/{deux['id']}")).json()["supprimee_le"] is None


async def test_ordre_des_selections(admin: AsyncClient, client: AsyncClient) -> None:  # noqa: F811
    lu = (await admin.get("/selections")).json()
    codes = [s["code"] for s in lu["selections"]]
    avant = list(await _accueil(client))
    r = await admin.put(
        "/selections", json={"codes": codes[::-1], "empreinte": lu["empreinte"]}
    )
    assert r.status_code == 200, r.text
    assert list(await _accueil(client)) == avant[::-1]
    r2 = await admin.put(
        "/selections", json={"codes": codes, "empreinte": lu["empreinte"]}
    )
    assert r2.status_code == 409
    r2 = await admin.put(
        "/selections", json={"codes": codes[1:], "empreinte": r.json()["empreinte"]}
    )
    assert r2.status_code == 422


# --- Garde-fous ----------------------------------------------------------------------


async def test_rien_sans_session(base_admin: None) -> None:  # noqa: F811
    i = uuid.uuid4()
    async with nouveau_client() as c:
        for methode, url in (
            ("GET", "/personnes"),
            ("GET", f"/personnes/{i}"),
            ("PUT", f"/personnes/{i}"),
            ("POST", f"/personnes/{i}/fusionner"),
            ("POST", f"/personnes/{i}/supprimer"),
            ("GET", "/genres"),
            ("PUT", "/genres"),
            ("GET", "/selections"),
            ("POST", "/selections"),
            ("PUT", "/selections"),
            ("GET", "/selections/dystopies"),
            ("PUT", "/selections/dystopies"),
            ("POST", "/selections/dystopies/supprimer"),
        ):
            r = await c.request(methode, url, json={} if methode != "GET" else None)
            assert r.status_code == 401, (methode, url, r.status_code)


async def test_recharger_le_jeu_ne_perd_pas_le_rangement(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    await seed.refuser_si_travail(session)  # jeu d'origine : rien à protéger
    await session.commit()
    s = (await admin.get("/selections/dystopies")).json()
    corps_ = {
        "label": s["label"],
        "description": "Test AD2",
        "publiee": True,
        "oeuvres": [o["id"] for o in s["oeuvres"]],
        "empreinte": s["empreinte"],
    }
    assert (await admin.put("/selections/dystopies", json=corps_)).status_code == 200
    with pytest.raises(SystemExit, match="sélections"):
        await seed.refuser_si_travail(session)


# --- Audit du 28/12 : un test par défaut trouvé ----------------------------------------


async def _reunir(c: AsyncClient, garde: str, double: str):
    g, d = await _personne(c, garde), await _personne(c, double)
    return await c.post(
        f"/personnes/{garde}/fusionner",
        json={
            "double": double,
            "empreinte": g["empreinte"],
            "empreinte_double": d["empreinte"],
        },
    )


@pytest.mark.parametrize(
    ("gardee", "autre", "attendu", "journal"),
    [
        # Année seule du décès, la même que la naissance : reprise, pas perdue.
        (
            ("1950-06-01", None),
            (None, "1950"),
            ("1950-06-01", "1950"),
            "repris : décès",
        ),
        # Plus précise pour la même année : reprise.
        (
            ("1950", None),
            ("1950-06-01", None),
            ("1950-06-01", None),
            "repris : naissance",
        ),
        # Moins précise : rien à signaler.
        (("1950-06-01", None), ("1950", None), ("1950-06-01", None), None),
        # Contradictoire : écartée, et dite.
        (("1950", None), (None, "1940"), ("1950", None), "non repris : décès 1940"),
        (("1950", None), ("1951", None), ("1950", None), "non repris : naissance 1951"),
    ],
)
async def test_fusion_aucune_date_perdue_en_silence(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
    gardee: tuple,
    autre: tuple,
    attendu: tuple,
    journal: str | None,
) -> None:
    w = await _oeuvre(admin, "Test AD2 un", _role("Test AD2 Aa"), _role("Test AD2 Bb"))
    ids = [c["personne_id"] for c in w["credits"]]
    for i, (n, d) in zip(ids, (gardee, autre), strict=True):
        p = await _personne(admin, i)
        r = await admin.put(f"/personnes/{i}", json=_ecrire(p, naissance=n, deces=d))
        assert r.status_code == 200, r.text
    r = await _reunir(admin, *ids)
    assert r.status_code == 200, r.text
    f = r.json()
    assert (f["naissance"], f["deces"]) == attendu
    detail = f["historique"][0]["detail"]
    assert journal in detail if journal else "repris" not in detail
    # Ce qui est repris reste protégé d'un futur import.
    attributs = await session.scalar(
        text("SELECT attributes FROM person WHERE id = :i"), {"i": ids[0]}
    )
    assert ("décès" in attributs["corriges"]) == (journal == "repris : décès")


async def test_fusion_garde_la_place_et_suit_la_chaine(
    admin: AsyncClient,  # noqa: F811
    client: AsyncClient,
) -> None:
    w = await _oeuvre(
        admin,
        "Test AD2 un",
        _role("Test AD2 Aa"),
        _role("Test AD2 Cc"),
        _role("Test AD2 Bb", "acteur", "Le roi"),
    )
    a, c, b = (x["personne_id"] for x in w["credits"])
    assert (await _reunir(admin, a, b)).status_code == 200
    w = (await admin.get(f"/oeuvres/{w['id']}")).json()
    assert [(x["personne_id"], x["personnage"]) for x in w["credits"]] == [
        (a, "Le roi"),
        (c, None),
    ]
    # Puis la fiche gardée rejoint une troisième : les deux anciennes adresses suivent.
    assert (await _reunir(admin, c, a)).status_code == 200
    for ancien in (a, b):
        assert (await client.get(f"/persons/{ancien}")).json()["id"] == c


async def test_supprimer_une_selection_previent_les_fiches_ouvertes(
    admin: AsyncClient,  # noqa: F811
) -> None:
    await admin.post("/selections", json={"label": "Test AD2 s"})
    w = await _oeuvre(admin, "Test AD2 un")
    r = await admin.put(
        f"/oeuvres/{w['id']}", json=_pour_ecrire(w) | {"selections": ["test-ad2-s"]}
    )
    ouverte = r.json()
    s = (await admin.get("/selections/test-ad2-s")).json()
    r = await admin.post(
        "/selections/test-ad2-s/supprimer", json={"empreinte": s["empreinte"]}
    )
    assert r.status_code == 204
    r = await admin.put(f"/oeuvres/{w['id']}", json=_pour_ecrire(ouverte))
    assert r.status_code == 409


async def test_deux_enregistrements_en_meme_temps(admin: AsyncClient) -> None:  # noqa: F811
    """Un seul passe : sans verrou, les deux liraient la même empreinte."""
    w = await _oeuvre(admin, "Test AD2 un", _role("Test AD2 Aa"))
    pid = w["credits"][0]["personne_id"]
    # Vide : aucune œuvre commune dont le verrou ferait attendre à la place du sien.
    await admin.post("/selections", json={"label": "Test AD2 v"})
    for tour in range(6):
        p = await _personne(admin, pid)
        g = (await admin.get("/genres")).json()
        s = (await admin.get("/selections/test-ad2-v")).json()
        genres = [{"code": x["code"], "label": x["label"]} for x in g["genres"]]

        def genre(n: int, genres=genres, g=g, tour=tour):
            neufs = [dict(x) for x in genres]
            neufs[n]["label"] = f"Test AD2 {tour} {n}"
            return admin.put(
                "/genres", json={"genres": neufs, "empreinte": g["empreinte"]}
            )

        def selection(n: int, s=s, tour=tour):
            corps_ = {
                "label": s["label"],
                "description": f"Test AD2 {tour} {n}",
                "publiee": True,
                "oeuvres": [o["id"] for o in s["oeuvres"]],
                "empreinte": s["empreinte"],
            }
            return admin.put("/selections/test-ad2-v", json=corps_)

        def personne(n: int, p=p, tour=tour):
            return admin.put(f"/personnes/{pid}", json=_ecrire(p, bio=f"{tour} {n}"))

        for ecrire in (genre, selection, personne):
            r = await asyncio.gather(ecrire(0), ecrire(1))
            assert sorted(x.status_code for x in r) == [200, 409], ecrire.__name__


async def test_oeuvre_et_reclassement_croises(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    """L'œuvre tient ses genres dans l'ordre des identifiants, comme la page Genres :
    elle attend, elle ne croise pas."""
    w = await _oeuvre(admin, "Test AD2 un")
    ids = (
        await session.execute(text("SELECT id, slug FROM genre ORDER BY id LIMIT 2"))
    ).all()
    await session.execute(
        text("SELECT 1 FROM genre WHERE id = :i FOR UPDATE"), {"i": ids[0].id}
    )
    # Genres donnés à l'envers : seul un tri par identifiant commence par le premier.
    attente = asyncio.create_task(
        admin.put(
            f"/oeuvres/{w['id']}",
            json=_pour_ecrire(w) | {"genres": [ids[1].slug, ids[0].slug]},
        )
    )
    await asyncio.sleep(0.5)
    assert not attente.done()
    # Si l'œuvre tenait déjà le second, cette ligne serait refusée tout de suite.
    await session.execute(
        text("SELECT 1 FROM genre WHERE id = :i FOR UPDATE NOWAIT"), {"i": ids[1].id}
    )
    await session.commit()
    assert (await attente).status_code == 200


async def test_adresses_et_noms_hostiles(admin: AsyncClient) -> None:  # noqa: F811
    for methode, url in (
        ("GET", "/personnes?role=%00"),
        ("GET", "/oeuvres?genre=%00"),
        ("GET", "/oeuvres?type=%00"),
        ("GET", "/selections/%00"),
        ("PUT", "/selections/%00"),
        ("POST", "/selections/%00/supprimer"),
    ):
        r = await admin.request(methode, url, json={} if methode != "GET" else None)
        assert r.status_code == 422, (methode, url, r.status_code)
    for vide in ("\u200b", "\u200d \u202e", "\ufeff"):
        assert (
            await admin.post("/selections", json={"label": vide})
        ).status_code == 422
    # Un caractère invisible collé dans un nom part ; le nom reste.
    r = await admin.post("/selections", json={"label": "Test\u200b AD2\u00ad ok\u202e"})
    assert r.json()["label"] == "Test AD2 ok"


async def test_le_garde_voit_personnes_et_genres(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    lu = (await admin.get("/genres")).json()
    genres = [{"code": g["code"], "label": g["label"]} for g in lu["genres"]]
    genres[0], genres[1] = genres[1], genres[0]
    r = await admin.put(
        "/genres", json={"genres": genres, "empreinte": lu["empreinte"]}
    )
    with pytest.raises(SystemExit, match="genres"):
        await seed.refuser_si_travail(session)
    await session.commit()
    genres[0], genres[1] = genres[1], genres[0]
    r = await admin.put(
        "/genres", json={"genres": genres, "empreinte": r.json()["empreinte"]}
    )
    assert r.status_code == 200
    await seed.refuser_si_travail(session)  # remis : les numéros seuls ont changé
    pid = await session.scalar(text("SELECT id FROM person ORDER BY id LIMIT 1"))
    avant = await session.scalar(
        text("SELECT attributes::text FROM person WHERE id = :i"), {"i": pid}
    )
    await session.commit()
    p = await _personne(admin, str(pid))
    try:
        await admin.put(f"/personnes/{pid}", json=_ecrire(p, bio="Test AD2"))
        with pytest.raises(SystemExit, match="personnes"):
            await seed.refuser_si_travail(session)
    finally:
        await session.rollback()
        await session.execute(
            text(
                "UPDATE person SET bio = :b, attributes = CAST(:a AS jsonb) WHERE id = :i"
            ),
            {"b": p["bio"], "a": avant, "i": pid},
        )
        await session.commit()
