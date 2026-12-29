"""Organisation de l'équipe : tâches, projets par lots, notes (lot AD4).

Même règle que le catalogue : on n'écrit que sur ce qu'on a lu (empreinte
recalculée sous verrou). Le journal garde les créations, changements d'état et
suppressions, pas chaque retouche de texte.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import Admin, Entree, Session, journaliser
from app.admin.commun import (
    EmpreinteIn,
    Jour,
    Texte,
    conflit,
    echapper,
    empreinte,
)
from app.core.textes import une_ligne
from app.models import (
    AdminAccount,
    EquipeLot,
    EquipeNote,
    EquipeProjet,
    EquipeTache,
)

Statut = Literal["a_faire", "en_cours", "a_verifier", "fait"]
Priorite = Literal["haute", "normale", "basse"]
Etat = Literal["a_venir", "en_cours", "fait"]
STATUTS = {
    "a_faire": "à faire",
    "en_cours": "en cours",
    "a_verifier": "à vérifier",
    "fait": "fait",
}
# Sur le tableau, « Fait » s'arrête aux dernières : le reste se demande.
FAITES_MONTREES = 10
# La fenêtre propose elle-même de reprendre la dernière version.
RIEN = "Rien n’a été enregistré."

router = APIRouter()


# --- Champs communs ------------------------------------------------------------------


def _titre(v: str) -> str:
    v = une_ligne(v)
    if not v:
        raise ValueError("Donnez un nom.")
    return v


def _long(v: str | None) -> str | None:
    return v.strip() or None if v else None


def _date_plausible(v: date | None) -> date | None:
    if v and not 2020 <= v.year <= 2100:
        raise ValueError("Cette date est hors limites.")
    return v


def aujourdhui() -> date:
    return datetime.now(ZoneInfo("Europe/Paris")).date()


async def _verrouiller(session: AsyncSession, modele, i: uuid.UUID, quoi: str):
    x = await session.get(modele, i, populate_existing=True, with_for_update=True)
    if x is None:
        raise HTTPException(status_code=404, detail=f"{quoi} n’existe plus.")
    return x


async def _tenir(session: AsyncSession, modele, i: uuid.UUID | None, quoi: str) -> None:
    """La ligne citée existe, et ne sera pas effacée avant la fin de l'écriture."""
    if i and not await session.scalar(
        select(modele.id)
        .where(modele.id == i)
        .with_for_update(read=True, key_share=True)
    ):
        raise HTTPException(status_code=409, detail=f"{quoi} n’existe plus.")


# --- Tâches ----------------------------------------------------------------------------


class TacheIn(Entree):
    titre: str = Field(max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    lot_id: uuid.UUID | None = None
    statut: Statut = "a_faire"
    priorite: Priorite = "normale"
    bloquant: bool = False
    responsable_id: uuid.UUID | None = None
    echeance: Jour | None = None

    _t = field_validator("titre")(_titre)
    _d = field_validator("description")(_long)
    _e = field_validator("echeance")(_date_plausible)


class TacheModifIn(TacheIn):
    empreinte: str = Field(max_length=32)


class DeplacerIn(Entree):
    """Un glissement : un seul champ change, à condition qu'il vaille encore ce
    que l'écran montrait. Le reste de la tâche n'est pas touché."""

    statut: Statut
    lu: Statut


class DaterIn(Entree):
    echeance: Jour | None
    lue: Jour | None

    _e = field_validator("echeance")(_date_plausible)


class TacheOut(BaseModel):
    id: uuid.UUID
    titre: str
    description: str | None
    lot_id: uuid.UUID | None
    lot: str | None
    projet: str | None
    statut: Statut
    priorite: Priorite
    bloquant: bool
    responsable_id: uuid.UUID | None
    responsable: str | None
    echeance: date | None
    en_retard: bool
    fait_le: datetime | None
    empreinte: str


class TachesOut(BaseModel):
    items: list[TacheOut]
    # Tâches faites au total avec ces filtres, montrées ou non.
    faites: int
    aujourdhui: date


CHAMPS_TACHE = tuple(TacheIn.model_fields)


def _empreinte_tache(t: EquipeTache) -> str:
    return empreinte(*(getattr(t, c) for c in CHAMPS_TACHE))


def _lignes_taches():
    return (
        select(EquipeTache, EquipeLot.nom, EquipeProjet.nom, AdminAccount.nom)
        .outerjoin(EquipeLot, EquipeLot.id == EquipeTache.lot_id)
        .outerjoin(EquipeProjet, EquipeProjet.id == EquipeLot.projet_id)
        .outerjoin(AdminAccount, AdminAccount.id == EquipeTache.responsable_id)
    )


def _vue(ligne, jour: date) -> TacheOut:
    t, lot, projet, responsable = ligne
    return TacheOut(
        id=t.id,
        **{c: getattr(t, c) for c in CHAMPS_TACHE},
        lot=lot,
        projet=projet,
        responsable=responsable,
        en_retard=t.statut != "fait" and t.echeance is not None and t.echeance < jour,
        fait_le=t.fait_le,
        empreinte=_empreinte_tache(t),
    )


async def _tache(session: AsyncSession, i: uuid.UUID) -> TacheOut:
    ligne = (
        await session.execute(
            _lignes_taches()
            .where(EquipeTache.id == i)
            .execution_options(populate_existing=True)
        )
    ).one_or_none()
    if ligne is None:
        raise HTTPException(status_code=404, detail="Cette tâche n’existe plus.")
    return _vue(ligne, aujourdhui())


# Le plus pressé en haut, sans ordre à tenir à la main.
ORDRE = (
    case({"haute": 0, "normale": 1, "basse": 2}, value=EquipeTache.priorite),
    EquipeTache.echeance.asc().nulls_last(),
    EquipeTache.created_at,
    EquipeTache.id,
)


@router.get("/taches", response_model=TachesOut)
async def lister_taches(
    session: Session,
    _: Admin,
    q: Annotated[str, Query(max_length=100), Texte] = "",
    projet: uuid.UUID | None = None,
    lot: uuid.UUID | None = None,
    responsable: uuid.UUID | Literal["personne"] | None = None,
    priorite: Priorite | None = None,
    du: Jour | None = None,
    au: Jour | None = None,
    toutes: bool = False,
) -> TachesOut:
    conditions = []
    if q.strip():
        conditions.append(
            EquipeTache.titre.ilike(f"%{echapper(q.strip())}%", escape="\\")
        )
    if projet:
        conditions.append(EquipeLot.projet_id == projet)
    if lot:
        conditions.append(EquipeTache.lot_id == lot)
    if responsable == "personne":
        conditions.append(EquipeTache.responsable_id.is_(None))
    elif responsable:
        conditions.append(EquipeTache.responsable_id == responsable)
    if priorite:
        conditions.append(EquipeTache.priorite == priorite)
    if du:
        conditions.append(EquipeTache.echeance >= du)
    if au:
        conditions.append(EquipeTache.echeance <= au)

    a_faire = await session.execute(
        _lignes_taches()
        .where(*conditions, EquipeTache.statut != "fait")
        .order_by(*ORDRE)
    )
    requete = (
        _lignes_taches()
        .where(*conditions, EquipeTache.statut == "fait")
        .order_by(EquipeTache.fait_le.desc(), EquipeTache.id)
    )
    # Le calendrier montre tout le mois demandé.
    if not toutes and not (du and au):
        requete = requete.limit(FAITES_MONTREES)
    faites = await session.scalar(
        select(func.count(EquipeTache.id))
        .outerjoin(EquipeLot, EquipeLot.id == EquipeTache.lot_id)
        .where(*conditions, EquipeTache.statut == "fait")
    )
    jour = aujourdhui()
    return TachesOut(
        items=[
            _vue(x, jour) for x in (*a_faire.all(), *(await session.execute(requete)))
        ],
        faites=faites,
        aujourdhui=jour,
    )


@router.get("/taches/{tache}", response_model=TacheOut)
async def lire_tache(tache: uuid.UUID, session: Session, _: Admin) -> TacheOut:
    return await _tache(session, tache)


def _changer_statut(session: AsyncSession, admin, t: EquipeTache, statut: str) -> None:
    if t.statut == statut:
        return
    detail = f"{STATUTS[t.statut]} → {STATUTS[statut]}"
    t.statut = statut
    t.fait_le = datetime.now(UTC) if statut == "fait" else None
    journaliser(
        session, admin.id, "tache_statut", ("equipe_tache", t.id), detail, t.titre
    )


async def _tenir_liens(session: AsyncSession, d: TacheIn) -> None:
    await _tenir(session, EquipeLot, d.lot_id, "Ce lot")
    await _tenir(session, AdminAccount, d.responsable_id, "Ce compte")


async def _refuser_ferme(session: AsyncSession, avant, d: TacheIn) -> None:
    """Un lot archivé ou un compte désactivé peut rester sur une tâche, pas y arriver."""
    if (
        d.lot_id
        and d.lot_id != (avant and avant.lot_id)
        and await session.scalar(
            select(EquipeProjet.archive)
            .join(EquipeLot, EquipeLot.projet_id == EquipeProjet.id)
            .where(EquipeLot.id == d.lot_id)
        )
    ):
        raise HTTPException(
            status_code=409, detail="Ce lot est dans un projet archivé."
        )
    if (
        d.responsable_id
        and d.responsable_id != (avant and avant.responsable_id)
        and not await session.scalar(
            select(AdminAccount.is_active).where(AdminAccount.id == d.responsable_id)
        )
    ):
        raise HTTPException(status_code=409, detail="Ce compte est désactivé.")


def _creer(session: AsyncSession, admin, d: TacheIn) -> EquipeTache:
    t = EquipeTache(
        id=uuid.uuid4(),
        **d.model_dump(),
        fait_le=datetime.now(UTC) if d.statut == "fait" else None,
    )
    session.add(t)
    journaliser(session, admin.id, "tache_creee", ("equipe_tache", t.id), None, t.titre)
    return t


@router.post("/taches", response_model=TacheOut, status_code=201)
async def creer_tache(donnees: TacheIn, session: Session, admin: Admin) -> TacheOut:
    await _tenir_liens(session, donnees)
    await _refuser_ferme(session, None, donnees)
    t = _creer(session, admin, donnees)
    await session.commit()
    return await _tache(session, t.id)


@router.put("/taches/{tache}", response_model=TacheOut)
async def modifier_tache(
    tache: uuid.UUID, donnees: TacheModifIn, session: Session, admin: Admin
) -> TacheOut:
    # Le lot d'abord, la tâche ensuite : le même ordre que la suppression d'un lot.
    await _tenir_liens(session, donnees)
    t = await _verrouiller(session, EquipeTache, tache, "Cette tâche")
    if _empreinte_tache(t) != donnees.empreinte:
        raise conflit(RIEN)
    await _refuser_ferme(session, t, donnees)
    for champ in CHAMPS_TACHE:
        if champ != "statut":
            setattr(t, champ, getattr(donnees, champ))
    _changer_statut(session, admin, t, donnees.statut)
    await session.commit()
    return await _tache(session, tache)


@router.post("/taches/{tache}/statut", response_model=TacheOut)
async def deplacer_tache(
    tache: uuid.UUID, donnees: DeplacerIn, session: Session, admin: Admin
) -> TacheOut:
    t = await _verrouiller(session, EquipeTache, tache, "Cette tâche")
    if t.statut != donnees.lu:
        raise conflit(RIEN)
    _changer_statut(session, admin, t, donnees.statut)
    await session.commit()
    return await _tache(session, tache)


@router.post("/taches/{tache}/echeance", response_model=TacheOut)
async def dater_tache(
    tache: uuid.UUID, donnees: DaterIn, session: Session, _: Admin
) -> TacheOut:
    t = await _verrouiller(session, EquipeTache, tache, "Cette tâche")
    if t.echeance != donnees.lue:
        raise conflit(RIEN)
    t.echeance = donnees.echeance
    await session.commit()
    return await _tache(session, tache)


@router.post("/taches/{tache}/supprimer", status_code=204, response_model=None)
async def supprimer_tache(
    tache: uuid.UUID, donnees: EmpreinteIn, session: Session, admin: Admin
) -> None:
    t = await _verrouiller(session, EquipeTache, tache, "Cette tâche")
    if _empreinte_tache(t) != donnees.empreinte:
        raise conflit(RIEN)
    journaliser(
        session, admin.id, "tache_supprimee", ("equipe_tache", t.id), None, t.titre
    )
    await session.delete(t)
    await session.commit()


# --- Projets et lots ---------------------------------------------------------------------


class ProjetIn(Entree):
    nom: str = Field(max_length=120)
    description: str | None = Field(default=None, max_length=500)
    echeance: str | None = Field(default=None, max_length=60)

    _n = field_validator("nom")(_titre)
    _d = field_validator("description")(_long)
    _e = field_validator("echeance")(une_ligne)


class ProjetModifIn(ProjetIn):
    archive: bool
    empreinte: str = Field(max_length=32)


class LotIn(ProjetIn):
    etat: Etat = "a_venir"


class LotModifIn(LotIn):
    empreinte: str = Field(max_length=32)


class OrdreIn(Entree):
    ids: list[uuid.UUID] = Field(max_length=200)
    lus: list[uuid.UUID] = Field(max_length=200)


class LigneProjetOut(BaseModel):
    id: uuid.UUID
    nom: str
    description: str | None
    echeance: str | None
    archive: bool
    lots: int
    lots_faits: int
    bloquants: int


class LotOut(BaseModel):
    id: uuid.UUID
    nom: str
    description: str | None
    etat: Etat
    echeance: str | None
    taches: int
    taches_faites: int
    empreinte: str


class ProjetOut(BaseModel):
    id: uuid.UUID
    nom: str
    description: str | None
    echeance: str | None
    archive: bool
    empreinte: str
    lots: list[LotOut]
    bloquants: list[TacheOut]


CHAMPS_PROJET = ("nom", "description", "echeance", "archive")
CHAMPS_LOT = ("nom", "description", "echeance", "etat")


def _empreinte(x, champs: tuple[str, ...]) -> str:
    return empreinte(*(getattr(x, c) for c in champs))


@router.get("/projets", response_model=list[LigneProjetOut])
async def lister_projets(session: Session, _: Admin) -> list[LigneProjetOut]:
    lots = (
        select(
            EquipeLot.projet_id,
            func.count().label("lots"),
            func.count().filter(EquipeLot.etat == "fait").label("faits"),
        )
        .group_by(EquipeLot.projet_id)
        .subquery()
    )
    bloquants = (
        select(EquipeLot.projet_id, func.count().label("n"))
        .join(EquipeTache, EquipeTache.lot_id == EquipeLot.id)
        .where(EquipeTache.bloquant, EquipeTache.statut != "fait")
        .group_by(EquipeLot.projet_id)
        .subquery()
    )
    r = await session.execute(
        select(
            EquipeProjet,
            func.coalesce(lots.c.lots, 0),
            func.coalesce(lots.c.faits, 0),
            func.coalesce(bloquants.c.n, 0),
        )
        .outerjoin(lots, lots.c.projet_id == EquipeProjet.id)
        .outerjoin(bloquants, bloquants.c.projet_id == EquipeProjet.id)
        .order_by(EquipeProjet.archive, EquipeProjet.created_at, EquipeProjet.id)
    )
    return [
        LigneProjetOut(
            id=p.id,
            **{c: getattr(p, c) for c in CHAMPS_PROJET},
            lots=n,
            lots_faits=f,
            bloquants=b,
        )
        for p, n, f, b in r
    ]


async def _projet(session: AsyncSession, i: uuid.UUID) -> ProjetOut:
    p = await session.get(EquipeProjet, i, populate_existing=True)
    if p is None:
        raise HTTPException(status_code=404, detail="Ce projet n’existe plus.")
    lots = await session.execute(
        select(
            EquipeLot,
            func.count(EquipeTache.id),
            func.count(EquipeTache.id).filter(EquipeTache.statut == "fait"),
        )
        .outerjoin(EquipeTache, EquipeTache.lot_id == EquipeLot.id)
        .where(EquipeLot.projet_id == i)
        .group_by(EquipeLot.id)
        .order_by(EquipeLot.position, EquipeLot.id)
        .execution_options(populate_existing=True)
    )
    bloquants = await session.execute(
        _lignes_taches()
        .where(
            EquipeLot.projet_id == i,
            EquipeTache.bloquant,
            EquipeTache.statut != "fait",
        )
        .order_by(*ORDRE)
    )
    jour = aujourdhui()
    return ProjetOut(
        id=p.id,
        **{c: getattr(p, c) for c in CHAMPS_PROJET},
        empreinte=_empreinte(p, CHAMPS_PROJET),
        lots=[
            LotOut(
                id=x.id,
                **{c: getattr(x, c) for c in CHAMPS_LOT},
                taches=n,
                taches_faites=f,
                empreinte=_empreinte(x, CHAMPS_LOT),
            )
            for x, n, f in lots
        ],
        bloquants=[_vue(x, jour) for x in bloquants],
    )


@router.get("/projets/{projet}", response_model=ProjetOut)
async def lire_projet(projet: uuid.UUID, session: Session, _: Admin) -> ProjetOut:
    return await _projet(session, projet)


@router.post("/projets", response_model=ProjetOut, status_code=201)
async def creer_projet(donnees: ProjetIn, session: Session, admin: Admin) -> ProjetOut:
    p = EquipeProjet(id=uuid.uuid4(), **donnees.model_dump())
    session.add(p)
    journaliser(session, admin.id, "projet_cree", ("equipe_projet", p.id), None, p.nom)
    await session.commit()
    return await _projet(session, p.id)


@router.put("/projets/{projet}", response_model=ProjetOut)
async def modifier_projet(
    projet: uuid.UUID, donnees: ProjetModifIn, session: Session, admin: Admin
) -> ProjetOut:
    p = await _verrouiller(session, EquipeProjet, projet, "Ce projet")
    if _empreinte(p, CHAMPS_PROJET) != donnees.empreinte:
        raise conflit(RIEN)
    if p.archive != donnees.archive:
        action = "projet_archive" if donnees.archive else "projet_rouvert"
        journaliser(
            session, admin.id, action, ("equipe_projet", p.id), None, donnees.nom
        )
    for champ in CHAMPS_PROJET:
        setattr(p, champ, getattr(donnees, champ))
    await session.commit()
    return await _projet(session, projet)


@router.post("/projets/{projet}/supprimer", status_code=204, response_model=None)
async def supprimer_projet(
    projet: uuid.UUID, donnees: EmpreinteIn, session: Session, admin: Admin
) -> None:
    """Un projet vide seulement ; sinon, on l'archive."""
    p = await _verrouiller(session, EquipeProjet, projet, "Ce projet")
    if _empreinte(p, CHAMPS_PROJET) != donnees.empreinte:
        raise conflit(RIEN)
    if await session.scalar(
        select(EquipeLot.id).where(EquipeLot.projet_id == projet).limit(1)
    ):
        raise HTTPException(
            status_code=409,
            detail="Ce projet a des lots. Archivez-le, ou supprimez-les d’abord.",
        )
    journaliser(
        session, admin.id, "projet_supprime", ("equipe_projet", p.id), None, p.nom
    )
    await session.delete(p)
    await session.commit()


@router.post("/projets/{projet}/lots", response_model=ProjetOut, status_code=201)
async def creer_lot(
    projet: uuid.UUID, donnees: LotIn, session: Session, admin: Admin
) -> ProjetOut:
    # Le projet sous verrou : deux ajouts simultanés n'ont pas la même place.
    p = await _verrouiller(session, EquipeProjet, projet, "Ce projet")
    if p.archive:
        raise HTTPException(
            status_code=409, detail="Ce projet est archivé. Rouvrez-le d’abord."
        )
    fin = await session.scalar(
        select(func.coalesce(func.max(EquipeLot.position), -1)).where(
            EquipeLot.projet_id == projet
        )
    )
    x = EquipeLot(
        id=uuid.uuid4(), projet_id=projet, position=fin + 1, **donnees.model_dump()
    )
    session.add(x)
    journaliser(session, admin.id, "lot_cree", ("equipe_lot", x.id), None, x.nom)
    await session.commit()
    return await _projet(session, projet)


@router.put("/projets/{projet}/ordre", response_model=ProjetOut)
async def ordonner_lots(
    projet: uuid.UUID, donnees: OrdreIn, session: Session, _: Admin
) -> ProjetOut:
    await _verrouiller(session, EquipeProjet, projet, "Ce projet")
    lots = list(
        await session.scalars(
            select(EquipeLot)
            .where(EquipeLot.projet_id == projet)
            .order_by(EquipeLot.position, EquipeLot.id)
        )
    )
    if [x.id for x in lots] != donnees.lus:
        raise conflit(RIEN)
    if sorted(donnees.ids) != sorted(donnees.lus):
        raise HTTPException(status_code=422, detail="Liste de lots incomplète.")
    places = {i: n for n, i in enumerate(donnees.ids)}
    for x in lots:
        x.position = places[x.id]
    await session.commit()
    return await _projet(session, projet)


@router.put("/lots/{lot}", response_model=ProjetOut)
async def modifier_lot(
    lot: uuid.UUID, donnees: LotModifIn, session: Session, admin: Admin
) -> ProjetOut:
    x = await _verrouiller(session, EquipeLot, lot, "Ce lot")
    if _empreinte(x, CHAMPS_LOT) != donnees.empreinte:
        raise conflit(RIEN)
    if x.etat != donnees.etat:
        etats = {"a_venir": "à venir", "en_cours": "en cours", "fait": "fait"}
        journaliser(
            session,
            admin.id,
            "lot_etat",
            ("equipe_lot", x.id),
            f"{etats[x.etat]} → {etats[donnees.etat]}",
            donnees.nom,
        )
    for champ in CHAMPS_LOT:
        setattr(x, champ, getattr(donnees, champ))
    await session.commit()
    return await _projet(session, x.projet_id)


@router.post("/lots/{lot}/supprimer", response_model=ProjetOut)
async def supprimer_lot(
    lot: uuid.UUID, donnees: EmpreinteIn, session: Session, admin: Admin
) -> ProjetOut:
    """Ses tâches restent, sans lot."""
    x = await _verrouiller(session, EquipeLot, lot, "Ce lot")
    if _empreinte(x, CHAMPS_LOT) != donnees.empreinte:
        raise conflit(RIEN)
    projet = x.projet_id
    journaliser(session, admin.id, "lot_supprime", ("equipe_lot", x.id), None, x.nom)
    await session.delete(x)
    await session.commit()
    return await _projet(session, projet)


# --- Notes ---------------------------------------------------------------------------------


class NoteIn(Entree):
    titre: str = Field(max_length=200)
    texte: str | None = Field(default=None, max_length=8000)
    etiquette: str | None = Field(default=None, max_length=40)

    _t = field_validator("titre")(_titre)
    _x = field_validator("texte")(_long)
    _e = field_validator("etiquette")(une_ligne)


class NoteModifIn(NoteIn):
    empreinte: str = Field(max_length=32)


class NoteOut(BaseModel):
    id: uuid.UUID
    titre: str
    texte: str | None
    etiquette: str | None
    auteur: str | None
    creee_le: datetime
    tache_id: uuid.UUID | None
    empreinte: str


class NotesOut(BaseModel):
    items: list[NoteOut]
    etiquettes: list[str]


CHAMPS_NOTE = ("titre", "texte", "etiquette", "tache_id")


def _note(n: EquipeNote, auteur: str | None) -> NoteOut:
    return NoteOut(
        id=n.id,
        **{c: getattr(n, c) for c in CHAMPS_NOTE},
        auteur=auteur,
        creee_le=n.created_at,
        empreinte=_empreinte(n, CHAMPS_NOTE),
    )


async def _lire_note(session: AsyncSession, i: uuid.UUID) -> NoteOut:
    r = await session.execute(
        select(EquipeNote, AdminAccount.nom)
        .outerjoin(AdminAccount, AdminAccount.id == EquipeNote.auteur_id)
        .where(EquipeNote.id == i)
        .execution_options(populate_existing=True)
    )
    ligne = r.one_or_none()
    if ligne is None:
        raise HTTPException(status_code=404, detail="Cette note n’existe plus.")
    return _note(*ligne)


@router.get("/notes", response_model=NotesOut)
async def lister_notes(
    session: Session,
    _: Admin,
    q: Annotated[str, Query(max_length=100), Texte] = "",
    etiquette: Annotated[str | None, Query(max_length=40), Texte] = None,
) -> NotesOut:
    conditions = []
    if q.strip():
        motif = f"%{echapper(q.strip())}%"
        conditions.append(
            or_(
                EquipeNote.titre.ilike(motif, escape="\\"),
                EquipeNote.texte.ilike(motif, escape="\\"),
            )
        )
    if etiquette:
        conditions.append(EquipeNote.etiquette == etiquette)
    r = await session.execute(
        select(EquipeNote, AdminAccount.nom)
        .outerjoin(AdminAccount, AdminAccount.id == EquipeNote.auteur_id)
        .where(*conditions)
        .order_by(EquipeNote.created_at.desc(), EquipeNote.id)
    )
    etiquettes = await session.scalars(
        select(EquipeNote.etiquette)
        .where(EquipeNote.etiquette.is_not(None))
        .distinct()
        .order_by(EquipeNote.etiquette)
    )
    return NotesOut(items=[_note(*x) for x in r], etiquettes=list(etiquettes))


@router.get("/notes/{note}", response_model=NoteOut)
async def lire_note(note: uuid.UUID, session: Session, _: Admin) -> NoteOut:
    return await _lire_note(session, note)


@router.post("/notes", response_model=NoteOut, status_code=201)
async def creer_note(donnees: NoteIn, session: Session, admin: Admin) -> NoteOut:
    n = EquipeNote(id=uuid.uuid4(), auteur_id=admin.id, **donnees.model_dump())
    session.add(n)
    journaliser(session, admin.id, "note_creee", ("equipe_note", n.id), None, n.titre)
    await session.commit()
    return await _lire_note(session, n.id)


@router.put("/notes/{note}", response_model=NoteOut)
async def modifier_note(
    note: uuid.UUID, donnees: NoteModifIn, session: Session, _: Admin
) -> NoteOut:
    n = await _verrouiller(session, EquipeNote, note, "Cette note")
    if _empreinte(n, CHAMPS_NOTE) != donnees.empreinte:
        raise conflit(RIEN)
    n.titre, n.texte, n.etiquette = donnees.titre, donnees.texte, donnees.etiquette
    await session.commit()
    return await _lire_note(session, note)


@router.post("/notes/{note}/tache", response_model=TacheOut, status_code=201)
async def note_en_tache(
    note: uuid.UUID, donnees: EmpreinteIn, session: Session, admin: Admin
) -> TacheOut:
    """La tâche reprend le titre et le texte ; la note reste, reliée à elle."""
    n = await _verrouiller(session, EquipeNote, note, "Cette note")
    if n.tache_id:
        raise HTTPException(status_code=409, detail="Cette note a déjà sa tâche.")
    if _empreinte(n, CHAMPS_NOTE) != donnees.empreinte:
        raise conflit(RIEN)
    if n.texte and len(n.texte) > 4000:
        raise HTTPException(
            status_code=422,
            detail="Texte trop long pour une tâche (4 000 caractères au plus).",
        )
    t = _creer(session, admin, TacheIn(titre=n.titre, description=n.texte))
    await session.flush()
    await session.execute(
        update(EquipeNote).where(EquipeNote.id == note).values(tache_id=t.id)
    )
    await session.commit()
    return await _tache(session, t.id)


@router.post("/notes/{note}/supprimer", status_code=204, response_model=None)
async def supprimer_note(
    note: uuid.UUID, donnees: EmpreinteIn, session: Session, admin: Admin
) -> None:
    n = await _verrouiller(session, EquipeNote, note, "Cette note")
    if _empreinte(n, CHAMPS_NOTE) != donnees.empreinte:
        raise conflit(RIEN)
    journaliser(
        session, admin.id, "note_supprimee", ("equipe_note", n.id), None, n.titre
    )
    await session.delete(n)
    await session.commit()


# --- Listes des formulaires -----------------------------------------------------------------


class ChoixOut(BaseModel):
    id: uuid.UUID
    nom: str
    # Compte désactivé ou projet archivé : à filtrer encore, plus à choisir.
    ferme: bool


class ChoixLotOut(ChoixOut):
    projet_id: uuid.UUID
    projet: str


class ListesOut(BaseModel):
    admins: list[ChoixOut]
    lots: list[ChoixLotOut]


@router.get("/organisation", response_model=ListesOut)
async def listes(session: Session, _: Admin) -> ListesOut:
    admins = await session.execute(
        select(AdminAccount.id, AdminAccount.nom, AdminAccount.is_active).order_by(
            AdminAccount.nom, AdminAccount.id
        )
    )
    lots = await session.execute(
        select(EquipeLot, EquipeProjet)
        .join(EquipeProjet, EquipeProjet.id == EquipeLot.projet_id)
        .order_by(
            EquipeProjet.created_at, EquipeProjet.id, EquipeLot.position, EquipeLot.id
        )
    )
    return ListesOut(
        admins=[ChoixOut(id=i, nom=n, ferme=not actif) for i, n, actif in admins],
        lots=[
            ChoixLotOut(
                id=x.id, nom=x.nom, ferme=p.archive, projet_id=p.id, projet=p.nom
            )
            for x, p in lots
        ],
    )
