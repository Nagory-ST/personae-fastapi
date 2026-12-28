"""Client des API Wikimedia : une requête à la fois, sans insister.

Règles suivies (API:Etiquette, politique User-Agent) : contact dans l'en-tête,
aucun appel en parallèle, ``maxlag``, ``Retry-After`` respecté. Une réponse déjà
reçue est relue sur le disque : relancer l'import ne redemande rien.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path
from urllib.parse import quote

import httpx

WIKIDATA = "https://www.wikidata.org/w/api.php"
WIKIPEDIA = {
    "fr": "https://fr.wikipedia.org/w/api.php",
    "en": "https://en.wikipedia.org/w/api.php",
}
REPONSE_MAX = 40 * 1024 * 1024
PAUSE = 0.5
ESSAIS = 6
# Seules propriétés gardées. Un candidat peut être une personne (« Sheryl Crow » est
# aussi un album) : sa religion ou son orientation ne doivent même pas passer ici.
UTILES = frozenset(
    "P31 P50 P57 P58 P136 P144 P155 P161 P170 P175 P569 P570 P571 P577 P580"
    " P1113 P1476 P2047 P2437".split()
)
# Dates de vie : demandées pour l'équipe retenue, jamais écrites sur le disque.
VIE = frozenset(("P569", "P570"))
# Au-delà, on s'arrête proprement plutôt que d'attendre des heures.
ATTENTE_MAX = 90
# Refus qui passent en attendant. Le dernier : le moteur de recherche est surchargé.
PASSAGERES = ("maxlag", "ratelimited", "cirrussearch-too-busy-error")


class QuotaAtteint(Exception):
    """L'API demande d'attendre longtemps. Relancer plus tard reprend où on en était."""


class ApiIndisponible(Exception):
    pass


class Wikimedia:
    def __init__(
        self,
        contact: str,
        cache: Path | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        pause: float = PAUSE,
    ) -> None:
        self.requetes = 0
        self._cache, self._pause = cache, pause
        # `maxlag` protège surtout des écritures, et le retard annoncé dure parfois des
        # heures : après trois refus polis, on lit sans lui jusqu'à la fin.
        self._maxlag, self._refus = True, 0
        self._http = httpx.AsyncClient(
            headers={"User-Agent": f"PersonaeImport/1.0 ({contact})"},
            timeout=60,
            # Une redirection mènerait ailleurs que sur les hôtes écrits ici.
            follow_redirects=False,
            transport=transport,
        )

    async def __aenter__(self) -> Wikimedia:
        return self

    async def __aexit__(self, *_) -> None:
        await self._http.aclose()

    async def lire(
        self, url: str, garder: bool = True, brut: bool = False, **params: str | int
    ) -> dict:
        """``garder=False`` : ne rien écrire sur le disque. ``brut`` : ne rien retirer,
        donc jamais avec ``garder``."""
        if brut and garder:
            raise ValueError("une réponse brute ne s'écrit pas")
        envoi = {
            "format": "json",
            "formatversion": 2,
            **params,
        }
        cle = hashlib.sha256(
            json.dumps([url, envoi], sort_keys=True).encode()
        ).hexdigest()
        fichier = self._cache / f"{cle}.json" if self._cache and garder else None
        if fichier and fichier.exists():
            return json.loads(fichier.read_text(encoding="utf-8"))
        corps = await self._demander(url, envoi)
        if not brut:
            corps = _alleger(corps, garder)
        if fichier:
            # Écrit à côté puis renommé : une coupure ne laisse pas un fichier tronqué.
            provisoire = fichier.with_suffix(".tmp")
            provisoire.write_text(json.dumps(corps), encoding="utf-8")
            provisoire.replace(fichier)
        return corps

    async def _demander(self, url: str, envoi: dict) -> dict:
        dernier = ""
        for essai in range(ESSAIS):
            attente = 5.0 * 2**essai
            try:
                self.requetes += 1
                statut, entetes, brut = await self._telecharger(
                    url, envoi | ({"maxlag": 5} if self._maxlag else {})
                )
                await asyncio.sleep(self._pause)
                if statut == 200:
                    corps = json.loads(brut)
                    erreur = corps.get("error")
                    if not erreur:
                        return corps
                    if erreur.get("code") not in PASSAGERES:
                        raise ApiIndisponible(f"refus « {erreur.get('code')} »")
                    dernier = erreur["code"]
                    if dernier == "maxlag":
                        self._refus += 1
                        self._maxlag = self._refus < 3
                elif statut in (429, 500, 502, 503, 504):
                    dernier = f"HTTP {statut}"
                else:
                    raise ApiIndisponible(f"HTTP {statut}")
                demandee = entetes.get("retry-after", "")
                if demandee.isdigit():
                    attente = max(attente, float(demandee))
                    if float(demandee) > ATTENTE_MAX:
                        raise QuotaAtteint(f"{demandee} s d'attente demandées")
            except (httpx.HTTPError, json.JSONDecodeError) as e:
                dernier = type(e).__name__
            if essai < ESSAIS - 1:
                print(f"  {dernier} : nouvel essai dans {attente:.0f} s", flush=True)
                await asyncio.sleep(attente if self._pause else 0)
        if dernier in ("HTTP 429", "ratelimited"):
            raise QuotaAtteint("trop de requêtes")
        raise ApiIndisponible(dernier)

    async def _telecharger(self, url: str, envoi: dict):
        async with self._http.stream("GET", url, params=envoi or None) as r:
            recu = bytearray()
            async for bloc in r.aiter_bytes():
                recu += bloc
                if len(recu) > REPONSE_MAX:
                    raise ApiIndisponible("réponse démesurée")
            return r.status_code, r.headers, bytes(recu)

    async def image(self, url: str) -> bytes:
        """Un fichier de Wikimedia, et de nulle part ailleurs : les vignettes et les
        originaux ne sont pas toujours servis par le même hôte."""
        lue = httpx.URL(url)
        if lue.scheme != "https" or not lue.host.endswith(".wikimedia.org"):
            raise ApiIndisponible(f"adresse inattendue ({lue.host[:60]})")
        for essai in range(3):
            try:
                statut, _, octets = await self._telecharger(url, {})
            except httpx.HTTPError as e:
                raise ApiIndisponible(type(e).__name__) from None
            await asyncio.sleep(self._pause * 2)
            if statut == 200:
                return octets
            if statut != 429:
                break
            await asyncio.sleep(30 * (essai + 1) if self._pause else 0)
        if statut == 429:
            raise QuotaAtteint("trop d'images demandées")
        raise ApiIndisponible(f"HTTP {statut}")

    # --- Ce que l'import demande ------------------------------------------------------

    async def par_titres(self, langue: str, titres: list[str]) -> dict[str, str]:
        """Titre d'article → identifiant Wikidata, redirections suivies."""
        trouves: dict[str, str] = {}
        for lot in _lots(titres, 50):
            q = (
                await self.lire(
                    WIKIPEDIA[langue],
                    action="query",
                    prop="pageprops",
                    ppprop="wikibase_item|disambiguation",
                    redirects=1,
                    titles="|".join(lot),
                )
            ).get("query", {})
            vers = {
                x["from"]: x["to"]
                for x in (*q.get("normalized", []), *q.get("redirects", []))
            }
            pages = {
                p["title"]: p["pageprops"]["wikibase_item"]
                for p in q.get("pages", [])
                if "wikibase_item" in p.get("pageprops", {})
                and "disambiguation" not in p["pageprops"]
            }
            for titre in lot:
                arrivee, vus = titre, set()
                while arrivee in vers and arrivee not in vus:
                    vus.add(arrivee)
                    arrivee = vers[arrivee]
                if arrivee in pages:
                    trouves[titre] = pages[arrivee]
        return trouves

    async def chercher(self, titre: str, createur: str) -> list[str]:
        ids = []
        for langue in ("en", "fr"):
            r = await self.lire(
                WIKIDATA,
                action="wbsearchentities",
                search=titre[:250],
                language=langue,
                uselang=langue,
                type="item",
                limit=7,
            )
            ids += [x["id"] for x in r.get("search", [])]
        r = await self.lire(
            WIKIDATA,
            action="query",
            list="search",
            srsearch=f"{titre} {createur}"[:250],
            srnamespace=0,
            srlimit=5,
        )
        ids += [x["title"] for x in r.get("query", {}).get("search", [])]
        return list(dict.fromkeys(ids))

    async def entites(
        self, ids: list[str], props: str, garder: bool = True
    ) -> dict[str, dict]:
        """Une entité fusionnée est rendue sous l'identifiant demandé."""
        recues = {}
        taille = 25 if "claims" in props else 50
        for lot in _lots(ids, taille):
            r = await self.lire(
                WIKIDATA,
                garder,
                action="wbgetentities",
                ids="|".join(lot),
                props=props,
                languages="fr|en|mul",
                sitefilter="frwiki|enwiki",
            )
            brutes = r.get("entities", {})
            for i in lot:
                e = brutes.get(i) or next(
                    (
                        x
                        for x in brutes.values()
                        if (x.get("redirects") or {}).get("from") == i
                    ),
                    None,
                )
                if e and "missing" not in e:
                    # Un objet vide arrive parfois en liste vide.
                    recues[i] = {k: v for k, v in e.items() if v != []}
        return recues

    async def resumes(self, langue: str, titres: list[str]) -> dict[str, dict]:
        """Introduction des articles, en texte brut. 20 par requête au plus."""
        recus: dict[str, dict] = {}
        for lot in _lots(titres, 20):
            suite: dict = {}
            while True:
                r = await self.lire(
                    WIKIPEDIA[langue],
                    action="query",
                    prop="extracts|info",
                    exintro=1,
                    explaintext=1,
                    exlimit=20,
                    titles="|".join(lot),
                    **suite,
                )
                for p in r.get("query", {}).get("pages", []):
                    ligne = recus.setdefault(p["title"], {})
                    ligne["page"] = p.get("pageid") or ligne.get("page")
                    ligne["revision"] = p.get("lastrevid") or ligne.get("revision")
                    ligne["texte"] = p.get("extract") or ligne.get("texte")
                suite = r.get("continue") or {}
                if not suite:
                    break
        return recus


def _alleger(corps: dict, garder: bool) -> dict:
    """Retire d'une entité tout ce que l'import ne lit pas, références comprises."""
    voulues = UTILES - VIE if garder else UTILES
    for e in (corps.get("entities") or {}).values():
        claims = e.get("claims") or {}
        e["claims"] = {
            p: [{"mainsnak": x.get("mainsnak", {}), "rank": x.get("rank")} for x in xs]
            for p, xs in claims.items()
            if p in voulues
        }
    return corps


def _lots(x: list[str], n: int) -> list[list[str]]:
    """Par ``n`` au plus, et sans dépasser ce qu'une adresse peut contenir."""
    lots: list[list[str]] = []
    poids = 0
    for titre in dict.fromkeys(x):
        p = len(quote(titre)) + 3
        if not lots or len(lots[-1]) == n or poids + p > 5500:
            lots.append([])
            poids = 0
        lots[-1].append(titre)
        poids += p
    return lots
