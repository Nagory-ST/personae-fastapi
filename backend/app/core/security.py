"""Mots de passe et jetons d'accès.

ADR D-12 : le jeton voyage en **cookie `httpOnly`**, jamais en `localStorage`.
Un jeton lisible par JavaScript est exfiltrable par la première faille XSS
venue ; un cookie `httpOnly` ne l'est pas. Le prix à payer est la protection
CSRF, traitée par `SameSite=Lax` (voir ``poser_cookie``).

ADR D-14 : jeton d'accès seul, 30 minutes, **pas de jeton de rafraîchissement**
en V1. Un mécanisme de rafraîchissement suppose une révocation, donc un stockage
de session — c'est un chantier entier, sans objet pour une démonstration où
personne ne reste connecté trois jours.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt
from fastapi import Response

from app.config import Environment, Settings

NOM_COOKIE = "personae_session"


def hacher_mot_de_passe(clair: str) -> str:
    """Hache un mot de passe avec un sel aléatoire par utilisateur.

    Contrairement au seed de démonstration, qui fige son empreinte pour rester
    reproductible, la création de compte réelle tire un sel neuf à chaque fois.
    """
    return bcrypt.hashpw(clair.encode(), bcrypt.gensalt(rounds=12)).decode()


def verifier_mot_de_passe(clair: str, empreinte: str) -> bool:
    """Vérifie un mot de passe. Ne lève jamais : une empreinte corrompue en
    base doit se traduire par un refus d'authentification, pas par une erreur
    500 qui renseigne l'attaquant sur l'état interne."""
    try:
        return bcrypt.checkpw(clair.encode(), empreinte.encode())
    except (ValueError, TypeError):
        return False


def creer_jeton(sujet: uuid.UUID, settings: Settings) -> str:
    maintenant = datetime.now(UTC)
    charge: dict[str, Any] = {
        "sub": str(sujet),
        "iat": maintenant,
        "exp": maintenant + timedelta(minutes=settings.jwt_access_token_minutes),
    }
    return jwt.encode(
        charge, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm
    )


def lire_jeton(jeton: str, settings: Settings) -> uuid.UUID | None:
    """Renvoie l'identifiant porté par le jeton, ou None s'il est invalide.

    Toutes les causes d'invalidité — signature fausse, jeton expiré, sujet
    illisible — donnent le même résultat. Distinguer « expiré » de « signature
    invalide » dans la réponse renseignerait un attaquant sans servir
    l'utilisateur.
    """
    try:
        charge = jwt.decode(
            jeton,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
        )
        return uuid.UUID(charge["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


def poser_cookie(response: Response, jeton: str, settings: Settings) -> None:
    response.set_cookie(
        key=NOM_COOKIE,
        value=jeton,
        # Inaccessible à JavaScript : c'est tout l'intérêt du choix D-12.
        httponly=True,
        # `Lax` laisse passer la navigation normale mais bloque l'envoi du
        # cookie sur une requête inter-site — la parade CSRF adaptée ici.
        samesite="lax",
        # En démonstration, la stack est en HTTP sur la boucle locale : exiger
        # `secure` empêcherait toute connexion. Il devient obligatoire en
        # production, où TLS est une exigence du GATE PRODUCTION.
        secure=settings.environment is Environment.PRODUCTION,
        max_age=settings.jwt_access_token_minutes * 60,
        path="/",
    )


def retirer_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=NOM_COOKIE,
        httponly=True,
        samesite="lax",
        secure=settings.environment is Environment.PRODUCTION,
        path="/",
    )
