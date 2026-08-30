"""Dépendances FastAPI communes : session, configuration, utilisateur courant."""

from __future__ import annotations

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core.security import NOM_COOKIE, lire_jeton
from app.db import get_session
from app.models import AppUser


async def utilisateur_optionnel(
    personae_session: str | None = Cookie(default=None, alias=NOM_COOKIE),
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> AppUser | None:
    """Utilisateur connecté, ou None. Ne refuse jamais l'accès.

    Sert les écrans consultables sans compte : le catalogue est public, mais
    savoir qui regarde permet d'afficher sa propre note sur une fiche.
    """
    if not personae_session:
        return None
    identifiant = lire_jeton(personae_session, settings)
    if identifiant is None:
        return None
    utilisateur = (
        await session.execute(select(AppUser).where(AppUser.id == identifiant))
    ).scalar_one_or_none()
    # Un compte désactivé porte peut-être encore un jeton valide : le jeton
    # n'est pas révocable (D-14), c'est donc ici que la désactivation prend effet.
    if utilisateur is None or not utilisateur.is_active:
        return None
    return utilisateur


async def utilisateur_courant(
    utilisateur: AppUser | None = Depends(utilisateur_optionnel),
) -> AppUser:
    """Utilisateur connecté, obligatoire. Renvoie 401 sinon."""
    if utilisateur is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Connexion requise.",
        )
    return utilisateur


async def super_admin(
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    """Réservé au super administrateur (Q-10 : lui seul corrige une métadonnée).

    Renvoie 404 et non 403 : confirmer l'existence d'une route d'administration
    à un compte ordinaire lui apprend où chercher.
    """
    if not utilisateur.is_superadmin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ressource introuvable."
        )
    return utilisateur
