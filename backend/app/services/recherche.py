"""Normalisation des chaînes pour la recherche.

Un seul endroit, utilisé par le chargement du jeu ET par la recherche. Si les
deux normalisaient différemment, l'index construit au chargement ne
correspondrait pas à ce que la recherche interroge — une panne silencieuse :
tout fonctionne, mais certaines œuvres restent introuvables.
"""

from __future__ import annotations

import unicodedata


def normaliser(valeur: str) -> str:
    """Minuscules, sans accents, espaces réduits.

    C'est ce qui permet à « etranger » de trouver « L'Étranger » et à
    « la la land » de trouver « La La Land ».
    """
    decompose = unicodedata.normalize("NFKD", valeur)
    sans_accent = "".join(c for c in decompose if not unicodedata.combining(c))
    return " ".join(sans_accent.lower().split())
