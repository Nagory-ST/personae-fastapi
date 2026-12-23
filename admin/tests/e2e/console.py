"""Parcours de la console dans un vrai navigateur (lot AD1), sur le banc commun.

Prérequis : Personae sur :8080, la console sur :8081, l'un et l'autre avec leur
rôle de base. Crée un compte admin par la vraie commande puis le retire.
"""

import base64
import hashlib
import hmac
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.environ["CHARTE_SCRIPTS"])
from banc_test import Banc  # noqa: E402

APPLI, URL = "http://127.0.0.1:8080/", "http://127.0.0.1:8081/"
EMAIL, MDP = "test-ad1-e2e@example.org", "phrase-de-passe-du-banc"
BACKEND = os.path.join(os.path.dirname(__file__), "../../../backend")


def cli(*args):
    env = {**os.environ, "POSTGRES_USER": "personae_admin", "POSTGRES_PASSWORD": os.environ["POSTGRES_ADMIN_PASSWORD"]}
    return subprocess.run([os.environ.get("PYTHON_BACKEND", sys.executable), "-m", "app.admin.cli", *args], cwd=BACKEND, env=env, capture_output=True, text=True, check=True).stdout


def sql(ordre):
    dsn = f"postgresql://{os.environ['POSTGRES_USER']}:{os.environ['POSTGRES_PASSWORD']}@127.0.0.1:{os.environ.get('POSTGRES_PORT', '5433')}/{os.environ['POSTGRES_DB']}"
    subprocess.run(["psql", dsn, "-qc", ordre], check=True)


def nettoyer():
    sql(f"DELETE FROM admin_action_log WHERE actor_id IN (SELECT id FROM admin_account WHERE email = '{EMAIL}'); DELETE FROM admin_account WHERE email = '{EMAIL}'; DELETE FROM admin_essai WHERE cle = encode(sha256('mdp:alexandre@example.org'), 'hex')")


def otp(cle, decalage=0):
    """Calcul indépendant du code de l'application : comme le ferait le téléphone."""
    if time.time() % 30 > 25:  # laisser le temps de saisir avant la tranche suivante
        time.sleep(30 - time.time() % 30)
    h = hmac.new(base64.b32decode(cle), (int(time.time()) // 30 + decalage).to_bytes(8, "big"), hashlib.sha1).digest()
    i = h[-1] & 15
    return f"{(int.from_bytes(h[i:i+4], 'big') & 0x7FFFFFFF) % 10**6:06d}"


def titre(p, texte):
    p.get_by_role("heading", name=texte, exact=True).wait_for(timeout=8000)


def identifiants(p, mdp):
    p.get_by_label("Adresse électronique").fill(EMAIL)
    p.get_by_label("Mot de passe", exact=True).fill(mdp)
    p.get_by_role("button", name="Continuer").click()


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
        titre(p, "Journal")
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
        titre(p, "Journal")
        b.check("avec un code de secours" in p.locator("table").inner_text(), "code de secours accepté et journalisé")

        # 7. Cookie, page inconnue, largeur de téléphone
        cookie = next(x for x in p.context.cookies() if x["name"] == "personae_admin")
        b.check(cookie["httpOnly"] and cookie["sameSite"] == "Strict", "cookie httpOnly et Strict")
        for largeur in (1440, 390):
            p.set_viewport_size({"width": largeur, "height": 900})
            p.goto(URL)
            titre(p, "Journal")
            b.check(p.evaluate("document.documentElement.scrollWidth") <= largeur, f"aucun débordement à {largeur}")
finally:
    nettoyer()
