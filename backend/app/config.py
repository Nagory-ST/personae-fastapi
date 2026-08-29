"""Configuration de l'application.

Principe directeur (doctrine armée, P-B2) : **fail-fast**. Une variable
obligatoire absente fait échouer le démarrage avec un message explicite,
plutôt que de laisser l'application tourner sur une valeur par défaut
dangereuse. Un service qui démarre avec un secret vide est pire qu'un
service qui ne démarre pas : on croit qu'il va bien.
"""

from enum import Enum
from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ImportMode(str, Enum):
    """Modes d'import des métadonnées (ADR D-15, révisée le 30/08/2026).

    La démo tourne en ``frozen`` : aucun appel réseau sortant n'est possible,
    quelle que soit la requête. C'est ce qui rend la présentation déterministe
    et insensible au réseau.
    """

    FROZEN = "frozen"
    BOOTSTRAP = "bootstrap"
    LAZY = "lazy"


class Environment(str, Enum):
    DEMO = "demo"
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    environment: Environment = Environment.DEMO

    # --- Base de données ---
    postgres_user: str = "personae"
    # SecretStr : la valeur n'apparaît pas dans `repr()`, donc pas dans les
    # traces d'exception ni les logs. Le test `test_dsn_ne_fuit_pas...` le vérifie.
    postgres_password: SecretStr = SecretStr("")
    postgres_db: str = "personae"
    postgres_host: str = "db"
    postgres_port: int = 5432

    # --- Sécurité ---
    # Aucune valeur par défaut : c'est volontaire (voir le validateur).
    jwt_secret: SecretStr = SecretStr("")
    jwt_algorithm: str = "HS256"
    jwt_access_token_minutes: int = 30

    # --- Import ---
    import_mode: ImportMode = ImportMode.FROZEN
    tmdb_api_key: str = ""
    openlibrary_user_agent: str = ""

    @field_validator("jwt_secret")
    @classmethod
    def _jwt_secret_must_be_solid(cls, v: SecretStr) -> SecretStr:
        if len(v.get_secret_value()) < 32:
            raise ValueError(
                "JWT_SECRET est absent ou trop court (32 caractères minimum). "
                'Générer avec : python -c "import secrets; '
                'print(secrets.token_urlsafe(64))"'
            )
        return v

    @field_validator("postgres_password")
    @classmethod
    def _password_required(cls, v: SecretStr) -> SecretStr:
        if not v.get_secret_value():
            raise ValueError("POSTGRES_PASSWORD est obligatoire.")
        return v

    @property
    def database_url(self) -> str:
        """DSN asyncpg pour SQLAlchemy."""
        return (
            f"postgresql+asyncpg://{self.postgres_user}"
            f":{self.postgres_password.get_secret_value()}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def is_offline(self) -> bool:
        """Vrai quand aucun appel réseau sortant n'est autorisé.

        Utilisé comme garde unique par la couche d'import : il n'existe qu'un
        seul endroit dans le code où l'on décide de sortir sur le réseau.
        """
        return self.import_mode is ImportMode.FROZEN


@lru_cache
def get_settings() -> Settings:
    """Instance unique, mise en cache.

    Toute erreur de configuration remonte ici, au premier appel — donc au
    démarrage de l'application, pas au milieu d'une requête.
    """
    return Settings()
