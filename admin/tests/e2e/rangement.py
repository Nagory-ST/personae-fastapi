"""Personnes, genres et sélections (lot AD2b), vus depuis la console ET depuis Personae.

Mêmes prérequis que `catalogue.py`. Tout ce qui est créé s'appelle « Test AD2 … » et
repart à la fin ; l'ordre des genres et des sélections est remis par l'écran lui-même.
"""

from outils import APPLI, URL, Banc, nettoyer, ouvrir, sql, titre


def ranger():
    sql("DELETE FROM work WHERE title LIKE 'Test AD2%'; DELETE FROM person WHERE full_name LIKE 'Test AD2%'; DELETE FROM theme WHERE label LIKE 'Test AD2%'")
    nettoyer()


def menu(p, nom):
    p.get_by_role("navigation", name="Console").get_by_role("link", name=nom).click()


def oeuvre(p, nom, personne):
    p.goto(URL + "oeuvres/nouvelle")
    p.get_by_label("Titre", exact=True).fill(nom)
    p.get_by_role("checkbox", name="Drame").check()
    champ = p.get_by_role("combobox", name="Ajouter une personne")
    champ.fill(personne)
    p.get_by_role("option", name="Créer cette personne").click()
    p.get_by_role("button", name="Ajouter au catalogue").click()
    titre(p, nom)


ranger()
try:
    with Banc(url=URL, sortie="/tmp/banc-captures-admin") as b:
        p = b.page()
        ouvrir(p)
        oeuvre(p, "Test AD2 un", "Test AD2 Ada Morel")
        oeuvre(p, "Test AD2 deux", "Test AD2 Morel Ada")

        # 1. Corriger une personne
        menu(p, "Personnes")
        titre(p, "Personnes")
        p.get_by_label("Nom", exact=True).fill("test ad2")
        p.get_by_text("2 personnes").wait_for()
        p.get_by_label("Doubles possibles").click()
        p.wait_for_url("**doubles=true**")
        p.get_by_text("2 personnes").wait_for()
        b.check(p.locator("tbody tr").count() == 2, "prénom et nom inversés : doubles signalés")
        p.get_by_role("link", name="Test AD2 Morel Ada").click()
        titre(p, "Test AD2 Morel Ada")
        p.get_by_label("Naissance").fill("31/02/1950")
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Cette date n’existe pas.").wait_for()
        p.get_by_label("Naissance").fill("le 3 mai")
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Écrivez une date comme").wait_for()
        b.check(True, "date impossible ou illisible refusée avec une phrase")
        p.get_by_label("Naissance").fill("1950")
        p.get_by_label("Biographie").fill("Une vie de phare.")
        b.check(p.get_by_role("button", name="Comparer avec Test AD2 Ada Morel").is_disabled(), "pas de fusion avec une saisie en cours")
        menu(p, "Personnes")
        b.check("/personnes/" in p.url and p.get_by_label("Biographie").input_value() == "Une vie de phare.", "le menu demande confirmation")
        b.alertes.clear()
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Fiche enregistrée.").wait_for()
        b.check(p.get_by_label("Naissance").input_value() == "1950", "année seule gardée telle quelle")
        with p.context.expect_page() as n:
            p.get_by_role("link", name="Voir sur Personae").click()
        q = n.value
        q.get_by_role("heading", name="Test AD2 Morel Ada").wait_for()
        ancienne = q.url
        b.check("né·e en 1950" in q.locator("main").inner_text() and "Une vie de phare." in q.locator("main").inner_text(), "visible dans Personae")

        # 2. Réunir le double
        p.goto(URL + "personnes?q=test+ad2+ada")
        p.get_by_role("link", name="Test AD2 Ada Morel").click()
        bouton = p.get_by_role("button", name="Comparer avec Test AD2 Morel Ada")
        bouton.click()
        fen = p.get_by_role("dialog")
        fen.get_by_text("Une vie de phare.").wait_for()
        t = fen.inner_text()
        b.check("Test AD2 un" in t and "Test AD2 deux" in t and "définitif" in t, "les deux fiches côte à côte avant de confirmer")
        p.keyboard.press("Escape")
        fen.wait_for(state="detached")
        b.check(p.evaluate("document.activeElement.getAttribute('aria-label')") == "Comparer avec Test AD2 Morel Ada", "Échap rend le focus au bouton")
        bouton.click()
        fen.get_by_role("button", name="Réunir les deux fiches").click()
        p.get_by_text("a rejoint celle-ci").wait_for()
        p.wait_for_function("document.activeElement.id === 'contenu'")
        b.check(p.get_by_label("Biographie").input_value() == "Une vie de phare." and p.get_by_role("heading", name="2 œuvres au catalogue").count() == 1, "œuvres et biographie reprises")
        q.goto(ancienne)
        q.get_by_role("heading", name="Test AD2 Ada Morel").wait_for()
        b.check(True, "l'ancien lien Personae mène à la fiche gardée")

        # 3. Genres
        menu(p, "Genres")
        titre(p, "Genres")
        p.locator(".rangees li").nth(19).wait_for()
        avant = p.locator(".rangees input").evaluate_all("l => l.map(x => x.value)")
        champ = p.get_by_label("Nom du genre Drame")
        champ.fill("Action")
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Deux genres ont le même nom.").wait_for()
        b.check(p.evaluate("document.activeElement.textContent") == "Enregistrer", "le focus reste sur Enregistrer après l'envoi")
        b.check(champ.input_value() == "Action", "deux genres du même nom : refusé, saisie gardée")
        p.get_by_role("button", name="Annuler les modifications").click()
        b.check(p.get_by_label("Nom du genre Drame").input_value() == "Drame", "annuler revient à l'enregistré")
        p.get_by_role("button", name="Monter Drame").focus()
        for _ in range(3):
            p.keyboard.press("Enter")
        b.check(p.evaluate("document.activeElement.getAttribute('aria-label')") == "Monter Drame", "le focus suit la ligne")
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Genres enregistrés.").wait_for()
        p.reload()
        p.locator(".rangees li").nth(19).wait_for()
        b.check(p.locator(".rangees input").first.input_value() == "Drame", "nouvel ordre gardé")
        for _ in range(3):
            p.get_by_role("button", name="Descendre Drame").click()
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Genres enregistrés.").wait_for()
        b.check(p.locator(".rangees input").evaluate_all("l => l.map(x => x.value)") == avant, "ordre d'origine remis")

        # 4. Sélections
        menu(p, "Sélections")
        titre(p, "Sélections")
        p.get_by_role("button", name="Créer une sélection").click()
        fen.get_by_label("Nom").fill("Test AD2 phares")
        fen.get_by_label("Phrase d’accroche").fill("Deux lumières.")
        fen.get_by_role("button", name="Créer").click()
        titre(p, "Test AD2 phares")
        q.goto(APPLI)
        q.get_by_role("heading", name="Sélections").wait_for()
        b.check(q.get_by_text("Test AD2 phares").count() == 0, "masquée tant qu'elle n'est pas publiée")
        for nom in ("Test AD2 un", "Test AD2 deux"):
            p.get_by_role("combobox", name="Ajouter une œuvre").fill(nom.lower())
            p.get_by_role("option", name=nom).click()
        p.get_by_role("button", name="Monter Test AD2 deux").click()
        p.get_by_role("button", name="Retirer Test AD2 deux").click()
        b.check(p.evaluate("document.activeElement.getAttribute('aria-label')") == "Retirer Test AD2 un", "retirer une ligne passe le focus à la suivante")
        p.get_by_role("combobox", name="Ajouter une œuvre").fill("test ad2 deux")
        p.get_by_role("option", name="Test AD2 deux").click()
        p.get_by_role("button", name="Monter Test AD2 deux").click()
        p.get_by_label("Publiée sur l’accueil").check()
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Elle est sur l’accueil").wait_for()
        q.reload()
        carte = q.locator(".selection", has_text="Test AD2 phares")
        carte.wait_for()
        b.check(carte.locator("a").evaluate_all("l => l.map(a => a.getAttribute('aria-label').slice(0, 13))") == ["Test AD2 deux", "Test AD2 un ("], "publiée sur l'accueil, dans l'ordre choisi")
        menu(p, "Sélections")
        titre(p, "Sélections")
        noms = p.locator(".rangees .fort")
        noms.nth(5).wait_for()
        for _ in range(3):  # trois clics rapides comptent tous les trois
            p.get_by_role("button", name="Monter Test AD2 phares").click()
        p.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Ordre enregistré.").wait_for()
        p.reload()
        noms.nth(5).wait_for()
        b.check(noms.nth(2).inner_text() == "Test AD2 phares", "ordre des sélections enregistré, aucun clic perdu")
        noms.nth(2).click()
        titre(p, "Test AD2 phares")
        p.get_by_role("button", name="Supprimer la sélection").click()
        fen.get_by_role("button", name="Supprimer").click()
        titre(p, "Sélections")
        noms.nth(4).wait_for()
        q.reload()
        q.get_by_role("heading", name="Sélections").wait_for()
        b.check(noms.count() == 5 and q.get_by_text("Test AD2 phares").count() == 0, "supprimée des deux côtés")
        q.goto(APPLI + "oeuvres/test-ad2-un")
        q.get_by_role("heading", name="Test AD2 un").wait_for()
        b.check(True, "ses œuvres restent au catalogue")
        q.close()

        # 5. Une fiche que plus rien ne cite
        p.goto(URL + "oeuvres?q=test+ad2")
        for nom in ("Test AD2 un", "Test AD2 deux"):
            p.get_by_role("link", name=nom).click()
            p.get_by_role("button", name="Retirer Test AD2 Ada Morel").click()
            p.get_by_role("button", name="Enregistrer").click()
            p.get_by_text("Fiche enregistrée.").wait_for()
            p.goto(URL + "oeuvres?q=test+ad2")
        p.goto(URL + "personnes?q=test+ad2")
        p.get_by_role("link", name="Test AD2 Ada Morel").click()
        p.get_by_role("button", name="Supprimer la fiche").click()
        fen.get_by_role("button", name="Supprimer").click()
        titre(p, "Personnes")
        menu(p, "Journal")
        titre(p, "Journal")
        p.locator("tbody tr").nth(5).wait_for()
        ligne = p.locator("tbody tr").first.inner_text()
        b.check("a supprimé la fiche de Test AD2 Ada Morel" in ligne, f"suppression au journal ({ligne!r})")

        for largeur in (1440, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            for chemin, h in (("personnes", "Personnes"), ("genres", "Genres"), ("selections", "Sélections"), ("selections/dystopies", "Dystopies")):
                p.goto(URL + chemin)
                titre(p, h)
                p.wait_for_timeout(300)
                b.check(p.evaluate("document.documentElement.scrollWidth") <= largeur, f"aucun débordement : {chemin} à {largeur}")
finally:
    # L'ordre des sélections a une ligne de plus pendant le test : remettre 1 à 5.
    ranger()
    sql("UPDATE theme t SET sort_order = r.n FROM (SELECT id, row_number() OVER (ORDER BY sort_order, slug) n FROM theme) r WHERE r.id = t.id")
