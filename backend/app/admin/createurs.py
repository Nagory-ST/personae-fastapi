"""Validation des créateurs (lot CR) : deux fondateurs distincts, ou rien.

Un accord porte sur ce que le fondateur a LU : si la demande ou la personne reliée a
changé depuis, il est refusé. Refuser ou révoquer : un seul fondateur suffit.
"""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from app.admin.auth import Admin, Session, journaliser
from app.admin.commun import (
    EmpreinteIn,
    HistoriqueOut,
    conflit,
    echapper,
    empreinte,
    historique,
)
from app.admin.comptes import MotifIn
from app.models import (
    AdminAccount,
    AppUser,
    CreateurAccord,
    CreateurDemande,
    Credit,
    FicheCreateur,
    Person,
    Review,
)
from app.services import createurs
from app.services.recherche import normaliser

PAR_PAGE = 25
router = APIRouter()

Etat = Literal["demandee", "second_accord", "validee", "refusee", "revoquee", "retiree"]


class VersionOut(BaseModel):
    nom: str
    texte: str | None
    lien: str
    domaines: list[str]


class DemandeOut(VersionOut):
    message: str | None
    code: str
    code_expire: datetime
    envoyee_le: datetime


class PersonneLieeOut(BaseModel):
    id: uuid.UUID
    nom: str
    oeuvres: int


class AccordOut(BaseModel):
    fondateur: str
    # Faux : donné à une version modifiée depuis, ou par un fondateur retiré.
    valable: bool


class LigneOut(BaseModel):
    compte: uuid.UUID
    nom: str
    pseudo: str
    etat: Etat
    en_ligne: bool
    sans_personne: bool
    depuis: datetime


class PageCreateursOut(BaseModel):
    items: list[LigneOut]
    total: int
    a_decider: int
    fondateurs: int


class FicheOut(BaseModel):
    compte: uuid.UUID
    pseudo: str
    profil: str
    actif: bool
    etat: Etat
    motif: str | None
    # `None` : le membre a retiré sa page. Reste la fiche, qui l'empêche toujours de
    # noter ses propres œuvres ; la révoquer lève cette règle.
    demande: DemandeOut | None
    version_en_ligne: VersionOut | None
    # Celle de la page, ou celle qu'elle reprendra : un fondateur l'approuve aussi.
    adresse: str | None
    en_ligne: bool
    personne: PersonneLieeOut | None
    # Notes de ce membre sur les œuvres de cette personne : hors des moyennes dès la
    # validation.
    avis_ecartes: int
    accords: list[AccordOut]
    fondateurs: int
    je_suis_fondateur: bool
    empreinte: str
    historique: list[HistoriqueOut]


class PersonneIn(EmpreinteIn):
    personne: uuid.UUID | None


class DecisionIn(MotifIn, EmpreinteIn):
    pass


def _lue(d: CreateurDemande | None, f: FicheCreateur | None) -> str:
    return empreinte(
        createurs.empreinte(d) if d else None,
        f.person_id if f else None,
        # Une révocation vue d'un autre onglet change aussi ce qu'on a lu.
        f.validee_le if f else None,
        f.decidee_le if f else None,
    )


def _etat(d: CreateurDemande | None, f: FicheCreateur | None, accords) -> str:
    return createurs.etat(d, f, accords) if d else "retiree"


async def _lire(
    session: Session, compte: uuid.UUID
) -> tuple[CreateurDemande | None, FicheCreateur | None]:
    d = await session.get(CreateurDemande, compte, populate_existing=True)
    f = await session.get(FicheCreateur, compte, populate_existing=True)
    if d is None and (f is None or f.validee_le is None):
        raise HTTPException(status_code=404, detail="Aucune demande pour ce compte.")
    return d, f


def _fondateurs():
    return (
        AdminAccount.fondateur.is_(True)
        & AdminAccount.is_active.is_(True)
        & AdminAccount.active_le.is_not(None)
    )


async def _fiche(session: Session, compte: uuid.UUID, admin: AdminAccount) -> FicheOut:
    d, f = await _lire(session, compte)
    membre = (
        await session.execute(
            select(AppUser.pseudo, AppUser.visibilite, AppUser.is_active).where(
                AppUser.id == compte
            )
        )
    ).one()
    donnes = (
        await session.execute(
            select(CreateurAccord.empreinte, AdminAccount.nom, _fondateurs())
            .join(AdminAccount, AdminAccount.id == CreateurAccord.admin_id)
            .where(CreateurAccord.user_id == compte)
            .order_by(CreateurAccord.created_at)
        )
    ).all()
    attendue = createurs.empreinte(d) if d else f.empreinte_validee
    personne, ecartes = None, 0
    if f and f.person_id:
        siennes = select(Credit.work_id).where(Credit.person_id == f.person_id)
        personne = PersonneLieeOut(
            id=f.person_id,
            nom=await session.scalar(
                select(Person.full_name).where(Person.id == f.person_id)
            ),
            oeuvres=await session.scalar(
                select(func.count(func.distinct(Credit.work_id))).where(
                    Credit.person_id == f.person_id
                )
            ),
        )
        ecartes = await session.scalar(
            select(func.count(Review.id)).where(
                Review.user_id == compte,
                Review.work_id.in_(siennes),
                Review.status == "publie",
            )
        )
    etat = _etat(d, f, {e for e, _, _ in donnes})
    publiee = bool(f and f.validee_le)
    return FicheOut(
        compte=compte,
        pseudo=membre.pseudo,
        profil=membre.visibilite,
        actif=membre.is_active,
        etat=etat,
        motif=f.motif if etat in ("refusee", "revoquee") else None,
        demande=DemandeOut(
            nom=d.nom,
            texte=d.texte,
            lien=d.lien,
            domaines=d.domaines,
            message=d.message,
            code=d.code,
            code_expire=d.code_expire,
            envoyee_le=d.updated_at,
        )
        if d
        else None,
        version_en_ligne=VersionOut(
            nom=f.nom, texte=f.texte, lien=f.lien, domaines=f.domaines
        )
        if publiee
        else None,
        adresse=f.adresse if f else None,
        en_ligne=await createurs.visible(session, compte),
        personne=personne,
        avis_ecartes=ecartes,
        accords=[
            AccordOut(fondateur=nom, valable=e == attendue and tient)
            for e, nom, tient in donnes
        ],
        fondateurs=await _nombre_fondateurs(session),
        je_suis_fondateur=admin.fondateur,
        empreinte=_lue(d, f),
        historique=[
            h
            for h in await historique(session, "app_user", compte)
            if h.action.startswith("createur_")
        ],
    )


async def _nombre_fondateurs(session: Session) -> int:
    return await session.scalar(
        select(func.count(AdminAccount.id)).where(_fondateurs())
    )


@router.get("/createurs", response_model=PageCreateursOut)
async def lister(
    session: Session,
    _: Admin,
    etat: Annotated[Etat | None, Query()] = None,
    page: Annotated[int, Query(ge=1, le=10_000)] = 1,
) -> PageCreateursOut:
    """L'état se calcule : on lit toutes les demandes (une par membre au plus)."""
    accords: dict[uuid.UUID, set[str]] = {}
    for compte, e in await session.execute(
        select(CreateurAccord.user_id, CreateurAccord.empreinte)
    ):
        accords.setdefault(compte, set()).add(e)
    visibles = set(
        await session.scalars(
            select(FicheCreateur.user_id)
            .join(AppUser, AppUser.id == FicheCreateur.user_id)
            .where(createurs.en_ligne())
        )
    )
    lignes = [
        LigneOut(
            compte=compte,
            nom=d.nom if d else f.nom,
            pseudo=pseudo,
            etat=_etat(d, f, accords.get(compte, ())),
            en_ligne=compte in visibles,
            sans_personne=not (f and f.person_id),
            depuis=d.updated_at if d else f.updated_at,
        )
        for compte, pseudo, d, f in await session.execute(
            select(
                AppUser.id,
                AppUser.pseudo,
                CreateurDemande,
                FicheCreateur,
            )
            .outerjoin(CreateurDemande, CreateurDemande.user_id == AppUser.id)
            .outerjoin(FicheCreateur, FicheCreateur.user_id == AppUser.id)
            .where(
                or_(
                    CreateurDemande.user_id.is_not(None),
                    FicheCreateur.validee_le.is_not(None),
                )
            )
        )
    ]
    attente = ("demandee", "second_accord")
    # Ce qui attend une décision d'abord, la plus ancienne en tête.
    lignes.sort(key=lambda x: (x.etat not in attente, x.depuis, x.compte))
    choisies = [x for x in lignes if etat is None or x.etat == etat]
    return PageCreateursOut(
        items=choisies[(page - 1) * PAR_PAGE : page * PAR_PAGE],
        total=len(choisies),
        a_decider=sum(x.etat in attente for x in lignes),
        fondateurs=await _nombre_fondateurs(session),
    )


@router.get("/createurs/{compte}", response_model=FicheOut)
async def fiche(compte: uuid.UUID, session: Session, admin: Admin) -> FicheOut:
    return await _fiche(session, compte, admin)


async def _tenir(
    session: Session, compte: uuid.UUID, lue: str
) -> tuple[CreateurDemande | None, FicheCreateur | None]:
    """La demande sous verrou, telle que l'admin l'a lue."""
    await createurs.verrouiller(session, compte)
    d, f = await _lire(session, compte)
    if _lue(d, f) != lue:
        raise conflit("Relisez-la avant de décider.")
    return d, f


def _exiger_fondateur(admin: AdminAccount) -> None:
    if not admin.fondateur:
        raise HTTPException(
            status_code=403, detail="Cette décision revient aux fondateurs."
        )


async def _creer_si_absente(session: Session, compte: uuid.UUID) -> FicheCreateur:
    await session.execute(
        insert(FicheCreateur).values(user_id=compte).on_conflict_do_nothing()
    )
    return await session.get(FicheCreateur, compte, populate_existing=True)


@router.post("/createurs/{compte}/personne", response_model=FicheOut)
async def relier(
    compte: uuid.UUID, donnees: PersonneIn, session: Session, admin: Admin
) -> FicheOut:
    """Relie (ou délie) la personne du catalogue. C'est un changement public, ses
    œuvres s'affichent : les accords déjà donnés tombent."""
    d, f = await _tenir(session, compte, donnees.empreinte)
    if d is None:
        raise HTTPException(status_code=409, detail="Le membre a retiré sa page.")
    if donnees.personne == (f.person_id if f else None):
        return await _fiche(session, compte, admin)
    nom = None
    if donnees.personne:
        nom = await session.scalar(
            select(Person.full_name).where(Person.id == donnees.personne)
        )
        if nom is None:
            raise HTTPException(status_code=422, detail="Personne inconnue.")
        await createurs.liberer(session, donnees.personne)
        prise = await session.scalar(
            select(FicheCreateur.user_id).where(
                FicheCreateur.user_id != compte,
                or_(
                    FicheCreateur.person_id == donnees.personne,
                    FicheCreateur.person_id_validee == donnees.personne,
                ),
            )
        )
        if prise:
            raise _deja_reliee()
    f = f or await _creer_si_absente(session, compte)
    f.person_id = donnees.personne
    await session.execute(
        delete(CreateurAccord).where(CreateurAccord.user_id == compte)
    )
    journaliser(
        session,
        admin.id,
        "createur_personne",
        ("app_user", compte),
        f"relié à {nom}" if nom else "relié à personne",
    )
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise _deja_reliee() from None
    return await _fiche(session, compte, admin)


def _deja_reliee() -> HTTPException:
    return HTTPException(
        status_code=409, detail="Cette personne est déjà reliée à un autre créateur."
    )


async def _adresse_libre(session: Session, nom: str) -> str:
    # Deux validations simultanées ne prennent pas la même adresse.
    await session.execute(
        select(func.pg_advisory_xact_lock(func.hashtextextended("createur-adresse", 0)))
    )
    base = re.sub(r"[^a-z0-9]+", "-", normaliser(nom)).strip("-")[:60].strip("-")
    base = base or "createur"
    prises = set(
        await session.scalars(
            select(FicheCreateur.adresse).where(
                FicheCreateur.adresse.like(f"{echapper(base)}%", escape="\\")
            )
        )
    )
    n, adresse = 1, base
    while adresse in prises:
        n += 1
        adresse = f"{base}-{n}"
    return adresse


@router.post("/createurs/{compte}/accord", response_model=FicheOut)
async def accorder(
    compte: uuid.UUID, donnees: EmpreinteIn, session: Session, admin: Admin
) -> FicheOut:
    """Le second accord met en ligne, dans la même transaction."""
    _exiger_fondateur(admin)
    d, f = await _tenir(session, compte, donnees.empreinte)
    if d is None:
        raise HTTPException(status_code=409, detail="Le membre a retiré sa page.")
    lue = createurs.empreinte(d)
    if createurs.etat(d, f, ()) != "demandee":
        raise HTTPException(
            status_code=409, detail="Une décision est déjà prise sur cette version."
        )
    # Son compte d'abord, son accord ensuite : le même ordre que son retrait en ligne
    # de commande, sinon les deux s'attendent.
    await session.execute(
        select(AdminAccount.id)
        .where(AdminAccount.id == admin.id)
        .with_for_update(read=True)
    )
    pose = insert(CreateurAccord).values(
        user_id=compte, admin_id=admin.id, empreinte=lue
    )
    pris = await session.scalar(
        pose.on_conflict_do_update(
            index_elements=["user_id", "admin_id"],
            set_={"empreinte": lue, "created_at": func.now()},
            where=CreateurAccord.empreinte != lue,
        ).returning(CreateurAccord.admin_id)
    )
    if pris is None:
        raise HTTPException(
            status_code=409, detail="Vous avez déjà donné votre accord."
        )
    # Fondateurs verrouillés : l'un d'eux ne peut pas être retiré pendant qu'on compte.
    valables = list(
        await session.scalars(
            select(AdminAccount.id)
            .join(CreateurAccord, CreateurAccord.admin_id == AdminAccount.id)
            .where(
                CreateurAccord.user_id == compte,
                CreateurAccord.empreinte == lue,
                _fondateurs(),
            )
            .order_by(AdminAccount.id)
            .with_for_update(of=AdminAccount, read=True)
        )
    )
    if admin.id not in valables:
        raise HTTPException(status_code=403, detail="Vous n’êtes plus fondateur.")
    validee = len(valables) >= createurs.ACCORDS_REQUIS
    if validee:
        f = f or await _creer_si_absente(session, compte)
        f.adresse = f.adresse or await _adresse_libre(session, d.nom)
        f.nom, f.texte, f.lien, f.domaines = d.nom, d.texte, d.lien, d.domaines
        f.person_id_validee = f.person_id
        f.empreinte_validee, f.validee_le = lue, datetime.now(UTC)
        f.decision = f.decision_empreinte = f.motif = f.decidee_le = None
    journaliser(
        session,
        admin.id,
        "createur_valide" if validee else "createur_accord",
        ("app_user", compte),
    )
    try:
        await session.commit()
    except IntegrityError:
        # La personne reliée vient d'être réunie à une autre fiche.
        await session.rollback()
        raise conflit("Relisez-la avant de décider.") from None
    return await _fiche(session, compte, admin)


async def _decider(
    session: Session,
    admin: AdminAccount,
    compte: uuid.UUID,
    donnees: DecisionIn,
    quoi: str,
) -> FicheOut | None:
    _exiger_fondateur(admin)
    d, f = await _tenir(session, compte, donnees.empreinte)
    if quoi == "refusee":
        permis = d is not None and createurs.etat(d, f, ()) == "demandee"
    else:
        permis = f is not None and f.validee_le is not None
    if not permis:
        raise HTTPException(
            status_code=409, detail="Une décision est déjà prise sur cette version."
        )
    f = f or await _creer_si_absente(session, compte)
    f.decision, f.motif, f.decidee_le = quoi, donnees.motif, datetime.now(UTC)
    f.decision_empreinte = createurs.empreinte(d) if d else None
    if quoi == "revoquee":
        f.validee_le = f.empreinte_validee = f.person_id_validee = None
        # L'adresse part aussi : elle peut porter le nom usurpé.
        f.adresse = f.nom = f.texte = f.lien = f.domaines = None
    # Une demande écartée ne garde pas la personne : le vrai artiste doit pouvoir y
    # être relié.
    f.person_id = f.person_id_validee
    await session.execute(
        delete(CreateurAccord).where(CreateurAccord.user_id == compte)
    )
    journaliser(
        session,
        admin.id,
        "createur_refuse" if quoi == "refusee" else "createur_revoque",
        ("app_user", compte),
        donnees.motif,
    )
    await session.commit()
    # Le membre avait déjà retiré sa page : il ne reste rien à montrer.
    return await _fiche(session, compte, admin) if d else None


@router.post("/createurs/{compte}/refuser", response_model=FicheOut)
async def refuser(
    compte: uuid.UUID, donnees: DecisionIn, session: Session, admin: Admin
) -> FicheOut:
    """Le motif est montré au membre. La version déjà en ligne, s'il y en a une, y
    reste : pour la retirer, il faut révoquer."""
    return await _decider(session, admin, compte, donnees, "refusee")


@router.post("/createurs/{compte}/revoquer", response_model=FicheOut | None)
async def revoquer(
    compte: uuid.UUID, donnees: DecisionIn, session: Session, admin: Admin
) -> FicheOut | None:
    return await _decider(session, admin, compte, donnees, "revoquee")
