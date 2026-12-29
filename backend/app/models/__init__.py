"""Modèles Personae.

⚠️ Tout modèle DOIT être importé ici. Alembic autogénère les migrations à
partir de ``Base.metadata`` : un modèle non importé est invisible, et la
migration générée **supprime sa table**. C'est le piège classique, et il ne
se voit qu'après coup.
"""

from app.models.admin import AdminAccount, AdminCodeSecours, AdminEssai, AdminSession
from app.models.catalog import (
    Credit,
    CreditRole,
    Genre,
    Person,
    Theme,
    Work,
    WorkGenre,
    WorkRelation,
    WorkRelationType,
    WorkSubtype,
    WorkTheme,
    WorkType,
)
from app.models.createur import CreateurAccord, CreateurDemande, FicheCreateur
from app.models.equipe import EquipeLot, EquipeNote, EquipeProjet, EquipeTache
from app.models.exploitation import ErreurApp, ServiceEtat
from app.models.social import CollectionEntry, Follow, Review
from app.models.sourcing import (
    AdminActionLog,
    ExternalRef,
    ExternalSource,
    GenreMapping,
    ImportRun,
    Report,
    WorkFieldOverride,
)
from app.models.user import (
    AppUser,
    AvatarImage,
    BadgeEpingle,
    BanniereImage,
    ErasureLog,
    Qualification,
    UserConsent,
    Vitrine,
)

__all__ = [
    "AdminAccount",
    "AdminActionLog",
    "AdminCodeSecours",
    "AdminEssai",
    "AdminSession",
    "AppUser",
    "AvatarImage",
    "BanniereImage",
    "BadgeEpingle",
    "CollectionEntry",
    "CreateurAccord",
    "CreateurDemande",
    "Credit",
    "CreditRole",
    "EquipeLot",
    "EquipeNote",
    "EquipeProjet",
    "EquipeTache",
    "ErasureLog",
    "ErreurApp",
    "ExternalRef",
    "ExternalSource",
    "FicheCreateur",
    "Follow",
    "Genre",
    "GenreMapping",
    "ImportRun",
    "Person",
    "Qualification",
    "Report",
    "Review",
    "ServiceEtat",
    "Theme",
    "UserConsent",
    "Vitrine",
    "Work",
    "WorkFieldOverride",
    "WorkGenre",
    "WorkRelation",
    "WorkRelationType",
    "WorkSubtype",
    "WorkTheme",
    "WorkType",
]
