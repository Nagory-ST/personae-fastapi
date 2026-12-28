"""Tests de bout en bout du front — banc commun de la charte (Playwright).

Prérequis : API sur :8000 (base seedée), Next sur :3001, `proxy_banc.py` sur
:8080. Lancement : `python tests/e2e/parcours.py`. Code de sortie 0 = vert.
Les écritures sont défaites à la fin de chaque scénario : l'empreinte du jeu
de données doit être identique avant et après (vérifiée par le script appelant).
"""

import os
import re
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
    # Lot R : le retrait se défait depuis la confirmation.
    p.get_by_role("status").get_by_role("button", name="Annuler").click()
    p.get_by_role("button", name="Retirer ma note").wait_for()
    attendre(p)
    b.check("6,9" in texte(p), "« Annuler » remet la note retirée (6,9)")
    p.get_by_role("button", name="Retirer ma note").click()
    p.get_by_role("button", name="Enregistrer").wait_for()
    attendre(p)
    b.check("8,6" in texte(p), "état propre : 8,6")

    # 3 bis. Statut de collection défait par « Annuler »
    p.request.delete(URL + "api/works/le-septieme-sceau/collection")
    p.reload()
    attendre(p)
    p.get_by_role("button", name="À voir").click()
    p.get_by_role("status").get_by_text("ajouté à ma collection").wait_for()
    # La fiche se recharge après l'annonce : on attend l'état, on ne le lit pas au vol.
    p.get_by_role("button", name="À voir — sélectionné").wait_for()
    b.check(True, "statut posé")
    p.get_by_role("status").get_by_role("button", name="Annuler").click()
    p.get_by_text("Choisir un statut pour ajouter à ma collection.").wait_for()
    etat = p.request.get(URL + "api/works/le-septieme-sceau").json()["mon_statut_collection"]
    b.check(etat is None, f"« Annuler » retire l'œuvre ajoutée par erreur ({etat})")

    # 3 ter. Retirer une œuvre vue, coup de cœur, puis « Annuler » : elle revient
    # À L'IDENTIQUE (date de visionnage et coups de cœur), pas en entrée neuve.
    def entree(slug):
        for e in p.request.get(URL + "api/collection").json()["items"]:
            if e["work"]["slug"] == slug:
                return {k: e[k] for k in ("id", "statut", "is_favorite", "is_highlight", "consumed_at")}
        return None

    origine = entree("whiplash")
    b.check(origine and origine["is_highlight"] and origine["consumed_at"], f"témoin whiplash {origine}")
    p.goto(URL + "oeuvres/whiplash")
    attendre(p)
    p.get_by_role("button", name="Vu — sélectionné").click()
    p.get_by_role("status").get_by_text("retiré de ma collection").wait_for()
    b.check(entree("whiplash") is None, "retirée")
    p.get_by_role("status").get_by_role("button", name="Annuler").click()
    p.get_by_role("button", name="Vu — sélectionné").wait_for()
    b.check(entree("whiplash") == origine, f"restaurée à l'identique {entree('whiplash')}")

    # 5. Lot R — retours du 17/12, par navigation réelle (piste de retour)
    p.goto(URL)
    attendre(p)
    # Lot Y : la une change à chaque visite ; les cartes « Pour vous » gardent le type en clair.
    metas = p.locator("section", has=p.get_by_role("heading", name="Pour vous", exact=True)).locator("a.carte-oeuvre").all_inner_texts()
    b.check(metas and all(re.search(r"(Film|Série|Livre|Musique) · \d{4}", m) for m in metas), "carte : type écrit en toutes lettres")
    b.check("Sources du catalogue" in texte(p) and "Open Library" in texte(p), "pied : sources")
    p.locator("a[href='/oeuvres/dune-livre']").first.click()
    p.wait_for_url("**/oeuvres/dune-livre")
    attendre(p)
    titres = p.locator("main h2").all_inner_texts()
    b.check("Auteur" in titres and "Distribution" not in titres, f"livre : section « Auteur » {titres}")
    b.check(p.title().startswith("Dune"), f"titre d'onglet {p.title()}")
    retour = p.get_by_role("link", name="Retour à Accueil")
    b.check(retour.count() == 1, "retour contextuel annonce sa destination")
    # Histogramme cliquable : la tranche 8 ne garde que les avis 8,x
    p.locator("button[aria-label*='entre 8 et 9']").click()
    p.get_by_text("Voir tous les avis").wait_for()
    notes = p.locator("#avis li .font-display").all_inner_texts()
    b.check(notes and all(n.startswith("8,") for n in notes), f"filtre tranche 8 : {notes}")
    p.get_by_text("Voir tous les avis").click()
    # Lien de genre -> exploration déjà filtrée
    p.get_by_role("link", name="Science-fiction").first.click()
    p.wait_for_url("**/explorer?genre=science-fiction")
    attendre(p)
    p.get_by_text("correspondant à ces filtres").wait_for()
    b.check(
        p.get_by_role("button", name="Science-fiction", pressed=True).count() == 1,
        "explorer : genre du lien appliqué",
    )
    # Retour arrière du NAVIGATEUR : la piste doit dépiler, sinon la fiche
    # annoncerait « Retour à Explorer » (la page qu'on vient de quitter).
    p.go_back()
    p.wait_for_url("**/oeuvres/dune-livre")
    attendre(p)
    retour = p.get_by_role("link", name="Retour à Accueil")
    retour.wait_for()
    retour.click()
    p.wait_for_url(URL)
    b.check(True, "retour à l'accueil, sans quitter le site")

    # 5 bis. Filtre changé SUR Explorer, puis fiche : le retour ramène aux
    # filtres en cours (défaut 2 de l'audit du lot R).
    p.goto(URL + "explorer")
    attendre(p)
    p.get_by_role("button", name="Thriller").click()
    p.get_by_text("correspondant à ces filtres").wait_for()
    p.locator("main a[href^='/oeuvres/']").first.click()
    p.wait_for_url("**/oeuvres/**")
    attendre(p)
    retour = p.get_by_role("link", name="Retour à Explorer · Thriller")
    retour.wait_for()
    b.check("genre=thriller" in (retour.get_attribute("href") or ""), f"retour avec filtre : {retour.get_attribute('href')}")

    # 5 bis. Couvertures (lot V1) : une image manquante ne se voit pas dans le code
    p.goto(URL + "explorer")
    attendre(p)
    p.wait_for_timeout(800)
    mortes = p.evaluate(
        "() => [...document.querySelectorAll('.jaquette')].filter(j => j.getBoundingClientRect().top < innerHeight"
        " && !j.querySelector('img').naturalWidth).length"
    )
    b.check(p.locator(".jaquette").count() > 0 and mortes == 0, f"couvertures : toutes les images visibles sont servies ({mortes} morte)")
    p.get_by_role("button", name="Liste").click()
    p.locator(".liste-oeuvres li").first.wait_for()
    b.check(
        p.evaluate("() => document.querySelector('.liste-meta').offsetLeft === document.querySelector('.liste-titre').offsetLeft"),
        "vue liste : l'année est sous le titre, pas sous la couverture",
    )
    p.get_by_role("button", name="Grille").click()

    # 5 ter. Lot V — mouvement : survol, flèches de rangée, préférence système
    p.goto(URL)
    attendre(p)
    p.wait_for_timeout(700)  # fin des apparitions
    jaq = p.locator("a.carte-oeuvre .carte-jaquette > .jaquette").first
    avant = jaq.evaluate("e => getComputedStyle(e).transform")
    p.locator("a.carte-oeuvre").first.hover()
    p.wait_for_timeout(400)
    apres = jaq.evaluate("e => getComputedStyle(e).transform")
    b.check(avant in ("none", "matrix(1, 0, 0, 1, 0, 0)") and apres != avant, f"survol : la couverture se soulève ({apres})")
    # Lot Y : la seule rangée de l'accueil est « Pour vous » (7 cartes une fois
    # la une retirée). À 1440 px elle tient : pas de flèche. À 1024 px elle
    # déborde, les flèches doivent apparaître.
    pour_vous_r = p.locator("section", has=p.get_by_role("heading", name="Pour vous", exact=True))
    b.check(pour_vous_r.get_by_role("button", name="Œuvres suivantes").count() == 0, "1440 px : rangée de 7 sans débordement, sans flèche")
    p.set_viewport_size({"width": 1024, "height": 768})
    p.wait_for_timeout(300)
    zone = pour_vous_r.locator(".rangee-zone")
    pour_vous_r.locator(".rangee").hover()
    suivante = pour_vous_r.get_by_role("button", name="Œuvres suivantes")
    if suivante.count() and suivante.is_enabled():
        suivante.click()
        p.wait_for_timeout(700)
        b.check(zone.evaluate("e => e.scrollLeft") > 0, "flèche : la rangée avance")
    else:
        b.check(False, "flèche « Œuvres suivantes » absente à 1024 px")
    # Halo : la lumière de la page prend la couleur du genre de la fiche.
    halo = "() => getComputedStyle(document.documentElement).getPropertyValue('--halo').trim()"
    defaut = p.evaluate(halo)
    p.goto(URL + "oeuvres/shining-livre")
    attendre(p)
    p.wait_for_timeout(900)  # fin de la transition de couleur
    horreur = p.evaluate(halo)
    attendu = p.evaluate("() => getComputedStyle(document.documentElement).getPropertyValue('--genre-horreur-fond').trim()")
    b.check(horreur != defaut and horreur.lower() in (attendu.lower(), "rgb(43, 13, 16)"), f"halo horreur {horreur} (attendu {attendu})")
    p.goto(URL)
    attendre(p)
    p.wait_for_timeout(900)
    b.check(p.evaluate(halo) == defaut, "halo rendu à l'accueil")
    p.emulate_media(reduced_motion="reduce")
    duree = jaq.evaluate("e => parseFloat(getComputedStyle(e).transitionDuration)")
    b.check(duree < 0.01, f"mouvement réduit respecté ({duree}s)")
    p.emulate_media(reduced_motion="no-preference")

    # 5 quater. Lot X — bande de navigation : menu au centre, vague qui suit
    # la souris, sous-menus (souris et clavier), mouvement réduit.
    p.set_viewport_size({"width": 1440, "height": 900})
    p.goto(URL + "explorer")
    attendre(p)
    nav = p.locator(".bande nav")
    b.check(nav.is_visible() and nav.locator(".bande-lien").count() == 3, "bande : 3 destinations au centre")
    b.check(
        nav.get_by_role("link", name="Explorer", exact=True).get_attribute("aria-current") == "page",
        "onglet actif marqué",
    )
    bande = p.locator(".bande").first
    bb = bande.bounding_box()
    y = bb["y"] + bb["height"] / 2
    p.mouse.move(bb["x"] + 200, y)
    p.mouse.move(bb["x"] + 300, y, steps=6)
    p.wait_for_timeout(600)
    f = float(bande.evaluate("e => e.style.getPropertyValue('--f')") or 0)
    x = float(bande.evaluate("e => e.style.getPropertyValue('--x')") or 0)
    b.check(f > 0.9 and abs(x - (300 - bb["width"] / 2)) < 12, f"bande : la vague suit la souris (f={f}, x={x})")
    p.mouse.move(700, 500)
    p.wait_for_timeout(1500)
    f = float(bande.evaluate("e => e.style.getPropertyValue('--f')") or 0)
    b.check(f < 0.05, f"bande : la vague s'efface quand la souris s'en va (f={f})")
    collection = p.locator(".bande-entree", has=p.locator(".bande-lien", has_text="Ma collection"))
    collection.locator(".bande-lien").hover()
    collection.get_by_role("link", name="Terminées").wait_for(state="visible")
    collection.get_by_role("link", name="Terminées").click()
    p.wait_for_url("**/collection?statut=consumed")
    p.get_by_role("button", name="Terminé", exact=True).and_(p.locator("[aria-pressed=true]")).wait_for()
    b.check(True, "sous-menu : « Terminées » ouvre la collection filtrée")
    # Depuis Explorer même : le raccourci change le filtre sans recharger la page.
    p.goto(URL + "explorer?type=film")
    attendre(p)
    explorer = p.locator(".bande-entree", has=p.locator(".bande-lien", has_text="Explorer"))
    explorer.locator(".bande-lien").hover()
    explorer.get_by_role("link", name="Séries").click()
    p.wait_for_url("**/explorer?type=serie")
    p.locator(".domaines button[aria-pressed=true]", has_text="Séries").wait_for()
    b.check(True, "sous-menu : changer de type depuis Explorer met le filtre à jour")
    # Clavier : le sous-menu s'ouvre au focus, Échap le referme.
    p.mouse.move(700, 600)
    explorer.locator(".bande-lien").focus()
    sm = explorer.locator(".sous-menu")
    p.wait_for_timeout(400)
    b.check(sm.is_visible(), "clavier : le sous-menu s'ouvre au focus")
    p.keyboard.press("Escape")
    p.wait_for_timeout(400)
    b.check(not sm.is_visible(), "clavier : Échap referme le sous-menu")
    # Mouvement réduit : la souris ne déclenche plus rien.
    p.emulate_media(reduced_motion="reduce")
    p.goto(URL + "explorer")
    attendre(p)
    bande = p.locator(".bande").first
    bb = bande.bounding_box()
    p.mouse.move(bb["x"] + 200, bb["y"] + 20)
    p.mouse.move(bb["x"] + 320, bb["y"] + 20, steps=6)
    p.wait_for_timeout(500)
    f = float(bande.evaluate("e => e.style.getPropertyValue('--f')") or 0)
    b.check(f == 0, f"mouvement réduit : la bande ne bouge pas (f={f})")
    # Toujours en mouvement réduit : la souris va du lien au sous-menu, pas à
    # pas, sans le refermer en chemin (pont de survol).
    collection = p.locator(".bande-entree", has=p.locator(".bande-lien", has_text="Ma collection"))
    lb = collection.locator(".bande-lien").bounding_box()
    p.mouse.move(lb["x"] + lb["width"] / 2, lb["y"] + lb["height"] / 2)
    cible = collection.get_by_role("link", name="Terminées")
    cible.wait_for(state="visible")
    cb = cible.bounding_box()
    p.mouse.move(cb["x"] + 30, cb["y"] + cb["height"] / 2, steps=12)
    p.wait_for_timeout(200)
    b.check(cible.is_visible(), "mouvement réduit : la souris atteint le sous-menu sans le perdre")
    # Échap referme un sous-menu ouvert à la souris, le focus étant ailleurs.
    p.keyboard.press("Escape")
    p.wait_for_timeout(200)
    b.check(not cible.is_visible(), "Échap referme le sous-menu ouvert au survol")
    p.mouse.move(700, 600)
    p.emulate_media(reduced_motion="no-preference")
    # Recherche de l'en-tête : « / », résultats, Entrée ouvre la fiche.
    p.mouse.move(700, 600)
    p.locator("main").click(position={"x": 5, "y": 5})
    p.keyboard.press("/")
    p.keyboard.type("blade runner")
    p.get_by_role("option", name="Blade Runner Film · 1982").wait_for()
    p.keyboard.press("ArrowDown")
    p.keyboard.press("Enter")
    p.wait_for_url("**/oeuvres/blade-runner")
    b.check(True, "recherche : « / », flèche puis Entrée ouvrent la fiche")
    # Réglages > Interface : la bande suit le choix enregistré.
    def interface(ambiance, position, raccourci):
        p.goto(URL + "reglages")
        attendre(p)
        zone = p.locator("section[aria-labelledby=titre-interface]")
        zone.locator("label.carte-choix", has_text=ambiance).click()
        zone.locator("label.carte-choix", has_text=position).click()
        # La vraie case est masquée (sr-only) : on clique sa pastille.
        pastille = zone.locator("label.pastille", has_text="Touche « / »")
        if pastille.locator("input").is_checked() != raccourci:
            pastille.click()
        zone.get_by_role("button", name="Enregistrer").click()
        p.locator(".annonces").get_by_text("Interface enregistrée.").first.wait_for()

    interface("Musique", "En bas", False)
    p.locator(".pied-bande .bande[data-ambiance=musique][data-position=bas]").wait_for()
    b.check(True, "réglages : bande en bas, ambiance musique")
    b.check(p.locator(".fond-ambiance[data-ambiance=musique]").count() == 1, "réglages : le fond de page passe à la musique")
    an = p.locator(".annonces").bounding_box()
    pb = p.locator(".pied-bande").bounding_box()
    b.check(an["y"] + an["height"] <= pb["y"], "bande en bas : les confirmations se posent au-dessus")
    collection = p.locator(".bande-entree", has=p.locator(".bande-lien", has_text="Ma collection"))
    collection.locator(".bande-lien").hover()
    sm = collection.locator(".sous-menu")
    sm.get_by_role("link", name="Terminées").wait_for(state="visible")
    sb = sm.bounding_box()
    b.check(sb["y"] >= 0 and sb["y"] + sb["height"] <= pb["y"] + 1, "bande en bas : le sous-menu s'ouvre vers le haut, dans l'écran")
    p.mouse.move(700, 300)
    p.locator("main").click(position={"x": 5, "y": 5})
    p.keyboard.press("/")
    focus = p.locator("[role=combobox]").evaluate("e => e === document.activeElement")
    b.check(not focus, "raccourci « / » coupé dans les réglages")
    interface("Séries", "À droite", True)
    p.locator(".rail .bande[data-ambiance=series][data-position=droite]").wait_for()
    collection = p.locator(".bande-entree", has=p.locator(".bande-lien", has_text="Ma collection"))
    collection.locator(".bande-lien").hover()
    sm = collection.locator(".sous-menu")
    sm.get_by_role("link", name="Terminées").wait_for(state="visible")
    sb = sm.bounding_box()
    rb = p.locator(".rail").bounding_box()
    b.check(sb["x"] >= 0 and sb["x"] + sb["width"] <= rb["x"] + 1, "rail droit : le sous-menu s'ouvre vers la page, dans l'écran")
    p.mouse.move(400, 400)
    interface("Cinéma", "En haut", True)
    p.locator(".entete .bande[data-ambiance=cinema][data-position=haut]").wait_for()
    b.check(True, "réglages d'interface rétablis")

    # 5 quinquies. Lot M — musique, documentaire, période, tris
    p.goto(URL + "explorer")
    attendre(p)
    p.locator(".domaines button", has_text="Musique").click()
    p.get_by_text("5 œuvres correspondant à ces filtres").wait_for()
    b.check("type=album" in p.url, f"domaine Musique dans l'adresse ({p.url})")
    p.get_by_role("button", name="Années 1990").click()
    p.wait_for_url("**decennie=1990**")
    p.get_by_text("2 œuvres correspondant à ces filtres").wait_for()
    titres = p.locator("main a.carte-oeuvre .carte-titre").all_inner_texts()
    b.check(sorted(titres) == sorted(["Blade Runner (bande originale)", "Homogenic"]), f"musique des années 1990 : {titres}")
    # Lot Y : la période active se retire par sa puce, le tri est une liste.
    p.get_by_role("button", name="Retirer le filtre Années 1990").click()
    p.get_by_label("Trier par").select_option("titre_desc")
    p.wait_for_url("**tri=titre_desc**")
    p.get_by_text("5 œuvres correspondant à ces filtres").wait_for()
    p.wait_for_function("() => document.querySelector('main a.carte-oeuvre .carte-titre')?.textContent === 'La La Land (bande originale)'", timeout=5000)
    titres = p.locator("main a.carte-oeuvre .carte-titre").all_inner_texts()
    b.check(titres == ["La La Land (bande originale)", "Kind of Blue", "Homogenic", "Dune (bande originale)", "Blade Runner (bande originale)"], f"Z → A : {titres}")
    p.goto(URL + "explorer?genre=documentaire")
    attendre(p)
    p.get_by_text("2 œuvres correspondant à ces filtres").wait_for()
    b.check(True, "genre Documentaire : 2 œuvres")
    # Lot Y — colonne de filtres comptée, histogramme, puces, vue en liste.
    p.goto(URL + "explorer?type=film")
    attendre(p)
    p.get_by_text("21 œuvres correspondant à ces filtres").wait_for()
    drame = p.locator(".filtres-genres button", has_text="Drame")
    n_drame = int(drame.locator(".filtre-nombre").inner_text())
    drame.click()
    p.wait_for_url("**genre=drame**")
    p.get_by_text(f"{n_drame} œuvre{'s' if n_drame > 1 else ''} correspondant à ces filtres").wait_for()
    b.check(True, f"facettes : le compte du genre annonce la liste ({n_drame})")
    films = int(p.locator(".domaines button[aria-pressed=true] small").inner_text().split()[0])
    b.check(films <= 21, f"facettes : le domaine se compte avec le genre en cours ({films})")
    barre = p.locator(".histogramme button").last
    n_dec = int(re.search(r": (\d+)", barre.get_attribute("aria-label")).group(1))
    barre.click()
    p.wait_for_url("**decennie=**")
    p.get_by_text(f"{n_dec} œuvre{'s' if n_dec > 1 else ''} correspondant à ces filtres").wait_for()
    b.check(p.locator(".outils .puce").count() == 2, "puces : genre et période affichés")
    p.locator(".outils .puce").first.click()
    p.wait_for_function("() => !location.search.includes('genre=')")
    b.check(p.locator(".outils .puce").count() == 1, "puce : un clic retire le filtre")
    p.get_by_role("button", name="En liste").click()
    p.wait_for_url("**vue=liste**")
    b.check(p.locator(".liste-oeuvres li").count() >= 1 and p.locator("main a.carte-oeuvre").count() == 0, "vue en liste")
    p.get_by_role("button", name="En grille").click()
    p.goto(URL + "oeuvres/dune-2021")
    attendre(p)
    p.locator("#liens a[href='/oeuvres/dune-2021-bo']").click()
    p.wait_for_url("**/oeuvres/dune-2021-bo")
    attendre(p)
    b.check("Hans Zimmer" in texte(p) and "Musique" in texte(p), "pivot film → bande originale → compositeur")
    p.goto(URL + "collection")
    attendre(p)
    p.get_by_role("group", name="Trier ma collection").get_by_role("button", name="A → Z").click()
    p.wait_for_timeout(800)
    attendre(p)
    titres = [t.lower() for t in p.locator("main a.carte-oeuvre .carte-titre").all_inner_texts()]
    import unicodedata
    cle = lambda t: unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    b.check(len(titres) > 3 and [cle(t) for t in titres] == sorted(cle(t) for t in titres), "collection triée A → Z")

    # 5 sexies. Lot P — profil, vitrine, réglages, suggestions
    p.goto(URL)
    attendre(p)
    pour_vous = p.locator("section", has=p.get_by_role("heading", name="Pour vous"))
    pour_vous.wait_for()
    raisons = pour_vous.locator(".suggestion-raison").all_inner_texts()
    # Lot Y : l'une des suggestions (tirée au sort) est à la une, les autres ici.
    b.check(len(raisons) >= 3 and all("noté" in r or "Vous aimez" in r for r in raisons), f"« Pour vous » expliqué : {raisons[:2]}")
    une = p.locator("#titre-une").inner_text()
    b.check(une and une not in pour_vous.locator(".carte-titre").all_inner_texts(), f"la une ({une}) n'est pas répétée dans « Pour vous »")
    vues = {une}
    for _ in range(4):
        p.get_by_role("link", name="Explorer", exact=True).first.click()
        p.wait_for_url("**/explorer**")
        p.get_by_role("link", name="Accueil", exact=True).first.click()
        p.wait_for_url(URL)
        nouvelle = p.locator("#titre-une").inner_text()
        b.check(nouvelle != une, f"retour sur l'accueil : la une change ({une} → {nouvelle})")
        une = nouvelle
        vues.add(une)
    b.check(len(vues) >= 3, f"la une tourne sur plusieurs œuvres : {sorted(vues)}")
    livre = p.locator(".selection", has=p.get_by_role("heading", name="Du livre à l'écran"))
    b.check(livre.locator(".paires > li").count() == 3 and "livre 1965 → film 2021" in livre.inner_text(), "sélection : paires d'adaptation")
    b.check(p.locator(".fond-ambiance").get_attribute("data-ambiance") == "cinema", "fond : motif de l'ambiance du compte")
    # Ajouter la une à « À découvrir », puis Annuler : la collection revient à l'identique.
    slug_une = p.locator("#titre-une a").get_attribute("href").split("/")[-1]
    avant = p.request.get(URL + "api/collection").json()["total"]
    b.check(all(e["work"]["slug"] != slug_une for e in p.request.get(URL + "api/collection").json()["items"]), "une : suggestion hors collection")
    p.get_by_role("button", name="Ajouter à « À découvrir »").click()
    p.get_by_role("status").get_by_text("ajouté à ma collection : À découvrir").wait_for()
    ajout = [e for e in p.request.get(URL + "api/collection").json()["items"] if e["work"]["slug"] == slug_une]
    b.check(len(ajout) == 1 and ajout[0]["statut"] == "to_consume", f"une : ajoutée à « À découvrir » ({ajout})")
    p.get_by_role("link", name="Dans ma collection").wait_for()
    b.check(p.get_by_role("button", name="Ajouter à « À découvrir »").count() == 0, "une : plus de bouton une fois en collection")
    p.get_by_role("status").get_by_role("button", name="Annuler").click()
    p.get_by_role("button", name="Ajouter à « À découvrir »").wait_for()
    b.check(p.request.get(URL + "api/collection").json()["total"] == avant, "une : Annuler retire l'ajout")
    # Compte sans suggestion : la une vient des sélections et peut être déjà en
    # collection (même terminée). Jamais de bouton qui la repasserait « À découvrir ».
    en_coll = {e["work"]["slug"] for e in p.request.get(URL + "api/collection").json()["items"]}
    s2 = p.context.new_page()  # même navigateur : même session
    s2.route("**/api/moi/suggestions", lambda r: r.fulfill(status=200, content_type="application/json", body="[]"))
    vu = False
    for _ in range(12):
        s2.goto(URL)
        attendre(s2)
        slug = s2.locator("#titre-une a").get_attribute("href").split("/")[-1]
        if slug in en_coll:
            vu = True
            b.check(
                s2.get_by_role("button", name="Ajouter à « À découvrir »").count() == 0
                and s2.get_by_role("link", name="Dans ma collection").count() == 1,
                f"une déjà en collection ({slug}) : pas de bouton d'ajout",
            )
            break
    b.check(vu, "une déjà en collection rencontrée en 12 tirages")
    s2.close()
    # Visiteur (session simulée vide).
    v = b.page()
    v.route("**/api/auth/session", lambda r: r.fulfill(status=200, content_type="application/json", body="null"))
    v.goto(URL)
    attendre(v)
    b.check(
        v.locator(".une-chapeau").inner_text().startswith("Dans la sélection")
        and v.get_by_role("button", name="Ajouter à « À découvrir »").count() == 0
        and v.locator(".en-bref").count() == 0,
        "visiteur : une tirée des sélections, sans ajout ni collection",
    )
    v.close()
    p.get_by_role("button", name="Alexandre").click()
    p.get_by_role("menuitem", name="Mon profil").click()
    p.wait_for_url("**/profil/**")
    attendre(p)
    vitrine = p.locator("section", has=p.get_by_role("heading", name="Vitrine")).locator("a.carte-oeuvre")
    b.check(vitrine.count() == 4, f"vitrine : {vitrine.count()} œuvres")
    b.check(p.get_by_role("link", name="Modifier mon profil").is_visible(), "titulaire : lien « Modifier mon profil »")
    b.check(p.get_by_role("heading", name="Genres les plus notés").is_visible(), "statistiques de goûts")
    # Lot K — badges épinglés, statistiques déplacées, page des badges, classement.
    epingles = p.locator(".badges-epingles li > span:not(.sr-only)").all_inner_texts()
    b.check(epingles == ["Carte d'abonnement", "Premier chapitre", "Épisode pilote"], f"badges épinglés : {epingles}")
    b.check("15 obtenus sur 56" in texte(p), "profil : « 15 obtenus sur 56 »")
    b.check(p.get_by_role("heading", name="Notes données").count() == 0, "profil allégé : plus d'histogramme des notes")
    # Lot T — bannière dessinée et thème (Alexandre : science-fiction, thème Personae).
    b.check(p.locator(".profil-banniere[data-genre='science-fiction'] path").count() >= 2, "bannière dessinée du genre")
    b.check(
        p.locator(".profil-theme[data-theme-profil]").count() == 0
        and p.evaluate("document.documentElement.dataset.themeProfil") is None,
        "thème Personae par défaut (ni accents ni fondu)",
    )
    b.check(p.locator(".badges-epingles .badge-detail-trait").count() == 1, "badge palier 10 : détail dessiné")
    profil_url = p.url
    p.get_by_role("link", name="Statistiques détaillées").click()
    p.wait_for_url("**/statistiques")
    attendre(p)
    b.check(
        all(p.get_by_role("heading", name=t).is_visible() for t in ("Notes données", "Époques préférées", "Avis sur 12 mois")),
        "page Statistiques : notes, époques, 12 mois",
    )
    p.goto(profil_url + "/badges")
    attendre(p)
    b.check(
        p.get_by_role("heading", name="Cinéma").is_visible()
        and "2 sur 8 · 11 films terminés et notés" in texte(p),
        "page des badges : familles et compteurs",
    )
    b.check(
        p.locator(".badge-medaille").count() == 56 and p.locator(".badge-medaille .badge-cadre").count() == 27
        and p.locator(".badge-medaille .badge-ampoules").count() == 19,
        "badges : 56 dessins, cadre dès le rang 4, ampoules dès le rang 5",
    )
    # Lot W : quatre groupes, paliers 500 (étoile) et 1000 (platine), familles d'état signalées.
    groupes = p.get_by_role("heading", level=2).all_inner_texts()
    b.check(
        [g for g in groupes if g in ("Par domaine", "Diversité", "Créateurs et sagas", "Social et ponctuels")]
        == ["Par domaine", "Diversité", "Créateurs et sagas", "Social et ponctuels"],
        f"badges : groupes {groupes}",
    )
    b.check(
        p.locator(".badge-etoile").count() == 8 and p.locator(".badge-medaille[data-metal='platine']").count() == 4,
        "badges : étoile aux paliers 500, platine aux paliers 1000",
    )
    b.check(
        p.get_by_text("se perd si elle change").count() == 2
        and p.locator(".badge-carte", has_text="Avant-première").locator(".badge-chiffre").count() == 0,
        "badges : familles d'état signalées, badge ponctuel sans chiffre",
    )
    p.get_by_role("navigation", name="Groupes de badges").get_by_role("link", name="Diversité").click()
    p.wait_for_timeout(400)  # ancre dans la page : pas de chargement à attendre
    b.check(
        p.url.endswith("#groupe-diversite") and p.get_by_role("heading", name="Explorateur").is_visible(),
        "badges : le sommaire mène au groupe",
    )
    p.get_by_role("button", name="Épingler sur le profil").first.click()
    p.get_by_role("status").get_by_text("épinglé sur le profil").wait_for()
    b.check("4 badges épinglés sur 5" in texte(p), "épingler un badge")
    p.get_by_role("button", name="Retirer du profil").first.wait_for()
    # Remise en état : on retire celui qu'on vient d'ajouter (Première séance).
    p.locator(".badge-carte", has_text="Première séance").get_by_role("button", name="Retirer du profil").click()
    p.get_by_role("status").get_by_text("retiré du profil").wait_for()
    b.check("3 badges épinglés sur 5" in texte(p), "retirer un badge")
    p.goto(URL + "classement")
    attendre(p)
    # Attendre la liste chargée APRÈS le changement de période (bouton pressé,
    # puis lignes) : sans ça, le test lisait parfois la liste du mois en cours
    # de remplacement (instable, lot U).
    p.locator(".classement-ligne").first.wait_for()
    p.get_by_role("button", name="Depuis le début").click()
    p.locator("button[aria-pressed='true']", has_text="Depuis le début").wait_for()
    try:
        p.wait_for_function(
            "() => { const l = [...document.querySelectorAll('.classement-ligne')].map((e) => e.innerText);"
            " return l.length === 2 && l[0].includes('Alexandre (vous)') && l[1].includes('Margaux') }",
            timeout=5000,
        )
    except Exception:
        pass
    lignes = p.locator(".classement-ligne").all_inner_texts()
    b.check(
        len(lignes) == 2 and "Alexandre (vous)" in lignes[0] and "Margaux" in lignes[1],
        f"classement : soi + amis mutuels {lignes}",
    )
    p.goto(URL + "reglages")
    attendre(p)
    b.check(p.get_by_role("heading", name="Classement entre amis").is_visible(), "réglage du classement présent")
    # Lot U — avatar : motif choisi, photo importée (réencodée), retour au motif du jeu.
    import struct
    import zlib

    def png(l: int, h: int) -> bytes:
        ligne = b"\x00" + b"\xc8\x78\x3c" * l
        corps = zlib.compress(ligne * h)
        bloc = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
        return b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", l, h, 8, 2, 0, 0, 0)) + bloc(b"IDAT", corps) + bloc(b"IEND", b"")

    # Au clavier, les flèches parcourent les motifs sans rien enregistrer (audit U).
    p.locator(".avatar-choix label", has_text="Bobine de film").click()
    p.keyboard.press("ArrowRight")
    p.wait_for_timeout(400)
    motif = p.evaluate("fetch('/api/auth/session').then((r) => r.json()).then((u) => u.avatar.motif)")
    b.check(motif == "masque", f"avatar : parcourir les motifs n'enregistre rien ({motif})")
    p.locator(".avatar-choix label", has_text="Disque vinyle").click()
    p.get_by_role("button", name="Utiliser ce motif").click()
    p.get_by_role("status").get_by_text("Disque vinyle").wait_for()
    b.check(p.locator(".compte-bouton .avatar svg").count() == 1, "avatar : motif dans l'en-tête")
    p.locator("section[aria-labelledby='titre-avatar'] input[type=file]").set_input_files(
        files=[{"name": "photo.png", "mimeType": "image/png", "buffer": png(300, 200)}]
    )
    p.get_by_role("status").get_by_text("Photo de profil importée").wait_for()
    entete_img = p.locator(".compte-bouton .avatar img")
    entete_img.wait_for()
    b.check(
        p.evaluate("(i) => i.complete && i.naturalWidth === 256", entete_img.element_handle()),
        "avatar : photo réencodée à 256 px, affichée dans l'en-tête",
    )
    p.goto(profil_url)
    attendre(p)
    b.check(p.locator(".profil-avatar img").count() == 1, "avatar : photo sur le profil")
    p.goto(URL + "reglages")
    attendre(p)
    p.locator(".avatar-choix label", has_text="Masque de théâtre").click()
    p.get_by_role("button", name="Remplacer ma photo par ce motif").click()
    p.get_by_role("status").get_by_text("la photo a été supprimée").wait_for()
    try:
        p.locator(".compte-bouton .avatar img").wait_for(state="detached", timeout=5000)
    except Exception:
        pass
    session_motif = p.evaluate("fetch('/api/auth/session').then((r) => r.json()).then((u) => u.avatar)")
    b.check(
        p.locator(".compte-bouton .avatar img").count() == 0,
        f"avatar : retour au motif, photo supprimée {session_motif}",
    )
    # Lot U2 — bannière importée : réencodée en 1500 × 500, vue sur le profil, retirée.
    champ = p.locator("fieldset", has=p.locator("legend", has_text="Image de bannière")).locator("input[type=file]")
    champ.set_input_files(files=[{"name": "banniere.png", "mimeType": "image/png", "buffer": png(900, 600)}])
    p.get_by_role("status").get_by_text("Image de bannière importée").wait_for()
    # Lot Z : l'image se voit dans l'aperçu en direct du profil.
    apercu = p.locator(".apercu-profil .profil-banniere img")
    apercu.wait_for()
    b.check(
        p.evaluate("(i) => i.complete && i.naturalWidth === 1500 && i.naturalHeight === 500", apercu.element_handle()),
        "bannière : image réencodée en 1500 × 500",
    )
    p.goto(profil_url)
    attendre(p)
    b.check(p.locator(".profil-banniere[data-image] img").count() == 1, "bannière : image sur le profil")
    p.goto(URL + "reglages")
    attendre(p)
    p.get_by_role("button", name="Supprimer l’image de bannière").click()
    p.get_by_role("status").get_by_text("bannière dessinée du genre").wait_for()
    b.check(p.locator(".profil-banniere img").count() == 0, "bannière : retour au motif dessiné")
    # Lot T — appliquer le thème assorti, le voir sur le profil, revenir au défaut.
    p.get_by_role("radio", name="Assorti à ma bannière").check()
    p.locator("section", has=p.get_by_role("heading", name="Profil")).get_by_role("button", name="Enregistrer").click()
    p.get_by_role("status").get_by_text("Profil enregistré").wait_for()
    p.goto(profil_url)
    attendre(p)
    b.check(p.locator(".profil-theme[data-theme-profil='banniere']").count() == 1, "thème assorti appliqué au profil")
    # Effet visible : les titres de section prennent l'encre science-fiction.
    couleurs = p.evaluate(
        """() => {
            const h2 = document.querySelector('.profil-theme h2')
            const encre = getComputedStyle(document.documentElement).getPropertyValue('--genre-science-fiction-encre').trim()
            const sonde = document.createElement('span'); sonde.style.color = encre; document.body.append(sonde)
            const attendu = getComputedStyle(sonde).color; sonde.remove()
            return [getComputedStyle(h2).color, attendu]
        }"""
    )
    b.check(couleurs[0] == couleurs[1], f"thème : titres à l'encre du genre {couleurs}")
    # Fond du thème (A + C) : posé sur <html> le temps du profil, retiré en le quittant.
    b.check(p.evaluate("document.documentElement.dataset.themeProfil") == "banniere", "thème : fondu et pellicule actifs")
    # Navigation interne (sans rechargement) : l'effet doit se nettoyer.
    p.get_by_role("link", name="Explorer").first.click()
    p.wait_for_url("**/explorer**")
    attendre(p)
    b.check(
        p.evaluate("document.documentElement.dataset.themeProfil") is None
        and p.evaluate("document.documentElement.style.getPropertyValue('--encre-theme')") == "",
        "thème : attribut et encre retirés hors du profil",
    )
    p.goto(URL + "reglages")
    attendre(p)
    p.get_by_role("radio", name="Personae (par défaut)").check()
    p.locator("section", has=p.get_by_role("heading", name="Profil")).get_by_role("button", name="Enregistrer").click()
    p.get_by_role("status").get_by_text("Profil enregistré").wait_for()
    # Retirer « Sur écoute » de la vitrine depuis sa fiche, puis Annuler : l'ordre revient.
    p.goto(URL + "oeuvres/the-wire")
    attendre(p)
    p.get_by_role("button", name="Dans ma vitrine").click()
    p.get_by_role("status").get_by_text("retiré de votre vitrine").wait_for()
    p.get_by_role("button", name="Épingler à ma vitrine").wait_for()
    p.get_by_role("status").get_by_role("button", name="Annuler").click()
    p.get_by_role("button", name="Dans ma vitrine").wait_for()
    b.check(True, "vitrine : retrait puis « Annuler »")
    # Vitrine pleine : le message dit quoi faire.
    p.goto(URL + "oeuvres/parasite")
    attendre(p)
    p.get_by_text("Votre vitrine est pleine").wait_for()
    b.check(p.get_by_role("button", name="Épingler à ma vitrine").count() == 0, "vitrine pleine : dit avant le clic, pas de bouton")
    # Réglages : notes sur 5 partout, puis retour aux défauts.
    p.goto(URL + "reglages")
    attendre(p)
    p.get_by_text("Sur 5", exact=True).click()
    p.get_by_text("Réduites", exact=True).click()
    p.locator("#titre-affichage").locator("xpath=../..").get_by_role("button", name="Enregistrer").click()
    p.get_by_role("status").get_by_text("Affichage enregistré").wait_for()
    p.goto(URL + "oeuvres/blade-runner")
    attendre(p)
    # Le contenu se redessine quand la session arrive (clé des réglages) :
    # on attend le texte attendu, pas seulement la fin du chargement (audit Z).
    p.get_by_text("4,6/5").first.wait_for()
    b.check("4,6/5" in texte(p), "échelle sur 5 appliquée (9,2 → 4,6/5)")
    b.check(p.evaluate("document.documentElement.dataset.mouvement") == "reduit", "mouvement réduit appliqué")
    p.goto(URL + "reglages")
    attendre(p)
    p.get_by_text("Sur 10 (par défaut)", exact=True).click()
    p.get_by_text("Suivre mon appareil (par défaut)", exact=True).click()
    p.locator("#titre-affichage").locator("xpath=../..").get_by_role("button", name="Enregistrer").click()
    p.get_by_role("status").get_by_text("Affichage enregistré").wait_for()
    p.goto(URL + "oeuvres/blade-runner")
    attendre(p)
    p.wait_for_function("() => !document.querySelector('main').innerText.includes('/5')")
    b.check("9,2" in texte(p) and "/5" not in texte(p), "retour à l'échelle sur 10")

    # Lot Z — sous-pages du profil : tête réduite et onglets.
    p.goto(profil_url + "/badges")
    attendre(p)
    onglets = p.get_by_role("navigation", name=re.compile("Pages du profil"))
    b.check(onglets.get_by_role("link", name=re.compile("^Badges")).get_attribute("aria-current") == "page", "badges : onglet courant")
    total_b = p.locator(".badge-carte").count()
    obtenus = p.locator(".badge-carte[data-obtenu]").count()
    anneau = " ".join(p.locator(".badges-anneau p").inner_text().split())
    b.check(anneau.startswith(f"{obtenus} / {total_b}"), f"badges : anneau « {anneau} » ({obtenus} / {total_b})")
    p.get_by_role("button", name="Obtenus", exact=True).click()
    b.check(p.locator(".badge-carte").count() == obtenus and p.locator(".badge-carte:not([data-obtenu])").count() == 0, "badges : filtre « Obtenus »")
    p.get_by_role("button", name="En cours", exact=True).click()
    b.check(p.locator(".badge-carte").count() == total_b - obtenus and p.locator(".badge-carte[data-obtenu]").count() == 0, "badges : filtre « En cours »")
    p.get_by_role("button", name="Tous", exact=True).click()
    onglets.get_by_role("link", name="Statistiques").click()
    p.wait_for_url("**/statistiques")
    attendre(p)
    b.check(p.locator(".stats-grille > .bloc").count() >= 5 and p.get_by_role("heading", name="Genres les plus notés").count() == 1, "statistiques : cartes, étagère des genres comprise")
    p.get_by_role("navigation", name=re.compile("Pages du profil")).get_by_role("link", name="Classement entre amis").click()
    p.wait_for_url("**/classement")
    attendre(p)
    p.get_by_role("button", name="Depuis le début").click()
    p.locator(".classement-barres").first.wait_for()
    b.check(p.locator(".classement-ligne[data-moi] .classement-barres > span").count() >= 2, "classement : barre par domaine")
    b.check(p.get_by_role("link", name="Régler ma participation").get_attribute("href") == "/reglages#classement", "classement : lien vers le réglage")
    # Réglages : sommaire, « non enregistré », aperçu en direct (sans rien enregistrer).
    p.goto(URL + "reglages")
    attendre(p)
    b.check(p.get_by_role("navigation", name="Sections des réglages").get_by_role("link").count() == 5, "réglages : sommaire de 5 sections")
    profil_sec = p.locator("section#profil")
    b.check(profil_sec.locator(".reglage-modifie").inner_text() == "", "réglages : rien de modifié au départ")
    p.fill("#nom", "Alexandre Essai")
    b.check(profil_sec.locator(".reglage-modifie").inner_text() == "Modifications non enregistrées", "réglages : modification signalée")
    b.check("Alexandre Essai" in p.locator(".apercu-profil").inner_text(), "réglages : aperçu en direct")
    p.fill("#nom", "Alexandre")
    b.check(profil_sec.locator(".reglage-modifie").inner_text() == "", "réglages : revenir efface le signal")
    p.get_by_role("link", name=re.compile("^Interface")).click()
    p.wait_for_function("() => location.hash === '#interface'")
    p.wait_for_timeout(400)
    haut = p.locator("section#interface").evaluate("e => e.getBoundingClientRect().top")
    b.check(0 <= haut < 300, f"réglages : le sommaire amène à la section ({haut:.0f} px)")
    b.check(p.get_by_role("link", name=re.compile("^Interface")).get_attribute("aria-current") == "location", "réglages : section courante marquée")
    # Arrivée par une ancre (lien du classement) : la section est à l'écran.
    p.goto(URL + "reglages#classement")
    attendre(p)
    p.wait_for_timeout(400)
    # Dernière section : la page s'arrête avant de la remonter tout en haut.
    haut, defile, bas = p.evaluate(
        "() => [document.getElementById('classement').getBoundingClientRect().top, scrollY,"
        " innerHeight + scrollY >= document.documentElement.scrollHeight - 4]"
    )
    b.check(defile > 0 and 0 <= haut < 500 and (haut < 300 or bas), f"réglages : arrivée par #classement ({haut:.0f} px)")
    p.context.close()

    # Profil privé vu par un visiteur : le pseudo seul.
    v = b.page()
    v.goto(URL + "oeuvres/kafka-sur-le-rivage")
    attendre(v)
    v.get_by_role("link", name="Nadia").first.click()
    v.wait_for_url("**/profil/**")
    attendre(v)
    b.check("Ce profil est privé" in texte(v) and "avis écrits" not in texte(v), "profil privé : rien d'autre que le pseudo")
    p = v
    p.set_viewport_size({"width": 1440, "height": 900})

    # 6. Téléphone : barre d'onglets visible, barre latérale masquée
    p.set_viewport_size({"width": 375, "height": 812})
    p.goto(URL + "oeuvres/blade-runner")
    attendre(p)
    onglets = p.locator("nav.onglets")
    b.check(onglets.is_visible(), "375 px : barre d'onglets visible")
    b.check(not p.locator(".bande nav").is_visible(), "375 px : menu de la bande masqué (onglets en bas)")
    p.context.close()

    # 4. Socle commun aux quatre largeurs (lot R : le plancher 1440 est levé).
    b.socle(
        routes=[URL + r for r in ["", "explorer", "oeuvres/blade-runner", "oeuvres/dune-livre", "oeuvres/blade-runner-bo", "connexion", "debats", "quiz"]],
        tailles=[(375, 812), (768, 1024), (1024, 768), (1440, 900)],
    )
