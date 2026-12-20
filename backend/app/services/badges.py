"""Badges et classement entre amis (lot K, 17/12/2026).

Règles décidées avec Kévin :

- Une œuvre compte si elle est **terminée ET notée** : entrée de collection
  ``consumed`` + avis publié. Ajouter des œuvres en masse ne fait rien gagner,
  ce qui protège la qualité des notes.
- Paliers par domaine : 1, 10, 25, 50, 100, 250, puis 500 et 1000 (lot W).
- Lot W (20/12/2026) : 56 badges en 4 groupes (par domaine, diversité,
  créateurs et sagas, social et ponctuels), décrits dans ``CATALOGUE``. Le
  Cercle et la Vitrine complète sont des badges d'ÉTAT : ils suivent la
  situation présente et se perdent si elle change. Quota : 10 œuvres comptées
  par jour au plus, surplus reporté ; créations d'avis bornées par heure.
- Un badge se **déduit** de l'historique : obtenu si l'œuvre qualifie ENCORE
  (supprimer un avis peut faire perdre un badge, c'est voulu). Sa date, elle,
  vient de la table `qualification`, en AJOUT SEUL : la première fois que
  l'œuvre a qualifié. Re-dater (repasser à « à voir » puis « terminée »,
  supprimer puis recréer un avis) ne change donc ni les dates des badges ni
  le classement du mois (audit du lot K).
- Classement : soi + les amis **mutuels** (abonnement dans les deux sens).
  Un compte n'y figure que s'il l'accepte. Le réglage ``classement_amis`` est
  « auto » par défaut, ce qui vaut « oui » pour un profil public et « non »
  pour un profil privé.
"""

from __future__ import annotations

import uuid
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from time import monotonic as _horloge
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models import (
    AppUser,
    BadgeEpingle,
    CollectionEntry,
    Credit,
    Follow,
    Qualification,
    Review,
    Vitrine,
    Work,
    WorkGenre,
    WorkRelation,
)
from app.services import notation

PALIERS = (1, 10, 25, 50, 100, 250, 500, 1000)
EPINGLES_MAX = 5
FUSEAU = ZoneInfo("Europe/Paris")

# Lot W (20/12/2026) : garde-fou contre les avis bâclés. Au plus 10 œuvres
# comptées par jour (heure de Paris) ; le surplus passe au lendemain, rien
# n'est perdu. S'applique aux badges ET au classement.
QUOTA_JOUR = 10

# Second garde-fou : créations d'avis par heure et par compte (une
# modification d'avis n'en consomme pas). Compteur en mémoire du processus,
# même condition que les tentatives de connexion : un seul worker (ADR §0.4).
AVIS_PAR_HEURE = 30
_FENETRE_AVIS = 3600.0
_avis: dict[uuid.UUID, deque[float]] = defaultdict(deque)


def avis_permis(user_id: uuid.UUID, maintenant: float | None = None) -> bool:
    maintenant = _horloge() if maintenant is None else maintenant
    file = _avis[user_id]
    while file and maintenant - file[0] > _FENETRE_AVIS:
        file.popleft()
    if len(file) >= AVIS_PAR_HEURE:
        return False
    file.append(maintenant)
    return True


# Fin de la bêta : None tant qu'elle dure (tout compte créé y gagne
# « Avant-première »). À fixer par Kévin quand la bêta se termine.
FIN_BETA: datetime | None = None

# Ordre d'affichage des familles. Les noms désignent des objets ou des lieux
# plutôt que des personnes : pas d'accord à faire, chacun peut les porter.
DOMAINES: dict[str, tuple[str, tuple[str, ...]]] = {
    "film": (
        "Cinéma",
        (
            "Première séance",
            "Carte d'abonnement",
            "Cinéphilie",
            "Ciné-club",
            "Cinémathèque",
            "Panthéon du grand écran",
            "Festival",
            "Légende du septième art",
        ),
    ),
    "serie": (
        "Séries",
        (
            "Épisode pilote",
            "Saison complète",
            "Nuit blanche",
            "Feuilleton",
            "Intégrale",
            "Coffret collector",
            "Marathon",
            "Mémoire du petit écran",
        ),
    ),
    "book": (
        "Lecture",
        (
            "Premier chapitre",
            "Marque-page",
            "Rayonnage",
            "Bibliophilie",
            "Bibliothèque",
            "Grande bibliothèque",
            "Salle des trésors",
            "Bibliothèque infinie",
        ),
    ),
    "album": (
        "Musique",
        (
            "Première écoute",
            "Face B",
            "Discophilie",
            "Bac à vinyles",
            "Discothèque",
            "Archives sonores",
            "Phonothèque",
            "Mémoire du son",
        ),
    ),
}

_UNITE = {
    "film": ("film", "films"),
    "serie": ("série", "séries"),
    "book": ("livre", "livres"),
    "album": ("album", "albums"),
}


def _critere_domaine(domaine: str, n: int) -> str:
    accord = ("e" if domaine == "serie" else "") + ("s" if n > 1 else "")
    return f"{n} {_UNITE[domaine][n > 1]} terminé{accord} et noté{accord}"


@dataclass(frozen=True)
class Palier:
    seuil: int
    nom: str
    critere: str
    rang: int  # 0 à 7 : décide du métal et du dessin
    chiffre: bool = True  # False : badge ponctuel, sans chiffre


@dataclass(frozen=True)
class Famille:
    cle: str
    groupe: str
    nom: str
    forme: str
    paliers: tuple[Palier, ...]
    # Badge d'état : suit la situation présente et peut se perdre (amis, vitrine).
    etat: bool = False


def _paliers(rangs, items) -> tuple[Palier, ...]:
    return tuple(Palier(s, n, c, r) for (s, n, c), r in zip(items, rangs, strict=True))


# Catalogue déclaratif (lot W) : ajouter une famille, c'est une entrée ici, un
# calcul dans `_progressions` et un dessin dans Badge.tsx. Aucune migration :
# un badge n'est jamais stocké, il se déduit (seules les épingles le sont).
CATALOGUE: tuple[Famille, ...] = (
    *(
        Famille(
            d,
            "Par domaine",
            fam,
            d,
            tuple(
                Palier(p, n, _critere_domaine(d, p), i)
                for i, (p, n) in enumerate(zip(PALIERS, noms, strict=True))
            ),
        )
        for d, (fam, noms) in DOMAINES.items()
    ),
    Famille(
        "explorateur",
        "Diversité",
        "Explorateur",
        "boussole",
        _paliers(
            (0, 1, 2, 4, 5),
            (
                (3, "Carrefour", "3 genres différents"),
                (5, "Rose des vents", "5 genres différents"),
                (10, "Carte du monde", "10 genres différents"),
                (15, "Atlas", "15 genres différents"),
                (20, "Tour du monde", "20 genres différents"),
            ),
        ),
    ),
    Famille(
        "temps",
        "Diversité",
        "Voyage dans le temps",
        "sablier",
        _paliers(
            (0, 2, 4, 5),
            (
                (3, "Rétroviseur", "Œuvres de 3 décennies"),
                (5, "Malle aux souvenirs", "Œuvres de 5 décennies"),
                (7, "Frise chronologique", "Œuvres de 7 décennies"),
                (10, "Machine à remonter le temps", "Œuvres de 10 décennies"),
            ),
        ),
    ),
    Famille(
        "fidelite",
        "Créateurs et sagas",
        "Fidélité",
        "signature",
        _paliers(
            (1, 3, 5),
            (
                (3, "Autographe", "3 œuvres d'un même créateur"),
                (5, "Carnet d'autographes", "5 œuvres d'un même créateur"),
                (10, "Intégrale d'auteur", "10 œuvres d'un même créateur"),
            ),
        ),
    ),
    Famille(
        "saga",
        "Créateurs et sagas",
        "Sagas",
        "saga",
        _paliers(
            (1, 3, 5),
            (
                (1, "Fin de saga", "1 saga terminée en entier"),
                (3, "Chroniques", "3 sagas terminées en entier"),
                (5, "Grand cycle", "5 sagas terminées en entier"),
            ),
        ),
    ),
    Famille(
        "adaptation",
        "Créateurs et sagas",
        "Adaptations",
        "adaptation",
        _paliers(
            (1, 3, 5),
            (
                (1, "Du livre à l'écran", "1 œuvre et son adaptation"),
                (5, "Passerelle", "5 œuvres et leur adaptation"),
                (10, "Double regard", "10 œuvres et leur adaptation"),
            ),
        ),
    ),
    Famille(
        "cercle",
        "Social et ponctuels",
        "Cercle",
        "cercle",
        _paliers(
            (0, 2, 4, 5),
            (
                (1, "Premier lien", "1 ami mutuel"),
                (5, "Petit cercle", "5 amis mutuels"),
                (10, "Ciné-club entre amis", "10 amis mutuels"),
                (25, "Grande tablée", "25 amis mutuels"),
            ),
        ),
        etat=True,
    ),
    Famille(
        "vitrine",
        "Social et ponctuels",
        "Vitrine complète",
        "vitrine",
        (
            Palier(
                4, "Vitrine complète", "4 œuvres épinglées dans la vitrine", 4, False
            ),
        ),
        etat=True,
    ),
    Famille(
        "avant-premiere",
        "Social et ponctuels",
        "Avant-première",
        "cle",
        (Palier(1, "Avant-première", "Compte créé pendant la bêta", 5, False),),
    ),
)
_FAMILLES = {f.cle: f for f in CATALOGUE}
NB_BADGES = sum(len(f.paliers) for f in CATALOGUE)

# Rôles qui font un « créateur » pour la Fidélité (pas l'interprétation au
# cinéma : un acteur prolifique ferait gagner le badge sans choix d'auteur).
ROLES_CREATEUR = ("realisateur", "auteur", "createur", "artiste")
RELATIONS_SAGA = ("suite_de", "suivi_par", "prequel_de", "precede_par")
RELATIONS_ADAPTATION = ("adapte_de", "adapte_en")


def code_badge(cle: str, seuil: int) -> str:
    return f"{cle}-{seuil}"


def badge_existe(code: str) -> bool:
    cle, _, seuil = code.rpartition("-")
    f = _FAMILLES.get(cle)
    return (
        f is not None
        # isascii : « ² » passe isdigit() mais fait échouer int() (audit du lot W).
        and seuil.isascii()
        and seuil.isdigit()
        and any(str(p.seuil) == seuil for p in f.paliers)
    )


@dataclass(frozen=True)
class Badge:
    code: str
    domaine: str  # clé de la famille (« film », « explorateur »…)
    famille: str
    palier: int
    nom: str
    obtenu_le: date | None  # jour, en heure de Paris : rien de plus précis n'est exposé
    forme: str = "film"
    rang: int = 0
    critere: str = ""
    chiffre: bool = True


def _qualifiants(user_ids):
    """Une ligne par (compte, œuvre) terminée ET notée aujourd'hui, datée de sa
    PREMIÈRE qualification. Le repli sur le dernier des deux gestes ne sert que
    si une ligne de `qualification` manquait (écriture hors des routes)."""
    quand = func.coalesce(
        Qualification.premiere_fois,
        func.greatest(Review.created_at, CollectionEntry.consumed_at),
    ).label("quand")
    return (
        select(
            Review.user_id.label("uid"),
            Work.work_type_code.label("domaine"),
            quand,
            Work.id.label("work_id"),
        )
        .join(Work, Work.id == Review.work_id)
        .join(
            CollectionEntry,
            and_(
                CollectionEntry.user_id == Review.user_id,
                CollectionEntry.work_id == Review.work_id,
                CollectionEntry.status == "consumed",
            ),
        )
        .outerjoin(
            Qualification,
            and_(
                Qualification.user_id == Review.user_id,
                Qualification.work_id == Review.work_id,
            ),
        )
        .where(
            Review.user_id.in_(user_ids),
            Review.status == notation.STATUT_COMPTABILISE,
            # Score = somme des domaines affichés, même si un domaine s'ajoute.
            Work.work_type_code.in_(list(DOMAINES)),
        )
    )


@dataclass(frozen=True)
class Compte:
    """Une œuvre qualifiante, à la date où elle COMPTE (quota du jour appliqué)."""

    work_id: uuid.UUID
    domaine: str
    quand: datetime


def etaler(lignes, maintenant: datetime | None = None) -> list[Compte]:
    """Applique le quota : au plus QUOTA_JOUR œuvres par jour de Paris, le
    surplus reporté aux jours suivants (à minuit, heure de Paris). Une œuvre
    reportée au-delà de `maintenant` ne compte pas encore. `lignes` : (work_id,
    domaine, quand) d'UN compte, dans n'importe quel ordre."""
    maintenant = maintenant or datetime.now(FUSEAU)
    jour, n, sortie = None, 0, []
    for work_id, domaine, quand in sorted(lignes, key=lambda x: (x[2], str(x[0]))):
        propre = quand.astimezone(FUSEAU).date()
        if jour is None or propre > jour:
            jour, n = propre, 0
        if n >= QUOTA_JOUR:
            jour, n = jour + timedelta(days=1), 0
        n += 1
        effectif = quand if jour == propre else datetime.combine(jour, time(0), FUSEAU)
        if effectif > maintenant:
            break  # la suite est reportée plus loin encore
        sortie.append(Compte(work_id, domaine, effectif))
    return sortie


def _kieme(listes: list[list[datetime]]) -> list[datetime]:
    """Pour « k œuvres d'une même personne » : la date où le maximum atteint k
    est la plus tôt des k-ièmes dates de chaque personne."""
    listes = [sorted(x) for x in listes if x]
    plus_long = max((len(x) for x in listes), default=0)
    return [min(x[k] for x in listes if len(x) > k) for k in range(plus_long)]


async def _progressions(
    session: AsyncSession, utilisateur: AppUser, comptes: list[Compte]
) -> dict[str, list[datetime]]:
    """Pour chaque famille : les dates (croissantes) où le compteur a atteint
    1, 2, 3… Le compteur actuel est la longueur de la liste."""
    quand = {c.work_id: c.quand for c in comptes}
    ids = list(quand)
    prog: dict[str, list[datetime]] = {d: [] for d in DOMAINES}
    for c in comptes:
        prog[c.domaine].append(c.quand)

    # Explorateur : la k-ième date est celle où un k-ième genre apparaît.
    premier: dict[uuid.UUID, datetime] = {}
    decennie: dict[int, datetime] = {}
    if ids:
        for work_id, genre in (
            await session.execute(
                select(WorkGenre.work_id, WorkGenre.genre_id).where(
                    WorkGenre.work_id.in_(ids)
                )
            )
        ).all():
            d = quand[work_id]
            if genre not in premier or d < premier[genre]:
                premier[genre] = d
        for work_id, sortie in (
            await session.execute(
                select(Work.id, Work.release_date).where(
                    Work.id.in_(ids), Work.release_date.is_not(None)
                )
            )
        ).all():
            dec, d = sortie.year // 10, quand[work_id]
            if dec not in decennie or d < decennie[dec]:
                decennie[dec] = d
    prog["explorateur"] = sorted(premier.values())
    prog["temps"] = sorted(decennie.values())

    # Fidélité : œuvres distinctes d'une même personne, dans un rôle de création.
    par_personne: dict[uuid.UUID, set[uuid.UUID]] = {}
    if ids:
        for work_id, personne in (
            await session.execute(
                select(Credit.work_id, Credit.person_id).where(
                    Credit.work_id.in_(ids), Credit.credit_role_code.in_(ROLES_CREATEUR)
                )
            )
        ).all():
            par_personne.setdefault(personne, set()).add(work_id)
    prog["fidelite"] = _kieme(
        [[quand[w] for w in oeuvres] for oeuvres in par_personne.values()]
    )

    # Sagas : composantes reliées par suite/préquelle ; terminée quand TOUTES
    # ses œuvres comptent. Datée du jour où la dernière a compté.
    voisins: dict[uuid.UUID, set[uuid.UUID]] = {}
    frontiere = set(ids)
    vus: set[uuid.UUID] = set()
    for _ in range(50):  # une saga de plus de 50 maillons n'existe pas au catalogue
        frontiere -= vus
        if not frontiere:
            break
        vus |= frontiere
        lignes = (
            await session.execute(
                select(WorkRelation.from_work_id, WorkRelation.to_work_id).where(
                    WorkRelation.relation_type_code.in_(RELATIONS_SAGA),
                    or_(
                        WorkRelation.from_work_id.in_(frontiere),
                        WorkRelation.to_work_id.in_(frontiere),
                    ),
                )
            )
        ).all()
        frontiere = set()
        for a, b in lignes:
            voisins.setdefault(a, set()).add(b)
            voisins.setdefault(b, set()).add(a)
            frontiere |= {a, b}
    sagas, rangees = [], set()
    for depart in voisins:
        if depart in rangees:
            continue
        pile, composante = [depart], set()
        while pile:
            w = pile.pop()
            if w not in composante:
                composante.add(w)
                pile.extend(voisins.get(w, ()))
        rangees |= composante
        if all(w in quand for w in composante):
            sagas.append(max(quand[w] for w in composante))
    prog["saga"] = sorted(sagas)

    # Adaptations : paires « adapté de » dont les deux œuvres comptent.
    paires: set[tuple[uuid.UUID, uuid.UUID]] = set()
    if ids:
        for a, b in (
            await session.execute(
                select(WorkRelation.from_work_id, WorkRelation.to_work_id).where(
                    WorkRelation.relation_type_code.in_(RELATIONS_ADAPTATION),
                    WorkRelation.from_work_id.in_(ids),
                    WorkRelation.to_work_id.in_(ids),
                )
            )
        ).all():
            # Une paire saisie dans les deux sens compte une fois.
            paires.add((min(a, b), max(a, b)))
    prog["adaptation"] = sorted(max(quand[a], quand[b]) for a, b in paires)

    # Cercle (état) : amitié mutuelle datée du second des deux abonnements.
    retour = aliased(Follow)
    prog["cercle"] = sorted(
        (
            await session.execute(
                select(func.greatest(Follow.created_at, retour.created_at))
                .join(
                    retour,
                    and_(
                        retour.follower_id == Follow.followee_id,
                        retour.followee_id == Follow.follower_id,
                    ),
                )
                .join(AppUser, AppUser.id == Follow.followee_id)
                .where(
                    Follow.follower_id == utilisateur.id, AppUser.is_active.is_(True)
                )
            )
        )
        .scalars()
        .all()
    )
    # Vitrine complète (état).
    prog["vitrine"] = sorted(
        (
            await session.execute(
                select(Vitrine.created_at).where(Vitrine.user_id == utilisateur.id)
            )
        )
        .scalars()
        .all()
    )
    # Avant-première : compte créé pendant la bêta.
    prog["avant-premiere"] = (
        [utilisateur.created_at]
        if FIN_BETA is None or utilisateur.created_at < FIN_BETA
        else []
    )
    return prog


async def noter_qualification(
    session: AsyncSession, user_id: uuid.UUID, work_id: uuid.UUID
) -> None:
    """À appeler après toute écriture d'avis ou de statut (avant le commit,
    après un flush). Ajoute la ligne si l'œuvre qualifie et n'a jamais
    qualifié ; ne réécrit JAMAIS une ligne existante."""
    await session.execute(
        text(
            """
            INSERT INTO qualification (user_id, work_id, premiere_fois)
            SELECT r.user_id, r.work_id, greatest(r.created_at, c.consumed_at)
            FROM review r
            JOIN collection_entry c
              ON c.user_id = r.user_id AND c.work_id = r.work_id AND c.status = 'consumed'
            WHERE r.user_id = :u AND r.work_id = :w AND r.status = :statut
            ON CONFLICT DO NOTHING
            """
        ),
        {"u": user_id, "w": work_id, "statut": notation.STATUT_COMPTABILISE},
    )


async def familles(
    session: AsyncSession,
    user_id: uuid.UUID,
    maintenant: datetime | None = None,
) -> list[dict]:
    """Toutes les familles de badges du compte, obtenus ou non, avec le
    compteur actuel (pour afficher la progression)."""
    utilisateur = await session.get(AppUser, user_id)
    lignes = (await session.execute(_qualifiants([user_id]))).all()
    comptes = etaler([(w, d, q) for _, d, q, w in lignes], maintenant)
    prog = await _progressions(session, utilisateur, comptes)
    resultat = []
    for f in CATALOGUE:
        dates = prog[f.cle]
        resultat.append(
            {
                "domaine": f.cle,
                "famille": f.nom,
                "groupe": f.groupe,
                "etat": f.etat,
                "compte": len(dates),
                "badges": [
                    Badge(
                        code=code_badge(f.cle, p.seuil),
                        domaine=f.cle,
                        famille=f.nom,
                        palier=p.seuil,
                        nom=p.nom,
                        obtenu_le=dates[p.seuil - 1].astimezone(FUSEAU).date()
                        if len(dates) >= p.seuil
                        else None,
                        forme=f.forme,
                        rang=p.rang,
                        critere=p.critere,
                        chiffre=p.chiffre,
                    )
                    for p in f.paliers
                ],
            }
        )
    return resultat


def obtenus(fams: list[dict]) -> dict[str, Badge]:
    return {b.code: b for f in fams for b in f["badges"] if b.obtenu_le is not None}


async def epingles(
    session: AsyncSession, user_id: uuid.UUID, fams: list[dict] | None = None
) -> list[Badge]:
    """Badges épinglés, dans l'ordre. Un badge épinglé puis perdu (avis supprimé)
    n'est plus montré : on n'affiche jamais un badge que l'historique ne justifie pas."""
    fams = fams if fams is not None else await familles(session, user_id)
    acquis = obtenus(fams)
    codes = (
        (
            await session.execute(
                select(BadgeEpingle.code)
                .where(BadgeEpingle.user_id == user_id)
                .order_by(BadgeEpingle.position)
            )
        )
        .scalars()
        .all()
    )
    return [acquis[c] for c in codes if c in acquis]


def accepte_classement(utilisateur: AppUser) -> bool:
    choix = (utilisateur.reglages or {}).get("classement_amis", "auto")
    if choix == "oui":
        return True
    if choix == "non":
        return False
    return utilisateur.visibilite == "public"


async def amis_mutuels(session: AsyncSession, user_id: uuid.UUID) -> list[AppUser]:
    retour = aliased(Follow)
    return list(
        (
            await session.execute(
                select(AppUser)
                .join(
                    Follow,
                    and_(
                        Follow.follower_id == user_id, Follow.followee_id == AppUser.id
                    ),
                )
                .join(
                    retour,
                    and_(
                        retour.follower_id == AppUser.id, retour.followee_id == user_id
                    ),
                )
                .where(AppUser.is_active.is_(True))
                .order_by(AppUser.pseudo)
            )
        )
        .scalars()
        .all()
    )


def debut_du_mois(maintenant: datetime | None = None) -> datetime:
    maintenant = (maintenant or datetime.now(FUSEAU)).astimezone(FUSEAU)
    return maintenant.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


async def classement(
    session: AsyncSession,
    moi: AppUser,
    periode: str,
    maintenant: datetime | None = None,
) -> dict:
    """Classement entre amis mutuels. Le titulaire y figure toujours (il se voit
    lui-même) ; ses amis seulement s'ils l'acceptent."""
    amis = await amis_mutuels(session, moi.id)
    participants = [moi] + [a for a in amis if accepte_classement(a)]
    ids = [p.id for p in participants]
    debut = fin = None
    if periode == "mois":
        debut = debut_du_mois(maintenant)
        # Borne haute aussi : interrogé pour un mois passé, le classement ne
        # doit pas compter les mois suivants (défaut trouvé par le test du lot K).
        fin = (debut + timedelta(days=32)).replace(day=1)
    # Le quota du jour s'applique ici comme aux badges : la date qui compte est
    # la date ÉTALÉE (lot W). Calcul en Python, compte par compte : le nombre
    # de lignes est borné par le mois (filtré en SQL : le report n'avance que
    # dans le temps, ce qui qualifie après la fin du mois n'y change rien) ou,
    # pour le total, par l'historique des amis mutuels.
    requete = _qualifiants(ids)
    if fin is not None:
        requete = requete.where(
            func.coalesce(
                Qualification.premiere_fois,
                func.greatest(Review.created_at, CollectionEntry.consumed_at),
            )
            < fin
        )
    par_uid: dict[uuid.UUID, list] = {i: [] for i in ids}
    for uid, domaine, quand, work_id in (await session.execute(requete)).all():
        par_uid[uid].append((work_id, domaine, quand))
    par_compte: dict[uuid.UUID, dict[str, int]] = {i: {} for i in ids}
    for uid, lignes_uid in par_uid.items():
        for c in etaler(lignes_uid, maintenant):
            if debut is None or debut <= c.quand < fin:
                par_compte[uid][c.domaine] = par_compte[uid].get(c.domaine, 0) + 1

    lignes = [
        {
            "user_id": p.id,
            "pseudo": p.pseudo,
            "display_name": p.display_name,
            "score": sum(par_compte[p.id].values()),
            "par_domaine": {d: par_compte[p.id].get(d, 0) for d in DOMAINES},
            "moi": p.id == moi.id,
        }
        for p in participants
    ]
    # Ex aequo : même rang (classement « olympique » 1, 1, 3), puis ordre
    # alphabétique du nom AFFICHÉ, celui que l'écran montre.
    lignes.sort(key=lambda x: (-x["score"], (x["display_name"] or x["pseudo"]).lower()))
    rang_precedent, score_precedent = 0, None
    for i, ligne in enumerate(lignes, start=1):
        if ligne["score"] != score_precedent:
            rang_precedent, score_precedent = i, ligne["score"]
        ligne["rang"] = rang_precedent
    return {
        "periode": periode,
        "depuis": debut,
        "lignes": lignes,
        "amis_absents": len(amis) - (len(participants) - 1),
    }
