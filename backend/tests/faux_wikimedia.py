"""Faux serveur Wikimedia : mêmes formes de réponse, contenu fabriqué.

Sert aux tests et à l'essai grandeur nature sur le banc, qui n'a pas accès à
Internet. Il ne prouve pas que le vrai service répond pareil : c'est le rôle du
premier ``--essai`` sur le poste.
"""

from __future__ import annotations

import httpx


def jour(v: str, precision: int = 11) -> dict:
    return {"time": f"{v}T00:00:00Z", "precision": precision, "timezone": 0}


def lien(qid: str) -> dict:
    return {"entity-type": "item", "id": qid}


def entite(qid: str, nom: str, alias=(), articles=None, **claims) -> dict:
    """``claims`` : P31="Q5", P577=[jour(…)], ou (valeur, rang)."""
    lus = {}
    for p, vs in claims.items():
        lus[p] = []
        for v in vs if isinstance(vs, list) else [vs]:
            v, rang = v if isinstance(v, tuple) else (v, "normal")
            v = lien(v) if isinstance(v, str) else v
            lus[p].append(
                {
                    "mainsnak": {
                        "snaktype": "value",
                        "property": p,
                        "datavalue": {"value": v},
                    },
                    "rank": rang,
                }
            )
    return {
        "id": qid,
        "type": "item",
        "labels": {"en": {"language": "en", "value": nom}},
        "aliases": {"en": [{"language": "en", "value": a} for a in alias]},
        # Vide, l'API rend une liste au lieu d'un objet.
        "claims": lus or [],
        "sitelinks": {
            f"{langue}wiki": {"site": f"{langue}wiki", "title": t}
            for langue, t in (articles or {}).items()
        },
    }


class FauxWikimedia:
    def __init__(self) -> None:
        self.entites: dict[str, dict] = {}
        self.textes: dict[tuple[str, str], str] = {}
        self.redirections: dict[str, str] = {}
        self.homonymies: set[str] = set()
        self.recus: list[httpx.Request] = []
        # Réponses à servir avant les vraies : pannes, quotas.
        self.pannes: list[httpx.Response] = []
        # Refus rendu à toute recherche dont le texte contient la clé : statut, ou code
        # d'erreur dans une réponse 200.
        self.recherches_refusees: dict[str, int | str] = {}

    def ajouter(self, e: dict, **textes: str) -> dict:
        self.entites[e["id"]] = e
        for langue, t in textes.items():
            self.textes[langue, e["sitelinks"][f"{langue}wiki"]["title"]] = t
        return e

    def nommer(self, **noms: str) -> None:
        for qid, nom in noms.items():
            self.entites.setdefault(qid, entite(qid, nom))

    @property
    def transport(self) -> httpx.MockTransport:
        return httpx.MockTransport(self._repondre)

    def _repondre(self, requete: httpx.Request) -> httpx.Response:
        self.recus.append(requete)
        if self.pannes:
            return self.pannes.pop(0)
        p = dict(requete.url.params)
        cherche = p.get("search") or p.get("srsearch") or ""
        for cle, refus in self.recherches_refusees.items():
            if cherche and cle in cherche:
                if isinstance(refus, int):
                    return httpx.Response(refus)
                return httpx.Response(200, json={"error": {"code": refus}})
        langue = requete.url.host.split(".")[0]
        if p["action"] == "wbgetentities":
            ids = p["ids"].split("|")
            assert len(ids) <= 50
            props = p["props"].split("|")
            return httpx.Response(
                200,
                json={
                    "entities": {
                        i: {
                            k: v
                            for k, v in self.entites[i].items()
                            if k in ("id", "type", *props)
                        }
                        if i in self.entites
                        else {"id": i, "missing": ""}
                        for i in ids
                    }
                },
            )
        if p["action"] == "wbsearchentities":
            trouves = [
                {"id": i}
                for i, e in self.entites.items()
                if p["search"].lower() in e["labels"]["en"]["value"].lower()
            ]
            return httpx.Response(200, json={"search": trouves[: int(p["limit"])]})
        if p.get("list") == "search":
            return httpx.Response(200, json={"query": {"search": []}})
        titres = p["titles"].split("|")
        if p["prop"] == "pageprops":
            assert len(titres) <= 50
            return httpx.Response(200, json={"query": self._pages(langue, titres)})
        assert len(titres) <= 20
        return httpx.Response(
            200,
            json={
                "query": {
                    "pages": [
                        {
                            "pageid": 1000 + abs(hash(t)) % 10**6,
                            "title": t,
                            "lastrevid": 77,
                            "extract": self.textes.get((langue, t), ""),
                        }
                        for t in titres
                    ]
                }
            },
        )

    def _pages(self, langue: str, titres: list[str]) -> dict:
        par_article = {
            e["sitelinks"][f"{langue}wiki"]["title"]: i
            for i, e in self.entites.items()
            if f"{langue}wiki" in (e["sitelinks"] or {})
        }
        pages, renvois = [], []
        for t in titres:
            vers = self.redirections.get(t, t)
            if vers != t:
                renvois.append({"from": t, "to": vers})
            if vers in self.homonymies:
                props = {"disambiguation": "", "wikibase_item": "Q1"}
                pages.append({"pageid": 1, "title": vers, "pageprops": props})
            elif vers in par_article:
                props = {"wikibase_item": par_article[vers]}
                pages.append({"pageid": 2, "title": vers, "pageprops": props})
            else:
                pages.append({"title": vers, "missing": True})
        return {"pages": pages, "redirects": renvois}
