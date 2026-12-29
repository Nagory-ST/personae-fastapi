"""Genres et sélections de l'accueil (lot AD2b)."""

from __future__ import annotations

import re
import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import Admin, Entree, Session, journaliser
from app.admin.commun import (
    Code,
    EmpreinteIn,
    HistoriqueOut,
    conflit,
    empreinte,
    historique,
)
from app.admin.oeuvres import _verrouiller
from app.core.textes import une_ligne
from app.models import Genre, Theme, Work, WorkGenre, WorkTheme
from app.services.recherche import normaliser

router = APIRouter()


def _liste_changee() -> HTTPException:
    return HTTPException(
        status_code=409,
        detail="Cette liste a changé pendant votre saisie. Rechargez la page.",
    )


def _libelle(v: str) -> str:
    propre = une_ligne(v)
    if not propre:
        raise ValueError("Nom obligatoire.")
    return propre


# --- Genres ------------------------------------------------------------------------


class GenreIn(Entree):
    code: str = Field(max_length=60)
    label: str = Field(max_length=60)

    _propre = field_validator("label")(_libelle)


class GenresIn(Entree):
    """La liste entière, dans l'ordre voulu. Ni ajout ni retrait : chaque genre a
    ses couleurs et ses motifs dans le code."""

    genres: list[GenreIn] = Field(max_length=100)
    empreinte: str = Field(max_length=32)


class GenreOut(BaseModel):
    code: str
    label: str
    oeuvres: int


class GenresOut(BaseModel):
    genres: list[GenreOut]
    empreinte: str


def _empreinte_genres(genres: list[Genre]) -> str:
    return empreinte([(g.slug, g.label) for g in genres])


async def _genres(session: AsyncSession, verrou: bool = False) -> list[Genre]:
    requete = select(Genre).order_by(Genre.sort_order, Genre.slug)
    if verrou:
        # Le même ordre de verrou pour tous, puis relecture dans l'ordre affiché.
        await session.execute(select(Genre.id).order_by(Genre.id).with_for_update())
        requete = requete.execution_options(populate_existing=True)
    return list(await session.scalars(requete))


@router.get("/genres", response_model=GenresOut)
async def lire_genres(session: Session, _: Admin) -> GenresOut:
    genres = await _genres(session)
    comptes = dict(
        (
            await session.execute(
                select(WorkGenre.genre_id, func.count())
                .join(Work, Work.id == WorkGenre.work_id)
                .where(Work.deleted_at.is_(None))
                .group_by(WorkGenre.genre_id)
            )
        ).all()
    )
    return GenresOut(
        genres=[
            GenreOut(code=g.slug, label=g.label, oeuvres=comptes.get(g.id, 0))
            for g in genres
        ],
        empreinte=_empreinte_genres(genres),
    )


@router.put("/genres", response_model=GenresOut)
async def ecrire_genres(donnees: GenresIn, session: Session, admin: Admin) -> GenresOut:
    genres = await _genres(session, verrou=True)
    if _empreinte_genres(genres) != donnees.empreinte:
        raise _liste_changee()
    codes = [g.code for g in donnees.genres]
    if sorted(codes) != sorted(g.slug for g in genres):
        raise HTTPException(status_code=422, detail="Liste de genres incomplète.")
    if len({normaliser(g.label) for g in donnees.genres}) != len(codes):
        raise HTTPException(status_code=422, detail="Deux genres ont le même nom.")
    par_code = {g.slug: g for g in genres}
    ordre_change = codes != [g.slug for g in genres]
    for place, voulu in enumerate(donnees.genres):
        g = par_code[voulu.code]
        if g.label != voulu.label:
            journaliser(
                session,
                admin.id,
                "genre_renomme",
                ("genre", g.id),
                f"avant : {g.label}",
                voulu.label,
            )
            g.label = voulu.label
        if ordre_change:
            g.sort_order = place
    if ordre_change:
        journaliser(session, admin.id, "genres_ordre", ("genre", genres[0].id))
    await session.commit()
    return await lire_genres(session, admin)


# --- Sélections ----------------------------------------------------------------------


class SelectionIn(Entree):
    label: str = Field(max_length=100)
    description: str | None = Field(default=None, max_length=300)

    _propre = field_validator("label")(_libelle)

    @field_validator("description")
    @classmethod
    def _bords(cls, v: str | None) -> str | None:
        return " ".join(v.split()) or None if v else None


class SelectionModifIn(SelectionIn):
    publiee: bool
    oeuvres: list[uuid.UUID] = Field(max_length=60)
    empreinte: str = Field(max_length=32)


class OrdreIn(Entree):
    codes: list[str] = Field(max_length=200)
    empreinte: str = Field(max_length=32)


class LigneSelectionOut(BaseModel):
    code: str
    label: str
    description: str | None
    publiee: bool
    oeuvres: int


class SelectionsOut(BaseModel):
    selections: list[LigneSelectionOut]
    empreinte: str


class OeuvreRangeeOut(BaseModel):
    id: uuid.UUID
    titre: str
    type: str
    annee: int | None
    corbeille: bool


class SelectionOut(BaseModel):
    code: str
    label: str
    description: str | None
    publiee: bool
    oeuvres: list[OeuvreRangeeOut]
    empreinte: str
    historique: list[HistoriqueOut]


async def _themes(session: AsyncSession) -> list[Theme]:
    return list(
        await session.scalars(select(Theme).order_by(Theme.sort_order, Theme.slug))
    )


def _empreinte_ordre(themes: list[Theme]) -> str:
    return empreinte([t.slug for t in themes])


async def _rangees(session: AsyncSession, theme: uuid.UUID) -> list[Work]:
    return list(
        await session.scalars(
            select(Work)
            .join(WorkTheme, WorkTheme.work_id == Work.id)
            .where(WorkTheme.theme_id == theme)
            .order_by(WorkTheme.position, Work.id)
        )
    )


def _empreinte_theme(t: Theme, oeuvres: list[Work]) -> str:
    return empreinte(
        t.label, t.description, t.is_published, [str(w.id) for w in oeuvres]
    )


async def _theme(session: AsyncSession, code: str, verrou: bool = False) -> Theme:
    requete = select(Theme).where(Theme.slug == code)
    if verrou:
        # Bloque aussi l'ajout d'une œuvre depuis sa fiche (clé étrangère).
        requete = requete.with_for_update().execution_options(populate_existing=True)
    t = await session.scalar(requete)
    if t is None:
        raise HTTPException(status_code=404, detail="Cette sélection n’existe plus.")
    return t


async def _selection(session: AsyncSession, code: str) -> SelectionOut:
    t = await _theme(session, code)
    oeuvres = await _rangees(session, t.id)
    return SelectionOut(
        code=t.slug,
        label=t.label,
        description=t.description,
        publiee=t.is_published,
        oeuvres=[
            OeuvreRangeeOut(
                id=w.id,
                titre=w.title,
                type=w.work_type_code,
                annee=w.release_date.year if w.release_date else None,
                corbeille=w.deleted_at is not None,
            )
            for w in oeuvres
        ],
        empreinte=_empreinte_theme(t, oeuvres),
        historique=await historique(session, "theme", t.id),
    )


@router.get("/selections", response_model=SelectionsOut)
async def lister_selections(session: Session, _: Admin) -> SelectionsOut:
    themes = await _themes(session)
    comptes = dict(
        (
            await session.execute(
                select(WorkTheme.theme_id, func.count())
                .join(Work, Work.id == WorkTheme.work_id)
                .where(Work.deleted_at.is_(None))
                .group_by(WorkTheme.theme_id)
            )
        ).all()
    )
    return SelectionsOut(
        selections=[
            LigneSelectionOut(
                code=t.slug,
                label=t.label,
                description=t.description,
                publiee=t.is_published,
                oeuvres=comptes.get(t.id, 0),
            )
            for t in themes
        ],
        empreinte=_empreinte_ordre(themes),
    )


@router.post("/selections", response_model=SelectionOut, status_code=201)
async def creer_selection(
    donnees: SelectionIn, session: Session, admin: Admin
) -> SelectionOut:
    """Créée masquée, en dernière place : on la remplit avant de la publier."""
    base = re.sub(r"[^a-z0-9]+", "-", normaliser(donnees.label)).strip("-")[:50]
    base = base or "selection"
    pris = set(await session.scalars(select(Theme.slug)))
    code, n = base, 2
    while code in pris:
        code, n = f"{base}-{n}", n + 1
    fin = await session.scalar(select(func.coalesce(func.max(Theme.sort_order), 0)))
    t = Theme(
        id=uuid.uuid4(),
        slug=code,
        label=donnees.label,
        description=donnees.description,
        is_published=False,
        sort_order=fin + 1,
    )
    session.add(t)
    journaliser(
        session, admin.id, "selection_creee", ("theme", t.id), None, donnees.label
    )
    try:
        await session.commit()
    except IntegrityError:  # le même nom créé à la même seconde
        await session.rollback()
        raise HTTPException(
            status_code=409, detail="Conflit d’enregistrement. Réessayez."
        ) from None
    return await _selection(session, code)


@router.put("/selections", response_model=SelectionsOut)
async def ordonner_selections(
    donnees: OrdreIn, session: Session, admin: Admin
) -> SelectionsOut:
    await session.execute(select(Theme.id).order_by(Theme.id).with_for_update())
    themes = await _themes(session)
    if _empreinte_ordre(themes) != donnees.empreinte:
        raise _liste_changee()
    if sorted(donnees.codes) != sorted(t.slug for t in themes):
        raise HTTPException(status_code=422, detail="Liste de sélections incomplète.")
    if donnees.codes != [t.slug for t in themes]:
        places = {c: i for i, c in enumerate(donnees.codes, start=1)}
        for t in themes:
            t.sort_order = places[t.slug]
        journaliser(session, admin.id, "selections_ordre", ("theme", themes[0].id))
        await session.commit()
    return await lister_selections(session, admin)


@router.get("/selections/{code}", response_model=SelectionOut)
async def lire_selection(code: Code, session: Session, _: Admin) -> SelectionOut:
    return await _selection(session, code)


@router.put("/selections/{code}", response_model=SelectionOut)
async def modifier_selection(
    code: Code, donnees: SelectionModifIn, session: Session, admin: Admin
) -> SelectionOut:
    if len(set(donnees.oeuvres)) != len(donnees.oeuvres):
        raise HTTPException(
            status_code=422, detail="La même œuvre figure deux fois dans la sélection."
        )
    t = await _theme(session, code)
    # Œuvres d'abord, sélection ensuite : le même ordre que la fiche d'une œuvre.
    verrouillees = {w.id for w in await _rangees(session, t.id)} | set(donnees.oeuvres)
    await _verrouiller(session, verrouillees)
    t = await _theme(session, code, verrou=True)
    avant = await _rangees(session, t.id)
    if _empreinte_theme(t, avant) != donnees.empreinte:
        raise conflit()
    connues = {
        w.id: w
        for w in await session.scalars(
            select(Work)
            .where(Work.id.in_(verrouillees))
            .execution_options(populate_existing=True)
        )
    }
    if not set(donnees.oeuvres) <= set(connues):
        raise HTTPException(status_code=422, detail="Une de ces œuvres n’existe plus.")

    change = []
    for champ, valeur, nom in (
        ("label", donnees.label, "nom"),
        ("description", donnees.description, "description"),
    ):
        if getattr(t, champ) != valeur:
            setattr(t, champ, valeur)
            change.append(nom)
    if t.is_published != donnees.publiee:
        t.is_published = donnees.publiee
        change.append("publiée" if donnees.publiee else "masquée")
    ids = [w.id for w in avant]
    if ids != donnees.oeuvres:
        change.append("œuvres" if set(ids) != set(donnees.oeuvres) else "ordre")
        await session.execute(delete(WorkTheme).where(WorkTheme.theme_id == t.id))
        session.add_all(
            WorkTheme(work_id=w, theme_id=t.id, position=i)
            for i, w in enumerate(donnees.oeuvres)
        )
        for w in set(ids) ^ set(donnees.oeuvres):
            # Sa fiche montre aussi ses sélections : ouverte ailleurs, elle les
            # remettrait comme avant.
            connues[w].version += 1
    if change:
        journaliser(
            session,
            admin.id,
            "selection_modifiee",
            ("theme", t.id),
            ", ".join(change),
            t.label,
        )
        await session.commit()
    return await _selection(session, code)


@router.post("/selections/{code}/supprimer", status_code=204, response_model=None)
async def supprimer_selection(
    code: Code, donnees: EmpreinteIn, session: Session, admin: Admin
) -> None:
    """La sélection seulement : ses œuvres restent au catalogue."""
    t = await _theme(session, code)
    await _verrouiller(session, {w.id for w in await _rangees(session, t.id)})
    t = await _theme(session, code, verrou=True)
    oeuvres = await _rangees(session, t.id)
    if _empreinte_theme(t, oeuvres) != donnees.empreinte:
        raise conflit()
    for w in oeuvres:
        w.version += 1
    n = len(oeuvres)
    journaliser(
        session,
        admin.id,
        "selection_supprimee",
        ("theme", t.id),
        f"{n} œuvre{'s' if n > 1 else ''}, toujours au catalogue",
        t.label,
    )
    await session.flush()
    await session.execute(delete(Theme).where(Theme.id == t.id))
    await session.commit()
