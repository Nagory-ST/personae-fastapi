"""Avis (F-11) — noter et commenter une œuvre.

C'est **la seule écriture du parcours de démonstration** (étape 6) : on note un
livre en direct et la moyenne se recalcule à l'écran. Une seule écriture, donc
une seule surface de risque pendant la présentation.

Un avis par compte et par œuvre, modifiable — la contrainte est portée par la
base (`uq_review_user_work`), pas seulement par ce code.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core import annulation
from app.core.deps import utilisateur_courant, utilisateur_optionnel
from app.db import get_session
from app.models import AppUser, Review, Work
from app.schemas.social import ActionAnnulableOut, AvisIn
from app.services import badges, catalogue, notation
from app.services import profil as profil_service

router = APIRouter(tags=["contribution"])


async def _oeuvre_par_slug(session: AsyncSession, slug: str) -> Work:
    oeuvre = (
        await session.execute(select(Work).where(Work.slug == slug))
    ).scalar_one_or_none()
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")
    return oeuvre


def _refuser_si_retire(avis: Review | None) -> None:
    """Un avis retiré par la modération ne se modifie ni ne se supprime : sinon il
    suffirait de le publier à nouveau. Il n'est plus visible que de son auteur, et
    part avec son compte."""
    if avis is not None and avis.status != notation.STATUT_COMPTABILISE:
        raise HTTPException(
            status_code=403,
            detail="Votre avis a été retiré par l’équipe de Personae : il ne peut plus être modifié.",
        )


@router.put("/works/{slug}/avis", response_model=dict)
async def enregistrer(
    slug: str,
    donnees: AvisIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> dict:
    """Crée ou met à jour son avis.

    Un PUT et non un POST : l'opération est idempotente — noter deux fois la
    même œuvre remplace la note, ça ne crée pas un doublon. Le client n'a pas
    à savoir s'il crée ou s'il modifie.
    """
    oeuvre = await _oeuvre_par_slug(session, slug)

    avis = (
        await session.execute(
            select(Review)
            .where(Review.work_id == oeuvre.id, Review.user_id == utilisateur.id)
            .with_for_update()
        )
    ).scalar_one_or_none()

    _refuser_si_retire(avis)
    if await notation.est_sa_propre_oeuvre(session, utilisateur.id, oeuvre.id):
        raise HTTPException(
            status_code=403,
            detail="Vous avez participé à cette œuvre : vous ne pouvez pas la noter.",
        )
    if avis is None:
        # Lot W : un nombre borné d'avis CRÉÉS par heure (garde-fou des badges).
        if not badges.avis_permis(utilisateur.id):
            raise HTTPException(
                status_code=429,
                detail="Trop d'avis publiés en une heure. Réessayez un peu plus tard.",
            )
        avis = Review(
            work_id=oeuvre.id,
            user_id=utilisateur.id,
            rating=donnees.rating,
            body=donnees.body,
            status="publie",
        )
        session.add(avis)
    else:
        avis.rating = donnees.rating
        avis.body = donnees.body

    await session.flush()
    await badges.noter_qualification(session, utilisateur.id, oeuvre.id)
    await session.commit()

    # La moyenne renvoyée est RECALCULÉE, jamais incrémentée : c'est ce qui
    # permet à l'écran de se mettre à jour sans jamais diverger de la base.
    moyenne, nombre = await notation.note_oeuvre(session, oeuvre.id)
    return {
        "rating": avis.rating,
        "body": avis.body,
        "rating_average": moyenne,
        "rating_count": nombre,
        "distribution": await notation.distribution(session, oeuvre.id),
    }


@router.delete("/works/{slug}/avis", response_model=ActionAnnulableOut)
async def supprimer(
    slug: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
    settings: Settings = Depends(get_settings),
) -> dict:
    oeuvre = await _oeuvre_par_slug(session, slug)
    avis = (
        await session.execute(
            select(Review)
            .where(Review.work_id == oeuvre.id, Review.user_id == utilisateur.id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if avis is None:
        raise HTTPException(status_code=404, detail="Aucun avis à supprimer.")
    _refuser_si_retire(avis)
    # L'avis restauré par « Annuler » garde son identifiant, sa date et son
    # statut de modération : il ne remonte pas en tête du fil, et un avis
    # retiré par la modération ne revient pas publié.
    jeton = annulation.creer("avis", avis, settings)
    await session.delete(avis)
    await session.commit()
    return {"message": "Avis supprimé.", "jeton_annulation": jeton}


@router.get("/users/{user_id}/avis", response_model=list[dict])
async def avis_du_compte(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    visiteur: AppUser | None = Depends(utilisateur_optionnel),
) -> list[dict]:
    titulaire = await session.get(AppUser, user_id)
    if titulaire is None or not titulaire.is_active:
        raise HTTPException(status_code=404, detail="Profil introuvable.")
    if not profil_service.visible_par(titulaire, visiteur):
        # La liste regroupée des avis d'un compte privé n'est pas servie. Ses
        # avis restent lisibles un par un sur les fiches (c'est écrit dans les
        # réglages, au moment de choisir la visibilité).
        raise HTTPException(status_code=403, detail="Ce profil est privé.")
    lignes = (
        await session.execute(
            select(Review, Work)
            .join(Work, Work.id == Review.work_id)
            .join(AppUser, AppUser.id == Review.user_id)
            .where(Review.user_id == user_id, notation.avis_comptabilises())
            .order_by(Review.created_at.desc())
        )
    ).all()
    cartes = await catalogue.cartes(session, [w for _, w in lignes])
    return [
        {
            "id": r.id,
            "rating": r.rating,
            "body": r.body,
            "created_at": r.created_at.date(),
            "work": carte,
        }
        for (r, _), carte in zip(lignes, cartes, strict=True)
    ]
