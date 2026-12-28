"""Comptes, avis et journal de la console (lot AD3)."""

from __future__ import annotations

import asyncio
import base64
import io
import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import avatar as avatar_service
from tests.test_admin import (  # noqa: F401 — fixtures
    base_admin,
    console,
    heure_figee,
    nouveau_client,
)
from tests.test_admin_oeuvres import admin  # noqa: F401
from tests.test_corbeille import COMPTES, MDP, _adresses, _photo, labo  # noqa: F401

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture(autouse=True)
async def _remettre(session: AsyncSession) -> AsyncGenerator[None, None]:
    """Remet exactement ce qui était là : jamais « tous actifs, tous publiés », qui
    effacerait la modération d'une vraie base."""
    comptes = (
        await session.execute(text("SELECT id, is_active, formule FROM app_user"))
    ).all()
    avis = (await session.execute(text("SELECT * FROM review"))).mappings().all()
    await session.commit()
    yield
    await session.rollback()
    for c in comptes:
        await session.execute(
            text("UPDATE app_user SET is_active = :a, formule = :f WHERE id = :i"),
            {"a": c.is_active, "f": c.formule, "i": c.id},
        )
    for a in avis:
        cles = [k for k in a if k != "id"]
        await session.execute(
            text(
                f"INSERT INTO review ({', '.join(a)}) VALUES (:{', :'.join(a)})"  # noqa: S608
                " ON CONFLICT (id) DO UPDATE SET "
                + ", ".join(f"{k} = excluded.{k}" for k in cles)
            ),
            dict(a),
        )
    await session.commit()


async def _id(session: AsyncSession, pseudo: str) -> str:
    i = await session.scalar(
        text("SELECT id FROM app_user WHERE pseudo = :p"), {"p": pseudo}
    )
    await session.commit()
    return str(i)


async def _connecter(c: AsyncClient, qui: str = "margaux", mdp: str = MDP):
    return await c.post(
        "/auth/connexion", json={"email": f"{qui}@example.org", "mot_de_passe": mdp}
    )


# --- Comptes ------------------------------------------------------------------------


async def test_liste_et_fiche(admin: AsyncClient, session: AsyncSession) -> None:  # noqa: F811
    r = (await admin.get("/comptes")).json()
    assert r["total"] == r["actifs"] == 4 and r["desactives"] == 0
    assert [x["pseudo"] for x in r["items"]] == [
        "Alexandre",
        "Margaux",
        "Nadia",
        "Theo",
    ]
    for ligne in r["items"]:
        for table, cle in (("review", "avis"), ("collection_entry", "collection")):
            n = await session.scalar(
                text(f"SELECT count(*) FROM {table} WHERE user_id = :u"),  # noqa: S608
                {"u": ligne["id"]},
            )
            assert ligne[cle] == n
    assert (await admin.get("/comptes", params={"q": "MARG"})).json()["total"] == 1
    assert (await admin.get("/comptes", params={"q": "%"})).json()["total"] == 0
    assert (await admin.get("/comptes", params={"etat": "desactive"})).json()[
        "items"
    ] == []
    assert (await admin.get("/comptes", params={"formule": "prime"})).json()[
        "total"
    ] == 0
    # Rien de personnel sans le demander, dans la liste comme sur la fiche.
    fiche = await admin.get(f"/comptes/{r['items'][1]['id']}")
    for reponse in (fiche.text, str(r)):
        assert "example.org" not in reponse and "$2b$" not in reponse
    assert (await admin.get(f"/comptes/{uuid.uuid4()}")).status_code == 404


async def test_adresse_sur_demande_et_journalisee(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    margaux = await _id(session, "Margaux")
    r = await admin.post(f"/comptes/{margaux}/email")
    assert r.json() == {"email": "margaux@example.org"}
    r = await admin.post("/comptes/par-email", json={"email": " Margaux@Example.org "})
    assert r.json() == {"id": margaux}
    r = await admin.post("/comptes/par-email", json={"email": "margaux"})
    assert r.status_code == 404
    j = (await admin.get("/journal", params={"categorie": "communaute"})).json()
    assert [a["action"] for a in j["items"][:2]] == ["membre_cherche", "membre_email"]
    # Le journal renvoie à la fiche sans nommer le membre.
    assert j["items"][0]["cible_id"] == margaux and j["items"][0]["cible"] is None
    assert "argaux" not in str(j["items"][:2])


async def test_desactiver_coupe_tout_et_se_defait(
    admin: AsyncClient,  # noqa: F811
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    margaux = await _id(session, "Margaux")
    assert (await _connecter(client)).status_code == 200
    url = f"/comptes/{margaux}"
    assert (
        await admin.post(f"{url}/desactiver", json={"motif": " x "})
    ).status_code == 422
    # Deux admins au même instant : un seul enregistrement, une seule ligne.
    r = await asyncio.gather(
        *(admin.post(f"{url}/desactiver", json={"motif": "Test AD3"}) for _ in range(2))
    )
    assert sorted(x.status_code for x in r) == [200, 409]
    f = (await admin.get(url)).json()
    assert not f["actif"]
    assert [h["action"] for h in f["historique"]][:1] == ["membre_desactive"]
    assert (await admin.get("/comptes", params={"etat": "desactive"})).json()[
        "total"
    ] == 1

    # Session déjà ouverte : coupée. Connexion : refusée, avec une raison pour qui a
    # le bon mot de passe seulement.
    assert (await client.get("/auth/session")).json() is None
    r = await _connecter(client)
    assert r.status_code == 403 and "désactivé" in r.json()["detail"]
    r = await _connecter(client, mdp="faux-mot-de-passe")
    assert r.status_code == 401 and "désactivé" not in r.json()["detail"]
    assert (await client.get(f"/users/{margaux}")).status_code == 404

    r = await admin.post(f"{url}/reactiver", json={"motif": "Erreur"})
    assert r.status_code == 200 and r.json()["actif"]
    assert (await _connecter(client)).status_code == 200


@pytest.mark.parametrize("pseudo", ["Margaux", "Theo"])
async def test_desactive_vaut_supprime_pour_les_autres(
    labo: AsyncSession,  # noqa: F811
    pseudo: str,
) -> None:
    """L'oracle de la corbeille, appliqué aux comptes : pour tous les autres, un
    compte désactivé est indiscernable d'un compte supprimé."""
    adresses = await _adresses(labo)
    autres = [c for c in COMPTES if c != pseudo.lower()]
    await labo.execute(
        text("UPDATE app_user SET is_active = false WHERE pseudo = :p"), {"p": pseudo}
    )
    await labo.commit()
    desactive = await _photo(adresses, autres)
    await labo.execute(text("DELETE FROM app_user WHERE pseudo = :p"), {"p": pseudo})
    await labo.commit()
    supprime = await _photo(adresses, autres)
    ecarts = [k for k in supprime if supprime[k] != desactive[k]]
    assert not ecarts, ecarts[:10]


async def test_formule(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    margaux = await _id(session, "Margaux")
    url = f"/comptes/{margaux}/formule"
    r = await admin.post(url, json={"formule": "prime"})
    assert r.json()["formule"] == "prime"
    assert r.json()["historique"][0]["detail"] == "formule prime"
    assert (await admin.post(url, json={"formule": "prime"})).status_code == 409
    # « Créateur » se valide à deux, jamais par ce bouton.
    assert (await admin.post(url, json={"formule": "createur"})).status_code == 422


async def test_l_api_publique_ne_change_ni_formule_ni_lien(
    session: AsyncSession,
) -> None:
    for colonne in ("formule", "lien_console"):
        for droit in ("UPDATE", "INSERT"):
            assert not await session.scalar(
                text("SELECT has_column_privilege('personae_app', 'app_user', :c, :d)"),
                {"c": colonne, "d": droit},
            )


async def test_la_console_ne_lit_pas_l_intime(session: AsyncSession) -> None:
    for colonne in ("password_hash", "bio", "reglages", "gouts"):
        assert not await session.scalar(
            text(
                "SELECT has_column_privilege('personae_admin', 'app_user', :c, 'SELECT')"
            ),
            {"c": colonne},
        )
    for colonne in ("rating", "body", "user_id"):
        assert not await session.scalar(
            text(
                "SELECT has_column_privilege('personae_admin', 'review', :c, 'UPDATE')"
            ),
            {"c": colonne},
        )
    assert not await session.scalar(
        text(
            "SELECT has_column_privilege('personae_admin', 'collection_entry', 'status', 'SELECT')"
        )
    )


# --- Avis ---------------------------------------------------------------------------


async def _un_avis(session: AsyncSession, pseudo: str = "Margaux") -> tuple[str, str]:
    r = (
        await session.execute(
            text(
                "SELECT r.id, w.slug FROM review r JOIN work w ON w.id = r.work_id"
                " JOIN app_user u ON u.id = r.user_id"
                " WHERE u.pseudo = :p AND r.body <> '' ORDER BY r.id LIMIT 1"
            ),
            {"p": pseudo},
        )
    ).one()
    await session.commit()
    return str(r.id), r.slug


async def _lu(c: AsyncClient, avis: str) -> dict:
    """L'empreinte de l'avis tel que la liste le montre."""
    for page in range(1, 6):
        r = (await c.get("/avis", params={"page": page})).json()
        for a in r["items"]:
            if a["id"] == avis:
                return {"empreinte": a["empreinte"]}
    raise AssertionError("avis absent de la liste")


async def test_retirer_un_avis(
    admin: AsyncClient,  # noqa: F811
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    avis, slug = await _un_avis(session)
    await _connecter(client)
    lu = await _lu(admin, avis)
    avant = (await client.get(f"/works/{slug}")).json()
    # Un « Annuler » obtenu AVANT le retrait, puis rejoué après.
    jeton = (await client.delete(f"/works/{slug}/avis")).json()["jeton_annulation"]
    assert (await client.post("/annulations", json={"jeton": jeton})).status_code == 200

    r = await asyncio.gather(
        *(
            admin.post(f"/avis/{avis}/retirer", json={"motif": "Injures"} | lu)
            for _ in range(2)
        )
    )
    assert sorted(x.status_code for x in r) == [204, 409]
    vue = (await client.get(f"/works/{slug}")).json()
    assert avis not in {a["id"] for a in vue["avis"]}
    assert vue["rating_count"] == avant["rating_count"] - 1
    assert vue["mon_avis_retire"] == "Injures"
    # Ni modifier, ni supprimer pour republier, ni rejouer l'ancien « Annuler ».
    assert (
        await client.put(f"/works/{slug}/avis", json={"rating": 9})
    ).status_code == 403
    assert (await client.delete(f"/works/{slug}/avis")).status_code == 403
    assert (await client.post("/annulations", json={"jeton": jeton})).status_code == 400
    # Le motif ne regarde que son auteur.
    async with AsyncClient(transport=client._transport, base_url=client.base_url) as c:
        assert "Injures" not in (await c.get(f"/works/{slug}")).text
        await _connecter(c, "theo")
        assert "Injures" not in (await c.get(f"/works/{slug}")).text

    r = await admin.post(
        f"/avis/{avis}/republier", json={"motif": "Relu, rien à redire"} | lu
    )
    assert r.status_code == 204
    apres = (await client.get(f"/works/{slug}")).json()
    assert apres["avis"] == avant["avis"] and apres["mon_avis_retire"] is None
    j = (await admin.get("/journal")).json()["items"]
    assert [(a["action"], a["cible"]) for a in j[:2]] == [
        ("avis_republie", avant["title"]),
        ("avis_retire", avant["title"]),
    ]


async def test_liste_des_avis_et_profil_prive(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    r = (await admin.get("/avis")).json()
    assert r["total"] == r["publies"] == 106 and len(r["items"]) == 25
    assert (await admin.get("/avis", params={"etat": "retire"})).json()["total"] == 0
    dune = (await admin.get("/avis", params={"q": "dune"})).json()
    assert 0 < dune["total"] < 106
    avec = (await admin.get("/avis", params={"avec_texte": True})).json()
    assert all(a["texte"] for a in avec["items"])
    margaux = await _id(session, "Margaux")
    n = (await admin.get("/avis", params={"compte": margaux})).json()["total"]
    assert n == (await admin.get(f"/comptes/{margaux}")).json()["avis"]
    await session.execute(
        text("UPDATE app_user SET visibilite = 'prive' WHERE id = :i"), {"i": margaux}
    )
    await session.commit()
    try:
        r = await admin.get("/avis", params={"compte": margaux})
        assert r.status_code == 403
    finally:
        await session.execute(
            text("UPDATE app_user SET visibilite = 'public' WHERE id = :i"),
            {"i": margaux},
        )
        await session.commit()


# --- Journal ------------------------------------------------------------------------


async def test_filtres_du_journal(admin: AsyncClient, session: AsyncSession) -> None:  # noqa: F811
    margaux = await _id(session, "Margaux")
    await admin.post(f"/comptes/{margaux}/email")
    tout = (await admin.get("/journal")).json()
    moi = next(a["id"] for a in tout["admins"] if a["nom"] == "Testeur")
    miens = (await admin.get("/journal", params={"acteur": moi})).json()
    assert miens["total"] == 3  # compte créé, activé, puis l'adresse lue
    s = (
        await admin.get("/journal", params={"acteur": moi, "categorie": "securite"})
    ).json()
    assert [a["action"] for a in s["items"]] == ["compte_active", "compte_cree"]
    jour = str(
        await session.scalar(text("SELECT (now() AT TIME ZONE 'Europe/Paris')::date"))
    )
    f = {"acteur": moi, "du": jour, "au": jour}
    assert (await admin.get("/journal", params=f)).json()["total"] == 3
    f = {"acteur": moi, "au": "2020-01-01"}
    assert (await admin.get("/journal", params=f)).json()["total"] == 0
    assert (await admin.get("/journal", params={"categorie": "x"})).status_code == 422
    assert (
        await admin.get("/journal", params={"automatique": True})
    ).status_code == 200


async def test_minuit_est_celui_de_paris(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    """23 h 30 UTC le 5 janvier, c'est déjà le 6 à Paris."""
    await session.execute(
        text(
            "INSERT INTO admin_action_log (id, actor_id, action_code, target_type,"
            " target_id, target_label, created_at) SELECT gen_random_uuid(), id,"
            " 'oeuvre_ajoutee', 'work', gen_random_uuid(), 'Test AD2 minuit',"
            " '2026-01-05 23:30+00' FROM admin_account WHERE nom = 'Testeur'"
        )
    )
    await session.commit()

    async def vu(jour: str) -> int:
        f = {"du": jour, "au": jour}
        return (await admin.get("/journal", params=f)).json()["total"]

    assert (await vu("2026-01-05"), await vu("2026-01-06")) == (0, 1)


async def test_rien_sans_session(base_admin: None) -> None:  # noqa: F811
    i = uuid.uuid4()
    async with nouveau_client() as c:
        for methode, url in (
            ("GET", "/comptes"),
            ("POST", "/comptes/par-email"),
            ("GET", f"/comptes/{i}"),
            ("POST", f"/comptes/{i}/email"),
            ("POST", f"/comptes/{i}/desactiver"),
            ("POST", f"/comptes/{i}/reactiver"),
            ("POST", f"/comptes/{i}/formule"),
            ("POST", f"/comptes/{i}/avatar/retirer"),
            ("GET", "/avis"),
            ("POST", f"/avis/{i}/retirer"),
            ("POST", f"/avis/{i}/republier"),
        ):
            r = await c.request(methode, url, json={} if methode != "GET" else None)
            assert r.status_code == 401, (methode, url, r.status_code)


# --- Audit du 28/12 : un test par défaut trouvé ----------------------------------------


async def test_on_ne_retire_que_ce_qu_on_a_lu(
    admin: AsyncClient,  # noqa: F811
    client: AsyncClient,
    session: AsyncSession,
) -> None:
    avis, slug = await _un_avis(session)
    lu = await _lu(admin, avis)
    await _connecter(client)
    r = await client.put(f"/works/{slug}/avis", json={"rating": 8, "body": "Corrigé."})
    assert r.status_code == 200
    r = await admin.post(f"/avis/{avis}/retirer", json={"motif": "Injures"} | lu)
    assert r.status_code == 409
    assert (await client.get(f"/works/{slug}")).json()["mon_avis_retire"] is None
    r = await admin.post(
        f"/avis/{uuid.uuid4()}/retirer", json={"motif": "Injures"} | lu
    )
    assert r.status_code == 404


@pytest.mark.parametrize("geste", ["modifier", "supprimer", "annuler"])
async def test_un_retrait_en_cours_ne_se_contourne_pas(
    client: AsyncClient,
    session: AsyncSession,
    geste: str,
) -> None:
    """Le retrait est écrit mais pas encore validé quand l'auteur agit : il attend,
    puis il est refusé. Sans verrou, il lirait « publié » et passerait."""
    avis, slug = await _un_avis(session)
    await _connecter(client)
    url = f"/works/{slug}/avis"
    jeton = (await client.delete(url)).json()["jeton_annulation"]
    await client.post("/annulations", json={"jeton": jeton})
    await session.execute(
        text("UPDATE review SET status = 'retire', removal_reason = 'x' WHERE id = :i"),
        {"i": avis},
    )
    attente = asyncio.create_task(
        {
            "modifier": lambda: client.put(url, json={"rating": 9, "body": "Encore"}),
            "supprimer": lambda: client.delete(url),
            "annuler": lambda: client.post("/annulations", json={"jeton": jeton}),
        }[geste]()
    )
    await asyncio.sleep(0.4)
    await session.commit()
    assert (await attente).status_code == (400 if geste == "annuler" else 403)
    etat = await session.execute(
        text("SELECT status, body FROM review WHERE id = :i"), {"i": avis}
    )
    statut, texte = etat.one()
    assert statut == "retire" and texte != "Encore"


def _png(n: int) -> str:
    sortie = io.BytesIO()
    Image.new("RGB", (900, 300), (n, 120, 60)).save(sortie, format="PNG")
    return "data:image/png;base64," + base64.b64encode(sortie.getvalue()).decode()


@pytest.mark.parametrize("quoi", ["avatar", "banniere"])
async def test_import_et_retrait_d_image_en_meme_temps(
    admin: AsyncClient,  # noqa: F811
    client: AsyncClient,
    session: AsyncSession,
    monkeypatch: pytest.MonkeyPatch,
    quoi: str,
) -> None:
    """Le retrait est écrit mais pas validé quand le membre importe une autre image :
    il attend, puis repart d'un compte relu. Le compte et l'image restent d'accord."""
    monkeypatch.setattr(avatar_service, "import_permis", lambda _: True)
    margaux = await _id(session, "Margaux")
    await _connecter(client)
    cle = "photo" if quoi == "avatar" else quoi
    vide = "avatar = NULL, avatar_version = NULL"
    if quoi == "banniere":
        vide = "banniere_version = NULL"
    url = f"/moi/{quoi}/image"
    try:
        assert (await client.put(url, json={"donnees": _png(1)})).status_code == 200
        for ordre in (
            f"UPDATE app_user SET {vide} WHERE id = :u",  # noqa: S608
            f"DELETE FROM {quoi}_image WHERE user_id = :u",  # noqa: S608
        ):
            await session.execute(text(ordre), {"u": margaux})
        attente = asyncio.create_task(client.put(url, json={"donnees": _png(200)}))
        await asyncio.sleep(0.6)
        await session.commit()
        assert (await attente).status_code == 200
        reste = await session.scalar(
            text(f"SELECT empreinte FROM {quoi}_image WHERE user_id = :u"),  # noqa: S608
            {"u": margaux},
        )
        await session.commit()
        assert reste and (await admin.get(f"/comptes/{margaux}")).json()[cle] == reste
    finally:
        await session.rollback()
        await client.delete("/moi/avatar")
        await client.delete("/moi/banniere/image")


async def test_motif_vide_ou_invisible(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    margaux = await _id(session, "Margaux")
    for vide in ("", "   ", "\u200b\u200b\u200b", "\u202e" * 3, "\u2800" * 3, "..."):
        r = await admin.post(f"/comptes/{margaux}/desactiver", json={"motif": vide})
        assert r.status_code == 422, repr(vide)
    r = await admin.post(
        f"/comptes/{margaux}/desactiver", json={"motif": "Ligne\u202e une\nligne deux"}
    )
    assert r.json()["historique"][0]["detail"] == "Ligne une\nligne deux"


async def test_recherche_ratee_notee_sans_l_adresse(admin: AsyncClient) -> None:  # noqa: F811
    await admin.post("/comptes/par-email", json={"email": "inconnu@example.net"})
    j = await admin.get("/journal")
    assert j.json()["items"][0]["action"] == "membre_introuvable"
    assert "inconnu@" not in j.text


async def test_le_retrait_mene_a_son_auteur(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    avis, _ = await _un_avis(session)
    margaux = await _id(session, "Margaux")
    avant = (await admin.get(f"/comptes/{margaux}")).json()
    lu = await _lu(admin, avis)
    await admin.post(f"/avis/{avis}/retirer", json={"motif": "Injures"} | lu)
    ligne = (await admin.get("/journal")).json()["items"][0]
    assert ligne["cible_compte"] == margaux and "Margaux" not in str(ligne)
    f = (await admin.get(f"/comptes/{margaux}")).json()
    assert f["historique"][0]["action"] == "avis_retire"
    assert (f["avis"], f["avis_retires"]) == (avant["avis"] - 1, 1)
    r = (await admin.get("/avis", params={"etat": "retire"})).json()
    assert [a["motif"] for a in r["items"]] == ["Injures"]


async def test_pages_et_comptes_desactives(
    admin: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> None:
    vus = []
    for page in range(1, 6):
        r = (await admin.get("/avis", params={"page": page})).json()
        vus += [a["id"] for a in r["items"]]
    assert len(vus) == len(set(vus)) == 106
    margaux = await _id(session, "Margaux")
    await admin.post(f"/comptes/{margaux}/desactiver", json={"motif": "Test AD3"})
    r = (await admin.get("/avis")).json()
    assert {a["compte_actif"] for a in r["items"] if a["compte_id"] == margaux} == {
        False
    }
    r = await admin.get("/avis", params={"compte": str(uuid.uuid4())})
    assert r.status_code == 404
    r = await admin.post(f"/comptes/{uuid.uuid4()}/desactiver", json={"motif": "Test"})
    assert r.status_code == 404


async def test_l_api_publique_ne_leve_pas_une_sanction(session: AsyncSession) -> None:
    for table, colonne in (
        ("app_user", "is_active"),
        ("review", "status"),
        ("review", "removal_reason"),
    ):
        assert not await session.scalar(
            text("SELECT has_column_privilege('personae_app', :t, :c, 'UPDATE')"),
            {"t": table, "c": colonne},
        )
