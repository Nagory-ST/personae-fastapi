"""Collection (F-12) et follows (F-13)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core import annulation
from app.core.deps import super_admin, utilisateur_courant, utilisateur_optionnel
from app.db import get_session
from app.models import (
    AdminActionLog,
    AppUser,
    AvatarImage,
    BanniereImage,
    CollectionEntry,
    Follow,
    Review,
    Work,
    WorkType,
)
from app.schemas.common import MessageOut
from app.schemas.social import (
    ActionAnnulableOut,
    BadgesOut,
    CollectionIn,
    MotifModerationIn,
    ProfilOut,
    Reglages,
)
from app.services import avatar as avatar_service
from app.services import badges as badges_service
from app.services import catalogue, notation
from app.services import profil as profil_service

router = APIRouter(tags=["contribution"])


@router.get("/collection", response_model=dict)
async def ma_collection(
    type_oeuvre: str | None = Query(default=None, alias="type"),
    statut: str | None = Query(default=None, pattern="^(to_consume|consumed|dropped)$"),
    coup_de_coeur: bool = False,
    tri: str = Query(
        default="ajout", pattern="^(ajout|titre|titre_desc|sortie_recente|sortie_ancienne)$"
    ),
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> dict:
    requete = (
        select(CollectionEntry, Work)
        .join(Work, Work.id == CollectionEntry.work_id)
        .where(CollectionEntry.user_id == utilisateur.id)
    )
    if type_oeuvre:
        requete = requete.where(Work.work_type_code == type_oeuvre)
    if statut:
        requete = requete.where(CollectionEntry.status == statut)
    if coup_de_coeur:
        requete = requete.where(CollectionEntry.is_highlight.is_(True))

    ordre = {
        "ajout": [CollectionEntry.added_at.desc()],
        "titre": [Work.title_norm],
        "titre_desc": [Work.title_norm.desc()],
        "sortie_recente": [Work.release_date.desc().nulls_last()],
        "sortie_ancienne": [Work.release_date.asc().nulls_last()],
    }[tri]
    lignes = (
        await session.execute(requete.order_by(*ordre, Work.id))
    ).all()
    cartes = await catalogue.cartes(session, [w for _, w in lignes])

    return {
        "items": [
            {
                "id": e.id,
                "statut": e.status,
                "is_favorite": e.is_favorite,
                "is_highlight": e.is_highlight,
                "consumed_at": e.consumed_at.date() if e.consumed_at else None,
                "work": carte,
            }
            for (e, _), carte in zip(lignes, cartes, strict=True)
        ],
        # Le total renvoyé est celui de la requête filtrée : il correspond
        # exactement à ce qui est affiché. Un compteur global au-dessus d'une
        # liste filtrée est le défaut relevé dans les maquettes.
        "total": len(lignes),
    }


@router.put("/works/{slug}/collection", response_model=dict)
async def enregistrer(
    slug: str,
    donnees: CollectionIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
    settings: Settings = Depends(get_settings),
) -> dict:
    oeuvre = (
        await session.execute(
            select(Work).where(Work.attributes["slug"].astext == slug)
        )
    ).scalar_one_or_none()
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")

    entree = (
        await session.execute(
            select(CollectionEntry).where(
                CollectionEntry.work_id == oeuvre.id,
                CollectionEntry.user_id == utilisateur.id,
            )
        )
    ).scalar_one_or_none()

    # Instantané AVANT modification : « Annuler » remettra la date de visionnage
    # et les coups de cœur tels qu'ils étaient.
    jeton = annulation.creer("collection", entree, settings) if entree else None

    # La base impose la cohérence entre le statut et la date de consommation
    # (`ck_collection_consumed_coherent`). On la respecte ici plutôt que de
    # laisser l'utilisateur se heurter à une erreur de contrainte.
    consomme_le = datetime.now(UTC) if donnees.statut == "consumed" else None

    if entree is None:
        entree = CollectionEntry(
            work_id=oeuvre.id,
            user_id=utilisateur.id,
            status=donnees.statut,
            is_favorite=bool(donnees.is_favorite),
            is_highlight=bool(donnees.is_highlight),
            consumed_at=consomme_le,
        )
        session.add(entree)
    else:
        # Une œuvre déjà marquée « vue » conserve sa date d'origine : la
        # réécrire ferait mentir l'historique du profil.
        if entree.status != "consumed" or donnees.statut != "consumed":
            entree.consumed_at = consomme_le
        entree.status = donnees.statut
        if donnees.is_favorite is not None:
            entree.is_favorite = donnees.is_favorite
        if donnees.is_highlight is not None:
            entree.is_highlight = donnees.is_highlight

    await session.flush()
    await badges_service.noter_qualification(session, utilisateur.id, oeuvre.id)
    await session.commit()
    return {
        "statut": entree.status,
        "is_favorite": entree.is_favorite,
        "is_highlight": entree.is_highlight,
        "jeton_annulation": jeton,
    }


@router.delete("/works/{slug}/collection", response_model=ActionAnnulableOut)
async def retirer(
    slug: str,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
    settings: Settings = Depends(get_settings),
) -> dict:
    oeuvre = (
        await session.execute(
            select(Work).where(Work.attributes["slug"].astext == slug)
        )
    ).scalar_one_or_none()
    if oeuvre is None:
        raise HTTPException(status_code=404, detail="Œuvre introuvable.")
    entree = (
        await session.execute(
            select(CollectionEntry).where(
                CollectionEntry.work_id == oeuvre.id,
                CollectionEntry.user_id == utilisateur.id,
            )
        )
    ).scalar_one_or_none()
    if entree is None:
        raise HTTPException(
            status_code=404, detail="Cette œuvre n'est pas dans votre collection."
        )
    jeton = annulation.creer("collection", entree, settings)
    await session.delete(entree)
    await session.commit()
    return {"message": "Retiré de la collection.", "jeton_annulation": jeton}


@router.get("/users/{user_id}/profil", response_model=ProfilOut)
async def profil(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    visiteur: AppUser | None = Depends(utilisateur_optionnel),
) -> ProfilOut:
    """Profil public — **chaque chiffre est calculé, aucun n'est stocké**.

    C'est l'écran où l'incohérence se voyait le plus dans les maquettes. Toutes
    les valeurs ci-dessous sortent de la même base que les listes affichées
    ailleurs : elles ne peuvent pas diverger (CA-D3).
    """
    utilisateur = (
        await session.execute(select(AppUser).where(AppUser.id == user_id))
    ).scalar_one_or_none()
    if utilisateur is None or not utilisateur.is_active:
        raise HTTPException(status_code=404, detail="Profil introuvable.")

    est_moi = visiteur is not None and visiteur.id == user_id
    if not profil_service.visible_par(utilisateur, visiteur):
        # Profil privé vu par un tiers : l'identité seule. Ni statistique, ni
        # œuvre, ni bio — ce qu'on ne renvoie pas ne peut pas fuiter.
        return ProfilOut(
            id=utilisateur.id,
            pseudo=utilisateur.pseudo,
            display_name=utilisateur.display_name,
            prive=True,
            visibilite="prive",
            avatar=avatar_service.vue_avatar(utilisateur, visible=False),
        )

    nb_avis = (
        await session.execute(
            select(func.count(Review.id)).where(
                Review.user_id == user_id, Review.status == notation.STATUT_COMPTABILISE
            )
        )
    ).scalar_one()
    moyenne = (
        await session.execute(
            select(func.round(func.avg(Review.rating), 1)).where(
                Review.user_id == user_id, Review.status == notation.STATUT_COMPTABILISE
            )
        )
    ).scalar_one()
    nb_collection = (
        await session.execute(
            select(func.count(CollectionEntry.id)).where(
                CollectionEntry.user_id == user_id
            )
        )
    ).scalar_one()
    nb_vus = (
        await session.execute(
            select(func.count(CollectionEntry.id)).where(
                CollectionEntry.user_id == user_id,
                CollectionEntry.status == "consumed",
            )
        )
    ).scalar_one()

    repartition = dict(
        (
            await session.execute(
                select(WorkType.label, func.count(CollectionEntry.id))
                .join(Work, Work.work_type_code == WorkType.code)
                .join(CollectionEntry, CollectionEntry.work_id == Work.id)
                .where(CollectionEntry.user_id == user_id)
                .group_by(WorkType.label, WorkType.sort_order)
                .order_by(WorkType.sort_order)
            )
        ).all()
    )

    coups_de_coeur = list(
        (
            await session.execute(
                select(Work)
                .join(CollectionEntry, CollectionEntry.work_id == Work.id)
                .where(
                    CollectionEntry.user_id == user_id,
                    CollectionEntry.is_highlight.is_(True),
                )
                .order_by(CollectionEntry.added_at.desc())
                .limit(8)
            )
        )
        .scalars()
        .all()
    )

    nb_abonnements = (
        await session.execute(
            select(func.count())
            .select_from(Follow)
            .where(Follow.follower_id == user_id)
        )
    ).scalar_one()
    nb_abonnes = (
        await session.execute(
            select(func.count())
            .select_from(Follow)
            .where(Follow.followee_id == user_id)
        )
    ).scalar_one()

    je_le_suis = None
    if visiteur is not None and visiteur.id != user_id:
        je_le_suis = (
            await session.execute(
                select(Follow).where(
                    Follow.follower_id == visiteur.id, Follow.followee_id == user_id
                )
            )
        ).scalar_one_or_none() is not None

    familles = await badges_service.familles(session, user_id)

    return ProfilOut(
        id=utilisateur.id,
        pseudo=utilisateur.pseudo,
        display_name=utilisateur.display_name,
        est_moi=est_moi,
        badges_epingles=await badges_service.epingles(session, user_id, familles),
        nb_badges=len(badges_service.obtenus(familles)),
        nb_badges_total=badges_service.NB_BADGES,
        visibilite=utilisateur.visibilite,
        banniere_genre=utilisateur.banniere_genre,
        theme_profil=Reglages.model_validate(utilisateur.reglages or {}).theme_profil,
        avatar=avatar_service.vue_avatar(utilisateur, visible=True),
        banniere_version=utilisateur.banniere_version,  # privé : sorti plus haut
        vitrine=await catalogue.cartes(session, await profil_service.vitrine(session, user_id)),
        gouts=await profil_service.stats_gouts(session, user_id),
        bio=utilisateur.bio,
        nb_avis=nb_avis,
        nb_collection=nb_collection,
        nb_vus=nb_vus,
        note_moyenne=moyenne,
        repartition=repartition,
        coups_de_coeur=await catalogue.cartes(session, coups_de_coeur),
        nb_abonnements=nb_abonnements,
        nb_abonnes=nb_abonnes,
        je_le_suis=je_le_suis,
    )


@router.get("/users/{user_id}/badges", response_model=BadgesOut)
async def badges_du_compte(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    visiteur: AppUser | None = Depends(utilisateur_optionnel),
) -> BadgesOut:
    """Tous les badges d'un compte, obtenus ou à venir, avec la progression.
    Mêmes règles d'accès que la liste des avis : 404 si désactivé, 403 si privé."""
    titulaire = await session.get(AppUser, user_id)
    if titulaire is None or not titulaire.is_active:
        raise HTTPException(status_code=404, detail="Profil introuvable.")
    if not profil_service.visible_par(titulaire, visiteur):
        raise HTTPException(status_code=403, detail="Ce profil est privé.")
    familles = await badges_service.familles(session, user_id)
    return BadgesOut(
        familles=familles,
        epingles=await badges_service.epingles(session, user_id, familles),
        epingles_max=badges_service.EPINGLES_MAX,
    )


@router.put("/users/{user_id}/suivre", response_model=MessageOut)
async def suivre(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> dict:
    if user_id == utilisateur.id:
        raise HTTPException(
            status_code=400, detail="On ne peut pas se suivre soi-même."
        )
    cible = (
        await session.execute(select(AppUser).where(AppUser.id == user_id))
    ).scalar_one_or_none()
    if cible is None or not cible.is_active:
        raise HTTPException(status_code=404, detail="Compte introuvable.")
    if cible.visibilite != "public":
        # Suivre un compte privé exigerait son accord (demande d'abonnement,
        # lot G). En attendant : refus net, plutôt qu'un abonnement imposé.
        raise HTTPException(status_code=403, detail="Ce compte est privé : on ne peut pas s'y abonner.")

    existe = (
        await session.execute(
            select(Follow).where(
                Follow.follower_id == utilisateur.id, Follow.followee_id == user_id
            )
        )
    ).scalar_one_or_none()
    if existe is None:
        session.add(Follow(follower_id=utilisateur.id, followee_id=user_id))
        await session.commit()
    return {"message": f"Vous suivez {cible.pseudo}."}


@router.delete("/users/{user_id}/suivre", response_model=MessageOut)
async def ne_plus_suivre(
    user_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> dict:
    lien = (
        await session.execute(
            select(Follow).where(
                Follow.follower_id == utilisateur.id, Follow.followee_id == user_id
            )
        )
    ).scalar_one_or_none()
    if lien is not None:
        await session.delete(lien)
        await session.commit()
    return {"message": "Abonnement retiré."}


# --- Avatar (lot U) ----------------------------------------------------------


async def _servir_image(
    user_id: uuid.UUID,
    request: Request,
    session: AsyncSession,
    visiteur: AppUser | None,
    modele: type[AvatarImage] | type[BanniereImage],
) -> Response:
    """Une image importée d'un compte (photo ou bannière), si elle existe et si
    son profil est lisible par qui la demande. 404 dans tous les autres cas,
    sans dire lequel."""
    introuvable = HTTPException(status_code=404, detail="Image introuvable.")
    utilisateur = await session.get(AppUser, user_id)
    if (
        utilisateur is None
        or not utilisateur.is_active
        or not profil_service.visible_par(utilisateur, visiteur)
    ):
        raise introuvable
    if modele is AvatarImage and utilisateur.avatar != "image":
        raise introuvable
    if modele is BanniereImage and not utilisateur.banniere_version:
        raise introuvable
    image = await session.get(modele, user_id)
    if image is None:
        raise introuvable
    etag = f'"{image.empreinte}"'
    # Jamais dans un cache partagé, et revalidée à chaque affichage : un profil
    # repassé en privé cesse aussitôt de la montrer. Profil privé (vu par son
    # seul titulaire) : pas même dans le cache disque (poste partagé).
    cache = "private, no-store" if utilisateur.visibilite == "prive" else "private, no-cache"
    entetes = {"ETag": etag, "Cache-Control": cache, "X-Content-Type-Options": "nosniff"}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=entetes)
    return Response(content=image.webp, media_type="image/webp", headers=entetes)


@router.get("/users/{user_id}/avatar", response_class=Response)
async def avatar_image(
    user_id: uuid.UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
    visiteur: AppUser | None = Depends(utilisateur_optionnel),
) -> Response:
    return await _servir_image(user_id, request, session, visiteur, AvatarImage)


@router.get("/users/{user_id}/banniere", response_class=Response)
async def banniere_image(
    user_id: uuid.UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
    visiteur: AppUser | None = Depends(utilisateur_optionnel),
) -> Response:
    return await _servir_image(user_id, request, session, visiteur, BanniereImage)


@router.delete("/admin/users/{user_id}/avatar", response_model=MessageOut)
async def moderer_avatar(
    user_id: uuid.UUID,
    donnees: MotifModerationIn,
    session: AsyncSession = Depends(get_session),
    admin: AppUser = Depends(super_admin),
) -> MessageOut:
    """Modération : retirer la photo d'un compte (contenu signalé). Toujours
    motivée et journalisée ; le compte revient à son motif par défaut."""
    # Le motif voyage dans le corps, pas dans l'URL : il ne finit pas dans
    # les journaux d'accès du proxy.
    utilisateur = await session.get(AppUser, user_id)
    if utilisateur is None or utilisateur.avatar != "image":
        raise HTTPException(status_code=404, detail="Aucune photo à retirer.")
    await session.execute(delete(AvatarImage).where(AvatarImage.user_id == user_id))
    utilisateur.avatar = None
    utilisateur.avatar_version = None
    session.add(
        AdminActionLog(
            actor_id=admin.id,
            action_code="avatar_retire",
            target_type="app_user",
            target_id=user_id,
            motive=donnees.motif,
        )
    )
    await session.commit()
    return MessageOut(message="Photo retirée.")


@router.delete("/admin/users/{user_id}/banniere", response_model=MessageOut)
async def moderer_banniere(
    user_id: uuid.UUID,
    donnees: MotifModerationIn,
    session: AsyncSession = Depends(get_session),
    admin: AppUser = Depends(super_admin),
) -> MessageOut:
    """Modération (U2) : retirer la bannière importée d'un compte ; motivée et
    journalisée. Le compte revient à la bannière dessinée de son genre."""
    utilisateur = await session.get(AppUser, user_id)
    if utilisateur is None or not utilisateur.banniere_version:
        raise HTTPException(status_code=404, detail="Aucune bannière à retirer.")
    await session.execute(delete(BanniereImage).where(BanniereImage.user_id == user_id))
    utilisateur.banniere_version = None
    session.add(
        AdminActionLog(
            actor_id=admin.id,
            action_code="banniere_retiree",
            target_type="app_user",
            target_id=user_id,
            motive=donnees.motif,
        )
    )
    await session.commit()
    return MessageOut(message="Bannière retirée.")
