"""Tableau de bord : ce qu'il y a à faire, les chiffres, l'état (lot AD5)."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import func, select, text

from app.admin.auth import Admin, Session
from app.admin.oeuvres import A_COMPLETER, DELAI_CORBEILLE
from app.admin.organisation import ORDRE, aujourdhui
from app.core.schema import revision_attendue
from app.models import (
    AdminAccount,
    AdminActionLog,
    AppUser,
    EquipeTache,
    ErreurApp,
    ImportRun,
    Person,
    Review,
    ServiceEtat,
    Work,
    WorkType,
)

HORIZON = 7  # jours
MUET_APRES = timedelta(minutes=3)
SERVICES = ("personae-api", "personae-admin")

router = APIRouter()


class TacheBreveOut(BaseModel):
    id: uuid.UUID
    titre: str
    echeance: date
    en_retard: bool
    responsable: str | None


class AFaireOut(BaseModel):
    taches: list[TacheBreveOut]
    retards: int
    bloquants: int
    # Œuvres effacées pour de bon d'ici sept jours.
    corbeille: int
    a_completer: int


class ParTypeOut(BaseModel):
    code: str
    label: str
    nombre: int


class ChiffresOut(BaseModel):
    oeuvres: list[ParTypeOut]
    personnes: int
    comptes: int
    desactives: int
    avis: int


class ServiceOut(BaseModel):
    service: str
    # en_marche, muet (plus de signe de vie) ou jamais_vu.
    etat: str
    vu_le: datetime | None
    demarre_le: datetime | None
    # Faux : ce service tourne avec un code d'une autre version que la base.
    a_jour: bool


class ErreurOut(BaseModel):
    service: str
    methode: str
    route: str
    type: str
    nombre: int
    derniere: datetime


class ImportOut(BaseModel):
    debut: datetime
    fin: datetime | None
    statut: str
    importees: int
    a_verifier: int
    echecs: int


class EtatOut(BaseModel):
    services: list[ServiceOut]
    schema_base: str
    schema_a_jour: bool
    taille_base: int
    purge_le: datetime | None
    erreurs: list[ErreurOut]
    # Sur sept jours, toutes confondues.
    nb_erreurs: int
    import_: ImportOut | None


class ActionBreveOut(BaseModel):
    moment: datetime
    acteur: str
    action: str
    cible: str | None


class TableauOut(BaseModel):
    a_faire: AFaireOut
    chiffres: ChiffresOut
    etat: EtatOut
    actions: list[ActionBreveOut]


@router.get("/tableau", response_model=TableauOut)
async def tableau(session: Session, _: Admin) -> TableauOut:
    return TableauOut(
        a_faire=await _a_faire(session),
        chiffres=await _chiffres(session),
        etat=await _etat(session),
        actions=[
            ActionBreveOut(
                moment=a.created_at,
                acteur=nom or "Automatique",
                action=a.action_code,
                cible=a.target_label or a.motive,
            )
            for a, nom in await session.execute(
                select(AdminActionLog, AdminAccount.nom)
                .outerjoin(AdminAccount, AdminAccount.id == AdminActionLog.actor_id)
                # Les connexions restent au journal : ici, ce qui a changé.
                .where(AdminActionLog.target_type != "admin_account")
                .order_by(AdminActionLog.created_at.desc(), AdminActionLog.id)
                .limit(6)
            )
        ],
    )


async def _a_faire(session) -> AFaireOut:
    jour = aujourdhui()
    ouvertes = EquipeTache.statut != "fait"
    proches = await session.execute(
        select(EquipeTache, AdminAccount.nom)
        .outerjoin(AdminAccount, AdminAccount.id == EquipeTache.responsable_id)
        .where(ouvertes, EquipeTache.echeance <= jour + timedelta(days=HORIZON))
        .order_by(EquipeTache.echeance, *ORDRE)
        .limit(6)
    )
    retards, bloquants = (
        await session.execute(
            select(
                func.count().filter(EquipeTache.echeance < jour),
                func.count().filter(EquipeTache.bloquant),
            ).where(ouvertes)
        )
    ).one()
    corbeille, incompletes = (
        await session.execute(
            select(
                func.count().filter(
                    Work.deleted_at
                    < func.now() - DELAI_CORBEILLE + timedelta(days=HORIZON)
                ),
                func.count().filter(Work.deleted_at.is_(None), A_COMPLETER),
            ).select_from(Work)
        )
    ).one()
    return AFaireOut(
        taches=[
            TacheBreveOut(
                id=t.id,
                titre=t.titre,
                echeance=t.echeance,
                en_retard=t.echeance < jour,
                responsable=nom,
            )
            for t, nom in proches
        ],
        retards=retards,
        bloquants=bloquants,
        corbeille=corbeille,
        a_completer=incompletes,
    )


async def _chiffres(session) -> ChiffresOut:
    types = await session.execute(
        select(WorkType.code, WorkType.label, func.count(Work.id))
        .outerjoin(
            Work, (Work.work_type_code == WorkType.code) & Work.deleted_at.is_(None)
        )
        .group_by(WorkType.code, WorkType.label, WorkType.sort_order)
        .order_by(WorkType.sort_order)
    )
    comptes, fermes = (
        await session.execute(
            select(
                func.count(AppUser.id),
                func.count(AppUser.id).filter(AppUser.is_active.is_(False)),
            )
        )
    ).one()
    return ChiffresOut(
        oeuvres=[ParTypeOut(code=c, label=lab, nombre=n) for c, lab, n in types],
        personnes=await session.scalar(select(func.count(Person.id))),
        comptes=comptes,
        desactives=fermes,
        avis=await session.scalar(
            select(func.count(Review.id)).where(Review.status == "publie")
        ),
    )


async def _etat(session) -> EtatOut:
    # L'horloge de la base, la même que celle des signes de vie.
    maintenant, base, taille = (
        await session.execute(
            text(
                "SELECT now(), (SELECT version_num FROM alembic_version),"
                " pg_database_size(current_database())"
            )
        )
    ).one()
    vus = {x.service: x for x in await session.scalars(select(ServiceEtat))}
    services = []
    for nom in SERVICES:
        x = vus.get(nom)
        if x is None:
            etat = "jamais_vu"
        else:
            etat = "muet" if maintenant - x.vu_le > MUET_APRES else "en_marche"
        services.append(
            ServiceOut(
                service=nom,
                etat=etat,
                vu_le=x and x.vu_le,
                demarre_le=x and x.demarre_le,
                a_jour=x is None or x.revision == base,
            )
        )
    depuis = aujourdhui() - timedelta(days=HORIZON - 1)
    groupes = (
        select(
            ErreurApp.service,
            ErreurApp.methode,
            ErreurApp.route,
            ErreurApp.type,
            func.sum(ErreurApp.nombre).label("nombre"),
            func.max(ErreurApp.derniere).label("derniere"),
        )
        .where(ErreurApp.jour >= depuis)
        .group_by(ErreurApp.service, ErreurApp.methode, ErreurApp.route, ErreurApp.type)
        .order_by(text("derniere DESC"))
        .limit(8)
    )
    dernier = await session.scalar(
        select(ImportRun).order_by(ImportRun.started_at.desc()).limit(1)
    )
    admin = vus.get("personae-admin")
    return EtatOut(
        services=services,
        schema_base=base,
        schema_a_jour=base == revision_attendue(),
        taille_base=taille,
        purge_le=admin and admin.purge_le,
        erreurs=[
            ErreurOut(**x._mapping) for x in (await session.execute(groupes)).all()
        ],
        nb_erreurs=await session.scalar(
            select(func.coalesce(func.sum(ErreurApp.nombre), 0)).where(
                ErreurApp.jour >= depuis
            )
        ),
        import_=dernier
        and ImportOut(
            debut=dernier.started_at,
            fin=dernier.finished_at,
            statut=dernier.status,
            importees=dernier.items_ok,
            a_verifier=dernier.items_a_verifier,
            echecs=dernier.items_failed,
        ),
    )
