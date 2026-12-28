"""Catalogue de la console dans un vrai navigateur (lot AD2) : ajouter une œuvre,
la voir dans Personae, la modifier à deux, la jeter, la restaurer, l'effacer."""

from outils import APPLI, EMAIL, MDP, URL, Banc, identifiants, nettoyer, otp, ouvrir, sql, titre

T = "Test AD2 : le Phare"


def ranger():
    sql("DELETE FROM work WHERE title LIKE 'Test AD2%'; DELETE FROM person WHERE full_name LIKE 'Test AD2%'; UPDATE work SET version = 1 WHERE slug = 'dune-livre'")
    nettoyer()


ranger()
try:
    with Banc(url=URL, sortie="/tmp/banc-captures-admin") as b:
        p = b.page()
        cle = ouvrir(p)

        # 1. Liste, recherche, filtres dans l'adresse
        p.get_by_role("link", name="Œuvres").click()
        titre(p, "Œuvres")
        p.locator("tbody tr").nth(24).wait_for()
        b.check(p.get_by_role("button", name="Toutes 47").count() == 1, "47 œuvres annoncées")
        p.get_by_role("button", name="Suivante").click()
        p.get_by_text("Page 2 sur 2").wait_for()
        p.locator("tbody tr").nth(21).wait_for()
        p.get_by_label("Titre, personne ou année").fill("villeneuve")
        p.get_by_role("status").get_by_text("2 œuvres").wait_for()
        b.check("q=villeneuve" in p.url and "page=" not in p.url, "recherche par personne, dans l'adresse")
        p.get_by_role("link", name="Dune").first.click()
        titre(p, "Dune")
        b.check(p.get_by_role("button", name="Enregistrer").is_disabled(), "rien à enregistrer à l'ouverture")
        b.check(p.get_by_text("Tout est enregistré").count() == 1, "la fiche dit qu'elle est à jour")
        p.go_back()
        titre(p, "Œuvres")
        b.check(p.get_by_label("Titre, personne ou année").input_value() == "villeneuve", "retour : la recherche est gardée")

        # 2. Ajouter
        p.get_by_role("link", name="Ajouter une œuvre").click()
        titre(p, "Ajouter une œuvre")
        p.get_by_label("Titre", exact=True).fill(T)
        p.get_by_role("button", name="Ajouter au catalogue").click()
        p.get_by_text("Choisissez au moins un genre").wait_for()
        b.check(True, "genre exigé avec une explication")
        p.get_by_role("checkbox", name="Drame").check()
        b.check(T.split(" : ")[1] in p.locator(".apercu .jq-titre").text_content(), "l'aperçu suit le titre")
        image = p.locator(".apercu .jaquette > img")
        p.get_by_label("Ambiance de la couverture").select_option("phare")
        b.check("/ambiances/phare-" in image.get_attribute("src"), "l'ambiance choisie change l'aperçu")
        p.wait_for_timeout(400)
        b.check(image.evaluate("i => i.naturalWidth") > 0, "l'image de l'aperçu est servie")
        p.get_by_label("Date connue").select_option("year")
        p.get_by_role("spinbutton", name="Année").fill("2019")
        champ = p.get_by_role("combobox", name="Ajouter une personne")
        champ.fill("villeneuve")
        p.get_by_role("option", name="Denis Villeneuve").wait_for()
        champ.press("Enter")
        b.check(p.get_by_label("Rôle de Denis Villeneuve").input_value() == "realisateur", "première personne : réalisation")
        champ.fill("Test AD2 Ada")
        p.get_by_role("option", name="Créer cette personne").click()
        b.check(p.get_by_label("Rôle de Test AD2 Ada").input_value() == "acteur", "la suivante : interprétation")
        p.get_by_label("Personnage joué par Test AD2 Ada").fill("La gardienne")
        lien = p.get_by_role("combobox", name="Lier une œuvre")
        lien.fill("dune")
        p.get_by_role("option", name="Dune Livre · 1965").click()
        p.get_by_role("button", name="Ajouter au catalogue").click()
        titre(p, T)
        p.get_by_text("Œuvre ajoutée.").wait_for()
        fiche = p.url.split("?")[0]
        with p.context.expect_page() as n:
            p.get_by_role("link", name="Voir sur Personae").click()
        q = n.value
        q.get_by_role("heading", name=T).wait_for()
        t = q.locator("main").inner_text()
        b.check("Test AD2 Ada" in t and "La gardienne" in t and "2019" in t, "visible dans Personae avec son équipe")
        adresse = q.url
        b.check(adresse.startswith(APPLI + "oeuvres/test-ad2-le-phare"), f"adresse lisible ({adresse})")

        # 3. Le même titre une seconde fois : prévenu
        p.goto(URL + "oeuvres/nouvelle")
        p.get_by_label("Titre", exact=True).fill(T)
        p.get_by_role("checkbox", name="Drame").check()
        p.get_by_role("button", name="Ajouter au catalogue").click()
        p.get_by_role("button", name="Ajouter quand même").wait_for()
        b.check("déjà au catalogue" in p.locator(".pied").inner_text(), "doublon signalé")

        # Saisie en cours : le navigateur retient avant de quitter (le banc répond « rester »).
        try:
            p.goto(fiche)
            retenue = False
        except Exception:
            retenue = True
        b.check(retenue, "quitter avec une saisie en cours est retenu")
        b.alertes.clear()  # la question du navigateur, pas une alerte de page
        p.get_by_label("Titre", exact=True).fill("")
        p.get_by_role("checkbox", name="Drame").uncheck()

        # 4. Deux onglets sur la même fiche
        autre = p.context.new_page()
        for o in (p, autre):
            o.goto(fiche)
            titre(o, T)
        p.get_by_label("Synopsis").fill("Une gardienne compte les navires.")
        b.check(p.get_by_text("Modifications non enregistrées").count() == 1, "saisie en cours signalée")
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Fiche enregistrée.").wait_for()
        b.check("Kévin : synopsis" in p.locator(".historique").inner_text(), "historique à jour")
        autre.get_by_label("Synopsis").fill("Un autre texte.")
        autre.get_by_role("button", name="Enregistrer").click()
        autre.get_by_text("Cette fiche a changé pendant votre saisie").wait_for()
        b.check(autre.get_by_label("Synopsis").input_value() == "Un autre texte.", "conflit signalé, saisie conservée")
        autre.close()

        # Saisie jamais perdue : menu, session expirée, frappe pendant l'envoi
        p.get_by_label("Synopsis").fill("Texte en cours.")
        p.get_by_role("link", name="Corbeille").click()
        b.check(p.url.split("?")[0] == fiche and p.get_by_label("Synopsis").input_value() == "Texte en cours.", "le menu demande confirmation")
        b.alertes.clear()
        sql(f"UPDATE admin_session SET expire_le = now() WHERE account_id = (SELECT id FROM admin_account WHERE email = '{EMAIL}')")
        p.get_by_role("button", name="Enregistrer").click()
        titre(p, "Connexion")
        identifiants(p, MDP)
        titre(p, "Code de vérification")
        p.get_by_label("Code à 6 chiffres").fill(otp(cle, 0))
        p.get_by_role("button", name="Se connecter").click()
        titre(p, T)
        b.check(p.get_by_label("Synopsis").input_value() == "Texte en cours.", "session expirée puis rouverte : saisie intacte")
        p.route("**/api/oeuvres/*", lambda r: (p.wait_for_timeout(400), r.continue_()) if r.request.method == "PUT" else r.continue_())
        p.get_by_role("button", name="Enregistrer").click()
        b.check(p.get_by_label("Synopsis").is_disabled(), "formulaire figé pendant l'envoi")
        p.get_by_text("Tout est enregistré").wait_for()
        p.unroute("**/api/oeuvres/*")

        # Entrée avant l'arrivée des suggestions du nouveau texte : rien n'est choisi
        champ = p.get_by_role("combobox", name="Ajouter une personne")
        champ.fill("denis")
        p.get_by_role("option", name="Denis Villeneuve").wait_for()
        champ.press_sequentially(" Podalydes")
        champ.press("Enter")
        b.check(p.locator(".credits").first.locator("li").count() == 2, "Entrée trop tôt n'ajoute personne")
        champ.fill("")

        # Date : passer par « Année seule » ne l'abîme pas ; l'ordre se change au clavier
        p.get_by_label("Date connue").select_option("day")
        p.get_by_label("Date de sortie").fill("2019-06-25")
        p.get_by_label("Date connue").select_option("year")
        p.get_by_label("Date connue").select_option("day")
        b.check(p.get_by_label("Date de sortie").input_value() == "2019-06-25", "date gardée après un aller-retour")
        p.get_by_role("button", name="Monter Test AD2 Ada").focus()
        p.keyboard.press("Enter")
        b.check(p.evaluate("document.activeElement.getAttribute('aria-label')") == "Monter Test AD2 Ada", "le focus suit la personne déplacée")
        p.get_by_role("button", name="Annuler les modifications").click()
        b.check(p.get_by_role("spinbutton", name="Année").input_value() == "2019", "annuler revient à l'enregistré")

        # 5. Corbeille, restauration, effacement
        p.get_by_role("button", name="Mettre à la corbeille").click()
        fen = p.get_by_role("dialog")
        fen.get_by_text("Tout peut être restauré").wait_for()
        b.check("Test AD2 Ada" in fen.inner_text(), "conséquences annoncées, personne masquée comprise")
        p.keyboard.press("Escape")
        fen.wait_for(state="detached")
        b.check(p.evaluate("document.activeElement.textContent") == "Mettre à la corbeille", "Échap rend le focus au bouton")
        p.get_by_role("button", name="Mettre à la corbeille").click()
        fen.get_by_text("Tout peut être restauré").wait_for()
        fen.get_by_role("button", name="Mettre à la corbeille").click()
        titre(p, "Corbeille")
        p.get_by_text("dans 30 jours").wait_for()
        q.goto(adresse)
        q.get_by_text("Cette œuvre n'existe pas").wait_for()
        b.check(True, "disparue de Personae")
        p.get_by_role("button", name=f"Restaurer {T}").click()
        p.get_by_text("La corbeille est vide.").wait_for()
        q.goto(adresse)
        q.get_by_role("heading", name=T).wait_for()
        b.check(True, "de retour dans Personae")

        p.goto(URL + "oeuvres?q=test+ad2")
        p.get_by_label(f"Sélectionner {T}").check()
        p.get_by_role("button", name="Mettre à la corbeille").click()
        fen.get_by_text("Tout peut être restauré").wait_for()
        fen.get_by_role("button", name="Mettre à la corbeille").click()
        p.get_by_text("Œuvre mise à la corbeille.").wait_for()
        p.get_by_role("link", name="Corbeille").click()
        p.get_by_role("button", name=f"Effacer {T}").click()
        fen.get_by_label("Code à 6 chiffres").fill("000000")
        fen.get_by_role("button", name="Effacer définitivement").click()
        fen.get_by_text("Code incorrect").wait_for()
        fen.get_by_label("Code à 6 chiffres").fill(otp(cle, 1))
        fen.get_by_role("button", name="Effacer définitivement").click()
        p.get_by_text("est effacée définitivement").wait_for()
        p.get_by_role("link", name="Journal").click()
        p.locator("tbody tr").first.wait_for()
        b.check(f"Effacement définitif de {T}" in p.locator("tbody tr").first.inner_text(), "effacement au journal")
        q.close()

        for largeur in (1440, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            for chemin, h in (("oeuvres", "Œuvres"), ("oeuvres/nouvelle", "Ajouter une œuvre"), ("corbeille", "Corbeille")):
                p.goto(URL + chemin)
                titre(p, h)
                p.wait_for_timeout(300)
                b.check(p.evaluate("document.documentElement.scrollWidth") <= largeur, f"aucun débordement : {chemin} à {largeur}")
finally:
    ranger()
