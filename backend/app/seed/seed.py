"""Chargement du jeu de données de démonstration.

**Déterminisme — c'est l'exigence dure de ce lot (CA-D2).** Deux exécutions
successives doivent produire un état *strictement identique*, sinon la démo
n'est pas rejouable et le reset avant présentation ne garantit rien. Trois
choix servent cette propriété :

1. **Identifiants UUID v5** dérivés d'un espace de noms fixe et du slug de
   l'entité — jamais ``uuid4()``. Le même livre porte le même identifiant à
   chaque seed, donc les URL de la démo restent valables d'une session à l'autre.
2. **Horodatages figés** : ``created_at`` et ``updated_at`` prennent une date
   constante, pas ``now()``. Sinon deux seeds ne sont jamais comparables.
3. **Empreinte bcrypt pré-calculée** (voir ``MOT_DE_PASSE_DEMO_HASH``).

Usage :
    python -m app.seed.seed            # vide puis recharge
    python -m app.seed.seed --hash     # affiche l'empreinte de contrôle
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import bcrypt
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_engine, get_session_factory
from app.models import (
    AppUser,
    BadgeEpingle,
    CollectionEntry,
    Credit,
    CreditRole,
    ExternalRef,
    ExternalSource,
    Follow,
    Genre,
    GenreMapping,
    Person,
    Review,
    Theme,
    Vitrine,
    Work,
    WorkGenre,
    WorkRelation,
    WorkRelationType,
    WorkTheme,
    WorkType,
)
from app.services.recherche import normaliser

DATASET = Path(__file__).parent / "dataset"

# Espace de noms fixe : c'est lui qui rend les identifiants reproductibles.
# Ne JAMAIS le changer — tous les identifiants du jeu en dépendent.
NAMESPACE = uuid.UUID("6f9b4c2e-1d3a-5e7f-8a9b-0c1d2e3f4a5b")

# Date de constitution du jeu. Figée pour que deux seeds soient comparables.
INSTANT = datetime(2026, 8, 30, 0, 0, 0, tzinfo=UTC)

# Tables vidées avant rechargement, dans l'ordre inverse des dépendances.
# `alembic_version` n'y figure pas : le seed ne touche pas au versionnement
# du schéma, il ne charge que des données.
TABLES_A_VIDER = [
    "avatar_image",
    "banniere_image",
    "vitrine",
    "badge_epingle",
    "qualification",
    "work_theme",
    "theme",
    "collection_entry",
    "follow",
    "review",
    "work_relation",
    "work_genre",
    "credit",
    "external_ref",
    "work_field_override",
    "report",
    "import_run",
    "work",
    "person",
    "app_user",
    "genre_mapping",
    "genre",
    "credit_role",
    "work_relation_type",
    "work_subtype",
    "work_type",
    "external_source",
    "user_consent",
    "erasure_log",
]


def uid(genre: str, slug: str) -> uuid.UUID:
    """Identifiant reproductible pour une entité donnée."""
    return uuid.uuid5(NAMESPACE, f"{genre}:{slug}")


def charger(nom: str) -> dict[str, Any]:
    return json.loads((DATASET / nom).read_text(encoding="utf-8"))


# Empreinte bcrypt PRÉ-CALCULÉE du mot de passe de démonstration.
#
# Pourquoi figée et non recalculée : bcrypt tire un sel aléatoire à chaque
# appel, donc deux seeds produiraient deux empreintes différentes et l'état
# ne serait plus reproductible — or CA-D2 exige deux reseeds strictement
# identiques.
#
# Ce que ça n'est PAS : une pratique acceptable pour de vrais comptes. Elle
# vaut ici parce que les quatre comptes sont fictifs, partagent un mot de passe
# public écrit en clair dans `community.json`, et ne quittent jamais le poste.
# La création de compte réelle (lot L6) tire un sel aléatoire par utilisateur.
MOT_DE_PASSE_DEMO_HASH = "$2b$12$cxkOtWbek6PN1.NxqY6lfOwxIjbf83t12r2bePQo/BTN5wB3y08Be"


def _hash_mot_de_passe(clair: str) -> str:
    """Renvoie l'empreinte figée, après avoir vérifié qu'elle correspond bien.

    La vérification évite le pire scénario : une empreinte figée qui ne
    correspond plus au mot de passe documenté, et personne ne peut se
    connecter le jour de la démonstration.
    """
    if not bcrypt.checkpw(clair.encode(), MOT_DE_PASSE_DEMO_HASH.encode()):
        raise RuntimeError(
            "L'empreinte figée ne correspond pas au mot de passe de "
            "`community.json`. Regénérer MOT_DE_PASSE_DEMO_HASH."
        )
    return MOT_DE_PASSE_DEMO_HASH


def _date(valeur: str | None) -> date | None:
    return date.fromisoformat(valeur) if valeur else None


async def vider(session: AsyncSession) -> None:
    # AD1 : cette commande efface TOUT le catalogue et tous les comptes. Elle n'a
    # rien à faire sur un service exposé, où ces données sont réelles.
    if get_settings().is_exposed:
        raise SystemExit(
            "Refusé : le jeu de démonstration ne se charge pas en mode exposé."
        )
    # TRUNCATE plutôt que DELETE : plus rapide, et RESTART IDENTITY garantit
    # qu'aucune séquence ne conserve d'état d'une exécution à l'autre.
    await session.execute(
        text(f"TRUNCATE {', '.join(TABLES_A_VIDER)} RESTART IDENTITY CASCADE")
    )


async def charger_reference(session: AsyncSession) -> dict[str, Any]:
    ref = charger("reference.json")

    session.add_all(
        WorkType(
            code=t["code"],
            label=t["label"],
            sort_order=t["sort_order"],
            is_enabled=t["is_enabled"],
        )
        for t in ref["work_types"]
    )
    # Flush ici : `credit_role.applies_to_type` référence `work_type.code`.
    # Sans écriture préalable, SQLAlchemy regroupe les INSERT et la clé
    # étrangère part avant sa cible.
    await session.flush()

    session.add_all(
        CreditRole(
            code=r["code"],
            label=r["label"],
            applies_to_type=r["applies_to_type"],
            sort_order=r["sort_order"],
        )
        for r in ref["credit_roles"]
    )
    session.add_all(
        WorkRelationType(
            code=t["code"], label=t["label"], inverse_code=t["inverse_code"]
        )
        for t in ref["work_relation_types"]
    )
    session.add_all(
        ExternalSource(
            code=s["code"],
            label=s["label"],
            attribution_text=s["attribution_text"],
            is_enabled=s["is_enabled"],
        )
        for s in ref["external_sources"]
    )

    genres: dict[str, uuid.UUID] = {}
    for g in ref["genres"]:
        gid = uid("genre", g["slug"])
        genres[g["slug"]] = gid
        session.add(
            Genre(id=gid, slug=g["slug"], label=g["label"], sort_order=g["sort_order"])
        )
    await session.flush()

    session.add_all(
        GenreMapping(
            id=uid("mapping", f"{m['source_code']}:{m['source_value']}"),
            source_code=m["source_code"],
            source_value=m["source_value"],
            genre_id=genres.get(m["genre_slug"]) if m["genre_slug"] else None,
        )
        for m in ref["genre_mappings"]
    )
    await session.flush()
    return genres


async def charger_personnes(session: AsyncSession) -> dict[str, uuid.UUID]:
    data = charger("persons.json")
    ids: dict[str, uuid.UUID] = {}
    for p in data["persons"]:
        pid = uid("person", p["slug"])
        ids[p["slug"]] = pid
        session.add(
            Person(
                id=pid,
                full_name=p["full_name"],
                full_name_norm=normaliser(p["full_name"]),
                bio=p["bio"],
                birth_date=_date(p["birth_date"]),
                death_date=_date(p["death_date"]),
                # Zéro photo : droit à l'image (CDC §8). Volontairement nul.
                photo_url=None,
                photo_path=None,
                attributes={"slug": p["slug"]},
                created_at=INSTANT,
                updated_at=INSTANT,
            )
        )
    await session.flush()
    return ids


async def charger_oeuvres(
    session: AsyncSession, genres: dict[str, uuid.UUID], personnes: dict[str, uuid.UUID]
) -> dict[str, uuid.UUID]:
    data = charger("works.json")
    ids: dict[str, uuid.UUID] = {}

    for w in data["works"]:
        wid = uid("work", w["slug"])
        ids[w["slug"]] = wid
        attributs = dict(w.get("attributes", {}))
        # La précision de date vit dans les attributs : l'affichage ne doit pas
        # inventer un jour pour un livre dont on ne connaît que l'année.
        attributs["date_precision"] = w["date_precision"]

        session.add(
            Work(
                id=wid,
                slug=w["slug"],
                work_type_code=w["type"],
                title=w["title"],
                title_norm=normaliser(w["title"]),
                original_title=w.get("original_title"),
                release_date=_date(w["release_date"]),
                original_language=w["original_language"],
                synopsis=w["synopsis"],
                runtime_minutes=w.get("runtime_minutes"),
                attributes=attributs,
                is_manual=w["source"] == "manuel",
                created_at=INSTANT,
                updated_at=INSTANT,
            )
        )
    await session.flush()

    for w in data["works"]:
        wid = ids[w["slug"]]
        for slug_genre in w["genres"]:
            session.add(WorkGenre(work_id=wid, genre_id=genres[slug_genre]))
        for c in w["credits"]:
            session.add(
                Credit(
                    id=uid(
                        "credit",
                        f"{w['slug']}:{c['person']}:{c['role']}:{c.get('character', '')}",
                    ),
                    work_id=wid,
                    person_id=personnes[c["person"]],
                    credit_role_code=c["role"],
                    character_name=c.get("character"),
                    display_order=c["order"],
                )
            )
        # Traçabilité de la source : l'attribution est due dès la démo (RG-23).
        session.add(
            ExternalRef(
                id=uid("extref", w["slug"]),
                source_code=w["source"],
                work_id=wid,
                external_id=f"demo:{w['slug']}",
                synced_at=INSTANT,
                payload_hash=hashlib.sha256(w["slug"].encode()).hexdigest(),
                raw_payload=None,
            )
        )
    await session.flush()

    for r in data["relations"]:
        session.add(
            WorkRelation(
                id=uid("relation", f"{r['from']}:{r['to']}:{r['type']}"),
                from_work_id=ids[r["from"]],
                to_work_id=ids[r["to"]],
                relation_type_code=r["type"],
            )
        )
    await session.flush()
    return ids


async def charger_communaute(
    session: AsyncSession, oeuvres: dict[str, uuid.UUID], genres: dict[str, uuid.UUID]
) -> None:
    data = charger("community.json")
    mot_de_passe = _hash_mot_de_passe(data["password_clair"])

    utilisateurs: dict[str, uuid.UUID] = {}
    for u in data["users"]:
        uidx = uid("user", u["slug"])
        utilisateurs[u["slug"]] = uidx
        session.add(
            AppUser(
                id=uidx,
                email=u["email"],
                pseudo=u["pseudo"],
                password_hash=mot_de_passe,
                display_name=u["display_name"],
                bio=u["bio"],
                is_active=True,
                lien_console=u["lien_console"],
                # Lot P : visibilité choisie compte par compte dans le jeu ;
                # tout compte sans mention explicite reste privé (défaut).
                visibilite=u.get("visibilite", "prive"),
                banniere_genre=u.get("banniere_genre"),
                avatar=u.get("avatar"),
                gouts=u.get("gouts", {}),
                # Valeurs par défaut écrites en entier : un test (ou une démo) qui
                # change l'affichage puis revient aux défauts retrouve l'état exact.
                reglages={
                    "echelle": "dix",
                    "mouvement": "systeme",
                    "densite": "confortable",
                    "classement_amis": "auto",
                    # Lot T : thème assorti à la bannière, choisi compte par compte.
                    "theme_profil": u.get("theme_profil", "personae"),
                    # Lot X : ambiance et position de la bande de navigation.
                    "ambiance": "cinema",
                    "position_barre": "haut",
                    "raccourci_recherche": True,
                },
                created_at=INSTANT,
                updated_at=INSTANT,
            )
        )
    await session.flush()

    for f in data["follows"]:
        session.add(
            Follow(
                follower_id=utilisateurs[f["follower"]],
                followee_id=utilisateurs[f["followee"]],
                created_at=INSTANT,
            )
        )

    for r in data["reviews"]:
        instant_avis = datetime.combine(
            date.fromisoformat(r["date"]), datetime.min.time(), tzinfo=UTC
        )
        session.add(
            Review(
                id=uid("review", f"{r['user']}:{r['work']}"),
                user_id=utilisateurs[r["user"]],
                work_id=oeuvres[r["work"]],
                rating=Decimal(str(r["rating"])),
                body=r.get("body"),
                status="publie",
                created_at=instant_avis,
                updated_at=instant_avis,
            )
        )

    for c in data["collection"]:
        consomme = c.get("consumed_at")
        session.add(
            CollectionEntry(
                id=uid("collection", f"{c['user']}:{c['work']}"),
                user_id=utilisateurs[c["user"]],
                work_id=oeuvres[c["work"]],
                status=c["status"],
                is_favorite=c.get("is_favorite", False),
                is_highlight=c.get("is_highlight", False),
                added_at=INSTANT,
                consumed_at=(
                    datetime.combine(
                        date.fromisoformat(consomme), datetime.min.time(), tzinfo=UTC
                    )
                    if consomme
                    else None
                ),
            )
        )

    await session.flush()
    # Lot K : l'historique du jeu qualifie à la date de son dernier geste.
    await session.execute(
        text(
            "INSERT INTO qualification (user_id, work_id, premiere_fois)"
            " SELECT r.user_id, r.work_id, greatest(r.created_at, c.consumed_at)"
            " FROM review r JOIN collection_entry c ON c.user_id = r.user_id"
            " AND c.work_id = r.work_id AND c.status = 'consumed'"
            " WHERE r.status = 'publie'"
        )
    )
    for v in data.get("vitrines", []):
        for position, slug_oeuvre in enumerate(v["works"], start=1):
            session.add(
                Vitrine(
                    user_id=utilisateurs[v["user"]],
                    work_id=oeuvres[slug_oeuvre],
                    position=position,
                    created_at=INSTANT,
                )
            )

    for e in data.get("badges_epingles", []):
        for position, code in enumerate(e["codes"], start=1):
            session.add(
                BadgeEpingle(
                    user_id=utilisateurs[e["user"]], code=code, position=position
                )
            )

    for t in data["themes"]:
        tid = uid("theme", t["slug"])
        session.add(
            Theme(
                id=tid,
                slug=t["slug"],
                label=t["label"],
                description=t["description"],
                is_published=t["is_published"],
                sort_order=t["sort_order"],
            )
        )
        await session.flush()
        for position, slug_oeuvre in enumerate(t["works"]):
            session.add(
                WorkTheme(work_id=oeuvres[slug_oeuvre], theme_id=tid, position=position)
            )
    await session.flush()


async def empreinte(session: AsyncSession) -> str:
    """Empreinte de l'état chargé.

    Deux seeds successifs doivent produire la même empreinte — c'est la preuve
    exigée par la porte V-5. Les colonnes retenues sont celles qui portent du
    sens ; l'ordre est imposé pour que le hachage ne dépende pas du plan
    d'exécution de PostgreSQL.
    """
    morceaux: list[str] = []
    requetes = [
        (
            "work",
            "SELECT id, slug, version, deleted_at, work_type_code, title, release_date, synopsis, ambiance FROM work ORDER BY id",
        ),
        (
            "person",
            "SELECT id, full_name, bio, birth_date, death_date, attributes::text FROM person ORDER BY id",
        ),
        (
            "credit",
            "SELECT id, work_id, person_id, credit_role_code, character_name FROM credit ORDER BY id",
        ),
        (
            "work_genre",
            "SELECT work_id, genre_id FROM work_genre ORDER BY work_id, genre_id",
        ),
        (
            "work_relation",
            "SELECT id, from_work_id, to_work_id, relation_type_code FROM work_relation ORDER BY id",
        ),
        (
            "app_user",
            # Lot P : réglages, goûts et visibilité font partie de l'état. Un test
            # qui les modifie sans les remettre change l'empreinte — c'est voulu.
            "SELECT id, email, pseudo, password_hash, display_name, bio, visibilite,"
            " banniere_genre, is_active, formule, reglages::text, gouts::text, avatar, avatar_version, banniere_version"
            " FROM app_user ORDER BY id",
        ),
        # Lot U : une photo importée par un test et non retirée change l'empreinte.
        (
            "avatar_image",
            "SELECT user_id, empreinte FROM avatar_image ORDER BY user_id",
        ),
        (
            "banniere_image",
            "SELECT user_id, empreinte FROM banniere_image ORDER BY user_id",
        ),
        (
            "review",
            "SELECT id, user_id, work_id, rating, body, status, created_at FROM review ORDER BY id",
        ),
        (
            "collection_entry",
            "SELECT id, user_id, work_id, status, is_favorite, is_highlight, consumed_at FROM collection_entry ORDER BY id",
        ),
        (
            "follow",
            "SELECT follower_id, followee_id FROM follow ORDER BY follower_id, followee_id",
        ),
        (
            "vitrine",
            "SELECT user_id, work_id, position FROM vitrine ORDER BY user_id, position",
        ),
        (
            "qualification",
            "SELECT user_id, work_id, premiere_fois FROM qualification ORDER BY user_id, work_id",
        ),
        (
            "badge_epingle",
            "SELECT user_id, code, position FROM badge_epingle ORDER BY user_id, position",
        ),
        # AD2b : l'ordre, pas les numéros (la console renumérote).
        ("genre", "SELECT id, slug, label FROM genre ORDER BY sort_order, slug"),
        (
            "theme",
            "SELECT id, slug, label, description, is_published FROM theme ORDER BY sort_order, slug",
        ),
        (
            "work_theme",
            "SELECT work_id, theme_id, position FROM work_theme ORDER BY work_id, theme_id",
        ),
    ]
    for nom, requete in requetes:
        lignes = (await session.execute(text(requete))).all()
        morceaux.append(f"{nom}:{len(lignes)}")
        for ligne in lignes:
            morceaux.append("|".join("" if v is None else str(v) for v in ligne))
    return hashlib.sha256("\n".join(morceaux).encode()).hexdigest()


async def refuser_si_travail(session: AsyncSession) -> None:
    """Ne pas effacer ce que Kévin et son associé ont saisi dans la console (AD2) :
    une œuvre ajoutée, corrigée ou jetée se reconnaît à sa source ou à sa version,
    une personne corrigée ou fusionnée à ses attributs ; genres et sélections, eux,
    se comparent au fichier (AD2b)."""
    n = await session.scalar(
        text(
            "SELECT count(*) FROM work w WHERE version > 1 OR EXISTS (SELECT 1 FROM"
            " external_ref e WHERE e.work_id = w.id AND e.external_id LIKE 'console:%')"
        )
    )
    if n:
        raise SystemExit(
            f"Refusé : {n} œuvre(s) ajoutée(s) ou modifiée(s) dans la console seraient"
            " perdues. Pour les effacer quand même : --ecraser"
        )
    importees = await session.scalar(
        text(
            "SELECT count(*) FROM external_ref"
            " WHERE source_code = 'wikidata' AND work_id IS NOT NULL"
        )
    )
    if importees:
        raise SystemExit(
            f"Refusé : {importees} œuvre(s) importée(s) seraient perdues, avec leurs"
            " notes et leurs collections. Pour les effacer quand même : --ecraser"
        )
    personnes = await session.scalar(
        text(
            "SELECT count(*) FROM person"
            " WHERE jsonb_exists_any(attributes, ARRAY['corriges', 'anciens'])"
        )
    )
    genres = (
        await session.execute(
            select(Genre.slug, Genre.label).order_by(Genre.sort_order, Genre.slug)
        )
    ).all()
    themes = (
        await session.execute(
            text(
                "SELECT t.slug, t.label, t.description, t.is_published,"
                " array_remove(array_agg(w.slug ORDER BY p.position), NULL)"
                " FROM theme t LEFT JOIN work_theme p ON p.theme_id = t.id"
                " LEFT JOIN work w ON w.id = p.work_id GROUP BY t.id"
                " ORDER BY t.sort_order, t.slug"
            )
        )
    ).all()

    # L'ordre, pas les numéros : la console renumérote sans rien changer à l'écran.
    def du_fichier(nom: str, cle: str, champs: tuple[str, ...]) -> list[tuple]:
        lignes = sorted(charger(nom)[cle], key=lambda x: (x["sort_order"], x["slug"]))
        return [tuple(x[c] for c in champs) for x in lignes]

    change = [tuple(g) for g in genres] != du_fichier(
        "reference.json", "genres", ("slug", "label")
    ) or [tuple(t) for t in themes] != du_fichier(
        "community.json",
        "themes",
        ("slug", "label", "description", "is_published", "works"),
    )
    # Base vide (premier chargement) : rien à protéger.
    if personnes or (genres and change):
        raise SystemExit(
            "Refusé : personnes, genres ou sélections ne sont plus ceux du jeu. Ils ont"
            " été modifiés dans la console (et seraient perdus), ou le fichier du jeu a"
            " changé depuis le chargement. Pour recharger quand même : --ecraser"
        )


async def executer(afficher_hash: bool, ecraser: bool = False) -> int:
    factory = get_session_factory()
    async with factory() as session:
        if not afficher_hash:
            if not ecraser:
                await refuser_si_travail(session)
            await vider(session)
            genres = await charger_reference(session)
            personnes = await charger_personnes(session)
            oeuvres = await charger_oeuvres(session, genres, personnes)
            await charger_communaute(session, oeuvres, genres)
            await session.commit()

            nb_oeuvres = len((await session.execute(select(Work.id))).all())
            nb_personnes = len((await session.execute(select(Person.id))).all())
            nb_avis = len((await session.execute(select(Review.id))).all())
            nb_relations = len((await session.execute(select(WorkRelation.id))).all())
            print(
                f"Jeu chargé : {nb_oeuvres} œuvres · {nb_personnes} personnes · "
                f"{nb_avis} avis · {nb_relations} relations"
            )

        print(f"empreinte={await empreinte(session)}")
    await get_engine().dispose()
    return 0


def main() -> int:
    parseur = argparse.ArgumentParser(description="Jeu de démonstration Personae")
    parseur.add_argument(
        "--hash",
        action="store_true",
        help="affiche seulement l'empreinte de l'état courant, sans recharger",
    )
    parseur.add_argument(
        "--ecraser",
        action="store_true",
        help="efface aussi ce qui a été saisi ou modifié dans la console",
    )
    arguments = parseur.parse_args()
    return asyncio.run(executer(arguments.hash, arguments.ecraser))


if __name__ == "__main__":
    sys.exit(main())
