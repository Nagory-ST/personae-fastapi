"""Lire une entité Wikidata, et décider si c'est bien l'œuvre cherchée.

Sans réseau ni base. Principe : mieux vaut laisser une œuvre « à vérifier » que
d'en importer une autre. Il faut la bonne nature, le bon titre, le bon créateur et
la bonne année, et qu'une seule entité réunisse le tout.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from app.services.recherche import normaliser

LISTE = Path(__file__).parent / "liste_beta.tsv"
EXCLUE = "-"  # dans la colonne `wikidata` : ne pas importer


@dataclass(frozen=True)
class Ligne:
    type: str  # film, serie, book, album
    documentaire: bool
    annee: int | None
    titre: str
    createurs: tuple[str, ...]
    wikidata: str | None


def lire_liste(chemin: Path = LISTE) -> list[Ligne]:
    lignes = []
    with chemin.open(encoding="utf-8", newline="") as f:
        for n, x in enumerate(
            csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE), 2
        ):
            type_, _, _ = x["type"].removeprefix("doc_").partition(" ")
            choisi = (x["wikidata"] or "").strip()
            if type_ not in PROPRIETES or not x["titre"]:
                raise ValueError(f"{chemin.name}, ligne {n} : type ou titre invalide")
            if choisi and choisi != EXCLUE and not re.fullmatch(r"Q\d+", choisi):
                raise ValueError(f"{chemin.name}, ligne {n} : identifiant invalide")
            lignes.append(
                Ligne(
                    type=type_,
                    documentaire=x["type"].startswith("doc_"),
                    annee=int(x["annee"]) if x["annee"] else None,
                    titre=x["titre"],
                    createurs=tuple(c for c in x["createurs"].split(";") if c),
                    wikidata=choisi or None,
                )
            )
    return lignes


# Type → propriétés Wikidata du créateur, dans l'ordre où on les affiche.
PROPRIETES = {
    "film": ("P57",),
    "serie": ("P170", "P57", "P58", "P50"),
    "book": ("P50", "P170"),
    "album": ("P175",),
}

_NON_FILM = ("series", "franchise", "character", "festival", "trilogy", "studio")
_NON_SERIE = (
    *("episode", "season", "film series", "book series", "character", "game"),
    *("manga", "novel", "comic", "web novel"),
)
_NON_LIVRE = (
    *("edition", "translation", "film", "television", "album", "character"),
    *("magazine", "manuscript", "opera", "game", "manga", "anime"),
    *("comic book", "comic strip", "comic series", "comics"),
)
_LIVRE = (
    *("novel", "literary work", "written work", "book", "poem", "poetry", "epic"),
    *("play", "tragedy", "comedy", "drama", "short stor", "essay", "saga"),
    *("treatise", "frame story", "tetralogy", "trilogy", "literary cycle"),
    *("anthology", "fairy tale", "religious text", "diary", "autobiograph"),
)


def nature_convient(type_: str, natures: list[str]) -> bool:
    """``natures`` : libellés anglais de « nature de l'élément »."""

    def une(n: str) -> bool:
        if type_ == "film":
            return "film" in n and not any(x in n for x in _NON_FILM)
        if type_ == "serie":
            return any(
                x in n for x in ("series", "television program", "sitcom", "anime")
            ) and not any(x in n for x in _NON_SERIE)
        if type_ == "album":
            return any(x in n for x in ("album", "mixtape", "extended play"))
        return any(x in n for x in _LIVRE) and not any(x in n for x in _NON_LIVRE)

    return any(une(n.lower()) for n in natures)


# --- Lire une entité -------------------------------------------------------------------


def valeurs(entite: dict, propriete: str) -> list:
    """Valeurs retenues : le rang « préféré » l'emporte, « obsolète » est écarté."""
    lus = [
        x
        for x in entite.get("claims", {}).get(propriete, [])
        if x.get("rank") != "deprecated"
        and x.get("mainsnak", {}).get("snaktype") == "value"
    ]
    preferes = [x for x in lus if x.get("rank") == "preferred"]
    return [x["mainsnak"]["datavalue"]["value"] for x in preferes or lus]


def liens(entite: dict, propriete: str) -> list[str]:
    return list(
        dict.fromkeys(
            v["id"]
            for v in valeurs(entite, propriete)
            if isinstance(v, dict) and "id" in v
        )
    )


def nombre(entite: dict, propriete: str, unite: str | None = None) -> int | None:
    for v in valeurs(entite, propriete):
        if unite and not str(v.get("unit", "")).endswith(f"/{unite}"):
            continue
        try:
            n = round(float(v["amount"]))
        except (KeyError, ValueError, OverflowError):
            continue
        if 1 <= n <= 100_000:
            return n
    return None


def libelle(entite: dict, langues=("fr", "mul", "en")) -> str | None:
    for langue in langues:
        x = entite.get("labels", {}).get(langue)
        if x:
            return texte_net(x["value"], 500)
    return None


def noms(entite: dict) -> set[str]:
    """Tous les noms sous lesquels l'entité est connue, normalisés."""
    bruts = [x["value"] for x in entite.get("labels", {}).values()]
    bruts += [x["value"] for xs in entite.get("aliases", {}).values() for x in xs]
    bruts += [x["text"] for x in valeurs(entite, "P1476")]
    bruts += [
        re.sub(r" \([^)]*\)$", "", x["title"])
        for x in entite.get("sitelinks", {}).values()
    ]
    return {cle(b) for b in bruts} - {""}


def cle(nom: str) -> str:
    """Forme de comparaison : ni accent, ni ponctuation, ni article en tête."""
    # « ø » et « ł » ne se décomposent pas.
    n = normaliser(nom).translate(str.maketrans("øłđ", "old")).replace("&", " and ")
    mots = re.sub(r"[^\w]+", " ", n).split()
    if len(mots) > 1 and mots[0] in ("the", "a", "an", "le", "la", "les", "l", "der"):
        mots = mots[1:]
    return " ".join(mots)


def meme_personne(cherchee: str, connus: set[str]) -> bool:
    """Nom entier, ou même nom de famille et même initiale (« J. Michael »)."""
    c = cle(cherchee).split()
    if not c:
        return False
    for nom in connus:
        n = nom.split()
        if n == c or (
            len(c) > 1 and len(n) > 1 and n[-1] == c[-1] and n[0][0] == c[0][0]
        ):
            return True
    return False


# --- Dates -------------------------------------------------------------------------------


@dataclass(frozen=True)
class DateLue:
    annee: int  # négative avant notre ère : -431 = 431 av. J.-C.
    jour: date | None  # seulement si connue au jour près


def _date(v: dict) -> DateLue | None:
    m = re.match(r"([+-]\d+)-(\d\d)-(\d\d)T", str(v.get("time", "")))
    # 9 = année, 10 = mois, 11 = jour. En dessous (décennie, siècle), la valeur
    # n'est qu'un repère de calcul : l'afficher serait inventer une année.
    if not m or v.get("precision", 0) < 9:
        return None
    annee, mois, j = int(m[1]), int(m[2]), int(m[3])
    if annee == 0:
        return None
    jour = None
    if v["precision"] >= 11 and 1 <= annee <= 2100:
        try:
            jour = date(annee, mois, j)
        except ValueError:
            jour = None
    return DateLue(annee, jour)


def dates(entite: dict, proprietes: tuple[str, ...]) -> list[DateLue]:
    return [d for p in proprietes for v in valeurs(entite, p) if (d := _date(v))]


def premiere(lues: list[DateLue]) -> DateLue | None:
    """La première sortie ; à année égale, la plus précise."""
    if not lues:
        return None
    an = min(d.annee for d in lues)
    memes = [d for d in lues if d.annee == an]
    jours = sorted(d.jour for d in memes if d.jour)
    return DateLue(an, jours[0] if jours else None)


def date_retenue(ligne: Ligne, entite: dict) -> DateLue | None:
    """La première sortie qui concorde avec la liste, sinon rien : l'année de la liste,
    vérifiée à la main, l'emporte sur une date fausse chez Wikidata."""
    lues = dates_oeuvre(entite, ligne.type)
    if ligne.annee is not None:
        lues = [d for d in lues if abs(d.annee - ligne.annee) <= _marge(ligne)]
    return premiere(lues)


def _marge(ligne: Ligne) -> int:
    # Avant 1800, une date de composition est une estimation.
    return 1 if ligne.annee is None or ligne.annee >= 1800 else 60


def dates_oeuvre(entite: dict, type_: str) -> list[DateLue]:
    if type_ == "serie":
        return dates(entite, ("P580",)) or dates(entite, ("P577", "P571"))
    return dates(entite, ("P577",)) or dates(entite, ("P571",))


# --- Décider -----------------------------------------------------------------------------


@dataclass
class Avis:
    qid: str
    sur: bool
    motifs: list[str] = field(default_factory=list)
    # Nombre de critères remplis : sert à classer ce qui reste à vérifier.
    points: int = 0


def juger(
    ligne: Ligne,
    qid: str,
    entite: dict,
    libelles: dict[str, dict],
    par_titre: bool,
) -> Avis:
    """``par_titre`` : trouvée par le titre exact d'un article (redirection comprise)."""
    motifs = []
    natures = [
        libelle(libelles.get(i, {}), ("en", "mul")) or "" for i in liens(entite, "P31")
    ]
    nature = nature_convient(ligne.type, natures)
    if not nature:
        motifs.append("nature : " + (", ".join(filter(None, natures)) or "inconnue"))

    titre = par_titre or cle(ligne.titre) in noms(entite)
    if not titre:
        motifs.append("titre différent")

    createurs = [i for p in PROPRIETES[ligne.type] for i in liens(entite, p)]
    if ligne.createurs:
        createur = any(
            meme_personne(c, noms(libelles.get(i, {})))
            for c in ligne.createurs
            for i in createurs
        )
        if not createur:
            motifs.append("créateur non confirmé")
    else:
        # Œuvre anonyme : un auteur connu en ferait une autre.
        createur = not createurs
        if not createur:
            motifs.append("un auteur est indiqué")

    annees = {d.annee for d in dates_oeuvre(entite, ligne.type)}
    if ligne.annee is None or not annees:
        # Inconnue d'un côté : ne confirme pas, n'infirme pas.
        annee = True
        if ligne.annee is not None and ligne.annee >= 1800:
            motifs.append("année absente de Wikidata")
            annee = False
    else:
        annee = any(abs(a - ligne.annee) <= _marge(ligne) for a in annees)
        if not annee:
            motifs.append(f"année : {min(annees)}")
    points = sum((nature, titre, createur, annee))
    return Avis(qid, points == 4, motifs, points)


# --- Genres ------------------------------------------------------------------------------

_ECRAN = [
    ("science-fiction", ("science fiction", "cyberpunk", "dystopia", "mecha", "space")),
    ("fantasy", ("fantasy", "sword and")),
    ("thriller", ("thriller", "suspense", "mystery")),
    (
        "policier",
        ("crime", "police", "detective", "gangster", "mafia", "heist", "noir"),
    ),
    ("horreur", ("horror", "slasher", "zombie", "vampire")),
    ("romance", ("romance", "romantic", "love story")),
    ("comedie-musicale", ("musical",)),
    ("action", ("action", "superhero", "martial arts", "samurai")),
    ("aventure", ("adventure", "epic film")),
    ("animation", ("animat", "anime")),
    ("guerre", ("war film", "war drama", "anti-war", "war novel", "military")),
    ("historique", ("histor", "period", "biograph", "costume")),
    ("espionnage", ("spy", "espionage")),
    ("western", ("western",)),
    ("documentaire", ("documentary",)),
    ("comedie", ("comedy", "sitcom", "satir", "parody", "comedic")),
    ("drame", ("drama", "coming-of-age", "tragedy", "teen", "soap")),
]
_LIVRES = [
    *(x for x in _ECRAN if x[0] in ("science-fiction", "fantasy", "horreur")),
    *(x for x in _ECRAN if x[0] in ("romance", "historique", "guerre", "aventure")),
    ("policier", ("crime", "detective")),
    ("roman", ("novel", "bildungsroman", "roman")),
    ("theatre", ("play", "tragedy", "theat", "drama")),
    ("poesie", ("poem", "poetry", "epic", "verse", "lyric")),
    ("nouvelles", ("short stor", "tale", "novella", "frame story")),
    ("essai", ("essay", "treatise", "philosoph", "autobiograph", "non-fiction")),
]
_MUSIQUES = [
    ("jazz", ("jazz", "bebop")),
    ("hip-hop", ("hip hop", "hip-hop", "rap", "trap", "grime")),
    ("soul", ("soul", "r&b", "rhythm and blues", "funk", "motown", "gospel")),
    ("reggae", ("reggae", "dancehall")),
    ("rock", ("rock", "punk", "grunge", "metal", "new wave", "britpop", "psychedel")),
    ("electronique", ("electro", "house", "techno", "ambient", "synth", "disco")),
    ("folk", ("folk", "country", "singer-songwriter", "americana")),
    ("pop", ("pop",)),
    ("bande-originale", ("soundtrack", "film score")),
]


def genres(ligne: Ligne, libelles_anglais: list[str]) -> list[str]:
    """Nos genres, d'après les genres et la nature Wikidata. Un mot entier ou son
    début : « rap » ne doit pas reconnaître « therapy »."""
    table = {"book": _LIVRES, "album": _MUSIQUES}.get(ligne.type, _ECRAN)
    bruts = [x.lower() for x in libelles_anglais]
    trouves = [
        slug
        for slug, mots in table
        if any(re.search(rf"\b{re.escape(m)}", b) for m in mots for b in bruts)
    ]
    # C'est la liste qui dit ce qui est un documentaire : Wikidata donne aussi ce
    # genre à des fictions (« Il était une fois en Amérique »).
    trouves = [g for g in trouves if g != "documentaire"]
    return [*(["documentaire"] if ligne.documentaire else []), *trouves][:6]


# --- Textes ------------------------------------------------------------------------------

RESUME_MAX = 1500


def texte_net(v: str, longueur: int) -> str | None:
    """Une ligne, sans caractère de contrôle ni invisible, venu d'une source tierce."""
    propre = "".join(
        " " if c.isspace() else c
        for c in unicodedata.normalize("NFC", v)
        if c.isspace() or unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Co", "Cn")
    )
    return " ".join(propre.split())[:longueur].strip() or None


def resume_net(texte: str | None) -> tuple[str | None, bool]:
    """(texte, raccourci ?). Coupé à la fin d'une phrase, paragraphes gardés."""
    paragraphes, retouche = [], False
    for p in (texte or "").split("\n"):
        net = texte_net(p, 20_000)
        if net:
            # Restes de prononciations et de renvois que l'API vide de leur contenu.
            propre = re.sub(r"\s*[(\[][\s,;:/]*[)\]]", "", net)
            retouche |= propre != net
            paragraphes.append(propre)
    complet = "\n\n".join(paragraphes)
    if len(complet) < 40:
        return None, False
    if len(complet) <= RESUME_MAX:
        return complet, retouche
    debut = complet[:RESUME_MAX]
    fin = max(debut.rfind(x) for x in (". ", ".\n", "! ", "? ", "… "))
    if fin < RESUME_MAX // 3:
        return debut.rsplit(" ", 1)[0] + "…", True
    return debut[: fin + 1], True
