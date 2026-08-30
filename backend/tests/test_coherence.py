"""Cohérence des chiffres — CA-D3, le critère le plus dur de la démonstration.

Ces tests comparent **ce que l'API affiche** à **ce que la base contient**, par
une requête SQL indépendante. Ils n'existent pas pour vérifier que le code
tourne : ils existent parce que le défaut n°1 des maquettes était que la même
donnée valait 124 sur un écran, 127 sur un autre et 342 sur un troisième.

Le public de la démonstration connaît le produit. Une contradiction se voit en
trois secondes et rend tout le reste suspect. C'est le seul défaut qu'on ne
peut pas rattraper en séance.
"""

from __future__ import annotations

from decimal import Decimal

import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

pytestmark = pytest.mark.integration


async def test_moyenne_de_fiche_correspond_a_la_base(
    client: AsyncClient, session: AsyncSession
) -> None:
    """La moyenne affichée sur une fiche est celle que calcule la base."""
    reponse = await client.get("/works/blade-runner")
    assert reponse.status_code == 200
    fiche = reponse.json()

    attendu = (
        await session.execute(
            text("""
            SELECT round(avg(r.rating), 1), count(r.id)
            FROM review r JOIN work w ON w.id = r.work_id
            WHERE w.attributes->>'slug' = 'blade-runner' AND r.status = 'publie'
            """)
        )
    ).one()

    assert Decimal(str(fiche["rating_average"])) == attendu[0]
    assert fiche["rating_count"] == attendu[1]


async def test_distribution_totalise_le_nombre_d_avis(client: AsyncClient) -> None:
    """La somme de l'histogramme égale le compteur affiché à côté.

    Un histogramme qui ne totalise pas son propre compteur est exactement le
    genre de détail qu'un œil averti attrape.
    """
    fiche = (await client.get("/works/blade-runner")).json()
    somme = sum(tranche["nombre"] for tranche in fiche["distribution"])
    assert somme == fiche["rating_count"]
    # Les onze tranches sont toujours présentes, y compris vides.
    assert len(fiche["distribution"]) == 11


async def test_compteurs_du_profil_correspondent_a_la_base(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Chaque chiffre du profil est recalculé, aucun n'est stocké."""
    identifiant = (
        await session.execute(
            text("SELECT id FROM app_user WHERE pseudo = 'Alexandre'")
        )
    ).scalar_one()

    profil = (await client.get(f"/users/{identifiant}/profil")).json()

    attendu = (
        await session.execute(
            text("""
            SELECT
              (SELECT count(*) FROM review WHERE user_id = :u AND status = 'publie'),
              (SELECT count(*) FROM collection_entry WHERE user_id = :u),
              (SELECT count(*) FROM collection_entry WHERE user_id = :u AND status = 'consumed'),
              (SELECT count(*) FROM follow WHERE follower_id = :u),
              (SELECT count(*) FROM follow WHERE followee_id = :u)
            """),
            {"u": identifiant},
        )
    ).one()

    assert profil["nb_avis"] == attendu[0]
    assert profil["nb_collection"] == attendu[1]
    assert profil["nb_vus"] == attendu[2]
    assert profil["nb_abonnements"] == attendu[3]
    assert profil["nb_abonnes"] == attendu[4]


async def test_repartition_du_profil_totalise_la_collection(
    client: AsyncClient, session: AsyncSession
) -> None:
    """La répartition par domaine totalise le compteur de collection.

    C'est précisément le cas où les maquettes se contredisaient : un camembert
    dont les parts ne font pas le total affiché à côté.
    """
    identifiant = (
        await session.execute(
            text("SELECT id FROM app_user WHERE pseudo = 'Alexandre'")
        )
    ).scalar_one()
    profil = (await client.get(f"/users/{identifiant}/profil")).json()
    assert sum(profil["repartition"].values()) == profil["nb_collection"]


async def test_collection_filtree_annonce_le_total_de_ce_qu_elle_affiche(
    client_connecte: AsyncClient,
) -> None:
    """Un compteur au-dessus d'une liste filtrée compte la liste filtrée.

    Afficher « 58 séries » au-dessus de trois cartes est le défaut relevé dans
    les maquettes.
    """
    reponse = await client_connecte.get("/collection?type=book")
    assert reponse.status_code == 200
    donnees = reponse.json()
    assert donnees["total"] == len(donnees["items"])
    assert all(item["work"]["type"] == "book" for item in donnees["items"])


async def test_la_note_affichee_sur_la_carte_egale_celle_de_la_fiche(
    client: AsyncClient,
) -> None:
    """La même œuvre porte la même note, quel que soit l'écran qui l'affiche.

    Carte de l'accueil, carte de la liste, fiche détaillée : toutes passent par
    la même fonction de calcul. Ce test le vérifie de bout en bout.
    """
    liste = (await client.get("/works?type=film&limite=5")).json()
    assert liste["items"], "Le jeu de démonstration doit contenir des films."

    for carte in liste["items"]:
        fiche = (await client.get(f"/works/{carte['slug']}")).json()
        assert carte["rating_average"] == fiche["rating_average"], (
            f"{carte['title']} : la carte affiche {carte['rating_average']}, "
            f"la fiche {fiche['rating_average']}"
        )
        assert carte["rating_count"] == fiche["rating_count"]


async def test_le_nombre_d_oeuvres_d_une_personne_egale_sa_filmographie(
    client: AsyncClient, session: AsyncSession
) -> None:
    """Le compteur d'une fiche Personne correspond aux œuvres listées.

    Cas piégeux : quelqu'un qui est à la fois acteur et réalisateur d'un même
    film ne doit compter qu'une fois.
    """
    identifiant = (
        await session.execute(
            text("SELECT id FROM person WHERE full_name = 'Denis Villeneuve'")
        )
    ).scalar_one()
    fiche = (await client.get(f"/persons/{identifiant}")).json()

    distinctes = {
        oeuvre["id"] for oeuvres in fiche["filmographie"].values() for oeuvre in oeuvres
    }
    assert fiche["nb_oeuvres"] == len(distinctes)
