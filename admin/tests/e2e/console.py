"""Parcours de connexion de la console dans un vrai navigateur (lot AD1)."""

import re

from outils import APPLI, EMAIL, MDP, URL, Banc, cli, identifiants, nettoyer, otp, sql, titre

nettoyer()
provisoire = re.search(r"24 h\) : (\S+)", cli("creer", "--email", EMAIL, "--nom", "Banc")).group(1)
try:
    with Banc(url=URL, sortie="/tmp/banc-captures-admin") as b:
        p = b.page()

        # 1. Le lien : seulement pour les comptes désignés, et il ne connecte à rien
        def connecter(email, nom):
            p.goto(APPLI + "connexion")
            p.fill('input[type="email"]', email)
            p.fill('input[type="password"]', "demo-personae-2026")
            p.click('button[type="submit"]')
            p.wait_for_url(lambda u: "connexion" not in u)
            p.locator(".compte-bouton", has_text=nom).wait_for()

        connecter("margaux@example.org", "Margaux")
        b.check(p.locator(".entete-console").count() == 0, "aucun lien pour un compte ordinaire")
        connecter("alexandre@example.org", "Alexandre")
        lien = p.locator(".entete-console")
        b.check(lien.count() == 1, "lien Console pour un compte désigné")
        a, c = lien.bounding_box(), p.locator(".compte-bouton").bounding_box()
        b.check(0 <= c["x"] - (a["x"] + a["width"]) < 24, "le lien touche le profil")
        with p.context.expect_page() as nouvelle:
            lien.click()
        q = nouvelle.value
        titre(q, "Connexion")
        b.check(q.url == URL, f"la console s'ouvre sur sa page de connexion ({q.url})")
        q.close()

        # 2. Les identifiants Personae ne valent rien ici
        p.goto(URL)
        titre(p, "Connexion")
        p.get_by_label("Adresse électronique").fill("alexandre@example.org")
        p.get_by_label("Mot de passe", exact=True).fill("demo-personae-2026")
        p.get_by_role("button", name="Continuer").click()
        p.get_by_text("Identifiants incorrects.").wait_for()
        b.check(True, "compte Personae refusé par la console")

        # 3. Activation
        identifiants(p, provisoire)
        titre(p, "Activer votre compte")
        p.locator(".qr img").wait_for()
        b.check(p.locator(".qr img").evaluate("i => i.naturalWidth") > 100, "QR code dessiné")
        p.locator(".qr").screenshot(path="/tmp/banc-captures-admin/qr.png")
        p.get_by_text("Impossible de scanner ?").click()
        cle = p.locator(".qr code").inner_text().replace(" ", "")
        p.get_by_label("Nouveau mot de passe").fill(MDP)
        p.get_by_label("Le même, une seconde fois").fill("autre-chose-de-long")
        p.get_by_label("Code à 6 chiffres").fill(otp(cle, -1))
        p.get_by_role("button", name="Activer").click()
        p.get_by_text("Les deux mots de passe sont différents.").wait_for()
        b.check(True, "mots de passe différents signalés")
        p.get_by_label("Le même, une seconde fois").fill(MDP)
        p.get_by_role("button", name="Activer").click()
        titre(p, "Vos codes de secours")
        codes = p.locator(".codes li").all_inner_texts()
        b.check(len(set(codes)) == 8, "huit codes de secours")
        b.check(p.get_by_role("button", name="Entrer dans la console").is_disabled(), "il faut confirmer les avoir rangés")
        p.get_by_label("Je les ai mis en lieu sûr").check()
        p.get_by_role("button", name="Entrer dans la console").click()
        titre(p, "Tableau de bord")
        etat = p.get_by_role("region", name="État")
        etat.get_by_text("En marche").nth(1).wait_for()
        t = etat.inner_text()
        b.check("Personae" in t and "Console" in t and "À jour" in t, "état : les deux services en marche, base à jour")
        b.check("Sauvegarde" in t and "Aucune" in t, "l'absence de sauvegarde est dite")
        n = sql("SELECT count(*) FROM work WHERE work_type_code = 'film' AND deleted_at IS NULL").strip()
        ligne = p.get_by_role("region", name="Dans Personae").get_by_role("listitem").filter(has_text="Film")
        b.check(ligne.locator("strong").inner_text() == n, "nombre de films lu dans la base")
        ligne.get_by_role("link").click()
        p.wait_for_url("**oeuvres?type=film**")
        p.get_by_text(f"{n} œuvres").first.wait_for()
        b.check(True, "un chiffre mène à sa liste")
        p.goto(URL)
        titre(p, "Tableau de bord")
        p.get_by_role("link", name="Tout le journal").click()
        titre(p, "Journal")
        p.locator("tbody tr").first.wait_for()
        b.check("a activé son compte" in p.locator("table").inner_text(), "activation au journal")
        b.check(codes[0] not in p.content(), "les codes ne sont plus affichés")

        # 4. Rechargement, déconnexion, retour avec le code OTP
        p.reload()
        titre(p, "Journal")
        p.get_by_role("button", name="Se déconnecter").click()
        titre(p, "Connexion")
        identifiants(p, MDP)
        titre(p, "Code de vérification")
        p.reload()  # l'étape survit au rechargement, sans rien ouvrir
        titre(p, "Code de vérification")
        p.get_by_label("Code à 6 chiffres").fill("000000")
        p.get_by_role("button", name="Se connecter").click()
        p.get_by_text("Code incorrect ou déjà utilisé.").wait_for()
        b.check(p.get_by_label("Code à 6 chiffres").input_value() == "", "code faux : champ vidé")
        p.get_by_label("Code à 6 chiffres").fill(otp(cle))
        p.get_by_role("button", name="Se connecter").click()
        titre(p, "Journal")
        t = p.locator("table").inner_text()
        b.check("Échec de connexion" in t and "s’est connecté" in t, "échec et réussite au journal")

        # 5. Session coupée côté serveur → retour à la connexion
        sql(f"UPDATE admin_session SET expire_le = now() WHERE account_id = (SELECT id FROM admin_account WHERE email = '{EMAIL}')")
        p.goto(URL)
        titre(p, "Connexion")
        b.check(True, "session finie : connexion redemandée")

        # 6. Téléphone perdu
        identifiants(p, MDP)
        titre(p, "Code de vérification")
        p.get_by_role("button", name="Téléphone perdu").click()
        p.get_by_role("textbox", name="Code de secours").fill(codes[0].lower())
        p.get_by_role("button", name="Se connecter").click()
        titre(p, "Tableau de bord")
        p.goto(URL + "journal")
        titre(p, "Journal")
        p.locator("tbody tr").first.wait_for()
        b.check("avec un code de secours" in p.locator("table").inner_text(), "code de secours accepté et journalisé")

        # 7. Cookie, page inconnue, largeur de téléphone
        cookie = next(x for x in p.context.cookies() if x["name"] == "personae_admin")
        b.check(cookie["httpOnly"] and cookie["sameSite"] == "Strict", "cookie httpOnly et Strict")
        for largeur in (1440, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            for chemin, h in (("", "Tableau de bord"), ("journal", "Journal")):
                p.goto(URL + chemin)
                titre(p, h)
                p.wait_for_timeout(300)
                b.check(p.evaluate("document.documentElement.scrollWidth") <= largeur, f"aucun débordement : {h} à {largeur}")
        # Un tableau occupe toute la largeur du contenu.
        p.set_viewport_size({"width": 1440, "height": 900})
        for chemin in ("journal", "oeuvres", "personnes", "comptes"):
            p.goto(URL + chemin)
            p.locator("table").wait_for()
            r = p.evaluate("document.querySelector('table').getBoundingClientRect().width / document.querySelector('#contenu h1').parentElement.getBoundingClientRect().width")
            b.check(r > 0.85, f"tableau en pleine largeur : {chemin} ({r:.0%})")
finally:
    nettoyer()
