"""Moteur de base de la console : son propre rôle, ``personae_admin``."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.admin.config import get_reglages
from app.db import creer_moteur

_moteur: AsyncEngine | None = None


def get_moteur() -> AsyncEngine:
    global _moteur
    if _moteur is None:
        _moteur = creer_moteur(get_reglages())
    return _moteur


def nouvelle_session() -> AsyncSession:
    return async_sessionmaker(get_moteur(), expire_on_commit=False)()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with nouvelle_session() as session:
        yield session
