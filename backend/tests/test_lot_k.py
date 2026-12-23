"""Lot K — badges, épingles et classement entre amis.

Chaque test qui modifie l'état (épingles, réglages) le remet tel quel :
l'empreinte du seed le vérifie après la suite.
"""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppUser
from app.services import badges

pytestmark = pytest.mark.integration

MDP = "demo-personae-2026"
PARIS = ZoneInfo("Europe/Paris")


async def _id(session: AsyncSession, pseudo: str) -> str:
    return str(
        (
            await session.execute(
                text("SELECT id FROM app_user WHERE pseudo = :p"), {"p": pseudo}
            )
        ).scalar_one()
    )


async def _connecter(client: AsyncClient, email: str) -> None:
    await client.post("/auth/deconnexion")
    r = await client.post("/auth/connexion", json={"email": email, "mot_de_passe": MDP})
    assert r.status_code == 200


async def _qualifiants_sql(
    session: AsyncSession, uid: str
) -> dict[str, list[datetime]]:
    """Référence indépendante du service : œuvres terminées ET notées, datées."""
    lignes = (
        await session.execute(
            text(
                """
                SELECT w.work_type_code, q.premiere_fois AS quand
                FROM review r
                JOIN work w ON w.id = r.work_id
                JOIN collection_entry c
                  ON c.user_id = r.user_id AND c.work_id = r.work_id AND c.status = 'consumed'
                JOIN qualification q ON q.user_id = r.user_id AND q.work_id = r.work_id
                WHERE r.user_id = :u AND r.status = 'publie'
                ORDER BY quand
                """
            ),
            {"u": uid},
        )
    ).all()
    out: dict[str, list[datetime]] = {}
    for domaine, quand in lignes:
        out.setdefault(domaine, []).append(quand)
    return out


# --- Obtention -----------------------------------------------------------------


async def test_badges_comptent_seulement_termine_et_note(
    client: AsyncClient, session: AsyncSession
) -> None:
    alex = await _id(session, "Alexandre")
    attendu = await _qualifiants_sql(session, alex)
    d = (await client.get(f"/users/{alex}/badges")).json()
    for f in d["familles"]:
        if f["domaine"] not in badges.DOMAINES:
            continue  # familles du lot W : test_lot_w.py
        dates = attendu.get(f["domaine"], [])
        assert f["compte"] == len(dates), f["famille"]
        for b in f["badges"]:
            if len(dates) >= b["palier"]:
                # Date d'obtention = jour (Paris) de la N-ième première qualification.
                assert (
                    b["obtenu_le"]
                    == dates[b["palier"] - 1].astimezone(PARIS).date().isoformat()
                )
            else:
                assert b["obtenu_le"] is None
    # Témoin : Alexandre a plus d'avis que de titres qualifiants. Compter les
    # avis seuls (ou la collection seule) donnerait un autre total.
    total = sum(f["compte"] for f in d["familles"] if f["domaine"] in badges.DOMAINES)
    nb_avis = (await client.get(f"/users/{alex}/profil")).json()["nb_avis"]
    assert 0 < total < nb_avis


async def test_familles_et_paliers_complets(
    client: AsyncClient, session: AsyncSession
) -> None:
    d = (await client.get(f"/users/{await _id(session, 'Alexandre')}/badges")).json()
    assert [f["domaine"] for f in d["familles"]][:4] == list(badges.DOMAINES)
    for f in d["familles"][:4]:
        assert [b["palier"] for b in f["badges"]] == list(badges.PALIERS)
        assert len({b["nom"] for b in f["badges"]}) == len(badges.PALIERS)
    assert d["epingles_max"] == 5


async def test_profil_resume_les_badges(
    client: AsyncClient, session: AsyncSession
) -> None:
    p = (await client.get(f"/users/{await _id(session, 'Alexandre')}/profil")).json()
    assert p["nb_badges_total"] == badges.NB_BADGES == 56
    d = (await client.get(f"/users/{p['id']}/badges")).json()
    assert p["nb_badges"] == sum(
        1 for f in d["familles"] for b in f["badges"] if b["obtenu_le"]
    )
    assert [b["code"] for b in p["badges_epingles"]] == ["film-10", "book-1", "serie-1"]


async def test_badges_d_un_profil_prive(
    client: AsyncClient, session: AsyncSession
) -> None:
    nadia = await _id(session, "Nadia")
    assert (await client.get(f"/users/{nadia}/badges")).status_code == 403
    p = (await client.get(f"/users/{nadia}/profil")).json()
    assert p["badges_epingles"] == [] and p["nb_badges"] == 0
    # Sa titulaire, elle, les voit.
    await _connecter(client, "nadia@example.org")
    assert (await client.get(f"/users/{nadia}/badges")).status_code == 200


# --- Épingles ------------------------------------------------------------------


async def test_epingler_regles(client_connecte: AsyncClient) -> None:
    assert (await client_connecte.put("/moi/badges/epingles/film-7")).status_code == 404
    assert (
        await client_connecte.put("/moi/badges/epingles/inconnu-1")
    ).status_code == 404
    # Non obtenu (Alexandre n'a aucun album terminé et noté).
    assert (
        await client_connecte.put("/moi/badges/epingles/album-1")
    ).status_code == 409
    try:
        r = await client_connecte.put("/moi/badges/epingles/film-1")
        assert r.status_code == 200
        assert [b["code"] for b in r.json()] == [
            "film-10",
            "book-1",
            "serie-1",
            "film-1",
        ]
        # Idempotent : pas de doublon, pas d'erreur.
        r = await client_connecte.put("/moi/badges/epingles/film-1")
        assert [b["code"] for b in r.json()] == [
            "film-10",
            "book-1",
            "serie-1",
            "film-1",
        ]
    finally:
        await client_connecte.delete("/moi/badges/epingles/film-1")
    # Retrait au milieu : les places restent sans trou, l'ordre est gardé.
    try:
        r = await client_connecte.delete("/moi/badges/epingles/book-1")
        assert [b["code"] for b in r.json()] == ["film-10", "serie-1"]
    finally:
        await client_connecte.put("/moi/badges/epingles/book-1")
        r = await client_connecte.delete("/moi/badges/epingles/serie-1")
        await client_connecte.put("/moi/badges/epingles/serie-1")
    p = await client_connecte.get("/auth/session")
    assert p.status_code == 200
    assert (
        await client_connecte.delete("/moi/badges/epingles/album-1")
    ).status_code == 404


async def test_epingle_perdue_libere_sa_place(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    alex = await _id(session, "Alexandre")
    # Deux épingles en base sur des badges non obtenus (cas d'un badge perdu
    # après suppression d'un avis) : invisibles, et elles ne bloquent rien.
    await session.execute(
        text(
            "INSERT INTO badge_epingle (user_id, code, position) VALUES (:u, 'album-1', 4), (:u, 'album-10', 5)"
        ),
        {"u": alex},
    )
    await session.commit()
    try:
        p = (await client_connecte.get(f"/users/{alex}/profil")).json()
        assert [b["code"] for b in p["badges_epingles"]] == [
            "film-10",
            "book-1",
            "serie-1",
        ]
        r = await client_connecte.put("/moi/badges/epingles/film-1")
        assert r.status_code == 200
        assert [b["code"] for b in r.json()] == [
            "film-10",
            "book-1",
            "serie-1",
            "film-1",
        ]
        fantomes = (
            await session.execute(
                text(
                    "SELECT count(*) FROM badge_epingle WHERE user_id = :u AND code LIKE 'album-%'"
                ),
                {"u": alex},
            )
        ).scalar_one()
        assert fantomes == 0
    finally:
        await session.execute(
            text(
                "DELETE FROM badge_epingle WHERE user_id = :u AND code LIKE 'album-%'"
            ),
            {"u": alex},
        )
        await session.commit()
        await client_connecte.delete("/moi/badges/epingles/film-1")


async def test_places_pleines(
    client_connecte: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Alexandre a 4 badges : on ramène la limite à 3 pour tester le refus.
    monkeypatch.setattr(badges, "EPINGLES_MAX", 3)
    r = await client_connecte.put("/moi/badges/epingles/film-1")
    assert r.status_code == 409


async def test_retrait_d_un_code_inconnu(client_connecte: AsyncClient) -> None:
    assert (
        await client_connecte.delete("/moi/badges/epingles/film-7")
    ).status_code == 404


async def test_routes_badges_et_classement_exigent_une_session(
    client: AsyncClient,
) -> None:
    assert (await client.put("/moi/badges/epingles/film-1")).status_code == 401
    assert (await client.delete("/moi/badges/epingles/film-1")).status_code == 401
    assert (await client.get("/moi/classement")).status_code == 401


# --- Classement ----------------------------------------------------------------


async def test_classement_amis_mutuels_seulement(client_connecte: AsyncClient) -> None:
    # Alexandre suit Margaux et Théo ; seule Margaux le suit en retour.
    d = (await client_connecte.get("/moi/classement?periode=total")).json()
    assert [ligne["pseudo"] for ligne in d["lignes"]] == ["Alexandre", "Margaux"]
    assert d["lignes"][0]["moi"] is True and d["amis_absents"] == 0


async def test_classement_total_et_rangs(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    d = (await client_connecte.get("/moi/classement?periode=total")).json()
    for ligne in d["lignes"]:
        attendu = await _qualifiants_sql(session, str(ligne["user_id"]))
        assert ligne["score"] == sum(len(v) for v in attendu.values())
        assert ligne["score"] == sum(ligne["par_domaine"].values())
    assert [ligne["rang"] for ligne in d["lignes"]] == [1, 2]
    assert d["depuis"] is None


async def test_classement_du_mois_repart_a_zero(session: AsyncSession) -> None:
    alex = (
        await session.execute(text("SELECT * FROM app_user WHERE pseudo = 'Alexandre'"))
    ).first()
    moi = await session.get(AppUser, alex.id)
    # Mois de mars 2026 : seuls les titres qualifiants de mars comptent.
    d = await badges.classement(
        session,
        moi,
        "mois",
        maintenant=datetime.fromisoformat("2026-03-15T12:00:00+01:00"),
    )
    attendu = await _qualifiants_sql(session, str(moi.id))
    # Interrogé le 15 : ce qui qualifie après le 15 ne compte pas encore (lot W).
    limite = datetime.fromisoformat("2026-03-15T12:00:00+01:00")
    mars = sum(
        1
        for v in attendu.values()
        for q in v
        if q.year == 2026 and q.month == 3 and q <= limite
    )
    ligne = next(x for x in d["lignes"] if x["moi"])
    assert ligne["score"] == mars and 0 < mars < sum(len(v) for v in attendu.values())
    assert d["depuis"].isoformat().startswith("2026-03-01T00:00:00")


async def test_ex_aequo_meme_rang(session: AsyncSession) -> None:
    moi = await session.get(
        AppUser,
        (
            await session.execute(
                text("SELECT id FROM app_user WHERE pseudo='Margaux'")
            )
        ).scalar_one(),
    )
    # Mois sans aucune activité : tout le monde à 0, donc tous premiers.
    d = await badges.classement(
        session,
        moi,
        "mois",
        maintenant=datetime.fromisoformat("2026-12-15T12:00:00+01:00"),
    )
    assert {ligne["rang"] for ligne in d["lignes"]} == {1}


async def test_classement_respecte_le_choix_de_chacun(
    client: AsyncClient, session: AsyncSession
) -> None:
    # Margaux a deux amis mutuels : Alexandre (public) et Nadia (privée).
    await _connecter(client, "margaux@example.org")
    d = (await client.get("/moi/classement?periode=total")).json()
    assert [ligne["pseudo"] for ligne in d["lignes"]] == ["Alexandre", "Margaux"]
    assert d["amis_absents"] == 1  # Nadia, privée, n'a rien accepté

    await _connecter(client, "nadia@example.org")
    avant = (await client.get("/auth/session")).json()["reglages"]
    try:
        assert (
            await client.put("/moi/reglages", json={**avant, "classement_amis": "oui"})
        ).status_code == 200
        await _connecter(client, "margaux@example.org")
        d = (await client.get("/moi/classement?periode=total")).json()
        assert (
            "Nadia" in [ligne["pseudo"] for ligne in d["lignes"]]
            and d["amis_absents"] == 0
        )
    finally:
        await _connecter(client, "nadia@example.org")
        await client.put("/moi/reglages", json=avant)

    await _connecter(client, "alexandre@example.org")
    avant = (await client.get("/auth/session")).json()["reglages"]
    try:
        # Un profil public peut aussi refuser.
        await client.put("/moi/reglages", json={**avant, "classement_amis": "non"})
        await _connecter(client, "margaux@example.org")
        d = (await client.get("/moi/classement?periode=total")).json()
        assert "Alexandre" not in [ligne["pseudo"] for ligne in d["lignes"]]
    finally:
        await _connecter(client, "alexandre@example.org")
        await client.put("/moi/reglages", json=avant)


async def test_on_se_voit_toujours_soi_meme(client: AsyncClient) -> None:
    # Nadia est privée et en « auto » : absente chez les autres, présente chez elle.
    await _connecter(client, "nadia@example.org")
    d = (await client.get("/moi/classement?periode=total")).json()
    assert any(ligne["moi"] and ligne["pseudo"] == "Nadia" for ligne in d["lignes"])


async def test_reglage_classement_refuse_les_valeurs_hors_liste(
    client_connecte: AsyncClient,
) -> None:
    avant = (await client_connecte.get("/auth/session")).json()["reglages"]
    r = await client_connecte.put(
        "/moi/reglages", json={**avant, "classement_amis": "peut-etre"}
    )
    assert r.status_code == 422


async def _slug_qualifiant(session: AsyncSession, pseudo: str) -> str:
    return (
        await session.execute(
            text(
                """
                SELECT w.attributes->>'slug' FROM qualification q
                JOIN app_user u ON u.id = q.user_id JOIN work w ON w.id = q.work_id
                WHERE u.pseudo = :p ORDER BY w.attributes->>'slug' LIMIT 1
                """
            ),
            {"p": pseudo},
        )
    ).scalar_one()


async def _score_du_mois(client: AsyncClient) -> int:
    d = (await client.get("/moi/classement?periode=mois")).json()
    return next(ligne["score"] for ligne in d["lignes"] if ligne["moi"])


async def test_re_dater_son_historique_ne_rapporte_rien(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    """Audit du lot K : repasser une œuvre à « à voir » puis « terminée », ou
    supprimer puis recréer son avis, ne la recompte pas dans le mois."""
    slug = await _slug_qualifiant(session, "Alexandre")
    alex = await _id(session, "Alexandre")
    premiere = (
        await session.execute(
            text(
                "SELECT q.premiere_fois FROM qualification q JOIN work w ON w.id = q.work_id"
                " WHERE q.user_id = :u AND w.attributes->>'slug' = :s"
            ),
            {"u": alex, "s": slug},
        )
    ).scalar_one()
    avant = await _score_du_mois(client_connecte)
    jetons = []
    try:
        r = await client_connecte.put(
            f"/works/{slug}/collection", json={"statut": "to_consume"}
        )
        jetons.append(r.json()["jeton_annulation"])
        await client_connecte.put(
            f"/works/{slug}/collection", json={"statut": "consumed"}
        )
        avis = (await client_connecte.delete(f"/works/{slug}/avis")).json()
        jetons.append(avis["jeton_annulation"])
        await client_connecte.put(f"/works/{slug}/avis", json={"rating": 9.0})
        assert await _score_du_mois(client_connecte) == avant
        session.expire_all()
        apres = (
            await session.execute(
                text(
                    "SELECT q.premiere_fois FROM qualification q JOIN work w ON w.id = q.work_id"
                    " WHERE q.user_id = :u AND w.attributes->>'slug' = :s"
                ),
                {"u": alex, "s": slug},
            )
        ).scalar_one()
        assert apres == premiere
    finally:
        # Remise exacte : l'avis et l'entrée d'origine (identifiants, dates).
        for jeton in reversed(jetons):
            await client_connecte.post("/annulations", json={"jeton": jeton})


async def test_une_premiere_qualification_compte_ce_mois(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    """Témoin du test précédent : une œuvre qui qualifie pour la PREMIÈRE fois
    compte bien dans le mois en cours."""
    slug = (
        await session.execute(
            text(
                """
                SELECT w.attributes->>'slug' FROM work w
                WHERE w.work_type_code = 'film' AND w.id NOT IN (
                  SELECT work_id FROM review r JOIN app_user u ON u.id = r.user_id WHERE u.pseudo = 'Alexandre'
                  UNION SELECT work_id FROM collection_entry c JOIN app_user u ON u.id = c.user_id WHERE u.pseudo = 'Alexandre')
                ORDER BY 1 LIMIT 1
                """
            )
        )
    ).scalar_one()
    alex = await _id(session, "Alexandre")
    avant = await _score_du_mois(client_connecte)
    try:
        await client_connecte.put(
            f"/works/{slug}/collection", json={"statut": "consumed"}
        )
        await client_connecte.put(f"/works/{slug}/avis", json={"rating": 7.0})
        assert await _score_du_mois(client_connecte) == avant + 1
    finally:
        await client_connecte.delete(f"/works/{slug}/avis")
        await client_connecte.delete(f"/works/{slug}/collection")
        # La table est en ajout seul pour l'application ; le test nettoie sa trace.
        await session.execute(
            text(
                "DELETE FROM qualification q USING work w WHERE q.work_id = w.id"
                " AND q.user_id = :u AND w.attributes->>'slug' = :s"
            ),
            {"u": alex, "s": slug},
        )
        await session.commit()


async def test_ami_desactive_absent(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    await session.execute(
        text("UPDATE app_user SET is_active = false WHERE pseudo = 'Margaux'")
    )
    await session.commit()
    try:
        d = (await client_connecte.get("/moi/classement?periode=total")).json()
        assert [ligne["pseudo"] for ligne in d["lignes"]] == ["Alexandre"]
    finally:
        await session.execute(
            text("UPDATE app_user SET is_active = true WHERE pseudo = 'Margaux'")
        )
        await session.commit()


async def test_prive_en_oui_classe_mais_badges_fermes(
    client: AsyncClient, session: AsyncSession
) -> None:
    nadia = await _id(session, "Nadia")
    await _connecter(client, "nadia@example.org")
    avant = (await client.get("/auth/session")).json()["reglages"]
    try:
        await client.put("/moi/reglages", json={**avant, "classement_amis": "oui"})
        await _connecter(client, "margaux@example.org")
        d = (await client.get("/moi/classement?periode=total")).json()
        assert "Nadia" in [ligne["pseudo"] for ligne in d["lignes"]]
        # Le classement montre un score ; le profil privé reste fermé.
        assert (await client.get(f"/users/{nadia}/badges")).status_code == 403
    finally:
        await _connecter(client, "nadia@example.org")
        await client.put("/moi/reglages", json=avant)
