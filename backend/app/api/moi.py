"""Le compte connecté : profil, réglages, goûts, vitrine, suggestions (lot P),
badges épinglés et classement entre amis (lot K).

Toutes ces routes exigent une session (401 sinon) et n'agissent QUE sur le
compte de la session : aucun identifiant de compte n'est accepté en entrée, il
n'y a donc rien à usurper.
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import utilisateur_courant
from app.db import get_session
from app.models import (
    AppUser,
    AvatarImage,
    BadgeEpingle,
    BanniereImage,
    Genre,
    Vitrine,
    Work,
    WorkType,
)
from app.schemas.common import WorkBrefOut
from app.schemas.social import (
    AvatarChoixIn,
    BadgeOut,
    ClassementOut,
    Gouts,
    ImageImportIn,
    ProfilModifIn,
    Reglages,
    SuggestionOut,
    UtilisateurOut,
)
from app.services import avatar as avatar_service
from app.services import badges, catalogue, profil

router = APIRouter(prefix="/moi", tags=["moi"])

VITRINE_MAX = profil.VITRINE_MAX


async def _genres_connus(session: AsyncSession) -> set[str]:
    return set((await session.execute(select(Genre.slug))).scalars().all())


@router.put("/profil", response_model=UtilisateurOut)
async def modifier_profil(
    donnees: ProfilModifIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    if donnees.banniere_genre and donnees.banniere_genre not in await _genres_connus(
        session
    ):
        raise HTTPException(status_code=422, detail="Ce genre n'existe pas.")
    utilisateur.display_name = donnees.display_name
    utilisateur.bio = donnees.bio
    utilisateur.banniere_genre = donnees.banniere_genre
    utilisateur.visibilite = donnees.visibilite
    if donnees.theme_profil is not None:
        # Un nouveau dict (et non une modification en place) pour que
        # SQLAlchemy voie le changement de la colonne JSON.
        reglages = Reglages.model_validate(utilisateur.reglages or {}).model_dump()
        utilisateur.reglages = {**reglages, "theme_profil": donnees.theme_profil}
    await session.commit()
    return utilisateur


@router.put("/reglages", response_model=UtilisateurOut)
async def modifier_reglages(
    donnees: Reglages,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    # Le thème du profil s'écrit avec le profil (PUT /moi/profil) : cette route
    # le conserve, pour qu'un client qui l'omet ne le remette pas à zéro (audit T).
    theme = Reglages.model_validate(utilisateur.reglages or {}).theme_profil
    utilisateur.reglages = {
        **donnees.model_dump(exclude={"theme_profil"}),
        "theme_profil": theme,
    }
    await session.commit()
    return utilisateur


@router.put("/gouts", response_model=UtilisateurOut)
async def modifier_gouts(
    donnees: Gouts,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    types = set((await session.execute(select(WorkType.code))).scalars().all())
    inconnus = (set(donnees.types) - types) | (
        set(donnees.genres) - await _genres_connus(session)
    )
    if inconnus:
        raise HTTPException(status_code=422, detail="Domaine ou genre inconnu.")
    # Dédoublonné, ordre de saisie conservé.
    utilisateur.gouts = {
        "types": list(dict.fromkeys(donnees.types)),
        "genres": list(dict.fromkeys(donnees.genres)),
    }
    await session.commit()
    return utilisateur


async def _oeuvre(session: AsyncSession, slug: str) -> Work:
    oeuvre = (
        await session.execute(select(Work).where(Work.slug == slug))
    ).scalar_one_or_none()
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")
    return oeuvre


async def _vitrine_out(
    session: AsyncSession, utilisateur: AppUser
) -> list[WorkBrefOut]:
    return await catalogue.cartes(
        session, await profil.vitrine(session, utilisateur.id)
    )


@router.put("/vitrine/{slug}", response_model=list[WorkBrefOut])
async def epingler(
    slug: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> list[WorkBrefOut]:
    oeuvre = await _oeuvre(session, slug)
    # Verrou sur la ligne du compte : deux épinglages simultanés (double clic,
    # deux onglets) passent l'un après l'autre au lieu de se disputer la même
    # place et de finir en erreur 500 sur la contrainte d'unicité.
    await session.execute(
        select(AppUser.id).where(AppUser.id == utilisateur.id).with_for_update()
    )
    # Épinglée pendant sa mise à la corbeille, une œuvre peut avoir laissé une
    # ligne invisible (AD2) : elle ne doit pas occuper une place.
    await session.execute(
        delete(Vitrine).where(
            Vitrine.user_id == utilisateur.id,
            Vitrine.work_id.in_(
                select(Work.id).where(Work.deleted_at.is_not(None)).scalar_subquery()
            ),
        )
    )
    places = dict(
        (
            await session.execute(
                select(Vitrine.work_id, Vitrine.position).where(
                    Vitrine.user_id == utilisateur.id
                )
            )
        ).all()
    )
    if oeuvre.id in places:
        return await _vitrine_out(session, utilisateur)  # idempotent
    if len(places) >= VITRINE_MAX:
        raise HTTPException(
            status_code=409,
            detail="Votre vitrine est pleine (4 œuvres). Retirez-en une avant d'en épingler une autre.",
        )
    prises = set(places.values())
    position = next(p for p in range(1, VITRINE_MAX + 1) if p not in prises)
    session.add(Vitrine(user_id=utilisateur.id, work_id=oeuvre.id, position=position))
    await session.commit()
    return await _vitrine_out(session, utilisateur)


@router.delete("/vitrine/{slug}", response_model=list[WorkBrefOut])
async def desepingler(
    slug: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> list[WorkBrefOut]:
    oeuvre = await _oeuvre(session, slug)
    resultat = await session.execute(
        delete(Vitrine).where(
            Vitrine.user_id == utilisateur.id, Vitrine.work_id == oeuvre.id
        )
    )
    if resultat.rowcount == 0:
        raise HTTPException(
            status_code=404, detail="Cette œuvre n'est pas dans votre vitrine."
        )
    # Places renumérotées 1..n : la vitrine reste sans trou. On réécrit les
    # lignes restantes (au plus 3) plutôt que de les décaler une à une, ce qui
    # heurterait l'unicité (user, position) au passage.
    restantes = (
        await session.execute(
            select(Vitrine.work_id, Vitrine.created_at)
            .where(Vitrine.user_id == utilisateur.id)
            .order_by(Vitrine.position)
        )
    ).all()
    await session.execute(delete(Vitrine).where(Vitrine.user_id == utilisateur.id))
    # La date d'épinglage suit l'œuvre (elle date le badge « Vitrine complète »).
    for i, (work_id, depuis) in enumerate(restantes, start=1):
        session.add(
            Vitrine(
                user_id=utilisateur.id, work_id=work_id, position=i, created_at=depuis
            )
        )
    await session.commit()
    return await _vitrine_out(session, utilisateur)


@router.get("/suggestions", response_model=list[SuggestionOut])
async def mes_suggestions(
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> list[SuggestionOut]:
    return await profil.suggestions(session, utilisateur)


# --- Badges épinglés et classement (lot K) -----------------------------------


async def _verrouiller(session: AsyncSession, utilisateur: AppUser) -> None:
    await session.execute(
        select(AppUser.id).where(AppUser.id == utilisateur.id).with_for_update()
    )


async def _codes_epingles(session: AsyncSession, utilisateur: AppUser) -> list[str]:
    return list(
        (
            await session.execute(
                select(BadgeEpingle.code)
                .where(BadgeEpingle.user_id == utilisateur.id)
                .order_by(BadgeEpingle.position)
            )
        )
        .scalars()
        .all()
    )


async def _ranger_epingles(
    session: AsyncSession, utilisateur: AppUser, garder
) -> list[str]:
    """Garde les épingles retenues, renumérotées 1..n sans trou, et les renvoie.
    On réécrit les lignes (au plus 5) plutôt que de les décaler une à une, ce
    qui heurterait l'unicité (compte, place) au passage."""
    avant = await _codes_epingles(session, utilisateur)
    restants = [c for c in avant if garder(c)]
    if restants != avant:
        await session.execute(
            delete(BadgeEpingle).where(BadgeEpingle.user_id == utilisateur.id)
        )
        await session.flush()
        for i, c in enumerate(restants, start=1):
            session.add(BadgeEpingle(user_id=utilisateur.id, code=c, position=i))
        await session.flush()
    return restants


@router.put("/badges/epingles/{code}", response_model=list[BadgeOut])
async def epingler_badge(
    code: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> list[BadgeOut]:
    if not badges.badge_existe(code):
        raise HTTPException(status_code=404, detail="Badge inconnu.")
    familles = await badges.familles(session, utilisateur.id)
    if code not in badges.obtenus(familles):
        # On n'affiche que ce que l'historique justifie.
        raise HTTPException(status_code=409, detail="Ce badge n'est pas encore obtenu.")
    await _verrouiller(session, utilisateur)
    # Une épingle dont le badge a été perdu (avis supprimé) est invisible : elle
    # ne doit pas non plus occuper une place (audit du lot K).
    acquis = badges.obtenus(familles)
    places = await _ranger_epingles(session, utilisateur, garder=lambda c: c in acquis)
    if code not in places:
        if len(places) >= badges.EPINGLES_MAX:
            raise HTTPException(
                status_code=409,
                detail="Cinq badges sont déjà épinglés. Retirez-en un avant d'en épingler un autre.",
            )
        session.add(
            BadgeEpingle(user_id=utilisateur.id, code=code, position=len(places) + 1)
        )
    await session.commit()
    return await badges.epingles(session, utilisateur.id, familles)


@router.delete("/badges/epingles/{code}", response_model=list[BadgeOut])
async def desepingler_badge(
    code: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> list[BadgeOut]:
    if not badges.badge_existe(code):
        raise HTTPException(status_code=404, detail="Badge inconnu.")
    # Même verrou que le PUT : un retrait et un épinglage simultanés (double
    # clic, deux onglets) passent l'un après l'autre au lieu de finir en 500.
    await _verrouiller(session, utilisateur)
    avant = await _codes_epingles(session, utilisateur)
    if code not in avant:
        raise HTTPException(status_code=404, detail="Ce badge n'est pas épinglé.")
    await _ranger_epingles(session, utilisateur, garder=lambda c: c != code)
    await session.commit()
    return await badges.epingles(session, utilisateur.id)


@router.get("/classement", response_model=ClassementOut)
async def mon_classement(
    periode: Literal["mois", "total"] = Query("mois"),
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> ClassementOut:
    return ClassementOut(**await badges.classement(session, utilisateur, periode))


async def _seul(session: AsyncSession, utilisateur: AppUser) -> None:
    """Relit le compte sous verrou avant de toucher à son image : un import et un
    retrait par la modération passent l'un après l'autre, jamais mélangés."""
    await session.refresh(utilisateur, with_for_update=True)
    if not utilisateur.is_active:
        raise HTTPException(status_code=401, detail="Connexion requise.")


# --- Avatar (lot U) ----------------------------------------------------------


@router.put("/avatar", response_model=UtilisateurOut)
async def choisir_motif(
    donnees: AvatarChoixIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    """Choisir un motif dessiné. Une photo importée est alors SUPPRIMÉE, pas
    seulement masquée : on ne garde pas une image qui ne sert plus."""
    await _seul(session, utilisateur)
    await session.execute(
        delete(AvatarImage).where(AvatarImage.user_id == utilisateur.id)
    )
    utilisateur.avatar = donnees.motif
    utilisateur.avatar_version = None
    await session.commit()
    return utilisateur


@router.put("/avatar/image", response_model=UtilisateurOut)
async def importer_image(
    donnees: ImageImportIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    if not avatar_service.import_permis(utilisateur.id):
        raise HTTPException(
            status_code=429, detail="Trop d'imports d'image. Réessayez dans une heure."
        )
    try:
        webp, empreinte = await avatar_service.normaliser_async(donnees.donnees)
    except avatar_service.ImageRefusee as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    await _seul(session, utilisateur)
    image = await session.get(AvatarImage, utilisateur.id)
    if image is None:
        session.add(AvatarImage(user_id=utilisateur.id, webp=webp, empreinte=empreinte))
    else:
        image.webp = webp
        image.empreinte = empreinte
        image.updated_at = func.now()
    utilisateur.avatar = "image"
    utilisateur.avatar_version = empreinte
    await session.commit()
    return utilisateur


@router.delete("/avatar", response_model=UtilisateurOut)
async def retirer_avatar(
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    """Revenir au motif par défaut ; la photo éventuelle est supprimée."""
    await _seul(session, utilisateur)
    await session.execute(
        delete(AvatarImage).where(AvatarImage.user_id == utilisateur.id)
    )
    utilisateur.avatar = None
    utilisateur.avatar_version = None
    await session.commit()
    return utilisateur


# --- Bannière importée (lot U2) ------------------------------------------------


@router.put("/banniere/image", response_model=UtilisateurOut)
async def importer_banniere(
    donnees: ImageImportIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    """Même chaîne que la photo : réencodée en WebP 1500 × 500, sans
    métadonnées. Même compteur d'imports que la photo."""
    if not avatar_service.import_permis(utilisateur.id):
        raise HTTPException(
            status_code=429, detail="Trop d'imports d'image. Réessayez dans une heure."
        )
    try:
        webp, empreinte = await avatar_service.normaliser_async(
            donnees.donnees, avatar_service.BANNIERE
        )
    except avatar_service.ImageRefusee as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    await _seul(session, utilisateur)
    image = await session.get(BanniereImage, utilisateur.id)
    if image is None:
        session.add(
            BanniereImage(user_id=utilisateur.id, webp=webp, empreinte=empreinte)
        )
    else:
        image.webp = webp
        image.empreinte = empreinte
        image.updated_at = func.now()
    utilisateur.banniere_version = empreinte
    await session.commit()
    return utilisateur


@router.delete("/banniere/image", response_model=UtilisateurOut)
async def retirer_banniere(
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> AppUser:
    """Revenir à la bannière dessinée du genre ; l'image est supprimée."""
    await _seul(session, utilisateur)
    await session.execute(
        delete(BanniereImage).where(BanniereImage.user_id == utilisateur.id)
    )
    utilisateur.banniere_version = None
    await session.commit()
    return utilisateur
