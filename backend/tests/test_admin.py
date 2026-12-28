"""Console d'administration (lot AD1).

L'API de la console tourne ici sous le rôle ``personae_admin`` (``SET ROLE``) :
un droit manquant ou en trop se voit. Les comptes créés sont retirés.
"""

from __future__ import annotations

import asyncio
import subprocess
import sys
import time
from collections.abc import AsyncGenerator
from types import SimpleNamespace

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession

import app.admin.db as admin_db
from app.admin import auth, cli, otp, roles
from app.admin.config import get_reglages
from app.admin.main import app as app_admin
from app.config import get_settings
from app.db import Base

pytestmark = pytest.mark.integration

EMAIL = "test-ad1@example.org"
INCONNU = "test-ad1-inconnu@example.org"
MDP = "un-mot-de-passe-assez-long"
ORIGINE = {"Origin": "http://test"}


@pytest_asyncio.fixture
async def base_admin(session: AsyncSession) -> AsyncGenerator[None, None]:
    admin_db._moteur = None
    moteur = admin_db.get_moteur()

    @event.listens_for(moteur.sync_engine, "connect")
    def _role(connexion, _) -> None:
        curseur = connexion.cursor()
        curseur.execute(f"SET SESSION AUTHORIZATION {roles.ROLE_ADMIN}")
        curseur.close()
        connexion.commit()

    try:
        yield
    finally:
        await moteur.dispose()
        admin_db._moteur = None
        await session.rollback()
        cible = "(SELECT id FROM admin_account WHERE email LIKE 'test-ad1%')"
        # Rien d'autre que les comptes de test : la base peut porter de vrais
        # comptes admin, dont les sessions ne doivent pas tomber.
        ids = await session.scalars(
            text("SELECT id FROM admin_account WHERE email LIKE 'test-ad1%'")
        )
        cles = [otp.empreinte(f"code:{i}") for i in ids]
        cles += [otp.empreinte(f"mdp:{e}") for e in (EMAIL, INCONNU)]
        await session.execute(
            text(f"DELETE FROM admin_action_log WHERE actor_id IN {cible}")  # noqa: S608
        )
        await session.execute(
            text("DELETE FROM admin_account WHERE email LIKE 'test-ad1%'")
        )
        await session.execute(
            text("DELETE FROM admin_essai WHERE cle = ANY(:c)"), {"c": cles}
        )
        await session.commit()


@pytest.fixture(autouse=True)
def heure_figee(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un code vit 30 s : un test à cheval sur deux tranches échouait au hasard."""
    instant = time.time()
    monkeypatch.setattr(otp, "time", SimpleNamespace(time=lambda: instant))


def nouveau_client() -> AsyncClient:
    return AsyncClient(
        transport=ASGITransport(app=app_admin),
        base_url="http://test/api",
        headers=ORIGINE,
    )


@pytest_asyncio.fixture
async def console(base_admin: None) -> AsyncGenerator[AsyncClient, None]:
    async with nouveau_client() as c:
        yield c


async def _creer(email: str = EMAIL) -> str:
    async with admin_db.nouvelle_session() as s:
        return await cli.creer(s, email, "Testeur")


async def _secret(email: str = EMAIL) -> bytes:
    async with admin_db.nouvelle_session() as s:
        c = await cli._exiger(s, email)
        return otp.dechiffrer(c.totp_secret, c.id, get_reglages().cle_totp)


async def _code(decalage: int = 0) -> str:
    return otp.code_du_pas(await _secret(), int(otp.time.time() // 30) + decalage)


async def _activer(c: AsyncClient) -> list[str]:
    """Compte neuf → mot de passe provisoire → activation. Le code du pas
    PRÉCÉDENT sert ici, celui du pas courant reste libre pour la suite."""
    provisoire = await _creer()
    r = await c.post("/connexion", json={"email": EMAIL, "mot_de_passe": provisoire})
    assert r.json()["etape"] == "activation"
    r = await c.post(
        "/activation", json={"nouveau_mot_de_passe": MDP, "code": await _code(-1)}
    )
    assert r.status_code == 200, r.text
    return r.json()["codes_secours"]


async def _mdp(c: AsyncClient, mdp: str = MDP):
    return await c.post("/connexion", json={"email": EMAIL, "mot_de_passe": mdp})


# --- OTP : la norme, pas une imitation -----------------------------------------


@pytest.mark.parametrize(
    ("instant", "attendu"),
    [
        (59, "287082"),
        (1111111109, "081804"),
        (1234567890, "005924"),
        (2000000000, "279037"),
        (20000000000, "353130"),
    ],
)
def test_otp_vecteurs_rfc_6238(instant: int, attendu: str) -> None:
    secret = b"12345678901234567890"
    assert otp.code_du_pas(secret, instant // 30) == attendu
    assert otp.pas_correspondant(secret, attendu, instant) == instant // 30
    # Un intervalle de tolérance, pas deux.
    assert otp.pas_correspondant(secret, attendu, instant + 30) is not None
    assert otp.pas_correspondant(secret, attendu, instant + 60) is None


def test_secret_lie_a_son_compte() -> None:
    import uuid

    from cryptography.exceptions import InvalidTag

    cle, a, b = get_reglages().cle_totp, uuid.uuid4(), uuid.uuid4()
    chiffre = otp.chiffrer(b"x" * 20, a, cle)
    assert otp.dechiffrer(chiffre, a, cle) == b"x" * 20
    with pytest.raises(InvalidTag):
        otp.dechiffrer(chiffre, b, cle)


# --- Parcours -------------------------------------------------------------------


async def test_activation_puis_connexion(console: AsyncClient) -> None:
    codes = await _activer(console)
    assert len(set(codes)) == 8
    assert (await console.get("/session")).json() == {
        "etape": "ouverte",
        "nom": "Testeur",
        "codes_secours_restants": 8,
        "mode": get_reglages().environment.value,
        "personae_url": get_reglages().personae_url or None,
    }
    assert (await console.post("/deconnexion")).status_code == 204
    assert (await console.get("/journal")).status_code == 401

    r = await _mdp(console)
    assert r.json()["etape"] == "code"
    # Mot de passe seul : RIEN n'est ouvert.
    assert (await console.get("/journal")).status_code == 401
    assert (await console.get("/activation")).status_code == 401
    r = await console.post("/code", json={"code": await _code()})
    assert r.status_code == 200
    actions = [a["action"] for a in (await console.get("/journal")).json()["items"]]
    assert actions[:4] == ["connexion", "deconnexion", "compte_active", "compte_cree"]


async def test_activation_donne_un_qr_et_exige_un_bon_mot_de_passe(
    console: AsyncClient,
) -> None:
    provisoire = await _creer()
    await _mdp(console, provisoire)
    r = await console.get("/activation")
    assert r.json()["qr"].startswith("data:image/svg+xml")
    assert r.json()["cle"] == otp.cle_lisible(await _secret())
    assert r.headers["cache-control"] == "no-store"
    for mauvais in ("trop-court", provisoire, "é" * 40):
        r = await console.post(
            "/activation", json={"nouveau_mot_de_passe": mauvais, "code": await _code()}
        )
        assert r.status_code == 422, mauvais
    # Le mot de passe provisoire ne sert plus après l'activation.
    r = await console.post(
        "/activation", json={"nouveau_mot_de_passe": MDP, "code": await _code()}
    )
    assert r.status_code == 200
    assert (await _mdp(console, provisoire)).status_code == 401


async def test_activation_hors_delai(
    console: AsyncClient, session: AsyncSession
) -> None:
    provisoire = await _creer()
    await session.execute(
        text(
            "UPDATE admin_account SET activation_avant = now() - interval '1 second' WHERE email = :e"
        ),
        {"e": EMAIL},
    )
    await session.commit()
    assert (await _mdp(console, provisoire)).status_code == 403
    assert (await console.get("/session")).json()["etape"] == "connexion"


async def test_un_code_ne_sert_qu_une_fois(console: AsyncClient) -> None:
    await _activer(console)
    code = await _code()
    await _mdp(console)
    assert (await console.post("/code", json={"code": code})).status_code == 200
    await _mdp(console)
    assert (await console.post("/code", json={"code": code})).status_code == 401


async def test_meme_code_en_meme_temps(console: AsyncClient) -> None:
    await _activer(console)
    code = await _code()
    async with nouveau_client() as a, nouveau_client() as b:
        await _mdp(a)
        await _mdp(b)
        r = await asyncio.gather(
            *(c.post("/code", json={"code": code}) for c in (a, b))
        )
    assert sorted(x.status_code for x in r) == [200, 401]


async def test_code_de_secours(console: AsyncClient) -> None:
    code = (await _activer(console))[0]
    await _mdp(console)
    saisie = code.lower().replace("-", " ")  # recopié à la main
    assert (await console.post("/code", json={"code": saisie})).status_code == 200
    assert (await console.get("/session")).json()["codes_secours_restants"] == 7
    assert (await console.get("/journal")).json()["items"][0][
        "action"
    ] == "connexion_secours"
    await _mdp(console)
    assert (await console.post("/code", json={"code": code})).status_code == 401


# --- Limites et sessions ----------------------------------------------------------


async def test_cinq_echecs_bloquent_meme_le_bon_mot_de_passe(
    console: AsyncClient,
) -> None:
    await _activer(console)
    for _ in range(auth.ECHECS_MAX):
        assert (await _mdp(console, "faux")).status_code == 401
    assert (await _mdp(console)).status_code == 429
    # Un e-mail inconnu répond exactement pareil.
    r = await console.post("/connexion", json={"email": INCONNU, "mot_de_passe": "x"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Identifiants incorrects."


async def test_ressaisir_le_mot_de_passe_ne_rend_pas_d_essais_de_code(
    console: AsyncClient,
) -> None:
    await _activer(console)
    for _ in range(auth.ECHECS_MAX):
        await _mdp(console)
        assert (
            await console.post("/code", json={"code": "abcdefgh"})
        ).status_code == 401
    await _mdp(console)
    r = await console.post("/code", json={"code": await _code()})
    assert r.status_code == 429


async def test_essais_simultanes_comptes(console: AsyncClient) -> None:
    await _activer(console)
    r = await asyncio.gather(*(_mdp(console, "faux") for _ in range(10)))
    assert sorted(x.status_code for x in r) == [401] * 5 + [429] * 5


DU_TEST = (
    "account_id = (SELECT id FROM admin_account WHERE email = 'test-ad1@example.org')"
)


@pytest.mark.parametrize(
    "changement",
    [
        f"UPDATE admin_session SET expire_le = now() - interval '1 second' WHERE {DU_TEST}",  # noqa: S608
        f"UPDATE admin_session SET vue_le = now() - interval '31 minutes' WHERE {DU_TEST}",  # noqa: S608
        "UPDATE admin_account SET is_active = false WHERE email = 'test-ad1@example.org'",
    ],
)
async def test_session_finie(
    console: AsyncClient, session: AsyncSession, changement: str
) -> None:
    await _activer(console)
    assert (await console.get("/journal")).status_code == 200
    await session.execute(text(changement))
    await session.commit()
    assert (await console.get("/journal")).status_code == 401


async def test_reinitialiser_ferme_tout(console: AsyncClient) -> None:
    codes = await _activer(console)
    async with admin_db.nouvelle_session() as s:
        provisoire = await cli.reinitialiser(s, EMAIL)
    assert (await console.get("/journal")).status_code == 401
    assert (await _mdp(console)).status_code == 401
    assert (await _mdp(console, provisoire)).json()["etape"] == "activation"
    assert (await console.post("/code", json={"code": codes[0]})).status_code == 401


async def test_reinitialiser_debloque(console: AsyncClient) -> None:
    await _activer(console)
    for _ in range(auth.ECHECS_MAX):
        await _mdp(console, "faux")
    assert (await _mdp(console)).status_code == 429
    async with admin_db.nouvelle_session() as s:
        provisoire = await cli.reinitialiser(s, EMAIL)
    assert (await _mdp(console, provisoire)).status_code == 200


async def _etape_du_jeton(jeton: str) -> str:
    async with nouveau_client() as c:
        c.cookies.set("personae_admin", jeton)
        return (await c.get("/session")).json()["etape"]


async def test_un_jeton_remplace_ne_vaut_plus_rien(console: AsyncClient) -> None:
    """Activation, code, et reconnexion par-dessus une session ouverte."""
    provisoire = await _creer()
    await _mdp(console, provisoire)
    jetons = [console.cookies["personae_admin"]]
    await console.post(
        "/activation", json={"nouveau_mot_de_passe": MDP, "code": await _code(-1)}
    )
    jetons.append(console.cookies["personae_admin"])
    await _mdp(console)
    jetons.append(console.cookies["personae_admin"])
    await console.post("/code", json={"code": await _code()})
    assert [await _etape_du_jeton(j) for j in jetons] == ["connexion"] * 3
    assert await _etape_du_jeton(console.cookies["personae_admin"]) == "ouverte"


async def test_connexions_simultanees_bornees(
    console: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(auth, "SIMULTANEES_MAX", 0)
    assert (await _mdp(console)).status_code == 429
    monkeypatch.undo()
    assert (await _mdp(console)).status_code == 401
    assert auth._en_cours == 0


async def test_jeton_et_secret_jamais_en_clair(
    console: AsyncClient, session: AsyncSession
) -> None:
    codes = await _activer(console)
    jeton = console.cookies["personae_admin"]
    contenu = str(
        (
            await session.execute(
                text(
                    "SELECT s.jeton_hash, a.totp_secret, a.password_hash,"
                    " (SELECT string_agg(code_hash, ',') FROM admin_code_secours)"
                    " FROM admin_session s JOIN admin_account a ON a.id = s.account_id"
                )
            )
        ).all()
    )
    secret = await _secret()
    assert jeton not in contenu
    assert codes[0] not in contenu
    assert str(secret)[2:-1] not in contenu


# --- Requêtes ---------------------------------------------------------------------


async def test_origine_obligatoire(console: AsyncClient) -> None:
    corps = {"email": EMAIL, "mot_de_passe": "x"}
    for origine in ("", "http://test.evil.org", "null"):
        r = await console.post("/connexion", json=corps, headers={"Origin": origine})
        assert r.status_code == 403, origine
    async with AsyncClient(
        transport=ASGITransport(app=app_admin), base_url="http://test/api"
    ) as sans:
        assert (await sans.post("/connexion", json=corps)).status_code == 403


async def test_cookie(console: AsyncClient, monkeypatch: pytest.MonkeyPatch) -> None:
    provisoire = await _creer()
    pose = (await _mdp(console, provisoire)).headers["set-cookie"]
    assert "HttpOnly" in pose
    assert "SameSite=strict" in pose
    monkeypatch.setenv("ENVIRONMENT", "production")
    get_reglages.cache_clear()
    try:
        pose = (await _mdp(console, provisoire)).headers["set-cookie"]
        assert pose.startswith("__Host-personae_admin=")
        assert "Secure" in pose
        assert "Domain" not in pose
    finally:
        get_reglages.cache_clear()


async def test_toutes_les_routes_sont_gardees(console: AsyncClient) -> None:
    """Une route ajoutée sans la garde fait échouer ce test."""
    libres = {
        "/api/health",
        "/api/connexion",
        "/api/code",
        "/api/activation",
        "/api/session",
        "/api/deconnexion",
    }
    testees = 0
    for route in app_admin.routes:
        if route.path in libres:
            continue
        chemin = route.path.removeprefix("/api").replace(
            "{compte}", str(cli.uuid.uuid4())
        )
        for methode in route.methods:
            r = await console.request(methode, chemin, json={"motif": "essai"})
            assert r.status_code == 401, (methode, route.path)
            testees += 1
    assert testees >= 3


async def test_retirer_une_image(console: AsyncClient, session: AsyncSession) -> None:
    await _activer(console)
    margaux = (
        await session.execute(text("SELECT id FROM app_user WHERE pseudo = 'Margaux'"))
    ).scalar_one()
    try:
        for table, champs in (
            ("avatar", "avatar = 'image', avatar_version = 'v'"),
            ("banniere", "banniere_version = 'v'"),
        ):
            await session.execute(
                text(f"UPDATE app_user SET {champs} WHERE id = :u"),  # noqa: S608
                {"u": margaux},
            )
            await session.execute(
                text(
                    f"INSERT INTO {table}_image (user_id, webp, empreinte) VALUES (:u, 'x', 'v')"  # noqa: S608
                ),
                {"u": margaux},
            )
            await session.commit()
            url = f"/comptes/{margaux}/{table}/retirer"
            assert (await console.post(url, json={})).status_code == 422
            # Une autre image que celle jugée (le membre l'a remplacée) : refusé.
            autre = {"motif": "Image signalée", "version": "autre"}
            assert (await console.post(url, json=autre)).status_code == 409
            vue = {"motif": "Image signalée", "version": "v"}
            assert (await console.get(f"/comptes/{margaux}")).json()[
                "photo" if table == "avatar" else table
            ] == "v"
            r = await console.post(url, json=vue)
            assert r.status_code == 200, r.text
            assert (await console.post(url, json=vue)).status_code == 409
            reste = (
                await session.execute(
                    text(f"SELECT count(*) FROM {table}_image WHERE user_id = :u"),  # noqa: S608
                    {"u": margaux},
                )
            ).scalar_one()
            assert reste == 0
        journal = (await console.get("/journal")).json()["items"]
        assert [a["action"] for a in journal[:2]] == [
            "banniere_retiree",
            "avatar_retire",
        ]
        assert journal[0]["motif"] == "Image signalée"
    finally:
        await session.rollback()
        for ordre in (
            "UPDATE app_user SET avatar = NULL, avatar_version = NULL, banniere_version = NULL WHERE id = :u",
            "DELETE FROM avatar_image WHERE user_id = :u",
            "DELETE FROM banniere_image WHERE user_id = :u",
        ):
            await session.execute(text(ordre), {"u": margaux})
        await session.commit()


# --- Séparation d'avec Personae ------------------------------------------------------


async def test_l_api_publique_n_a_aucun_droit_sur_la_console(
    session: AsyncSession,
) -> None:
    # Toute table est classée, une seule fois : un oubli arrête ce test.
    listes = (
        roles.TABLES_CONSOLE,
        roles.TABLES_APP_LECTURE,
        roles.TABLES_APP_ECRITURE,
        roles.TABLES_EXPLOITATION,
    )
    assert sorted(t for liste in listes for t in liste) == sorted(Base.metadata.tables)
    for table in roles.TABLES_APP_LECTURE:
        for droit in ("INSERT", "UPDATE", "DELETE"):
            oui = await session.scalar(
                text("SELECT has_table_privilege(:r, :t, :d)"),
                {"r": roles.ROLE_APP, "t": table, "d": droit},
            )
            assert not oui, (table, droit)
    for table in roles.TABLES_CONSOLE:
        for droit in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE"):
            oui = (
                await session.execute(
                    text("SELECT has_table_privilege(:r, :t, :d)"),
                    {"r": roles.ROLE_APP, "t": table, "d": droit},
                )
            ).scalar_one()
            assert not oui, (table, droit)
    lien = "SELECT has_column_privilege(:r, 'app_user', 'lien_console', :d)"
    for droit, attendu in (("SELECT", True), ("UPDATE", False), ("INSERT", False)):
        r = await session.execute(text(lien), {"r": roles.ROLE_APP, "d": droit})
        assert r.scalar_one() is attendu, droit


async def test_la_console_ne_lit_pas_les_mots_de_passe_et_ne_reecrit_pas_le_journal(
    base_admin: None,
) -> None:
    for ordre in (
        "SELECT password_hash FROM app_user",
        "UPDATE admin_action_log SET motive = 'x'",
        "DELETE FROM admin_action_log",
    ):
        async with admin_db.nouvelle_session() as s:
            with pytest.raises(ProgrammingError, match="permission denied"):
                await s.execute(text(ordre))


def test_processus_separes() -> None:
    """L'API publique n'embarque rien de la console, et la console démarre sans
    ``JWT_SECRET``."""
    code = (
        "import sys, app.main; from app.main import app;"
        "assert not [m for m in sys.modules if m.startswith('app.admin')];"
        "assert not [r.path for r in app.routes if 'admin' in r.path]"
    )
    subprocess.run([sys.executable, "-c", code], check=True)  # noqa: S603
    import os

    env = {k: v for k, v in os.environ.items() if k != "JWT_SECRET"}
    subprocess.run(  # noqa: S603
        [sys.executable, "-c", "from app.admin.config import get_reglages as g; g()"],
        check=True,
        env=env,
    )
    env["ADMIN_TOTP_KEY"] = ""
    vide = subprocess.run(  # noqa: S603
        [sys.executable, "-c", "from app.admin.config import get_reglages as g; g()"],
        env=env,
        capture_output=True,
    )
    assert vide.returncode != 0


@pytest.mark.parametrize("mode", ["shared", "production"])
async def test_jeu_de_demo_refuse_en_mode_expose(
    session: AsyncSession, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    from app.config import Environment
    from app.seed.seed import vider

    monkeypatch.setattr(get_settings(), "environment", Environment(mode))
    with pytest.raises(SystemExit):
        await vider(session)


# --- Le lien à côté du profil ----------------------------------------------------------


async def test_lien_console_seulement_pour_les_comptes_designes(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(get_settings(), "admin_url", "http://127.0.0.1:8081")
    vus = {}
    for nom in ("alexandre", "margaux"):
        await client.post(
            "/auth/connexion",
            json={"email": f"{nom}@example.org", "mot_de_passe": "demo-personae-2026"},
        )
        vus[nom] = (await client.get("/auth/session")).json()["console_url"]
    assert vus == {"alexandre": "http://127.0.0.1:8081", "margaux": None}
    # Et personne d'autre ne l'apprend.
    profil = await client.get(f"/users/{await _id_alexandre(client)}")
    assert "console" not in profil.text


async def _id_alexandre(client: AsyncClient) -> str:
    from app.db import get_session_factory

    async with get_session_factory()() as s:
        r = await s.execute(text("SELECT id FROM app_user WHERE pseudo = 'Alexandre'"))
        return str(r.scalar_one())


async def test_commande_lien(base_admin: None, session: AsyncSession) -> None:
    lire = "SELECT lien_console FROM app_user WHERE pseudo = 'Margaux'"
    async with admin_db.nouvelle_session() as s:
        await cli.lien(s, "margaux", True)
        try:
            assert (await session.execute(text(lire))).scalar_one() is True
        finally:
            await cli.lien(s, "margaux", False)
        with pytest.raises(SystemExit):
            await cli.lien(s, "inconnu", True)
