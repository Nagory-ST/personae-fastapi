"""Calcul des notes — **source unique de vérité**.

C'est le module le plus important du backend pour la crédibilité de la
démonstration, et il tient en trois fonctions.

Le défaut n°1 des maquettes est que chaque écran affichait ses propres
chiffres, écrits en dur : la même donnée valait 124 ici, 127 là et 342
ailleurs. Le commanditaire connaît le produit — il verra une contradiction en
trois secondes, et tout le reste deviendra suspect.

**La parade est structurelle, pas disciplinaire** : il n'existe qu'un seul
endroit où une moyenne se calcule. L'accueil, la fiche Œuvre, la collection et
le profil appellent tous ces fonctions. Aucun écran ne recalcule dans son coin,
et aucun compteur n'est stocké — un compteur stocké se désynchronise, c'est une
question de temps.

Critère d'acceptation adossé : **CA-D3**.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from sqlalchemy import Integer, cast, exists, func, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppUser, Credit, FicheCreateur, Review

# Seuls les avis publiés comptent. Un avis retiré par l'administration ne doit
# plus peser dans la moyenne, mais reste visible de son auteur avec son motif.
STATUT_COMPTABILISE = "publie"


def avis_qui_compte():
    """Avis publié, et pas celui d'un créateur sur une œuvre à laquelle il a
    participé (lot CR). Calculé à la lecture : l'avis revient dans les moyennes si
    le lien disparaît. Un créateur qui retire sa page reste écarté de ses œuvres."""
    credit = Credit.__table__
    siennes = (
        select(FicheCreateur.user_id, credit.c.work_id)
        .join(credit, credit.c.person_id == FicheCreateur.person_id_validee)
        .where(FicheCreateur.validee_le.is_not(None))
    )
    return (Review.status == STATUT_COMPTABILISE) & tuple_(
        Review.user_id, Review.work_id
    ).not_in(siennes)


async def est_sa_propre_oeuvre(
    session: AsyncSession, compte: uuid.UUID, oeuvre: uuid.UUID
) -> bool:
    credit = Credit.__table__
    return bool(
        await session.scalar(
            select(
                exists()
                .where(FicheCreateur.user_id == compte)
                .where(FicheCreateur.validee_le.is_not(None))
                .where(credit.c.person_id == FicheCreateur.person_id_validee)
                .where(credit.c.work_id == oeuvre)
            )
        )
    )


def avis_comptabilises():
    """Condition unique : avis publié ET auteur actif (CDC RG-12).

    Un compte désactivé sort des moyennes sans que ses avis soient purgés
    (RG-03). Toutes les fonctions de ce module passent par ici.
    """
    return avis_qui_compte() & (AppUser.is_active.is_(True))


async def notes_par_oeuvre(
    session: AsyncSession, ids: list[uuid.UUID]
) -> dict[uuid.UUID, tuple[Decimal | None, int]]:
    """Moyenne et nombre d'avis, pour plusieurs œuvres d'un coup.

    Une seule requête pour toute une liste : appeler ``note_oeuvre`` dans une
    boucle produirait une requête par carte affichée — le N+1 classique, qui ne
    se voit pas sur 40 œuvres et devient un problème dès qu'il y en a mille.
    """
    if not ids:
        return {}

    lignes = (
        await session.execute(
            select(
                Review.work_id,
                func.round(func.avg(Review.rating), 1),
                func.count(Review.id),
            )
            .join(AppUser, AppUser.id == Review.user_id)
            .where(Review.work_id.in_(ids), avis_comptabilises())
            .group_by(Review.work_id)
        )
    ).all()

    resultat = {work_id: (moyenne, nombre) for work_id, moyenne, nombre in lignes}
    # Une œuvre sans aucun avis doit renvoyer (None, 0) et non disparaître :
    # l'appelant afficherait sinon un blanc là où il attend « aucune note ».
    for identifiant in ids:
        resultat.setdefault(identifiant, (None, 0))
    return resultat


async def note_oeuvre(
    session: AsyncSession, work_id: uuid.UUID
) -> tuple[Decimal | None, int]:
    """Moyenne et nombre d'avis d'une œuvre."""
    return (await notes_par_oeuvre(session, [work_id]))[work_id]


async def distribution(
    session: AsyncSession, work_id: uuid.UUID
) -> list[dict[str, int]]:
    """Répartition des notes par tranche entière, de 0 à 10.

    Les onze tranches sont toujours présentes, y compris à zéro : un
    histogramme dont les barres vides disparaissent est illisible, et donne
    l'impression que la donnée manque.
    """
    lignes = (
        await session.execute(
            select(cast(func.floor(Review.rating), Integer), func.count(Review.id))
            .join(AppUser, AppUser.id == Review.user_id)
            .where(Review.work_id == work_id, avis_comptabilises())
            .group_by(cast(func.floor(Review.rating), Integer))
        )
    ).all()
    compte = {int(tranche): nombre for tranche, nombre in lignes}
    return [{"tranche": t, "nombre": compte.get(t, 0)} for t in range(11)]
