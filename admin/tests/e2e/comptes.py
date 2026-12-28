"""Comptes, avis et journal (lot AD3), vus depuis la console ET par le membre concerné.

Mêmes prérequis que `catalogue.py`. Le compte Margaux est remis dans son état à la fin.
"""

import re

from outils import APPLI, URL, Banc, nettoyer, ouvrir, sql, titre


def ranger():
    # Margaux seulement : ce parcours ne doit pas lever une vraie sanction.
    sql("UPDATE app_user SET is_active = true, formule = 'gratuite' WHERE email = 'margaux@example.org'; UPDATE review SET status = 'publie', removal_reason = NULL WHERE status = 'retire' AND user_id = (SELECT id FROM app_user WHERE email = 'margaux@example.org')")
    nettoyer()


def menu(p, nom):
    p.get_by_role("navigation", name="Console").get_by_role("link", name=nom).click()
    titre(p, nom)


ranger()
try:
    with Banc(url=URL, sortie="/tmp/banc-captures-admin") as b:
        p = b.page()
        ouvrir(p)

        # Le membre, dans un autre navigateur
        ailleurs = p.context.browser.new_context()
        q = ailleurs.new_page()
        q.goto(APPLI + "connexion")
        q.get_by_role("button", name="margaux@example.org").click()
        q.locator("form button[type=submit]").first.click()
        q.wait_for_url(lambda u: "connexion" not in u)

        # 1. Liste et fiche
        menu(p, "Comptes")
        p.locator("tbody tr").nth(3).wait_for()
        b.check("example.org" not in p.locator("main").inner_text(), "aucune adresse dans la liste")
        p.get_by_label("Pseudo ou nom affiché").fill("margaux@example.org")
        p.get_by_text("Pour une adresse, utilisez").wait_for()
        p.wait_for_timeout(500)
        b.check("margaux" not in p.url and p.locator("tbody tr").count() == 4, "une adresse tapée dans le mauvais champ n'entre pas dans l'URL")
        p.get_by_label("Pseudo ou nom affiché").fill("")
        p.get_by_label("Adresse e-mail exacte").fill("personne@example.org")
        p.get_by_role("button", name="Trouver").click()
        p.get_by_text("Aucun compte à cette adresse.").wait_for()
        p.get_by_label("Adresse e-mail exacte").fill("margaux@example.org")
        p.get_by_role("button", name="Trouver").click()
        titre(p, "Margaux")
        b.check("example.org" not in p.url, "l'adresse cherchée n'est pas dans l'URL")
        b.check("margaux@" not in p.locator(".fiche").inner_text(), "adresse masquée sur la fiche")
        p.get_by_role("button", name="Afficher").click()
        p.get_by_text("margaux@example.org").wait_for()
        b.check(p.evaluate("document.activeElement.textContent") == "margaux@example.org", "le focus passe à l'adresse affichée")
        p.get_by_role("button", name="Passer en Prime").click()
        p.get_by_text("Formule Prime enregistrée.").wait_for()
        b.check("formule prime" in p.locator(".historique").inner_text(), "changement de formule dans l'historique")

        # 2. Retirer un avis : l'auteur voit le motif, les autres plus rien
        p.get_by_role("link", name="Voir", exact=True).click()
        titre(p, "Avis")
        p.get_by_label("Avec un texte").click()
        p.wait_for_url("**avec_texte=true**")
        p.get_by_text("D’un seul membre.").wait_for()
        # Tant qu'une note sans texte est là, c'est encore l'ancienne liste.
        p.get_by_text("Note sans texte.").first.wait_for(state="detached")
        ligne = p.locator(".avis li").first
        oeuvre = ligne.get_by_role("link").first
        nom, fiche = oeuvre.inner_text(), oeuvre.get_attribute("href")
        texte = ligne.locator(".texte").inner_text()
        ligne.get_by_role("button", name="Retirer l’avis").click()
        fen = p.get_by_role("dialog")
        b.check("Montré à l’auteur" in fen.inner_text(), "on sait qui lira le motif avant de l'écrire")
        fen.get_by_label("Motif").fill("Texte sans rapport avec l’œuvre")
        fen.get_by_role("button", name="Retirer l’avis").click()
        p.get_by_text("Avis retiré.").wait_for()
        p.get_by_role("button", name="Retirés 1", exact=True).click()
        p.locator(".avis li").nth(1).wait_for(state="detached")
        b.check("Retiré : Texte sans rapport" in p.locator(".avis li").inner_text(), "avis rangé dans « Retirés »")
        autre = p.context.new_page()
        autre.goto(URL.rstrip("/") + fiche)
        titre(autre, nom)
        public = autre.get_by_role("link", name="Voir sur Personae").get_attribute("href")
        autre.close()
        q.goto(public)
        q.get_by_text("Votre avis a été retiré").wait_for()
        t = q.locator("#avis").inner_text()
        b.check("Texte sans rapport" in t and t.count(texte[:40]) == 1, "l'auteur lit le motif et relit son texte, l'avis n'est plus publié")
        b.check(q.get_by_role("button", name="Modifier ma note").count() == 0, "l'auteur ne peut pas republier")
        visiteur = p.context.browser.new_context().new_page()
        visiteur.goto(public)
        visiteur.locator("#avis").wait_for()
        visiteur.wait_for_timeout(500)
        b.check("retiré" not in visiteur.locator("#avis").inner_text(), "un visiteur ne sait rien du retrait")
        p.get_by_role("button", name="Republier l’avis").click()
        fen.get_by_label("Motif").fill("Relu : rien à redire")
        fen.get_by_role("button", name="Republier").click()
        p.get_by_text("Avis republié.").wait_for()
        q.reload()
        q.get_by_role("button", name="Modifier ma note").wait_for()
        b.check(texte[:40] in q.locator("#avis").inner_text(), "avis republié, revenu à l'identique")

        # 3. Désactiver, réactiver
        menu(p, "Comptes")
        p.get_by_role("link", name="Margaux").click()
        titre(p, "Margaux")
        p.get_by_role("button", name="Désactiver").click()
        fen.get_by_label("Motif").fill("   ")
        fen.get_by_role("button", name="Désactiver").click()
        fen.get_by_text("Écrivez un motif.").wait_for()
        b.check(True, "motif vide refusé")
        fen.get_by_label("Motif").fill("Essai du banc")
        fen.get_by_role("button", name="Désactiver").click()
        p.get_by_text("Compte désactivé.").wait_for()
        q.goto(APPLI + "connexion")
        q.get_by_role("button", name="margaux@example.org").click()
        q.locator("form button[type=submit]").first.click()
        q.get_by_text("Ce compte a été désactivé").wait_for()
        b.check(True, "session coupée, connexion refusée avec une phrase claire")
        p.get_by_role("button", name="Réactiver").click()
        fen.get_by_label("Motif").fill("Fin de l’essai")
        fen.get_by_role("button", name="Réactiver").click()
        p.get_by_text("Compte réactivé.").wait_for()
        q.locator("form button[type=submit]").first.click()
        q.wait_for_url(lambda u: "connexion" not in u)
        b.check(True, "réactivé : la connexion repasse")
        ailleurs.close()

        # 4. Journal
        menu(p, "Journal")
        p.get_by_label("Quoi").select_option("communaute")
        p.wait_for_url("**categorie=communaute**")
        p.get_by_text("a réactivé un compte").wait_for()
        t = p.locator("table").inner_text()
        b.check("Margaux" not in t and "s’est connecté" not in t, "journal filtré, sans nom de membre")
        p.locator("tbody tr", has_text="a réactivé un compte").first.get_by_role("link").click()
        titre(p, "Margaux")
        b.check(True, "la ligne du journal ouvre la fiche")
        p.goto(URL + "journal?au=2020-01-01")
        p.get_by_text("Rien dans le journal avec ces filtres.").wait_for()
        p.get_by_label(re.compile("^Qui")).select_option("auto")
        p.wait_for_url("**automatique=true**")
        p.get_by_label(re.compile("^Qui")).select_option(label="Kévin")
        p.wait_for_url(lambda u: "acteur=" in u and "automatique" not in u)
        b.check(p.get_by_label("Au", exact=True).input_value() == "2020-01-01", "les filtres se cumulent")

        for largeur in (1440, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            for chemin, h in (("comptes", "Comptes"), ("avis", "Avis"), ("journal", "Journal")):
                p.goto(URL + chemin)
                titre(p, h)
                p.wait_for_timeout(300)
                b.check(p.evaluate("document.documentElement.scrollWidth") <= largeur, f"aucun débordement : {h} à {largeur}")
finally:
    ranger()
