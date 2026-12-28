"""Catalogue de la console (lot AD2), sous le rôle ``personae_admin``.

Chaque test ne touche que des œuvres créées pour lui (« Test AD2 … »), sauf ceux
qui remettent l'œuvre du jeu dans son état : l'empreinte finale le vérifie.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

import app.admin.db as admin_db
from app.admin import oeuvres, otp
from tests.test_admin import (  # noqa: F401 — fixtures
    _activer,
    _secret,
    base_admin,
    console,
    heure_figee,
    nouveau_client,
)

pytestmark = pytest.mark.integration


@pytest_asyncio.fixture
async def admin(
    console: AsyncClient,  # noqa: F811
    session: AsyncSession,
) -> AsyncGenerator[AsyncClient, None]:
    await _activer(console)
    versions = (await session.execute(text("SELECT id, version FROM work"))).all()
    await session.commit()
    try:
        yield console
    finally:
        await session.rollback()
        # Un lien avec une œuvre du jeu fait avancer la version de celle-ci.
        for i, v in versions:
            await session.execute(
                text("UPDATE work SET version = :v WHERE id = :i AND version <> :v"),
                {"i": i, "v": v},
            )
        await session.execute(text("DELETE FROM work WHERE title LIKE 'Test AD2%'"))
        await session.execute(
            text("DELETE FROM person WHERE full_name LIKE 'Test AD2%'")
        )
        await session.execute(text("DELETE FROM work_field_override"))
        await session.execute(
            text(
                "DELETE FROM admin_action_log WHERE actor_id IS NULL AND target_label LIKE 'Test AD2%'"
            )
        )
        await session.commit()


def corps(titre: str = "Test AD2 film", **plus) -> dict:
    return {
        "type": "film",
        "titre": titre,
        "date_sortie": "2020-05-04",
        "genres": ["drame"],
        **plus,
    }


async def _id(session: AsyncSession, slug: str) -> str:
    return str(
        await session.scalar(text("SELECT id FROM work WHERE slug = :s"), {"s": slug})
    )


def _pour_ecrire(fiche: dict) -> dict:
    """La fiche telle que le formulaire la renvoie sans rien changer."""
    return {
        "type": fiche["type"],
        "titre": fiche["titre"],
        "titre_original": fiche["titre_original"],
        "date_sortie": fiche["date_sortie"],
        "precision": fiche["precision"],
        "langue": fiche["langue"],
        "synopsis": fiche["synopsis"],
        "duree": fiche["duree"],
        "attributs": fiche["attributs"],
        "genres": fiche["genres"],
        "credits": [
            {k: c[k] for k in ("personne_id", "role", "personnage")}
            for c in fiche["credits"]
        ],
        "relations": [
            {"oeuvre_id": r["oeuvre_id"], "type": r["type"]} for r in fiche["relations"]
        ],
        "selections": fiche["selections"],
        "version": fiche["version"],
    }


# --- Ajouter ---------------------------------------------------------------------


async def test_ajouter_puis_voir_dans_personae(
    admin: AsyncClient, client: AsyncClient, session: AsyncSession
) -> None:
    dune = await _id(session, "dune-livre")
    villeneuve = (
        await admin.get("/personnes/suggestions", params={"q": "villeneuve"})
    ).json()[0]
    r = await admin.post(
        "/oeuvres",
        json=corps(
            "  Test AD2   : l’Été  ",
            synopsis="Un essai.",
            duree=90,
            langue="fr",
            genres=["drame", "aventure"],
            credits=[
                {"personne_id": villeneuve["id"], "role": "realisateur"},
                {"nom": "Test AD2 Actrice", "role": "acteur", "personnage": "Ada"},
            ],
            relations=[{"oeuvre_id": dune, "type": "adapte_de"}],
            selections=["dystopies"],
        ),
    )
    assert r.status_code == 201, r.text
    slug = r.json()["slug"]
    assert slug == "test-ad2-l-ete"
    vue = (await client.get(f"/works/{slug}")).json()
    assert vue["title"] == "Test AD2 : l’Été"
    assert [c["full_name"] for c in vue["credits"]] == [
        "Denis Villeneuve",
        "Test AD2 Actrice",
    ]
    assert vue["relations"][0]["label"] == "Adapté de"
    assert vue["sources"][0]["label"] == "Saisie Personae"
    depuis = (await client.get("/works/dune-livre")).json()["relations"]
    assert any(x["work"]["slug"] == slug and x["label"] == "Adapté en" for x in depuis)
    accueil = (await client.get("/accueil")).json()["selections"]
    dystopies = next(s for s in accueil if s["slug"] == "dystopies")
    assert dystopies["oeuvres"][-1]["slug"] == slug
    assert (await client.get("/search", params={"q": "test ad2 ete"})).json()["oeuvres"]
    journal = [
        (a["action"], a["cible"]) for a in (await admin.get("/journal")).json()["items"]
    ]
    assert ("oeuvre_ajoutee", vue["title"]) in journal


async def test_recharger_le_jeu_refuse_d_effacer_notre_travail(
    admin: AsyncClient, session: AsyncSession
) -> None:
    from app.seed.seed import refuser_si_travail

    await refuser_si_travail(session)  # jeu intact : rien à perdre
    f = (await admin.post("/oeuvres", json=corps())).json()
    with pytest.raises(SystemExit):
        await refuser_si_travail(session)
    # Même à la corbeille, elle compte encore.
    await admin.post("/oeuvres/corbeille", json={"ids": [f["id"]]})
    await session.rollback()
    with pytest.raises(SystemExit):
        await refuser_si_travail(session)


async def test_doublon_signale_puis_accepte(admin: AsyncClient) -> None:
    premiere = (await admin.post("/oeuvres", json=corps())).json()
    r = await admin.post("/oeuvres", json=corps("test ad2 FILM"))
    assert r.status_code == 409 and "catalogue" in r.json()["detail"]
    r = await admin.post("/oeuvres", json=corps(doublon_accepte=True))
    assert r.json()["slug"] == "test-ad2-film-2020"
    # Autre année ou autre type : pas un doublon.
    assert (
        await admin.post("/oeuvres", json=corps(date_sortie="1999-01-01"))
    ).status_code == 201
    await admin.post("/oeuvres/corbeille", json={"ids": [premiere["id"]]})
    r = await admin.post("/oeuvres", json=corps())
    assert r.status_code == 409


async def test_deux_ajouts_simultanes(admin: AsyncClient) -> None:
    r = await asyncio.gather(
        *(admin.post("/oeuvres", json=corps(doublon_accepte=True)) for _ in range(4))
    )
    codes = [x.status_code for x in r]
    assert set(codes) <= {201, 409} and 201 in codes
    slugs = [x.json()["slug"] for x in r if x.status_code == 201]
    assert len(set(slugs)) == len(slugs)


@pytest.mark.parametrize(
    "faux",
    [
        {"titre": "   "},
        {"genres": []},
        {"genres": ["licorne"]},
        {"type": "podcast"},
        {"duree": 0},
        {"langue": "français"},
        {"attributs": {"pages": 3}},
        {"type": "book", "attributs": {"pages": "trois"}},
        {"date_sortie": "2020-13-01"},
        {"selections": ["inconnue"]},
        {"credits": [{"role": "acteur"}]},
        {"credits": [{"nom": "Test AD2 X", "role": "sorcier"}]},
        {"credits": [{"personne_id": str(uuid.uuid4()), "role": "acteur"}]},
        {"credits": [{"nom": "Test AD2 X", "role": "acteur"}] * 2},
        {"relations": [{"oeuvre_id": str(uuid.uuid4()), "type": "suite_de"}]},
        {"is_manual": False},
    ],
)
async def test_saisies_refusees(
    admin: AsyncClient, session: AsyncSession, faux: dict
) -> None:
    r = await admin.post("/oeuvres", json=corps(**faux))
    assert r.status_code == 422, r.text
    # Rien n'a été écrit à moitié.
    n = await session.scalar(
        text("SELECT count(*) FROM work WHERE title LIKE 'Test AD2%'")
    )
    assert n == 0


# --- Modifier ----------------------------------------------------------------------


async def test_chaque_fiche_se_renvoie_sans_rien_changer(
    admin: AsyncClient, session: AsyncSession
) -> None:
    """Ouvrir puis enregistrer ne modifie RIEN, pour les 47 œuvres : aucune
    donnée perdue ni réordonnée par le formulaire."""
    ids = list(await session.scalars(text("SELECT id::text FROM work")))
    for i in ids:
        avant = (await admin.get(f"/oeuvres/{i}")).json()
        r = await admin.put(f"/oeuvres/{i}", json=_pour_ecrire(avant))
        assert r.status_code == 200, (avant["titre"], r.text)
        assert r.json() == avant, avant["titre"]
    assert len(ids) == 47


async def test_modifier_journalise_et_change_de_version(
    admin: AsyncClient, client: AsyncClient
) -> None:
    f = (await admin.post("/oeuvres", json=corps())).json()
    c = _pour_ecrire(f) | {
        "titre": "Test AD2 autre titre",
        "genres": ["horreur"],
        "credits": [{"nom": "Test AD2 Personne", "role": "acteur"}],
    }
    r = await admin.put(f"/oeuvres/{f['id']}", json=c)
    assert r.status_code == 200, r.text
    assert r.json()["version"] == f["version"] + 1
    assert r.json()["historique"][0]["detail"] == "titre, genres, équipe"
    # L'adresse publique ne bouge pas.
    assert r.json()["slug"] == f["slug"]
    assert (await client.get(f"/works/{f['slug']}")).json()["title"] == c["titre"]
    # Type figé, version périmée refusée.
    c["version"] += 1
    assert (
        await admin.put(f"/oeuvres/{f['id']}", json=c | {"type": "serie"})
    ).status_code == 422
    c["version"] -= 1
    assert (await admin.put(f"/oeuvres/{f['id']}", json=c)).status_code == 409


async def test_modifications_simultanees_une_seule_gagne(admin: AsyncClient) -> None:
    f = (await admin.post("/oeuvres", json=corps())).json()
    r = await asyncio.gather(
        *(
            admin.put(f"/oeuvres/{f['id']}", json=_pour_ecrire(f) | {"genres": [g]})
            for g in ("horreur", "jazz", "pop")
        )
    )
    assert sorted(x.status_code for x in r) == [200, 409, 409]


async def test_lien_lu_et_retire_depuis_l_autre_cote(admin: AsyncClient) -> None:
    a = (await admin.post("/oeuvres", json=corps("Test AD2 tome 1"))).json()
    b = (
        await admin.post(
            "/oeuvres",
            json=corps(
                "Test AD2 tome 2",
                relations=[{"oeuvre_id": a["id"], "type": "suite_de"}],
            ),
        )
    ).json()
    a = (await admin.get(f"/oeuvres/{a['id']}")).json()
    assert [(r["type"], r["titre"]) for r in a["relations"]] == [
        ("suivi_par", "Test AD2 tome 2")
    ]
    await admin.put(f"/oeuvres/{a['id']}", json=_pour_ecrire(a) | {"relations": []})
    assert (await admin.get(f"/oeuvres/{b['id']}")).json()["relations"] == []
    # Saisi à l'envers, il est rangé dans le même sens que les autres.
    a = (await admin.get(f"/oeuvres/{a['id']}")).json()
    r = await admin.put(
        f"/oeuvres/{a['id']}",
        json=_pour_ecrire(a)
        | {"relations": [{"oeuvre_id": b["id"], "type": "suivi_par"}]},
    )
    assert r.status_code == 200
    assert (await admin.get(f"/oeuvres/{b['id']}")).json()["relations"][0][
        "type"
    ] == "suite_de"


async def test_lien_ajoute_en_face_n_est_pas_efface(admin: AsyncClient) -> None:
    """A est ouverte ; l'autre admin crée B « suite de A ». Enregistrer A avec
    l'ancienne version doit être refusé, pas effacer le lien."""
    a = (await admin.post("/oeuvres", json=corps("Test AD2 A"))).json()
    lien = [{"oeuvre_id": a["id"], "type": "suite_de"}]
    await admin.post("/oeuvres", json=corps("Test AD2 B", relations=lien))
    r = await admin.put(f"/oeuvres/{a['id']}", json=_pour_ecrire(a) | {"duree": 3})
    assert r.status_code == 409
    a = (await admin.get(f"/oeuvres/{a['id']}")).json()
    assert [x["titre"] for x in a["relations"]] == ["Test AD2 B"]
    assert a["historique"][0]["detail"] == "lien avec Test AD2 B"


async def test_meme_lien_pose_des_deux_cotes(admin: AsyncClient) -> None:
    for tour in range(4):
        a, b = [
            (await admin.post("/oeuvres", json=corps(f"Test AD2 {x}{tour}"))).json()
            for x in "AB"
        ]
        r = await asyncio.gather(
            admin.put(
                f"/oeuvres/{a['id']}",
                json=_pour_ecrire(a)
                | {"relations": [{"oeuvre_id": b["id"], "type": "suivi_par"}]},
            ),
            admin.put(
                f"/oeuvres/{b['id']}",
                json=_pour_ecrire(b)
                | {"relations": [{"oeuvre_id": a["id"], "type": "suite_de"}]},
            ),
        )
        assert sorted(x.status_code for x in r) == [200, 409]


@pytest.mark.parametrize("poison", ["a\x00b", "a\ud800b", "½" * 400])
async def test_textes_impossibles(admin: AsyncClient, poison: str) -> None:
    """422, jamais 500, sur chaque champ de texte."""
    essais = [
        {"titre": poison},
        {"titre_original": poison},
        {"synopsis": poison},
        {"genres": [poison]},
        {"credits": [{"nom": poison, "role": "acteur"}]},
        {"credits": [{"nom": "Test AD2 X", "role": "acteur", "personnage": poison}]},
        {"type": "book", "attributs": {"publisher": poison}},
        {"selections": [poison]},
    ]
    long = poison.startswith("½")
    for e in essais:
        # `json.dumps` échappe le demi-caractère, comme le ferait un client hostile.
        r = await admin.post(
            "/oeuvres",
            content=json.dumps(corps(doublon_accepte=True) | e),
            headers={"Content-Type": "application/json"},
        )
        permis = {422, 201} if long else {422}
        assert r.status_code in permis, (list(e), r.status_code)
    if poison == "a\x00b":
        for url in (
            "/oeuvres?q=a%00b",
            "/personnes?q=a%00b",
            "/personnes/suggestions?q=a%00b",
        ):
            assert (await admin.get(url)).status_code == 422


async def test_correction_d_une_oeuvre_importee_protegee(
    admin: AsyncClient, session: AsyncSession
) -> None:
    i = await _id(session, "chernobyl")
    f = (await admin.get(f"/oeuvres/{i}")).json()
    try:
        for s in ("Essai un.", "Essai deux."):
            v = (await admin.get(f"/oeuvres/{i}")).json()
            r = await admin.put(f"/oeuvres/{i}", json=_pour_ecrire(v) | {"synopsis": s})
            assert r.status_code == 200, r.text
        lignes = (
            await session.execute(
                text("SELECT field_path, value->>'v' FROM work_field_override")
            )
        ).all()
        assert lignes == [("synopsis", "Essai deux.")]
    finally:
        await session.execute(
            text("UPDATE work SET synopsis = :s, version = :v WHERE id = :i"),
            {"s": f["synopsis"], "v": f["version"], "i": i},
        )
        await session.commit()


# --- Lister -------------------------------------------------------------------------


async def test_filtres_de_la_liste(admin: AsyncClient) -> None:
    async def liste(**p) -> dict:
        r = await admin.get("/oeuvres", params=p)
        assert r.status_code == 200, r.text
        return r.json()

    tout = await liste()
    assert tout["total"] == 47 and len(tout["items"]) == oeuvres.PAR_PAGE
    assert sum(tout["par_type"].values()) == 47
    suite = await liste(page=2)
    assert len(suite["items"]) == 22
    assert not {x["id"] for x in tout["items"]} & {x["id"] for x in suite["items"]}
    assert {x["type"] for x in (await liste(type="book"))["items"]} == {"book"}
    titres = [x["titre"] for x in (await liste(q="villeneuve 2021"))["items"]]
    assert titres == ["Dune"]
    assert (await liste(q="100%"))["total"] == 0  # le % n'est pas un joker
    assert (await liste(a_completer=True))["total"] == 0
    await admin.post("/oeuvres", json=corps())
    seule = (await liste(a_completer=True))["items"]
    assert [x["manque"] for x in seule] == [["synopsis", "équipe"]]


# --- Corbeille ------------------------------------------------------------------------


async def test_corbeille_restaurer(
    admin: AsyncClient, client: AsyncClient, session: AsyncSession
) -> None:
    f = (
        await admin.post(
            "/oeuvres",
            json=corps(credits=[{"nom": "Test AD2 Seule", "role": "acteur"}]),
        )
    ).json()
    ids = {"ids": [f["id"]]}
    impact = (await admin.post("/oeuvres/impact", json=ids)).json()
    assert impact["oeuvres"] == 1 and impact["personnes"] == ["Test AD2 Seule"]
    assert (await admin.post("/oeuvres/corbeille", json=ids)).status_code == 204
    assert (await client.get(f"/works/{f['slug']}")).status_code == 404
    personne = f["credits"][0]["personne_id"]
    assert (await client.get(f"/persons/{personne}")).status_code == 404
    page = (await admin.get("/oeuvres", params={"corbeille": True})).json()
    assert [x["id"] for x in page["items"]] == [f["id"]]
    # Pas modifiable, pas deux fois, et l'ancienne version ne passe plus.
    assert (
        await admin.put(f"/oeuvres/{f['id']}", json=_pour_ecrire(f))
    ).status_code == 409
    assert (await admin.post("/oeuvres/corbeille", json=ids)).status_code == 409
    assert (await admin.post("/oeuvres/restaurer", json=ids)).status_code == 204
    assert (await client.get(f"/works/{f['slug']}")).status_code == 200
    assert (await client.get(f"/persons/{personne}")).status_code == 200
    assert (await admin.post("/oeuvres/restaurer", json=ids)).status_code == 409


async def test_impact_et_epingles_du_jeu(
    admin: AsyncClient, session: AsyncSession
) -> None:
    """Sur une œuvre du jeu, épinglée : l'annonce est exacte, et les places
    restantes se referment (sinon l'épinglage suivant finirait en erreur)."""
    lignes = (
        await session.execute(
            text(
                "SELECT user_id, work_id, position, created_at FROM vitrine WHERE user_id ="
                " (SELECT user_id FROM vitrine WHERE position = 1 ORDER BY user_id LIMIT 1)"
                " ORDER BY position"
            )
        )
    ).all()
    compte, oeuvre = lignes[0].user_id, lignes[0].work_id
    toutes = (await session.execute(text("SELECT * FROM vitrine"))).mappings().all()
    version = await session.scalar(
        text("SELECT version FROM work WHERE id = :w"), {"w": oeuvre}
    )
    await session.commit()
    ids = {"ids": [str(oeuvre)]}
    try:
        impact = (await admin.post("/oeuvres/impact", json=ids)).json()
        for cle, table in (
            ("avis", "review"),
            ("collections", "collection_entry"),
            ("epingles", "vitrine"),
        ):
            n = await session.scalar(
                text(f"SELECT count(*) FROM {table} WHERE work_id = :w"),  # noqa: S608
                {"w": oeuvre},
            )
            assert impact[cle] == n, cle
        await session.commit()
        assert (await admin.post("/oeuvres/corbeille", json=ids)).status_code == 204
        places = list(
            await session.scalars(
                text("SELECT position FROM vitrine WHERE user_id = :u ORDER BY 1"),
                {"u": compte},
            )
        )
        assert places == list(range(1, len(lignes)))
        await session.commit()
        assert (await admin.post("/oeuvres/restaurer", json=ids)).status_code == 204
    finally:
        await session.rollback()
        await session.execute(text("DELETE FROM vitrine"))
        for v in toutes:
            await session.execute(
                text(
                    "INSERT INTO vitrine (user_id, work_id, position, created_at)"
                    " VALUES (:user_id, :work_id, :position, :created_at)"
                ),
                dict(v),
            )
        await session.execute(
            text("UPDATE work SET deleted_at = NULL, version = :v WHERE id = :w"),
            {"v": version, "w": oeuvre},
        )
        await session.commit()


async def test_effacer_demande_un_code_neuf(
    admin: AsyncClient, session: AsyncSession
) -> None:
    f = (
        await admin.post(
            "/oeuvres",
            json=corps(credits=[{"nom": "Test AD2 Seule", "role": "acteur"}]),
        )
    ).json()
    url, pas = f"/oeuvres/{f['id']}/effacer", int(otp.time.time() // 30)
    secret = await _secret()
    assert (await admin.post(url, json={"code": "000000"})).status_code == 422
    # Bon code, mais l'œuvre n'est pas à la corbeille.
    r = await admin.post(url, json={"code": otp.code_du_pas(secret, pas)})
    assert r.status_code == 409
    await admin.post("/oeuvres/corbeille", json={"ids": [f["id"]]})
    r = await admin.post(url, json={"code": otp.code_du_pas(secret, pas + 1)})
    assert r.status_code == 204, r.text
    assert (await admin.get(f"/oeuvres/{f['id']}")).status_code == 404
    n = await session.scalar(
        text("SELECT count(*) FROM person WHERE full_name = 'Test AD2 Seule'")
    )
    assert n == 0
    j = (await admin.get("/journal")).json()["items"][0]
    assert (j["action"], j["cible"]) == ("oeuvre_effacee", "Test AD2 film")


async def test_purge_apres_trente_jours(
    admin: AsyncClient, session: AsyncSession
) -> None:
    vieux = (await admin.post("/oeuvres", json=corps("Test AD2 vieux"))).json()
    recent = (await admin.post("/oeuvres", json=corps("Test AD2 récent"))).json()
    await admin.post("/oeuvres/corbeille", json={"ids": [vieux["id"], recent["id"]]})
    for f, jours in ((vieux, 31), (recent, 29)):
        await session.execute(
            text(
                "UPDATE work SET deleted_at = now() - make_interval(days => :j) WHERE id = :i"
            ),
            {"j": jours, "i": f["id"]},
        )
    await session.commit()
    async with admin_db.nouvelle_session() as s:
        assert await oeuvres.purger(s) == 1
        assert await oeuvres.purger(s) == 0
    assert (await admin.get(f"/oeuvres/{vieux['id']}")).status_code == 404
    assert (await admin.get(f"/oeuvres/{recent['id']}")).status_code == 200
    j = (await admin.get("/journal")).json()["items"][0]
    assert (j["acteur"], j["cible"]) == ("Automatique", "Test AD2 vieux")


async def test_ambiance_choisie_puis_automatique(admin: AsyncClient) -> None:
    r = await admin.post("/oeuvres", json=corps("Test AD2 ambiance"))
    fiche = r.json()
    assert fiche["ambiance"] is None
    auto = fiche["couverture"]["ambiance"]

    async def enregistrer(version: int, choix: str | None):
        return await admin.put(
            f"/oeuvres/{fiche['id']}",
            json=corps("Test AD2 ambiance", ambiance=choix, version=version),
        )

    assert (await enregistrer(fiche["version"], "nimporte")).status_code == 422
    choisie = (await enregistrer(fiche["version"], "moulin")).json()
    assert choisie["ambiance"] == "moulin"
    # La lumière ne dépend que de l'œuvre : seule la scène change.
    assert choisie["couverture"]["ambiance"] == f"moulin-{auto[-1]}"
    assert "ambiance de la couverture" in str(choisie["historique"][0])
    ligne = (await admin.get("/oeuvres?q=test ad2 ambiance")).json()["items"][0]
    assert ligne["couverture"] == choisie["couverture"]
    rendue = (await enregistrer(choisie["version"], None)).json()
    assert rendue["couverture"]["ambiance"] == auto
    codes = [a["code"] for a in (await admin.get("/references")).json()["ambiances"]]
    assert "moulin" in codes and len(codes) == 57
