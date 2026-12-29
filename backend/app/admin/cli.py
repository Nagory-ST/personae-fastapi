"""Comptes de la console, en ligne de commande SEULEMENT (lot AD1).

    docker compose exec admin-api python -m app.admin.cli creer --email … --nom …

Aucune page ne crée de compte admin : il faut un accès au serveur.
"""

from __future__ import annotations

import argparse
import asyncio
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin import otp
from app.admin.auth import cles_essais, journaliser
from app.admin.config import get_reglages
from app.admin.db import get_moteur, nouvelle_session
from app.core.security import hacher_mot_de_passe
from app.models import (
    AdminAccount,
    AdminCodeSecours,
    AdminEssai,
    AdminSession,
    AppUser,
    CreateurAccord,
    FicheCreateur,
)

DELAI_ACTIVATION = timedelta(hours=24)


def _acces_provisoire(compte: uuid.UUID) -> tuple[str, dict]:
    mdp = secrets.token_urlsafe(15)
    return mdp, {
        "password_hash": hacher_mot_de_passe(mdp),
        "totp_secret": otp.chiffrer(
            otp.nouveau_secret(), compte, get_reglages().cle_totp
        ),
        "totp_dernier_pas": None,
        "active_le": None,
        "activation_avant": datetime.now(UTC) + DELAI_ACTIVATION,
    }


async def _compte(session: AsyncSession, email: str) -> AdminAccount | None:
    return (
        await session.execute(
            select(AdminAccount).where(func.lower(AdminAccount.email) == email.lower())
        )
    ).scalar_one_or_none()


async def _exiger(session: AsyncSession, email: str) -> AdminAccount:
    compte = await _compte(session, email)
    if compte is None:
        raise SystemExit("Aucun compte admin avec cet e-mail.")
    return compte


async def creer(session: AsyncSession, email: str, nom: str) -> str:
    email, nom = email.strip(), nom.strip()
    if "@" not in email or not nom:
        raise SystemExit("E-mail et nom obligatoires.")
    if await _compte(session, email):
        raise SystemExit("Ce compte existe déjà (voir : reinitialiser).")
    identifiant = uuid.uuid4()
    mdp, acces = _acces_provisoire(identifiant)
    session.add(AdminAccount(id=identifiant, email=email, nom=nom, **acces))
    await session.flush()
    journaliser(session, identifiant, "compte_cree")
    await session.commit()
    return mdp


async def reinitialiser(session: AsyncSession, email: str) -> str:
    """Téléphone et codes perdus : tout est refait, les sessions tombent."""
    compte = await _exiger(session, email)
    mdp, acces = _acces_provisoire(compte.id)
    await session.execute(
        update(AdminAccount)
        .where(AdminAccount.id == compte.id)
        .values(**acces, is_active=True)
    )
    for modele in (AdminSession, AdminCodeSecours):
        await session.execute(delete(modele).where(modele.account_id == compte.id))
    # Un compte bloqué par trop d'essais repart de zéro, lui aussi.
    cles = [otp.empreinte(c) for c in cles_essais(compte)]
    await session.execute(delete(AdminEssai).where(AdminEssai.cle.in_(cles)))
    journaliser(session, compte.id, "compte_reinitialise")
    await session.commit()
    return mdp


async def desactiver(session: AsyncSession, email: str) -> None:
    compte = await _exiger(session, email)
    await session.execute(
        update(AdminAccount).where(AdminAccount.id == compte.id).values(is_active=False)
    )
    await session.execute(
        delete(AdminSession).where(AdminSession.account_id == compte.id)
    )
    await _oublier_accords(session, compte.id)
    journaliser(session, compte.id, "compte_desactive")
    await session.commit()


async def _oublier_accords(session: AsyncSession, compte: uuid.UUID) -> None:
    """Ses accords ne comptent plus sur une demande en attente. Ceux d'une version en
    ligne restent : la console signale qu'un fondateur manque."""
    await session.execute(
        delete(CreateurAccord).where(
            CreateurAccord.admin_id == compte,
            ~exists().where(
                FicheCreateur.user_id == CreateurAccord.user_id,
                FicheCreateur.empreinte_validee == CreateurAccord.empreinte,
            ),
        )
    )


async def fondateur(session: AsyncSession, email: str, oui: bool) -> None:
    """Droit de valider les créateurs (lot CR), à deux. Jamais donné par une page."""
    compte = await _exiger(session, email)
    await session.execute(
        update(AdminAccount).where(AdminAccount.id == compte.id).values(fondateur=oui)
    )
    if not oui:
        await _oublier_accords(session, compte.id)
    journaliser(session, compte.id, "fondateur_nomme" if oui else "fondateur_retire")
    await session.commit()


async def lien(session: AsyncSession, pseudo: str, afficher: bool) -> None:
    """Montre ou retire le lien « Console » d'un compte PERSONAE. Ne donne
    aucun droit : la console demande ensuite un compte admin et un code OTP."""
    touche = (
        await session.execute(
            update(AppUser)
            .where(func.lower(AppUser.pseudo) == pseudo.lower())
            .values(lien_console=afficher)
            .returning(AppUser.id)
            .execution_options(synchronize_session=False)
        )
    ).scalar_one_or_none()
    if touche is None:
        raise SystemExit("Aucun compte Personae avec ce pseudo.")
    await session.commit()


def _montrer(mdp: str) -> None:
    print(f"Mot de passe provisoire (valable 24 h) : {mdp}")
    print("À la première connexion : nouveau mot de passe, puis QR code à scanner.")


async def executer(a: argparse.Namespace) -> None:
    async with nouvelle_session() as session:
        if a.commande == "creer":
            _montrer(await creer(session, a.email, a.nom))
        elif a.commande == "reinitialiser":
            _montrer(await reinitialiser(session, a.email))
        elif a.commande == "desactiver":
            await desactiver(session, a.email)
            print("Compte désactivé, sessions fermées.")
        elif a.commande == "fondateur":
            await fondateur(session, a.email, not a.retirer)
            print("Fondateur retiré." if a.retirer else "Fondateur nommé.")
        elif a.commande == "lien":
            await lien(session, a.pseudo, not a.retirer)
            print("Lien retiré." if a.retirer else "Lien affiché.")
        else:
            for c in await session.scalars(
                select(AdminAccount).order_by(AdminAccount.nom)
            ):
                etat = (
                    "désactivé"
                    if not c.is_active
                    else "actif"
                    if c.active_le
                    else "à activer"
                )
                role = " · fondateur" if c.fondateur else ""
                print(f"{c.nom} · {c.email} · {etat}{role}")
    await get_moteur().dispose()


def main() -> None:
    p = argparse.ArgumentParser(description="Comptes de la console Personae")
    s = p.add_subparsers(dest="commande", required=True)
    s.add_parser("lister")
    for nom in ("creer", "reinitialiser", "desactiver", "fondateur"):
        c = s.add_parser(nom)
        c.add_argument("--email", required=True)
        if nom == "creer":
            c.add_argument("--nom", required=True)
        if nom == "fondateur":
            c.add_argument("--retirer", action="store_true")
    c = s.add_parser("lien", help="lien « Console » sur un compte Personae")
    c.add_argument("--pseudo", required=True)
    c.add_argument("--retirer", action="store_true")
    asyncio.run(executer(p.parse_args()))


if __name__ == "__main__":
    main()
