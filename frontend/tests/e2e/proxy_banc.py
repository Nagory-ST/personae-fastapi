"""Proxy de BANC qui reproduit le Caddyfile de production (outillage de test).

Même règle que `proxy/Caddyfile` : `/api/*` vers l'API, le reste vers Next, en
conservant l'en-tête `Host` (Caddy le conserve aussi). Sans lui, le contrôle
d'origine de l'API et le cookie de session ne seraient pas testés dans les
conditions réelles. Lancement : `uvicorn proxy_banc:app --port 8080`.
"""

import os
from http.cookiejar import CookieJar, DefaultCookiePolicy

import httpx

API = os.environ.get("BANC_API", "http://127.0.0.1:8000")
WEB = os.environ.get("BANC_WEB", "http://127.0.0.1:3001")
SAUT = {"connection", "keep-alive", "transfer-encoding", "upgrade", "te", "trailer"}
# Aucun cookie retenu : sinon le proxy rejoue la session du premier connecté pour
# TOUS les navigateurs, ce que Caddy ne fait pas (trouvé au lot AD1).
client = httpx.AsyncClient(timeout=30, cookies=CookieJar(DefaultCookiePolicy(allowed_domains=[])))


async def app(scope, receive, send):
    if scope["type"] != "http":
        return
    corps = b""
    while True:
        message = await receive()
        corps += message.get("body", b"")
        if not message.get("more_body"):
            break
    chemin = scope["path"] + ("?" + scope["query_string"].decode() if scope["query_string"] else "")
    cible = (API if scope["path"].startswith("/api/") else WEB) + chemin
    entetes = [(k.decode(), v.decode()) for k, v in scope["headers"]]
    requete = client.build_request(scope["method"], cible, headers=entetes, content=corps)
    reponse = await client.send(requete, stream=True)
    await send(
        {
            "type": "http.response.start",
            "status": reponse.status_code,
            "headers": [
                (k.encode(), v.encode())
                for k, v in reponse.headers.multi_items()
                if k.lower() not in SAUT
            ],
        }
    )
    async for morceau in reponse.aiter_raw():
        await send({"type": "http.response.body", "body": morceau, "more_body": True})
    await send({"type": "http.response.body", "body": b""})
    await reponse.aclose()
