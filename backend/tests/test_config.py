"""Tests de configuration — la garde fail-fast doit vraiment garder.

Ces tests existent parce qu'une configuration permissive ne se voit pas :
l'application démarre, tout a l'air normal, et le secret est vide. On vérifie
donc que le refus de démarrer est réel, pas une intention écrite en commentaire.
"""

import pytest
from pydantic import ValidationError

from app.config import Environment, ImportMode, Settings

VALID = {
    "postgres_password": "mot-de-passe-de-test",
    "jwt_secret": "x" * 64,
}


def test_configuration_valide_est_acceptee() -> None:
    settings = Settings(**VALID)
    assert settings.environment is Environment.DEMO
    assert settings.jwt_access_token_minutes == 30


def test_jwt_secret_absent_fait_echouer_le_demarrage() -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(**{**VALID, "jwt_secret": ""})


def test_jwt_secret_trop_court_est_refuse() -> None:
    """31 caractères : juste sous le seuil. Le test vise la frontière."""
    with pytest.raises(ValidationError, match="JWT_SECRET"):
        Settings(**{**VALID, "jwt_secret": "x" * 31})


def test_mot_de_passe_base_obligatoire() -> None:
    with pytest.raises(ValidationError, match="POSTGRES_PASSWORD"):
        Settings(**{**VALID, "postgres_password": ""})


def test_mode_import_par_defaut_est_frozen() -> None:
    """La démo ne doit JAMAIS pouvoir sortir sur le réseau par défaut.

    Si ce test casse un jour, c'est que quelqu'un a changé le défaut — et la
    démo est redevenue dépendante du réseau sans que personne ne le décide.
    """
    settings = Settings(**VALID)
    assert settings.import_mode is ImportMode.FROZEN
    assert settings.is_offline is True


def test_mode_lazy_autorise_le_reseau() -> None:
    settings = Settings(**VALID, import_mode="lazy")
    assert settings.is_offline is False


def test_dsn_ne_fuit_pas_dans_la_representation() -> None:
    """Le DSN contient le mot de passe : il ne doit pas se retrouver dans un log.

    On vérifie que le mot de passe n'apparaît pas dans `repr(settings)`, qui
    est ce qui finit dans une trace d'exception.
    """
    settings = Settings(**VALID)
    assert "mot-de-passe-de-test" in settings.database_url  # il y est, normal
    assert "mot-de-passe-de-test" not in repr(settings)


# --------------------------------------------------------------------------
# Mode « démo partagée » (shared) — les durcissements doivent réellement
# s'activer, sinon le mode n'est qu'un mot dans un fichier.
# --------------------------------------------------------------------------


def test_mode_demo_reste_ouvert() -> None:
    settings = Settings(**VALID, environment="demo")
    assert settings.is_exposed is False
    assert settings.inscription_ouverte is True


def test_mode_shared_est_expose_et_ferme_l_inscription() -> None:
    """Dès que quelqu'un d'autre peut atteindre le service, tout se durcit.

    L'inscription se ferme parce qu'un compte réel déclencherait l'obligation
    d'effacement RGPD self-service, non implémentée en démonstration.
    """
    settings = Settings(**VALID, environment="shared")
    assert settings.is_exposed is True
    assert settings.inscription_ouverte is False


def test_mode_production_est_expose() -> None:
    settings = Settings(**VALID, environment="production")
    assert settings.is_exposed is True
    assert settings.inscription_ouverte is False


def test_mode_inconnu_est_refuse() -> None:
    """Une faute de frappe dans ENVIRONMENT ne doit pas retomber en silence
    sur le mode le plus ouvert."""
    with pytest.raises(ValidationError):
        Settings(**VALID, environment="partage")
