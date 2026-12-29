"""Pages de créateurs, et la demande du membre (lot CR).

L'API publique n'écrit que la demande et l'accord du membre. Validation, refus et
version en ligne appartiennent à la console (droits de base, `app/admin/roles.py`).
"""

from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import utilisateur_courant
from app.db import get_session
from app.models import (
    AppUser,
    CreateurAccord,
    CreateurDemande,
    Credit,
    FicheCreateur,
    UserConsent,
    Work,
)
from app.schemas.createur import (
    CreateurIn,
    MaPageOut,
    PageCreateurOut,
    ProfilCreateurOut,
)
from app.services import catalogue, createurs

router = APIRouter(tags=["createurs"])


@router.get("/createurs/{adresse}", response_model=PageCreateurOut)
async def page(
    adresse: str, session: AsyncSession = Depends(get_session)
) -> PageCreateurOut:
    ligne = (
        await session.execute(
            select(FicheCreateur, AppUser)
            .join(AppUser, AppUser.id == FicheCreateur.user_id)
            .where(FicheCreateur.adresse == adresse, createurs.en_ligne())
        )
    ).one_or_none()
    if ligne is None:
        raise HTTPException(status_code=404, detail="Créateur introuvable.")
    fiche, compte = ligne
    oeuvres = list(
        await session.scalars(
            select(Work)
            .where(
                Work.id.in_(
                    select(Credit.work_id).where(
                        Credit.person_id == fiche.person_id_validee
                    )
                )
            )
            .order_by(Work.release_date.desc().nulls_last(), Work.id)
        )
    )
    return PageCreateurOut(
        adresse=fiche.adresse,
        nom=fiche.nom,
        texte=fiche.texte,
        lien=fiche.lien,
        lien_domaine=urlsplit(fiche.lien).hostname,
        domaines=fiche.domaines,
        oeuvres=await catalogue.cartes(session, oeuvres),
        profil=ProfilCreateurOut(id=compte.id, pseudo=compte.pseudo)
        if compte.visibilite == "public"
        else None,
    )


async def _ma_page(session: AsyncSession, d: CreateurDemande) -> MaPageOut:
    fiche = await session.get(FicheCreateur, d.user_id)
    accords = set(
        await session.scalars(
            select(CreateurAccord.empreinte).where(CreateurAccord.user_id == d.user_id)
        )
    )
    etat = createurs.etat(d, fiche, accords)
    return MaPageOut(
        **{c: getattr(d, c) for c in ("nom", "texte", "lien", "domaines", "message")},
        code=d.code,
        code_expire=d.code_expire,
        etat=etat,
        motif=fiche.motif if etat in ("refusee", "revoquee") else None,
        adresse=fiche.adresse
        if fiche and await createurs.visible(session, d.user_id)
        else None,
    )


async def _exiger(session: AsyncSession, compte: AppUser) -> CreateurDemande:
    d = await session.get(CreateurDemande, compte.id)
    if d is None:
        raise HTTPException(status_code=404, detail="Aucune demande en cours.")
    return d


@router.get("/moi/createur", response_model=MaPageOut | None)
async def ma_page(
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> MaPageOut | None:
    d = await session.get(CreateurDemande, utilisateur.id)
    return await _ma_page(session, d) if d else None


@router.put("/moi/createur", response_model=MaPageOut)
async def demander(
    donnees: CreateurIn,
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> MaPageOut:
    """Première demande ou modification. Rien n'est publié ici : la version validée
    reste en ligne jusqu'aux deux nouveaux accords."""
    await createurs.verrouiller(session, utilisateur.id)
    d = await session.get(CreateurDemande, utilisateur.id)
    valeurs = donnees.model_dump(exclude={"accord_page_publique"})
    if d is None:
        if not donnees.accord_page_publique:
            raise HTTPException(
                status_code=422,
                detail="Une page de créateur est publique : votre accord est nécessaire.",
            )
        d = CreateurDemande(
            user_id=utilisateur.id, **valeurs, **createurs.nouveau_code()
        )
        session.add(d)
        session.add(
            UserConsent(
                user_id=utilisateur.id,
                purpose=createurs.ACCORD_MEMBRE,
                policy_version=createurs.VERSION_ACCORD,
            )
        )
    else:
        if d.lien != donnees.lien:
            # Le code prouvait l'ancien lien.
            for champ, valeur in createurs.nouveau_code().items():
                setattr(d, champ, valeur)
        for champ, valeur in valeurs.items():
            setattr(d, champ, valeur)
    await session.commit()
    await session.refresh(d)
    return await _ma_page(session, d)


@router.post("/moi/createur/code", response_model=MaPageOut)
async def renouveler_code(
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> MaPageOut:
    await createurs.verrouiller(session, utilisateur.id)
    d = await _exiger(session, utilisateur)
    # La date d'envoi ne bouge pas : la demande garde sa place dans la file.
    await session.execute(
        update(CreateurDemande)
        .where(CreateurDemande.user_id == utilisateur.id)
        .values(**createurs.nouveau_code(), updated_at=CreateurDemande.updated_at)
        .execution_options(synchronize_session=False)
    )
    await session.commit()
    await session.refresh(d)
    return await _ma_page(session, d)


@router.delete("/moi/createur", status_code=204, response_model=None)
async def retirer(
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser = Depends(utilisateur_courant),
) -> None:
    """Retire l'accord : la page disparaît aussitôt, la demande est effacée."""
    await createurs.verrouiller(session, utilisateur.id)
    await _exiger(session, utilisateur)
    await session.execute(
        update(UserConsent)
        .where(
            UserConsent.user_id == utilisateur.id,
            UserConsent.purpose == createurs.ACCORD_MEMBRE,
            UserConsent.revoked_at.is_(None),
        )
        .values(revoked_at=func.now())
    )
    await session.execute(
        delete(CreateurDemande).where(CreateurDemande.user_id == utilisateur.id)
    )
    await session.commit()
