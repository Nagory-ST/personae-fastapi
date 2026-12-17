"""Version du schéma attendue par le code (défaut A du 23/09/2026).

Une base joignable n'est pas une base utilisable : après une perte de volume,
l'API répondait `healthy` sur une base sans aucune table. La sonde de santé
compare donc la révision Alembic en base à celle du code.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

_ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


@lru_cache
def revision_attendue() -> str:
    """Tête des migrations livrées avec le code (lue une fois, au premier appel)."""
    config = Config(str(_ALEMBIC_INI))
    config.set_main_option("script_location", str(_ALEMBIC_INI.parent / "alembic"))
    return ScriptDirectory.from_config(config).get_current_head()
