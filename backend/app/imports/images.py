"""Inventaire des images libres : quelles œuvres du catalogue en ont une ?

Ne modifie rien en base. Écrit ``import/images/`` : une vignette par image gardée et
``inventaire.csv``, à relire avant tout affichage. Une image attachée à une œuvre peut
montrer autre chose qu'elle (son auteur, une plaque, un concert) : un humain choisit.
"""

from __future__ import annotations

import asyncio
import csv
import html
import os
import re
from collections import Counter
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.config import ReglagesBase
from app.db import creer_moteur
from app.imports.catalogue import DOSSIER, cellule
from app.imports.wikimedia import WIKIDATA, ApiIndisponible, QuotaAtteint, Wikimedia
from app.models import ExternalRef, Work

COMMONS = "https://commons.wikimedia.org/w/api.php"
# Image, affiche. Rien d'autre n'est lu, et rien de l'entité n'est écrit.
PROPRIETES = ("P3383", "P18")
LARGEUR = 500
FORMATS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
# Domaine public, CC0, CC BY, CC BY-SA. Ni « NC », ni « ND », ni licence inconnue.
LIBRE = re.compile(r"(pd|cc0|cc-by(-sa)?-\d.*|cc-by(-sa)?)(\b.*)?")


def libre(licence: str) -> bool:
    l_ = licence.lower().strip()
    return bool(LIBRE.fullmatch(l_)) and not re.search(r"(^|-)(nc|nd)(-|$)", l_)


def _texte(meta: dict, cle: str) -> str:
    brut = str((meta.get(cle) or {}).get("value", ""))
    net = html.unescape(re.sub(r"<[^>]+>", " ", brut))
    return " ".join("".join(c if c.isprintable() else " " for c in net).split())[:200]


async def fichiers_de(api: Wikimedia, qids: list[str]) -> dict[str, str]:
    """Œuvre → nom de fichier Commons, l'affiche avant l'image."""
    trouves: dict[str, str] = {}
    for i in range(0, len(qids), 50):
        r = await api.lire(
            WIKIDATA,
            garder=False,
            brut=True,
            action="wbgetentities",
            ids="|".join(qids[i : i + 50]),
            props="claims",
        )
        for demande, e in r.get("entities", {}).items():
            claims = e.get("claims") or {}
            for p in PROPRIETES:
                noms = [
                    x["mainsnak"]["datavalue"]["value"]
                    for x in claims.get(p, [])
                    if x.get("rank") != "deprecated"
                    and x["mainsnak"].get("snaktype") == "value"
                ]
                if noms:
                    trouves.setdefault(demande, noms[0])
    return trouves


async def details(api: Wikimedia, noms: list[str]) -> dict[str, dict]:
    recus: dict[str, dict] = {}
    for i in range(0, len(noms), 25):
        lot = [f"File:{x}" for x in noms[i : i + 25]]
        r = await api.lire(
            COMMONS,
            action="query",
            prop="imageinfo",
            iiprop="url|size|mime|extmetadata",
            iiextmetadatafilter="License|LicenseShortName|LicenseUrl|Artist|Restrictions",
            iiurlwidth=LARGEUR,
            titles="|".join(lot),
        )
        q = r.get("query", {})
        origine = {x["to"]: x["from"] for x in q.get("normalized", [])}
        for p in q.get("pages", []):
            if p.get("imageinfo"):
                nom = origine.get(p["title"], p["title"]).removeprefix("File:")
                recus[nom] = p["imageinfo"][0]
    return recus


async def inventorier(api: Wikimedia, oeuvres: list[tuple], sortie: Path) -> Counter:
    """``oeuvres`` : (qid, slug, titre, type)."""
    sortie.mkdir(parents=True, exist_ok=True)
    fichiers = await fichiers_de(api, [x[0] for x in oeuvres])
    print(f"{len(fichiers)} œuvres ont une image sur Wikidata", flush=True)
    infos = await details(api, sorted(set(fichiers.values())))
    bilan: Counter = Counter()
    with (sortie / "inventaire.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(
            ["état", "type", "œuvre", "slug", "vignette", "licence", "auteur"]
            + ["restrictions", "largeur", "hauteur", "page"]
        )
        for qid, slug, titre, type_ in oeuvres:
            nom = fichiers.get(qid)
            i = infos.get(nom or "")
            meta = (i or {}).get("extmetadata") or {}
            etat, vignette = "gardée", ""
            if not nom:
                etat = "sans image"
            elif not i:
                etat = "introuvable"
            elif not libre(_texte(meta, "License")):
                etat = "licence écartée"
            elif i.get("mime") not in FORMATS:
                etat = "format écarté"
            else:
                vignette = f"{slug[:120]}.{FORMATS[i['mime']]}"
                if not (sortie / vignette).exists():
                    try:
                        octets = await api.image(i.get("thumburl") or i["url"])
                        (sortie / vignette).write_bytes(octets)
                    except ApiIndisponible as e:
                        etat, vignette = f"échec : {e}", ""
            bilan[etat] += 1
            w.writerow(
                cellule(v)
                for v in (etat, type_, titre, slug, vignette)
                + tuple(
                    _texte(meta, c)
                    for c in ("LicenseShortName", "Artist", "Restrictions")
                )
                + tuple((i or {}).get(c, "") for c in ("width", "height"))
                + ((i or {}).get("descriptionurl", ""),)
            )
    return bilan


async def _principal() -> None:
    contact = os.environ.get("IMPORT_CONTACT", "").strip()
    if "@" not in contact and "://" not in contact:
        raise SystemExit("IMPORT_CONTACT : une adresse e-mail ou un site.")
    moteur = creer_moteur(ReglagesBase())
    try:
        async with async_sessionmaker(moteur)() as session:
            oeuvres = (
                await session.execute(
                    select(
                        ExternalRef.external_id,
                        Work.slug,
                        Work.title,
                        Work.work_type_code,
                    )
                    .join(Work, Work.id == ExternalRef.work_id)
                    .where(
                        ExternalRef.source_code == "wikidata", Work.deleted_at.is_(None)
                    )
                    .order_by(Work.work_type_code, Work.title)
                )
            ).all()
    finally:
        await moteur.dispose()
    async with Wikimedia(contact) as api:
        try:
            bilan = await inventorier(
                api, [tuple(x) for x in oeuvres], DOSSIER / "images"
            )
        except (QuotaAtteint, ApiIndisponible) as e:
            raise SystemExit(f"Arrêt : {e}. Relancez plus tard.") from None
    for etat, n in bilan.most_common():
        print(f"  {n:4} {etat}")
    print("Inventaire : import/images/inventaire.csv")


if __name__ == "__main__":
    asyncio.run(_principal())
