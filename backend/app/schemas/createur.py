"""Créateurs référencés (lot CR)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import ConfigDict, Field, field_validator

from app.core.textes import plusieurs_lignes, texte_sain, une_ligne
from app.schemas.common import Base, WorkBrefOut
from app.services.createurs import lien_sur

Domaine = Literal["film", "serie", "livre", "musique", "video", "documentaire"]
Etat = Literal["demandee", "second_accord", "validee", "refusee", "revoquee"]


class CreateurIn(Base):
    model_config = ConfigDict(extra="forbid")

    nom: str = Field(max_length=80)
    texte: str | None = Field(default=None, max_length=400)
    lien: str = Field(max_length=300)
    domaines: list[Domaine] = Field(min_length=1, max_length=6)
    message: str | None = Field(default=None, max_length=500)
    # Case séparée : une page publique ne se déduit pas d'un formulaire envoyé.
    accord_page_publique: bool = False

    @field_validator("nom", "texte", "lien", "message", mode="after")
    @classmethod
    def _sain(cls, v: str | None) -> str | None:
        return texte_sain(v) if v else v

    @field_validator("nom")
    @classmethod
    def _nom(cls, v: str) -> str:
        v = une_ligne(v) or ""
        if sum(c.isalnum() for c in v) < 2:
            raise ValueError("Écrivez votre nom d’artiste.")
        return v

    @field_validator("texte", "message")
    @classmethod
    def _texte(cls, v: str | None) -> str | None:
        return plusieurs_lignes(v)

    @field_validator("lien")
    @classmethod
    def _lien(cls, v: str) -> str:
        v = lien_sur(v)
        # Un domaine accentué s'allonge en ASCII.
        if len(v) > 300:
            raise ValueError("Ce lien est trop long.")
        return v

    @field_validator("domaines")
    @classmethod
    def _sans_doublon(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


class MaPageOut(Base):
    """La demande et son état, pour le membre seul."""

    nom: str
    texte: str | None
    lien: str
    domaines: list[Domaine]
    message: str | None
    code: str
    code_expire: datetime
    etat: Etat
    motif: str | None
    # Adresse de la version en ligne, ou rien. Une demande modifiée ou refusée
    # laisse en ligne la version validée avant elle.
    adresse: str | None


class ProfilCreateurOut(Base):
    id: uuid.UUID
    pseudo: str


class PageCreateurOut(Base):
    adresse: str
    nom: str
    texte: str | None
    lien: str
    # Le vrai domaine, à afficher : un texte de lien peut mentir.
    lien_domaine: str
    domaines: list[Domaine]
    oeuvres: list[WorkBrefOut]
    # Seulement si le profil est public (décision 4).
    profil: ProfilCreateurOut | None
