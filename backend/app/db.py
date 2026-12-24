"""Accès base de données : moteur async, session, base déclarative."""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import ReglagesBase, get_settings
from app.core.corbeille import SessionPublique


class Base(DeclarativeBase):
    """Base déclarative commune à tous les modèles.

    Alembic lit ``Base.metadata`` pour autogénérer les migrations : tout
    modèle doit donc être importé dans ``app/models/__init__.py``, sinon
    Alembic ne le voit pas et génère une migration qui efface la table.
    """


def creer_moteur(settings: ReglagesBase) -> AsyncEngine:
    return create_async_engine(
        settings.database_url,
        pool_pre_ping=True,  # une connexion morte est détectée avant usage
        echo=False,
        # Sans ce réglage, une exception SQLAlchemy recopie les paramètres
        # liés dans son message — texte d'un avis, adresse e-mail — et ils
        # finissent dans `docker logs` (ADR §4.7, piège payé sur le Site NSG).
        hide_parameters=True,
    )


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None


def get_engine() -> AsyncEngine:
    global _engine
    if _engine is None:
        _engine = creer_moteur(get_settings())
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            get_engine(),
            expire_on_commit=False,
            class_=AsyncSession,
            # Les œuvres en corbeille n'existent pas pour l'API publique (AD2).
            sync_session_class=SessionPublique,
        )
    return _session_factory


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Dépendance FastAPI : une session par requête, fermée quoi qu'il arrive."""
    factory = get_session_factory()
    async with factory() as session:
        yield session
