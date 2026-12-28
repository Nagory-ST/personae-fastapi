"""Parcours sur un catalogue importé (lot F1). Suppose l'import déjà passé sur la base
servie, et le banc démarré ; mêmes prérequis que `parcours.py`. N'écrit rien."""

import json
import os
import sys
import urllib.request

sys.path.insert(0, os.environ["CHARTE_SCRIPTS"])
from banc_test import Banc  # noqa: E402

URL = "http://127.0.0.1:8080/"


def lire(chemin):
    with urllib.request.urlopen(f"{URL}api/{chemin}") as r:  # noqa: S310
        return json.load(r)


def oeuvres(**f):
    q = "&".join(f"{k}={v}" for k, v in f.items())
    return lire(f"works?limite=100&{q}")["items"]


with Banc(url=URL, sortie="/tmp/banc-captures-import") as b:
    p = b.page()
    total = lire("works?limite=1")["total"]
    b.check(total > 400, f"catalogue importé ({total} œuvres)")

    # 1. Explorer : tout le catalogue est atteignable
    p.goto(URL + "explorer")
    cartes = p.locator("main a[href^='/oeuvres/']")
    p.get_by_text(f"{total} œuvres au catalogue").first.wait_for()
    p.get_by_role("button", name=f"Voir d’autres œuvres (48 sur {total})").click()
    p.get_by_role("button", name=f"Voir d’autres œuvres (96 sur {total})").wait_for()
    liens = [x.get_attribute("href") for x in cartes.all()]
    b.check(len(set(liens)) == 96, "suite ajoutée, sans double")

    # 2. Une fiche : résumé, article cité, licence
    fr = next(o for o in oeuvres(type="film") if (d := lire(f"works/{o['slug']}"))["resume"] and d["resume"]["langue"] == "fr")
    p.goto(URL + "oeuvres/" + fr["slug"])
    p.get_by_role("heading", level=1).wait_for()
    b.check(p.get_by_role("link", name="de Wikipédia").get_attribute("href").startswith("https://fr.wikipedia.org/"), "l'article est cité")
    b.check("creativecommons.org/licenses/by-sa/4.0" in p.get_by_role("link", name="CC BY-SA 4.0").get_attribute("href"), "la licence est citée")
    b.check("Wikidata" in p.locator("header").last.inner_text() or p.get_by_role("link", name="Wikidata").count() > 0, "Wikidata cité comme source")

    # 3. Résumé en anglais annoncé, date antique
    en = next(o for t in ("film", "book", "album", "serie") for o in oeuvres(type=t) if (d := lire(f"works/{o['slug']}"))["resume"] and d["resume"]["langue"] == "en")
    p.goto(URL + "oeuvres/" + en["slug"])
    p.get_by_text("(en anglais)").wait_for()
    b.check(p.locator("p[lang=en]").count() == 1, "résumé anglais : langue annoncée au lecteur d'écran")
    antique = next(o for o in oeuvres(type="book") if o["date_libelle"])
    p.goto(URL + "oeuvres/" + antique["slug"])
    p.get_by_text(antique["date_libelle"]).first.wait_for()
    b.check(True, f"date avant notre ère : {antique['date_libelle']}")

    # 4. Largeurs
    for largeur in (1440, 390):
        p.set_viewport_size({"width": largeur, "height": 900})
        for chemin in ("explorer", "oeuvres/" + fr["slug"], "oeuvres/" + antique["slug"]):
            p.goto(URL + chemin)
            p.wait_for_timeout(600)
            b.check(p.evaluate("document.documentElement.scrollWidth") <= largeur, f"aucun débordement : {chemin[:20]} à {largeur}")
            p.screenshot(path=f"/tmp/banc-captures-import/{chemin.split('/')[0]}-{chemin.split('/')[-1][:12]}-{largeur}.png")
    b.check(not [e for e in b.erreurs if "Failed to load" not in e], "aucune erreur JavaScript")
