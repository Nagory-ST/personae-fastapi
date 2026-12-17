"""Limitation des tentatives de connexion (ADR E-11).

Compteur en mémoire du processus : correct **uniquement** avec un seul worker
uvicorn (ADR §0.4). Dès qu'il y a plusieurs workers ou plusieurs instances, il
faut un stockage partagé — c'est une condition écrite, pas une option.

La clé est l'adresse e-mail, pas l'IP : derrière le proxy Caddy, l'IP vue par
l'API est celle du proxy, et la limiter bloquerait tout le monde à la fois.
Conséquence assumée : un tiers peut bloquer la connexion d'un compte pendant
la fenêtre. Acceptable pour une bêta sur invitation ; à revoir avant ouverture.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

ECHECS_MAX = 5
FENETRE_SECONDES = 15 * 60

_echecs: dict[str, deque[float]] = defaultdict(deque)


def _purger(cle: str, maintenant: float) -> deque[float]:
    file = _echecs[cle]
    while file and maintenant - file[0] > FENETRE_SECONDES:
        file.popleft()
    return file


def secondes_avant_nouvel_essai(email: str, maintenant: float | None = None) -> int:
    """0 si une tentative est permise, sinon le délai d'attente en secondes."""
    maintenant = time.monotonic() if maintenant is None else maintenant
    file = _purger(email.lower(), maintenant)
    if len(file) < ECHECS_MAX:
        return 0
    return int(FENETRE_SECONDES - (maintenant - file[0])) + 1


def noter_echec(email: str, maintenant: float | None = None) -> None:
    maintenant = time.monotonic() if maintenant is None else maintenant
    _purger(email.lower(), maintenant).append(maintenant)


def effacer(email: str) -> None:
    """Une connexion réussie remet le compteur à zéro."""
    _echecs.pop(email.lower(), None)
