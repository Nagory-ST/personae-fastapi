"""Outils communs aux parcours de la console (compte de banc, OTP, SQL).

Prérequis : Personae sur :8080, la console sur :8081, l'un et l'autre avec leur
rôle de base. Le compte admin est créé par la vraie commande, puis retiré.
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
    return subprocess.run(["psql", dsn, "-Atqc", ordre], check=True, stdout=subprocess.PIPE, text=True).stdout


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




def ouvrir(p):
    """Compte neuf activé, console ouverte. Renvoie la clé OTP."""
    nettoyer()
    provisoire = re.search(r"24 h\) : (\S+)", cli("creer", "--email", EMAIL, "--nom", "Kévin")).group(1)
    p.goto(URL)
    titre(p, "Connexion")
    identifiants(p, provisoire)
    titre(p, "Activer votre compte")
    p.get_by_text("Impossible de scanner ?").click()
    cle = p.locator(".qr code").inner_text().replace(" ", "")
    p.get_by_label("Nouveau mot de passe").fill(MDP)
    p.get_by_label("Le même, une seconde fois").fill(MDP)
    p.get_by_label("Code à 6 chiffres").fill(otp(cle, -1))
    p.get_by_role("button", name="Activer").click()
    p.get_by_label("Je les ai mis en lieu sûr").check()
    p.get_by_role("button", name="Entrer dans la console").click()
    titre(p, "Tableau de bord")
    return cle
