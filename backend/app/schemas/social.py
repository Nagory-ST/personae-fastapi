"""Schémas des comptes, avis, collections et fil d'accueil."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from pydantic import EmailStr, Field, field_validator

from app.schemas.common import Base, WorkBrefOut


class InscriptionIn(Base):
    email: EmailStr
    pseudo: str = Field(min_length=2, max_length=50)
    # 12 caractères minimum : la longueur protège davantage qu'une exigence de
    # complexité, qui pousse surtout à choisir « Motdepasse1! ».
    mot_de_passe: str = Field(min_length=12, max_length=200)

    @field_validator("pseudo")
    @classmethod
    def _pseudo_propre(cls, v: str) -> str:
        v = v.strip()
        if not v.replace("_", "").replace("-", "").replace(" ", "").isalnum():
            raise ValueError(
                "Le pseudo n'accepte que des lettres, des chiffres, "
                "des tirets et des espaces."
            )
        return v


class ConnexionIn(Base):
    email: EmailStr
    mot_de_passe: str


class UtilisateurOut(Base):
    id: uuid.UUID
    pseudo: str
    display_name: str | None
    bio: str | None
    is_superadmin: bool


class ProfilOut(Base):
    """Profil public. Chaque chiffre est calculé, aucun n'est stocké."""

    id: uuid.UUID
    pseudo: str
    display_name: str | None
    bio: str | None
    nb_avis: int
    nb_collection: int
    nb_vus: int
    note_moyenne: Decimal | None
    # Répartition par domaine : {"Film": 19, "Livre": 15}
    repartition: dict[str, int]
    coups_de_coeur: list[WorkBrefOut]
    nb_abonnements: int
    nb_abonnes: int
    # Renseigné seulement si quelqu'un est connecté et regarde un autre profil.
    je_le_suis: bool | None = None


class AvisIn(Base):
    # Bornes alignées sur la contrainte de la base : la validation applicative
    # donne un message clair, la contrainte SQL garantit qu'on ne passe pas
    # à côté par un autre chemin.
    rating: Decimal = Field(ge=0, le=10)
    body: str | None = Field(default=None, max_length=5000)

    @field_validator("rating")
    @classmethod
    def _pas_de_note_ultra_precise(cls, v: Decimal) -> Decimal:
        """L'échelle est au pas de 0,1 (Q-06).

        Sans ce contrôle, une note à 8,47 serait arrondie silencieusement par
        PostgreSQL — l'utilisateur verrait s'afficher autre chose que ce qu'il
        a saisi, ce qui est le genre de détail qui décrédibilise une démo.
        """
        if v != v.quantize(Decimal("0.1")):
            raise ValueError("La note s'exprime au dixième de point (par exemple 8,4).")
        return v


class AvisDetailOut(Base):
    id: uuid.UUID
    rating: Decimal
    body: str | None
    created_at: date
    work: WorkBrefOut


class CollectionIn(Base):
    statut: str = Field(pattern="^(to_consume|consumed|dropped)$")
    # Absent = inchangé. Avant le 17/12, changer de statut depuis la fiche
    # (qui n'envoie que le statut) effaçait en silence les coups de cœur.
    is_favorite: bool | None = None
    is_highlight: bool | None = None


class ActionAnnulableOut(Base):
    """Réponse d'une action que « Annuler » peut défaire.

    ``jeton_annulation`` est nul quand il n'y avait rien avant (un ajout se
    défait par un retrait) ; sinon il se rend tel quel à ``POST /annulations``.
    """

    message: str
    jeton_annulation: str | None = None


class AnnulationIn(Base):
    jeton: str = Field(min_length=1, max_length=8000)


class CollectionOut(Base):
    id: uuid.UUID
    statut: str
    is_favorite: bool
    is_highlight: bool
    consumed_at: date | None
    work: WorkBrefOut


class ActiviteOut(Base):
    """Une entrée du fil d'accueil : l'avis d'un compte suivi."""

    auteur_pseudo: str
    auteur_id: uuid.UUID
    rating: Decimal
    body: str | None
    created_at: date
    work: WorkBrefOut


class ThemeOut(Base):
    slug: str
    label: str
    description: str | None
    oeuvres: list[WorkBrefOut]


class AccueilOut(Base):
    selections: list[ThemeOut]
    activite: list[ActiviteOut]
    # Renseigné seulement pour un visiteur non connecté, pour qui le fil
    # chronologique serait vide et donnerait un écran mort.
    decouverte: list[WorkBrefOut] = []
