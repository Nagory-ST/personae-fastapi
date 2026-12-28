#!/usr/bin/env python3
"""Contrôle de contraste WCAG 2.1 sur les tokens réels.

Ce script LIT ``design/tokens.css`` : il ne contient aucune couleur en dur.
Changer une couleur dans les tokens et casser l'accessibilité fait échouer ce
contrôle — c'est ce qui transforme une exigence écrite dans un document en
garde-fou exécutable.

Sortie : 0 si toutes les paires passent, 1 sinon. Intégré à la CI.

Usage :  python scripts/check_contrast.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

TOKENS = Path(__file__).resolve().parent.parent / "design" / "tokens.css"

# Paires (premier plan, fond, usage, seuil) à vérifier.
# Le seuil 4.5 est celui du texte normal ; 3.0 celui du texte large et des
# éléments non textuels porteurs d'information.
PAIRES = [
    ("--color-text", "--color-bg", "texte courant sur fond", 4.5),
    ("--color-text", "--color-surface", "texte courant sur surface", 4.5),
    ("--color-text-secondary", "--color-bg", "métadonnées sur fond", 4.5),
    ("--color-text-secondary", "--color-surface", "métadonnées sur surface", 4.5),
    ("--color-text-accent", "--color-bg", "accent sur fond", 4.5),
    ("--color-text-accent", "--color-surface", "accent sur surface", 4.5),
    ("--color-text-soft", "--color-bg", "texte adouci sur fond", 4.5),
    ("--color-success", "--color-bg", "succès sur fond", 4.5),
    ("--color-danger", "--color-bg", "erreur sur fond", 4.5),
    ("--color-warning", "--color-bg", "avertissement sur fond", 4.5),
    ("--btn-fg-primary", "--btn-bg-primary", "texte de bouton primaire", 4.5),
    ("--badge-bronze", "--color-bg", "badge bronze sur fond", 4.5),
    ("--badge-argent", "--color-bg", "badge argent sur fond", 4.5),
    ("--badge-or", "--color-bg", "badge or sur fond", 4.5),
    ("--badge-bronze", "--color-surface", "badge bronze sur surface", 4.5),
    ("--badge-argent", "--color-surface", "badge argent sur surface", 4.5),
    ("--badge-or", "--color-surface", "badge or sur surface", 4.5),
    ("--badge-platine", "--color-bg", "badge platine sur fond", 4.5),
    ("--badge-platine", "--color-surface", "badge platine sur surface", 4.5),
    ("--color-text-secondary", "--bande-fond", "lien de la bande", 4.5),
    ("--color-accent", "--bande-fond", "lien actif de la bande", 4.5),
    ("--color-text", "--bande-fond", "lien survolé de la bande", 4.5),
    # Lot Y : domaine choisi dans Explorer (texte nuit sur cuivre).
    ("--color-bg", "--color-accent", "domaine choisi (Explorer)", 4.5),
    # Lot Z : « Modifications non enregistrées » et « ✓ choisie » en cuivre, sur la
    # carte (mesuré sur la surface pleine, plus claire que le verre posé sur le fond).
    ("--color-text-accent", "--color-surface", "signal « modifié » des réglages", 4.5),
    ("--graphique-barre", "--color-bg", "barre de l'histogramme des décennies", 3.0),
    ("--color-accent", "--color-bg", "barre choisie de l'histogramme", 3.0),
    # Thème de profil : le lien actif prend l'encre du genre de la bannière.
    ("--genre-bande-originale-encre", "--bande-fond", "lien actif de la bande, thème bande-originale", 4.5),
    ("--genre-defaut-encre", "--bande-fond", "lien actif de la bande, thème defaut", 4.5),
    ("--genre-documentaire-encre", "--bande-fond", "lien actif de la bande, thème documentaire", 4.5),
    ("--genre-drame-encre", "--bande-fond", "lien actif de la bande, thème drame", 4.5),
    ("--genre-fantasy-encre", "--bande-fond", "lien actif de la bande, thème fantasy", 4.5),
    ("--genre-horreur-encre", "--bande-fond", "lien actif de la bande, thème horreur", 4.5),
    ("--genre-jazz-encre", "--bande-fond", "lien actif de la bande, thème jazz", 4.5),
    ("--genre-policier-encre", "--bande-fond", "lien actif de la bande, thème policier", 4.5),
    ("--genre-romance-encre", "--bande-fond", "lien actif de la bande, thème romance", 4.5),
    ("--genre-science-fiction-encre", "--bande-fond", "lien actif de la bande, thème science-fiction", 4.5),
    ("--genre-thriller-encre", "--bande-fond", "lien actif de la bande, thème thriller", 4.5),
    ("--color-text", "--pochette-fond", "sous-menu musique", 4.5),
    ("--color-text-secondary", "--pochette-fond", "numéros du sous-menu musique", 4.5),
    ("--encre-papier", "--papier", "ticket et sommaire", 4.5),
    ("--encre-papier", "--papier-survol", "ligne survolée du ticket", 4.5),
    ("--encre-papier-douce", "--papier", "mentions du ticket et chapitres", 4.5),
    ("--genre-science-fiction-encre", "--genre-science-fiction-fond", "encre science-fiction sur couverture", 4.5),
    ("--color-text", "--genre-science-fiction-fond", "titre sur couverture science-fiction", 4.5),
    ("--genre-fantasy-encre", "--genre-fantasy-fond", "encre fantasy sur couverture", 4.5),
    ("--color-text", "--genre-fantasy-fond", "titre sur couverture fantasy", 4.5),
    ("--genre-drame-encre", "--genre-drame-fond", "encre drame sur couverture", 4.5),
    ("--color-text", "--genre-drame-fond", "titre sur couverture drame", 4.5),
    ("--genre-thriller-encre", "--genre-thriller-fond", "encre thriller sur couverture", 4.5),
    ("--color-text", "--genre-thriller-fond", "titre sur couverture thriller", 4.5),
    ("--genre-policier-encre", "--genre-policier-fond", "encre policier sur couverture", 4.5),
    ("--color-text", "--genre-policier-fond", "titre sur couverture policier", 4.5),
    ("--genre-horreur-encre", "--genre-horreur-fond", "encre horreur sur couverture", 4.5),
    ("--color-text", "--genre-horreur-fond", "titre sur couverture horreur", 4.5),
    ("--genre-romance-encre", "--genre-romance-fond", "encre romance sur couverture", 4.5),
    ("--color-text", "--genre-romance-fond", "titre sur couverture romance", 4.5),
    ("--genre-documentaire-encre", "--genre-documentaire-fond", "encre documentaire sur couverture", 4.5),
    ("--color-text", "--genre-documentaire-fond", "titre sur couverture documentaire", 4.5),
    ("--genre-bande-originale-encre", "--genre-bande-originale-fond", "encre bande-originale sur couverture", 4.5),
    ("--color-text", "--genre-bande-originale-fond", "titre sur couverture bande-originale", 4.5),
    ("--genre-jazz-encre", "--genre-jazz-fond", "encre jazz sur couverture", 4.5),
    ("--color-text", "--genre-jazz-fond", "titre sur couverture jazz", 4.5),
    ("--genre-defaut-encre", "--genre-defaut-fond", "encre defaut sur couverture", 4.5),
    ("--color-text", "--genre-defaut-fond", "titre sur couverture defaut", 4.5),
]


def charger_tokens(chemin: Path) -> dict[str, str]:
    """Extrait les variables CSS et résout les `var(--x)` en chaîne."""
    texte = chemin.read_text(encoding="utf-8")
    brut = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", texte))
    brut = {k: v.strip() for k, v in brut.items()}

    resolus: dict[str, str] = {}
    for cle in brut:
        valeur = brut[cle]
        # Suit la chaîne d'alias jusqu'au bout : un token composant pointe un
        # token sémantique qui pointe un token global. La garde porte sur les
        # références DÉJÀ traversées, pas sur la clé de départ — sinon la
        # résolution s'arrête au premier saut et la paire est silencieusement
        # déclarée « non calculable », ce qui vaut un faux OK.
        vus: set[str] = set()
        while valeur.startswith("var("):
            ref = valeur[4:].split(")")[0].strip()
            if ref not in brut or ref in vus:
                break
            vus.add(ref)
            valeur = brut[ref]
        resolus[cle] = valeur
    return resolus


def vers_rgb(valeur: str) -> tuple[float, float, float] | None:
    """Convertit `#rrggbb` en composantes 0-1. Ignore rgba() (semi-transparent).

    Une couleur semi-transparente n'a pas de contraste calculable sans
    connaître ce qu'il y a dessous : on ne l'évalue pas plutôt que de
    produire un chiffre faux.
    """
    valeur = valeur.strip()
    if m := re.fullmatch(r"#([0-9a-fA-F]{6})", valeur):
        h = m.group(1)
        return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]
    return None


def luminance(rgb: tuple[float, float, float]) -> float:
    def canal(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (canal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float | None:
    ra, rb = vers_rgb(a), vers_rgb(b)
    if ra is None or rb is None:
        return None
    la, lb = luminance(ra), luminance(rb)
    haut, bas = max(la, lb), min(la, lb)
    return (haut + 0.05) / (bas + 0.05)


GENRES = [
    "science-fiction", "fantasy", "drame", "thriller", "policier", "horreur", "romance",
    "documentaire", "bande-originale", "jazz", "defaut",
]
TEXTES_SUR_HALO = [
    ("--color-text", "texte"),
    ("--color-text-secondary", "métadonnées"),
    ("--color-text-accent", "accent"),
]


def melange(a: str, b: str, part_a: float) -> str:
    """Équivalent de `color-mix(in srgb, a part_a, b)`, en hexadécimal."""
    ra, rb = vers_rgb(a), vers_rgb(b)
    assert ra is not None and rb is not None
    canaux = (round((x * part_a + y * (1 - part_a)) * 255) for x, y in zip(ra, rb))
    return "#" + "".join(f"{c:02x}" for c in canaux)


def paires_halo(tokens: dict[str, str]) -> list[tuple[str, str, str, float]]:
    """Fond le plus clair que produit le halo de chaque genre, et les textes posés dessus."""
    force = float(tokens["--halo-force"].rstrip("%")) / 100
    paires = []
    for genre in GENRES:
        fond = melange(tokens[f"--genre-{genre}-fond"], tokens["--color-bg"], force)
        for texte, nom in TEXTES_SUR_HALO:
            paires.append((tokens[texte], fond, f"{nom} sur halo {genre}", 4.5))
    return paires


def paires_theme(tokens: dict[str, str]) -> list[tuple[str, str, str, float]]:
    """Lot T : thème de profil assorti à la bannière. L'encre du genre devient
    la couleur d'accent (chiffres, titres, liens) : elle doit se lire sur le
    fond, sur la surface et sur le halo le plus clair de son genre."""
    force = float(tokens["--halo-force"].rstrip("%")) / 100
    fondu = float(tokens["--fondu-force"].rstrip("%")) / 100
    # Invariant promis dans globals.css : le fondu reste sous le halo.
    assert fondu <= force, "--fondu-force doit rester ≤ --halo-force"
    paires = []
    for genre in GENRES:
        encre = tokens[f"--genre-{genre}-encre"]
        haut = melange(tokens[f"--genre-{genre}-fond"], tokens["--color-bg"], fondu)
        for texte, nom in TEXTES_SUR_HALO + [(f"--genre-{genre}-encre", "encre")]:
            paires.append((tokens[texte], haut, f"{nom} sur fondu {genre}", 4.5))
        halo = melange(tokens[f"--genre-{genre}-fond"], tokens["--color-bg"], force)
        for fond, nom in ((tokens["--color-bg"], "fond"), (tokens["--color-surface"], "surface"), (halo, "halo")):
            paires.append((encre, fond, f"thème {genre} sur {nom}", 4.5))
    return paires


CONSOLE = Path(__file__).resolve().parent.parent / "admin/src/app/globals.css"
PAIRES_CONSOLE = [
    ("--texte", "--fond", "texte", 4.5),
    ("--texte", "--accent-pale", "alerte", 4.5),
    ("--texte-doux", "--fond", "texte doux", 4.5),
    ("--texte-doux", "--surface", "en-tête de tableau", 4.5),
    ("--accent", "--fond", "lien", 4.5),
    ("--accent-texte", "--accent", "bouton", 4.5),
    ("--danger", "--fond", "erreur", 4.5),
    ("--danger", "--surface", "échec au journal", 4.5),
    ("--dev", "--fond", "mode", 4.5),
    ("--nuit-texte", "--nuit", "navigation", 4.5),
    ("--nuit-doux", "--nuit", "navigation, texte doux", 4.5),
    ("--nuit", "--cuivre", "page courante", 4.5),
    ("--cuivre", "--nuit", "rôle", 4.5),
    ("--trait-champ", "--fond", "contour des champs", 3.0),
    ("--trait-champ", "--champ", "contour des champs (dedans)", 3.0),
]


def paires_console() -> list[tuple[str, str, str, float]]:
    """Lot AD1 : la console a son propre thème, clair."""
    c = charger_tokens(CONSOLE)
    return [(c[a], c[b], f"console : {u}", s) for a, b, u, s in PAIRES_CONSOLE]


def paires_images(tokens: dict[str, str]) -> list[tuple[str, str, str, float]]:
    """Texte posé sur une image d'ambiance (lot V1) : lu dans les CSS, quelle que
    soit l'image derrière : le voile est mesuré sur du BLANC, le pire point possible."""
    racine = TOKENS.parent.parent / "frontend" / "src"
    css = (racine / "components" / "jaquette.css").read_text(encoding="utf-8")
    encre = re.search(r"--jq-encre: (#\w{6})", css)[1]
    nuit = "#" + "".join(
        f"{int(x):02x}" for x in re.search(r"--jq-nuit: ([\d, ]+);", css)[1].split(",")
    )
    bas = float(re.search(r"([\d.]+)\) var\(--fin\)", css)[1])
    une = (racine / "app" / "globals.css").read_text(encoding="utf-8")
    alpha = int(re.search(r"var\(--color-bg\) (\d+)%, transparent\) \d+px", une)[1])
    fond = melange(tokens["--color-bg"], "#ffffff", alpha / 100)
    return [(encre, melange(nuit, "#ffffff", bas), "titre d'une couverture, image blanche", 4.5)] + [
        (c, fond, f"une de l'Accueil, {c}", 4.5)
        for c in ("--color-text", "--color-text-secondary", "--color-text-accent")
    ]


def main() -> int:
    if not TOKENS.exists():
        print(f"ECHEC : {TOKENS} introuvable.", file=sys.stderr)
        return 1

    tokens = charger_tokens(TOKENS)
    echecs, ignores = [], []

    print(f"Contraste WCAG 2.1 — source : {TOKENS.name}\n")
    print(f"{'usage':<34} {'ratio':>7}  {'seuil':>6}  verdict")
    print("-" * 62)

    calculees = [(fg, bg, u, s) for fg, bg, u, s in paires_halo(tokens) + paires_theme(tokens) + paires_images(tokens) + paires_console()]
    for fg_nom, bg_nom, usage, seuil in PAIRES + calculees:
        fg = tokens.get(fg_nom, fg_nom if fg_nom.startswith("#") else None)
        bg = tokens.get(bg_nom, bg_nom if bg_nom.startswith("#") else None)
        if fg is None or bg is None:
            echecs.append(f"{usage} : token introuvable ({fg_nom} ou {bg_nom})")
            print(f"{usage:<34} {'?':>7}  {seuil:>6}  TOKEN INTROUVABLE")
            continue

        r = ratio(fg, bg)
        if r is None:
            ignores.append(usage)
            print(f"{usage:<34} {'-':>7}  {seuil:>6}  non calculable (transparence)")
            continue

        ok = r >= seuil
        note = "AAA" if r >= 7 else ("AA" if r >= 4.5 else "")
        print(f"{usage:<34} {r:>7.2f}  {seuil:>6}  {'OK ' + note if ok else 'ECHEC'}")
        if not ok:
            echecs.append(f"{usage} : {r:.2f} < {seuil} ({fg} sur {bg})")

    print()
    if ignores:
        print(f"({len(ignores)} paire(s) non calculable(s) : couleur semi-transparente)")
    if echecs:
        print(f"ECHEC — {len(echecs)} paire(s) sous le seuil :", file=sys.stderr)
        for e in echecs:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"OK — {len(PAIRES) + len(calculees) - len(ignores)} paires vérifiées, toutes conformes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
