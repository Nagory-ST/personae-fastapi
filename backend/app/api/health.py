"""Sonde de santé.

P-HTTP : un code 200 n'est pas une preuve de service. Cette route **touche
réellement la base** et renvoie un corps porteur d'un marqueur de contenu,
pour qu'une sonde puisse vérifier code + taille + marqueur.
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core.schema import revision_attendue
from app.db import get_session

router = APIRouter(tags=["exploitation"])


@router.get("/config")
async def configuration_publique(
    settings: Settings = Depends(get_settings),
) -> dict:
    """Ce que le front a besoin de savoir sur le mode courant. Public.

    Une seule source de vérité : le backend. Le front s'y adapte à l'exécution
    au lieu d'embarquer le mode au build — changer de mode ne demande donc
    jamais de reconstruire l'image du front. Rien de sensible ici : le mode et
    deux booléens d'affichage.
    """
    return {
        "mode": settings.environment.value,
        "inscription_ouverte": settings.inscription_ouverte,
        # L'aide de connexion (comptes fictifs et mot de passe commun) n'a de
        # sens que sur la boucle locale. Exposée, elle offrirait un accès
        # authentifié à n'importe qui.
        "aide_connexion_affichee": not settings.is_exposed,
    }


@router.get("/health")
async def health(
    response: Response,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    """État réel du service.

    Renvoie 503 si la base est injoignable : un service qui ne peut rien
    servir ne doit pas répondre 200. C'est la différence entre « le process
    est vivant » et « le service fonctionne ».
    """
    database_ok = False
    schema = "inconnu"
    try:
        result = await session.execute(text("SELECT 1"))
        database_ok = result.scalar_one() == 1
    except Exception:  # noqa: BLE001 — l'exception exacte n'est pas exposée
        database_ok = False

    if database_ok:
        # Défaut A : une base vide répondait « up ». La révision en base doit
        # être celle du code, sinon le service n'est pas utilisable.
        try:
            en_base = (
                await session.execute(text("SELECT version_num FROM alembic_version"))
            ).scalar_one_or_none()
        except Exception:  # noqa: BLE001 — table absente : base jamais migrée
            await session.rollback()
            en_base = None
        if en_base is None:
            schema = "absent"
        elif en_base == revision_attendue():
            schema = "a_jour"
        else:
            schema = "en_retard"

    sain = database_ok and schema == "a_jour"
    if not sain:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        # Marqueur de contenu : ce que la sonde cherche dans le corps.
        "service": "personae-api",
        "status": "ok" if sain else "degraded",
        "database": "up" if database_ok else "down",
        "schema": schema,
        "environment": settings.environment.value,
        "import_mode": settings.import_mode.value,
        # Confirme à l'écran que la démo ne peut pas sortir sur le réseau.
        "offline": settings.is_offline,
    }
