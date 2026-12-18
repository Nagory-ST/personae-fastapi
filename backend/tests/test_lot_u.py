"""Lot U — avatar : motifs dessinés, photo importée réencodée, visibilité.

Chaque test remet l'état d'origine : l'empreinte du seed le vérifie.
"""

from __future__ import annotations

import base64
import io

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import avatar as avatar_service

pytestmark = pytest.mark.integration

MDP = "demo-personae-2026"


async def _id(session: AsyncSession, pseudo: str) -> str:
    return str(
        (
            await session.execute(
                text("SELECT id FROM app_user WHERE pseudo = :p"), {"p": pseudo}
            )
        ).scalar_one()
    )


def _data_url(
    fmt: str = "PNG", taille: tuple[int, int] = (640, 480), exif: bool = False
) -> str:
    im = Image.new("RGB", taille, (200, 120, 60))
    sortie = io.BytesIO()
    if exif:
        e = Image.Exif()
        e[0x010F] = "Appareil-Secret"  # Make
        e[0x8825] = {2: (48.0, 51.0, 0.0)}  # GPSInfo : latitude
        im.save(sortie, format=fmt, exif=e)
    else:
        im.save(sortie, format=fmt)
    mime = {"PNG": "png", "JPEG": "jpeg", "WEBP": "webp"}[fmt]
    return f"data:image/{mime};base64," + base64.b64encode(sortie.getvalue()).decode()


@pytest.fixture(autouse=True)
def _compteur_vide():
    """La limite d'imports vit en mémoire : chaque test part d'un compteur vide."""
    avatar_service._imports.clear()
    yield
    avatar_service._imports.clear()


async def _restaurer(client: AsyncClient, session: AsyncSession) -> None:
    # Alexandre a le motif « masque » dans le jeu de démo.
    await client.put("/moi/avatar", json={"motif": "masque"})


async def test_session_et_profil_exposent_l_avatar(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    s = (await client_connecte.get("/auth/session")).json()
    assert s["avatar"] == {"motif": "masque", "image_version": None}
    p = (await client_connecte.get(f"/users/{s['id']}/profil")).json()
    assert p["avatar"] == {"motif": "masque", "image_version": None}
    # Sans choix : motif tiré de l'identifiant, stable.
    margaux = await _id(session, "Margaux")
    p = (await client_connecte.get(f"/users/{margaux}/profil")).json()
    import uuid

    assert p["avatar"]["motif"] == avatar_service.motif_par_defaut(uuid.UUID(margaux))


async def test_import_reencode_et_supprime_les_metadonnees(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    uid = (await client_connecte.get("/auth/session")).json()["id"]
    try:
        r = await client_connecte.put(
            "/moi/avatar/image",
            json={"donnees": _data_url("JPEG", (900, 600), exif=True)},
        )
        assert r.status_code == 200, r.text
        version = r.json()["avatar"]["image_version"]
        assert version and len(version) == 16
        img = await client_connecte.get(f"/users/{uid}/avatar")
        assert img.status_code == 200
        assert img.headers["content-type"] == "image/webp"
        assert "private" in img.headers["cache-control"]
        im = Image.open(io.BytesIO(img.content))
        assert im.format == "WEBP" and im.size == (256, 256)
        assert (
            not im.getexif()
            and "exif" not in im.info
            and b"Appareil-Secret" not in img.content
        )
        # Revalidation : même empreinte → 304.
        assert (
            await client_connecte.get(
                f"/users/{uid}/avatar", headers={"If-None-Match": img.headers["etag"]}
            )
        ).status_code == 304
        # Choisir un motif SUPPRIME la photo.
        await client_connecte.put("/moi/avatar", json={"motif": "vinyle"})
        assert (await client_connecte.get(f"/users/{uid}/avatar")).status_code == 404
        n = (
            await session.execute(
                text("SELECT count(*) FROM avatar_image WHERE user_id = :u"), {"u": uid}
            )
        ).scalar_one()
        assert n == 0
    finally:
        await _restaurer(client_connecte, session)


@pytest.mark.parametrize(
    "donnees",
    [
        "data:image/svg+xml;base64,"
        + base64.b64encode(b"<svg xmlns='http://www.w3.org/2000/svg'/>").decode(),
        "data:image/png;base64,"
        + base64.b64encode(b"<svg xmlns='http://www.w3.org/2000/svg'/>").decode(),
        "data:image/png;base64,pas du base64 !",
        "https://exemple.org/photo.png",
    ],
)
async def test_import_refuse_ce_qui_n_est_pas_une_image(
    client_connecte: AsyncClient, donnees: str
) -> None:
    r = await client_connecte.put("/moi/avatar/image", json={"donnees": donnees})
    assert r.status_code == 422
    assert (await client_connecte.get("/auth/session")).json()["avatar"][
        "image_version"
    ] is None


def test_gif_et_bombe_refuses() -> None:
    sortie = io.BytesIO()
    Image.new("RGB", (10, 10)).save(sortie, format="GIF")
    gif = "data:image/png;base64," + base64.b64encode(sortie.getvalue()).decode()
    with pytest.raises(avatar_service.ImageRefusee):
        avatar_service.normaliser(gif)
    # Au-delà de 2048² pixels : refusé avant décodage, quel que soit le poids.
    with pytest.raises(avatar_service.ImageRefusee):
        avatar_service.normaliser(_data_url("PNG", (2100, 2100)))


def test_orientation_exif_appliquee() -> None:
    # Photo prise « couchée » : 300 × 200 avec l'orientation 6 (rotation de
    # 90°). Moitié gauche rouge, moitié droite bleue ; une fois redressée, le
    # rouge est en haut.
    im = Image.new("RGB", (300, 200), (0, 0, 255))
    im.paste((255, 0, 0), (0, 0, 150, 200))
    e = Image.Exif()
    e[0x0112] = 6
    sortie = io.BytesIO()
    im.save(sortie, format="JPEG", exif=e)
    webp, _ = avatar_service.normaliser(
        "data:image/jpeg;base64," + base64.b64encode(sortie.getvalue()).decode()
    )
    res = Image.open(io.BytesIO(webp)).convert("RGB")
    haut, bas = res.getpixel((128, 20)), res.getpixel((128, 236))
    assert haut[0] > 150 and haut[2] < 100 and bas[2] > 150 and bas[0] < 100


async def test_photo_d_un_profil_prive_reservee_au_titulaire(
    client: AsyncClient, session: AsyncSession
) -> None:
    # Nadia est privée dans le jeu de démo.
    await client.post("/auth/deconnexion")
    r = await client.post(
        "/auth/connexion", json={"email": "nadia@example.org", "mot_de_passe": MDP}
    )
    assert r.status_code == 200
    uid = (await client.get("/auth/session")).json()["id"]
    try:
        assert (
            await client.put("/moi/avatar/image", json={"donnees": _data_url()})
        ).status_code == 200
        assert (
            await client.get(f"/users/{uid}/avatar")
        ).status_code == 200  # titulaire
        await client.post("/auth/deconnexion")
        assert (await client.get(f"/users/{uid}/avatar")).status_code == 404  # anonyme
        p = (await client.get(f"/users/{uid}/profil")).json()
        assert p["prive"] is True and p["avatar"]["image_version"] is None
    finally:
        await client.post(
            "/auth/connexion", json={"email": "nadia@example.org", "mot_de_passe": MDP}
        )
        await client.delete("/moi/avatar")
        await client.post("/auth/deconnexion")


async def test_motif_inconnu_et_anonyme_refuses(client: AsyncClient) -> None:
    await client.post("/auth/deconnexion")
    assert (
        await client.put("/moi/avatar", json={"motif": "masque"})
    ).status_code == 401
    assert (
        await client.put("/moi/avatar/image", json={"donnees": _data_url()})
    ).status_code == 401
    await client.post(
        "/auth/connexion", json={"email": "alexandre@example.org", "mot_de_passe": MDP}
    )
    assert (
        await client.put("/moi/avatar", json={"motif": "licorne"})
    ).status_code == 422


async def test_moderation_par_le_super_admin(
    client: AsyncClient, session: AsyncSession
) -> None:
    margaux = await _id(session, "Margaux")
    url = f"/admin/users/{margaux}/avatar"
    await client.post("/auth/deconnexion")
    await client.post(
        "/auth/connexion", json={"email": "margaux@example.org", "mot_de_passe": MDP}
    )
    try:
        assert (
            await client.put("/moi/avatar/image", json={"donnees": _data_url()})
        ).status_code == 200
        # Un compte ordinaire ne voit pas la route (404).
        assert (
            await client.request("DELETE", url, json={"motif": "essai"})
        ).status_code == 404
        await client.post("/auth/deconnexion")
        await client.post(
            "/auth/connexion",
            json={"email": "alexandre@example.org", "mot_de_passe": MDP},
        )
        assert (
            await client.request("DELETE", url, json={})
        ).status_code == 422  # motif exigé
        r = await client.request("DELETE", url, json={"motif": "Photo signalée"})
        assert r.status_code == 200
        assert (await client.get(f"/users/{margaux}/avatar")).status_code == 404
        # Plus de photo : rien à retirer, rien de journalisé en plus.
        assert (
            await client.request("DELETE", url, json={"motif": "Encore"})
        ).status_code == 404
        n = (
            await session.execute(
                text(
                    "SELECT count(*) FROM admin_action_log WHERE action_code = 'avatar_retire' AND target_id = :u"
                ),
                {"u": margaux},
            )
        ).scalar_one()
        assert n == 1
    finally:
        await session.execute(
            text(
                "DELETE FROM admin_action_log WHERE action_code = 'avatar_retire' AND target_id = :u"
            ),
            {"u": margaux},
        )
        await session.execute(
            text(
                "UPDATE app_user SET avatar = NULL, avatar_version = NULL WHERE id = :u"
            ),
            {"u": margaux},
        )
        await session.execute(
            text("DELETE FROM avatar_image WHERE user_id = :u"), {"u": margaux}
        )
        await session.commit()


async def test_profil_repasse_en_prive_et_suppression(
    client: AsyncClient, session: AsyncSession
) -> None:
    # Margaux est publique : sa photo est visible ; repassée en privé, elle ne
    # l'est plus pour un tiers, même avec l'ETag d'un affichage précédent.
    margaux = await _id(session, "Margaux")
    await client.post("/auth/deconnexion")
    await client.post(
        "/auth/connexion", json={"email": "margaux@example.org", "mot_de_passe": MDP}
    )
    s = (await client.get("/auth/session")).json()
    profil = {
        "display_name": s["display_name"],
        "bio": s["bio"],
        "banniere_genre": s["banniere_genre"],
    }
    try:
        assert (
            await client.put("/moi/avatar/image", json={"donnees": _data_url()})
        ).status_code == 200
        await client.post("/auth/deconnexion")
        vu = await client.get(f"/users/{margaux}/avatar")
        assert (
            vu.status_code == 200 and vu.headers["cache-control"] == "private, no-cache"
        )
        await client.post(
            "/auth/connexion",
            json={"email": "margaux@example.org", "mot_de_passe": MDP},
        )
        await client.put("/moi/profil", json={**profil, "visibilite": "prive"})
        # Le titulaire la voit encore, sans cache disque.
        assert (await client.get(f"/users/{margaux}/avatar")).headers[
            "cache-control"
        ] == "private, no-store"
        await client.post("/auth/deconnexion")
        assert (
            await client.get(
                f"/users/{margaux}/avatar",
                headers={"If-None-Match": vu.headers["etag"]},
            )
        ).status_code == 404
        # Retirer la photo l'efface de la base.
        await client.post(
            "/auth/connexion",
            json={"email": "margaux@example.org", "mot_de_passe": MDP},
        )
        assert (await client.delete("/moi/avatar")).status_code == 200
        n = (
            await session.execute(
                text("SELECT count(*) FROM avatar_image WHERE user_id = :u"),
                {"u": margaux},
            )
        ).scalar_one()
        assert n == 0
    finally:
        await client.post(
            "/auth/connexion",
            json={"email": "margaux@example.org", "mot_de_passe": MDP},
        )
        await client.put("/moi/profil", json={**profil, "visibilite": "public"})
        await client.delete("/moi/avatar")
        await client.post("/auth/deconnexion")


async def test_limite_d_imports_et_taille_de_corps(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    try:
        for _ in range(avatar_service.IMPORTS_MAX):
            assert (
                await client_connecte.put(
                    "/moi/avatar/image", json={"donnees": _data_url("PNG", (20, 20))}
                )
            ).status_code == 200
        r = await client_connecte.put(
            "/moi/avatar/image", json={"donnees": _data_url("PNG", (20, 20))}
        )
        assert r.status_code == 429
        # Corps au-delà de 64 Ko ailleurs que sur l'import : refusé avant lecture.
        assert (
            await client_connecte.put("/moi/reglages", json={"x": "a" * 70_000})
        ).status_code == 413
        # Au-delà de 3 Mo sur l'import.
        assert (
            await client_connecte.put(
                "/moi/avatar/image", json={"donnees": "a" * 3_200_000}
            )
        ).status_code == 413
    finally:
        await _restaurer(client_connecte, session)
