"""Contrôle d'intégrité du jeu de démonstration.

Le public de la démonstration est le commanditaire : quelqu'un qui **connaît
le produit**. Un écran moche se pardonne ; un profil qui annonce 124 œuvres
ici et 342 là se voit en trois secondes et ruine la crédibilité de tout le
reste. C'est le défaut relevé dans les maquettes actuelles, et ces contrôles
existent pour qu'il ne se reproduise pas.

Chaque contrôle est un échec bloquant. Sortie 0 si tout passe, 1 sinon.

Usage :  python -m app.seed.check_integrity
"""

from __future__ import annotations

import asyncio
import sys
from dataclasses import dataclass, field

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine, get_session_factory


@dataclass
class Controle:
    """Un contrôle : une requête qui ne doit renvoyer AUCUNE ligne.

    Le principe est volontairement uniforme — la requête décrit l'anomalie,
    pas l'état sain. Une ligne renvoyée est donc toujours un problème, et le
    message d'échec peut afficher les cas fautifs sans traitement particulier.
    """

    nom: str
    pourquoi: str
    requete: str
    lignes: list = field(default_factory=list)


CONTROLES = [
    Controle(
        "Aucune œuvre sans genre",
        "Une œuvre sans genre est invisible dans l'Explorer : elle existe en base et nulle part à l'écran.",
        """SELECT w.title FROM work w
           LEFT JOIN work_genre g ON g.work_id = w.id
           WHERE g.work_id IS NULL""",
    ),
    Controle(
        "Aucune œuvre sans crédit",
        "Une fiche sans réalisateur ni auteur est une fiche vide — et elle casse le pivot par les personnes.",
        """SELECT w.title FROM work w
           LEFT JOIN credit c ON c.work_id = w.id
           WHERE c.work_id IS NULL""",
    ),
    Controle(
        "Aucune personne orpheline",
        "Une personne rattachée à aucune œuvre produit une fiche vide si on tombe dessus par la recherche.",
        """SELECT p.full_name FROM person p
           LEFT JOIN credit c ON c.person_id = p.id
           WHERE c.person_id IS NULL""",
    ),
    Controle(
        "Aucun avis orphelin",
        "Un avis dont l'auteur ou l'œuvre a disparu fausse toutes les moyennes.",
        """SELECT r.id::text FROM review r
           LEFT JOIN app_user u ON u.id = r.user_id
           LEFT JOIN work w ON w.id = r.work_id
           WHERE u.id IS NULL OR w.id IS NULL""",
    ),
    Controle(
        "Toute relation pointe deux œuvres existantes",
        "Une relation cassée fait échouer le pivot livre <-> adaptation, qui est LE moment clé de la démonstration.",
        """SELECT rel.id::text FROM work_relation rel
           LEFT JOIN work a ON a.id = rel.from_work_id
           LEFT JOIN work b ON b.id = rel.to_work_id
           WHERE a.id IS NULL OR b.id IS NULL""",
    ),
    Controle(
        "Chaque adaptation relie bien un livre à un écran",
        "Une relation « adapté de » entre deux films est une erreur de saisie que le commanditaire verra.",
        """SELECT a.title || ' -> ' || b.title
           FROM work_relation rel
           JOIN work a ON a.id = rel.from_work_id
           JOIN work b ON b.id = rel.to_work_id
           WHERE rel.relation_type_code = 'adapte_de'
             AND NOT (a.work_type_code IN ('film','serie') AND b.work_type_code = 'book')""",
    ),
    Controle(
        "Au moins 6 paires livre <-> adaptation",
        "Le pivot doit être démontrable depuis plusieurs fiches, pas une seule (périmètre démo §4).",
        """SELECT 'seulement ' || count(*)::text || ' paire(s)'
           FROM work_relation WHERE relation_type_code = 'adapte_de'
           HAVING count(*) < 6""",
    ),
    Controle(
        "Aucune note hors bornes",
        "L'échelle est /10 au pas de 0,1. Une note hors bornes fausse la distribution affichée.",
        "SELECT id::text FROM review WHERE rating < 0 OR rating > 10",
    ),
    Controle(
        "Aucune moyenne ronde suspecte",
        "Des moyennes toutes rondes trahissent un jeu fabriqué à la va-vite. Tolérance : au plus 2 œuvres.",
        """SELECT 'moyennes rondes : ' || count(*)::text FROM (
             SELECT work_id FROM review WHERE status = 'publie'
             GROUP BY work_id HAVING count(*) > 1 AND avg(rating) = round(avg(rating))
           ) t HAVING count(*) > 2""",
    ),
    Controle(
        "Aucun doublon d'avis",
        "Un compte ne peut avoir qu'un avis par œuvre (RG). Deux avis feraient compter deux fois.",
        """SELECT user_id::text || ' / ' || work_id::text FROM review
           GROUP BY user_id, work_id HAVING count(*) > 1""",
    ),
    Controle(
        "Toute œuvre en collection existe",
        "Une entrée de collection orpheline gonfle le compteur du profil sans rien afficher.",
        """SELECT ce.id::text FROM collection_entry ce
           LEFT JOIN work w ON w.id = ce.work_id
           WHERE w.id IS NULL""",
    ),
    Controle(
        "Cohérence statut « vu » / date de consommation",
        "C'est ce qui alimente les statistiques du profil : un statut sans date les rend fausses.",
        """SELECT id::text FROM collection_entry
           WHERE (status = 'consumed') <> (consumed_at IS NOT NULL)""",
    ),
    Controle(
        "Le compte de démonstration suit au moins 2 comptes",
        "Sans follows, le fil chronologique de l'accueil est vide — c'est le premier écran de la démonstration.",
        """SELECT 'follows=' || count(*)::text FROM follow f
           JOIN app_user u ON u.id = f.follower_id
           WHERE u.pseudo = 'Alexandre' HAVING count(*) < 2""",
    ),
    Controle(
        "Aucune œuvre sans source déclarée",
        "L'attribution des sources est due dès la démonstration (RG-23) : c'est une condition de licence.",
        """SELECT w.title FROM work w
           LEFT JOIN external_ref e ON e.work_id = w.id
           WHERE e.work_id IS NULL""",
    ),
    Controle(
        "Aucune photo de personne",
        "Zéro photo réelle de personne — droit à l'image (CDC §8). Le contrôle doit rester vert pour toujours.",
        "SELECT full_name FROM person WHERE photo_url IS NOT NULL OR photo_path IS NOT NULL",
    ),
    Controle(
        "Aucun synopsis vide",
        "Une fiche sans synopsis est une fiche pauvre, et la démonstration passe par les fiches.",
        "SELECT title FROM work WHERE synopsis IS NULL OR length(trim(synopsis)) < 40",
    ),
    Controle(
        "Tous les synopsis sont distincts",
        "Deux synopsis identiques trahissent un copier-coller. Contrôle FAIBLE de la règle RG-27 "
        "(textes maison) : il attrape la duplication interne, pas une copie depuis une source externe, "
        "qui ne se vérifie pas hors ligne.",
        """SELECT synopsis FROM work GROUP BY synopsis HAVING count(*) > 1""",
    ),
    Controle(
        "Toutes les biographies sont distinctes",
        "Même logique que pour les synopsis, appliquée aux fiches Personne.",
        """SELECT bio FROM person WHERE bio IS NOT NULL GROUP BY bio HAVING count(*) > 1""",
    ),
    Controle(
        "Aucune date de naissance postérieure au décès",
        "Une incohérence de dates sur une fiche Personne est immédiatement visible.",
        """SELECT full_name FROM person
           WHERE death_date IS NOT NULL AND birth_date IS NOT NULL
             AND death_date < birth_date""",
    ),
    Controle(
        "Aucune œuvre publiée après le décès de son auteur",
        "Contrôle croisé : il attrape les erreurs d'attribution qu'aucun contrôle de champ ne verrait.",
        """SELECT p.full_name || ' / ' || w.title
           FROM credit c
           JOIN person p ON p.id = c.person_id
           JOIN work w ON w.id = c.work_id
           WHERE p.death_date IS NOT NULL
             AND w.release_date IS NOT NULL
             AND w.release_date > p.death_date + INTERVAL '2 years'""",
    ),
    Controle(
        "Le vecteur de recherche est alimenté",
        "Une colonne générée vide signifie que la recherche ne trouvera rien — panne silencieuse.",
        "SELECT title FROM work WHERE search_vector IS NULL",
    ),
    Controle(
        "Chaque type d'œuvre est représenté",
        "Le périmètre annoncé est Films/Séries + Livres : un type vide contredit ce qu'on présente.",
        """SELECT t.code FROM work_type t
           LEFT JOIN work w ON w.work_type_code = t.code
           WHERE t.is_enabled GROUP BY t.code HAVING count(w.id) = 0""",
    ),
]


async def executer() -> int:
    factory = get_session_factory()
    echecs = 0

    async with factory() as session:
        print("Contrôle d'intégrité du jeu de démonstration\n")
        for c in CONTROLES:
            lignes = (await session.execute(text(c.requete))).all()
            if lignes:
                echecs += 1
                print(f"  ECHEC  {c.nom}")
                print(f"         {c.pourquoi}")
                for ligne in lignes[:5]:
                    print(f"         -> {ligne[0]}")
                if len(lignes) > 5:
                    print(f"         -> ... et {len(lignes) - 5} autre(s)")
            else:
                print(f"  ok     {c.nom}")

        print()
        await _statistiques(session)

    await get_engine().dispose()

    print()
    if echecs:
        print(
            f"ECHEC — {echecs} contrôle(s) sur {len(CONTROLES)} en défaut.",
            file=sys.stderr,
        )
        return 1
    print(f"OK — {len(CONTROLES)} contrôles, aucun défaut.")
    return 0


async def _statistiques(session: AsyncSession) -> None:
    """Volumétrie et distribution — ce qu'un humain doit pouvoir vérifier d'un coup d'œil."""
    lignes = (
        await session.execute(
            text("""
            SELECT t.label,
                   count(DISTINCT w.id) AS oeuvres,
                   count(r.id) AS avis,
                   round(avg(r.rating), 2) AS moyenne
            FROM work_type t
            LEFT JOIN work w ON w.work_type_code = t.code
            LEFT JOIN review r ON r.work_id = w.id AND r.status = 'publie'
            GROUP BY t.label, t.sort_order ORDER BY t.sort_order
            """)
        )
    ).all()
    print(f"  {'type':<10} {'œuvres':>7} {'avis':>6} {'moyenne':>8}")
    for label, oeuvres, avis, moyenne in lignes:
        print(f"  {label:<10} {oeuvres:>7} {avis:>6} {str(moyenne or '-'):>8}")

    paires = (
        await session.execute(
            text(
                "SELECT count(*) FROM work_relation WHERE relation_type_code = 'adapte_de'"
            )
        )
    ).scalar_one()
    personnes = (
        await session.execute(text("SELECT count(*) FROM person"))
    ).scalar_one()
    comptes = (
        await session.execute(text("SELECT count(*) FROM app_user"))
    ).scalar_one()
    print(
        f"\n  {paires} paires livre <-> adaptation · {personnes} personnes · {comptes} comptes fictifs"
    )


if __name__ == "__main__":
    sys.exit(asyncio.run(executer()))
