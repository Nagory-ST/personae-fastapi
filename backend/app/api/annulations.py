"""« Annuler » : restauration d'une ligne depuis son instantané signé."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core import annulation
from app.core.deps import utilisateur_courant
from app.db import get_session
from app.models import AppUser
from app.schemas.common import MessageOut
from app.schemas.social import AnnulationIn

router = APIRouter(tags=["annulations"])


@router.post("/annulations", response_model=MessageOut)
async def annuler(
    donnees: AnnulationIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
    settings: Settings = Depends(get_settings),
) -> dict:
    try:
        await annulation.restaurer(session, donnees.jeton, utilisateur.id, settings)
    except annulation.JetonInvalide:
        # Une seule réponse pour toutes les causes (signature, expiration,
        # autre compte) : rien à apprendre pour qui essaie de forger.
        raise HTTPException(
            status_code=400, detail="Cette action ne peut plus être annulée."
        ) from None
    return {"message": "Action annulée."}
