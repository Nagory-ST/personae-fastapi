"""Lot U2 — bannière importée : réencodage 3:1, visibilité, suppression, modération.

Chaque test remet l'état d'origine : l'empreinte du seed le vérifie.
"""

from __future__ import annotations

import io

import pytest
from httpx import AsyncClient
from PIL import Image
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import avatar as avatar_service
from tests.test_lot_u import MDP, _data_url, _id

pytestmark = pytest.mark.integration


@pytest.fixture(autouse=True)
def _compteur_vide():
    avatar_service._imports.clear()
    yield
    avatar_service._imports.clear()


async def test_banniere_reencodee_en_3_1_sans_metadonnees(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    uid = (await client_connecte.get("/auth/session")).json()["id"]
    try:
        r = await client_connecte.put(
            "/moi/banniere/image",
            json={"donnees": _data_url("JPEG", (1200, 900), exif=True)},
        )
        assert r.status_code == 200, r.text
        version = r.json()["banniere_version"]
        assert version and len(version) == 16
        # Le genre et l'avatar ne bougent pas.
        assert r.json()["banniere_genre"] == "science-fiction"
        assert (await client_connecte.get(f"/users/{uid}/profil")).json()[
            "banniere_version"
        ] == version
        img = await client_connecte.get(f"/users/{uid}/banniere")
        assert img.status_code == 200 and img.headers["content-type"] == "image/webp"
        im = Image.open(io.BytesIO(img.content))
        assert im.size == (1500, 500)
        assert not im.getexif() and b"Appareil-Secret" not in img.content
        # Retirer : retour à la bannière dessinée, ligne effacée.
        r = await client_connecte.delete("/moi/banniere/image")
        assert r.json()["banniere_version"] is None
        assert (await client_connecte.get(f"/users/{uid}/banniere")).status_code == 404
        n = (
            await session.execute(
                text("SELECT count(*) FROM banniere_image WHERE user_id = :u"),
                {"u": uid},
            )
        ).scalar_one()
        assert n == 0
    finally:
        await client_connecte.delete("/moi/banniere/image")


async def test_banniere_d_un_profil_prive_reservee_au_titulaire(
    client: AsyncClient,
) -> None:
    await client.post("/auth/deconnexion")
    await client.post(
        "/auth/connexion", json={"email": "nadia@example.org", "mot_de_passe": MDP}
    )
    uid = (await client.get("/auth/session")).json()["id"]
    try:
        assert (
            await client.put("/moi/banniere/image", json={"donnees": _data_url()})
        ).status_code == 200
        ok = await client.get(f"/users/{uid}/banniere")
        assert (
            ok.status_code == 200 and ok.headers["cache-control"] == "private, no-store"
        )
        await client.post("/auth/deconnexion")
        assert (await client.get(f"/users/{uid}/banniere")).status_code == 404
        assert (await client.get(f"/users/{uid}/profil")).json()[
            "banniere_version"
        ] is None
    finally:
        await client.post(
            "/auth/connexion", json={"email": "nadia@example.org", "mot_de_passe": MDP}
        )
        await client.delete("/moi/banniere/image")
        await client.post("/auth/deconnexion")


async def test_banniere_refus_et_compteur_partage(client_connecte: AsyncClient) -> None:
    svg = "data:image/svg+xml;base64,PHN2Zy8+"
    assert (
        await client_connecte.put("/moi/banniere/image", json={"donnees": svg})
    ).status_code == 422
    # Compteur commun avec la photo : 20 TENTATIVES, toutes images confondues
    # (l'essai refusé ci-dessus compte).
    try:
        for i in range(avatar_service.IMPORTS_MAX - 1):
            route = "/moi/avatar/image" if i % 2 else "/moi/banniere/image"
            assert (
                await client_connecte.put(
                    route, json={"donnees": _data_url("PNG", (30, 30))}
                )
            ).status_code == 200
        assert (
            await client_connecte.put(
                "/moi/banniere/image", json={"donnees": _data_url("PNG", (30, 30))}
            )
        ).status_code == 429
        assert (
            await client_connecte.put(
                "/moi/banniere/image", json={"donnees": "a" * 3_200_000}
            )
        ).status_code == 413
    finally:
        await client_connecte.delete("/moi/banniere/image")
        await client_connecte.put("/moi/avatar", json={"motif": "masque"})


async def test_moderation_banniere(client: AsyncClient, session: AsyncSession) -> None:
    margaux = await _id(session, "Margaux")
    url = f"/admin/users/{margaux}/banniere"
    await client.post("/auth/deconnexion")
    await client.post(
        "/auth/connexion", json={"email": "margaux@example.org", "mot_de_passe": MDP}
    )
    try:
        assert (
            await client.put("/moi/banniere/image", json={"donnees": _data_url()})
        ).status_code == 200
        assert (
            await client.request("DELETE", url, json={"motif": "essai"})
        ).status_code == 404
        await client.post("/auth/deconnexion")
        await client.post(
            "/auth/connexion",
            json={"email": "alexandre@example.org", "mot_de_passe": MDP},
        )
        assert (
            await client.request("DELETE", url, json={"motif": "Bannière signalée"})
        ).status_code == 200
        assert (await client.get(f"/users/{margaux}/banniere")).status_code == 404
        assert (
            await client.request("DELETE", url, json={"motif": "Encore"})
        ).status_code == 404
    finally:
        await session.execute(
            text(
                "DELETE FROM admin_action_log WHERE action_code = 'banniere_retiree' AND target_id = :u"
            ),
            {"u": margaux},
        )
        await session.execute(
            text("UPDATE app_user SET banniere_version = NULL WHERE id = :u"),
            {"u": margaux},
        )
        await session.execute(
            text("DELETE FROM banniere_image WHERE user_id = :u"), {"u": margaux}
        )
        await session.commit()


def _moitiés(taille: tuple[int, int]) -> str:
    """Image non uniforme : moitié gauche rouge, droite bleue, bande verte de
    10 % sur chaque bord — un mauvais centrage changerait les couleurs."""
    import base64

    from PIL import ImageDraw

    im = Image.new("RGB", taille, (0, 0, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, taille[0] // 2, taille[1]], fill=(255, 0, 0))
    bord = taille[0] // 10
    d.rectangle([0, 0, bord, taille[1]], fill=(0, 255, 0))
    d.rectangle([taille[0] - bord, 0, taille[0], taille[1]], fill=(0, 255, 0))
    sortie = io.BytesIO()
    im.save(sortie, format="PNG")
    return "data:image/png;base64," + base64.b64encode(sortie.getvalue()).decode()


def test_recadrage_centre_carre_et_3_1() -> None:
    # 1000 × 200 : le carré central (400..600) ne touche ni les bords verts ni
    # une seule moitié ; la bannière 3:1 (200..800) non plus.
    for sortie_px in ((256, 256), avatar_service.BANNIERE):
        webp, _ = avatar_service.normaliser(_moitiés((1000, 200)), sortie_px)
        im = Image.open(io.BytesIO(webp)).convert("RGB")
        assert im.size == sortie_px
        w, h = sortie_px
        gauche, droite = (
            im.getpixel((w // 8, h // 2)),
            im.getpixel((w - w // 8, h // 2)),
        )
        assert gauche[0] > 150 and gauche[1] < 100, gauche  # rouge, pas de vert de bord
        assert droite[2] > 150 and droite[1] < 100, droite  # bleu


def test_image_trop_petite_refusee() -> None:
    with pytest.raises(avatar_service.ImageRefusee):
        avatar_service.normaliser(_data_url("PNG", (1, 1)), avatar_service.BANNIERE)


async def test_banniere_privee_refusee_a_un_autre_compte(client: AsyncClient) -> None:
    await client.post("/auth/deconnexion")
    await client.post(
        "/auth/connexion", json={"email": "nadia@example.org", "mot_de_passe": MDP}
    )
    uid = (await client.get("/auth/session")).json()["id"]
    try:
        assert (
            await client.put("/moi/banniere/image", json={"donnees": _data_url()})
        ).status_code == 200
        await client.post("/auth/deconnexion")
        await client.post(
            "/auth/connexion",
            json={"email": "alexandre@example.org", "mot_de_passe": MDP},
        )
        assert (await client.get(f"/users/{uid}/banniere")).status_code == 404
    finally:
        await client.post("/auth/deconnexion")
        await client.post(
            "/auth/connexion", json={"email": "nadia@example.org", "mot_de_passe": MDP}
        )
        await client.delete("/moi/banniere/image")
        await client.post("/auth/deconnexion")
