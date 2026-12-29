"""Créateurs référencés (lot CR, étape serveur).

L'API publique tourne ici avec SON rôle de base (`personae_app`) : une écriture
qu'il ne devrait pas pouvoir faire échoue pour de vrai.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import cli, otp, roles
from app.admin import db as admin_db
from app.admin.config import get_reglages
from app.config import get_settings
from app.core import corbeille
from app.db import creer_moteur, get_session
from app.main import app
from app.services.createurs import lien_sur
from tests.test_admin import (  # noqa: F401 — fixtures
    EMAIL,
    base_admin,
    console,
    heure_figee,
    nouveau_client,
)
from tests.test_admin import MDP as MDP_ADMIN
from tests.test_admin_comptes import _remettre  # noqa: F401 — avis et comptes remis
from tests.test_admin_oeuvres import admin  # noqa: F401
from tests.test_corbeille import COMPTES, _adresses, _photo, labo  # noqa: F401
from tests.test_corbeille import MDP as MDP_MEMBRE

pytestmark = pytest.mark.integration

EMAIL_2 = "test-ad1-second@example.org"
DEMANDE = {
    "nom": "Studio Lumen",
    "texte": "Courts métrages et clips.",
    "lien": "https://studio-lumen.example.org/films",
    "domaines": ["video", "film"],
    "message": "Je tiens cette chaîne.",
    "accord_page_publique": True,
}


@pytest_asyncio.fixture(autouse=True)
async def _ranger(session: AsyncSession) -> AsyncGenerator[None, None]:
    visibilites = (
        await session.execute(text("SELECT id, visibilite FROM app_user"))
    ).all()
    await session.commit()
    yield
    await session.rollback()
    for table in ("createur_accord", "fiche_createur", "createur_demande"):
        await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
    await session.execute(
        text("DELETE FROM user_consent WHERE purpose = 'page_createur'")
    )
    for i, v in visibilites:
        await session.execute(
            text("UPDATE app_user SET visibilite = :v, is_active = true WHERE id = :i"),
            {"v": v, "i": i},
        )
    await session.commit()


@pytest_asyncio.fixture
async def public() -> AsyncGenerator[None, None]:
    """L'API publique, limitée à son rôle, sur un moteur à part."""
    moteur = creer_moteur(get_settings())

    @event.listens_for(moteur.sync_engine, "connect")
    def _role(connexion, _) -> None:
        curseur = connexion.cursor()
        curseur.execute(f"SET SESSION AUTHORIZATION {roles.ROLE_APP}")
        curseur.close()
        connexion.commit()

    async def une_session() -> AsyncGenerator[AsyncSession, None]:
        async with AsyncSession(
            moteur,
            expire_on_commit=False,
            sync_session_class=corbeille.SessionPublique,
        ) as s:
            yield s

    app.dependency_overrides[get_session] = une_session
    yield
    app.dependency_overrides.pop(get_session)
    await moteur.dispose()


@pytest_asyncio.fixture
async def margaux(public: None) -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test/api"
    ) as c:
        r = await c.post(
            "/auth/connexion",
            json={"email": "margaux@example.org", "mot_de_passe": MDP_MEMBRE},
        )
        assert r.status_code == 200, r.text
        yield c


async def _nommer(email: str, oui: bool = True) -> None:
    async with admin_db.nouvelle_session() as s:
        await cli.fondateur(s, email, oui)


@pytest_asyncio.fixture
async def deux(
    admin: AsyncClient,  # noqa: F811
) -> AsyncGenerator[tuple[AsyncClient, AsyncClient], None]:
    """Deux fondateurs, chacun dans son navigateur."""
    async with nouveau_client() as second:
        async with admin_db.nouvelle_session() as s:
            provisoire = await cli.creer(s, EMAIL_2, "Second")
            c = await cli._exiger(s, EMAIL_2)
            secret = otp.dechiffrer(c.totp_secret, c.id, get_reglages().cle_totp)
        await second.post(
            "/connexion", json={"email": EMAIL_2, "mot_de_passe": provisoire}
        )
        code = otp.code_du_pas(secret, int(otp.time.time() // 30))
        r = await second.post(
            "/activation", json={"nouveau_mot_de_passe": MDP_ADMIN, "code": code}
        )
        assert r.status_code == 200, r.text
        await _nommer(EMAIL)
        await _nommer(EMAIL_2)
        yield admin, second


async def _demander(membre: AsyncClient, **plus) -> dict:
    r = await membre.put("/moi/createur", json={**DEMANDE, **plus})
    assert r.status_code == 200, r.text
    return r.json()


async def _compte(membre: AsyncClient) -> str:
    return (await membre.get("/auth/moi")).json()["id"]


async def _poster(c: AsyncClient, compte: str, action: str, **plus):
    lue = (await c.get(f"/createurs/{compte}")).json()["empreinte"]
    return await c.post(
        f"/createurs/{compte}/{action}", json={"empreinte": lue, **plus}
    )


async def _valider(deux, compte: str) -> dict:  # noqa: F811
    for c in deux:
        r = await _poster(c, compte, "accord")
        assert r.status_code == 200, r.text
    return r.json()


async def _notee_par(session: AsyncSession, pseudo: str):
    """Une œuvre notée par ce compte et une personne de son équipe."""
    ligne = (
        await session.execute(
            text(
                "SELECT w.slug, w.id AS oeuvre, c.person_id::text AS personne, r.rating"
                " FROM review r JOIN app_user u ON u.id = r.user_id"
                " JOIN work w ON w.id = r.work_id JOIN credit c ON c.work_id = w.id"
                " JOIN collection_entry e ON e.user_id = u.id AND e.work_id = w.id"
                " AND e.status = 'consumed'"
                " WHERE u.pseudo = :p AND r.status = 'publie'"
                " AND (SELECT count(*) FROM review x WHERE x.work_id = w.id) > 1"
                " ORDER BY w.slug, c.display_order LIMIT 1"
            ),
            {"p": pseudo},
        )
    ).one()
    await session.commit()
    return ligne


# --- La demande ------------------------------------------------------------------


@pytest.mark.parametrize(
    "lien",
    [
        "http://exemple.org",
        "javascript:alert(1)",
        "https://moi@exemple.org",
        "https://exemple.org:8443/",
        "https://127.0.0.1/",
        "https://[::1]/",
        "https://localhost/",
        "https://exemple.org\\@pirate.org",
        "https://exemple .org",
        "https://exemple.org/\u202egpj.exe",
        "https://",
        "https://exemple",
        "//exemple.org",
    ],
)
def test_liens_refuses(lien: str) -> None:
    with pytest.raises(ValueError):
        lien_sur(lien)


def test_un_sosie_se_voit() -> None:
    # « а » cyrillique : l'œil lit « apple », le domaine écrit dit autre chose.
    assert lien_sur("https://\u0430pple.com/x") == "https://xn--pple-43d.com/x"
    assert (
        lien_sur(" https://Exemple.ORG/Films?a=1 ") == "https://exemple.org/Films?a=1"
    )


async def test_demande_et_saisies_refusees(
    margaux: AsyncClient, session: AsyncSession
) -> None:
    assert (await margaux.get("/moi/createur")).json() is None
    for mauvais in (
        {"accord_page_publique": False},
        {"nom": " \u200b "},
        {"domaines": []},
        {"domaines": ["cuisine"]},
        {"texte": "x" * 401},
        {"lien": "http://exemple.org"},
        {"etat": "validee"},
        {"nom": "a\x00b"},
        # Sous la limite tel quel, au-delà une fois écrit en ASCII.
        {"lien": "https://é.org/" + "x" * 286},
    ):
        r = await margaux.put("/moi/createur", json={**DEMANDE, **mauvais})
        assert r.status_code == 422, (mauvais, r.text)
    d = await _demander(margaux, nom="  Studio\n Lumen ")
    assert d["nom"] == "Studio Lumen" and d["etat"] == "demandee"
    assert d["adresse"] is None and d["code"].startswith("personae-")
    # Le code suit le lien, pas le reste.
    assert (await _demander(margaux, texte="Autre"))["code"] == d["code"]
    change = await _demander(margaux, lien="https://autre.example.org")
    assert change["code"] != d["code"]
    avant = await session.scalar(text("SELECT updated_at FROM createur_demande"))
    await session.commit()
    neuf = (await margaux.post("/moi/createur/code")).json()
    assert neuf["code"] != change["code"]
    # Changer de code ne fait pas reculer la demande dans la file.
    assert avant == await session.scalar(
        text("SELECT updated_at FROM createur_demande")
    )


async def test_sans_session(client: AsyncClient) -> None:
    for methode, chemin in (
        ("GET", "/moi/createur"),
        ("PUT", "/moi/createur"),
        ("POST", "/moi/createur/code"),
        ("DELETE", "/moi/createur"),
    ):
        r = await client.request(methode, chemin, json=DEMANDE)
        assert r.status_code == 401, chemin


async def test_octet_nul_dans_l_adresse(client: AsyncClient) -> None:
    for chemin in ("/createurs/%00", "/works/%00"):
        assert (await client.get(chemin)).status_code == 404


# --- Deux fondateurs -------------------------------------------------------------


async def test_deux_accords_mettent_en_ligne(margaux: AsyncClient, deux) -> None:
    un, autre = deux
    await _demander(margaux)
    compte = await _compte(margaux)
    r = await _poster(un, compte, "accord")
    assert r.json()["etat"] == "second_accord" and not r.json()["en_ligne"]
    assert (await margaux.get("/moi/createur")).json()["etat"] == "second_accord"
    assert (await margaux.get("/createurs/studio-lumen")).status_code == 404
    # Le même fondateur ne compte pas deux fois.
    assert (await _poster(un, compte, "accord")).status_code == 409
    r = await _poster(autre, compte, "accord")
    assert r.json()["etat"] == "validee" and r.json()["en_ligne"]
    page = await margaux.get("/createurs/studio-lumen")
    assert page.status_code == 200
    p = page.json()
    assert p["lien_domaine"] == "studio-lumen.example.org" and p["oeuvres"] == []
    # Ni le message aux fondateurs, ni le code.
    assert "Je tiens" not in page.text and "personae-" not in page.text
    assert [h["action"] for h in r.json()["historique"]] == [
        "createur_valide",
        "createur_accord",
    ]


async def test_accords_simultanes(margaux: AsyncClient, deux) -> None:
    await _demander(margaux)
    compte = await _compte(margaux)
    r = await asyncio.gather(*(_poster(c, compte, "accord") for c in deux))
    assert [x.status_code for x in r] == [200, 200], [x.text for x in r]
    assert sorted(x.json()["etat"] for x in r)[-1] == "validee"


async def test_un_admin_ordinaire_ne_decide_pas(margaux: AsyncClient, deux) -> None:
    un, autre = deux
    await _demander(margaux)
    compte = await _compte(margaux)
    await _nommer(EMAIL_2, False)
    for action in ("accord", "refuser", "revoquer"):
        r = await _poster(
            autre, compte, action, **({} if action == "accord" else {"motif": "Essai"})
        )
        assert r.status_code == 403, action
    vue = (await autre.get(f"/createurs/{compte}")).json()
    assert vue["fondateurs"] == 1 and not vue["je_suis_fondateur"]


@pytest.mark.parametrize("sortie", ["retire", "desactive", "en_base"])
async def test_fondateur_parti_avant_le_second_accord(
    margaux: AsyncClient, deux, session: AsyncSession, sortie: str
) -> None:
    un, autre = deux
    await _demander(margaux)
    compte = await _compte(margaux)
    await _poster(un, compte, "accord")
    if sortie == "retire":
        await _nommer(EMAIL, False)
    elif sortie == "en_base":
        # Sans passer par la commande, qui efface l'accord : le compte se refait
        # quand même au moment du second.
        await session.execute(
            text("UPDATE admin_account SET is_active = false WHERE email = :e"),
            {"e": EMAIL},
        )
        await session.commit()
    else:
        async with admin_db.nouvelle_session() as s:
            await cli.desactiver(s, EMAIL)
    r = await _poster(autre, compte, "accord")
    assert r.status_code == 200 and not r.json()["en_ligne"]
    assert r.json()["etat"] == "second_accord"


async def test_fondateur_parti_apres_la_page_reste(margaux: AsyncClient, deux) -> None:
    await _demander(margaux)
    compte = await _compte(margaux)
    await _valider(deux, compte)
    await _nommer(EMAIL, False)
    vue = (await deux[1].get(f"/createurs/{compte}")).json()
    assert vue["en_ligne"] and sorted(a["valable"] for a in vue["accords"]) == [
        False,
        True,
    ]


async def test_on_approuve_ce_qu_on_a_lu(margaux: AsyncClient, deux) -> None:
    un, autre = deux
    await _demander(margaux)
    compte = await _compte(margaux)
    lue = (await autre.get(f"/createurs/{compte}")).json()["empreinte"]
    await _poster(un, compte, "accord")
    await _demander(margaux, texte="Texte changé après le premier accord.")
    r = await autre.post(f"/createurs/{compte}/accord", json={"empreinte": lue})
    assert r.status_code == 409
    # Relu, son accord devient le PREMIER sur le nouveau texte.
    r = await _poster(autre, compte, "accord")
    assert r.json()["etat"] == "second_accord"
    assert [a["valable"] for a in r.json()["accords"]] == [False, True]


async def test_modifier_laisse_la_version_en_ligne(margaux: AsyncClient, deux) -> None:
    await _demander(margaux)
    compte = await _compte(margaux)
    await _valider(deux, compte)
    d = await _demander(margaux, nom="Studio Autre", texte=None)
    assert d["etat"] == "demandee" and d["adresse"] == "studio-lumen"
    page = (await margaux.get("/createurs/studio-lumen")).json()
    assert page["nom"] == "Studio Lumen" and page["texte"]
    # Refusée : l'ancienne version reste, le motif est dit.
    r = await _poster(deux[0], compte, "refuser", motif="Nom déjà porté.")
    assert r.json()["etat"] == "refusee" and r.json()["en_ligne"]
    d = (await margaux.get("/moi/createur")).json()
    assert d["motif"] == "Nom déjà porté." and d["adresse"] == "studio-lumen"
    # Revenir à l'ancien texte ne demande rien à personne.
    assert (await _demander(margaux))["etat"] == "validee"


async def test_refus_puis_recours(margaux: AsyncClient, deux) -> None:
    await _demander(margaux)
    compte = await _compte(margaux)
    await _poster(deux[0], compte, "accord")
    r = await _poster(deux[1], compte, "refuser", motif="Lien non prouvé.")
    assert r.json()["etat"] == "refusee" and r.json()["accords"] == []
    assert (await _poster(deux[0], compte, "accord")).status_code == 409
    d = await _demander(margaux, message="Le code est maintenant en ligne.")
    assert d["etat"] == "demandee" and d["motif"] is None
    assert (await _valider(deux, compte))["etat"] == "validee"


async def test_revoquer(margaux: AsyncClient, deux) -> None:
    await _demander(margaux)
    compte = await _compte(margaux)
    assert (
        await _poster(deux[0], compte, "revoquer", motif="Rien en ligne")
    ).status_code == 409
    await _valider(deux, compte)
    r = await _poster(deux[0], compte, "revoquer", motif="Usurpation signalée.")
    assert r.json()["etat"] == "revoquee" and not r.json()["en_ligne"]
    assert (await margaux.get("/createurs/studio-lumen")).status_code == 404
    d = (await margaux.get("/moi/createur")).json()
    assert d["motif"] == "Usurpation signalée." and d["adresse"] is None
    # L'adresse ne garde pas le nom usurpé.
    await _demander(margaux, nom="Marcel Dupont")
    assert (await _valider(deux, compte))["adresse"] == "marcel-dupont"


# --- Accord du membre ------------------------------------------------------------


async def test_retirer_sa_page(
    margaux: AsyncClient, deux, session: AsyncSession
) -> None:
    await _demander(margaux)
    compte = await _compte(margaux)
    await _valider(deux, compte)
    assert (await margaux.delete("/moi/createur")).status_code == 204
    assert (await margaux.get("/createurs/studio-lumen")).status_code == 404
    assert (await margaux.get("/moi/createur")).json() is None
    assert (await margaux.delete("/moi/createur")).status_code == 404
    accords = (
        await session.execute(
            text(
                "SELECT count(*), count(revoked_at) FROM user_consent"
                " WHERE purpose = 'page_createur'"
            )
        )
    ).one()
    assert tuple(accords) == (1, 1)
    vue = (await deux[0].get(f"/createurs/{compte}")).json()
    assert vue["etat"] == "retiree" and vue["demande"] is None and not vue["en_ligne"]
    # Refaite à l'identique, elle ne reprend pas les anciens accords.
    d = await _demander(margaux)
    assert d["etat"] == "demandee" and d["adresse"] is None
    # Et l'ancienne page ne revient pas avec la nouvelle demande.
    assert (await margaux.get("/createurs/studio-lumen")).status_code == 404
    ligne = (await deux[0].get("/createurs")).json()["items"][0]
    assert not ligne["en_ligne"]
    # Retirée puis révoquée : plus rien à voir dans la console.
    await margaux.delete("/moi/createur")
    r = await _poster(deux[0], compte, "revoquer", motif="Compte clos.")
    assert r.status_code == 200 and r.json() is None
    assert (await deux[0].get(f"/createurs/{compte}")).status_code == 404


async def test_page_et_profil_relies_seulement_si_public(
    margaux: AsyncClient,
    deux,
    session: AsyncSession,
) -> None:
    await _demander(margaux)
    compte = await _compte(margaux)
    await _valider(deux, compte)
    oeuvre = await _notee_par(session, "Margaux")

    async def liens() -> tuple:
        avis = (await margaux.get(f"/works/{oeuvre.slug}")).json()["avis"]
        suite = (await margaux.get(f"/works/{oeuvre.slug}/avis")).json()
        assert avis == suite
        sien = next(a for a in avis if a["auteur_id"] == compte)
        page = (await margaux.get("/createurs/studio-lumen")).json()
        profil = (await margaux.get(f"/users/{compte}/profil")).json()
        return sien["auteur_createur"], profil["createur"], page["profil"]

    for visibilite, attendu in (
        (
            "public",
            ("studio-lumen", "studio-lumen", {"id": compte, "pseudo": "Margaux"}),
        ),
        ("prive", (None, None, None)),
    ):
        await session.execute(
            text("UPDATE app_user SET visibilite = :v WHERE id = :i"),
            {"v": visibilite, "i": compte},
        )
        await session.commit()
        assert await liens() == attendu, visibilite


async def test_compte_desactive_vaut_supprime(
    labo: AsyncSession,  # noqa: F811
) -> None:
    """L'oracle, avec une page de créateur en ligne."""
    await labo.execute(
        text(
            "INSERT INTO fiche_createur (user_id, person_id, person_id_validee, adresse,"
            " nom, lien, domaines, empreinte_validee, validee_le)"
            " SELECT u.id, p.id, p.id, 'studio-lumen', 'Studio Lumen',"
            " 'https://exemple.org', '[\"film\"]', 'x', now() FROM app_user u,"
            " (SELECT person_id AS id FROM credit ORDER BY 1 LIMIT 1) p"
            " WHERE u.pseudo = 'Margaux'"
        )
    )
    await labo.execute(
        text(
            "INSERT INTO user_consent (id, user_id, purpose, policy_version)"
            " SELECT gen_random_uuid(), id, 'page_createur', 'x' FROM app_user"
            " WHERE pseudo = 'Margaux'"
        )
    )
    await labo.commit()
    adresses = await _adresses(labo)
    page = "/api/createurs/studio-lumen"
    assert page in adresses
    assert (await _photo([page], [None]))[None, page][0] == 200
    autres = [c for c in COMPTES if c != "margaux"]
    await labo.execute(
        text("UPDATE app_user SET is_active = false WHERE pseudo = 'Margaux'")
    )
    await labo.commit()
    desactive = await _photo(adresses, autres)
    await labo.execute(text("DELETE FROM app_user WHERE pseudo = 'Margaux'"))
    await labo.commit()
    supprime = await _photo(adresses, autres)
    assert desactive == supprime and supprime[None, page][0] == 404


# --- Ses propres œuvres ----------------------------------------------------------


async def test_pas_de_note_sur_ses_oeuvres(
    margaux: AsyncClient,
    deux,
    session: AsyncSession,
) -> None:
    o = await _notee_par(session, "Margaux")
    compte = await _compte(margaux)
    url = f"/works/{o.slug}"

    async def chiffres() -> tuple:
        f = (await margaux.get(url)).json()
        profil = (await margaux.get(f"/users/{compte}/profil")).json()
        badges = (await margaux.get(f"/users/{compte}/badges")).json()
        return (
            f["rating_count"],
            sum(t["nombre"] for t in f["distribution"]),
            len(f["avis"]),
            profil["nb_avis"],
            sum(x["nombre"] for x in profil["gouts"]["notes"]),
            sum(x["compte"] for x in badges["familles"] if x["groupe"] == "domaines")
            or sum(x["compte"] for x in badges["familles"][:4]),
        )

    avant = await chiffres()
    await _demander(margaux)
    r = await _poster(deux[0], compte, "personne", personne=o.personne)
    assert r.status_code == 200, r.text
    assert r.json()["avis_ecartes"] >= 1
    # Tant que rien n'est validé, rien ne change.
    assert await chiffres() == avant
    await _valider(deux, compte)
    apres = await chiffres()
    assert apres[:3] == tuple(n - 1 for n in avant[:3])
    assert all(a < b for a, b in zip(apres, avant, strict=True)), (avant, apres)
    f = (await margaux.get(url)).json()
    assert f["ma_propre_oeuvre"] is True
    r = await margaux.put(f"{url}/avis", json={"rating": 10})
    assert r.status_code == 403 and "participé" in r.json()["detail"]
    page = (await margaux.get("/createurs/studio-lumen")).json()
    assert o.slug in [w["slug"] for w in page["oeuvres"]]
    # Retirer sa page ne rend pas le droit de se noter.
    await margaux.delete("/moi/createur")
    assert (await margaux.put(f"{url}/avis", json={"rating": 10})).status_code == 403
    assert await chiffres() == apres
    # La révocation, si : le lien n'existe plus, la note revient telle quelle.
    await _poster(deux[0], compte, "revoquer", motif="Essai du retour.")
    assert await chiffres() == avant
    assert (await margaux.get(url)).json()["ma_note"] == str(o.rating)


async def test_changer_la_personne_annule_les_accords(
    margaux: AsyncClient,
    deux,
    session: AsyncSession,
) -> None:
    o = await _notee_par(session, "Margaux")
    await _demander(margaux)
    compte = await _compte(margaux)
    await _poster(deux[0], compte, "accord")
    r = await _poster(deux[0], compte, "personne", personne=o.personne)
    assert r.json()["accords"] == [] and r.json()["etat"] == "demandee"
    assert (
        await _poster(deux[0], compte, "personne", personne=str(uuid.uuid4()))
    ).status_code == 422
    await _valider(deux, compte)
    # Déliée : la version en ligne garde ses œuvres jusqu'aux nouveaux accords.
    r = await _poster(deux[0], compte, "personne", personne=None)
    assert r.json()["etat"] == "demandee" and r.json()["en_ligne"]
    assert (await margaux.get("/createurs/studio-lumen")).json()["oeuvres"]
    await _valider(deux, compte)
    assert (await margaux.get("/createurs/studio-lumen")).json()["oeuvres"] == []


async def test_une_personne_un_seul_createur(
    margaux: AsyncClient,
    deux,
    session: AsyncSession,
) -> None:
    o = await _notee_par(session, "Margaux")
    un = deux[0]
    await _demander(margaux)
    compte = await _compte(margaux)
    await _poster(un, compte, "personne", personne=o.personne)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test/api"
    ) as nadia:
        await nadia.post(
            "/auth/connexion",
            json={"email": "nadia@example.org", "mot_de_passe": MDP_MEMBRE},
        )
        await _demander(nadia)
        autre = await _compte(nadia)
        r = await _poster(un, autre, "personne", personne=o.personne)
        assert r.status_code == 409
        # L'imposteur retire sa demande : la personne est libre.
        await margaux.delete("/moi/createur")
        r = await _poster(un, autre, "personne", personne=o.personne)
        assert r.status_code == 200, r.text
        # Refusée, elle la libère aussi.
        await _poster(un, autre, "refuser", motif="Pas la bonne.")
        await _demander(margaux)
        r = await _poster(un, compte, "personne", personne=o.personne)
        assert r.status_code == 200, r.text
        await _valider(deux, compte)
        # Même nom d'artiste : une autre adresse.
        await _demander(nadia, message="Homonyme.")
        await _valider(deux, autre)
        assert (await nadia.get("/moi/createur")).json()["adresse"] == "studio-lumen-2"


async def test_fusion_et_suppression_de_la_personne(
    margaux: AsyncClient,
    deux,
    session: AsyncSession,
) -> None:
    un = deux[0]
    ids = [str(uuid.uuid4()) for _ in range(3)]
    for n, i in enumerate(ids):
        await session.execute(
            text(
                "INSERT INTO person (id, full_name, full_name_norm)"
                " VALUES (:i, :n, :n)"
            ),
            {"i": i, "n": f"test cr {n}"},
        )
    await session.commit()
    try:
        await _demander(margaux)
        compte = await _compte(margaux)
        await _poster(un, compte, "personne", personne=ids[0])
        await _valider(deux, compte)

        async def lue(i: str) -> str:
            return (await un.get(f"/personnes/{i}")).json()["empreinte"]

        r = await un.post(
            f"/personnes/{ids[0]}/supprimer", json={"empreinte": await lue(ids[0])}
        )
        assert r.status_code == 409 and "créateur" in r.json()["detail"]
        r = await un.post(
            f"/personnes/{ids[1]}/fusionner",
            json={
                "double": ids[0],
                "empreinte": await lue(ids[1]),
                "empreinte_double": await lue(ids[0]),
            },
        )
        assert r.status_code == 200, r.text
        vue = (await un.get(f"/createurs/{compte}")).json()
        # La fiche suit, et reste validée : rien de public n'a changé.
        assert vue["personne"]["id"] == ids[1] and vue["etat"] == "validee"

        nadia = await session.scalar(
            text("SELECT id FROM app_user WHERE pseudo = 'Nadia'")
        )
        await session.execute(
            text("INSERT INTO fiche_createur (user_id, person_id) VALUES (:u, :p)"),
            {"u": nadia, "p": ids[2]},
        )
        await session.execute(
            text(
                "INSERT INTO createur_demande (user_id, nom, lien, domaines, code,"
                " code_expire) VALUES (:u, 'N', 'https://n.org', '[]', 'x', now())"
            ),
            {"u": nadia},
        )
        await session.commit()
        r = await un.post(
            f"/personnes/{ids[1]}/fusionner",
            json={
                "double": ids[2],
                "empreinte": await lue(ids[1]),
                "empreinte_double": await lue(ids[2]),
            },
        )
        assert r.status_code == 409 and "deux créateurs" in r.json()["detail"]
    finally:
        await session.rollback()
        for table in ("createur_accord", "fiche_createur"):
            await session.execute(text(f"DELETE FROM {table}"))  # noqa: S608
        await session.execute(
            text("DELETE FROM person WHERE full_name LIKE 'test cr %'")
        )
        await session.commit()


async def test_une_fusion_annule_un_accord_en_attente(
    margaux: AsyncClient,
    deux,
    session: AsyncSession,
) -> None:
    """Le premier fondateur n'a pas vu les œuvres que la fusion apporte."""
    un, autre = deux
    ids = [str(uuid.uuid4()) for _ in range(3)]
    for n, i in enumerate(ids):
        await session.execute(
            text(
                "INSERT INTO person (id, full_name, full_name_norm) VALUES (:i, :n, :n)"
            ),
            {"i": i, "n": f"test cr {n}"},
        )
    await session.commit()

    async def reunir(garde: str, double: str):
        lues = [
            (await un.get(f"/personnes/{i}")).json()["empreinte"]
            for i in (garde, double)
        ]
        return await un.post(
            f"/personnes/{garde}/fusionner",
            json={
                "double": double,
                "empreinte": lues[0],
                "empreinte_double": lues[1],
            },
        )

    try:
        await _demander(margaux)
        compte = await _compte(margaux)
        await _poster(un, compte, "personne", personne=ids[0])
        await _poster(un, compte, "accord")
        assert (await reunir(ids[1], ids[0])).status_code == 200
        r = await _poster(autre, compte, "accord")
        assert r.json()["etat"] == "second_accord" and not r.json()["en_ligne"]
        # Retirée sans validation, la demande ne retient plus la personne.
        await margaux.delete("/moi/createur")
        lue = (await un.get(f"/personnes/{ids[1]}")).json()["empreinte"]
        r = await un.post(f"/personnes/{ids[1]}/supprimer", json={"empreinte": lue})
        assert r.status_code == 204, r.text
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM createur_accord"))
        await session.execute(text("DELETE FROM fiche_createur"))
        await session.execute(
            text("DELETE FROM person WHERE full_name LIKE 'test cr %'")
        )
        await session.commit()


# --- Liste et droits de base -----------------------------------------------------


async def test_liste(margaux: AsyncClient, deux) -> None:
    un = deux[0]
    assert (await un.get("/createurs")).json()["total"] == 0
    await _demander(margaux)
    r = (await un.get("/createurs")).json()
    assert (r["total"], r["a_decider"], r["fondateurs"]) == (1, 1, 2)
    assert r["items"][0]["sans_personne"] and r["items"][0]["nom"] == "Studio Lumen"
    await _valider(deux, await _compte(margaux))
    r = (await un.get("/createurs", params={"etat": "validee"})).json()
    assert r["a_decider"] == 0 and r["items"][0]["en_ligne"]
    assert (await un.get("/createurs", params={"etat": "refusee"})).json()[
        "items"
    ] == []


@pytest.mark.parametrize(
    ("role", "table", "droit", "attendu"),
    [
        ("app", "fiche_createur", "SELECT", True),
        ("app", "fiche_createur", "INSERT", False),
        ("app", "fiche_createur", "UPDATE", False),
        ("app", "fiche_createur", "DELETE", False),
        ("app", "createur_accord", "INSERT", False),
        ("app", "createur_accord", "SELECT", False),
        ("admin", "createur_demande", "SELECT", True),
        ("admin", "createur_demande", "UPDATE", False),
        ("admin", "createur_demande", "DELETE", False),
        ("admin", "user_consent", "INSERT", False),
        ("admin", "user_consent", "UPDATE", False),
    ],
)
async def test_droits(
    session: AsyncSession, role: str, table: str, droit: str, attendu: bool
) -> None:
    r = await session.scalar(
        text("SELECT has_table_privilege(:r, :t, :d)"),
        {"r": f"personae_{role}", "t": table, "d": droit},
    )
    assert r is attendu


async def test_l_accord_ne_dit_pas_qui(session: AsyncSession) -> None:
    for colonne, attendu in (("empreinte", True), ("admin_id", False)):
        r = await session.scalar(
            text(
                "SELECT has_column_privilege('personae_app', 'createur_accord', :c, 'SELECT')"
            ),
            {"c": colonne},
        )
        assert r is attendu, colonne
