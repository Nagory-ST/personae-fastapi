"""Les œuvres en corbeille n'existent pas pour l'API publique (lot AD2).

UN seul endroit : ce filtre s'applique à toute lecture faite par une session
publique, y compris celles qu'on écrira plus tard. Les tables filles lues sans
passer par ``work`` (avis, collections, liens…) sont filtrées aussi : sinon une
moyenne ou un compteur trahirait l'œuvre retirée.

Limites connues : ne couvre pas ``text()``, et seulement les SELECT. La console
a sa propre session, sans ce filtre. L'export et l'effacement RGPD (lot D) devront
tout voir : prévoir une dérogation explicite.

Preuve : ``tests/test_corbeille.py`` compare chaque route publique avec une
œuvre en corbeille et avec la même œuvre réellement supprimée.
"""

from __future__ import annotations

from sqlalchemy import event, or_, select
from sqlalchemy.orm import ORMExecuteState, Session, with_loader_criteria


class SessionPublique(Session):
    pass


_criteres: list | None = None


def _construire() -> list:
    # Import tardif : les modèles importent `app.db`, qui importe ce module.
    from app.models import (
        CollectionEntry,
        Credit,
        ExternalRef,
        Person,
        Qualification,
        Review,
        Vitrine,
        Work,
        WorkGenre,
        WorkRelation,
        WorkTheme,
    )

    # Alias de TABLE et non d'entité : le filtre ne se rappelle pas lui-même.
    w = Work.__table__.alias("oeuvre_visible")
    visibles = select(w.c.id).where(w.c.deleted_at.is_(None))
    c = Credit.__table__.alias("credit_visible")
    # Une personne connue seulement par des œuvres en corbeille est masquée avec
    # elles : sa fiche serait vide.
    personnes = select(c.c.person_id).where(c.c.work_id.in_(visibles))

    criteres = [
        (Work, Work.deleted_at.is_(None)),
        (Person, Person.id.in_(personnes)),
        (
            ExternalRef,
            or_(ExternalRef.work_id.is_(None), ExternalRef.work_id.in_(visibles)),
        ),
        (
            WorkRelation,
            WorkRelation.from_work_id.in_(visibles)
            & WorkRelation.to_work_id.in_(visibles),
        ),
    ]
    criteres += [
        (m, m.work_id.in_(visibles))
        for m in (
            CollectionEntry,
            Credit,
            Qualification,
            Review,
            Vitrine,
            WorkGenre,
            WorkTheme,
        )
    ]
    return [with_loader_criteria(m, x, include_aliases=True) for m, x in criteres]


@event.listens_for(SessionPublique, "do_orm_execute")
def _filtrer(etat: ORMExecuteState) -> None:
    global _criteres
    if not etat.is_select:
        return
    if _criteres is None:
        _criteres = _construire()
    etat.statement = etat.statement.options(*_criteres)
