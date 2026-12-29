"""Accueil — sélections éditoriales et fil des comptes suivis.

Premier écran de la démonstration. **Chronologique, sans aucun algorithme
d'engagement** : c'est un parti pris explicite du périmètre, présenté comme tel
au commanditaire (`06-perimetre-DEMO.md` §2).

Un visiteur non connecté n'a personne à suivre : plutôt qu'un fil vide, il
reçoit une découverte du catalogue. Un écran mort au premier contact est le
pire endroit où en avoir un.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import utilisateur_optionnel
from app.db import get_session
from app.models import AppUser, Follow, Review, Theme, Work, WorkRelation, WorkTheme
from app.models.sourcing import ExternalRef, ExternalSource
from app.schemas.common import SourceUtiliseeOut
from app.schemas.social import AccueilOut, ActiviteOut, ThemeOut
from app.services import catalogue, createurs, notation

router = APIRouter(tags=["accueil"])


@router.get("/accueil", response_model=AccueilOut)
async def accueil(
    limite_activite: int = Query(default=12, ge=1, le=50),
    session: AsyncSession = Depends(get_session),
    utilisateur: AppUser | None = Depends(utilisateur_optionnel),
) -> AccueilOut:
    libelles = await catalogue.libelles_types(session)

    themes = list(
        (
            await session.execute(
                select(Theme)
                .where(Theme.is_published.is_(True))
                .order_by(Theme.sort_order, Theme.slug)
            )
        )
        .scalars()
        .all()
    )

    par_theme: list[tuple[Theme, list[Work]]] = []
    for theme in themes:
        oeuvres = list(
            (
                await session.execute(
                    select(Work)
                    .join(WorkTheme, WorkTheme.work_id == Work.id)
                    .where(WorkTheme.theme_id == theme.id)
                    .order_by(WorkTheme.position, Work.id)
                )
            )
            .scalars()
            .all()
        )
        if oeuvres:  # publiée mais vidée (ou tout à la corbeille) : rien à montrer
            par_theme.append((theme, oeuvres))
    liens = await _liens_adaptation(session, [w for _, ws in par_theme for w in ws])
    selections = [
        ThemeOut(
            slug=theme.slug,
            label=theme.label,
            description=theme.description,
            oeuvres=await catalogue.cartes(session, oeuvres, libelles),
            paires=_paires(oeuvres, liens),
        )
        for theme, oeuvres in par_theme
    ]

    activite: list[ActiviteOut] = []
    decouverte = []

    if utilisateur is not None:
        suivis = select(Follow.followee_id).where(Follow.follower_id == utilisateur.id)
        lignes = (
            await session.execute(
                select(Review, AppUser, Work)
                .join(AppUser, AppUser.id == Review.user_id)
                .join(Work, Work.id == Review.work_id)
                .where(
                    Review.user_id.in_(suivis),
                    notation.avis_comptabilises(),
                    # Lot P (audit) : un compte PRIVÉ n'alimente aucun fil. Sinon
                    # le fil reconstituerait la liste de ses avis, que son
                    # profil refuse justement de servir.
                    AppUser.visibilite == "public",
                )
                .order_by(Review.created_at.desc(), Review.id)
                .limit(limite_activite)
            )
        ).all()
        cartes = await catalogue.cartes(session, [w for _, _, w in lignes], libelles)
        pages = await createurs.adresses_publiques(
            session, (a.id for _, a, _ in lignes)
        )
        activite = [
            ActiviteOut(
                auteur_pseudo=auteur.pseudo,
                auteur_id=auteur.id,
                auteur_createur=pages.get(auteur.id),
                rating=avis.rating,
                body=avis.body,
                created_at=avis.created_at.date(),
                work=carte,
            )
            for (avis, auteur, _), carte in zip(lignes, cartes, strict=True)
        ]

    if not activite:
        # Repli : les œuvres les mieux notées ayant au moins deux avis. Le seuil
        # évite qu'une œuvre notée une seule fois à 10 domine la découverte.
        moyenne = (
            select(
                Review.work_id.label("wid"),
                func.avg(Review.rating).label("moy"),
                func.count(Review.id).label("nb"),
            )
            .join(AppUser, AppUser.id == Review.user_id)
            .where(notation.avis_comptabilises())
            .group_by(Review.work_id)
            .having(func.count(Review.id) >= 2)
            .subquery()
        )
        oeuvres = list(
            (
                await session.execute(
                    select(Work)
                    .join(moyenne, moyenne.c.wid == Work.id)
                    .order_by(moyenne.c.moy.desc(), Work.title_norm, Work.id)
                    .limit(12)
                )
            )
            .scalars()
            .all()
        )
        decouverte = await catalogue.cartes(session, oeuvres, libelles)

    return AccueilOut(selections=selections, activite=activite, decouverte=decouverte)


async def _liens_adaptation(session: AsyncSession, oeuvres: list[Work]) -> set[tuple]:
    """Liens [origine, adaptation] entre ces œuvres, en UNE requête pour toutes
    les sélections.

    Le lien est stocké dans un seul sens (« adapte_de » : l'adaptation pointe
    vers l'origine ; « adapte_en » : l'inverse) ; on le remet à l'endroit.
    """
    ids = {w.id for w in oeuvres}
    if len(ids) < 2:
        return set()
    liens = (
        await session.execute(
            select(WorkRelation).where(
                WorkRelation.from_work_id.in_(ids),
                WorkRelation.to_work_id.in_(ids),
                WorkRelation.relation_type_code.in_(("adapte_de", "adapte_en")),
            )
        )
    ).scalars()
    return {
        (lien.to_work_id, lien.from_work_id)
        if lien.relation_type_code == "adapte_de"
        else (lien.from_work_id, lien.to_work_id)
        for lien in liens
    }


def _paires(oeuvres: list[Work], liens: set[tuple]) -> list[tuple[str, str]]:
    """Paires dont les deux œuvres sont dans cette sélection, dans son ordre."""
    rang = {w.id: i for i, w in enumerate(oeuvres)}
    par_id = {w.id: w for w in oeuvres}
    dedans = sorted(
        (p for p in liens if p[0] in rang and p[1] in rang),
        key=lambda p: (rang[p[0]], rang[p[1]]),
    )
    return [(par_id[o].slug, par_id[a].slug) for o, a in dedans]


@router.get("/sources", response_model=list[SourceUtiliseeOut])
async def sources(
    session: AsyncSession = Depends(get_session),
) -> list[SourceUtiliseeOut]:
    """Sources RÉELLEMENT présentes dans le catalogue, avec leur mention.

    Calculé depuis la base, jamais écrit en dur dans le front : quand le
    catalogue changera de source (lot F), le pied de page suivra seul, sans
    risque de citer une source qu'on n'utilise plus ou d'en oublier une.
    """
    nombre = func.count(func.distinct(ExternalRef.work_id)).label("nb")
    lignes = (
        await session.execute(
            select(ExternalSource, nombre)
            .join(ExternalRef, ExternalRef.source_code == ExternalSource.code)
            .where(ExternalRef.work_id.is_not(None))
            .group_by(ExternalSource.code)
            .order_by(nombre.desc(), ExternalSource.code)
        )
    ).all()
    return [
        SourceUtiliseeOut(
            code=s.code,
            label=s.label,
            attribution_text=s.attribution_text,
            nb_oeuvres=n,
        )
        for s, n in lignes
    ]
