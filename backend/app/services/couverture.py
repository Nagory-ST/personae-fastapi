"""Ce qu'il faut pour dessiner la couverture d'une œuvre, à un seul endroit.

L'ambiance est une image de ``medias/ambiances/`` (docs/VISUELS.md). Dans l'ordre :
le choix fait dans la console, la table ``ambiances.tsv``, puis le type et les genres.
Tirage d'après l'adresse de la fiche : même œuvre, même image, sur toutes les bases.
"""

from __future__ import annotations

import uuid
import zlib
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Credit, Genre, Person, Work, WorkGenre
from app.schemas.common import CouvertureOut

LUMIERES = 3
AMBIANCES = {
    "arbre": "Arbre",
    "avions": "Avions",
    "balance": "Balance",
    "baleine": "Baleine",
    "barbeles": "Barbelés",
    "batterie": "Batterie",
    "carte": "Relevé de carte",
    "cassette": "Cassette",
    "champ": "Ferme et champ",
    "chapeau": "Chapeau et costume",
    "chateau": "Château",
    "clavier": "Clavier électronique",
    "couronne": "Couronne",
    "desert": "Désert",
    "echecs": "Échecs",
    "ecran": "Écran",
    "electrique": "Guitare électrique",
    "empreinte": "Loupe et empreinte",
    "epees": "Épées",
    "fiole": "Fiole",
    "fleurs": "Fleurs",
    "foret": "Forêt",
    "guitare": "Guitare",
    "horizon": "Horizon sur la mer",
    "horloge": "Horloge",
    "hotel": "Hôtel sous la neige",
    "lettre": "Lettre",
    "maison": "Maison isolée",
    "masques": "Masques",
    "micro": "Micro",
    "montagnes": "Montagnes",
    "moulin": "Moulin",
    "oeil": "Œil",
    "oiseaux": "Oiseaux",
    "phare": "Phare",
    "piano": "Piano",
    "platine": "Platine",
    "pluie": "Ville sous la pluie",
    "pouls": "Cœur et pouls",
    "prison": "Prison",
    "projecteur": "Projecteur",
    "radio": "Radio",
    "rouages": "Rouages",
    "route": "Route",
    "salle": "Salle de classe",
    "station": "Station spatiale",
    "tambours": "Tambours",
    "tasse": "Tasse",
    "temple": "Temple",
    "theatre": "Scène de théâtre",
    "train": "Train",
    "trompette": "Trompette",
    "verre": "Verre",
    "villa": "Villa et escalier",
    "ville": "Ville",
    "voilier": "Voilier",
    "volcan": "Volcan",
}

# Du plus parlant au plus vague : « drame » et « roman » ne servent que faute de mieux.
_PAR_GENRE = {
    "documentaire": "horizon carte projecteur",
    "bande-originale": "piano clavier",
    "western": "desert route",
    "guerre": "barbeles avions epees",
    "espionnage": "echecs oeil",
    "science-fiction": "station rouages ecran",
    "fantasy": "chateau foret montagnes",
    "horreur": "maison foret hotel",
    "policier": "ville empreinte pluie",
    "thriller": "pluie oeil route",
    "comedie-musicale": "theatre piano",
    "aventure": "voilier montagnes desert",
    "historique": "chateau temple epees",
    "romance": "lettre fleurs tasse",
    "action": "ville route volcan",
    "animation": "oiseaux arbre moulin",
    "comedie": "tasse verre masques",
    "poesie": "fleurs oiseaux arbre",
    "theatre": "masques theatre",
    "essai": "balance horloge",
    "nouvelles": "lettre champ",
    "drame": "theatre horizon maison",
    "roman": "lettre train phare",
}
_PAR_MUSIQUE = {
    "bande-originale": "piano clavier",
    "jazz": "trompette piano",
    "reggae": "tambours radio",
    "electronique": "clavier",
    "hip-hop": "platine radio cassette micro",
    "soul": "micro platine piano",
    "folk": "guitare",
    "rock": "electrique batterie",
    "pop": "micro clavier cassette",
}
_PAR_TYPE = {
    "film": "horizon projecteur",
    "serie": "ecran ville",
    "book": "lettre phare",
    "album": "platine cassette",
}


def _lire_table() -> dict[str, str]:
    chemin = Path(__file__).with_name("ambiances.tsv")
    lignes = chemin.read_text(encoding="utf-8").splitlines()[1:]
    return dict(x.split("\t") for x in lignes)


TABLE = _lire_table()


def ambiance(slug: str, type_: str, genres: Iterable[str], choix: str | None) -> str:
    """« desert-2 » : l'ambiance et sa lumière."""
    tirage = zlib.crc32(slug.encode())
    nom = choix if choix in AMBIANCES else TABLE.get(slug)
    if nom not in AMBIANCES:
        genres = set(genres)
        table = _PAR_MUSIQUE if type_ == "album" else _PAR_GENRE
        possibles = next(
            (v for g, v in table.items() if g in genres),
            _PAR_TYPE.get(type_, "horizon"),
        ).split()
        nom = possibles[tirage // LUMIERES % len(possibles)]
    return f"{nom}-{tirage % LUMIERES + 1}"


async def couvertures(
    session: AsyncSession, oeuvres: list[Work]
) -> tuple[dict[uuid.UUID, CouvertureOut], dict[uuid.UUID, str]]:
    """(couvertures, premier genre), en deux requêtes quelle que soit la liste."""
    ids = [o.id for o in oeuvres]
    genres: dict[uuid.UUID, list[str]] = defaultdict(list)
    for work_id, slug in await session.execute(
        select(WorkGenre.work_id, Genre.slug)
        .join(Genre, Genre.id == WorkGenre.genre_id)
        .where(WorkGenre.work_id.in_(ids))
        .order_by(Genre.sort_order, Genre.slug)
    ):
        genres[work_id].append(slug)
    createurs = dict(
        (
            await session.execute(
                select(Credit.work_id, Person.full_name)
                .join(Person, Person.id == Credit.person_id)
                .where(Credit.work_id.in_(ids), Credit.credit_role_code != "acteur")
                .distinct(Credit.work_id)
                .order_by(Credit.work_id, Credit.display_order, Credit.id)
            )
        ).all()
    )
    return {
        o.id: CouvertureOut(
            ambiance=ambiance(o.slug, o.work_type_code, genres[o.id], o.ambiance),
            createur=createurs.get(o.id),
            annee=str(o.release_date.year) if o.release_date else o.date_libelle,
            documentaire="documentaire" in genres[o.id],
        )
        for o in oeuvres
    }, {i: g[0] for i, g in genres.items() if g}
