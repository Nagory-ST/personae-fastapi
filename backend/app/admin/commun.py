"""Ce que partagent les écrans du catalogue de la console."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from datetime import date, datetime
from typing import Annotated

from fastapi import HTTPException, Path
from pydantic import AfterValidator, BaseModel, BeforeValidator, Field
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import Entree, texte_sain
from app.models import AdminAccount, AdminActionLog


def conflit(
    suite: str = "Rechargez-la pour voir la dernière version.",
) -> HTTPException:
    # Neuve à chaque refus : relancer la même exception allonge sa trace sans fin.
    return HTTPException(
        status_code=409,
        detail=f"Cette fiche a changé pendant votre saisie. {suite}",
    )


def _jour(v):
    # « 0000-01-01 » fait lever Python hors de la validation : 500 au lieu de 422.
    if isinstance(v, str) and not re.fullmatch(r"(19|20|21)\d\d-\d\d-\d\d", v):
        raise ValueError("Cette date est invalide.")
    return v


Texte = AfterValidator(texte_sain)
Jour = Annotated[date, BeforeValidator(_jour)]
Code = Annotated[str, Path(pattern=r"^[a-z0-9-]{1,60}$")]


class EmpreinteIn(Entree):
    empreinte: str = Field(max_length=32)


def une_ligne(v: str | None) -> str | None:
    """Un nom ou un titre : une ligne, sans caractère invisible (espace de largeur
    nulle, inversion du sens d'écriture). Les liants ZWJ et ZWNJ restent : des
    écritures et des émojis en dépendent."""
    if not v:
        return None
    liants = "\u200c\u200d"
    propre = "".join(c for c in v if unicodedata.category(c) != "Cf" or c in liants)
    propre = " ".join(propre.split())
    return propre if propre.strip(liants + " ") else None


class HistoriqueOut(BaseModel):
    moment: datetime
    acteur: str
    action: str
    detail: str | None


def empreinte(*valeurs) -> str:
    """Résume ce que l'admin a lu à l'écran. Recalculée sous verrou avant
    d'écrire : si elle diffère, quelqu'un d'autre a enregistré entre-temps."""
    brut = json.dumps(valeurs, default=str, ensure_ascii=False)
    return hashlib.sha256(brut.encode()).hexdigest()[:32]


def echapper(terme: str) -> str:
    return re.sub(r"([\\%_])", r"\\\1", terme)


async def historique(
    session: AsyncSession, genre: str, cible, *aussi
) -> list[HistoriqueOut]:
    """Les dix dernières actions sur `cible`, et celles que `aussi` y rattache."""
    r = await session.execute(
        select(AdminActionLog, AdminAccount.nom)
        .outerjoin(AdminAccount, AdminAccount.id == AdminActionLog.actor_id)
        .where(
            or_(
                and_(
                    AdminActionLog.target_type == genre,
                    AdminActionLog.target_id == cible,
                ),
                *aussi,
            )
        )
        .order_by(AdminActionLog.created_at.desc(), AdminActionLog.id)
        .limit(10)
    )
    return [
        HistoriqueOut(
            moment=a.created_at,
            acteur=nom or "Automatique",
            action=a.action_code,
            detail=a.motive,
        )
        for a, nom in r
    ]
