"""Tests de bout en bout du front — banc commun de la charte (Playwright).

Prérequis : API sur :8000 (base seedée), Next sur :3001, `proxy_banc.py` sur
:8080. Lancement : `python tests/e2e/parcours.py`. Code de sortie 0 = vert.
Les écritures sont défaites à la fin de chaque scénario : l'empreinte du jeu
de données doit être identique avant et après (vérifiée par le script appelant).
"""

import os
import sys

sys.path.insert(0, os.environ["CHARTE_SCRIPTS"])
from banc_test import Banc  # noqa: E402

URL = os.environ.get("BANC_URL", "http://127.0.0.1:8080/")
XSS = '<img src=x onerror=alert(1)><script>alert(2)</script>'


def attendre(p):
    """Prêt = l'état de chargement a disparu. `networkidle` ne suffit pas : sur
    une navigation côté client, il rend la main avant que la requête parte."""
    p.wait_for_function(
        "() => { const m = document.querySelector('main');"
        " return m && !m.innerText.includes('Chargement en cours'); }"
    )


def texte(p):
    return p.locator("main").inner_text()


def connecter(b, p):
    p.goto(URL + "connexion")
    p.fill('input[type="email"]', "alexandre@example.org")
    p.fill('input[type="password"]', "demo-personae-2026")
    p.click('button[type="submit"]')
    p.wait_for_url(lambda u: "connexion" not in u, timeout=5000)


with Banc(url=URL, sortie="/tmp/banc-captures") as b:
    p = b.page()

    # 1. CSP : nonce par requête, sans eval, appliquée réellement
    r1 = p.goto(URL)
    r2 = p.goto(URL)
    csp1, csp2 = r1.headers["content-security-policy"], r2.headers["content-security-policy"]
    b.check("'nonce-" in csp1 and "'unsafe-eval'" not in csp1, f"CSP stricte {csp1[:80]}")
    b.check(csp1 != csp2, "nonce neuf à chaque requête")
    # load() résout avec les polices réellement chargées : 0 si le fichier manque.
    for famille in ("Playfair Display", "Inter"):
        n = p.evaluate(f"document.fonts.load('16px \"{famille}\"').then(f => f.length)")
        b.check(n > 0, f"police {famille} chargée (depuis l'origine : voir requêtes externes)")
    attendre(p)
    b.check("Personae" in p.content(), "accueil rendu (marqueur)")

    # 2. Le pivot : film -> livre d'origine -> auteur
    p.goto(URL + "oeuvres/blade-runner")
    attendre(p)
    p.get_by_text("Les androïdes rêvent-ils").first.click()
    p.wait_for_url("**/oeuvres/androides-moutons-electriques")
    attendre(p)
    b.check("Philip K. Dick" in texte(p), "fiche livre : auteur affiché")
    p.get_by_role("link", name="Philip K. Dick").first.click()
    p.wait_for_url("**/personnes/**")
    attendre(p)
    b.check("Philip K. Dick" in texte(p), "fiche personne de l'auteur")

    # 3. Écriture en direct : noter, voir la moyenne bouger, retirer, revenir
    connecter(b, p)
    # Un run précédent interrompu a pu laisser la note : on part d'un état propre.
    p.request.delete(URL + "api/works/le-septieme-sceau/avis")
    p.goto(URL + "oeuvres/le-septieme-sceau")
    attendre(p)
    b.check("8,6" in texte(p), "moyenne initiale 8,6")
    p.fill('input[aria-label="Note sur 10"]', "3.5")
    p.fill('textarea[aria-label="Votre avis"]', XSS)
    p.get_by_role("button", name="Enregistrer").click()
    p.get_by_role("button", name="Retirer ma note").wait_for()
    attendre(p)
    b.check("6,9" in texte(p), "moyenne recalculée 6,9 après la note")
    b.check(XSS in texte(p), "avis hostile affiché en texte")
    # Contrôle direct. Banc.injections() renvoie -1 sur une page Next saine
    # (scripts à nonce sous <body>) : bug du banc, signalé au journal du 17/12.
    traces = p.evaluate(
        "document.querySelectorAll('img[src=\"x\"], svg[onload]').length"
        " + [...document.scripts].filter(s => s.text.includes('alert(')).length"
    )
    b.check(traces == 0, f"aucune balise injectée par l'avis ({traces})")
    p.get_by_role("button", name="Retirer ma note").click()
    p.get_by_role("button", name="Enregistrer").wait_for()
    attendre(p)
    b.check("8,6" in texte(p), "moyenne revenue à 8,6 après retrait")
    p.context.close()

    # 4. Socle commun. Largeur 1440 seulement : le front est figé à 1440 px
    #    (choix démo) — le responsive est un lot à part, écart déclaré.
    b.socle(
        routes=[URL + r for r in ["", "explorer", "oeuvres/blade-runner", "connexion", "debats", "quiz"]],
        tailles=[(1440, 900)],
    )
