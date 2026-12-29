"""Nettoyage des textes saisis, commun à l'API publique et à la console."""

import unicodedata


def texte_sain(v: str) -> str:
    """PostgreSQL refuse l'octet nul, et UTF-8 un demi-caractère isolé : les deux
    finiraient en erreur 500."""
    if "\x00" in v or any("\ud800" <= c <= "\udfff" for c in v):
        raise ValueError("Caractère interdit dans le texte.")
    return v


def une_ligne(v: str | None) -> str | None:
    """Un nom ou un titre : une ligne, sans caractère invisible (espace de largeur
    nulle, inversion du sens d'écriture). Les liants ZWJ et ZWNJ restent : des
    écritures et des émojis en dépendent."""
    if not v:
        return None
    liants = "\u200c\u200d"
    propre = "".join(c for c in v if unicodedata.category(c) != "Cf" or c in liants)
    propre = " ".join(propre.split())
    return propre if propre.strip(liants + " ") else None


def plusieurs_lignes(v: str | None) -> str | None:
    return "\n".join(une_ligne(x) or "" for x in (v or "").splitlines()).strip() or None
