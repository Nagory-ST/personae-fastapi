"""Tâches, projets et notes (lot AD4). Mêmes prérequis que `catalogue.py`.

Tout ce qui est créé s'appelle « Test AD4 … » et repart à la fin.
"""

from outils import EMAIL, MDP, URL, Banc, identifiants, nettoyer, otp, ouvrir, sql, titre


def ranger():
    sql("DELETE FROM equipe_note WHERE titre LIKE 'Test AD4%'; DELETE FROM equipe_tache WHERE titre LIKE 'Test AD4%'; DELETE FROM equipe_projet WHERE nom LIKE 'Test AD4%'")
    nettoyer()


def menu(p, nom):
    p.get_by_role("navigation", name="Console").get_by_role("link", name=nom).click()
    titre(p, nom)


ranger()
try:
    with Banc(url=URL, sortie="/tmp/banc-captures-admin") as b:
        p = b.page()
        cle = ouvrir(p)
        fen = p.get_by_role("dialog")
        message = p.locator("p.alerte[role=status]")

        # 1. Un projet et ses lots
        menu(p, "Projets")
        p.get_by_role("button", name="Nouveau projet").click()
        fen.get_by_label("Nom").fill("Test AD4 projet")
        fen.get_by_role("button", name="Créer le projet").click()
        titre(p, "Test AD4 projet")
        for nom in ("Phare", "Digue"):
            p.get_by_role("button", name="Ajouter un lot").click()
            fen.get_by_label("Nom").fill(nom)
            fen.get_by_role("button", name="Ajouter le lot").click()
            p.locator(".lots").get_by_role("button", name=nom, exact=True).wait_for()
        p.get_by_role("button", name="Monter Digue").click()
        p.get_by_text("« Digue » est en place 1.").wait_for()
        noms = p.locator(".lots .fort")
        b.check(noms.all_inner_texts() == ["Digue", "Phare"], "lots ajoutés puis réordonnés")
        noms.nth(1).click()
        fen.get_by_label("État").select_option("en_cours")
        for _ in range(4):  # Chrome finit par fermer sans demander : la page doit tenir
            p.keyboard.press("Escape")
        b.check(fen.is_visible() and len(b.alertes) == 4 and fen.get_by_label("État").input_value() == "en_cours", "Échap avec une saisie : la fenêtre demande, et reste")
        b.alertes.clear()
        fen.get_by_role("button", name="Enregistrer").click()
        p.get_by_text("Lot enregistré.").wait_for()
        b.check(p.locator(".etat").nth(1).inner_text() == "En cours", "état du lot changé")
        projet = p.url

        # 2. Une tâche, du tableau au calendrier
        menu(p, "Tâches")
        p.get_by_role("button", name="Nouvelle tâche").click()
        fen.get_by_label("Titre").fill("Test AD4 allumer")
        fen.get_by_label("Lot").select_option(label="Phare")
        fen.get_by_label("Responsable").select_option(label="Kévin")
        fen.get_by_label("Échéance").fill("2020-01-15")
        fen.get_by_label("Bloque l’ouverture").check()
        fen.get_by_role("button", name="Créer la tâche").click()
        message.get_by_text("Tâche créée.").wait_for()
        p.get_by_label("Titre").fill("test ad4")
        p.wait_for_url("**q=test**")
        p.locator(".colonnes li").nth(1).wait_for(state="detached")
        a_faire, en_cours = p.locator("[data-statut=a_faire]"), p.locator("[data-statut=en_cours]")
        carte = p.locator(".colonnes li", has_text="Test AD4 allumer")
        t = a_faire.inner_text()
        b.check(all(x in t for x in ("Phare", "Bloque l’ouverture", "Kévin", "En retard")), "la carte dit le lot, le blocage, qui et le retard")
        carte.drag_to(en_cours)
        message.get_by_text("est passée dans « En cours »").wait_for()
        en_cours.get_by_text("Test AD4 allumer").wait_for()
        b.check(a_faire.locator("li").count() == 0, "glissée d'une colonne à l'autre")
        carte.get_by_role("button").focus()
        p.keyboard.press("Enter")
        fen.get_by_label("Échéance").fill("2027-01-15")
        fen.get_by_label("État").select_option("a_verifier")
        fen.get_by_role("button", name="Enregistrer").click()
        p.locator("[data-statut=a_verifier]").get_by_text("Test AD4 allumer").wait_for()
        b.check(True, "la même chose au clavier, par la fiche")
        p.get_by_role("button", name="Calendrier").click()
        p.goto(URL + "taches?vue=calendrier&mois=2027-01&q=test+ad4")
        case = lambda n: p.locator(".calendrier td").nth(4 + n - 1)  # 1er janvier 2027 : un vendredi
        case(15).get_by_text("Test AD4 allumer").wait_for()
        b.check(p.locator(".calendrier tbody tr").count() == 5 and p.locator(".hors").count() == 4, "janvier 2027 commence un vendredi")
        p.locator(".calendrier li").drag_to(case(22))
        message.get_by_text("est au 22 janv.").wait_for()
        case(22).get_by_text("Test AD4 allumer").wait_for()
        b.check(case(15).locator("li").count() == 0, "glissée d'un jour à l'autre")
        p.get_by_role("button", name="Mois suivant").click()
        p.get_by_role("heading", name="février 2027").wait_for()
        p.get_by_text("Aucune tâche datée ce mois-ci avec ces filtres.").wait_for()
        p.get_by_role("button", name="Ajouter une tâche le dimanche 28 février").click()
        b.check(fen.get_by_label("Échéance").input_value() == "2027-02-28", "un jour cliqué remplit l'échéance")
        p.keyboard.press("Escape")
        fen.wait_for(state="detached")

        # 3. Un autre enregistrement entre-temps, puis une session qui expire
        p.goto(projet)
        p.get_by_role("link", name="Test AD4 allumer").click()
        fen.get_by_label("Titre").wait_for()
        fen.get_by_label("Titre").fill("Test AD4 éteindre")
        sql("UPDATE equipe_tache SET priorite = 'haute' WHERE titre = 'Test AD4 allumer'")
        fen.get_by_role("button", name="Enregistrer").click()
        fen.get_by_text("a changé pendant votre saisie").wait_for()
        b.check(fen.get_by_label("Titre").input_value() == "Test AD4 éteindre", "modifiée ailleurs : refus, saisie gardée")
        fen.get_by_role("button", name="Reprendre la dernière version").click()
        fen.get_by_text("Dernière version reprise").wait_for()
        b.check(fen.get_by_label("Titre").input_value() == "Test AD4 éteindre" and fen.get_by_label("Priorité").input_value() == "haute", "dernière version reprise, saisie gardée")
        sql("UPDATE equipe_tache SET titre = 'Test AD4 allumer ?' WHERE titre = 'Test AD4 allumer'")
        fen.get_by_role("button", name="Enregistrer").click()
        fen.get_by_role("button", name="Reprendre la dernière version").click()
        fen.get_by_text("L’autre version disait : titre « Test AD4 allumer ? »").wait_for()
        b.check(True, "même champ changé des deux côtés : l'autre valeur est dite")
        # On continue de taper pendant que la dernière version arrive
        sql("UPDATE equipe_tache SET titre = 'Test AD4 allumer' WHERE titre = 'Test AD4 allumer ?'")
        fen.get_by_role("button", name="Enregistrer").click()
        fen.get_by_text("Rien n’a été enregistré").wait_for()
        lentes = []
        p.route("**/api/taches/*-*", lambda r: lentes.append(r))
        fen.get_by_role("button", name="Reprendre la dernière version").click()
        while not lentes:
            p.wait_for_timeout(50)
        fen.get_by_label("Détail").fill("tapé entre-temps")
        for r in lentes:
            r.continue_()
        fen.get_by_text("Dernière version reprise").wait_for()
        p.unroute("**/api/taches/*-*")
        b.check(fen.get_by_label("Détail").input_value() == "tapé entre-temps", "tapé pendant la reprise : gardé")
        b.check(p.evaluate("document.activeElement !== document.body"), "la reprise garde le focus dans la fenêtre")
        fen.get_by_label("Détail").fill("")
        sql(f"DELETE FROM admin_session WHERE account_id = (SELECT id FROM admin_account WHERE email = '{EMAIL}')")
        fen.get_by_role("button", name="Enregistrer").click()
        titre(p, "Connexion")
        identifiants(p, MDP)
        p.get_by_label("Code à 6 chiffres").fill(otp(cle, 1))
        p.get_by_role("button", name="Se connecter").click()
        fen.get_by_label("Titre").wait_for()
        b.check(fen.get_by_label("Titre").input_value() == "Test AD4 éteindre", "session expirée fenêtre ouverte : reconnexion possible, saisie gardée")
        fen.get_by_label("Titre").fill("Test AD4 allumer")  # la valeur lue : plus rien à perdre, aucune question
        fen.get_by_role("button", name="Fermer").click()
        fen.wait_for(state="detached")
        p.wait_for_url(lambda u: "tache=" not in u)
        b.check(True, "fermer la fiche nettoie l'adresse")

        # Un lien lent ne prend pas la place d'une fiche ouverte entre-temps
        tache = sql("SELECT id FROM equipe_tache WHERE titre = 'Test AD4 allumer'").strip()
        lentes = []
        p.route(f"**/api/taches/{tache}", lambda r: lentes.append(r))
        p.goto(URL + f"taches?tache={tache}")
        p.get_by_role("button", name="Nouvelle tâche").click()
        fen.get_by_label("Titre").fill("Test AD4 autre")
        while not lentes:
            p.wait_for_timeout(50)
        with p.expect_response(f"**/api/taches/{tache}"):
            for r in lentes:
                r.continue_()
        p.unroute(f"**/api/taches/{tache}")
        p.wait_for_timeout(300)
        b.check(fen.get_by_role("heading").inner_text() == "Nouvelle tâche", "lien lent : la nouvelle tâche reste la nouvelle tâche")
        fen.get_by_role("button", name="Créer la tâche").click()
        message.get_by_text("Tâche créée.").wait_for()
        b.check(sql("SELECT count(*) FROM equipe_tache WHERE titre IN ('Test AD4 allumer', 'Test AD4 autre')").strip() == "2", "rien d'écrasé")

        # Lot supprimé pendant la saisie, projet archivé, mois abîmé, focus
        p.goto(URL + "taches?q=ad4+autre")
        carte = p.locator(".colonnes li", has_text="Test AD4 autre")
        carte.get_by_role("button").click()
        fen.get_by_label("Lot").select_option(label="Digue")
        fen.get_by_role("button", name="Enregistrer").click()
        carte.get_by_text("Digue").wait_for()
        carte.get_by_role("button").click()
        fen.get_by_label("Détail").fill("à garder")
        fen.get_by_label("État").select_option("en_cours")
        sql("DELETE FROM equipe_lot WHERE nom = 'Digue' AND projet_id IN (SELECT id FROM equipe_projet WHERE nom LIKE 'Test AD4%')")
        fen.get_by_role("button", name="Enregistrer").click()
        fen.get_by_text("Ce lot n’existe plus.").wait_for()
        fen.get_by_role("button", name="Reprendre la dernière version").click()
        fen.get_by_text("Dernière version reprise").wait_for()
        fen.get_by_role("button", name="Enregistrer").click()
        p.locator("[data-statut=en_cours]").get_by_text("Test AD4 autre").wait_for()
        b.check(sql("SELECT description FROM equipe_tache WHERE titre = 'Test AD4 autre'").strip() == "à garder", "lot supprimé pendant la saisie : enregistrée quand même")
        p.wait_for_function("document.activeElement.textContent.includes('Test AD4 autre')")
        b.check(True, "carte déplacée par la fiche : le focus la suit")
        carte.get_by_role("button").click()
        fen.get_by_role("button", name="Supprimer").click()
        fen.get_by_role("button", name="Garder").click()
        b.check(p.evaluate("document.activeElement.textContent") == "Supprimer", "« Garder » rend le focus")
        fen.get_by_role("button", name="Fermer").click()
        p.goto(projet)
        p.get_by_role("button", name="Archiver").click()
        p.get_by_text("Projet archivé.").wait_for()
        p.locator(".lots").get_by_role("link").click()
        p.wait_for_url("**lot=**")
        p.locator(".filtres select", has_text="Phare").wait_for()
        choisi = lambda x: x.evaluate("s => s.selectedOptions[0].text")
        b.check(choisi(p.locator(".filtres select", has_text="Phare")) == "Phare", "lot archivé : le filtre le nomme")
        p.get_by_role("button", name="Nouvelle tâche").click()
        b.check(choisi(fen.get_by_label("Lot")) == "Aucun", "et rien n'y entre")
        fen.get_by_role("button", name="Fermer").click()
        p.goto(URL + "taches?vue=calendrier&mois=abc")
        p.locator(".calendrier").wait_for()
        b.check(True, "mois abîmé dans l'adresse : le mois en cours")

        # 4. Notes
        menu(p, "Notes et idées")
        p.get_by_role("button", name="Nouvelle note").click()
        fen.get_by_label("Titre").fill("Test AD4 veilleur")
        fen.get_by_label("Texte").fill("Qui garde le phare ?\nÀ voir à deux.")
        fen.get_by_label("Étiquette").fill("Test AD4")
        fen.get_by_role("button", name="Garder la note").click()
        p.get_by_role("group", name="Étiquette").get_by_role("button", name="Test AD4").click()
        p.wait_for_url("**etiquette=**")
        note = p.locator(".notes li", has_text="Test AD4 veilleur")
        note.get_by_role("button", name="Transformer").click()
        note.get_by_role("link", name="Voir la tâche").wait_for()
        p.get_by_role("link", name="La compléter").click()
        fen.get_by_label("Titre").wait_for()
        b.check(fen.get_by_label("Titre").input_value() == "Test AD4 veilleur" and "à deux" in fen.get_by_label("Détail").input_value(), "la tâche reprend la note")
        fen.get_by_role("button", name="Supprimer").click()
        fen.get_by_role("button", name="Supprimer définitivement").click()
        message.get_by_text("Tâche supprimée.").wait_for()
        menu(p, "Notes et idées")
        note.get_by_role("button", name="Transformer").wait_for()
        b.check(True, "tâche supprimée : la note reste")

        # 5. Journal
        menu(p, "Journal")
        p.get_by_label("Quoi").select_option("equipe")
        p.wait_for_url("**categorie=equipe**")
        p.get_by_text("a supprimé la tâche").wait_for()
        t = p.locator("table").inner_text()
        b.check("à faire → en cours" in t and "a créé le lot" in t and "a écrit la note" in t, "l'équipe au journal")
        p.locator("tbody tr", has_text="a créé la tâche Test AD4 allumer").get_by_role("link").click()
        fen.get_by_label("Titre").wait_for()
        b.check(True, "la ligne du journal ouvre la tâche")

        for largeur in (1440, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            for chemin, h in (("taches", "Tâches"), ("taches?vue=calendrier&mois=2027-01", "Tâches"), ("projets", "Projets"), (projet.replace(URL, ""), "Test AD4 projet"), ("notes", "Notes et idées")):
                p.goto(URL + chemin)
                titre(p, h)
                p.wait_for_timeout(400)
                b.check(p.evaluate("document.documentElement.scrollWidth") <= largeur, f"aucun débordement : {chemin.split('/')[0]} à {largeur}")
        # Refus attendus (401, 409) mis à part, aucune erreur de page.
        reste = [e for e in b.erreurs if "Failed to load resource" not in e]
        b.check(not reste, f"aucune erreur JavaScript {reste[:2]}")
finally:
    ranger()
