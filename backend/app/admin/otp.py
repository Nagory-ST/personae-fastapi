"""Codes OTP (TOTP, RFC 6238 : SHA-1, 6 chiffres, 30 s) et codes de secours."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
import uuid
from urllib.parse import quote

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PAS = 30
NB_CODES_SECOURS = 8


def nouveau_secret() -> bytes:
    return secrets.token_bytes(20)


def chiffrer(secret: bytes, compte: uuid.UUID, cle: bytes) -> bytes:
    """L'identifiant du compte est lié au chiffré : copier le secret d'un compte
    sur un autre directement en base le rend illisible."""
    nonce = secrets.token_bytes(12)
    return nonce + AESGCM(cle).encrypt(nonce, secret, compte.bytes)


def dechiffrer(chiffre: bytes, compte: uuid.UUID, cle: bytes) -> bytes:
    return AESGCM(cle).decrypt(chiffre[:12], chiffre[12:], compte.bytes)


def code_du_pas(secret: bytes, pas: int) -> str:
    h = hmac.new(secret, pas.to_bytes(8, "big"), hashlib.sha1).digest()
    i = h[-1] & 0x0F
    return f"{(int.from_bytes(h[i : i + 4], 'big') & 0x7FFFFFFF) % 1_000_000:06d}"


def pas_correspondant(
    secret: bytes, code: str, maintenant: float | None = None
) -> int | None:
    """Le pas auquel ce code correspond, à un intervalle près (horloges
    décalées), ou None. L'appelant refuse un pas déjà utilisé."""
    courant = int((time.time() if maintenant is None else maintenant) // PAS)
    trouve = None
    for pas in (courant - 1, courant, courant + 1):
        if hmac.compare_digest(code_du_pas(secret, pas).encode(), code.encode()):
            trouve = pas
    return trouve


def cle_lisible(secret: bytes) -> str:
    return base64.b32encode(secret).decode()


def adresse_otp(secret: bytes, email: str) -> str:
    return (
        f"otpauth://totp/{quote('Personae Administration')}:{quote(email)}"
        f"?secret={cle_lisible(secret)}&issuer={quote('Personae Administration')}"
    )


def nouveau_code_secours() -> str:
    brut = base64.b32encode(secrets.token_bytes(10)).decode()
    return "-".join(brut[i : i + 4] for i in range(0, 16, 4))


def empreinte(valeur: str) -> str:
    """SHA-256 : suffisant pour un jeton ou un code aléatoire de 80 bits et plus.
    Jamais pour un mot de passe choisi par une personne."""
    return hashlib.sha256(valeur.encode()).hexdigest()


def normaliser_secours(saisie: str) -> str:
    brut = "".join(c for c in saisie.upper() if c.isalnum())
    return "-".join(brut[i : i + 4] for i in range(0, len(brut), 4))
