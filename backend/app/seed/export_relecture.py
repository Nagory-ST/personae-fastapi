"""Export du jeu de données pour relecture factuelle HUMAINE.

Pourquoi ce script existe : les contrôles de `check_integrity` vérifient la
**cohérence interne** du jeu (rien d'orphelin, rien de contradictoire). Ils
sont incapables de vérifier l'**exactitude** — qu'un film est bien sorti en
1982, qu'un acteur y jouait bien, qu'une date de naissance est la bonne.

Aucun contrôle automatique ne peut le faire hors ligne, et la porte V-5 exige
zéro erreur factuelle. Ce script produit donc la liste complète, mise en forme
pour être relue par un humain, source en main. C'est un travail de relecture,
pas d'exécution — et il reste à faire tant que le document n'est pas coché.

Usage :  python -m app.seed.export_relecture > ../docs/RELECTURE-FACTUELLE.md
"""

from __future__ import annotations

import asyncio
import sys

from sqlalchemy import text

from app.db import get_engine, get_session_factory


async def exporter() -> None:
    factory = get_session_factory()
    async with factory() as session:
        oeuvres = (
            await session.execute(
                text("""
                SELECT t.label, w.title, w.original_title,
                       to_char(w.release_date, 'DD/MM/YYYY'),
                       w.attributes->>'date_precision',
                       w.runtime_minutes,
                       (SELECT string_agg(p.full_name || COALESCE(' (' || c.character_name || ')', ''),
                                          ', ' ORDER BY c.display_order)
                        FROM credit c JOIN person p ON p.id = c.person_id
                        WHERE c.work_id = w.id)
                FROM work w JOIN work_type t ON t.code = w.work_type_code
                ORDER BY t.sort_order, w.release_date
                """)
            )
        ).all()

        personnes = (
            await session.execute(
                text("""
                SELECT p.full_name,
                       to_char(p.birth_date, 'DD/MM/YYYY'),
                       to_char(p.death_date, 'DD/MM/YYYY'),
                       count(DISTINCT c.work_id)
                FROM person p LEFT JOIN credit c ON c.person_id = p.id
                GROUP BY p.full_name, p.birth_date, p.death_date
                ORDER BY p.full_name
                """)
            )
        ).all()

        relations = (
            await session.execute(
                text("""
                SELECT a.title, rt.label, b.title
                FROM work_relation r
                JOIN work a ON a.id = r.from_work_id
                JOIN work b ON b.id = r.to_work_id
                JOIN work_relation_type rt ON rt.code = r.relation_type_code
                ORDER BY rt.label, a.title
                """)
            )
        ).all()

    await get_engine().dispose()

    out = sys.stdout
    print("# Relecture factuelle du jeu de démonstration", file=out)
    print(file=out)
    print(
        "> Généré par `python -m app.seed.export_relecture`. **À relire par un humain, source en main.**",
        file=out,
    )
    print(
        "> Les contrôles automatiques vérifient la cohérence interne du jeu, jamais son exactitude :",
        file=out,
    )
    print(
        "> aucun script hors ligne ne peut savoir si une date de sortie est la bonne.",
        file=out,
    )
    print(">", file=out)
    print(
        "> **Porte V-5, point 3 : zéro erreur tolérée.** Le public de la démonstration connaît ces œuvres.",
        file=out,
    )
    print(
        "> Cocher une ligne = « j'ai vérifié, c'est exact ». Une ligne non cochée n'est pas vérifiée.",
        file=out,
    )
    print(file=out)

    print(f"## Œuvres ({len(oeuvres)})", file=out)
    print(file=out)
    print(
        "| ✓ | Type | Titre | Titre original | Date | Durée | Distribution |", file=out
    )
    print("|---|---|---|---|---|---|---|", file=out)
    for label, titre, original, sortie, precision, duree, casting in oeuvres:
        # Une date connue à l'année près s'affiche à l'année : on ne montre pas
        # une précision qu'on n'a pas.
        date_affichee = (sortie or "—")[-4:] if precision == "year" else (sortie or "—")
        print(
            f"| ☐ | {label} | **{titre}** | {original or '—'} | {date_affichee} | "
            f"{str(duree) + ' min' if duree else '—'} | {casting or '—'} |",
            file=out,
        )

    print(file=out)
    print(f"## Personnes ({len(personnes)})", file=out)
    print(file=out)
    print("| ✓ | Nom | Naissance | Décès | Œuvres |", file=out)
    print("|---|---|---|---|---|", file=out)
    for nom, naissance, deces, nb in personnes:
        print(f"| ☐ | {nom} | {naissance or '—'} | {deces or '—'} | {nb} |", file=out)

    print(file=out)
    print(f"## Relations entre œuvres ({len(relations)})", file=out)
    print(file=out)
    print("| ✓ | Œuvre | Lien | Œuvre liée |", file=out)
    print("|---|---|---|---|", file=out)
    for a, lien, b in relations:
        print(f"| ☐ | {a} | {lien} | {b} |", file=out)

    print(file=out)
    print("## Ce qui ne se vérifie pas ici", file=out)
    print(file=out)
    print(
        "- **Les synopsis et les biographies** sont rédigés pour Personae (RG-27), jamais copiés.",
        file=out,
    )
    print(
        "  Leur exactitude relève du même contrôle : ils décrivent des œuvres réelles.",
        file=out,
    )
    print(
        "- **Les avis et les comptes sont fictifs** : rien à vérifier, ils n'engagent personne.",
        file=out,
    )
    print(
        "- **Aucune photo de personne** n'est stockée (droit à l'image) — contrôlé automatiquement.",
        file=out,
    )


if __name__ == "__main__":
    asyncio.run(exporter())
