"""Tests de l'API : authentification, catalogue, pivot, écriture.

Les cas nominaux sont couverts, mais l'essentiel porte sur ce qui casse
d'habitude : les refus, les bornes, et le parcours exact de la démonstration.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.integration


# --------------------------------------------------------------------------
# Authentification — les refus d'abord
# --------------------------------------------------------------------------


async def test_ecrire_sans_etre_connecte_est_refuse(client: AsyncClient) -> None:
    reponse = await client.put("/works/dune-livre/avis", json={"rating": 9.0})
    assert reponse.status_code == 401


async def test_collection_sans_etre_connecte_est_refusee(client: AsyncClient) -> None:
    assert (await client.get("/collection")).status_code == 401


async def test_mauvais_mot_de_passe_est_refuse(client: AsyncClient) -> None:
    reponse = await client.post(
        "/auth/connexion",
        json={"email": "alexandre@example.org", "mot_de_passe": "faux-mot-de-passe"},
    )
    assert reponse.status_code == 401


async def test_compte_inexistant_donne_la_meme_erreur(client: AsyncClient) -> None:
    """Message identique pour un compte inconnu et un mot de passe faux.

    Les distinguer permettrait d'énumérer les comptes existants.
    """
    inconnu = await client.post(
        "/auth/connexion",
        json={"email": "personne@example.org", "mot_de_passe": "peu-importe-ici"},
    )
    faux = await client.post(
        "/auth/connexion",
        json={"email": "alexandre@example.org", "mot_de_passe": "peu-importe-ici"},
    )
    assert inconnu.status_code == faux.status_code == 401
    assert inconnu.json()["detail"] == faux.json()["detail"]


async def test_connexion_puis_moi(client_connecte: AsyncClient) -> None:
    reponse = await client_connecte.get("/auth/moi")
    assert reponse.status_code == 200
    assert reponse.json()["pseudo"] == "Alexandre"


async def test_le_cookie_de_session_est_httponly(client: AsyncClient) -> None:
    """Le jeton ne doit pas être lisible par JavaScript (ADR D-12).

    Sans `HttpOnly`, la première faille XSS venue permet de l'exfiltrer.
    """
    reponse = await client.post(
        "/auth/connexion",
        json={"email": "margaux@example.org", "mot_de_passe": "demo-personae-2026"},
    )
    entete = reponse.headers.get("set-cookie", "")
    assert "personae_session" in entete
    assert "HttpOnly" in entete
    assert "SameSite=lax" in entete.replace("samesite", "SameSite")


# --------------------------------------------------------------------------
# Catalogue et pivot
# --------------------------------------------------------------------------


async def test_oeuvre_inexistante_renvoie_404(client: AsyncClient) -> None:
    assert (await client.get("/works/ce-film-nexiste-pas")).status_code == 404


async def test_le_pivot_livre_vers_adaptation_se_lit_dans_les_deux_sens(
    client: AsyncClient,
) -> None:
    """LE moment clé de la démonstration (étape 5 du scénario).

    Depuis le film on lit « Adapté de », depuis le livre « Adapté en ». Le lien
    n'est stocké qu'une fois : c'est l'affichage qui l'inverse.
    """
    film = (await client.get("/works/dune-2021")).json()
    liens_film = {r["label"]: r["work"]["slug"] for r in film["relations"]}
    assert liens_film.get("Adapté de") == "dune-livre"

    livre = (await client.get("/works/dune-livre")).json()
    liens_livre = {r["label"]: r["work"]["slug"] for r in livre["relations"]}
    assert liens_livre.get("Adapté en") == "dune-2021"


async def test_une_suite_n_est_pas_annoncee_a_l_envers(client: AsyncClient) -> None:
    """Blade Runner est SUIVI par 2049, pas précédé.

    Ce test existe parce que l'erreur a été commise : les codes de relation
    inverse étaient croisés, et la fiche annonçait le contraire de la vérité.
    """
    premier = (await client.get("/works/blade-runner")).json()
    liens = {r["label"]: r["work"]["slug"] for r in premier["relations"]}
    assert liens.get("Suivi par") == "blade-runner-2049"
    assert "Précédé par" not in liens

    suite = (await client.get("/works/blade-runner-2049")).json()
    assert {r["label"] for r in suite["relations"]} == {"Suite de"}


async def test_la_fiche_affiche_l_attribution_de_sa_source(client: AsyncClient) -> None:
    """L'attribution est due dès la démonstration (RG-23) — condition de licence."""
    fiche = (await client.get("/works/dune-2021")).json()
    assert fiche["sources"]
    assert fiche["sources"][0]["attribution_text"]


async def test_la_precision_de_date_est_transmise(client: AsyncClient) -> None:
    """Un livre connu à l'année près ne doit pas afficher un faux jour."""
    livre = (await client.get("/works/androides-moutons-electriques")).json()
    assert livre["date_precision"] == "year"
    film = (await client.get("/works/dune-2021")).json()
    assert film["date_precision"] == "day"


async def test_les_similaires_excluent_l_oeuvre_elle_meme(client: AsyncClient) -> None:
    fiche = (await client.get("/works/dune-2021")).json()
    assert all(s["slug"] != "dune-2021" for s in fiche["similaires"])


# --------------------------------------------------------------------------
# Recherche
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("terme", "attendu"),
    [
        ("etranger", "L'Étranger"),  # sans accent
        ("samourai", "Les Sept Samouraïs"),  # sans tréma
        ("la la land", "La La Land"),
    ],
)
async def test_la_recherche_ignore_accents_et_casse(
    client: AsyncClient, terme: str, attendu: str
) -> None:
    resultats = (await client.get(f"/search?q={terme}")).json()
    assert attendu in [o["title"] for o in resultats["oeuvres"]]


async def test_la_recherche_trouve_une_personne(client: AsyncClient) -> None:
    resultats = (await client.get("/search?q=villeneuve")).json()
    assert "Denis Villeneuve" in [p["full_name"] for p in resultats["personnes"]]


async def test_recherche_trop_courte_ne_ramene_rien(client: AsyncClient) -> None:
    """Sous deux caractères, une recherche ramènerait la moitié du catalogue."""
    resultats = (await client.get("/search?q=a")).json()
    assert resultats["total"] == 0


async def test_recherche_sans_resultat_reste_hors_ligne(client: AsyncClient) -> None:
    """En mode figé, une recherche infructueuse renvoie une liste vide.

    Elle ne tente aucun appel distant : c'est ce qui rend la démonstration
    insensible au réseau (ADR D-15 révisée).
    """
    reponse = await client.get("/search?q=zzzzqqqxyz")
    assert reponse.status_code == 200
    assert reponse.json()["total"] == 0


# --------------------------------------------------------------------------
# Écriture — le parcours de démonstration
# --------------------------------------------------------------------------


async def test_note_hors_bornes_est_refusee(client_connecte: AsyncClient) -> None:
    for note in (11, -1):
        reponse = await client_connecte.put(
            "/works/dune-livre/avis", json={"rating": note}
        )
        assert reponse.status_code == 422, f"la note {note} aurait dû être refusée"


async def test_note_trop_precise_est_refusee(client_connecte: AsyncClient) -> None:
    """L'échelle est au dixième (Q-06).

    Sans ce contrôle, 8,47 serait arrondi en silence et l'utilisateur verrait
    s'afficher autre chose que ce qu'il a saisi.
    """
    reponse = await client_connecte.put("/works/dune-livre/avis", json={"rating": 8.47})
    assert reponse.status_code == 422


async def test_noter_met_a_jour_la_moyenne_et_ne_cree_pas_de_doublon(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    """Étape 6 du scénario : noter en direct, la moyenne se recalcule."""
    avant = (await client_connecte.get("/works/kafka-sur-le-rivage")).json()

    premier = await client_connecte.put(
        "/works/kafka-sur-le-rivage/avis",
        json={"rating": 7.7, "body": "Essai de test."},
    )
    assert premier.status_code == 200

    # Renoter ne crée pas un second avis : c'est un PUT, il remplace.
    second = await client_connecte.put(
        "/works/kafka-sur-le-rivage/avis", json={"rating": 8.1}
    )
    assert second.status_code == 200
    assert second.json()["rating_count"] == premier.json()["rating_count"]

    apres = (await client_connecte.get("/works/kafka-sur-le-rivage")).json()
    assert apres["ma_note"] == "8.1"
    assert (
        apres["rating_average"] != avant["rating_average"] or avant["rating_count"] == 0
    )

    # On range derrière soi : les tests suivants doivent retrouver le jeu seedé.
    assert (
        await client_connecte.delete("/works/kafka-sur-le-rivage/avis")
    ).status_code == 200
    await session.rollback()


async def test_on_ne_peut_pas_se_suivre_soi_meme(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    identifiant = (
        await session.execute(
            text("SELECT id FROM app_user WHERE pseudo = 'Alexandre'")
        )
    ).scalar_one()
    reponse = await client_connecte.put(f"/users/{identifiant}/suivre")
    assert reponse.status_code == 400


async def test_un_avis_contenant_du_html_est_stocke_tel_quel(
    client_connecte: AsyncClient,
) -> None:
    """Le texte est stocké BRUT ; l'échappement se fait au rendu (ADR §3.7).

    Stocker de l'HTML échappé masquerait l'injection au lieu de la neutraliser,
    et rendrait le contenu inexploitable. La preuve d'échappement côté écran
    relève du lot L7.
    """
    # L'œuvre est choisie parmi celles que le compte de démonstration n'a PAS
    # notées : écrire sur une œuvre déjà notée écraserait l'avis du jeu, et le
    # nettoyage le supprimerait pour de bon (voir conftest).
    slug = "le-septieme-sceau"
    charge = "<script>alert('xss')</script>"
    reponse = await client_connecte.put(
        f"/works/{slug}/avis", json={"rating": 8.0, "body": charge}
    )
    assert reponse.status_code == 200
    assert reponse.json()["body"] == charge

    fiche = (await client_connecte.get(f"/works/{slug}")).json()
    assert fiche["mon_avis"] == charge

    await client_connecte.delete(f"/works/{slug}/avis")


# --------------------------------------------------------------------------
# Accueil
# --------------------------------------------------------------------------


async def test_accueil_visiteur_ne_montre_jamais_un_ecran_vide(
    client: AsyncClient,
) -> None:
    """Un visiteur sans abonnement reçoit une découverte, pas un fil vide."""
    accueil = (await client.get("/accueil")).json()
    assert accueil["selections"], "les sélections éditoriales doivent être seedées"
    assert accueil["activite"] == []
    assert accueil["decouverte"], "un fil vide doit être remplacé par une découverte"


async def test_accueil_connecte_montre_les_comptes_suivis(
    client_connecte: AsyncClient,
) -> None:
    accueil = (await client_connecte.get("/accueil")).json()
    assert accueil["activite"], "le compte de démonstration suit deux comptes"
    assert all(a["work"]["title"] for a in accueil["activite"])


# --------------------------------------------------------------------------
# Retrait — une sélection faite par erreur doit pouvoir se défaire
# --------------------------------------------------------------------------


async def test_ajouter_puis_retirer_de_la_collection_laisse_les_compteurs_justes(
    client_connecte: AsyncClient, session: AsyncSession
) -> None:
    """Le front bascule : cliquer sur le statut actif appelle DELETE.

    Ce test vérifie que l'aller-retour est propre : le compteur du profil
    monte de un puis redescend, la fiche ne porte plus de statut, et un second
    retrait est refusé (il n'y a plus rien à retirer). L'œuvre est choisie
    hors de la collection seedée du compte de démonstration.
    """
    slug = "le-septieme-sceau"
    identifiant = (
        await session.execute(
            text("SELECT id FROM app_user WHERE pseudo = 'Alexandre'")
        )
    ).scalar_one()

    avant = (await client_connecte.get(f"/users/{identifiant}/profil")).json()
    assert (await client_connecte.get(f"/works/{slug}")).json()[
        "mon_statut_collection"
    ] is None

    ajout = await client_connecte.put(
        f"/works/{slug}/collection", json={"statut": "consumed"}
    )
    assert ajout.status_code == 200
    pendant = (await client_connecte.get(f"/users/{identifiant}/profil")).json()
    assert pendant["nb_collection"] == avant["nb_collection"] + 1
    assert pendant["nb_vus"] == avant["nb_vus"] + 1
    assert (await client_connecte.get(f"/works/{slug}")).json()[
        "mon_statut_collection"
    ] == "consumed"

    retrait = await client_connecte.delete(f"/works/{slug}/collection")
    assert retrait.status_code == 200
    apres = (await client_connecte.get(f"/users/{identifiant}/profil")).json()
    assert apres["nb_collection"] == avant["nb_collection"]
    assert apres["nb_vus"] == avant["nb_vus"]
    assert (await client_connecte.get(f"/works/{slug}")).json()[
        "mon_statut_collection"
    ] is None

    # Plus rien à retirer : le refus est explicite, pas un 200 menteur.
    assert (
        await client_connecte.delete(f"/works/{slug}/collection")
    ).status_code == 404


async def test_retirer_sa_note_la_sort_de_la_moyenne(
    client_connecte: AsyncClient,
) -> None:
    """Une note posée par mégarde ne doit pas rester dans la moyenne."""
    slug = "le-septieme-sceau"
    avant = (await client_connecte.get(f"/works/{slug}")).json()
    assert avant["ma_note"] is None

    await client_connecte.put(f"/works/{slug}/avis", json={"rating": 2.0})
    pendant = (await client_connecte.get(f"/works/{slug}")).json()
    assert pendant["ma_note"] == "2.0"
    assert pendant["rating_count"] == avant["rating_count"] + 1

    assert (await client_connecte.delete(f"/works/{slug}/avis")).status_code == 200
    apres = (await client_connecte.get(f"/works/{slug}")).json()
    assert apres["ma_note"] is None
    assert apres["rating_count"] == avant["rating_count"]
    assert apres["rating_average"] == avant["rating_average"]


async def test_avis_par_pages(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une œuvre populaire a des milliers d'avis : la fiche n'en porte que les premiers."""
    monkeypatch.setattr("app.api.works.AVIS_PAR_PAGE", 2)
    slug = "blade-runner"
    fiche = (await client.get(f"/works/{slug}")).json()
    assert len(fiche["avis"]) == 2 < fiche["rating_count"]
    vus = list(fiche["avis"])
    while suite := (
        await client.get(f"/works/{slug}/avis", params={"decalage": len(vus)})
    ).json():
        vus += suite
    assert len({a["id"] for a in vus}) == len(vus) == fiche["rating_count"]
    for d in fiche["distribution"]:
        r = await client.get(f"/works/{slug}/avis", params={"tranche": d["tranche"]})
        assert len(r.json()) == min(2, d["nombre"])
    assert (await client.get("/works/rien/avis")).status_code == 404
