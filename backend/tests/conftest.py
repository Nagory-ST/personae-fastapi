"""Fixtures des tests d'intégration.

ADR D-21 : les tests d'intégration tournent sur **PostgreSQL**, jamais sur
SQLite. Le schéma s'appuie sur des types et des fonctions propres à PostgreSQL
— JSONB, tsvector, trigramme, index GIN. Un test qui passe sur SQLite ne
prouverait rien sur ce qui tourne réellement.

Ces tests s'exécutent contre la base de démonstration seedée. Ils sont donc
**en lecture seule par défaut** ; celui qui écrit range derrière lui.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

import app.db as db
from app.db import get_session_factory
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def _moteur_isole() -> AsyncGenerator[None, None]:
    """Recrée le moteur pour chaque test, puis le libère.

    Le moteur SQLAlchemy est mis en cache dans une variable de module, et son
    pool de connexions asyncpg reste attaché à la boucle d'événements qui l'a
    créé. Or pytest-asyncio ouvre une boucle par test : sans cette isolation,
    le deuxième test réutilise un pool rattaché à une boucle déjà fermée et
    échoue sur « Event loop is closed » — un symptôme qui n'a rien à voir avec
    ce qu'il teste, ce qui rend le diagnostic pénible.
    """
    db._engine = None
    db._session_factory = None
    yield
    if db._engine is not None:
        await db._engine.dispose()
    db._engine = None
    db._session_factory = None


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Client HTTP branché sur l'application, sans serveur réseau."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test/api") as c:
        yield c


@pytest_asyncio.fixture
async def session() -> AsyncGenerator[AsyncSession, None]:
    """Session directe, pour comparer ce que l'API renvoie à ce que la base dit."""
    factory = get_session_factory()
    async with factory() as s:
        yield s


@pytest_asyncio.fixture
async def client_connecte(client: AsyncClient) -> AsyncGenerator[AsyncClient, None]:
    """Client authentifié en tant que compte de démonstration."""
    reponse = await client.post(
        "/auth/connexion",
        json={"email": "alexandre@example.org", "mot_de_passe": "demo-personae-2026"},
    )
    assert reponse.status_code == 200, "Le compte de démonstration doit exister (seed)."
    yield client


@pytest.fixture
def slug_livre_adapte() -> str:
    """Un livre qui a une adaptation — le pivot de la démonstration."""
    return "dune-livre"


# Œuvres sur lesquelles le compte de démonstration n'a AUCUN avis dans le jeu
# seedé. Les tests d'écriture doivent s'y limiter.
#
# Pourquoi cette contrainte : un PUT sur une œuvre déjà notée par le compte
# ÉCRASE l'avis existant ; le DELETE de nettoyage le supprime alors
# définitivement. Le test se croit propre et a mangé une donnée du jeu. Ce
# n'est pas une hypothèse — c'est arrivé sur « 1984 », et il a fallu comparer
# les empreintes pour s'en apercevoir.
OEUVRES_SANS_AVIS_DU_COMPTE_DEMO = (
    "le-septieme-sceau",
    "chernobyl",
    "cent-ans-de-solitude",
    "le-meilleur-des-mondes",
    "kafka-sur-le-rivage",
)


@pytest.fixture(params=OEUVRES_SANS_AVIS_DU_COMPTE_DEMO[:1])
def slug_sans_avis(request: pytest.FixtureRequest) -> str:
    """Une œuvre sur laquelle le compte de démonstration peut écrire sans dégât."""
    return request.param
