"""Badges et classement entre amis (lot K, 17/12/2026).

Règles décidées avec Kévin :

- Une œuvre compte si elle est **terminée ET notée** : entrée de collection
  ``consumed`` + avis publié. Ajouter des œuvres en masse ne fait rien gagner,
  ce qui protège la qualité des notes.
- Paliers par domaine : 1, 10, 25, 50, 100, 250.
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
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.models import (
    AppUser,
    BadgeEpingle,
    CollectionEntry,
    Follow,
    Qualification,
    Review,
    Work,
)
from app.services import notation

PALIERS = (1, 10, 25, 50, 100, 250)
EPINGLES_MAX = 5
FUSEAU = ZoneInfo("Europe/Paris")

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
        ),
    ),
}


NB_BADGES = len(PALIERS) * len(DOMAINES)


def code_badge(domaine: str, palier: int) -> str:
    return f"{domaine}-{palier}"


def badge_existe(code: str) -> bool:
    domaine, _, palier = code.partition("-")
    return domaine in DOMAINES and palier.isdigit() and int(palier) in PALIERS


@dataclass(frozen=True)
class Badge:
    code: str
    domaine: str
    famille: str
    palier: int
    nom: str
    obtenu_le: date | None  # jour, en heure de Paris : rien de plus précis n'est exposé


def _qualifiants(user_ids):
    """Une ligne par (compte, œuvre) terminée ET notée aujourd'hui, datée de sa
    PREMIÈRE qualification. Le repli sur le dernier des deux gestes ne sert que
    si une ligne de `qualification` manquait (écriture hors des routes)."""
    quand = func.coalesce(
        Qualification.premiere_fois,
        func.greatest(Review.created_at, CollectionEntry.consumed_at),
    ).label("quand")
    return (
        select(Review.user_id.label("uid"), Work.work_type_code.label("domaine"), quand)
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


async def familles(session: AsyncSession, user_id: uuid.UUID) -> list[dict]:
    """Toutes les familles de badges du compte, obtenus ou non, avec le compte
    qualifiant par domaine (pour afficher la progression)."""
    lignes = (await session.execute(_qualifiants([user_id]).order_by("quand"))).all()
    dates: dict[str, list[datetime]] = {d: [] for d in DOMAINES}
    for _, domaine, quand in lignes:
        if domaine in dates:
            dates[domaine].append(quand)
    resultat = []
    for domaine, (famille, noms) in DOMAINES.items():
        liste = dates[domaine]
        resultat.append(
            {
                "domaine": domaine,
                "famille": famille,
                "compte": len(liste),
                "badges": [
                    Badge(
                        code=code_badge(domaine, p),
                        domaine=domaine,
                        famille=famille,
                        palier=p,
                        nom=nom,
                        obtenu_le=liste[p - 1].astimezone(FUSEAU).date()
                        if len(liste) >= p
                        else None,
                    )
                    for p, nom in zip(PALIERS, noms, strict=True)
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
    requete = _qualifiants(ids).subquery()
    stmt = select(requete.c.uid, requete.c.domaine, func.count()).group_by(
        requete.c.uid, requete.c.domaine
    )
    debut = None
    if periode == "mois":
        debut = debut_du_mois(maintenant)
        # Borne haute aussi : interrogé pour un mois passé, le classement ne
        # doit pas compter les mois suivants (défaut trouvé par le test du lot K).
        fin = (debut + timedelta(days=32)).replace(day=1)
        stmt = stmt.where(requete.c.quand >= debut, requete.c.quand < fin)
    par_compte: dict[uuid.UUID, dict[str, int]] = {i: {} for i in ids}
    for uid, domaine, n in (await session.execute(stmt)).all():
        par_compte[uid][domaine] = n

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
