"""Import de la liste de la bêta depuis Wikidata et Wikipédia (lot F1).

    docker compose run --rm import                 # importe
    docker compose run --rm import --essai         # cherche, sans rien écrire
    docker compose run --rm import --limite 20     # les 20 premières seulement

Rejouable : une œuvre déjà rattachée, déjà au catalogue ou à la corbeille est
laissée telle quelle, et les réponses reçues sont relues sur le disque. N'efface et
ne remplace jamais rien. Wikidata : CC0. Wikipédia : CC BY-SA 4.0, article cité.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import os
import re
import signal
import uuid
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.admin.oeuvres import _slug_libre
from app.config import ReglagesBase
from app.db import creer_moteur
from app.imports import rapprochement as r
from app.imports import referentiel
from app.imports.wikimedia import (
    ApiIndisponible,
    QuotaAtteint,
    Wikimedia,
)
from app.models import (
    AdminActionLog,
    Credit,
    ExternalRef,
    Genre,
    ImportRun,
    Person,
    Work,
    WorkGenre,
    WorkRelation,
)
from app.services.recherche import normaliser
from app.services.sources import empreinte_resume

ACTEURS_MAX = 6
CREATEURS_MAX = 6
DOSSIER = Path("/import")
PARIS = ZoneInfo("Europe/Paris")

ROLES = {
    "film": {"P57": "realisateur"},
    "serie": {"P170": "createur", "P57": "realisateur"},
    "book": {"P50": "auteur"},
    "album": {"P175": "artiste"},
}

# « Suite de » seulement à l'écran : pour un disque ou un livre, Wikidata y met
# l'ordre de parution de l'artiste ou de l'auteur.
LIENS = {
    "film": {"P144": "adapte_de", "P155": "suite_de"},
    "serie": {"P144": "adapte_de", "P155": "suite_de"},
    "book": {"P144": "adapte_de"},
    "album": {},
}
VERROU = 20261228  # pg_advisory_lock : un seul import à la fois

# Ce que le rapport dit de chaque ligne.
IMPORTEE, PRESENTE, CORBEILLE = "importée", "déjà au catalogue", "à la corbeille"
A_VERIFIER, EXCLUE, ECHEC = "à vérifier", "exclue", "échec"


@dataclass
class Suivi:
    """Une ligne de la liste, de la recherche à l'écriture."""

    ligne: r.Ligne
    statut: str = ""
    detail: str = ""
    # Trouvées par le titre exact d'un article, et par la recherche.
    par_titre: set[str] = field(default_factory=set)
    autres: list[str] = field(default_factory=list)
    qid: str | None = None
    avis: list[r.Avis] = field(default_factory=list)
    titre: str = ""

    @property
    def candidats(self) -> list[str]:
        if self.ligne.wikidata:
            return [self.ligne.wikidata]
        return list(dict.fromkeys([*sorted(self.par_titre), *self.autres]))

    def finir(self, statut: str, detail: str = "") -> None:
        self.statut, self.detail = statut, detail


@dataclass
class Donnees:
    entites: dict[str, dict] = field(default_factory=dict)
    libelles: dict[str, dict] = field(default_factory=dict)
    personnes: dict[str, dict] = field(default_factory=dict)
    resumes: dict[str, dict] = field(default_factory=dict)


# --- Chercher -----------------------------------------------------------------------------


def _variantes(x: r.Ligne) -> dict[str, list[str]]:
    """Titres d'articles plausibles : Wikipédia distingue les homonymes par une
    parenthèse. Un titre inexact ne coûte rien : il ne mène nulle part."""
    t, an = x.titre, x.annee
    c = x.createurs[0] if x.createurs else ""
    en, fr = [t], [t]
    if x.type == "film":
        en += [f"{t} (film)", f"{t} ({an} film)"]
        fr += [f"{t} (film)", f"{t} (film, {an})", f"{t} (film, {(an or 0) + 1})"]
    elif x.type == "serie":
        en += [f"{t} (TV series)", f"{t} ({an} TV series)", f"{t} (American TV series)"]
        fr += [f"{t} (série télévisée)", f"{t} (série télévisée, {an})"]
    elif x.type == "album":
        en += [f"{t} (album)", f"{t} ({c} album)"]
        fr += [f"{t} (album)", f"{t} (album de {c})"]
    else:
        en += [f"{t} (novel)", f"{t} (book)", f"{t} (play)"]
        fr += [f"{t} (roman)", f"{t} (livre)", f"{t} ({c.split(' ')[-1]})"]
    interdits = re.compile(r"[#<>\[\]{}|]")
    return {
        k: [v for v in vs if not interdits.search(v)]
        for k, vs in (("en", en), ("fr", fr))
    }


async def _juger(api: Wikimedia, suivis: list[Suivi], d: Donnees) -> None:
    voulus = [q for s in suivis for q in s.candidats if q not in d.entites]
    d.entites |= await api.entites(voulus, "labels|aliases|claims|sitelinks")
    a_nommer = []
    for s in suivis:
        for q in s.candidats:
            e = d.entites.get(q, {})
            a_nommer += r.liens(e, "P31")
            for p in r.PROPRIETES[s.ligne.type]:
                a_nommer += r.liens(e, p)[:20]
    await _nommer(api, a_nommer, d)
    for s in suivis:
        s.avis = [
            r.juger(s.ligne, q, d.entites[q], d.libelles, q in s.par_titre)
            for q in s.candidats
            if q in d.entites
        ]
        if s.ligne.wikidata:  # choisi à la main : la nature doit quand même convenir
            for a in s.avis:
                a.sur = not any(m.startswith("nature") for m in a.motifs)
        surs = [a.qid for a in s.avis if a.sur]
        s.qid = surs[0] if len(surs) == 1 else None


async def _nommer(api: Wikimedia, ids: Iterable[str], d: Donnees) -> None:
    d.libelles |= await api.entites(
        [i for i in ids if i not in d.libelles], "labels|aliases"
    )


async def rapprocher(api: Wikimedia, suivis: list[Suivi], d: Donnees) -> None:
    libres = [s for s in suivis if not s.ligne.wikidata]
    for langue in ("en", "fr"):
        # Toutes les lignes, même déjà tranchées : les lots restent les mêmes d'une
        # relance à l'autre, et se relisent sur le disque.
        titres = [t for s in suivis for t in _variantes(s.ligne)[langue]]
        trouves = await api.par_titres(langue, titres)
        for s in libres:
            s.par_titre |= {
                trouves[t] for t in _variantes(s.ligne)[langue] if t in trouves
            }
    print(f"  articles trouvés, {api.requetes} requêtes", flush=True)
    await _juger(api, suivis, d)
    restants = [s for s in libres if not s.qid and not any(a.sur for a in s.avis)]
    print(f"  {len(restants)} à chercher autrement", flush=True)
    non_cherches = await _chercher(api, restants)
    if restants:
        await _juger(api, restants, d)
    for s in suivis:
        if s.qid:
            continue
        surs = [a.qid for a in s.avis if a.sur]
        proches = sorted(s.avis, key=lambda a: -a.points)[:3]
        if surs:
            detail = "plusieurs possibles : " + ", ".join(surs)
        elif proches:
            detail = " / ".join(
                f"{a.qid} « {r.libelle(d.entites[a.qid]) or '?'} » ({'; '.join(a.motifs)})"
                for a in proches
            )
        else:
            detail = "rien trouvé"
        if s.ligne.titre in non_cherches:
            detail = f"recherche refusée par l'API, à relancer ; {detail}"
        s.finir(A_VERIFIER, detail)


async def _chercher(api: Wikimedia, restants: list[Suivi]) -> set[str]:
    """Rend les titres non cherchés. La recherche a ses propres limites : un refus ne
    doit pas retenir les centaines d'œuvres déjà reconnues."""
    refus = 0
    faits = set()
    for n, s in enumerate(restants, 1):
        print(f"  recherche {n}/{len(restants)} : {s.ligne.titre}", flush=True)
        try:
            s.autres = await api.chercher(
                s.ligne.titre, " ".join(s.ligne.createurs[:1])
            )
            faits.add(s.ligne.titre)
        except (QuotaAtteint, ApiIndisponible) as e:
            print(f"  recherche refusée : {e}", flush=True)
            refus += 1
            # Un titre peut déplaire à lui seul ; deux refus, c'est la recherche.
            if isinstance(e, QuotaAtteint) or refus == 2:
                break
    return {s.ligne.titre for s in restants} - faits


async def completer(
    api: Wikimedia, retenus: list[Suivi], d: Donnees, noms_connus: set[str]
) -> None:
    """Équipe, genres et résumés des œuvres retenues."""
    a_nommer: list[str] = []
    a_dater: set[str] = set()
    for s in retenus:
        e = d.entites[s.qid]
        a_nommer += r.liens(e, "P136")
        for i, role in _equipe(s.ligne.type, e):
            a_nommer.append(i)
            if role != "acteur":
                a_dater.add(i)
    await _nommer(api, a_nommer, d)
    # Un acteur n'est daté que si un homonyme existe chez nous : c'est ce qui permet
    # de savoir si c'est la même personne.
    for i in set(a_nommer) - a_dater:
        nom = r.libelle(d.libelles.get(i, {}))
        if nom and normaliser(nom) in noms_connus:
            a_dater.add(i)
    d.personnes |= await api.entites(sorted(a_dater), "claims", garder=False)
    for langue in ("fr", "en"):
        titres = {}
        for s in retenus:
            pages = d.entites[s.qid].get("sitelinks", {})
            if f"{langue}wiki" in pages and s.qid not in d.resumes:
                titres[pages[f"{langue}wiki"]["title"]] = s.qid
        for titre, x in (await api.resumes(langue, list(titres))).items():
            texte, coupe = r.resume_net(x.get("texte"))
            if texte and titre in titres:
                d.resumes[titres[titre]] = {
                    **{"langue": langue, "titre": titre, "texte": texte},
                    **{"coupe": coupe, "page": x["page"], "revision": x["revision"]},
                }


def _equipe(type_: str, e: dict) -> list[tuple[str, str]]:
    equipe = [
        (i, role)
        for p, role in ROLES[type_].items()
        for i in r.liens(e, p)[:CREATEURS_MAX]
    ]
    if type_ == "serie" and any(x == "createur" for _, x in equipe):
        # Une série a des dizaines de réalisateurs ; ses créateurs suffisent.
        equipe = [x for x in equipe if x[1] == "createur"]
    if type_ in ("film", "serie"):
        equipe += [(i, "acteur") for i in r.liens(e, "P161")[:ACTEURS_MAX]]
    return equipe


# --- Écrire ---------------------------------------------------------------------------------


async def _deja_la(session: AsyncSession, s: Suivi, d: Donnees) -> bool:
    """Déjà rattachée, ou même œuvre saisie autrement (titre, année et créateur)."""
    e = d.entites[s.qid]
    connue = (
        await session.execute(
            select(Work.deleted_at)
            .join(ExternalRef, ExternalRef.work_id == Work.id)
            .where(
                ExternalRef.source_code == "wikidata", ExternalRef.external_id == s.qid
            )
        )
    ).one_or_none()
    if connue:
        s.finir(CORBEILLE if connue[0] else PRESENTE)
        return True
    lue = r.date_retenue(s.ligne, e)
    annees = {x for x in (s.ligne.annee, lue and lue.annee) if x}
    noms_oeuvre = r.noms(e) | {r.cle(s.ligne.titre)}
    lignes = await session.execute(
        select(Work, func.array_agg(Person.full_name))
        .outerjoin(Credit, Credit.work_id == Work.id)
        .outerjoin(Person, Person.id == Credit.person_id)
        .where(Work.work_type_code == s.ligne.type)
        .where(~Work.id.in_(_rattachees()))
        .group_by(Work.id)
    )
    for w, equipe in lignes:
        titres = {r.cle(t) for t in (w.title, w.original_title) if t}
        if not titres & noms_oeuvre:
            continue
        an = w.release_date.year if w.release_date else None
        if an and annees and all(abs(an - x) > 1 for x in annees):
            continue
        connus = {r.cle(n) for n in equipe if n}
        if (
            not connus
            or not s.ligne.createurs
            or any(r.meme_personne(c, connus) for c in s.ligne.createurs)
        ):
            s.finir(CORBEILLE if w.deleted_at else PRESENTE, f"« {w.title} »")
            return True
    return False


def _rattachees():
    return select(ExternalRef.work_id).where(
        ExternalRef.source_code == "wikidata", ExternalRef.work_id.is_not(None)
    )


async def _personne(session: AsyncSession, qid: str, d: Donnees) -> uuid.UUID | None:
    """Par l'identifiant ; par le nom seulement si la date de naissance concorde.
    Deux homonymes restent deux fiches : la console sait réunir, pas séparer."""
    deja = await session.scalar(
        select(ExternalRef.person_id).where(
            ExternalRef.source_code == "wikidata", ExternalRef.external_id == qid
        )
    )
    if deja:
        return deja
    nom = r.libelle(d.libelles.get(qid, {}))
    if not nom:
        return None
    nom = nom[:300]
    e = d.personnes.get(qid, {})
    naissance = r.premiere(r.dates(e, ("P569",)))
    deces = r.premiere(r.dates(e, ("P570",)))
    trouvee = None
    if naissance:
        for p in await session.scalars(
            select(Person).where(
                Person.full_name_norm == normaliser(nom),
                Person.birth_date.is_not(None),
                ~Person.id.in_(
                    select(ExternalRef.person_id).where(
                        ExternalRef.source_code == "wikidata",
                        ExternalRef.person_id.is_not(None),
                    )
                ),
            )
        ):
            if p.birth_date.year == naissance.annee:
                trouvee = p.id
                break
    if trouvee is None:
        trouvee = uuid.uuid4()
        # Seulement des dates connues au jour près, et cohérentes entre elles : le
        # champ ne sait pas dire « vers », la base refuse un décès avant la naissance.
        ne = naissance.jour if naissance else None
        mort = deces.jour if deces else None
        if ne and mort and mort < ne:
            ne = mort = None
        session.add(
            Person(
                id=trouvee,
                full_name=nom,
                full_name_norm=normaliser(nom)[:300],
                birth_date=ne,
                death_date=mort,
            )
        )
        await session.flush()
    session.add(ExternalRef(source_code="wikidata", person_id=trouvee, external_id=qid))
    await session.flush()
    return trouvee


def _date_de(ligne: r.Ligne, e: dict) -> tuple[date | None, str, str | None]:
    """(date, précision, texte). L'année de la liste, vérifiée à la main, complète
    Wikidata quand il n'en a pas."""
    lue = r.date_retenue(ligne, e)
    if lue and ligne.annee and ligne.annee < 1800:
        lue = None  # estimations : celle de la liste
    an = lue.annee if lue else ligne.annee
    if an is None:
        return None, "year", None
    if an < 0:
        return None, "year", f"{-an} av. J.-C."
    if lue and lue.jour:
        return lue.jour, "day", None
    return date(an, 1, 1), "year", None


async def ecrire(
    session: AsyncSession, s: Suivi, d: Donnees, genres: dict[str, uuid.UUID]
) -> str:
    """Rend ce qui manque à la fiche, en clair."""
    e, x = d.entites[s.qid], s.ligne
    titre = r.libelle(e) or x.titre
    s.titre = titre
    originaux = r.valeurs(e, "P1476")
    original = r.texte_net(originaux[0]["text"], 500) if len(originaux) == 1 else None
    langue = originaux[0].get("language", "") if len(originaux) == 1 else ""
    quand, precision, date_libelle = _date_de(x, e)
    attributs: dict = {"date_precision": precision}
    if x.type == "serie":
        for cle, p in (("seasons", "P2437"), ("episodes", "P1113")):
            if n := r.nombre(e, p):
                attributs[cle] = n
    resume = d.resumes.get(s.qid)
    w = Work(
        id=uuid.uuid4(),
        slug=await _slug_libre(session, titre, quand.year if quand else None),
        work_type_code=x.type,
        title=titre,
        title_norm=normaliser(titre)[:500],
        original_title=original
        if original and r.cle(original) != r.cle(titre)
        else None,
        release_date=quand,
        date_libelle=date_libelle,
        original_language=langue if re.fullmatch(r"[a-z]{2,3}", langue) else None,
        synopsis=resume["texte"] if resume else None,
        # Q7727 : la minute. Une durée dans une autre unité est ignorée.
        runtime_minutes=r.nombre(e, "P2047", "Q7727")
        if x.type in ("film", "serie")
        else None,
        attributes=attributs,
    )
    session.add(w)
    await session.flush()
    session.add(ExternalRef(source_code="wikidata", work_id=w.id, external_id=s.qid))
    if resume:
        session.add(
            ExternalRef(
                source_code="wikipedia",
                work_id=w.id,
                external_id=f"{resume['langue']}:{resume['page']}",
                # Sert à savoir, plus tard, si le résumé a été modifié chez nous.
                payload_hash=empreinte_resume(resume["texte"]),
                raw_payload={
                    k: resume[k] for k in ("langue", "titre", "revision", "coupe")
                },
            )
        )
    bruts = [
        r.libelle(d.libelles.get(i, {}), ("en", "mul")) or ""
        for p in ("P136", "P31")
        for i in r.liens(e, p)
    ]
    nos = [g for g in r.genres(x, bruts) if g in genres]
    session.add_all(WorkGenre(work_id=w.id, genre_id=genres[g]) for g in nos)
    vus = set()
    for i, role in _equipe(x.type, e):
        p = await _personne(session, i, d)
        if p and (p, role) not in vus:
            session.add(
                Credit(
                    work_id=w.id,
                    person_id=p,
                    credit_role_code=role,
                    display_order=len(vus),
                )
            )
            vus.add((p, role))
    manque = [
        *([] if nos else ["genre"]),
        *([] if resume else ["résumé"]),
        *([] if vus else ["équipe"]),
        *([] if quand or date_libelle else ["date"]),
    ]
    return "sans " + ", ".join(manque) if manque else ""


async def relier(
    session: AsyncSession, s: Suivi, suivis: list[Suivi], d: Donnees
) -> None:
    """« Adapté de » et « suite de » entre cette nouvelle œuvre et celles déjà là, dans
    les deux sens. Un lien se crée donc quand son second bout arrive, une seule fois :
    retiré dans la console, il ne revient pas."""
    ici = dict(
        (
            await session.execute(
                select(ExternalRef.external_id, ExternalRef.work_id).where(
                    ExternalRef.source_code == "wikidata",
                    ExternalRef.work_id.is_not(None),
                )
            )
        ).all()
    )
    for autre in suivis:
        if autre.qid not in ici:
            continue
        for p, type_ in LIENS[autre.ligne.type].items():
            for q in r.liens(d.entites[autre.qid], p):
                if q in ici and q != autre.qid and s.qid in (q, autre.qid):
                    session.add(
                        WorkRelation(
                            from_work_id=ici[autre.qid],
                            to_work_id=ici[q],
                            relation_type_code=type_,
                        )
                    )


# --- Dérouler ---------------------------------------------------------------------------------


async def importer(
    fabrique: async_sessionmaker[AsyncSession],
    api: Wikimedia,
    suivis: list[Suivi],
    essai: bool = False,
) -> None:
    """Remplit ``suivis`` au fil de l'eau : même interrompu, il dit où on en est."""
    async with fabrique() as garde:
        # Tenu par cette session jusqu'à la fin, et rendu par la base si tout s'arrête.
        if not await garde.scalar(select(func.pg_try_advisory_lock(VERROU))):
            raise SystemExit("Un import est déjà en cours.")
        try:
            await _derouler(fabrique, api, suivis, essai)
        finally:
            await garde.execute(select(func.pg_advisory_unlock(VERROU)))


async def _derouler(fabrique, api: Wikimedia, suivis: list[Suivi], essai: bool) -> None:
    for s in suivis:
        if s.ligne.wikidata == r.EXCLUE:
            s.finir(EXCLUE)
    cycle = uuid.uuid4()
    async with fabrique() as session:
        if not essai:
            await referentiel.completer(session)
            # Nous tenons le verrou : un import « en cours » est un import mort.
            await session.execute(
                update(ImportRun)
                .where(ImportRun.status == "running")
                .values(
                    status="failed", error_code="interrompu", finished_at=func.now()
                )
            )
            session.add(
                ImportRun(
                    id=cycle,
                    source_code="wikidata",
                    kind="bootstrap",
                    status="running",
                )
            )
            await session.commit()
        noms_connus = set(await session.scalars(select(Person.full_name_norm)))
    code = "interrompu"
    try:
        await _etapes(fabrique, api, suivis, essai, noms_connus)
        code = None
    except (QuotaAtteint, ApiIndisponible) as e:
        code = "quota" if isinstance(e, QuotaAtteint) else "api"
        print(f"\nArrêt : {e}. Relancez plus tard, l'import reprendra où il en est.")
    finally:
        if not essai:
            await _cloturer(fabrique, cycle, suivis, code)


async def _etapes(
    fabrique, api: Wikimedia, suivis: list[Suivi], essai: bool, noms_connus: set[str]
) -> None:
    d = Donnees()
    print("1. Rapprochement avec Wikidata", flush=True)
    await rapprocher(api, [s for s in suivis if not s.statut], d)
    async with fabrique() as session:
        for s in suivis:
            if not s.statut:
                await _deja_la(session, s, d)
    retenus = [s for s in suivis if not s.statut]
    doubles = Counter(s.qid for s in retenus)
    for s in retenus:
        if doubles[s.qid] > 1:
            s.finir(A_VERIFIER, f"{s.qid} correspond à deux lignes de la liste")
    retenus = [s for s in retenus if not s.statut]
    print(f"2. Équipes, genres et résumés de {len(retenus)} œuvres", flush=True)
    await completer(api, retenus, d, noms_connus)
    print("3. Écriture" + (" (essai : annulée)" if essai else ""), flush=True)
    async with fabrique() as session:
        await referentiel.completer(session)
        genres = dict((await session.execute(select(Genre.slug, Genre.id))).all())
    # Une entrée par œuvre : deux lignes de la liste peuvent mener à la même.
    connus = list({s.qid: s for s in suivis if s.qid in d.entites}.values())
    for s in retenus:
        # Une transaction par œuvre : un refus n'emporte que la sienne.
        async with fabrique() as session:
            try:
                if essai:  # annulé avec le reste : à refaire à chaque fois
                    await referentiel.completer(session)
                detail = await ecrire(session, s, d, genres)
                await relier(session, s, connus, d)
                await session.flush()
                await (session.rollback() if essai else session.commit())
                # Seulement une fois en base : interrompu avant, rien n'est annoncé.
                s.finir(IMPORTEE, detail)
            except Exception as e:  # noqa: BLE001 — une fiche bancale n'arrête pas les autres
                await session.rollback()
                s.finir(ECHEC, type(e).__name__)


async def _cloturer(fabrique, cycle: uuid.UUID, suivis: list[Suivi], code) -> None:
    c = Counter(s.statut for s in suivis)
    ecarts = c[A_VERIFIER] + c[ECHEC]
    async with fabrique() as session:
        x = await session.get(ImportRun, cycle)
        x.items_ok, x.items_failed = c[IMPORTEE], c[ECHEC]
        x.items_a_verifier = c[A_VERIFIER]
        x.status = "failed" if code else "partial" if ecarts else "ok"
        x.error_code = code
        x.finished_at = datetime.now(UTC)
        if c[IMPORTEE]:
            session.add(
                AdminActionLog(
                    action_code="catalogue_importe",
                    target_type="import_run",
                    target_id=cycle,
                    motive=f"{c[IMPORTEE]} œuvre{'s' if c[IMPORTEE] > 1 else ''} de plus,"
                    f" {c[A_VERIFIER]} à vérifier",
                )
            )
        await session.commit()


def rapport(suivis: list[Suivi], chemin: Path) -> None:
    """Un tableur ne doit pas prendre un titre pour une formule."""

    def cellule(v) -> str:
        v = str(v if v is not None else "")
        return f"'{v}" if v[:1] in ("=", "+", "-", "@", "\t") else v

    with chemin.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(
            ["état", "type", "année", "titre de la liste", "titre importé", "wikidata"]
            + ["détail"]
        )
        for s in suivis:
            x = s.ligne
            w.writerow(
                cellule(v)
                for v in (s.statut or "non traitée", x.type, x.annee, x.titre)
                + (s.titre, s.qid, s.detail)
            )


async def _principal(options: argparse.Namespace) -> None:
    lignes = r.lire_liste()[: options.limite]
    contact = os.environ.get("IMPORT_CONTACT", "").strip()
    if "@" not in contact and "://" not in contact:
        raise SystemExit(
            "IMPORT_CONTACT : une adresse e-mail ou un site, exigé par Wikimedia."
        )
    cache = DOSSIER / "cache"
    try:
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "essai.tmp").touch()
    except PermissionError:
        raise SystemExit(
            "Dossier import/ non inscriptible. Sous Linux : sudo chown 1000 import"
        ) from None
    # `docker stop` : s'arrêter comme sur Ctrl+C, en laissant tout en ordre.
    tache = asyncio.current_task()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, tache.cancel)
    moteur = creer_moteur(ReglagesBase())
    # Session SANS le filtre de la corbeille : sinon une œuvre jetée reviendrait.
    fabrique = async_sessionmaker(moteur, expire_on_commit=False)
    suivis = [Suivi(x) for x in lignes]
    try:
        async with Wikimedia(contact, cache) as api:
            await importer(fabrique, api, suivis, options.essai)
            print(f"\n{api.requetes} requêtes.")
    finally:
        await moteur.dispose()
        if any(s.statut for s in suivis):
            # Daté : un essai n'efface pas le rapport du vrai import.
            nom = "essai" if options.essai else "rapport"
            nom = f"{nom}-{datetime.now(PARIS):%Y-%m-%d-%Hh%M}.csv"
            rapport(suivis, DOSSIER / nom)
            print(f"Rapport : import/{nom}")
            for statut, n in Counter(
                s.statut or "non traitée" for s in suivis
            ).most_common():
                print(f"  {n:4} {statut}")


def main() -> None:
    a = argparse.ArgumentParser(description="Import de la liste de la bêta")
    a.add_argument("--essai", action="store_true", help="cherche sans rien écrire")
    a.add_argument("--limite", type=int, help="seulement les N premières")
    try:
        asyncio.run(_principal(a.parse_args()))
    except (asyncio.CancelledError, KeyboardInterrupt):
        raise SystemExit(
            "Import interrompu. Ce qui est écrit est gardé ; relancez pour la suite."
        ) from None


if __name__ == "__main__":
    main()
