"""Briques communes aux modèles.

Convention ADR §2.2 : clés primaires UUID v4 générées par l'application.
Elles ne révèlent pas le volume de la base, ne sont pas énumérables, et
permettent de préparer une ligne avant insertion.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKey:
    """Clé primaire UUID générée côté application."""

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


class Timestamps:
    """Horodatage de création et de mise à jour.

    Les valeurs sont posées par PostgreSQL (``now()``) et non par Python :
    l'horloge de référence est celle de la base, une seule pour tout le monde.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
