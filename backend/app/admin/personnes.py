"""Personnes : lire, corriger, fusionner les doubles (lot AD2b)."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import delete, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.admin.auth import Admin, Entree, Session, journaliser
from app.admin.commun import (
    EmpreinteIn,
    HistoriqueOut,
    Texte,
    conflit,
    echapper,
    empreinte,
    historique,
)
from app.admin.oeuvres import _verrouiller
from app.core.textes import une_ligne
from app.models import (
    CreateurAccord,
    CreateurDemande,
    Credit,
    CreditRole,
    ExternalRef,
    FicheCreateur,
    Person,
    Work,
)
from app.services import createurs
from app.services.recherche import normaliser

PAR_PAGE = 25
# Au-delà, deux noms se ressemblent assez pour être montrés comme un double
# possible (« Coen Joel », une faute de frappe). La décision reste humaine.
RESSEMBLANCE = 0.7

router = APIRouter()


# --- Entrées et sorties ---------------------------------------------------------


def _lire_date(v: str | None) -> date | None:
    """« 1961 » (année seule) ou « 1961-10-31 »."""
    if not v:
        return None
    try:
        d = date.fromisoformat(v if len(v) > 4 else f"{v}-01-01")
    except ValueError:
        raise ValueError("Cette date n’existe pas.") from None
    if d.year > 2100:
        raise ValueError("Année hors limites.")
    return d


def _coherentes(naissance: str | None, deces: str | None) -> bool:
    n, d = _lire_date(naissance), _lire_date(deces)
    if not n or not d:
        return True
    # Une année seule se compare à l'année, pas au 1er janvier.
    seule = len(naissance) == 4 or len(deces) == 4
    return d.year >= n.year if seule else d >= n


class PersonneIn(Entree):
    nom: str = Field(max_length=300)
    bio: str | None = Field(default=None, max_length=2000)
    naissance: str | None = Field(default=None, pattern=r"^\d{4}(-\d{2}-\d{2})?$")
    deces: str | None = Field(default=None, pattern=r"^\d{4}(-\d{2}-\d{2})?$")
    empreinte: str = Field(max_length=32)

    @field_validator("nom")
    @classmethod
    def _un_nom(cls, v: str) -> str:
        v = une_ligne(v)
        if not v:
            raise ValueError("Nom obligatoire.")
        if len(normaliser(v)) > 300:
            raise ValueError("Nom trop long.")
        return v

    @field_validator("bio")
    @classmethod
    def _bords(cls, v: str | None) -> str | None:
        return v.strip() or None if v else None

    @model_validator(mode="after")
    def _dates(self) -> PersonneIn:
        if not _coherentes(self.naissance, self.deces):
            raise ValueError("Le décès est avant la naissance.")
        return self


class LignePersonneOut(BaseModel):
    id: uuid.UUID
    nom: str
    roles: list[str]
    oeuvres: int
    naissance: str | None
    deces: str | None
    manque: list[str]


class PagePersonnesOut(BaseModel):
    items: list[LignePersonneOut]
    total: int


class ParticipationOut(BaseModel):
    oeuvre_id: uuid.UUID
    titre: str
    type: str
    annee: int | None
    role: str
    personnage: str | None
    corbeille: bool


class ProcheOut(BaseModel):
    id: uuid.UUID
    nom: str
    oeuvres: list[str]


class FichePersonneOut(BaseModel):
    id: uuid.UUID
    empreinte: str
    nom: str
    bio: str | None
    naissance: str | None
    deces: str | None
    visible: bool
    participations: list[ParticipationOut]
    proches: list[ProcheOut]
    historique: list[HistoriqueOut]


class FusionIn(Entree):
    """`double` disparaît, la personne de l'adresse reste. Les deux empreintes
    sont celles que l'admin a sous les yeux au moment de confirmer."""

    double: uuid.UUID
    empreinte: str = Field(max_length=32)
    empreinte_double: str = Field(max_length=32)


# --- Lire --------------------------------------------------------------------------


def _date_ecrite(p: Person, champ: str) -> str | None:
    d = getattr(p, champ)
    if d is None:
        return None
    return f"{d.year:04d}" if champ in p.attributes.get("annee_seule", []) else str(d)


def _valeurs(p: Person) -> tuple:
    return (
        p.full_name,
        p.bio,
        _date_ecrite(p, "birth_date"),
        _date_ecrite(p, "death_date"),
    )


async def _participations(session: AsyncSession, personne: uuid.UUID) -> list[tuple]:
    r = await session.execute(
        select(Credit, CreditRole.label, Work)
        .join(Work, Work.id == Credit.work_id)
        .join(CreditRole, CreditRole.code == Credit.credit_role_code)
        .where(Credit.person_id == personne)
        .order_by(
            CreditRole.sort_order,
            Work.release_date.desc().nulls_last(),
            Work.id,
            Credit.id,
        )
    )
    return r.all()


def _empreinte(p: Person, lignes: list[tuple]) -> str:
    # Les œuvres comptent : on fusionne ou supprime d'après la liste affichée.
    return empreinte(
        *_valeurs(p),
        sorted(
            (str(c.work_id), c.credit_role_code, c.character_name or "")
            for c, _, _ in lignes
        ),
    )


async def _personne(session: AsyncSession, personne: uuid.UUID) -> Person:
    p = await session.get(Person, personne, populate_existing=True)
    if p is None:  # fusionnée : son ancienne adresse mène à la fiche gardée
        p = await session.scalar(
            select(Person).where(
                Person.attributes.contains({"anciens": [str(personne)]})
            )
        )
    if p is None:
        raise HTTPException(status_code=404, detail="Cette personne n’existe plus.")
    return p


async def _titres(session: AsyncSession, personnes: list[uuid.UUID]) -> dict:
    titres: dict[uuid.UUID, list[str]] = {}
    for pid, titre in await session.execute(
        select(Credit.person_id, Work.title)
        .join(Work, Work.id == Credit.work_id)
        .where(Credit.person_id.in_(personnes))
        .distinct()
        .order_by(Work.title)
    ):
        titres.setdefault(pid, []).append(titre)
    return titres


async def _fiche(session: AsyncSession, p: Person) -> FichePersonneOut:
    lignes = await _participations(session, p.id)
    ressemblance = func.similarity(Person.full_name_norm, p.full_name_norm)
    proches = (
        await session.execute(
            select(Person.id, Person.full_name)
            .where(
                Person.id != p.id,
                Person.full_name_norm.op("%")(p.full_name_norm),
                ressemblance >= RESSEMBLANCE,
            )
            .order_by(ressemblance.desc(), Person.id)
            .limit(5)
        )
    ).all()
    titres = await _titres(session, [i for i, _ in proches])
    return FichePersonneOut(
        id=p.id,
        empreinte=_empreinte(p, lignes),
        nom=p.full_name,
        bio=p.bio,
        naissance=_date_ecrite(p, "birth_date"),
        deces=_date_ecrite(p, "death_date"),
        visible=any(w.deleted_at is None for _, _, w in lignes),
        participations=[
            ParticipationOut(
                oeuvre_id=w.id,
                titre=w.title,
                type=w.work_type_code,
                annee=w.release_date.year if w.release_date else None,
                role=role,
                personnage=c.character_name,
                corbeille=w.deleted_at is not None,
            )
            for c, role, w in lignes
        ],
        proches=[
            ProcheOut(id=i, nom=n, oeuvres=titres.get(i, [])[:3]) for i, n in proches
        ],
        historique=await historique(session, "person", p.id),
    )


@router.get("/personnes", response_model=PagePersonnesOut)
async def lister(
    session: Session,
    _: Admin,
    q: Annotated[str, Query(max_length=200), Texte] = "",
    role: Annotated[str | None, Query(max_length=30), Texte] = None,
    a_completer: bool = False,
    doubles: bool = False,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> PagePersonnesOut:
    conditions = [
        Person.full_name_norm.like(f"%{echapper(mot)}%", escape="\\")
        for mot in normaliser(q).split()[:6]
    ]
    if role:
        conditions.append(
            exists().where(
                Credit.person_id == Person.id, Credit.credit_role_code == role
            )
        )
    if a_completer:
        conditions.append(
            or_(func.coalesce(Person.bio, "") == "", Person.birth_date.is_(None))
        )
    if doubles:
        autre = aliased(Person)
        conditions.append(
            exists().where(
                autre.id != Person.id,
                autre.full_name_norm.op("%")(Person.full_name_norm),
                func.similarity(autre.full_name_norm, Person.full_name_norm)
                >= RESSEMBLANCE,
            )
        )
    total = await session.scalar(select(func.count(Person.id)).where(*conditions))
    personnes = list(
        await session.scalars(
            select(Person)
            .where(*conditions)
            .order_by(Person.full_name_norm, Person.id)
            .limit(PAR_PAGE)
            .offset((page - 1) * PAR_PAGE)
        )
    )
    roles: dict[uuid.UUID, list[str]] = {}
    oeuvres: dict[uuid.UUID, set[uuid.UUID]] = {}
    for pid, wid, libelle in await session.execute(
        select(Credit.person_id, Credit.work_id, CreditRole.label)
        .join(CreditRole, CreditRole.code == Credit.credit_role_code)
        .where(Credit.person_id.in_([p.id for p in personnes]))
        .order_by(CreditRole.sort_order, CreditRole.code)
    ):
        oeuvres.setdefault(pid, set()).add(wid)
        if libelle not in roles.setdefault(pid, []):
            roles[pid].append(libelle)
    return PagePersonnesOut(
        total=total,
        items=[
            LignePersonneOut(
                id=p.id,
                nom=p.full_name,
                roles=roles.get(p.id, []),
                oeuvres=len(oeuvres.get(p.id, ())),
                naissance=_date_ecrite(p, "birth_date"),
                deces=_date_ecrite(p, "death_date"),
                manque=[
                    nom
                    for nom, absent in (
                        ("biographie", not p.bio),
                        ("naissance", p.birth_date is None),
                    )
                    if absent
                ],
            )
            for p in personnes
        ],
    )


@router.get("/personnes/{personne}", response_model=FichePersonneOut)
async def fiche(personne: uuid.UUID, session: Session, _: Admin) -> FichePersonneOut:
    return await _fiche(session, await _personne(session, personne))


# --- Écrire --------------------------------------------------------------------------


async def _verrouillee(
    session: AsyncSession, personne: uuid.UUID, lue: str
) -> tuple[Person, list[tuple]]:
    """La personne sous verrou, à condition qu'elle soit telle que l'admin l'a lue.
    Le verrou bloque aussi l'ajout d'un crédit vers elle (clé étrangère)."""
    p = await session.get(
        Person, personne, populate_existing=True, with_for_update=True
    )
    if p is None:
        raise HTTPException(status_code=404, detail="Cette personne n’existe plus.")
    lignes = await _participations(session, personne)
    if _empreinte(p, lignes) != lue:
        raise conflit()
    return p, lignes


async def _createurs(session: AsyncSession, *personnes: uuid.UUID) -> set[uuid.UUID]:
    """Comptes dont la fiche de créateur cite l'une de ces personnes."""
    await createurs.liberer(session, *personnes)
    return set(
        await session.scalars(
            select(FicheCreateur.user_id).where(
                or_(
                    FicheCreateur.person_id.in_(personnes),
                    FicheCreateur.person_id_validee.in_(personnes),
                )
            )
        )
    )


def _journal(session: AsyncSession, admin, action: str, p: Person, detail=None) -> None:
    journaliser(session, admin.id, action, ("person", p.id), detail, p.full_name)


def _attributs(p: Person, **plus) -> None:
    """JSONB : SQLAlchemy ne voit que le remplacement de l'objet entier."""
    p.attributes = {k: v for k, v in {**p.attributes, **plus}.items() if v != []}


def _poser_dates(p: Person, naissance: str | None, deces: str | None) -> None:
    p.birth_date, p.death_date = _lire_date(naissance), _lire_date(deces)
    if p.death_date and p.birth_date and p.death_date < p.birth_date:
        # Même année, une des deux seulement connue à l'année : « 1950 » vaut le
        # 1er janvier en base, qui passerait avant une naissance au jour près.
        p.death_date = p.birth_date
    seules = (("birth_date", naissance), ("death_date", deces))
    _attributs(p, annee_seule=[c for c, v in seules if v and len(v) == 4])


@router.put("/personnes/{personne}", response_model=FichePersonneOut)
async def modifier(
    personne: uuid.UUID, donnees: PersonneIn, session: Session, admin: Admin
) -> FichePersonneOut:
    p, _ = await _verrouillee(session, personne, donnees.empreinte)
    voulues = (donnees.nom, donnees.bio, donnees.naissance, donnees.deces)
    change = [
        champ
        for champ, avant, apres in zip(
            ("nom", "biographie", "naissance", "décès"),
            _valeurs(p),
            voulues,
            strict=True,
        )
        if avant != apres
    ]
    if change:
        ancien = p.full_name
        p.full_name, p.full_name_norm = donnees.nom, normaliser(donnees.nom)
        p.bio = donnees.bio
        _poser_dates(p, donnees.naissance, donnees.deces)
        _attributs(
            p,
            # Un futur import ne devra pas écraser ces champs-là.
            corriges=sorted({*p.attributes.get("corriges", []), *change}),
        )
        p.updated_at = datetime.now(UTC)
        detail = ", ".join(change)
        if "nom" in change:
            detail += f" (avant : {ancien})"
        _journal(session, admin, "personne_modifiee", p, detail)
        await session.commit()
    return await _fiche(session, await _personne(session, personne))


@router.post("/personnes/{personne}/fusionner", response_model=FichePersonneOut)
async def fusionner(
    personne: uuid.UUID, donnees: FusionIn, session: Session, admin: Admin
) -> FichePersonneOut:
    """Rattache tout ce que porte `double` à `personne`, puis efface `double`."""
    if personne == donnees.double:
        raise HTTPException(status_code=422, detail="C’est la même fiche.")
    # Créateurs reliés en premier : un accord prend ce verrou, puis la personne.
    tenus_createurs = await _createurs(session, personne, donnees.double)
    for compte in sorted(tenus_createurs):
        await createurs.verrouiller(session, compte)
    # Œuvres d'abord, personnes ensuite : le même ordre que la fiche d'une œuvre.
    ids = set(
        await session.scalars(
            select(Credit.work_id).where(Credit.person_id == donnees.double)
        )
    )
    await _verrouiller(session, ids)
    # Les deux fiches dans un ordre fixe : deux fusions croisées s'attendent.
    lues = {
        personne: donnees.empreinte,
        donnees.double: donnees.empreinte_double,
    }
    trouvees = {i: await _verrouillee(session, i, lues[i]) for i in sorted(lues)}
    garde, siennes = trouvees[personne]
    double, venues = trouvees[donnees.double]
    if {c.work_id for c, _, _ in venues} != ids:
        raise conflit()

    relies = await _createurs(session, garde.id, double.id)
    if relies - tenus_createurs:
        raise conflit()
    if len(relies) > 1:
        raise HTTPException(
            status_code=409,
            detail="Ces deux personnes sont reliées à deux créateurs différents.",
        )

    for compte in relies:
        # Ses œuvres vont changer : un accord déjà donné ne portait pas sur elles.
        d = await session.get(CreateurDemande, compte)
        if d and not createurs.a_jour(d, await session.get(FicheCreateur, compte)):
            await session.execute(
                delete(CreateurAccord).where(CreateurAccord.user_id == compte)
            )

    tenus: dict[tuple, dict[str | None, Credit]] = {}
    for c, _, _ in siennes:
        tenus.setdefault((c.work_id, c.credit_role_code), {})[c.character_name] = c
    for c, _, _ in venues:
        memes = tenus.setdefault((c.work_id, c.credit_role_code), {})
        # Déjà dit par la fiche gardée, avec ou sans le personnage.
        dit = memes.get(c.character_name) or (
            next(iter(memes.values()), None) if c.character_name is None else None
        )
        if dit:
            dit.display_order = min(dit.display_order, c.display_order)
            await session.delete(c)
            continue
        vague = memes.pop(None, None)
        if vague:
            # Même rôle, mais le double précise le personnage : on garde le précis,
            # à la meilleure des deux places dans l'équipe.
            c.display_order = min(vague.display_order, c.display_order)
            await session.delete(vague)
        c.person_id = garde.id
        memes[c.character_name] = c
    await session.flush()
    await session.execute(
        update(ExternalRef)
        .where(ExternalRef.person_id == double.id)
        .values(person_id=garde.id)
    )

    for colonne in (FicheCreateur.person_id, FicheCreateur.person_id_validee):
        await session.execute(
            update(FicheCreateur)
            .where(colonne == double.id)
            .values({colonne: garde.id})
            .execution_options(synchronize_session=False)
        )

    # Ce que la fiche gardée ne disait pas, ou disait moins précisément.
    repris, ecartes = [], []
    if not garde.bio and double.bio:
        garde.bio = double.bio
        repris.append("biographie")
    _, _, *dates = _valeurs(garde)
    for i, (nom, autre) in enumerate(
        zip(("naissance", "décès"), _valeurs(double)[2:], strict=True)
    ):
        actuelle = dates[i]
        if not autre or autre == actuelle:
            continue
        essai = [*dates]
        essai[i] = autre
        plus_precise = actuelle and len(actuelle) == 4 and autre.startswith(actuelle)
        if (not actuelle or plus_precise) and _coherentes(*essai):
            dates = essai
            repris.append(nom)
        elif not (actuelle and actuelle.startswith(autre)):
            ecartes.append(f"{nom} {autre}")
    _poser_dates(garde, *dates)
    _attributs(
        garde,
        corriges=sorted({*garde.attributes.get("corriges", []), *repris}),
        # Les anciennes adresses mènent à la fiche gardée (lien partagé).
        anciens=[
            *garde.attributes.get("anciens", []),
            *double.attributes.get("anciens", []),
            str(double.id),
        ],
    )
    garde.updated_at = datetime.now(UTC)
    for w in await session.scalars(
        select(Work).where(Work.id.in_(ids)).order_by(Work.id)
    ):
        # Sa fiche, ouverte ailleurs, cite encore la personne disparue.
        w.version += 1
    detail = f"avec {double.full_name}, {len(ids)} œuvre{'s' if len(ids) > 1 else ''}"
    if repris:
        detail += f" ; repris : {', '.join(repris)}"
    if ecartes:
        detail += f" ; non repris : {', '.join(ecartes)}"
    _journal(session, admin, "personne_fusionnee", garde, detail)
    await session.flush()
    await session.execute(delete(Person).where(Person.id == double.id))
    await session.commit()
    return await _fiche(session, await _personne(session, personne))


@router.post("/personnes/{personne}/supprimer", status_code=204, response_model=None)
async def supprimer(
    personne: uuid.UUID, donnees: EmpreinteIn, session: Session, admin: Admin
) -> None:
    """Seulement une fiche qu'aucune œuvre ne cite, corbeille comprise."""
    p, lignes = await _verrouillee(session, personne, donnees.empreinte)
    if lignes:
        raise HTTPException(
            status_code=409,
            detail="Des œuvres citent cette personne. Retirez-la d’abord de leur équipe.",
        )
    if await _createurs(session, personne):
        raise HTTPException(
            status_code=409, detail="Cette personne est reliée à un créateur."
        )
    _journal(session, admin, "personne_supprimee", p)
    await session.flush()
    await session.execute(delete(Person).where(Person.id == personne))
    await session.commit()
