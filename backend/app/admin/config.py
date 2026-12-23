"""Réglages propres à la console. ``JWT_SECRET`` n'en fait pas partie."""

import base64
import binascii
from functools import lru_cache

from pydantic import Field, SecretStr, field_validator

from app.config import ReglagesBase


class ReglagesAdmin(ReglagesBase):
    # 32 octets en base64 url-safe. À sauvegarder HORS de la base : sans elle,
    # les secrets OTP sont illisibles et il faut réactiver chaque compte.
    admin_totp_key: SecretStr = Field(default=SecretStr(""), validate_default=True)

    @field_validator("admin_totp_key", mode="after")
    @classmethod
    def _cle_solide(cls, v: SecretStr) -> SecretStr:
        try:
            valide = len(base64.urlsafe_b64decode(v.get_secret_value())) == 32
        except (binascii.Error, ValueError):
            valide = False
        if not valide:
            raise ValueError(
                "ADMIN_TOTP_KEY est absente ou invalide (32 octets en base64). "
                "Générer avec : bash scripts/env-admin.sh"
            )
        return v

    @property
    def cle_totp(self) -> bytes:
        return base64.urlsafe_b64decode(self.admin_totp_key.get_secret_value())

    @property
    def nom_cookie(self) -> str:
        """`__Host-` interdit au navigateur d'accepter ce cookie d'un autre
        sous-domaine ; il exige HTTPS, donc seulement une fois exposé."""
        return "__Host-personae_admin" if self.is_exposed else "personae_admin"


@lru_cache
def get_reglages() -> ReglagesAdmin:
    return ReglagesAdmin()
