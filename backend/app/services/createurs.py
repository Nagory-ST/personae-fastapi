"""Créateurs référencés : les règles communes à Personae et à la console.

Une page est en ligne si une version a été validée par deux fondateurs, si le
membre maintient son accord et si son compte est actif. Tout se calcule à la
lecture : retirer son accord, désactiver le compte ou révoquer la fiche agit
aussitôt, partout.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import uuid
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppUser, CreateurDemande, FicheCreateur, UserConsent

ACCORDS_REQUIS = 2
DUREE_CODE = timedelta(days=30)
ACCORD_MEMBRE = "page_createur"
# Texte de l'accord : provisoire, à remplacer par celui du lot H (juriste).
VERSION_ACCORD = "provisoire-2026-12"
_HOTE = re.compile(
    r"(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]"
)


def lien_sur(v: str) -> str:
    """Une adresse `https` lisible : ni identifiants, ni port, ni adresse IP. Le
    domaine est écrit en ASCII, pour qu'un sosie en lettres d'un autre alphabet se
    voie. Le serveur n'ouvre JAMAIS ce lien."""
    v = v.strip()
    if any(c.isspace() or not c.isprintable() for c in v) or "\\" in v:
        raise ValueError("Ce lien contient un caractère interdit.")
    try:
        parties = urlsplit(v)
        hote = (parties.hostname or "").encode("idna").decode().lower()
        port = parties.port
    except (ValueError, UnicodeError):
        raise ValueError("Ce lien n’est pas valide.") from None
    if parties.scheme != "https":
        raise ValueError("Le lien doit commencer par https://.")
    if "@" in parties.netloc or port is not None or not _HOTE.fullmatch(hote):
        raise ValueError("Ce lien n’est pas valide.")
    return parties._replace(scheme="https", netloc=hote).geturl()


def nouveau_code() -> dict:
    return {
        "code": f"personae-{secrets.token_hex(8)}",
        "code_expire": datetime.now(UTC) + DUREE_CODE,
    }


async def verrouiller(session: AsyncSession, compte: uuid.UUID) -> None:
    """Le membre qui modifie sa demande et le fondateur qui l'approuve passent l'un
    après l'autre. Verrou consultatif : aucune des deux API ne peut écrire la table
    de l'autre, donc aucune ne peut en verrouiller les lignes."""
    await session.execute(
        select(
            func.pg_advisory_xact_lock(func.hashtextextended(f"createur:{compte}", 0))
        )
    )


def empreinte(d: CreateurDemande) -> str:
    """Ce qu'un accord approuve. La date de création en fait partie : une demande
    retirée puis refaite à l'identique repart de zéro."""
    brut = json.dumps(
        [
            d.created_at.isoformat(),
            d.nom,
            d.texte,
            d.lien,
            sorted(d.domaines),
            d.message,
        ],
        ensure_ascii=False,
    )
    return hashlib.sha256(brut.encode()).hexdigest()[:32]


def a_jour(d: CreateurDemande, f: FicheCreateur | None) -> bool:
    """La version en ligne est exactement la demande."""
    return bool(
        f
        and f.validee_le
        and f.empreinte_validee == empreinte(d)
        and f.person_id == f.person_id_validee
    )


def etat(d: CreateurDemande, f: FicheCreateur | None, accords: Iterable[str]) -> str:
    """`accords` : les empreintes approuvées. Un accord donné à une version modifiée
    depuis ne compte plus."""
    lue = empreinte(d)
    if a_jour(d, f):
        return "validee"
    if f and f.decision and f.decision_empreinte == lue:
        return f.decision
    return "second_accord" if lue in accords else "demandee"


def en_ligne():
    """Condition SQL, à employer avec AppUser et FicheCreateur joints."""
    # Colonne nommée : la console n'a pas le droit de lire toute la table.
    accord = select(UserConsent.user_id).where(
        UserConsent.user_id == FicheCreateur.user_id,
        UserConsent.purpose == ACCORD_MEMBRE,
        UserConsent.revoked_at.is_(None),
        # Donné AVANT la validation : refaire une demande après avoir retiré sa page
        # ne remet pas l'ancienne en ligne.
        UserConsent.granted_at <= FicheCreateur.validee_le,
    )
    return (
        FicheCreateur.validee_le.is_not(None)
        & AppUser.is_active.is_(True)
        & accord.exists()
    )


async def visible(session: AsyncSession, compte: uuid.UUID) -> bool:
    return bool(
        await session.scalar(
            select(FicheCreateur.user_id)
            .join(AppUser, AppUser.id == FicheCreateur.user_id)
            .where(FicheCreateur.user_id == compte, en_ligne())
        )
    )


async def liberer(session: AsyncSession, *personnes: uuid.UUID) -> None:
    """Une demande retirée sans avoir jamais été validée ne retient personne."""
    await session.execute(
        update(FicheCreateur)
        .where(
            FicheCreateur.person_id.in_(personnes),
            FicheCreateur.user_id.not_in(select(CreateurDemande.user_id)),
        )
        .values(person_id=FicheCreateur.person_id_validee)
        .execution_options(synchronize_session=False)
    )


async def adresses_publiques(
    session: AsyncSession, comptes: Iterable[uuid.UUID]
) -> dict[uuid.UUID, str]:
    """Compte → adresse de sa page, pour les seuls profils PUBLICS (décision 4) : un
    profil privé ne doit être relié à aucune page. Une requête par liste."""
    comptes = set(comptes)
    if not comptes:
        return {}
    lignes = await session.execute(
        select(AppUser.id, FicheCreateur.adresse)
        .join(FicheCreateur, FicheCreateur.user_id == AppUser.id)
        .where(AppUser.id.in_(comptes), AppUser.visibilite == "public", en_ligne())
    )
    return dict(lignes.all())
