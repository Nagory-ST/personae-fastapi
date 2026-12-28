"""Comptes : inscription, connexion, déconnexion, session courante."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core import limites
from app.core.deps import utilisateur_courant, utilisateur_optionnel
from app.core.security import (
    creer_jeton,
    hacher_mot_de_passe,
    poser_cookie,
    retirer_cookie,
    verifier_mot_de_passe,
)
from app.db import get_session
from app.models import AppUser
from app.schemas.common import MessageOut
from app.schemas.social import ConnexionIn, InscriptionIn, UtilisateurOut

router = APIRouter(prefix="/auth", tags=["comptes"])


@router.post("/inscription", response_model=UtilisateurOut, status_code=201)
async def inscription(
    donnees: InscriptionIn,
    response: Response,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> AppUser:
    if not settings.inscription_ouverte:
        # 404 et non 403 : on ne confirme pas l'existence d'une route fermée.
        # Le front n'affiche pas de formulaire d'inscription en mode exposé ;
        # cette garde vaut pour un appel direct à l'API.
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Ressource introuvable."
        )

    existe = (
        await session.execute(
            select(AppUser).where(
                or_(
                    func.lower(AppUser.email) == donnees.email.lower(),
                    func.lower(AppUser.pseudo) == donnees.pseudo.lower(),
                )
            )
        )
    ).scalar_one_or_none()
    if existe is not None:
        # Message volontairement commun à l'adresse et au pseudo : distinguer
        # les deux permettrait d'énumérer les comptes existants.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cette adresse ou ce pseudo est déjà utilisé.",
        )

    utilisateur = AppUser(
        email=donnees.email,
        pseudo=donnees.pseudo,
        password_hash=hacher_mot_de_passe(donnees.mot_de_passe),
        display_name=donnees.pseudo,
        is_active=True,
    )
    session.add(utilisateur)
    await session.commit()
    await session.refresh(utilisateur)

    poser_cookie(response, creer_jeton(utilisateur.id, settings), settings)
    return utilisateur


@router.post("/connexion", response_model=UtilisateurOut)
async def connexion(
    donnees: ConnexionIn,
    response: Response,
    session: AsyncSession = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> AppUser:
    attente = limites.secondes_avant_nouvel_essai(donnees.email)
    if attente:
        # Même réponse que le compte existe ou non : pas d'énumération.
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de tentatives. Réessayez dans quelques minutes.",
            headers={"Retry-After": str(attente)},
        )

    utilisateur = (
        await session.execute(
            select(AppUser).where(func.lower(AppUser.email) == donnees.email.lower())
        )
    ).scalar_one_or_none()

    # La vérification du mot de passe a lieu MÊME si le compte est introuvable,
    # contre une empreinte factice : sans cela, une réponse instantanée
    # trahirait l'inexistence du compte (attaque temporelle).
    empreinte = utilisateur.password_hash if utilisateur else _EMPREINTE_FACTICE
    mot_de_passe_correct = verifier_mot_de_passe(donnees.mot_de_passe, empreinte)

    if utilisateur is None or not mot_de_passe_correct:
        limites.noter_echec(donnees.email)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Adresse ou mot de passe incorrect.",
        )

    limites.effacer(donnees.email)
    if not utilisateur.is_active:
        # Dit seulement à qui connaît le mot de passe : ce n'est pas une énumération.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte a été désactivé par l’équipe de Personae.",
        )
    poser_cookie(response, creer_jeton(utilisateur.id, settings), settings)
    return utilisateur


@router.post("/deconnexion", response_model=MessageOut)
async def deconnexion(
    response: Response, settings: Settings = Depends(get_settings)
) -> dict:
    retirer_cookie(response, settings)
    return {"message": "Déconnecté."}


@router.get("/moi", response_model=UtilisateurOut)
async def moi(utilisateur: AppUser = Depends(utilisateur_courant)) -> AppUser:
    """Compte connecté. **401 si personne ne l'est** — c'est une ressource protégée."""
    return utilisateur


@router.get("/session", response_model=UtilisateurOut | None)
async def session_courante(
    utilisateur: AppUser | None = Depends(utilisateur_optionnel),
) -> AppUser | None:
    """Qui est connecté, ou `null`. **Répond toujours 200.**

    Route d'introspection, distincte de `/moi` : « personne n'est connecté »
    est une réponse valide, pas une erreur. Le front l'interroge au chargement
    de chaque page ; avec une 401, le navigateur inscrirait une erreur dans la
    console à chaque visite d'un utilisateur anonyme — du bruit qui masque les
    vraies erreurs et fait mauvais effet pendant une démonstration.
    """
    return utilisateur


# Empreinte d'un mot de passe qui n'existe pas. Sert uniquement à faire durer
# la vérification aussi longtemps pour un compte inconnu que pour un compte réel.
_EMPREINTE_FACTICE = "$2b$12$" + "." * 53
