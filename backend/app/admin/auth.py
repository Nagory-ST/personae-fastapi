"""Connexion à la console : mot de passe, puis code OTP, toujours les deux."""

from __future__ import annotations

import asyncio
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Annotated

import segno
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import otp
from app.admin.config import ReglagesAdmin, get_reglages
from app.admin.db import get_session
from app.core.security import hacher_mot_de_passe, verifier_mot_de_passe
from app.models import (
    AdminAccount,
    AdminActionLog,
    AdminCodeSecours,
    AdminEssai,
    AdminSession,
)

ECHECS_MAX = 5
FENETRE = timedelta(minutes=15)
DUREE_ETAPE = timedelta(minutes=10)
DUREE_SESSION = timedelta(hours=8)
INACTIVITE = timedelta(minutes=30)
MDP_MIN = 14
# bcrypt ignore ce qui dépasse 72 octets : on refuse au lieu de tronquer.
MDP_MAX_OCTETS = 72

# bcrypt occupe un cœur 0,3 s et garde une connexion à la base (15 au plus) :
# au-delà, on refuse tout de suite plutôt que de figer la console entière.
SIMULTANEES_MAX = 10
_en_cours = 0

# Empreinte sans mot de passe connu : un e-mail inconnu coûte le même temps
# de calcul qu'un vrai compte.
_EMPREINTE_VIDE = hacher_mot_de_passe(secrets.token_urlsafe(32))

router = APIRouter()
Session = Annotated[AsyncSession, Depends(get_session)]
Reglages = Annotated[ReglagesAdmin, Depends(get_reglages)]


def texte_sain(v: str) -> str:
    """PostgreSQL refuse l'octet nul, et UTF-8 un demi-caractère isolé : les deux
    finiraient en erreur 500."""
    if "\x00" in v or any("\ud800" <= c <= "\udfff" for c in v):
        raise ValueError("Caractère interdit dans le texte.")
    return v


def _sain(v):
    if isinstance(v, str):
        return texte_sain(v)
    if isinstance(v, dict):
        return {_sain(c): _sain(x) for c, x in v.items()}
    if isinstance(v, list):
        return [_sain(x) for x in v]
    return v


class Entree(BaseModel):
    """Base de TOUTE entrée de la console."""

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="before")
    @classmethod
    def _textes_sains(cls, donnees):
        return _sain(donnees)


class ConnexionIn(Entree):
    email: str = Field(max_length=320)
    mot_de_passe: str = Field(max_length=200)


class CodeIn(Entree):
    code: str = Field(min_length=6, max_length=30)


class ActivationIn(Entree):
    nouveau_mot_de_passe: str = Field(max_length=200)
    code: str = Field(min_length=6, max_length=10)


class EtatOut(BaseModel):
    """``etape`` dit au front quel écran montrer."""

    etape: str
    nom: str | None = None
    codes_secours_restants: int | None = None
    mode: str | None = None
    personae_url: str | None = None


class ActivationOut(BaseModel):
    cle: str
    qr: str


class CodesOut(BaseModel):
    codes_secours: list[str]


# --- Journal et limite d'essais -------------------------------------------------


def journaliser(
    session: AsyncSession,
    acteur: uuid.UUID | None,
    action: str,
    cible: tuple[str, uuid.UUID] | None = None,
    motif: str | None = None,
    titre: str | None = None,
) -> None:
    type_cible, id_cible = cible or ("admin_account", acteur)
    session.add(
        AdminActionLog(
            actor_id=acteur,
            action_code=action,
            target_type=type_cible,
            target_id=id_cible,
            motive=motif,
            target_label=titre,
        )
    )


def _cle_mdp(email: str) -> str:
    return f"mdp:{email.strip().lower()}"


def _cle_code(compte: uuid.UUID) -> str:
    return f"code:{compte}"


def cles_essais(compte: AdminAccount) -> tuple[str, str]:
    return _cle_mdp(compte.email), _cle_code(compte.id)


async def _garde_essais(session: AsyncSession, cle: str) -> str:
    """Refuse au-delà de 5 échecs en 15 minutes.

    Le verrou consultatif sérialise les tentatives sur une même clé : sans lui,
    vingt requêtes simultanées liraient toutes « 4 échecs » et passeraient.
    Il tombe avec la transaction.
    """
    h = otp.empreinte(cle)
    await session.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:h, 0))"), {"h": h}
    )
    maintenant = datetime.now(UTC)
    await session.execute(
        delete(AdminEssai).where(AdminEssai.moment < maintenant - FENETRE)
    )
    n = (
        await session.execute(
            select(func.count(AdminEssai.id)).where(AdminEssai.cle == h)
        )
    ).scalar_one()
    if n >= ECHECS_MAX:
        await session.rollback()
        raise HTTPException(
            status_code=429, detail="Trop d'essais. Réessayez dans 15 minutes."
        )
    return h


async def _echec(
    session: AsyncSession, h: str, compte: uuid.UUID | None, message: str
) -> HTTPException:
    session.add(AdminEssai(cle=h))
    if compte is not None:
        journaliser(session, compte, "connexion_echec")
    await session.commit()
    return HTTPException(status_code=401, detail=message)


async def _reussite(session: AsyncSession, h: str) -> None:
    await session.execute(delete(AdminEssai).where(AdminEssai.cle == h))


# --- Sessions --------------------------------------------------------------------


async def _ouvrir(
    request: Request,
    session: AsyncSession,
    response: Response,
    reglages: ReglagesAdmin,
    compte: uuid.UUID,
    etat: str,
) -> None:
    """Nouveau jeton à chaque étape franchie, et l'ancien ne vaut plus rien :
    celui posé avant le code OTP ne devient jamais une session ouverte."""
    jeton = secrets.token_urlsafe(32)
    duree = DUREE_SESSION if etat == "ouverte" else DUREE_ETAPE
    maintenant = datetime.now(UTC)
    await session.execute(
        delete(AdminSession).where(
            or_(
                AdminSession.expire_le < maintenant,
                AdminSession.jeton_hash
                == otp.empreinte(request.cookies.get(reglages.nom_cookie, "")),
            )
        )
    )
    session.add(
        AdminSession(
            account_id=compte,
            jeton_hash=otp.empreinte(jeton),
            etat=etat,
            vue_le=maintenant,
            expire_le=maintenant + duree,
        )
    )
    response.set_cookie(
        key=reglages.nom_cookie,
        value=jeton,
        httponly=True,
        samesite="strict",
        secure=reglages.is_exposed,
        max_age=int(duree.total_seconds()),
        path="/",
    )


async def _lire_session(
    request: Request, session: AsyncSession, reglages: ReglagesAdmin
) -> tuple[AdminSession, AdminAccount] | None:
    jeton = request.cookies.get(reglages.nom_cookie)
    if not jeton:
        return None
    maintenant = datetime.now(UTC)
    ligne = (
        await session.execute(
            select(AdminSession, AdminAccount)
            .join(AdminAccount, AdminAccount.id == AdminSession.account_id)
            .where(
                AdminSession.jeton_hash == otp.empreinte(jeton),
                AdminSession.expire_le > maintenant,
                AdminSession.vue_le > maintenant - INACTIVITE,
                AdminAccount.is_active.is_(True),
            )
        )
    ).one_or_none()
    if ligne is None:
        return None
    if maintenant - ligne[0].vue_le > timedelta(minutes=1):
        await session.execute(
            update(AdminSession)
            .where(AdminSession.id == ligne[0].id)
            .values(vue_le=maintenant)
        )
        await session.commit()
    return ligne[0], ligne[1]


def exiger(etat: str):
    async def dependance(
        request: Request, session: Session, reglages: Reglages
    ) -> tuple[AdminSession, AdminAccount]:
        lu = await _lire_session(request, session, reglages)
        if lu is None or lu[0].etat != etat:
            raise HTTPException(status_code=401, detail="Connexion requise.")
        return lu

    return dependance


Etape = tuple[AdminSession, AdminAccount]


async def admin_courant(lu: Annotated[Etape, Depends(exiger("ouverte"))]):
    """LA garde de toutes les routes de la console."""
    return lu[1]


Admin = Annotated[AdminAccount, Depends(admin_courant)]


# --- Étapes ----------------------------------------------------------------------


@router.post("/connexion", response_model=EtatOut)
async def connexion(
    donnees: ConnexionIn,
    request: Request,
    response: Response,
    session: Session,
    reglages: Reglages,
) -> EtatOut:
    # Un seul processus : le compteur suffit. Aucun `await` entre lecture et ajout.
    global _en_cours
    if _en_cours >= SIMULTANEES_MAX:
        raise HTTPException(status_code=429, detail="Trop de connexions à la fois.")
    _en_cours += 1
    try:
        return await _connecter(donnees, request, response, session, reglages)
    finally:
        _en_cours -= 1


async def _connecter(
    donnees: ConnexionIn,
    request: Request,
    response: Response,
    session: AsyncSession,
    reglages: ReglagesAdmin,
) -> EtatOut:
    email = donnees.email.strip().lower()
    h = await _garde_essais(session, _cle_mdp(email))
    compte = (
        await session.execute(
            select(AdminAccount).where(func.lower(AdminAccount.email) == email)
        )
    ).scalar_one_or_none()
    correct = await asyncio.to_thread(
        verifier_mot_de_passe,
        donnees.mot_de_passe,
        compte.password_hash if compte else _EMPREINTE_VIDE,
    )
    if compte is None or not correct or not compte.is_active:
        raise await _echec(
            session, h, compte.id if compte else None, "Identifiants incorrects."
        )
    etat = "code"
    if compte.active_le is None:
        etat = "activation"
        if compte.activation_avant < datetime.now(UTC):
            raise HTTPException(
                status_code=403,
                detail="Le délai d'activation est dépassé. Faites réinitialiser le compte.",
            )
    # Le compteur du mot de passe repart ; celui du code OTP, non.
    await _reussite(session, h)
    await _ouvrir(request, session, response, reglages, compte.id, etat)
    await session.commit()
    return EtatOut(etape=etat)


async def _consommer_otp(
    session: AsyncSession, compte: AdminAccount, reglages: ReglagesAdmin, code: str
) -> bool:
    secret = otp.dechiffrer(compte.totp_secret, compte.id, reglages.cle_totp)
    pas = otp.pas_correspondant(secret, code)
    if pas is None:
        return False
    # Écriture conditionnelle : deux requêtes portant le même code n'en font
    # passer qu'une.
    return (
        await session.execute(
            update(AdminAccount)
            .where(
                AdminAccount.id == compte.id,
                or_(
                    AdminAccount.totp_dernier_pas.is_(None),
                    AdminAccount.totp_dernier_pas < pas,
                ),
            )
            .values(totp_dernier_pas=pas)
            .returning(AdminAccount.id)
        )
    ).scalar_one_or_none() is not None


async def confirmer_par_code(
    session: AsyncSession, admin: AdminAccount, reglages: ReglagesAdmin, code: str
) -> None:
    """Redemande un code OTP avant une action irréversible. Le code de connexion,
    déjà consommé, ne repasse pas : il faut attendre le suivant."""
    h = await _garde_essais(session, _cle_code(admin.id))
    if not await _consommer_otp(session, admin, reglages, code.replace(" ", "")):
        session.add(AdminEssai(cle=h))
        await session.commit()
        raise HTTPException(
            status_code=422,
            detail="Code incorrect ou déjà utilisé. Attendez le code suivant.",
        )
    await _reussite(session, h)


async def _consommer_secours(
    session: AsyncSession, compte: uuid.UUID, saisie: str
) -> bool:
    return (
        await session.execute(
            update(AdminCodeSecours)
            .where(
                AdminCodeSecours.account_id == compte,
                AdminCodeSecours.code_hash
                == otp.empreinte(otp.normaliser_secours(saisie)),
                AdminCodeSecours.utilise_le.is_(None),
            )
            .values(utilise_le=func.now())
            .returning(AdminCodeSecours.id)
        )
    ).scalar_one_or_none() is not None


@router.post("/code", response_model=EtatOut)
async def verifier_code(
    donnees: CodeIn,
    request: Request,
    response: Response,
    session: Session,
    reglages: Reglages,
    lu: Annotated[Etape, Depends(exiger("code"))],
) -> EtatOut:
    compte = lu[1]
    h = await _garde_essais(session, _cle_code(compte.id))
    saisie = donnees.code.replace(" ", "")
    par_otp = len(saisie) == 6 and saisie.isascii() and saisie.isdigit()
    if par_otp:
        bon = await _consommer_otp(session, compte, reglages, saisie)
    else:
        bon = await _consommer_secours(session, compte.id, saisie)
    if not bon:
        raise await _echec(session, h, compte.id, "Code incorrect ou déjà utilisé.")
    await _reussite(session, h)
    await _ouvrir(request, session, response, reglages, compte.id, "ouverte")
    journaliser(session, compte.id, "connexion" if par_otp else "connexion_secours")
    await session.commit()
    return EtatOut(etape="ouverte", nom=compte.nom)


@router.get("/activation", response_model=ActivationOut)
async def activation(
    reglages: Reglages, lu: Annotated[Etape, Depends(exiger("activation"))]
) -> ActivationOut:
    compte = lu[1]
    secret = otp.dechiffrer(compte.totp_secret, compte.id, reglages.cle_totp)
    qr = segno.make(otp.adresse_otp(secret, compte.email), error="m")
    return ActivationOut(
        cle=otp.cle_lisible(secret),
        qr=qr.svg_data_uri(scale=5, border=4, dark="#1c2541", light="#fffdf9"),
    )


@router.post("/activation", response_model=CodesOut)
async def activer(
    donnees: ActivationIn,
    request: Request,
    response: Response,
    session: Session,
    reglages: Reglages,
    lu: Annotated[Etape, Depends(exiger("activation"))],
) -> CodesOut:
    compte = lu[1]
    mdp = donnees.nouveau_mot_de_passe
    if len(mdp) < MDP_MIN:
        raise HTTPException(
            status_code=422, detail=f"Mot de passe : {MDP_MIN} caractères au moins."
        )
    if len(mdp.encode()) > MDP_MAX_OCTETS:
        raise HTTPException(status_code=422, detail="Mot de passe trop long.")
    if await asyncio.to_thread(verifier_mot_de_passe, mdp, compte.password_hash):
        raise HTTPException(
            status_code=422,
            detail="Choisissez un autre mot de passe que le provisoire.",
        )
    h = await _garde_essais(session, _cle_code(compte.id))
    if not await _consommer_otp(
        session, compte, reglages, donnees.code.replace(" ", "")
    ):
        raise await _echec(session, h, compte.id, "Code incorrect ou déjà utilisé.")
    # Conditionnel : deux activations simultanées ne donnent qu'un jeu de codes.
    empreinte_mdp = await asyncio.to_thread(hacher_mot_de_passe, mdp)
    gagnee = (
        await session.execute(
            update(AdminAccount)
            .where(AdminAccount.id == compte.id, AdminAccount.active_le.is_(None))
            .values(password_hash=empreinte_mdp, active_le=func.now())
            .returning(AdminAccount.id)
        )
    ).scalar_one_or_none()
    if gagnee is None:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Ce compte est déjà activé.")
    codes = [otp.nouveau_code_secours() for _ in range(otp.NB_CODES_SECOURS)]
    session.add_all(
        AdminCodeSecours(account_id=compte.id, code_hash=otp.empreinte(c))
        for c in codes
    )
    await _reussite(session, h)
    await _ouvrir(request, session, response, reglages, compte.id, "ouverte")
    journaliser(session, compte.id, "compte_active")
    await session.commit()
    return CodesOut(codes_secours=codes)


@router.get("/session", response_model=EtatOut)
async def session_courante(
    request: Request, session: Session, reglages: Reglages
) -> EtatOut:
    lu = await _lire_session(request, session, reglages)
    if lu is None:
        return EtatOut(etape="connexion")
    etape, compte = lu
    if etape.etat != "ouverte":
        return EtatOut(etape=etape.etat)
    restants = (
        await session.execute(
            select(func.count(AdminCodeSecours.id)).where(
                AdminCodeSecours.account_id == compte.id,
                AdminCodeSecours.utilise_le.is_(None),
            )
        )
    ).scalar_one()
    return EtatOut(
        etape="ouverte",
        nom=compte.nom,
        codes_secours_restants=restants,
        mode=reglages.environment.value,
        personae_url=reglages.personae_url or None,
    )


@router.post("/deconnexion", status_code=204, response_model=None)
async def deconnexion(
    request: Request, response: Response, session: Session, reglages: Reglages
) -> None:
    """Sans effet si la session est déjà finie : on peut toujours sortir."""
    lu = await _lire_session(request, session, reglages)
    if lu is not None:
        await session.execute(delete(AdminSession).where(AdminSession.id == lu[0].id))
        if lu[0].etat == "ouverte":
            journaliser(session, lu[1].id, "deconnexion")
        await session.commit()
    response.delete_cookie(
        key=reglages.nom_cookie,
        httponly=True,
        samesite="strict",
        secure=reglages.is_exposed,
        path="/",
    )
