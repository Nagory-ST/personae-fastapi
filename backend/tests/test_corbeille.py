"""Corbeille vue de Personae (lot AD2).

L'oracle : pour l'API publique, une œuvre EN CORBEILLE doit être indiscernable
d'une œuvre RÉELLEMENT SUPPRIMÉE. On compare donc toutes les réponses GET dans
les deux situations, pour un visiteur et pour chaque compte. Une lecture qui
oublierait le filtre donnerait un chiffre ou un titre différent.

Tout se passe dans une transaction annulée : le jeu n'est pas touché.
"""

from __future__ import annotations

import re
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import corbeille
from app.db import get_engine, get_session
from app.main import app

pytestmark = pytest.mark.integration

COMPTES = (None, "alexandre", "margaux", "nadia", "theo")
MDP = "demo-personae-2026"
# `search` : testée avec de vraies recherches dans `_adresses`.
SANS_OBJET = {
    "/api/health",
    "/api/config",
    "/api/docs",
    "/api/openapi.json",
    "/api/search",
}


@pytest_asyncio.fixture
async def labo() -> AsyncGenerator[AsyncSession, None]:
    """Une session publique dans une transaction qui ne sera jamais validée."""
    async with get_engine().connect() as connexion:
        transaction = await connexion.begin()

        def session() -> AsyncSession:
            return AsyncSession(
                bind=connexion,
                expire_on_commit=False,
                sync_session_class=corbeille.SessionPublique,
                join_transaction_mode="create_savepoint",
            )

        async def une_session() -> AsyncGenerator[AsyncSession, None]:
            async with session() as s:
                yield s

        app.dependency_overrides[get_session] = une_session
        try:
            async with session() as s:
                yield s
        finally:
            app.dependency_overrides.clear()
            await transaction.rollback()


async def _adresses(s: AsyncSession) -> list[str]:
    """Toutes les routes GET, avec toutes les valeurs du jeu. Une route au
    paramètre inconnu fait échouer le test : à ajouter ici."""
    valeurs = {
        "slug": "SELECT slug FROM work ORDER BY 1",
        "person_id": "SELECT id::text FROM person ORDER BY 1",
        "user_id": "SELECT id::text FROM app_user ORDER BY 1",
        "adresse": "SELECT adresse FROM fiche_createur WHERE adresse IS NOT NULL",
    }
    listes = {k: list((await s.execute(text(v))).scalars()) for k, v in valeurs.items()}
    adresses = [
        "/api/works?limite=100",
        "/api/works?limite=100&tri=note",
        "/api/works?limite=100&type=film",
        "/api/works?limite=100&genre=science-fiction&decennie=2020",
        "/api/genres?type=film",
        "/api/facettes?type=film&genre=science-fiction",
        "/api/persons?limite=100",
        "/api/persons?limite=100&role=acteur",
        "/api/search?q=dune&limite=50",
        "/api/search?q=villeneuve&limite=50",
        "/api/search?q=planete&limite=50",
    ]
    for route in app.routes:
        if "GET" not in route.methods or route.path in SANS_OBJET:
            continue
        noms = re.findall(r"{(\w+)}", route.path)
        if not noms:
            adresses.append(route.path)
            continue
        assert len(noms) == 1 and noms[0] in listes, route.path
        adresses += [route.path.replace(f"{{{noms[0]}}}", v) for v in listes[noms[0]]]
    return adresses


async def _photo(adresses: list[str], comptes=COMPTES) -> dict:
    vues = {}
    for compte in comptes:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as c:
            if compte:
                r = await c.post(
                    "/api/auth/connexion",
                    json={"email": f"{compte}@example.org", "mot_de_passe": MDP},
                )
                assert r.status_code == 200
            for a in adresses:
                r = await c.get(a)
                assert r.status_code < 500 and r.status_code != 422, (a, r.text)
                vues[compte, a] = (r.status_code, r.text)
    return vues


async def _retirer(s: AsyncSession, ordre: str, slug: str) -> None:
    w = (
        await s.execute(text("SELECT id FROM work WHERE slug = :s"), {"s": slug})
    ).scalar_one()
    # Comme la console : les épingles tombent (test_admin_oeuvres.py le prouve).
    await s.execute(text("DELETE FROM vitrine WHERE work_id = :w"), {"w": w})
    await s.execute(text(ordre), {"w": w})
    await s.commit()


# Un pivot adapté et musical, un tome de saga, une œuvre épinglée et très notée.
@pytest.mark.parametrize("slug", ["dune-2021", "blade-runner"])
async def test_en_corbeille_vaut_supprimee(labo: AsyncSession, slug: str) -> None:
    adresses = await _adresses(labo)
    avant = await _photo([f"/api/works/{slug}", "/api/works?limite=100"])
    assert avant[None, f"/api/works/{slug}"][0] == 200

    await _retirer(labo, "UPDATE work SET deleted_at = now() WHERE id = :w", slug)
    en_corbeille = await _photo(adresses)
    await labo.execute(text("DELETE FROM work WHERE slug = :s"), {"s": slug})
    await labo.commit()
    supprimee = await _photo(adresses)

    ecarts = [k for k in supprimee if supprimee[k] != en_corbeille[k]]
    assert not ecarts, ecarts[:10]
    assert en_corbeille[None, f"/api/works/{slug}"][0] == 404
    assert len(adresses) > 150


async def test_le_filtre_est_necessaire(
    labo: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Contrôle négatif : sans lui, l'œuvre réapparaît."""
    await _retirer(
        labo, "UPDATE work SET deleted_at = now() WHERE id = :w", "dune-2021"
    )
    assert (await _photo(["/api/works/dune-2021"]))[None, "/api/works/dune-2021"][
        0
    ] == 404
    monkeypatch.setattr(corbeille, "_criteres", [])
    assert (await _photo(["/api/works/dune-2021"]))[None, "/api/works/dune-2021"][
        0
    ] == 200


async def test_ecrire_sur_une_oeuvre_en_corbeille(labo: AsyncSession) -> None:
    """Ni avis, ni collection, ni épingle, ni « Annuler » : 404 ou 400, jamais 500."""
    slug = "blade-runner"
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test/api"
    ) as c:
        await c.post(
            "/auth/connexion",
            json={"email": "alexandre@example.org", "mot_de_passe": MDP},
        )
        retrait = await c.delete(f"/works/{slug}/avis")
        assert retrait.status_code == 200, retrait.text
        jeton = next(
            v for k, v in retrait.json().items() if "annul" in k or "jeton" in k
        )
        await _retirer(labo, "UPDATE work SET deleted_at = now() WHERE id = :w", slug)
        assert (
            await c.put(f"/works/{slug}/avis", json={"rating": 8})
        ).status_code == 404
        assert (
            await c.put(f"/works/{slug}/collection", json={"status": "consumed"})
        ).status_code in (404, 422)
        assert (await c.put(f"/moi/vitrine/{slug}")).status_code == 404
        r = await c.post("/annulations", json={"jeton": jeton})
        assert r.status_code == 400, r.text
        # Restaurée, « Annuler » refonctionne.
        await labo.execute(
            text("UPDATE work SET deleted_at = NULL WHERE slug = :s"), {"s": slug}
        )
        await labo.commit()
        r = await c.post("/annulations", json={"jeton": jeton})
        assert r.status_code == 200, r.text


async def test_epingle_fantome(labo: AsyncSession) -> None:
    """Épinglée à l'instant de sa mise à la corbeille : la ligne reste, mais ni
    affichée, ni comptée, et la place se réutilise."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test/api"
    ) as c:
        await c.post(
            "/auth/connexion",
            json={"email": "alexandre@example.org", "mot_de_passe": MDP},
        )
        avant = (
            await labo.execute(
                text(
                    "SELECT w.id, w.slug FROM vitrine v JOIN work w ON w.id = v.work_id"
                    " JOIN app_user u ON u.id = v.user_id WHERE u.pseudo = 'Alexandre'"
                    " ORDER BY v.position"
                )
            )
        ).all()
        await labo.execute(
            text("UPDATE work SET deleted_at = now() WHERE id = :w"), {"w": avant[0].id}
        )
        await labo.commit()
        libres = [
            s
            for s in ("chernobyl", "inception", "1984", "whiplash", "la-la-land")
            if s not in {a.slug for a in avant}
        ]
        attendu = [a.slug for a in avant[1:]]
        for slug in libres[: 4 - len(attendu)]:
            r = await c.put(f"/moi/vitrine/{slug}")
            assert r.status_code == 200, r.text
        assert len(r.json()) == 4
        assert avant[0].slug not in {x["slug"] for x in r.json()}
