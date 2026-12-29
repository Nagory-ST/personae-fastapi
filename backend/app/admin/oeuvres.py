"""Catalogue de la console : lire, ajouter, modifier, corbeille (lot AD2)."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import AfterValidator, BaseModel, Field, field_validator, model_validator
from sqlalchemy import and_, delete, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import (
    Admin,
    Entree,
    Reglages,
    Session,
    confirmer_par_code,
    journaliser,
    texte_sain,
)
from app.admin.commun import (
    HistoriqueOut,
    Texte,
    conflit,
    echapper,
    historique,
)
from app.core.textes import une_ligne
from app.models import (
    AppUser,
    CollectionEntry,
    Credit,
    CreditRole,
    ExternalRef,
    FicheCreateur,
    Genre,
    Person,
    Review,
    Theme,
    Vitrine,
    Work,
    WorkFieldOverride,
    WorkGenre,
    WorkRelation,
    WorkRelationType,
    WorkTheme,
    WorkType,
)
from app.schemas.common import Base, CouvertureOut, ResumeOut
from app.services import sources
from app.services.couverture import AMBIANCES, couvertures
from app.services.recherche import normaliser

DELAI_CORBEILLE = timedelta(days=30)
PAR_PAGE = 25

router = APIRouter()

# Champs propres à chaque type : (clé, nature). Une clé inconnue est refusée.
ATTRIBUTS: dict[str, dict[str, type]] = {
    "film": {},
    "serie": {"seasons": int, "episodes": int},
    "book": {"pages": int, "publisher": str},
    "album": {"tracks": int},
}
LIBELLES = {
    "title": "titre",
    "original_title": "titre original",
    "release_date": "date de sortie",
    "date_libelle": "date en texte",
    "original_language": "langue d’origine",
    "synopsis": "synopsis",
    "runtime_minutes": "durée",
    "attributes": "caractéristiques",
    "ambiance": "ambiance de la couverture",
}


# --- Entrées et sorties -----------------------------------------------------------


class CreditIn(Entree):
    """Une personne du catalogue (`personne_id`) OU un nom à créer."""

    personne_id: uuid.UUID | None = None
    nom: str | None = Field(default=None, max_length=300)
    role: str = Field(max_length=30)
    personnage: str | None = Field(default=None, max_length=200)

    @field_validator("nom", "personnage")
    @classmethod
    def _propre(cls, v: str | None) -> str | None:
        return une_ligne(v)

    @model_validator(mode="after")
    def _un_seul(self) -> CreditIn:
        if (self.personne_id is None) == (self.nom is None):
            raise ValueError("Une personne existante ou un nom, pas les deux.")
        if self.nom and len(normaliser(self.nom)) > 300:
            raise ValueError("Nom trop long.")
        return self


class RelationIn(Entree):
    oeuvre_id: uuid.UUID
    type: str = Field(max_length=30)


class OeuvreIn(Entree):
    type: Literal["film", "serie", "book", "album"]
    titre: str = Field(max_length=500)
    titre_original: str | None = Field(default=None, max_length=500)
    date_sortie: date | None = None
    precision: Literal["day", "year"] = "day"
    # « 431 av. J.-C. » : seulement quand la date ne s'écrit pas autrement.
    date_libelle: str | None = Field(default=None, max_length=40)
    langue: str | None = Field(default=None, pattern=r"^[a-z]{2,3}$")
    synopsis: str | None = Field(default=None, max_length=4000)
    duree: int | None = Field(default=None, ge=1, le=100_000)
    attributs: dict[str, int | str | None] = Field(default_factory=dict)
    # Nulle : choisie toute seule d'après la table ou les genres.
    ambiance: str | None = None
    genres: list[str] = Field(min_length=1, max_length=6)
    credits: list[CreditIn] = Field(default_factory=list, max_length=100)
    relations: list[RelationIn] = Field(default_factory=list, max_length=50)
    selections: list[str] = Field(default_factory=list, max_length=20)
    # Création : passer outre l'avertissement de doublon. Modification : la
    # version lue à l'ouverture de la fiche.
    doublon_accepte: bool = False
    version: int | None = None
    # Résumé venu de Wikipédia et entièrement réécrit : ne plus citer l'article.
    resume_reecrit: bool = False

    @field_validator("titre", "titre_original", "date_libelle")
    @classmethod
    def _une_ligne(cls, v: str | None) -> str | None:
        return une_ligne(v)

    @field_validator("ambiance")
    @classmethod
    def _ambiance_connue(cls, v: str | None) -> str | None:
        if v is not None and v not in AMBIANCES:
            raise ValueError("Ambiance inconnue.")
        return v

    @field_validator("synopsis")
    @classmethod
    def _bords(cls, v: str | None) -> str | None:
        return v.strip() or None if v else None

    @field_validator("date_sortie")
    @classmethod
    def _date_plausible(cls, v: date | None) -> date | None:
        if v and not 1 <= v.year <= 2100:
            raise ValueError("Année hors limites.")
        return v

    @model_validator(mode="after")
    def _attributs_du_type(self) -> OeuvreIn:
        if not self.titre:
            raise ValueError("Titre obligatoire.")
        # « ½ » devient « 1⁄2 » : la forme cherchée peut être plus longue.
        if len(normaliser(self.titre)) > 500:
            raise ValueError("Titre trop long.")
        if self.date_sortie:
            self.date_libelle = None
        attendus = ATTRIBUTS[self.type]
        propres: dict[str, int | str] = {}
        for cle, v in self.attributs.items():
            if cle not in attendus:
                raise ValueError(f"Caractéristique inconnue : {cle}")
            if v is None or v == "":
                continue
            if attendus[cle] is int:
                if not isinstance(v, int) or not 1 <= v <= 100_000:
                    raise ValueError(f"{cle} : nombre attendu")
                propres[cle] = v
            else:
                propres[cle] = " ".join(str(v).split())[:200]
        self.attributs = propres
        if self.precision == "year" and self.date_sortie:
            self.date_sortie = self.date_sortie.replace(month=1, day=1)
        return self


class LigneOut(BaseModel):
    id: uuid.UUID
    slug: str
    titre: str
    type: str
    annee: int | None
    genre_label: str | None
    manuelle: bool
    couverture: CouvertureOut
    credits: int
    avis: int
    collections: int
    manque: list[str]
    supprimee_le: datetime | None
    effacee_le: datetime | None


class PageOut(BaseModel):
    items: list[LigneOut]
    total: int
    par_type: dict[str, int]


class CreditOut(BaseModel):
    personne_id: uuid.UUID
    nom: str
    role: str
    personnage: str | None


class RelationOut(BaseModel):
    oeuvre_id: uuid.UUID
    type: str
    titre: str
    oeuvre_type: str
    annee: int | None
    corbeille: bool


class FicheOut(BaseModel):
    id: uuid.UUID
    slug: str
    version: int
    supprimee_le: datetime | None
    effacee_le: datetime | None
    type: str
    titre: str
    titre_original: str | None
    date_sortie: date | None
    precision: str
    date_libelle: str | None
    langue: str | None
    synopsis: str | None
    # Article Wikipédia d'où vient le résumé. Nul : il est de nous.
    resume: ResumeOut | None
    duree: int | None
    attributs: dict
    # Le choix enregistré, et la couverture qui en résulte.
    ambiance: str | None
    couverture: CouvertureOut
    genres: list[str]
    credits: list[CreditOut]
    relations: list[RelationOut]
    selections: list[str]
    historique: list[HistoriqueOut]


class ReferenceOut(Base):
    code: str
    label: str


class RoleOut(ReferenceOut):
    pour: str | None


class ReferencesOut(BaseModel):
    types: list[ReferenceOut]
    genres: list[ReferenceOut]
    roles: list[RoleOut]
    relations: list[ReferenceOut]
    selections: list[ReferenceOut]
    ambiances: list[ReferenceOut]


class PersonneOut(BaseModel):
    id: uuid.UUID
    nom: str
    oeuvres: list[str]


class LotIn(Entree):
    ids: list[uuid.UUID] = Field(min_length=1, max_length=100)


class ImpactOut(BaseModel):
    oeuvres: int
    avis: int
    collections: int
    epingles: int
    personnes: list[str]
    limite: datetime


class CodeIn(Entree):
    code: str = Field(min_length=6, max_length=10)


# --- Lire --------------------------------------------------------------------------


@router.get("/references", response_model=ReferencesOut)
async def references(session: Session, _: Admin) -> ReferencesOut:
    async def liste(modele, code) -> list[ReferenceOut]:
        r = await session.execute(
            select(code, modele.label).order_by(modele.sort_order, code)
        )
        return [ReferenceOut(code=c, label=lab) for c, lab in r]

    roles = await session.execute(
        select(CreditRole.code, CreditRole.label, CreditRole.applies_to_type).order_by(
            CreditRole.sort_order, CreditRole.code
        )
    )
    relations = await session.execute(
        select(WorkRelationType.code, WorkRelationType.label).order_by(
            WorkRelationType.label
        )
    )
    return ReferencesOut(
        types=await liste(WorkType, WorkType.code),
        genres=await liste(Genre, Genre.slug),
        roles=[RoleOut(code=c, label=lab, pour=p) for c, lab, p in roles],
        relations=[ReferenceOut(code=c, label=lab) for c, lab in relations],
        selections=await liste(Theme, Theme.slug),
        ambiances=[ReferenceOut(code=c, label=n) for c, n in AMBIANCES.items()],
    )


def _compte(modele):
    return (
        select(func.count(modele.id))
        .where(modele.work_id == Work.id)
        .correlate(Work)
        .scalar_subquery()
    )


async def _lignes(session: AsyncSession, requete) -> list[LigneOut]:
    premier = (
        select(Genre.label, WorkGenre.work_id)
        .join(WorkGenre, WorkGenre.genre_id == Genre.id)
        .distinct(WorkGenre.work_id)
        .order_by(WorkGenre.work_id, Genre.sort_order, Genre.slug)
        .subquery()
    )
    r = (
        await session.execute(
            requete.add_columns(
                premier.c.label,
                _compte(Credit),
                _compte(Review),
                _compte(CollectionEntry),
            ).outerjoin(premier, premier.c.work_id == Work.id)
        )
    ).all()
    dessins, _ = await couvertures(session, [x[0] for x in r])
    return [
        LigneOut(
            id=w.id,
            slug=w.slug,
            titre=w.title,
            type=w.work_type_code,
            annee=w.release_date.year if w.release_date else None,
            genre_label=label,
            manuelle=w.is_manual,
            couverture=dessins[w.id],
            credits=nc,
            avis=na,
            collections=ne,
            manque=[
                nom
                for nom, absent in (
                    ("synopsis", not w.synopsis),
                    ("date", w.release_date is None and not w.date_libelle),
                    ("équipe", nc == 0),
                )
                if absent
            ],
            supprimee_le=w.deleted_at,
            effacee_le=w.deleted_at + DELAI_CORBEILLE if w.deleted_at else None,
        )
        for w, label, nc, na, ne in r
    ]


A_COMPLETER = or_(
    func.coalesce(Work.synopsis, "") == "",
    and_(Work.release_date.is_(None), Work.date_libelle.is_(None)),
    ~exists().where(Credit.work_id == Work.id),
)
TRIS = {
    "titre": (Work.title_norm.asc(),),
    "-titre": (Work.title_norm.desc(),),
    "annee": (Work.release_date.asc().nulls_last(),),
    "-annee": (Work.release_date.desc().nulls_last(),),
    "-modif": (Work.updated_at.desc(),),
}


@router.get("/oeuvres", response_model=PageOut)
async def lister(
    session: Session,
    _: Admin,
    q: Annotated[str, Query(max_length=200), AfterValidator(texte_sain)] = "",
    type_oeuvre: Annotated[
        str | None, Query(alias="type", max_length=30), Texte
    ] = None,
    genre: Annotated[str | None, Query(max_length=60), Texte] = None,
    a_completer: bool = False,
    corbeille: bool = False,
    tri: Annotated[str, Query(pattern=f"^({'|'.join(TRIS)})$")] = "titre",
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> PageOut:
    conditions = [
        Work.deleted_at.is_not(None) if corbeille else Work.deleted_at.is_(None)
    ]
    for mot in normaliser(q).split()[:6]:
        # Chaque mot doit se trouver quelque part : titre, année ou personne.
        motif = f"%{echapper(mot)}%"
        trouve = [
            Work.title_norm.like(motif, escape="\\"),
            Work.id.in_(
                select(Credit.work_id)
                .join(Person, Person.id == Credit.person_id)
                .where(Person.full_name_norm.like(motif, escape="\\"))
            ),
        ]
        if len(mot) == 4 and mot.isascii() and mot.isdigit():
            trouve.append(func.extract("year", Work.release_date) == int(mot))
        conditions.append(or_(*trouve))
    if genre:
        conditions.append(
            Work.id.in_(
                select(WorkGenre.work_id)
                .join(Genre, Genre.id == WorkGenre.genre_id)
                .where(Genre.slug == genre)
            )
        )
    if a_completer:
        conditions.append(A_COMPLETER)
    # Les onglets comptent avec les AUTRES filtres : ils disent ce qu'on verrait.
    par_type = dict(
        (
            await session.execute(
                select(Work.work_type_code, func.count(Work.id))
                .where(*conditions)
                .group_by(Work.work_type_code)
            )
        ).all()
    )
    total = sum(par_type.values())
    if type_oeuvre:
        conditions.append(Work.work_type_code == type_oeuvre)
        total = par_type.get(type_oeuvre, 0)
    ordre = (Work.deleted_at.desc(),) if corbeille else TRIS[tri]
    items = await _lignes(
        session,
        select(Work)
        .where(*conditions)
        .order_by(*ordre, Work.title_norm, Work.id)
        .limit(PAR_PAGE)
        .offset((page - 1) * PAR_PAGE),
    )
    return PageOut(items=items, total=total, par_type=par_type)


async def _oeuvre(session: AsyncSession, oeuvre: uuid.UUID) -> Work:
    w = await session.get(Work, oeuvre, populate_existing=True)
    if w is None:
        raise HTTPException(status_code=404, detail="Cette œuvre n’existe plus.")
    return w


async def _relations(session: AsyncSession, oeuvre: uuid.UUID) -> list[tuple]:
    """(ligne, code LU DEPUIS cette œuvre, autre œuvre). Le lien n'est stocké que
    dans un sens : de l'autre côté, on lit le code inverse."""
    inverses = dict(
        (
            await session.execute(
                select(WorkRelationType.code, WorkRelationType.inverse_code)
            )
        ).all()
    )
    r = await session.execute(
        select(WorkRelation, Work)
        .join(
            Work,
            or_(
                and_(
                    WorkRelation.from_work_id == oeuvre,
                    Work.id == WorkRelation.to_work_id,
                ),
                and_(
                    WorkRelation.to_work_id == oeuvre,
                    Work.id == WorkRelation.from_work_id,
                ),
            ),
        )
        .order_by(WorkRelation.relation_type_code, Work.title_norm)
    )
    return [
        (
            lien,
            lien.relation_type_code
            if lien.from_work_id == oeuvre
            else inverses.get(lien.relation_type_code) or lien.relation_type_code,
            autre,
        )
        for lien, autre in r
    ]


async def _fiche(session: AsyncSession, w: Work) -> FicheOut:
    genres = await session.scalars(
        select(Genre.slug)
        .join(WorkGenre, WorkGenre.genre_id == Genre.id)
        .where(WorkGenre.work_id == w.id)
        .order_by(Genre.sort_order, Genre.slug)
    )
    credits = await session.execute(
        select(Credit, Person.full_name)
        .join(Person, Person.id == Credit.person_id)
        .where(Credit.work_id == w.id)
        .order_by(Credit.display_order, Credit.id)
    )
    selections = await session.scalars(
        select(Theme.slug)
        .join(WorkTheme, WorkTheme.theme_id == Theme.id)
        .where(WorkTheme.work_id == w.id)
        .order_by(Theme.sort_order)
    )
    attributs = dict(w.attributes)
    precision = attributs.pop("date_precision", "day")
    return FicheOut(
        id=w.id,
        slug=w.slug,
        version=w.version,
        supprimee_le=w.deleted_at,
        effacee_le=w.deleted_at + DELAI_CORBEILLE if w.deleted_at else None,
        type=w.work_type_code,
        titre=w.title,
        titre_original=w.original_title,
        date_sortie=w.release_date,
        precision=precision,
        date_libelle=w.date_libelle,
        langue=w.original_language,
        synopsis=w.synopsis,
        resume=(await sources.de_l_oeuvre(session, w.id, w.synopsis))[1],
        duree=w.runtime_minutes,
        attributs=attributs,
        ambiance=w.ambiance,
        couverture=(await couvertures(session, [w]))[0][w.id],
        genres=list(genres),
        credits=[
            CreditOut(
                personne_id=c.person_id,
                nom=nom,
                role=c.credit_role_code,
                personnage=c.character_name,
            )
            for c, nom in credits
        ],
        relations=[
            RelationOut(
                oeuvre_id=autre.id,
                type=code,
                titre=autre.title,
                oeuvre_type=autre.work_type_code,
                annee=autre.release_date.year if autre.release_date else None,
                corbeille=autre.deleted_at is not None,
            )
            for _, code, autre in await _relations(session, w.id)
        ],
        selections=list(selections),
        historique=await historique(session, "work", w.id),
    )


@router.get("/oeuvres/{oeuvre}", response_model=FicheOut)
async def fiche(oeuvre: uuid.UUID, session: Session, _: Admin) -> FicheOut:
    return await _fiche(session, await _oeuvre(session, oeuvre))


@router.get("/personnes/suggestions", response_model=list[PersonneOut])
async def chercher_personnes(
    session: Session,
    _: Admin,
    q: Annotated[str, Query(min_length=2, max_length=200), AfterValidator(texte_sain)],
) -> list[PersonneOut]:
    """Suggestions du champ « Ajouter une personne ». Ses œuvres départagent les
    homonymes."""
    terme = normaliser(q)
    if len(terme) < 2:
        return []
    r = await session.execute(
        select(Person.id, Person.full_name)
        .where(Person.full_name_norm.like(f"%{echapper(terme)}%", escape="\\"))
        .order_by(
            ~Person.full_name_norm.like(f"{echapper(terme)}%", escape="\\"),
            Person.full_name_norm,
            Person.id,
        )
        .limit(8)
    )
    personnes = r.all()
    titres: dict[uuid.UUID, list[str]] = {}
    for pid, titre in await session.execute(
        select(Credit.person_id, Work.title)
        .join(Work, Work.id == Credit.work_id)
        .where(Credit.person_id.in_([p for p, _ in personnes]))
        .distinct()
        .order_by(Work.title)
    ):
        titres.setdefault(pid, []).append(titre)
    return [
        PersonneOut(id=i, nom=nom, oeuvres=titres.get(i, [])[:3])
        for i, nom in personnes
    ]


# --- Écrire --------------------------------------------------------------------------


async def _tenir(session: AsyncSession, colonne, voulus: set) -> None:
    """Avant de citer genres, personnes et sélections : les tenir, toujours dans
    l'ordre des identifiants. Sans cela, les clés étrangères les verrouillent dans
    l'ordre de la saisie, et croisent une fusion ou un reclassement."""
    if voulus:
        modele = colonne.class_
        await session.execute(
            select(modele.id)
            .where(colonne.in_(voulus))
            .order_by(modele.id)
            .with_for_update(read=True, key_share=True)
        )


async def _connus(session: AsyncSession, colonne, voulus: set, quoi: str) -> None:
    if not voulus:
        return
    trouves = set(await session.scalars(select(colonne).where(colonne.in_(voulus))))
    if trouves != voulus:
        raise HTTPException(status_code=422, detail=f"{quoi} inconnu.")


async def _slug_libre(session: AsyncSession, titre: str, annee: int | None) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", normaliser(titre)).strip("-")[:120] or "oeuvre"
    pris = set(
        await session.scalars(
            select(Work.slug).where(Work.slug.like(f"{echapper(base)}%", escape="\\"))
        )
    )
    if base not in pris:
        return base
    if annee and f"{base}-{annee}" not in pris:
        return f"{base}-{annee}"
    n = 2
    while f"{base}-{n}" in pris:
        n += 1
    return f"{base}-{n}"


def _valeurs(d: OeuvreIn) -> dict:
    return {
        "title": d.titre,
        "title_norm": normaliser(d.titre),
        "original_title": d.titre_original,
        "release_date": d.date_sortie,
        "date_libelle": d.date_libelle,
        "original_language": d.langue,
        "synopsis": d.synopsis,
        "runtime_minutes": d.duree,
        "attributes": {**d.attributs, "date_precision": d.precision},
        "ambiance": d.ambiance,
    }


async def _verrouiller(session: AsyncSession, ids: set[uuid.UUID]) -> None:
    """Toujours dans l'ordre des identifiants : deux enregistrements croisés
    s'attendent au lieu de se bloquer. ``key_share`` : un avis ou une épingle en
    cours d'écriture côté Personae ne se retrouve pas en interblocage avec nous."""
    await session.execute(
        select(Work.id)
        .where(Work.id.in_(ids))
        .order_by(Work.id)
        .with_for_update(key_share=True)
    )


async def _ecrire_liens(
    session: AsyncSession, w: Work, d: OeuvreIn, admin: uuid.UUID
) -> list[str]:
    """Genres, équipe, liens, sélections. Renvoie ce qui a changé."""
    change = []
    personnes = {c.personne_id for c in d.credits} - {None}
    await _tenir(session, Genre.slug, set(d.genres))
    await _tenir(session, Person.id, personnes)
    await _tenir(session, Theme.slug, set(d.selections))
    await _connus(session, Genre.slug, set(d.genres), "Genre")
    await _connus(session, Theme.slug, set(d.selections), "Sélection")
    await _connus(session, CreditRole.code, {c.role for c in d.credits}, "Rôle")
    await _connus(
        session, WorkRelationType.code, {r.type for r in d.relations}, "Type de lien"
    )
    trouvees = await session.scalar(
        select(func.count(Person.id)).where(Person.id.in_(personnes))
    )
    if trouvees != len(personnes):
        raise HTTPException(
            status_code=422,
            detail="Une personne de l’équipe a été fusionnée ou supprimée."
            " Retirez-la, puis choisissez-la de nouveau.",
        )
    await _connus(session, Work.id, {r.oeuvre_id for r in d.relations}, "Œuvre liée")
    if any(r.oeuvre_id == w.id for r in d.relations):
        raise HTTPException(
            status_code=422, detail="Une œuvre ne peut pas être liée à elle-même."
        )

    # Genres
    ids = dict(
        (
            await session.execute(
                select(Genre.id, Genre.slug).where(Genre.slug.in_(d.genres))
            )
        ).all()
    )
    avant = set(
        await session.scalars(
            select(WorkGenre.genre_id).where(WorkGenre.work_id == w.id)
        )
    )
    if avant != set(ids):
        change.append("genres")
        await session.execute(delete(WorkGenre).where(WorkGenre.work_id == w.id))
        session.add_all(WorkGenre(work_id=w.id, genre_id=g) for g in ids)

    # Équipe : réécrite en entier si elle change, dans l'ordre reçu.
    actuels = [
        (c.person_id, c.credit_role_code, c.character_name)
        for c in await session.scalars(
            select(Credit)
            .where(Credit.work_id == w.id)
            .order_by(Credit.display_order, Credit.id)
        )
    ]
    nouveaux: dict[str, uuid.UUID] = {}
    voulus = []
    for c in d.credits:
        personne = c.personne_id
        if personne is None:
            cle = normaliser(c.nom)
            if cle not in nouveaux:
                p = Person(id=uuid.uuid4(), full_name=c.nom, full_name_norm=cle)
                session.add(p)
                nouveaux[cle] = p.id
            personne = nouveaux[cle]
        voulus.append((personne, c.role, c.personnage))
    if len(set(voulus)) != len(voulus):
        raise HTTPException(
            status_code=422, detail="La même personne figure deux fois avec ce rôle."
        )
    if actuels != voulus:
        change.append("équipe")
        await session.execute(delete(Credit).where(Credit.work_id == w.id))
        await session.flush()
        session.add_all(
            Credit(
                work_id=w.id,
                person_id=p,
                credit_role_code=role,
                character_name=perso,
                display_order=i,
            )
            for i, (p, role, perso) in enumerate(voulus)
        )

    # Liens : on garde les lignes inchangées, dans le sens où elles sont stockées.
    demandes = {(r.oeuvre_id, r.type) for r in d.relations}
    existants = {
        (autre.id, code): lien for lien, code, autre in await _relations(session, w.id)
    }
    inverses = dict(
        (
            await session.execute(
                select(WorkRelationType.code, WorkRelationType.inverse_code)
            )
        ).all()
    )
    if demandes != set(existants):
        change.append("liens")
        for cle, lien in existants.items():
            if cle not in demandes:
                await session.delete(lien)
        for autre, code in demandes - set(existants):
            # Le sens de stockage du reste du code : « …_de » et « porte_sur ».
            if code in SENS_STOCKE:
                de, vers, stocke = w.id, autre, code
            else:
                de, vers, stocke = autre, w.id, inverses[code]
            session.add(
                WorkRelation(
                    from_work_id=de, to_work_id=vers, relation_type_code=stocke
                )
            )
        # Le lien change aussi la fiche d'en face : si elle est ouverte ailleurs,
        # son enregistrement doit le savoir (sinon il effacerait ce lien).
        for autre in await session.scalars(
            select(Work)
            .where(Work.id.in_({a for a, _ in demandes ^ set(existants)}))
            .order_by(Work.id)
        ):
            autre.version += 1
            _journal(session, admin, "oeuvre_modifiee", autre, f"lien avec {w.title}")

    # Sélections : ajout en fin, sans bouger les autres œuvres.
    themes = {
        slug: tid
        for tid, slug in await session.execute(
            select(Theme.id, Theme.slug).where(Theme.slug.in_(d.selections))
        )
    }
    dedans = set(
        await session.scalars(
            select(WorkTheme.theme_id).where(WorkTheme.work_id == w.id)
        )
    )
    if dedans != set(themes.values()):
        change.append("sélections")
        await session.execute(
            delete(WorkTheme).where(
                WorkTheme.work_id == w.id, WorkTheme.theme_id.not_in(themes.values())
            )
        )
        for tid in set(themes.values()) - dedans:
            fin = await session.scalar(
                select(func.coalesce(func.max(WorkTheme.position) + 1, 0)).where(
                    WorkTheme.theme_id == tid
                )
            )
            session.add(WorkTheme(work_id=w.id, theme_id=tid, position=fin))
    return change


SENS_STOCKE = {"adapte_de", "suite_de", "prequel_de", "bande_originale_de", "porte_sur"}


def _journal(
    session: AsyncSession, admin: uuid.UUID, action: str, w: Work, detail=None
) -> None:
    journaliser(session, admin, action, ("work", w.id), detail, w.title)


@router.post("/oeuvres", response_model=FicheOut, status_code=201)
async def ajouter(donnees: OeuvreIn, session: Session, admin: Admin) -> FicheOut:
    v = _valeurs(donnees)
    annee = donnees.date_sortie.year if donnees.date_sortie else None
    if not donnees.doublon_accepte:
        memes = (
            await session.execute(
                select(Work.release_date, Work.deleted_at).where(
                    Work.title_norm == v["title_norm"],
                    Work.work_type_code == donnees.type,
                )
            )
        ).all()
        for sortie, supprimee in memes:
            if annee is None or sortie is None or sortie.year == annee:
                ou = "dans la corbeille" if supprimee else "au catalogue"
                raise HTTPException(
                    status_code=409,
                    detail=f"Une œuvre de même titre et de même type est déjà {ou}.",
                )
    w = Work(
        id=uuid.uuid4(),
        slug=await _slug_libre(session, donnees.titre, annee),
        work_type_code=donnees.type,
        is_manual=True,
        version=1,
        **v,
    )
    session.add(w)
    try:
        await session.flush()
        await _verrouiller(session, {r.oeuvre_id for r in donnees.relations})
        await _ecrire_liens(session, w, donnees, admin.id)
        # Source affichée sur la fiche publique : « Saisie Personae ».
        session.add(
            ExternalRef(
                source_code="manuel", work_id=w.id, external_id=f"console:{w.id}"
            )
        )
        _journal(session, admin.id, "oeuvre_ajoutee", w)
        await session.commit()
    except IntegrityError:
        # Deux créations du même titre à la même seconde : l'adresse est prise.
        await session.rollback()
        raise HTTPException(
            status_code=409, detail="Conflit d’enregistrement. Réessayez."
        ) from None
    return await _fiche(session, await _oeuvre(session, w.id))


@router.put("/oeuvres/{oeuvre}", response_model=FicheOut)
async def modifier(
    oeuvre: uuid.UUID, donnees: OeuvreIn, session: Session, admin: Admin
) -> FicheOut:
    # La fiche ET les œuvres liées, avant ou après : un lien se lit des deux côtés.
    # Le second enregistrement voit ainsi la version laissée par le premier.
    liees = {autre.id for _, _, autre in await _relations(session, oeuvre)}
    liees |= {r.oeuvre_id for r in donnees.relations}
    await _verrouiller(session, liees | {oeuvre})
    w = await session.get(Work, oeuvre, populate_existing=True)
    if w is None:
        raise HTTPException(status_code=404, detail="Cette œuvre n’existe plus.")
    if w.deleted_at is not None:
        raise HTTPException(
            status_code=409,
            detail="Cette œuvre est à la corbeille. Restaurez-la d’abord.",
        )
    if donnees.version != w.version:
        raise conflit()
    if donnees.type != w.work_type_code:
        raise HTTPException(
            status_code=422, detail="Le type d’une œuvre ne se change pas."
        )
    change = []
    for champ, valeur in _valeurs(donnees).items():
        if getattr(w, champ) == valeur:
            continue
        setattr(w, champ, valeur)
        if champ == "title_norm":
            continue
        change.append(LIBELLES[champ])
        if not w.is_manual:
            # Correction protégée : un futur import ne l'écrasera pas.
            brut = valeur.isoformat() if isinstance(valeur, date) else valeur
            await session.execute(
                insert(WorkFieldOverride)
                .values(
                    id=uuid.uuid4(),
                    work_id=w.id,
                    field_path=champ,
                    value={"v": brut},
                    set_by_admin_id=admin.id,
                )
                .on_conflict_do_update(
                    constraint="uq_override_work_field",
                    set_={"value": {"v": brut}, "set_by_admin_id": admin.id},
                )
            )
    if donnees.resume_reecrit:
        _, resume = await sources.de_l_oeuvre(session, w.id, w.synopsis)
        if resume and not resume.modifie:
            raise HTTPException(
                status_code=422,
                detail="Le résumé est encore celui de Wikipédia : l’article doit"
                " rester cité.",
            )
        retirees = await session.execute(
            delete(ExternalRef).where(
                ExternalRef.work_id == w.id, ExternalRef.source_code == "wikipedia"
            )
        )
        if retirees.rowcount:
            change.append("source du résumé")
    try:
        change += await _ecrire_liens(session, w, donnees, admin.id)
        await session.flush()
    except IntegrityError:
        # Personne ou œuvre liée effacée pendant l'enregistrement.
        await session.rollback()
        raise conflit() from None
    if change:
        w.version += 1
        w.updated_at = datetime.now(UTC)
        _journal(session, admin.id, "oeuvre_modifiee", w, ", ".join(change))
        await session.commit()
    return await _fiche(session, await _oeuvre(session, oeuvre))


# --- Corbeille --------------------------------------------------------------------------


async def _selection(
    session: AsyncSession, ids: list[uuid.UUID], en_corbeille: bool
) -> list[Work]:
    """Verrouillées dans un ordre fixe : deux lots croisés ne se bloquent pas.
    ``key_share`` : un avis ou une épingle en cours d'écriture côté Personae ne se
    retrouve pas en interblocage avec nous."""
    etat = Work.deleted_at.is_not(None) if en_corbeille else Work.deleted_at.is_(None)
    return list(
        await session.scalars(
            select(Work)
            .where(Work.id.in_(ids), etat)
            .order_by(Work.id)
            .with_for_update(key_share=True)
        )
    )


@router.post("/oeuvres/impact", response_model=ImpactOut)
async def impact(donnees: LotIn, session: Session, _: Admin) -> ImpactOut:
    """Ce que la mise à la corbeille va masquer, AVANT de la confirmer."""
    ids = list(
        await session.scalars(
            select(Work.id).where(Work.id.in_(donnees.ids), Work.deleted_at.is_(None))
        )
    )

    async def nombre(colonne) -> int:
        return await session.scalar(select(func.count(colonne)).where(colonne.in_(ids)))

    ailleurs = (
        select(Credit.person_id)
        .join(Work, Work.id == Credit.work_id)
        .where(Work.deleted_at.is_(None), Work.id.not_in(ids))
    )
    personnes = await session.scalars(
        select(Person.full_name)
        .where(
            Person.id.in_(select(Credit.person_id).where(Credit.work_id.in_(ids))),
            Person.id.not_in(ailleurs),
        )
        .order_by(Person.full_name_norm)
    )
    return ImpactOut(
        oeuvres=len(ids),
        avis=await nombre(Review.work_id),
        collections=await nombre(CollectionEntry.work_id),
        epingles=await nombre(Vitrine.work_id),
        personnes=list(personnes),
        limite=datetime.now(UTC) + DELAI_CORBEILLE,
    )


async def _desepingler(session: AsyncSession, ids: list[uuid.UUID]) -> None:
    """Retire les épingles et referme les trous : sans cela, la place libérée ne
    serait jamais réattribuée (l'API publique ajoute à la suite, 4 au plus)."""
    comptes = sorted(
        set(
            await session.scalars(
                select(Vitrine.user_id).where(Vitrine.work_id.in_(ids))
            )
        )
    )
    for compte in comptes:
        # Le même verrou que l'épinglage côté Personae.
        await session.execute(
            select(AppUser.id).where(AppUser.id == compte).with_for_update()
        )
        await session.execute(
            delete(Vitrine).where(Vitrine.user_id == compte, Vitrine.work_id.in_(ids))
        )
        restantes = (
            await session.execute(
                select(Vitrine.work_id, Vitrine.position)
                .where(Vitrine.user_id == compte)
                .order_by(Vitrine.position)
            )
        ).all()
        for place, (oeuvre, position) in enumerate(restantes, start=1):
            if place != position:
                await session.execute(
                    update(Vitrine)
                    .where(Vitrine.user_id == compte, Vitrine.work_id == oeuvre)
                    .values(position=place)
                )


@router.post("/oeuvres/corbeille", status_code=204, response_model=None)
async def mettre_a_la_corbeille(donnees: LotIn, session: Session, admin: Admin) -> None:
    oeuvres = await _selection(session, donnees.ids, en_corbeille=False)
    if not oeuvres:
        raise HTTPException(status_code=409, detail="Rien à mettre à la corbeille.")
    maintenant = datetime.now(UTC)
    for w in oeuvres:
        w.deleted_at = maintenant
        w.version += 1
        _journal(session, admin.id, "oeuvre_corbeille", w)
    await session.flush()
    await _desepingler(session, [w.id for w in oeuvres])
    await session.commit()


@router.post("/oeuvres/restaurer", status_code=204, response_model=None)
async def restaurer(donnees: LotIn, session: Session, admin: Admin) -> None:
    oeuvres = await _selection(session, donnees.ids, en_corbeille=True)
    if not oeuvres:
        raise HTTPException(status_code=409, detail="Rien à restaurer.")
    for w in oeuvres:
        w.deleted_at = None
        w.version += 1
        _journal(session, admin.id, "oeuvre_restauree", w)
    await session.commit()


async def _effacer(session: AsyncSession, oeuvres: list[Work]) -> None:
    """Définitif. Avis, collections et liens suivent (cascade) ; les personnes que
    plus aucune œuvre ne cite partent aussi."""
    ids = [w.id for w in oeuvres]
    citees = list(
        await session.scalars(select(Credit.person_id).where(Credit.work_id.in_(ids)))
    )
    # Verrou d'abord : un crédit ajouté au même instant sur une autre œuvre est
    # soit déjà visible ci-dessous, soit refusé, jamais emporté en silence.
    await session.execute(
        select(Person.id)
        .where(Person.id.in_(citees))
        .order_by(Person.id)
        .with_for_update()
    )
    await session.execute(delete(Work).where(Work.id.in_(ids)))
    await session.execute(
        delete(Person).where(
            Person.id.in_(citees),
            ~exists().where(Credit.person_id == Person.id),
            # Reliée à une fiche de créateur : elle reste.
            ~exists().where(
                or_(
                    FicheCreateur.person_id == Person.id,
                    FicheCreateur.person_id_validee == Person.id,
                )
            ),
        )
    )


@router.post("/oeuvres/{oeuvre}/effacer", status_code=204, response_model=None)
async def effacer(
    oeuvre: uuid.UUID,
    donnees: CodeIn,
    request: Request,
    session: Session,
    reglages: Reglages,
    admin: Admin,
) -> None:
    """Sans attendre les 30 jours. Seulement depuis la corbeille, et avec un code
    OTP neuf : c'est irréversible."""
    await confirmer_par_code(session, admin, reglages, donnees.code)
    oeuvres = await _selection(session, [oeuvre], en_corbeille=True)
    if not oeuvres:
        raise HTTPException(
            status_code=409, detail="Cette œuvre n’est pas à la corbeille."
        )
    _journal(session, admin.id, "oeuvre_effacee", oeuvres[0])
    await _effacer(session, oeuvres)
    await session.commit()


async def purger(session: AsyncSession) -> int:
    """Efface ce qui a passé 30 jours à la corbeille. Lancée chaque heure par la
    console ; sans effet s'il n'y a rien, et sans danger si elle tourne deux fois.

    Dérogation à RG-20 (« aucun processus automatique ne supprime un avis »),
    décidée par Kévin le 23/12/2026 : l'œuvre a été retirée par un admin, avec
    la date limite sous les yeux.
    """
    oeuvres = list(
        await session.scalars(
            select(Work)
            .where(Work.deleted_at < datetime.now(UTC) - DELAI_CORBEILLE)
            .order_by(Work.id)
            .with_for_update(skip_locked=True)
        )
    )
    if oeuvres:
        for w in oeuvres:
            _journal(session, None, "oeuvre_effacee", w, "30 jours à la corbeille")
        await _effacer(session, oeuvres)
    await session.commit()
    return len(oeuvres)
