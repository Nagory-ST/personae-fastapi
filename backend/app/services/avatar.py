"""Avatar du compte (lot U, 18/12/2026).

Deux sources :
- un MOTIF dessiné par Personae (aucune donnée personnelle), choisi ou tiré de
  l'identifiant quand le compte n'a rien choisi ;
- une PHOTO importée. Le serveur ne garde jamais le fichier reçu : il le
  décode, le redresse (orientation EXIF), le recadre au centre, le réduit à
  256 × 256 et le réencode en WebP SANS métadonnées (lieu, appareil, date).
  Seuls PNG, JPEG et WebP sont acceptés ; SVG et GIF sont refusés (script,
  animation). Une image démesurée est refusée avant décodage.

Visibilité : la photo suit le profil. Un profil privé ne la montre qu'à son
titulaire ; les autres voient le motif par défaut, qui ne dit rien de lui.
"""

from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import io
import re
import time
import uuid
import warnings
from collections import defaultdict, deque

from PIL import Image, ImageOps
from starlette.concurrency import run_in_threadpool

from app.models import AppUser

# Codes des motifs ; le dessin est côté front (components/Avatar.tsx).
MOTIFS = (
    "masque",
    "bobine",
    "plume",
    "vinyle",
    "clap",
    "loupe",
    "lune",
    "coeur",
    "casque",
    "camera",
)

TAILLE = 256
# Le front envoie au plus 512 px (photo) ou 1500 × 500 (bannière) : les bornes visent ce qu'il envoie
# vraiment, pas la limite de Pillow (audit U : 6300² = +450 Mo de mémoire).
OCTETS_MAX = 2 * 1024 * 1024  # fichier décodé
PIXELS_MAX = 2048 * 2048  # au-delà, refus avant décodage
FORMATS = {"PNG", "JPEG", "WEBP"}
_DATA_URL = re.compile(r"data:image/(png|jpeg|webp);base64,([A-Za-z0-9+/=\s]+)")
FOND = (28, 37, 65)  # --p-dark, sous une image transparente

# Limite d'imports par compte (mémoire du processus, un seul worker : voir
# core/limites.py). Assez pour essayer plusieurs photos, pas pour saturer.
IMPORTS_MAX = 20
FENETRE = 60 * 60
_imports: dict[uuid.UUID, deque[float]] = defaultdict(deque)


class ImageRefusee(ValueError):
    """Image illisible, d'un format refusé ou trop grande. Le message est montré."""


def motif_par_defaut(user_id: uuid.UUID) -> str:
    return MOTIFS[user_id.int % len(MOTIFS)]


def vue_avatar(utilisateur: AppUser, *, visible: bool) -> dict:
    """Ce que l'interface affiche. `visible` = le profil est lisible par qui regarde."""
    defaut = motif_par_defaut(utilisateur.id)
    if not visible:
        return {"motif": defaut, "image_version": None}
    if utilisateur.avatar == "image" and utilisateur.avatar_version:
        return {"motif": defaut, "image_version": utilisateur.avatar_version}
    if utilisateur.avatar in MOTIFS:
        return {"motif": utilisateur.avatar, "image_version": None}
    return {"motif": defaut, "image_version": None}


def import_permis(user_id: uuid.UUID, maintenant: float | None = None) -> bool:
    maintenant = time.monotonic() if maintenant is None else maintenant
    file = _imports[user_id]
    while file and maintenant - file[0] > FENETRE:
        file.popleft()
    if len(file) >= IMPORTS_MAX:
        return False
    file.append(maintenant)
    return True


# Lot U2 : bannière importée, 3:1, même chaîne de réencodage.
BANNIERE = (1500, 500)


def normaliser(
    data_url: str, sortie_px: tuple[int, int] = (TAILLE, TAILLE)
) -> tuple[bytes, str]:
    """Image reçue (data URL) → (WebP aux dimensions `sortie_px`, recadré au
    centre à leur proportion, sans métadonnées ; empreinte)."""
    m = _DATA_URL.fullmatch(data_url.strip())
    if not m:
        raise ImageRefusee("Format refusé : importez une image PNG, JPEG ou WebP.")
    try:
        brut = base64.b64decode(re.sub(r"\s", "", m[2]), validate=True)
    except (binascii.Error, ValueError) as e:
        raise ImageRefusee("Image illisible.") from e
    if len(brut) > OCTETS_MAX:
        raise ImageRefusee("Image trop lourde (2 Mo au plus).")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            # `formats=` : seuls ces décodeurs sont essayés (surface réduite).
            with Image.open(io.BytesIO(brut), formats=sorted(FORMATS)) as im:
                # Le format réel, lu dans le fichier : l'en-tête annoncé ne compte pas.
                if im.format not in FORMATS:
                    raise ImageRefusee(
                        "Format refusé : importez une image PNG, JPEG ou WebP."
                    )
                if im.width * im.height > PIXELS_MAX:
                    raise ImageRefusee("Image trop grande.")
                im = ImageOps.exif_transpose(im)
                if im.mode in ("RGBA", "LA", "P"):
                    im = im.convert("RGBA")
                    fond = Image.new("RGBA", im.size, (*FOND, 255))
                    im = Image.alpha_composite(fond, im)
                im = im.convert("RGB")
                # Plus grand rectangle centré à la proportion voulue.
                ratio = sortie_px[0] / sortie_px[1]
                larg = min(im.width, round(im.height * ratio))
                haut_px = min(im.height, round(larg / ratio))
                if larg < 3 or haut_px < 1:
                    raise ImageRefusee("Image trop petite.")
                gauche = (im.width - larg) // 2
                haut = (im.height - haut_px) // 2
                im = im.crop((gauche, haut, gauche + larg, haut + haut_px))
                im = im.resize(sortie_px, Image.Resampling.LANCZOS)
                sortie = io.BytesIO()
                # Aucun `exif=` ni `icc_profile=` passé : le WebP produit n'en a pas.
                im.save(sortie, format="WEBP", quality=82, method=6)
    except ImageRefusee:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as e:
        raise ImageRefusee("Image trop grande.") from e
    except (OSError, SyntaxError, ValueError) as e:
        raise ImageRefusee("Image illisible.") from e
    webp = sortie.getvalue()
    return webp, hashlib.sha256(webp).hexdigest()[:16]


# Un décodage à la fois, hors de la boucle d'événements : Pillow est
# synchrone, et l'appeler dans un `async def` bloquerait toute l'API.
_un_a_la_fois = asyncio.Semaphore(1)


async def normaliser_async(
    data_url: str, sortie_px: tuple[int, int] = (TAILLE, TAILLE)
) -> tuple[bytes, str]:
    async with _un_a_la_fois:
        return await run_in_threadpool(normaliser, data_url, sortie_px)
