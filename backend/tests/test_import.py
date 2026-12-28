"""Import du catalogue depuis Wikidata et Wikipédia (lot F1), sur un faux serveur.

Tout ce qui est créé porte un identifiant Wikidata « Q9000… » et repart à la fin.
"""

from __future__ import annotations

import asyncio
import csv
from collections.abc import AsyncGenerator
from dataclasses import replace
from datetime import date
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.db import get_engine
from app.imports import catalogue
from app.imports import rapprochement as r
from app.imports.wikimedia import ApiIndisponible, Wikimedia
from tests.faux_wikimedia import FauxWikimedia, entite, jour
from tests.test_admin import (  # noqa: F401 — fixtures
    base_admin,
    console,
    heure_figee,
)
from tests.test_admin_oeuvres import admin  # noqa: F401

pytestmark = pytest.mark.integration

RESUME = "Test F1 est un film fictif, écrit pour les essais ( , ). Il ne raconte rien de vrai."


@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    """Sans le filtre de la corbeille, comme l'import."""
    async with async_sessionmaker(get_engine(), expire_on_commit=False)() as s:
        yield s


@pytest_asyncio.fixture(autouse=True)
async def _nettoyer(session: AsyncSession) -> AsyncGenerator[None, None]:
    yield
    await session.rollback()
    q9 = "SELECT {} FROM external_ref WHERE external_id LIKE 'Q9000%'"
    for ordre in (
        f"DELETE FROM work WHERE id IN ({q9.format('work_id')})",  # noqa: S608
        "DELETE FROM work WHERE title LIKE 'Test F1%'",
        # Seulement les personnes créées ici, pas celles du jeu qui ont été reconnues.
        f"DELETE FROM person WHERE id IN ({q9.format('person_id')})"  # noqa: S608
        " AND NOT (attributes ? 'slug')",
        "DELETE FROM external_ref WHERE external_id LIKE 'Q9000%'",
        "DELETE FROM admin_action_log WHERE target_type = 'import_run'",
        "DELETE FROM import_run",
    ):
        await session.execute(text(ordre))
    await session.commit()


@pytest.fixture
def faux() -> FauxWikimedia:
    f = FauxWikimedia()
    f.nommer(
        Q9000001="film",
        Q9000002="television series",
        Q9000003="album",
        Q9000004="novel",
        Q9000005="drama film",
        Q9000006="play",
        Q9000007="single",
        Q9000010="Ada Essai",
        Q9000011="Basile Témoin",
        Q9000012="Euripide Essai",
    )
    return f


def film(qid="Q9000100", nom="Test F1 Phare", an="+2010-05-12", **plus) -> dict:
    base = {
        "P31": "Q9000001",
        "P57": "Q9000010",
        "P577": [jour(an)],
        "P136": "Q9000005",
        "P161": ["Q9000011"],
        "P2047": {"amount": "+97", "unit": "http://www.wikidata.org/entity/Q7727"},
        "P1476": {"text": "Test F1 Lighthouse", "language": "en"},
    }
    return entite(qid, nom, articles={"fr": nom}, **(base | plus))


def ligne(titre="Test F1 Phare", annee=2010, createurs=("Ada Essai",), type_="film"):
    return r.Ligne(type_, False, annee, titre, tuple(createurs), None)


async def importer(faux: FauxWikimedia, *lignes: r.Ligne, essai=False, cache=None):
    fabrique = async_sessionmaker(get_engine(), expire_on_commit=False)
    async with Wikimedia("test@example.org", cache, faux.transport, pause=0) as api:
        suivis = [catalogue.Suivi(x) for x in lignes]
        await catalogue.importer(fabrique, api, suivis, essai)
        return suivis


async def _un(session: AsyncSession, sql: str, **p):
    return (await session.execute(text(sql), p)).one()


# --- La liste ------------------------------------------------------------------------------


def test_la_liste_est_lisible() -> None:
    lignes = r.lire_liste()
    par_type = {t: sum(x.type == t for x in lignes) for t in r.PROPRIETES}
    assert par_type == {"film": 195, "serie": 105, "book": 99, "album": 100}
    assert sum(x.documentaire for x in lignes) == 100
    cles = {(x.type, x.documentaire, x.annee, r.cle(x.titre)) for x in lignes}
    assert len(cles) == len(lignes)


# --- Une œuvre, de bout en bout ----------------------------------------------------------------


async def test_une_oeuvre_complete(
    faux: FauxWikimedia, session: AsyncSession, client: AsyncClient
) -> None:
    faux.ajouter(film(), fr=RESUME)
    (s,) = await importer(faux, ligne())
    assert (s.statut, s.detail) == ("importée", "")
    v = (await client.get("/works/test-f1-phare")).json()
    assert (v["title"], v["original_title"]) == ("Test F1 Phare", "Test F1 Lighthouse")
    assert (v["release_date"], v["date_precision"]) == ("2010-05-12", "day")
    assert (v["runtime_minutes"], v["original_language"]) == (97, "en")
    assert [g["slug"] for g in v["genres"]] == ["drame"]
    assert [(c["full_name"], c["role"]) for c in v["credits"]] == [
        ("Ada Essai", "realisateur"),
        ("Basile Témoin", "acteur"),
    ]
    # Deux sources sur une fiche : la route en refusait plus d'une.
    assert {x["code"] for x in v["sources"]} == {"wikidata", "wikipedia"}
    # Les parenthèses que l'API vide de leur contenu sont retirées.
    assert v["synopsis"].startswith(
        "Test F1 est un film fictif, écrit pour les essais."
    )
    m = v["resume"]
    assert m["url"].startswith("https://fr.wikipedia.org/?curid=")
    assert m["licence_url"].startswith("https://creativecommons.org/licenses/by-sa/4.0")
    # Des parenthèses vides ont été retirées : la mention le dit.
    assert (m["langue"], m["article"], m["modifie"], m["raccourci"]) == (
        "fr",
        "Test F1 Phare",
        False,
        True,
    )
    x = await _un(
        session,
        "SELECT status, items_ok, items_a_verifier, finished_at FROM import_run",
    )
    assert tuple(x)[:3] == ("ok", 1, 0) and x.finished_at
    # Aucune charge brute de personne en base.
    n = await session.scalar(
        text(
            "SELECT count(*) FROM external_ref"
            " WHERE person_id IS NOT NULL AND raw_payload IS NOT NULL"
        )
    )
    assert n == 0


async def test_rejouer_ne_change_rien(
    faux: FauxWikimedia, session: AsyncSession, tmp_path: Path
) -> None:
    # P140, P91 : religion, orientation. Le réalisateur porte ici le titre du film : il
    # est donc lui-même un candidat, comme « Sheryl Crow » l'est pour son album.
    faux.ajouter(
        entite(
            "Q9000016",
            "Test F1 Phare",
            articles={"en": "Test F1 Phare"},
            P31="Q9000001",
            P569=[jour("+1950-01-01")],
            P140="Q9000011",
            P91="Q9000011",
        )
    )
    faux.ajouter(film(), fr=RESUME)
    await importer(faux, ligne(), cache=tmp_path)
    demandes = len(faux.recus)
    (s,) = await importer(faux, ligne(), cache=tmp_path)
    assert s.statut == "déjà au catalogue"
    # Tout est relu sur le disque, sans une requête de plus.
    assert len(faux.recus) == demandes
    # Les personnes n'y sont jamais écrites.
    gardes = "".join(f.read_text() for f in tmp_path.iterdir())
    assert "Q9000016" in gardes and "P57" in gardes
    assert not [p for p in ("P569", "P140", "P91") if p in gardes]
    n = await session.scalar(
        text("SELECT count(*) FROM work WHERE title LIKE 'Test F1%'")
    )
    assert n == 1


async def test_essai_n_ecrit_rien(faux: FauxWikimedia, session: AsyncSession) -> None:
    faux.ajouter(film(), fr=RESUME)
    (s,) = await importer(faux, ligne(), essai=True)
    assert s.statut == "importée"
    for table, filtre in (
        ("work", "title LIKE 'Test F1%'"),
        ("person", "full_name = 'Ada Essai'"),
        ("import_run", "true"),
        ("external_ref", "external_id LIKE 'Q9000%'"),
    ):
        assert not await session.scalar(
            text(f"SELECT count(*) FROM {table} WHERE {filtre}")  # noqa: S608
        ), table


async def test_corbeille_et_exclusion(
    faux: FauxWikimedia, session: AsyncSession
) -> None:
    faux.ajouter(film(), fr=RESUME)
    await importer(faux, ligne())
    await session.execute(
        text("UPDATE work SET deleted_at = now() WHERE title = 'Test F1 Phare'")
    )
    await session.commit()
    (s,) = await importer(faux, ligne())
    assert s.statut == "à la corbeille"
    exclue = r.Ligne("film", False, 2010, "Test F1 Phare", ("Ada Essai",), "-")
    avant = len(faux.recus)
    (s,) = await importer(faux, exclue)
    assert s.statut == "exclue" and len(faux.recus) == avant


async def test_deja_saisie_a_la_main(faux: FauxWikimedia) -> None:
    """« Shining » du jeu : autre titre dans la liste, même œuvre."""
    faux.nommer(Q9000013="Stanley Kubrick")
    e = film("Q9000101", "The Shining", "+1980-05-23", P57="Q9000013")
    e["labels"]["fr"] = {"language": "fr", "value": "Shining"}
    faux.ajouter(e)
    (s,) = await importer(faux, ligne("The Shining", 1980, ["Stanley Kubrick"]))
    assert (s.statut, s.detail) == ("déjà au catalogue", "« Shining »")


# --- Ne pas se tromper d'œuvre -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("changement", "motif"),
    [
        ({"P31": "Q9000007"}, "nature"),
        ({"P31": "Q9000002"}, "nature"),
        ({"P57": "Q9000011"}, "créateur non confirmé"),
        ({"P57": []}, "créateur non confirmé"),
        ({"P577": [jour("+1998-01-01")]}, "année : 1998"),
        ({"P577": []}, "année absente"),
        # Une date « obsolète » ne compte pas.
        ({"P577": [(jour("+2010-01-01"), "deprecated")]}, "année absente"),
    ],
)
async def test_doute_a_verifier(
    faux: FauxWikimedia, session: AsyncSession, changement: dict, motif: str
) -> None:
    faux.ajouter(film(**changement), fr=RESUME)
    (s,) = await importer(faux, ligne())
    assert s.statut == "à vérifier" and motif in s.detail and "Q9000100" in s.detail
    assert not await session.scalar(
        text("SELECT count(*) FROM work WHERE title LIKE 'Test F1%'")
    )


async def test_remakes_et_homonymes(faux: FauxWikimedia) -> None:
    """Même titre : l'année et le réalisateur départagent ; à égalité, on demande."""
    faux.ajouter(film("Q9000100", an="+1960-01-01"))
    faux.ajouter(film("Q9000102", an="+2010-05-12"))
    faux.homonymies.add("Test F1 Phare")
    (s,) = await importer(faux, ligne(), essai=True)
    assert s.qid == "Q9000102"
    faux.ajouter(film("Q9000103", an="+2011-01-01"))
    (s,) = await importer(faux, ligne(), essai=True)
    assert s.statut == "à vérifier" and "plusieurs possibles" in s.detail
    choisie = r.Ligne("film", False, 2010, "Test F1 Phare", ("Ada Essai",), "Q9000103")
    (s,) = await importer(faux, choisie, essai=True)
    assert (s.statut, s.qid) == ("importée", "Q9000103")


async def test_deux_lignes_pour_une_oeuvre(faux: FauxWikimedia) -> None:
    faux.ajouter(film())
    r_ = await importer(faux, ligne(), ligne(annee=2011), essai=True)
    assert [s.statut for s in r_] == ["à vérifier"] * 2


async def test_redirection_vaut_titre(faux: FauxWikimedia) -> None:
    faux.ajouter(film(nom="Test F1 Autre nom"))
    faux.redirections["Test F1 Phare"] = "Test F1 Autre nom"
    (s,) = await importer(faux, ligne(), essai=True)
    assert s.statut == "importée"


# --- Livres anciens, séries, albums ----------------------------------------------------------------


async def test_avant_notre_ere(
    faux: FauxWikimedia,
    client: AsyncClient,
    admin: AsyncClient,  # noqa: F811
) -> None:
    faux.ajouter(
        entite(
            "Q9000110",
            "Test F1 Médée",
            articles={"en": "Test F1 Médée"},
            P31="Q9000006",
            P50="Q9000012",
            P571=[jour("-0450-00-00", 7)],
        ),
        en="Test F1 Medea is a play that was written only so that this test may read it.",
    )
    (s,) = await importer(
        faux, ligne("Test F1 Médée", -431, ["Euripide Essai"], "book")
    )
    assert s.statut == "importée"
    v = (await client.get("/works/test-f1-medee")).json()
    assert (v["release_date"], v["date_libelle"]) == (None, "431 av. J.-C.")
    # Pas d'article français : l'anglais, et la fiche le dit.
    assert v["resume"]["langue"] == "en" and v["resume"]["url"].startswith(
        "https://en."
    )
    carte = (await client.get("/works", params={"type": "book", "limite": 100})).json()
    assert "431 av. J.-C." in {o["date_libelle"] for o in carte["items"]}

    # La console garde la date en texte et la mention, sauf choix contraire.
    f = (await admin.get(f"/oeuvres/{v['id']}")).json()
    assert f["date_libelle"] == "431 av. J.-C." and f["resume"]["modifie"] is False
    champs = {k: f[k] for k in ("type", "titre", "titre_original", "date_sortie")}
    champs |= {k: f[k] for k in ("precision", "date_libelle", "langue", "duree")}
    champs |= {k: f[k] for k in ("attributs", "genres", "version")}
    champs["credits"] = [
        {"personne_id": c["personne_id"], "role": c["role"]} for c in f["credits"]
    ]
    # Dire « réécrit » sans rien réécrire retirerait la mention due.
    r_ = await admin.put(
        f"/oeuvres/{v['id']}",
        json=champs | {"synopsis": f["synopsis"], "resume_reecrit": True},
    )
    assert r_.status_code == 422 and "Wikipédia" in r_.text
    r_ = await admin.put(
        f"/oeuvres/{v['id']}", json=champs | {"synopsis": f["synopsis"] + " Retouché."}
    )
    assert r_.status_code == 200, r_.text
    f = r_.json()
    assert f["date_libelle"] == "431 av. J.-C." and f["resume"]["modifie"] is True
    r_ = await admin.put(
        f"/oeuvres/{v['id']}",
        json=champs
        | {"version": f["version"], "synopsis": "Tout neuf.", "resume_reecrit": True},
    )
    assert r_.json()["resume"] is None
    v = (await client.get("/works/test-f1-medee")).json()
    assert v["resume"] is None and [x["code"] for x in v["sources"]] == ["wikidata"]


async def test_serie_et_createurs(faux: FauxWikimedia, client: AsyncClient) -> None:
    faux.ajouter(
        entite(
            "Q9000120",
            "Test F1 Feuilleton",
            articles={"fr": "Test F1 Feuilleton (série télévisée)"},
            P31="Q9000002",
            P170="Q9000010",
            P57="Q9000011",
            P580=[jour("+2004-09-01")],
            P577=[jour("+1999-01-01")],
            P2437={"amount": "+3", "unit": "1"},
        ),
        fr=RESUME * 30,
    )
    (s,) = await importer(
        faux, ligne("Test F1 Feuilleton", 2004, ["Ada Essai"], "serie")
    )
    assert s.statut == "importée" and s.detail == "sans genre"
    v = (await client.get("/works/test-f1-feuilleton")).json()
    assert v["release_date"] == "2004-09-01" and v["attributes"] == {"seasons": 3}
    assert [c["role"] for c in v["credits"]] == ["createur"]
    # Long : coupé à la fin d'une phrase, et dit.
    assert len(v["synopsis"]) <= r.RESUME_MAX and v["synopsis"].endswith(".")
    assert v["resume"]["raccourci"] is True


# --- Personnes ----------------------------------------------------------------------------------------


async def test_homonyme_du_catalogue(
    faux: FauxWikimedia, session: AsyncSession
) -> None:
    """Denis Villeneuve est au catalogue. Un homonyme né une autre année reste une
    autre personne ; le même est reconnu, et sa fiche n'est pas touchée."""
    dv = await _un(
        session,
        "SELECT id, birth_date, bio FROM person WHERE full_name = 'Denis Villeneuve'",
    )
    autre = entite("Q9000014", "Denis Villeneuve", P569=[jour("+1901-01-01")])
    lui = entite("Q9000015", "Denis Villeneuve", P569=[jour(f"+{dv.birth_date}")])
    faux.ajouter(autre)
    faux.ajouter(lui)
    faux.ajouter(film("Q9000100", "Test F1 Un", P57="Q9000014", P161=["Q9000015"]))
    (s,) = await importer(faux, ligne("Test F1 Un", 2010, ["Denis Villeneuve"]))
    assert s.statut == "importée"
    liees = dict(
        (
            await session.execute(
                text(
                    "SELECT external_id, person_id FROM external_ref"
                    " WHERE external_id IN ('Q9000014', 'Q9000015')"
                )
            )
        ).all()
    )
    assert liees["Q9000015"] == dv.id != liees["Q9000014"]
    apres = await _un(session, "SELECT bio FROM person WHERE id = :i", i=dv.id)
    assert apres.bio == dv.bio


async def test_deces_avant_naissance(
    faux: FauxWikimedia, session: AsyncSession
) -> None:
    """Données de la source incohérentes : l'œuvre passe, les dates non."""
    faux.ajouter(
        entite(
            "Q9000010",
            "Ada Essai",
            P569=[jour("+1950-01-01")],
            P570=[jour("+1940-01-01")],
        )
    )
    faux.ajouter(film())
    (s,) = await importer(faux, ligne())
    assert s.statut == "importée"
    p = await _un(
        session, "SELECT birth_date FROM person WHERE full_name = 'Ada Essai'"
    )
    assert p.birth_date is None


# --- L'API répond mal ----------------------------------------------------------------------------------


async def test_pannes_passageres(faux: FauxWikimedia) -> None:
    faux.ajouter(film())
    faux.pannes = [
        httpx.Response(503),
        httpx.Response(429, headers={"retry-after": "1"}),
        httpx.Response(200, json={"error": {"code": "maxlag"}}),
        httpx.Response(200, json={"error": {"code": "cirrussearch-too-busy-error"}}),
    ]
    (s,) = await importer(faux, ligne(), essai=True)
    assert s.statut == "importée"


@pytest.mark.parametrize(
    ("pannes", "code"),
    [
        ([httpx.Response(429, headers={"retry-after": "3600"})], "quota"),
        ([httpx.Response(429)] * 6, "quota"),
        ([httpx.Response(200, text="<html>")] * 6, "api"),
        ([httpx.Response(302, headers={"location": "https://ailleurs.test"})], "api"),
    ],
)
async def test_arret_propre(
    faux: FauxWikimedia, session: AsyncSession, pannes: list, code: str
) -> None:
    faux.ajouter(film())
    faux.pannes = pannes
    (s,) = await importer(faux, ligne())
    assert s.statut == ""
    x = await _un(session, "SELECT status, error_code, finished_at FROM import_run")
    assert (x.status, x.error_code) == ("failed", code) and x.finished_at


@pytest.mark.parametrize(
    ("refus", "cherches"), [(429, 1), (400, 2), ("cirrussearch-too-busy-error", 2)]
)
async def test_recherche_refusee(
    faux: FauxWikimedia, refus: int | str, cherches: int
) -> None:
    """La recherche a ses limites : les œuvres déjà reconnues entrent quand même."""
    faux.ajouter(film(), fr=RESUME)
    faux.recherches_refusees = {"Test F1 Inconnu": refus}
    inconnus = [ligne(f"Test F1 Inconnu {n}") for n in "ABC"]
    *refuses, s = await importer(faux, *inconnus, ligne())
    assert s.statut == "importée"
    assert all("à relancer" in x.detail for x in refuses)
    textes = {q.url.params.get("search") for q in faux.recus} - {None}
    assert len(textes) == cherches


async def test_un_seul_titre_refuse(faux: FauxWikimedia) -> None:
    faux.ajouter(film(), fr=RESUME)
    faux.recherches_refusees = {"Test F1 Inconnu A": 400}
    a, b = await importer(
        faux, ligne("Test F1 Inconnu A"), ligne("Test F1 Phar"), essai=True
    )
    assert "à relancer" in a.detail
    assert b.statut == "à vérifier" and "Q9000100" in b.detail


async def test_relance_apres_un_choix_a_la_main(
    faux: FauxWikimedia, tmp_path: Path
) -> None:
    """Trancher une ligne ne fait pas redemander les titres de toutes les autres."""
    faux.ajouter(film())
    faux.ajouter(film("Q9000101", "Test F1 Digue"))
    deux = [ligne(), ligne("Test F1 Digue")]
    await importer(faux, *deux, essai=True, cache=tmp_path)
    faux.recus.clear()
    deux[0] = replace(deux[0], wikidata="Q9000100")
    await importer(faux, *deux, essai=True, cache=tmp_path)
    assert not [q for q in faux.recus if q.url.params.get("prop") == "pageprops"]


async def test_annee_de_la_liste(faux: FauxWikimedia, client: AsyncClient) -> None:
    """Ligne tranchée à la main : une date fausse chez Wikidata ne passe pas."""
    faux.ajouter(film(P577=[jour("+1970-01-01", 9)]), fr=RESUME)
    (s,) = await importer(faux, replace(ligne(), wikidata="Q9000100"))
    assert s.statut == "importée"
    v = (await client.get("/works/test-f1-phare")).json()
    assert (v["release_date"], v["date_precision"]) == ("2010-01-01", "year")


async def test_politesse(faux: FauxWikimedia) -> None:
    faux.ajouter(film())
    await importer(faux, ligne(), essai=True)
    for q in faux.recus:
        assert "test@example.org" in q.headers["user-agent"]
        assert q.url.params["maxlag"] == "5"
        assert q.url.scheme == "https" and q.url.host.endswith(
            (".wikidata.org", ".wikipedia.org")
        )


async def test_reponse_demesuree(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.imports.wikimedia.REPONSE_MAX", 1000)
    transport = httpx.MockTransport(lambda _: httpx.Response(200, content=b"x" * 2000))
    async with Wikimedia("a@b", None, transport, pause=0) as api:
        with pytest.raises(ApiIndisponible, match="démesurée"):
            await api.lire("https://www.wikidata.org/w/api.php")


async def test_maxlag_persistant(faux: FauxWikimedia) -> None:
    """Un retard annoncé qui dure ne doit pas empêcher de lire."""
    faux.ajouter(film())
    faux.pannes = [
        httpx.Response(
            200, json={"error": {"code": "maxlag"}}, headers={"retry-after": "5"}
        )
    ] * 3
    (s,) = await importer(faux, ligne(), essai=True)
    assert s.statut == "importée"
    assert "maxlag" in faux.recus[2].url.params
    # Abandonné pour de bon : sinon chaque requête reperdrait le même temps.
    assert not [q for q in faux.recus[3:] if "maxlag" in q.url.params]


# --- Interruption, double lancement, liens -------------------------------------------------


async def test_deux_imports_en_meme_temps(
    faux: FauxWikimedia, session: AsyncSession
) -> None:
    faux.ajouter(film())
    await session.execute(text("SELECT pg_advisory_lock(:v)"), {"v": catalogue.VERROU})
    try:
        with pytest.raises(SystemExit, match="déjà en cours"):
            await importer(faux, ligne())
    finally:
        await session.execute(
            text("SELECT pg_advisory_unlock(:v)"), {"v": catalogue.VERROU}
        )
    assert not faux.recus


async def test_import_mort_cloture_par_le_suivant(
    faux: FauxWikimedia, session: AsyncSession
) -> None:
    await session.execute(
        text(
            "INSERT INTO import_run (id, source_code, kind, status, started_at)"
            " VALUES (gen_random_uuid(), 'wikidata', 'bootstrap', 'running',"
            " now() - interval '1 day')"
        )
    )
    await session.commit()
    faux.ajouter(film())
    await importer(faux, ligne())
    r_ = await session.execute(
        text("SELECT status, error_code FROM import_run ORDER BY started_at")
    )
    assert [tuple(x) for x in r_] == [("failed", "interrompu"), ("ok", None)]


async def test_arret_demande(faux: FauxWikimedia, session: AsyncSession) -> None:
    """`docker stop` : l'import se referme, il ne reste pas « en cours »."""
    faux.ajouter(film())

    def lent(_: httpx.Request) -> httpx.Response:
        tache.cancel()
        return httpx.Response(503)

    faux._repondre = lent
    tache = asyncio.create_task(importer(faux, ligne()))
    with pytest.raises(asyncio.CancelledError):
        await tache
    x = await _un(session, "SELECT status, error_code FROM import_run")
    assert tuple(x) == ("failed", "interrompu")


async def test_une_fiche_bancale_n_arrete_pas_les_autres(
    faux: FauxWikimedia, monkeypatch: pytest.MonkeyPatch
) -> None:
    faux.ajouter(film("Q9000100", "Test F1 Un"))
    faux.ajouter(film("Q9000101", "Test F1 Deux"))
    vraie = catalogue.ecrire

    async def ecrire(session, s, d, genres) -> str:
        if s.qid == "Q9000100":
            raise KeyError("x")
        return await vraie(session, s, d, genres)

    monkeypatch.setattr(catalogue, "ecrire", ecrire)
    un, deux = await importer(faux, ligne("Test F1 Un"), ligne("Test F1 Deux"))
    assert (un.statut, un.detail, deux.statut) == ("échec", "KeyError", "importée")


async def test_liens_en_deux_fois(faux: FauxWikimedia, session: AsyncSession) -> None:
    """Le film d'abord, son livre un autre jour : le lien se crée à l'arrivée du
    second. Retiré dans la console, il ne revient pas."""
    faux.ajouter(film("Q9000100", "Test F1 Film", P144="Q9000101", P155="Q9000102"))
    faux.ajouter(
        entite(
            "Q9000101",
            "Test F1 Livre",
            articles={"fr": "Test F1 Livre"},
            P31="Q9000004",
            P50="Q9000010",
            P577=[jour("+2001-01-01")],
        )
    )
    faux.ajouter(film("Q9000102", "Test F1 Avant", "+2008-01-01"))
    a = ligne("Test F1 Film")
    b = ligne("Test F1 Livre", 2001, type_="book")
    c = ligne("Test F1 Avant", 2008)

    async def liens() -> list[tuple]:
        r_ = await session.execute(
            text(
                "SELECT x.title, l.relation_type_code, y.title FROM work_relation l"
                " JOIN work x ON x.id = l.from_work_id JOIN work y ON y.id = l.to_work_id"
                " WHERE x.title LIKE 'Test F1%' ORDER BY 2"
            )
        )
        return [tuple(x) for x in r_]

    await importer(faux, a)
    assert await liens() == []
    await importer(faux, a, b, c)
    assert await liens() == [
        ("Test F1 Film", "adapte_de", "Test F1 Livre"),
        ("Test F1 Film", "suite_de", "Test F1 Avant"),
    ]
    await session.execute(
        text(
            "DELETE FROM work_relation WHERE relation_type_code = 'suite_de'"
            " AND from_work_id IN (SELECT id FROM work WHERE title = 'Test F1 Film')"
        )
    )
    await session.commit()
    await importer(faux, a, b, c)
    assert len(await liens()) == 1


async def test_arret_avant_validation(
    faux: FauxWikimedia, session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Coupé entre l'écriture et sa validation : rien n'est annoncé qui n'existe pas."""
    faux.ajouter(film())

    async def coupe(*_) -> None:
        raise asyncio.CancelledError

    monkeypatch.setattr(catalogue, "relier", coupe)
    with pytest.raises(asyncio.CancelledError):
        await importer(faux, ligne())
    x = await _un(session, "SELECT status, items_ok FROM import_run")
    assert tuple(x) == ("failed", 0)


async def test_deux_lignes_vers_une_oeuvre_deja_la(faux: FauxWikimedia) -> None:
    """Citée deux fois, elle ne doit pas créer deux fois le même lien."""
    faux.ajouter(film("Q9000100", "Test F1 Film", P144="Q9000101"))
    faux.ajouter(film("Q9000101", "Test F1 Origine", "+2005-01-01"))
    a = ligne("Test F1 Film")
    await importer(faux, a)
    *_, s = await importer(faux, a, a, ligne("Test F1 Origine", 2005))
    assert s.statut == "importée", s.detail


async def test_pas_de_suite_entre_albums(
    faux: FauxWikimedia, session: AsyncSession
) -> None:
    for q, nom, an, plus in (
        ("Q9000130", "Test F1 Disque", "+1976-01-01", {}),
        ("Q9000131", "Test F1 Autre disque", "+1977-01-01", {"P155": "Q9000130"}),
    ):
        faux.ajouter(
            entite(
                q,
                nom,
                articles={"fr": nom},
                **{"P31": "Q9000003", "P175": "Q9000010", "P577": [jour(an)]},
                **plus,
            )
        )
    r_ = await importer(
        faux,
        ligne("Test F1 Disque", 1976, type_="album"),
        ligne("Test F1 Autre disque", 1977, type_="album"),
    )
    assert [s.statut for s in r_] == ["importée"] * 2
    assert not await session.scalar(
        text(
            "SELECT count(*) FROM work_relation l JOIN work w ON w.id = l.from_work_id"
            " WHERE w.title LIKE 'Test F1%'"
        )
    )


# --- Lecture, sans réseau --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("type_", "natures", "attendu"),
    [
        ("film", ["animated feature film"], True),
        ("film", ["film series"], False),
        ("serie", ["manga series"], False),
        ("book", ["dramatic work"], True),
        ("book", ["comic novel"], True),
        ("book", ["comic book series"], False),
        ("serie", ["anime television series"], True),
        ("serie", ["television series episode"], False),
        ("serie", ["film series"], False),
        ("book", ["literary work"], True),
        ("book", ["version, edition or translation"], False),
        ("book", ["film based on a novel"], False),
        ("album", ["studio album"], True),
        ("album", ["single"], False),
    ],
)
def test_natures(type_: str, natures: list[str], attendu: bool) -> None:
    assert r.nature_convient(type_, natures) is attendu


def test_personnes_et_titres() -> None:
    assert r.meme_personne("J. Michael Straczynski", {"joseph michael straczynski"})
    assert r.meme_personne("Lars Kepler Ørsted", {r.cle("Lars Kepler Orsted")})
    assert not r.meme_personne("Joe Russo", {"anthony russo"})
    assert r.cle("The Shining") == r.cle("Shining") == "shining"
    assert r.cle("Lost & Found") == r.cle("Lost and Found")


def test_dates_imprecises() -> None:
    e = entite("Q1", "x", P577=[jour("+1950-00-00", 8), jour("+1954-07-01", 10)])
    assert r.premiere(r.dates(e, ("P577",))) == r.DateLue(1954, None)
    e = entite("Q1", "x", P577=[jour("+1954-00-00", 9), jour("+1954-07-02")])
    assert r.premiere(r.dates(e, ("P577",))).jour == date(1954, 7, 2)
    assert r.premiere([]) is None
    # Une date fausse chez Wikidata ne l'emporte pas sur celle qui concorde.
    e = entite("Q1", "x", P577=[jour("+1899-01-01"), jour("+2010-05-01")])
    assert r.date_retenue(ligne(), e).annee == 2010


def test_genres() -> None:
    a = r.Ligne("album", False, 2000, "x", (), None)
    assert r.genres(a, ["hip hop music", "trip hop"]) == ["hip-hop"]
    assert r.genres(a, ["music therapy"]) == []
    d = r.Ligne("film", True, 2000, "x", (), None)
    assert r.genres(d, ["crime film"])[0] == "documentaire"
    # Wikidata donne « documentary film » à des fictions : la liste seule décide.
    fiction = r.Ligne("film", False, 1984, "x", (), None)
    assert "documentaire" not in r.genres(fiction, ["documentary film", "crime film"])


def test_texte_d_une_source_tierce() -> None:
    assert r.texte_net("a\u202eb\x00c\n d", 50) == "abc d"
    assert r.resume_net("court") == (None, False)


def test_rapport_sans_formule(tmp_path: Path) -> None:
    s = catalogue.Suivi(ligne("=HYPERLINK(1)"))
    s.finir("à vérifier", "+1")
    catalogue.rapport([s], tmp_path / "r.csv")
    lignes = list(
        csv.reader((tmp_path / "r.csv").open(encoding="utf-8-sig"), delimiter=";")
    )
    assert lignes[1][3] == "'=HYPERLINK(1)" and lignes[1][6] == "'+1"


async def test_referentiel_rejouable(session: AsyncSession) -> None:
    """Une base sans jeu de démonstration reçoit types, rôles, genres et sources ; un
    genre renommé dans la console garde son nom."""
    from app.imports import referentiel

    await session.execute(text("UPDATE genre SET label = 'Autre' WHERE slug = 'drame'"))
    await session.execute(text("DELETE FROM genre WHERE slug = 'reggae'"))
    await referentiel.completer(session)
    await referentiel.completer(session)
    noms = dict((await session.execute(text("SELECT slug, label FROM genre"))).all())
    assert noms["drame"] == "Autre" and noms["reggae"] == "Reggae"
    await session.rollback()
