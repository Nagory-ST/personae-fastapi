"""Lot W — badges étendus : catalogue, nouvelles familles, paliers 500/1000,
quota du jour et limite d'avis créés par heure.

Les références sont recalculées en SQL, indépendamment du service. Chaque test
qui écrit remet l'état tel quel : l'empreinte du seed le vérifie après la suite.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import badges

# Les requêtes de référence assemblent une constante du module (QUALIFIANTES),
# jamais une donnée reçue : S608 ne s'applique pas.
# ruff: noqa: S608

pytestmark = pytest.mark.integration

PARIS = ZoneInfo("Europe/Paris")
MDP = "demo-personae-2026"


async def _id(session: AsyncSession, pseudo: str) -> str:
    return str(
        (
            await session.execute(
                text("SELECT id FROM app_user WHERE pseudo = :p"), {"p": pseudo}
            )
        ).scalar_one()
    )


async def _familles(client: AsyncClient, uid: str) -> dict[str, dict]:
    d = (await client.get(f"/users/{uid}/badges")).json()
    return {f["domaine"]: f for f in d["familles"]}


QUALIFIANTES = """
    SELECT r.work_id, q.premiere_fois AS quand
    FROM review r
    JOIN collection_entry c
      ON c.user_id = r.user_id AND c.work_id = r.work_id AND c.status = 'consumed'
    JOIN qualification q ON q.user_id = r.user_id AND q.work_id = r.work_id
    JOIN work w ON w.id = r.work_id
    WHERE r.user_id = :u AND r.status = 'publie'
"""


# --- Catalogue -------------------------------------------------------------------


def test_catalogue_complet_et_coherent() -> None:
    codes = [
        badges.code_badge(f.cle, p.seuil) for f in badges.CATALOGUE for p in f.paliers
    ]
    assert len(codes) == len(set(codes)) == badges.NB_BADGES == 56
    for f in badges.CATALOGUE:
        seuils = [p.seuil for p in f.paliers]
        assert seuils == sorted(set(seuils)), f.cle
        rangs = [p.rang for p in f.paliers]
        assert rangs == sorted(rangs) and all(0 <= r <= 7 for r in rangs), f.cle
        assert len({p.nom for p in f.paliers}) == len(f.paliers)
        for code in (badges.code_badge(f.cle, s) for s in seuils):
            assert badges.badge_existe(code) and len(code) <= 30  # colonne String(30)
    assert badges.PALIERS[-2:] == (500, 1000)
    # Palier 1000 : platine (rang 7) ; 500 : rang 6.
    film = next(f for f in badges.CATALOGUE if f.cle == "film")
    assert [p.rang for p in film.paliers][-2:] == [6, 7]
    for faux in (
        "film-7",
        "explorateur-4",
        "avant-premiere-2",
        "-1",
        "film",
        "inconnu-1",
    ):
        assert not badges.badge_existe(faux)


# --- Quota du jour -----------------------------------------------------------------


def _l(n: int, quand: datetime) -> list:
    return [(uuid.uuid4(), "film", quand + timedelta(seconds=i)) for i in range(n)]


def test_quota_reporte_le_surplus() -> None:
    jour = datetime(2026, 5, 4, 20, 0, tzinfo=PARIS)
    loin = datetime(2027, 1, 1, tzinfo=PARIS)
    out = badges.etaler(_l(25, jour), loin)
    par_jour: dict[date, int] = {}
    for c in out:
        par_jour[c.quand.astimezone(PARIS).date()] = (
            par_jour.get(c.quand.astimezone(PARIS).date(), 0) + 1
        )
    assert par_jour == {date(2026, 5, 4): 10, date(2026, 5, 5): 10, date(2026, 5, 6): 5}
    # Les 10 premières gardent leur heure ; les reportées comptent à minuit.
    assert out[0].quand == jour and out[10].quand == datetime(2026, 5, 5, tzinfo=PARIS)
    # Rien n'est perdu, et ce qui est reporté au-delà de « maintenant » attend.
    assert len(out) == 25
    assert (
        len(badges.etaler(_l(25, jour), datetime(2026, 5, 5, 12, 0, tzinfo=PARIS)))
        == 20
    )


def test_quota_un_report_ne_double_pas_le_jour_suivant() -> None:
    # 15 le lundi, 10 le mardi : 5 reportés au mardi, qui déborde alors de 5 sur le mercredi.
    lundi = datetime(2026, 5, 4, 9, 0, tzinfo=PARIS)
    mardi = datetime(2026, 5, 5, 9, 0, tzinfo=PARIS)
    out = badges.etaler(
        _l(15, lundi) + _l(10, mardi), datetime(2027, 1, 1, tzinfo=PARIS)
    )
    jours = [c.quand.astimezone(PARIS).date() for c in out]
    for j in set(jours):
        assert jours.count(j) <= badges.QUOTA_JOUR
    assert len(out) == 25 and max(jours) == date(2026, 5, 6)


def test_quota_jour_de_paris() -> None:
    # 23 h 30 UTC le 4 mai = 1 h 30 à Paris le 5 : c'est le 5 qui compte.
    tard = datetime(2026, 5, 4, 23, 30, tzinfo=UTC)
    out = badges.etaler(
        _l(10, tard) + _l(1, datetime(2026, 5, 5, 8, 0, tzinfo=PARIS)),
        datetime(2027, 1, 1, tzinfo=PARIS),
    )
    assert out[-1].quand == datetime(2026, 5, 6, tzinfo=PARIS)


def test_kieme() -> None:
    d = [datetime(2026, 1, i, tzinfo=UTC) for i in range(1, 10)]
    # Personne A : 3 œuvres (jours 1, 5, 9) ; B : 2 œuvres (jours 2, 3).
    assert badges._kieme([[d[0], d[4], d[8]], [d[1], d[2]]]) == [d[0], d[2], d[8]]
    assert badges._kieme([]) == []


async def test_seed_sous_le_quota(session: AsyncSession) -> None:
    """Témoin : aucun compte du jeu ne dépasse le quota un même jour, donc les
    références SQL ci-dessous (sans quota) sont exactes."""
    pire = (
        await session.execute(
            text(
                "SELECT max(n) FROM (SELECT count(*) n FROM qualification "
                "GROUP BY user_id, (premiere_fois AT TIME ZONE 'Europe/Paris')::date) x"
            )
        )
    ).scalar_one()
    assert pire <= badges.QUOTA_JOUR


async def test_quota_applique_aux_badges_et_au_classement(
    client: AsyncClient, session: AsyncSession
) -> None:
    """12 qualifications le même jour (lignes ajoutées puis retirées) : le
    compteur n'en voit que 10 ce jour-là, 12 le lendemain."""
    alex = await _id(session, "Alexandre")
    # Œuvres sans avis NI entrée de collection du compte : rien à écraser.
    libres = (
        (
            await session.execute(
                text(
                    "SELECT id FROM work w WHERE NOT EXISTS (SELECT 1 FROM review r WHERE r.work_id = w.id"
                    " AND r.user_id = :u) AND NOT EXISTS (SELECT 1 FROM collection_entry c"
                    " WHERE c.work_id = w.id AND c.user_id = :u) ORDER BY id"
                ),
                {"u": alex},
            )
        )
        .scalars()
        .all()
    )
    libres = libres[:12]
    assert len(libres) == 12, "témoin : 12 œuvres qu'Alexandre n'a pas terminées"
    jour = datetime(2026, 11, 2, 10, 0, tzinfo=PARIS)
    try:
        for i, w in enumerate(libres):
            await session.execute(
                text(
                    "INSERT INTO review (id, user_id, work_id, rating, status, created_at)"
                    " VALUES (gen_random_uuid(), :u, :w, 7, 'publie', :t)"
                ),
                {"u": alex, "w": w, "t": jour},
            )
            await session.execute(
                text(
                    "INSERT INTO collection_entry (id, user_id, work_id, status, consumed_at)"
                    " VALUES (gen_random_uuid(), :u, :w, 'consumed', :t)"
                ),
                {"u": alex, "w": w, "t": jour},
            )
            await session.execute(
                text("INSERT INTO qualification VALUES (:u, :w, :t)"),
                {"u": alex, "w": w, "t": jour + timedelta(minutes=i)},
            )
        await session.flush()
        avant = await badges.familles(
            session, uuid.UUID(alex), maintenant=jour + timedelta(hours=12)
        )
        apres = await badges.familles(
            session, uuid.UUID(alex), maintenant=jour + timedelta(days=1, hours=1)
        )

        def total(fams):
            return sum(f["compte"] for f in fams if f["domaine"] in badges.DOMAINES)

        assert total(apres) - total(avant) == 2
        moi = await session.get(badges.AppUser, uuid.UUID(alex))
        c = await badges.classement(
            session, moi, "mois", maintenant=jour + timedelta(hours=12)
        )
        assert next(x for x in c["lignes"] if x["moi"])["score"] == 10
    finally:
        await session.rollback()


# --- Nouvelles familles : références SQL ----------------------------------------------


async def test_explorateur_et_voyage_dans_le_temps(
    client: AsyncClient, session: AsyncSession
) -> None:
    for pseudo in ("Alexandre", "Margaux"):
        uid = await _id(session, pseudo)
        genres = (
            await session.execute(
                text(
                    f"SELECT count(DISTINCT g.genre_id) FROM ({QUALIFIANTES}) x JOIN work_genre g ON g.work_id = x.work_id"
                ),
                {"u": uid},
            )
        ).scalar_one()
        decennies = (
            await session.execute(
                text(
                    f"SELECT count(DISTINCT extract(year FROM w.release_date)::int / 10) FROM ({QUALIFIANTES}) x"
                    " JOIN work w ON w.id = x.work_id WHERE w.release_date IS NOT NULL"
                ),
                {"u": uid},
            )
        ).scalar_one()
        f = await _familles(client, uid)
        assert f["explorateur"]["compte"] == genres > 0, pseudo
        assert f["temps"]["compte"] == decennies > 0, pseudo
        for b in f["explorateur"]["badges"]:
            assert (b["obtenu_le"] is not None) == (genres >= b["palier"])


async def test_fidelite_meme_createur(
    client: AsyncClient, session: AsyncSession
) -> None:
    uid = await _id(session, "Alexandre")
    attendu = (
        await session.execute(
            text(
                f"SELECT coalesce(max(n), 0) FROM (SELECT cr.person_id, count(DISTINCT x.work_id) n"
                f" FROM ({QUALIFIANTES}) x JOIN credit cr ON cr.work_id = x.work_id"
                " WHERE cr.credit_role_code IN ('realisateur','auteur','createur','artiste')"
                " GROUP BY cr.person_id) y"
            ),
            {"u": uid},
        )
    ).scalar_one()
    assert (await _familles(client, uid))["fidelite"]["compte"] == attendu


async def test_adaptations_et_sagas(client: AsyncClient, session: AsyncSession) -> None:
    uid = await _id(session, "Alexandre")
    paires = (
        await session.execute(
            text(
                f"SELECT count(*) FROM work_relation r WHERE r.relation_type_code IN ('adapte_de','adapte_en')"
                f" AND r.from_work_id IN (SELECT work_id FROM ({QUALIFIANTES}) a)"
                f" AND r.to_work_id IN (SELECT work_id FROM ({QUALIFIANTES}) b)"
            ),
            {"u": uid},
        )
    ).scalar_one()
    f = await _familles(client, uid)
    assert f["adaptation"]["compte"] == paires > 0
    # Sagas du jeu : deux maillons chacune (pas de chaîne plus longue), donc une
    # saga est terminée quand ses deux œuvres qualifient.
    sagas = (
        await session.execute(
            text(
                f"SELECT count(*) FROM work_relation r WHERE r.relation_type_code IN ('suite_de','prequel_de')"
                f" AND r.from_work_id IN (SELECT work_id FROM ({QUALIFIANTES}) a)"
                f" AND r.to_work_id IN (SELECT work_id FROM ({QUALIFIANTES}) b)"
            ),
            {"u": uid},
        )
    ).scalar_one()
    assert f["saga"]["compte"] == sagas


async def test_saga_incomplete_ne_compte_pas(session: AsyncSession) -> None:
    """Une saga de 3 maillons (relation ajoutée le temps du test) dont le
    compte n'a terminé que 2 œuvres ne compte plus."""
    uid = uuid.UUID(await _id(session, "Alexandre"))
    avant = {f["domaine"]: f["compte"] for f in await badges.familles(session, uid)}
    assert avant["saga"] >= 1, "témoin : Alexandre a terminé au moins une saga"
    qualifiees = set(
        (
            await session.execute(
                text("SELECT work_id FROM qualification WHERE user_id = :u"), {"u": uid}
            )
        )
        .scalars()
        .all()
    )
    # Une saga terminée du jeu, et une œuvre que le compte n'a pas terminée.
    maillon = (
        await session.execute(
            text(
                "SELECT from_work_id FROM work_relation WHERE relation_type_code IN ('suite_de','prequel_de')"
                " AND from_work_id = ANY(:q) AND to_work_id = ANY(:q) LIMIT 1"
            ),
            {"q": list(qualifiees)},
        )
    ).scalar_one()
    absente = (
        await session.execute(
            text("SELECT id FROM work WHERE NOT (id = ANY(:q)) LIMIT 1"),
            {"q": list(qualifiees)},
        )
    ).scalar_one()
    try:
        await session.execute(
            text(
                "INSERT INTO work_relation (id, from_work_id, to_work_id, relation_type_code)"
                " VALUES (gen_random_uuid(), :a, :b, 'suite_de')"
            ),
            {"a": absente, "b": maillon},
        )
        apres = {f["domaine"]: f["compte"] for f in await badges.familles(session, uid)}
        assert apres["saga"] == avant["saga"] - 1
    finally:
        await session.rollback()


# --- Badges d'état --------------------------------------------------------------------


async def test_cercle_suit_les_amis_mutuels(
    client: AsyncClient, session: AsyncSession
) -> None:
    alex = await _id(session, "Alexandre")
    mutuels = (
        await session.execute(
            text(
                "SELECT count(*) FROM follow a JOIN follow b ON b.follower_id = a.followee_id"
                " AND b.followee_id = a.follower_id JOIN app_user u ON u.id = a.followee_id"
                " WHERE a.follower_id = :u AND u.is_active"
            ),
            {"u": alex},
        )
    ).scalar_one()
    f = await _familles(client, alex)
    assert f["cercle"]["compte"] == mutuels >= 1 and f["cercle"]["etat"] is True
    ami = (
        await session.execute(
            text(
                "SELECT a.followee_id FROM follow a JOIN follow b ON b.follower_id = a.followee_id"
                " AND b.followee_id = a.follower_id WHERE a.follower_id = :u LIMIT 1"
            ),
            {"u": alex},
        )
    ).scalar_one()
    depuis = (
        await session.execute(
            text(
                "SELECT created_at FROM follow WHERE follower_id = :u AND followee_id = :a"
            ),
            {"u": alex, "a": ami},
        )
    ).scalar_one()
    # Ne plus suivre : l'amitié n'est plus mutuelle, le compteur baisse.
    await client.post(
        "/auth/connexion", json={"email": "alexandre@example.org", "mot_de_passe": MDP}
    )
    assert (await client.delete(f"/users/{ami}/suivre")).status_code == 200
    try:
        assert (await _familles(client, alex))["cercle"]["compte"] == mutuels - 1
    finally:
        assert (await client.put(f"/users/{ami}/suivre")).status_code == 200
        # Date d'origine remise : le badge garde la date du jeu.
        await session.execute(
            text(
                "UPDATE follow SET created_at = :d WHERE follower_id = :u AND followee_id = :a"
            ),
            {"d": depuis, "u": alex, "a": ami},
        )
        await session.commit()
    remis = (await _familles(client, alex))["cercle"]
    assert remis["compte"] == mutuels and remis["badges"] == f["cercle"]["badges"]


async def test_vitrine_complete_et_date_conservee(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    alex = await _id(session, "Alexandre")
    vitrine = (await client_connecte.get(f"/users/{alex}/profil")).json()["vitrine"]
    assert len(vitrine) == 4, "témoin : la vitrine d'Alexandre est pleine"
    f = await _familles(client_connecte, alex)
    assert f["vitrine"]["badges"][0]["obtenu_le"] is not None
    assert f["vitrine"]["badges"][0]["chiffre"] is False
    dates = dict(
        (
            await session.execute(
                text("SELECT work_id, created_at FROM vitrine WHERE user_id = :u"),
                {"u": alex},
            )
        ).all()
    )
    await client_connecte.delete(f"/moi/vitrine/{vitrine[0]['slug']}")
    try:
        assert (await _familles(client_connecte, alex))["vitrine"]["badges"][0][
            "obtenu_le"
        ] is None
        # Les places renumérotées gardent leur date d'épinglage.
        session.expire_all()
        restantes = dict(
            (
                await session.execute(
                    text("SELECT work_id, created_at FROM vitrine WHERE user_id = :u"),
                    {"u": alex},
                )
            ).all()
        )
        assert all(restantes[w] == dates[w] for w in restantes) and len(restantes) == 3
    finally:
        # Remise dans l'ordre d'origine, avec les dates d'origine.
        for w in vitrine[1:]:
            await client_connecte.delete(f"/moi/vitrine/{w['slug']}")
        for w in vitrine:
            await client_connecte.put(f"/moi/vitrine/{w['slug']}")
        for w_id, d in dates.items():
            await session.execute(
                text(
                    "UPDATE vitrine SET created_at = :d WHERE user_id = :u AND work_id = :w"
                ),
                {"d": d, "u": alex, "w": w_id},
            )
        await session.commit()
    assert [
        w["slug"]
        for w in (await client_connecte.get(f"/users/{alex}/profil")).json()["vitrine"]
    ] == [w["slug"] for w in vitrine]


async def test_avant_premiere_selon_fin_de_beta(
    session: AsyncSession, monkeypatch
) -> None:
    uid = uuid.UUID(await _id(session, "Alexandre"))
    cree = (await session.get(badges.AppUser, uid)).created_at

    def ap(fams):
        return next(f for f in fams if f["domaine"] == "avant-premiere")["badges"][0]

    assert (
        ap(await badges.familles(session, uid)).obtenu_le
        == cree.astimezone(PARIS).date()
    )
    monkeypatch.setattr(badges, "FIN_BETA", cree - timedelta(days=1))
    assert ap(await badges.familles(session, uid)).obtenu_le is None
    monkeypatch.setattr(badges, "FIN_BETA", cree + timedelta(days=1))
    assert ap(await badges.familles(session, uid)).obtenu_le is not None


# --- Épingles et forme de la réponse -------------------------------------------------------


async def test_epingler_un_badge_des_nouvelles_familles(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    alex = await _id(session, "Alexandre")
    origine = [
        b["code"]
        for b in (await client_connecte.get(f"/users/{alex}/badges")).json()["epingles"]
    ]
    assert "avant-premiere-1" not in origine
    r = await client_connecte.put("/moi/badges/epingles/avant-premiere-1")
    assert r.status_code == 200 and r.json()[-1]["code"] == "avant-premiere-1"
    assert r.json()[-1]["forme"] == "cle" and r.json()[-1]["chiffre"] is False
    assert (
        await client_connecte.put("/moi/badges/epingles/explorateur-20")
    ).status_code == 409
    assert (
        await client_connecte.put("/moi/badges/epingles/explorateur-4")
    ).status_code == 404
    assert (
        await client_connecte.delete("/moi/badges/epingles/avant-premiere-1")
    ).status_code == 200
    apres = [
        b["code"]
        for b in (await client_connecte.get(f"/users/{alex}/badges")).json()["epingles"]
    ]
    assert apres == origine


async def test_reponse_porte_groupe_forme_et_rang(
    client: AsyncClient, session: AsyncSession
) -> None:
    f = await _familles(client, await _id(session, "Alexandre"))
    assert list(f)[:4] == list(badges.DOMAINES)
    assert {x["groupe"] for x in f.values()} == {
        "Par domaine",
        "Diversité",
        "Créateurs et sagas",
        "Social et ponctuels",
    }
    film = f["film"]["badges"]
    assert [b["rang"] for b in film] == list(range(8)) and film[-1]["forme"] == "film"
    assert film[0]["critere"] == "1 film terminé et noté"
    assert f["serie"]["badges"][1]["critere"] == "10 séries terminées et notées"


# --- Limite d'avis créés par heure ----------------------------------------------------


def test_limite_avis_par_heure() -> None:
    u = uuid.uuid4()
    for _ in range(badges.AVIS_PAR_HEURE):
        assert badges.avis_permis(u, maintenant=1000.0)
    assert not badges.avis_permis(u, maintenant=1001.0)
    assert badges.avis_permis(u, maintenant=1000.0 + 3601)


async def test_limite_avis_sur_la_route(
    client_connecte: AsyncClient, session: AsyncSession, monkeypatch
) -> None:
    """Créer au-delà de la limite : 429 ; MODIFIER un avis existant reste permis."""
    monkeypatch.setattr(badges, "AVIS_PAR_HEURE", 0)
    r = await client_connecte.put("/works/le-septieme-sceau/avis", json={"rating": 8})
    assert r.status_code == 429 and "heure" in r.json()["detail"]
    slug, note, corps = (
        await session.execute(
            text(
                "SELECT w.attributes->>'slug', r.rating, r.body FROM review r JOIN work w ON w.id = r.work_id"
                " JOIN app_user u ON u.id = r.user_id WHERE u.pseudo = 'Alexandre' ORDER BY w.id LIMIT 1"
            )
        )
    ).one()
    # Même note, même texte : l'état de la base ne change pas.
    r = await client_connecte.put(
        f"/works/{slug}/avis", json={"rating": float(note), "body": corps}
    )
    assert r.status_code == 200, r.text


async def test_paire_saisie_dans_les_deux_sens_et_code_inverse(
    session: AsyncSession,
) -> None:
    """Adaptation saisie aussi dans le sens inverse : comptée une fois. Saga
    prolongée par un code INVERSE (suivi_par) vers une œuvre terminée : la saga
    de 3 maillons reste terminée, datée de son dernier maillon."""
    uid = uuid.UUID(await _id(session, "Alexandre"))
    avant = {f["domaine"]: f for f in await badges.familles(session, uid)}
    q = (
        await session.execute(
            text("SELECT work_id, premiere_fois FROM qualification WHERE user_id = :u"),
            {"u": uid},
        )
    ).all()
    quand = dict(q)
    a, b = (
        await session.execute(
            text(
                "SELECT from_work_id, to_work_id FROM work_relation WHERE relation_type_code = 'adapte_de'"
                " AND from_work_id = ANY(:q) AND to_work_id = ANY(:q) LIMIT 1"
            ),
            {"q": list(quand)},
        )
    ).one()
    saga_a, saga_b = (
        await session.execute(
            text(
                "SELECT from_work_id, to_work_id FROM work_relation WHERE relation_type_code IN ('suite_de','prequel_de')"
                " AND from_work_id = ANY(:q) AND to_work_id = ANY(:q) LIMIT 1"
            ),
            {"q": list(quand)},
        )
    ).one()
    # Une œuvre terminée hors de toute saga.
    libre = (
        await session.execute(
            text(
                "SELECT work_id FROM qualification q WHERE user_id = :u"
                " AND NOT EXISTS (SELECT 1 FROM work_relation r WHERE r.relation_type_code IN"
                " ('suite_de','suivi_par','prequel_de','precede_par') AND (r.from_work_id = q.work_id"
                " OR r.to_work_id = q.work_id)) ORDER BY premiere_fois DESC LIMIT 1"
            ),
            {"u": uid},
        )
    ).scalar_one()

    async def dates_sagas() -> list:
        lignes = (await session.execute(badges._qualifiants([uid]))).all()
        comptes = badges.etaler([(w, d, t) for _, d, t, w in lignes])
        utilisateur = await session.get(badges.AppUser, uid)
        return (await badges._progressions(session, utilisateur, comptes))["saga"]

    sagas_avant = await dates_sagas()
    try:
        await session.execute(
            text(
                "INSERT INTO work_relation (id, from_work_id, to_work_id, relation_type_code) VALUES"
                " (gen_random_uuid(), :b, :a, 'adapte_en'), (gen_random_uuid(), :s, :l, 'suivi_par')"
            ),
            {"a": a, "b": b, "s": saga_a, "l": libre},
        )
        apres = {f["domaine"]: f for f in await badges.familles(session, uid)}
        assert apres["adaptation"]["compte"] == avant["adaptation"]["compte"]
        # Saga de 3 maillons, tous terminés : toujours comptée, datée du plus tardif.
        ancienne = max(quand[saga_a], quand[saga_b])
        attendu = sorted(
            [d for d in sagas_avant if d != ancienne] + [max(ancienne, quand[libre])]
        )
        assert await dates_sagas() == attendu
    finally:
        await session.rollback()


async def test_dates_d_obtention_des_nouvelles_familles(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Explorateur et Adaptations : la date du palier est le jour où le seuil a
    été atteint (référence SQL, sans quota : le jeu reste sous le quota)."""
    uid = await _id(session, "Alexandre")
    premiers_genres = (
        (
            await session.execute(
                text(
                    f"SELECT min(x.quand) d FROM ({QUALIFIANTES}) x JOIN work_genre g ON g.work_id = x.work_id"
                    " GROUP BY g.genre_id ORDER BY d"
                ),
                {"u": uid},
            )
        )
        .scalars()
        .all()
    )
    paires = (
        (
            await session.execute(
                text(
                    f"SELECT greatest(a.quand, b.quand) d FROM work_relation r JOIN ({QUALIFIANTES}) a"
                    f" ON a.work_id = r.from_work_id JOIN ({QUALIFIANTES}) b ON b.work_id = r.to_work_id"
                    " WHERE r.relation_type_code IN ('adapte_de','adapte_en') ORDER BY d"
                ),
                {"u": uid},
            )
        )
        .scalars()
        .all()
    )
    f = await _familles(client, uid)
    for cle, dates in (("explorateur", premiers_genres), ("adaptation", paires)):
        for b in f[cle]["badges"]:
            attendu = (
                dates[b["palier"] - 1].astimezone(PARIS).date().isoformat()
                if len(dates) >= b["palier"]
                else None
            )
            assert b["obtenu_le"] == attendu, (cle, b["palier"])
