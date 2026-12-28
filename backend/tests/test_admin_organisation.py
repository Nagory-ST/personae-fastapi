"""Tâches, projets et notes de la console (lot AD4).

Chaque test ne touche que ce qui s'appelle « Test AD4 … ».
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import organisation
from app.models import EquipeLot, EquipeNote, EquipeProjet, EquipeTache
from tests.test_admin import (  # noqa: F401 — fixtures
    base_admin,
    console,
    heure_figee,
    nouveau_client,
)
from tests.test_admin_oeuvres import admin  # noqa: F401

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture(autouse=True)
async def _nettoyer(session: AsyncSession) -> AsyncGenerator[None, None]:
    yield
    await session.rollback()
    for table, colonne in (
        ("equipe_note", "titre"),
        ("equipe_tache", "titre"),
        ("equipe_projet", "nom"),
    ):
        await session.execute(
            text(f"DELETE FROM {table} WHERE {colonne} LIKE 'Test AD4%'")  # noqa: S608
        )
    await session.commit()


async def _projet(c: AsyncClient, *lots: str) -> dict:
    p = (await c.post("/projets", json={"nom": "Test AD4 projet"})).json()
    for nom in lots:
        r = await c.post(f"/projets/{p['id']}/lots", json={"nom": nom})
        assert r.status_code == 201, r.text
        p = r.json()
    return p


async def _tache(c: AsyncClient, titre: str = "Test AD4 tâche", **plus) -> dict:
    r = await c.post("/taches", json={"titre": titre, **plus})
    assert r.status_code == 201, r.text
    return r.json()


def _ecrire(x: dict, champs: tuple[str, ...], **plus) -> dict:
    return {c: x[c] for c in (*champs, "empreinte")} | plus


CHAMPS = tuple(organisation.CHAMPS_TACHE)


async def _journal(c: AsyncClient) -> list[tuple[str, str | None]]:
    r = await c.get("/journal", params={"categorie": "equipe"})
    return [(a["action"], a["motif"]) for a in r.json()["items"]]


async def _titres(c: AsyncClient, **f) -> list[str]:
    r = await c.get("/taches", params={"q": "test ad4", **f})
    assert r.status_code == 200, r.text
    return [t["titre"] for t in r.json()["items"]]


# --- Le contenu posé par la migration --------------------------------------------------


async def test_la_beta_est_prete(admin: AsyncClient) -> None:  # noqa: F811
    p = next(
        x for x in (await admin.get("/projets")).json() if x["nom"] == "Bêta Personae"
    )
    f = (await admin.get(f"/projets/{p['id']}")).json()
    assert p["lots"] == len(f["lots"]) and p["bloquants"] == len(f["bloquants"])


# --- Tâches --------------------------------------------------------------------------------


async def test_vie_d_une_tache(admin: AsyncClient) -> None:  # noqa: F811
    p = await _projet(admin, "Lot A")
    o = (await admin.get("/organisation")).json()
    moi = next(a["id"] for a in o["admins"] if a["nom"] == "Testeur")
    assert p["lots"][0]["id"] in {x["id"] for x in o["lots"]}
    t = await _tache(
        admin,
        "  Test AD4\u200b  un ",
        lot_id=p["lots"][0]["id"],
        responsable_id=moi,
        echeance="2027-01-15",
        priorite="haute",
        description="  Deux\nlignes ",
    )
    assert t["titre"] == "Test AD4 un" and t["description"] == "Deux\nlignes"
    assert (t["lot"], t["projet"]) == ("Lot A", "Test AD4 projet")
    assert t["responsable"] == "Testeur" and t["fait_le"] is None

    champs = CHAMPS
    r = await admin.put(
        f"/taches/{t['id']}",
        json=_ecrire(t, champs, statut="fait", titre="Test AD4 deux"),
    )
    assert r.status_code == 200, r.text
    f = r.json()
    assert f["fait_le"] and f["titre"] == "Test AD4 deux" and not f["en_retard"]
    # Fiche lue avant : rien n'est écrasé.
    r = await admin.put(f"/taches/{t['id']}", json=_ecrire(t, champs))
    assert r.status_code == 409
    # Rouverte, elle n'a plus de date de fin (contrainte en base).
    r = await admin.post(
        f"/taches/{t['id']}/statut", json={"statut": "a_faire", "lu": "fait"}
    )
    assert r.json()["fait_le"] is None

    r = await admin.post(
        f"/taches/{t['id']}/supprimer", json={"empreinte": f["empreinte"]}
    )
    assert r.status_code == 409
    r = await admin.post(
        f"/taches/{t['id']}/supprimer",
        json={"empreinte": (await admin.get(f"/taches/{t['id']}")).json()["empreinte"]},
    )
    assert r.status_code == 204
    assert (await admin.get(f"/taches/{t['id']}")).status_code == 404
    assert (await _journal(admin))[:4] == [
        ("tache_supprimee", None),
        ("tache_statut", "fait → à faire"),
        ("tache_statut", "à faire → fait"),
        ("tache_creee", None),
    ]


async def test_glisser_ne_change_qu_un_champ(admin: AsyncClient) -> None:  # noqa: F811
    t = await _tache(admin, echeance="2027-01-15")
    url = f"/taches/{t['id']}"
    r = await admin.post(
        f"{url}/echeance", json={"echeance": "2027-01-20", "lue": "2027-01-15"}
    )
    assert r.json()["echeance"] == "2027-01-20"
    # Quelqu'un d'autre l'a déjà déplacée : l'écran périmé ne l'emporte pas.
    r = await admin.post(
        f"{url}/echeance", json={"echeance": "2027-01-25", "lue": "2027-01-15"}
    )
    assert r.status_code == 409
    r = await admin.post(f"{url}/statut", json={"statut": "en_cours", "lu": "a_faire"})
    assert (r.json()["statut"], r.json()["echeance"]) == ("en_cours", "2027-01-20")
    r = await admin.post(f"{url}/statut", json={"statut": "fait", "lu": "a_faire"})
    assert r.status_code == 409
    r = await admin.post(
        f"{url}/echeance", json={"echeance": None, "lue": "2027-01-20"}
    )
    assert r.json()["echeance"] is None


async def test_deux_admins_en_meme_temps(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    """La première écriture est faite mais pas validée : la seconde attend, puis est
    refusée. Sans verrou, elle lirait l'ancien état et passerait."""
    t = await _tache(admin)
    await session.execute(
        text(
            "UPDATE equipe_tache SET statut = 'en_cours', echeance = '2027-02-02' WHERE id = :i"
        ),
        {"i": t["id"]},
    )
    champs = CHAMPS
    url = f"/taches/{t['id']}"
    attente = asyncio.gather(
        admin.put(url, json=_ecrire(t, champs, titre="Test AD4 perdu")),
        admin.post(f"{url}/statut", json={"statut": "a_verifier", "lu": "a_faire"}),
        admin.post(f"{url}/echeance", json={"echeance": "2027-03-03", "lue": None}),
        admin.post(f"{url}/supprimer", json={"empreinte": t["empreinte"]}),
    )
    await asyncio.sleep(0.5)
    await session.commit()
    assert [r.status_code for r in await attente] == [409] * 4


async def test_ordre_filtres_et_faites(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    p = await _projet(admin, "Lot A", "Lot B")
    a, b = (x["id"] for x in p["lots"])
    await _tache(admin, "Test AD4 basse", priorite="basse", echeance="2027-01-01")
    await _tache(admin, "Test AD4 sans date", lot_id=a)
    await _tache(admin, "Test AD4 tard", echeance="2027-03-01", lot_id=b)
    await _tache(admin, "Test AD4 tôt", echeance="2027-02-01", lot_id=b)
    await _tache(admin, "Test AD4 haute", priorite="haute")
    attendu = ["haute", "tôt", "tard", "sans date", "basse"]
    assert await _titres(admin) == [f"Test AD4 {x}" for x in attendu]
    assert await _titres(admin, lot=a) == ["Test AD4 sans date"]
    assert len(await _titres(admin, projet=p["id"])) == 3
    assert await _titres(admin, priorite="basse") == ["Test AD4 basse"]
    assert await _titres(admin, du="2027-02-01", au="2027-02-28") == ["Test AD4 tôt"]
    assert len(await _titres(admin, responsable="personne")) == 5
    assert await _titres(admin, responsable=str(uuid.uuid4())) == []
    assert (await admin.get("/taches", params={"q": "%"})).json()["items"] == []

    monkeypatch.setattr(organisation, "FAITES_MONTREES", 2)
    for i in range(3):
        await _tache(admin, f"Test AD4 faite {i}", statut="fait", echeance="2027-04-01")
    r = (await admin.get("/taches", params={"q": "ad4 faite"})).json()
    assert len(r["items"]) == 2 and r["faites"] == 3
    assert len(await _titres(admin, q="ad4 faite", toutes=True)) == 3
    # Un mois du calendrier est toujours complet.
    assert (
        len(await _titres(admin, q="ad4 faite", du="2027-04-01", au="2027-04-30")) == 3
    )


async def test_en_retard(admin: AsyncClient) -> None:  # noqa: F811
    jour = organisation.aujourdhui()
    for d, retard in ((jour - timedelta(days=1), True), (jour, False)):
        t = await _tache(admin, echeance=str(d))
        assert t["en_retard"] is retard


@pytest.mark.parametrize(
    "faux",
    [
        {"titre": "  "},
        {"titre": "\u200b"},
        {"titre": "a" * 201},
        {"titre": "a\x00"},
        {"description": "a" * 4001},
        {"statut": "perdu"},
        {"priorite": "x"},
        {"echeance": "2019-12-31"},
        {"echeance": "2101-01-01"},
        {"echeance": "2027-02-30"},
        {"echeance": "0000-01-01"},
        {"fait_le": "2027-01-01"},
    ],
)
async def test_tache_refusee(admin: AsyncClient, faux: dict) -> None:  # noqa: F811
    r = await admin.post("/taches", json={"titre": "Test AD4 x"} | faux)
    assert r.status_code == 422, r.text


# --- Projets et lots -------------------------------------------------------------------------


async def test_lots_ordre_etat_et_suppression(admin: AsyncClient) -> None:  # noqa: F811
    p = await _projet(admin, "Lot A", "Lot B", "Lot C")
    url = f"/projets/{p['id']}"
    lus = [x["id"] for x in p["lots"]]
    voulu = [lus[2], lus[0], lus[1]]
    r = await admin.put(f"{url}/ordre", json={"ids": voulu, "lus": lus})
    assert [x["nom"] for x in r.json()["lots"]] == ["Lot C", "Lot A", "Lot B"]
    assert (
        await admin.put(f"{url}/ordre", json={"ids": lus, "lus": lus})
    ).status_code == 409
    assert (
        await admin.put(f"{url}/ordre", json={"ids": lus[1:], "lus": voulu})
    ).status_code == 422

    t = await _tache(admin, lot_id=lus[0], bloquant=True)
    await _tache(admin, "Test AD4 finie", lot_id=lus[0], statut="fait", bloquant=True)
    p = (await admin.get(url)).json()
    a = next(x for x in p["lots"] if x["id"] == lus[0])
    assert (a["taches"], a["taches_faites"]) == (2, 1)
    # Une tâche faite ne bloque plus.
    assert [x["id"] for x in p["bloquants"]] == [t["id"]]
    ligne = next(x for x in (await admin.get("/projets")).json() if x["id"] == p["id"])
    assert (ligne["lots"], ligne["lots_faits"], ligne["bloquants"]) == (3, 0, 1)

    champs = organisation.CHAMPS_LOT
    r = await admin.put(f"/lots/{lus[0]}", json=_ecrire(a, champs, etat="fait"))
    assert r.status_code == 200, r.text
    assert (
        await admin.put(f"/lots/{lus[0]}", json=_ecrire(a, champs))
    ).status_code == 409
    assert ("lot_etat", "à venir → fait") in await _journal(admin)
    perimee = {"empreinte": a["empreinte"]}
    assert (
        await admin.post(f"/lots/{lus[0]}/supprimer", json=perimee)
    ).status_code == 409
    a = next(x for x in r.json()["lots"] if x["id"] == lus[0])
    r = await admin.post(
        f"/lots/{lus[0]}/supprimer", json={"empreinte": a["empreinte"]}
    )
    assert len(r.json()["lots"]) == 2
    # Ses tâches restent, sans lot ; la fiche lue avant est périmée.
    assert (await admin.get(f"/taches/{t['id']}")).json()["lot"] is None
    r = await admin.put(f"/taches/{t['id']}", json=_ecrire(t, CHAMPS))
    assert r.status_code == 409 and "Ce lot n’existe plus" in r.text


async def test_projet_archive_et_suppression(admin: AsyncClient) -> None:  # noqa: F811
    p = await _projet(admin, "Lot A")
    url = f"/projets/{p['id']}"
    champs = organisation.CHAMPS_PROJET
    lot0 = p["lots"][0]["id"]
    t, u = await _tache(admin, lot_id=lot0), await _tache(admin, "Test AD4 u")
    r = await admin.put(url, json=_ecrire(p, champs, archive=True))
    q = r.json()
    assert q["archive"]
    # Archivé : plus rien n'y entre, mais ce qui y est se modifie encore.
    lots = {x["id"]: x for x in (await admin.get("/organisation")).json()["lots"]}
    assert lots[p["lots"][0]["id"]]["ferme"]
    assert (
        await admin.put(f"/taches/{t['id']}", json=_ecrire(t, CHAMPS, priorite="haute"))
    ).status_code == 200
    for refus in (
        admin.post(f"{url}/lots", json={"nom": "x"}),
        admin.post("/taches", json={"titre": "Test AD4 x", "lot_id": lot0}),
        admin.put(f"/taches/{u['id']}", json=_ecrire(u, CHAMPS, lot_id=lot0)),
    ):
        x = await refus
        assert x.status_code == 409 and "archivé" in x.text
    assert (await admin.put(url, json=_ecrire(p, champs))).status_code == 409
    r = await admin.post(f"{url}/supprimer", json={"empreinte": p["empreinte"]})
    assert r.status_code == 409 and "a changé" in r.text
    r = await admin.post(f"{url}/supprimer", json={"empreinte": q["empreinte"]})
    assert r.status_code == 409 and "lots" in r.json()["detail"]
    lot = q["lots"][0]
    await admin.post(
        f"/lots/{lot['id']}/supprimer", json={"empreinte": lot["empreinte"]}
    )
    r = await admin.post(f"{url}/supprimer", json={"empreinte": q["empreinte"]})
    assert r.status_code == 204
    assert (await admin.get(url)).status_code == 404
    assert ("projet_archive", None) in await _journal(admin)


async def test_deux_lots_au_meme_instant(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    p = await _projet(admin)
    await asyncio.gather(
        *(
            admin.post(f"/projets/{p['id']}/lots", json={"nom": f"L{i}"})
            for i in range(6)
        )
    )
    lots = (await admin.get(f"/projets/{p['id']}")).json()["lots"]
    assert len(lots) == 6
    places = await session.scalars(
        text("SELECT position FROM equipe_lot WHERE projet_id = :p ORDER BY 1"),
        {"p": p["id"]},
    )
    assert list(places) == list(range(6))


# --- Notes --------------------------------------------------------------------------------------


async def test_vie_d_une_note(admin: AsyncClient) -> None:  # noqa: F811
    r = await admin.post(
        "/notes",
        json={
            "titre": "Test AD4 soirée",
            "texte": "Deux amis.",
            "etiquette": " Test  AD4 ",
        },
    )
    n = r.json()
    assert (n["auteur"], n["etiquette"]) == ("Testeur", "Test AD4")
    r = (await admin.get("/notes", params={"etiquette": "Test AD4"})).json()
    assert [x["id"] for x in r["items"]] == [n["id"]] and "Test AD4" in r["etiquettes"]
    assert (await admin.get("/notes", params={"q": "deux AMIS"})).json()["items"]

    champs = ("titre", "texte", "etiquette")
    m = (
        await admin.put(f"/notes/{n['id']}", json=_ecrire(n, champs, texte="Trois."))
    ).json()
    assert (
        await admin.put(f"/notes/{n['id']}", json=_ecrire(n, champs))
    ).status_code == 409
    assert (
        await admin.post(
            f"/notes/{n['id']}/supprimer", json={"empreinte": n["empreinte"]}
        )
    ).status_code == 409
    url = f"/notes/{n['id']}/tache"
    assert (
        await admin.post(url, json={"empreinte": n["empreinte"]})
    ).status_code == 409
    # Deux clics, ou deux admins : une seule tâche.
    r = await asyncio.gather(
        *(admin.post(url, json={"empreinte": m["empreinte"]}) for _ in range(2))
    )
    assert sorted(x.status_code for x in r) == [201, 409]
    assert any("déjà sa tâche" in x.text for x in r)
    t = next(x for x in r if x.status_code == 201).json()
    assert (t["titre"], t["description"], t["statut"]) == (
        "Test AD4 soirée",
        "Trois.",
        "a_faire",
    )
    n = (await admin.get("/notes", params={"etiquette": "Test AD4"})).json()["items"][0]
    assert n["tache_id"] == t["id"]
    # La tâche supprimée, la note reste et peut en refaire une.
    await admin.post(f"/taches/{t['id']}/supprimer", json={"empreinte": t["empreinte"]})
    n = (await admin.get("/notes", params={"etiquette": "Test AD4"})).json()["items"][0]
    assert n["tache_id"] is None
    r = await admin.post(
        f"/notes/{n['id']}/supprimer", json={"empreinte": n["empreinte"]}
    )
    assert r.status_code == 204


async def test_note_trop_longue_pour_une_tache(admin: AsyncClient) -> None:  # noqa: F811
    n = {"titre": "Test AD4 longue", "texte": "a" * 4001}
    n = (await admin.post("/notes", json=n)).json()
    r = await admin.post(f"/notes/{n['id']}/tache", json={"empreinte": n["empreinte"]})
    assert r.status_code == 422 and "4 000" in r.text


# --- Ce que l'audit du 28/12 a trouvé sans test ---------------------------------------


@pytest.mark.parametrize(
    ("modele", "calcul", "avant", "apres"),
    [
        (
            EquipeTache,
            organisation._empreinte_tache,
            {"bloquant": False},
            {
                "titre": "x",
                "description": "x",
                "lot_id": uuid.uuid4(),
                "statut": "fait",
                "priorite": "haute",
                "bloquant": True,
                "responsable_id": uuid.uuid4(),
                "echeance": "2027-01-01",
            },
        ),
        (
            EquipeLot,
            lambda x: organisation._empreinte(x, organisation.CHAMPS_LOT),
            {},
            {"nom": "x", "description": "x", "echeance": "x", "etat": "fait"},
        ),
        (
            EquipeProjet,
            lambda x: organisation._empreinte(x, organisation.CHAMPS_PROJET),
            {"archive": False},
            {"nom": "x", "description": "x", "echeance": "x", "archive": True},
        ),
        (
            EquipeNote,
            lambda x: organisation._empreinte(x, organisation.CHAMPS_NOTE),
            {},
            {"titre": "x", "texte": "x", "etiquette": "x", "tache_id": uuid.uuid4()},
        ),
    ],
)
def test_chaque_champ_change_l_empreinte(modele, calcul, avant, apres) -> None:
    """Un champ hors de l'empreinte s'écraserait sans prévenir."""
    depart = calcul(modele(**avant))
    for champ, valeur in apres.items():
        assert calcul(modele(**(avant | {champ: valeur}))) != depart, champ


async def test_lot_efface_pendant_l_enregistrement(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    p = await _projet(admin, "Lot A")
    lot = p["lots"][0]["id"]
    await session.execute(text("DELETE FROM equipe_lot WHERE id = :i"), {"i": lot})
    attente = asyncio.create_task(
        admin.post("/taches", json={"titre": "Test AD4 x", "lot_id": lot})
    )
    await asyncio.sleep(0.4)
    await session.commit()
    r = await attente
    assert r.status_code == 409 and "Ce lot n’existe plus" in r.text


async def test_le_lot_avant_la_tache(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    """Supprimer un lot tient le lot, puis ses tâches. Enregistrer une tâche doit
    suivre le même ordre : en attendant le lot, il ne tient pas encore la tâche."""
    p = await _projet(admin, "Lot A")
    lot = p["lots"][0]["id"]
    t = await _tache(admin, lot_id=lot)
    await session.execute(
        text("SELECT 1 FROM equipe_lot WHERE id = :i FOR UPDATE"), {"i": lot}
    )
    attente = asyncio.create_task(
        admin.put(f"/taches/{t['id']}", json=_ecrire(t, CHAMPS, priorite="haute"))
    )
    await asyncio.sleep(0.4)
    try:
        await session.execute(
            text("SELECT 1 FROM equipe_tache WHERE id = :i FOR UPDATE NOWAIT"),
            {"i": t["id"]},
        )
    except DBAPIError:
        pytest.fail("la tâche est tenue avant le lot : interblocage possible")
    finally:
        await session.rollback()
        r = await attente
    assert r.status_code == 200


async def test_compte_desactive(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    i = str(uuid.uuid4())
    await session.execute(
        text(
            "INSERT INTO admin_account (id, email, nom, password_hash, totp_secret, activation_avant, is_active)"
            " VALUES (:i, 'ad4-ferme@test.invalid', 'Test AD4 fermé', 'x', 'x', now(), false)"
        ),
        {"i": i},
    )
    await session.commit()
    try:
        listes = (await admin.get("/organisation")).json()
        assert {a["nom"]: a["ferme"] for a in listes["admins"]}["Test AD4 fermé"]
        r = await admin.post(
            "/taches", json={"titre": "Test AD4 x", "responsable_id": i}
        )
        assert r.status_code == 409 and "désactivé" in r.text
        # Déjà responsable avant sa désactivation : la tâche reste modifiable.
        t = await _tache(admin)
        await session.execute(
            text("UPDATE equipe_tache SET responsable_id = :a WHERE id = :i"),
            {"a": i, "i": t["id"]},
        )
        await session.commit()
        t = (await admin.get(f"/taches/{t['id']}")).json()
        r = await admin.put(
            f"/taches/{t['id']}", json=_ecrire(t, CHAMPS, statut="fait")
        )
        assert r.status_code == 200 and r.json()["responsable"] == "Test AD4 fermé"
    finally:
        await session.execute(
            text("DELETE FROM equipe_tache WHERE titre LIKE 'Test AD4%'")
        )
        await session.execute(text("DELETE FROM admin_account WHERE id = :i"), {"i": i})
        await session.commit()


def test_le_jour_est_celui_de_paris(monkeypatch: pytest.MonkeyPatch) -> None:
    class Horloge(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 1, 31, 23, 30, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(organisation, "datetime", Horloge)
    assert str(organisation.aujourdhui()) == "2027-02-01"


async def test_date_impossible(admin: AsyncClient) -> None:  # noqa: F811
    for url in ("/taches", "/journal"):
        for d in ("0000-01-01", "2027-02-30", "x"):
            r = await admin.get(url, params={"du": d})
            assert r.status_code == 422, (url, d, r.status_code)


# --- Garde-fous ----------------------------------------------------------------------------------


async def test_rien_sans_session(base_admin: None) -> None:  # noqa: F811
    """Toutes les routes du module, lues dans le module : une nouvelle est couverte."""
    i = str(uuid.uuid4())
    async with nouveau_client() as c:
        for route in organisation.router.routes:
            url = route.path
            for nom in ("tache", "projet", "lot", "note"):
                url = url.replace(f"{{{nom}}}", i)
            for methode in route.methods:
                r = await c.request(methode, url, json={} if methode != "GET" else None)
                assert r.status_code == 401, (methode, url, r.status_code)


async def test_introuvable_partout(admin: AsyncClient) -> None:  # noqa: F811
    i, e = uuid.uuid4(), {"empreinte": "0"}
    for methode, url, corps in (
        ("GET", f"/taches/{i}", None),
        ("PUT", f"/taches/{i}", {"titre": "Test AD4", **e}),
        ("POST", f"/taches/{i}/statut", {"statut": "fait", "lu": "a_faire"}),
        ("POST", f"/taches/{i}/echeance", {"echeance": None, "lue": None}),
        ("GET", f"/notes/{i}", None),
        ("GET", f"/projets/{i}", None),
        ("PUT", f"/projets/{i}", {"nom": "Test AD4", "archive": False, **e}),
        ("POST", f"/projets/{i}/lots", {"nom": "x"}),
        ("PUT", f"/projets/{i}/ordre", {"ids": [], "lus": []}),
        ("PUT", f"/lots/{i}", {"nom": "x", **e}),
        ("PUT", f"/notes/{i}", {"titre": "Test AD4", **e}),
        ("POST", f"/notes/{i}/tache", e),
        ("POST", f"/notes/{i}/supprimer", e),
    ):
        r = await admin.request(methode, url, json=corps)
        assert r.status_code == 404, (methode, url, r.text)
