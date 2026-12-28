"""« Annuler » fidèle : un instantané SIGNÉ de la ligne avant l'action.

Constat du 17/12 (trouvé par l'empreinte du jeu de données) : défaire un
retrait en recréant la ligne donnait une ligne NEUVE — autre identifiant,
date du jour, coups de cœur perdus. L'avis de 2026 réapparaissait daté
d'aujourd'hui, en tête du fil des abonnés.

Ici, l'action renvoie un jeton qui porte la ligne telle qu'elle était, toutes
colonnes comprises. Il est signé : le navigateur le rend tel quel et ne peut
pas le modifier (sinon un avis retiré par la modération se « restaurerait »
publié). Il expire vite et ne vaut que pour le compte qui l'a reçu.

Il ne peut PAS servir de jeton de session : audience distincte, pas de `sub`
(`lire_jeton` le rejette — vérifié par un test).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models import CollectionEntry, Review, Work
from app.services.badges import noter_qualification

AUDIENCE = "personae:annulation"
DUREE = timedelta(minutes=15)
MODELES = {"avis": Review, "collection": CollectionEntry}


def _serialiser(valeur: Any) -> Any:
    if isinstance(valeur, uuid.UUID | Decimal):
        return str(valeur)
    if isinstance(valeur, datetime):
        return valeur.isoformat()
    return valeur


def _relire(colonne, valeur: Any) -> Any:
    if valeur is None:
        return None
    type_python = colonne.type.python_type
    if type_python is uuid.UUID:
        return uuid.UUID(valeur)
    if type_python is datetime:
        return datetime.fromisoformat(valeur)
    if type_python is Decimal:
        return Decimal(valeur)
    return valeur


def creer(objet: str, ligne: CollectionEntry | Review, settings: Settings) -> str:
    maintenant = datetime.now(UTC)
    charge = {
        "aud": AUDIENCE,
        "objet": objet,
        "utilisateur": str(ligne.user_id),
        "ligne": {
            c.key: _serialiser(getattr(ligne, c.key)) for c in ligne.__table__.columns
        },
        "iat": maintenant,
        "exp": maintenant + DUREE,
    }
    return jwt.encode(
        charge, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm
    )


class JetonInvalide(Exception):
    pass


async def restaurer(
    session: AsyncSession, jeton: str, utilisateur_id: uuid.UUID, settings: Settings
) -> str:
    """Remet la ligne À L'IDENTIQUE. Renvoie l'objet restauré (« avis »…)."""
    try:
        charge = jwt.decode(
            jeton,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            audience=AUDIENCE,
        )
        modele = MODELES[charge["objet"]]
        if charge["utilisateur"] != str(utilisateur_id):
            raise JetonInvalide
        donnees = charge["ligne"]
    except (jwt.PyJWTError, KeyError, TypeError) as erreur:
        raise JetonInvalide from erreur

    colonnes = {c.key: c for c in modele.__table__.columns}
    valeurs = {
        cle: _relire(colonnes[cle], v) for cle, v in donnees.items() if cle in colonnes
    }
    if valeurs.get("user_id") != utilisateur_id:
        raise JetonInvalide

    # AD2 : l'œuvre a pu partir à la corbeille entre-temps.
    if await session.get(Work, valeurs["work_id"], populate_existing=True) is None:
        raise JetonInvalide

    # Ce qui occupe la place aujourd'hui (même compte, même œuvre) est
    # remplacé : « Annuler » ramène l'état d'avant, quel que soit l'entre-deux.
    actuelle = (
        await session.execute(
            select(modele)
            .where(
                modele.user_id == utilisateur_id, modele.work_id == valeurs["work_id"]
            )
            .with_for_update()
        )
    ).scalar_one_or_none()
    if isinstance(actuelle, Review) and actuelle.status != "publie":
        # Retiré par la modération depuis : un jeton d'avant le retrait ne le
        # republie pas.
        raise JetonInvalide
    if actuelle is not None and actuelle.id != valeurs["id"]:
        await session.delete(actuelle)
        await session.flush()
        actuelle = None
    if actuelle is None:
        session.add(modele(**valeurs))
    else:
        for cle, valeur in valeurs.items():
            setattr(actuelle, cle, valeur)
    await session.flush()
    # Une restauration peut rendre une œuvre qualifiante (lot K) : sans effet si
    # elle avait déjà qualifié, la première date est conservée.
    await noter_qualification(session, utilisateur_id, valeurs["work_id"])
    await session.commit()
    return charge["objet"]
