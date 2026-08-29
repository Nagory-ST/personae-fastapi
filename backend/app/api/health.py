"""Sonde de santé.

P-HTTP : un code 200 n'est pas une preuve de service. Cette route **touche
réellement la base** et renvoie un corps porteur d'un marqueur de contenu,
pour qu'une sonde puisse vérifier code + taille + marqueur.
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.db import get_session

router = APIRouter(tags=["exploitation"])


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
    try:
        result = await session.execute(text("SELECT 1"))
        database_ok = result.scalar_one() == 1
    except Exception:  # noqa: BLE001 — l'exception exacte n'est pas exposée
        database_ok = False

    if not database_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        # Marqueur de contenu : ce que la sonde cherche dans le corps.
        "service": "personae-api",
        "status": "ok" if database_ok else "degraded",
        "database": "up" if database_ok else "down",
        "environment": settings.environment.value,
        "import_mode": settings.import_mode.value,
        # Confirme à l'écran que la démo ne peut pas sortir sur le réseau.
        "offline": settings.is_offline,
    }
