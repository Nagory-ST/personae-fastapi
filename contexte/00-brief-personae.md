---
projet: Personae
statut: CONSOLIDÉ le 30/08/2026 — pré-rempli depuis les sources, à corriger par Kévin
cree_le: 2026-08-19
consolide_le: 2026-08-25
sources: ex.txt (brief brut Kévin) · 9 maquettes page-html/ · décisions D-1→D-6 du 19/08 (docs/04-questions-arbitrage-kevin.md §A)
---

# Brief Personae — consolidé

> Ce fichier est la **source de vérité** du projet : le Général le lit en premier au kickoff.
> Il était resté un gabarit vide alors que les réponses existaient, dispersées dans `ex.txt` et dans les
> décisions du 19/08. Il est ici **consolidé, pas inventé** : chaque ligne porte son origine.
> **Kévin corrige directement dans ce fichier ce qui est faux.** Ce qui reste `[À TRANCHER]` est repris
> dans `docs/04-questions-arbitrage-kevin.md` §B — c'est ce qui bloque le projet.

## 1. Le produit en une phrase

Personae permet à **quelqu'un qui consomme de la culture (films, séries, livres)** de **tenir en un seul
endroit ce qu'il a vu et lu, le noter, en parler, et découvrir la suite par les œuvres ET par les
personnes** — sans avoir à jongler entre Letterboxd, Goodreads et Spotify.
[CONSOLIDÉ depuis `ex.txt` §Idée principale — reformulé, à valider par Kévin]

## 2. Le problème réel

Le contenu culturel consommé au quotidien est éparpillé par domaine : un outil pour les films, un autre
pour les livres, un autre pour la musique. **Le lien entre domaines n'existe nulle part** — qu'un film soit
l'adaptation d'un livre, qu'un auteur ait inspiré trois réalisateurs, aucun outil grand public ne le montre.
Aujourd'hui ça se résout à la main, ou pas du tout. [CONSOLIDÉ depuis `ex.txt` — à valider]

## 3. Utilisateur cible

⚠️ **Point structurant : Personae est une COMMANDE passée à NSG par un tiers** [DÉCLARÉ 19/08 par Kévin].
- **Public du prochain livrable (la démo)** : **le commanditaire**, partenaire de conception qui connaît
  le produit. Ni jury, ni prospect froid, ni grand public. [D-5]
- **Utilisateur final visé à terme** : grand public amateur de culture. Volume réaliste : **[INCONNU]**.
- **Rôle exact du commanditaire, propriété du produit, cadre contractuel : [À TRANCHER — Q-14 à Q-18].**

## 4. Périmètre de la DÉMO (ce qu'elle fait, limitée mais démontrable)

Cible = **démo pré-prod présentable**, pas un service exploité [D-1]. Domaines : **Films/Séries + Livres**,
personnes : **auteurs + acteurs** [D-2]. Détail : `docs/01-perimetre-V1.md` (F-01→F-15).

1. **Catalogue transversal 2 domaines** — fiches Œuvre riches + fiches Personne croisant films et livres.
2. **Le pivot livre ↔ adaptation** dans les deux sens — la promesse différenciante, le cœur de la démo.
3. **Contribuer** — noter /10, écrire un avis, tenir sa collection (vu / à voir / coup de cœur).
4. **Découvrir** — recherche titre/personne/genre, exploration par genre, similaires par métadonnées.
5. **Social minimal** — comptes, follow simple, fil chronologique des avis suivis. Zéro algorithme.

## 5. Explicitement HORS périmètre démo

- **Débats** (chat public par œuvre, groupes privés) — confirmé « arrivera plus tard » [D-3]
- **Musique, podcasts, vidéos, documentaires** — le modèle les accueillera sans refonte [D-2]
- Messages privés, amis/amis proches, notifications, épingles 48 h, badges, match de goûts
- Quiz hebdomadaire, traduction, recherche sémantique, moteur de reco autonome, jeux vidéo
- **Toute exposition réseau** (LAN, homelab, Internet), tout paiement, tout SaaS
→ Backlog raisonné avec conditions de réouverture : `docs/01-perimetre-V1.md` §3.

## 6. Données manipulées

- **Œuvres et personnes** : métadonnées factuelles réelles (TMDB / OpenLibrary), **textes réécrits maison**
  (jamais copiés — RG-27), **visuels** = jaquettes maison + visuels libres vérifiés, **zéro photo réelle
  de personne**. Contrainte de Kévin : « fictives ou réelles mais **libres de droit** » [D-6].
- **Comptes et avis de démo** : **entièrement fictifs**, zéro donnée personnelle réelle.
- **Où ça vit** : PostgreSQL en conteneur local, jeu de données seedé, versionné et déterministe.
- **Origine du jeu de démo : [À TRANCHER — Q-12]**. Reco : import unique puis **gel**, démo 100 % hors ligne.

## 7. Contraintes

- **Local uniquement**, Docker Desktop sur le PC de Kévin, **loopback strict**. Pas le homelab.
- **Démo hors ligne par construction** — aucune dépendance réseau pendant une présentation.
- **Budget 0 €.** Aucune licence commerciale, aucun hébergement, aucun achat engagé.
- **Un seul développeur à temps partiel** : alternance MG + BTS CIEL + CCA-F avant le 21/09/2026.
- **Aucune date promise** (P-VERITE). Charge estimée : ~12-18 sessions de travail.
- **DS-010** : deux chantiers actifs assumés (Site Web NSG + Personae) ; Personae passe en pause
  déclarée si le Site NSG re-mobilise.

## 8. Trajectoire

**Démo locale** (ici) → **application utilisable** → **site web** → **SaaS** [DÉCLARÉ par Kévin].
Ce qui change à chaque étape :
- *Démo → application* : RGPD self-service (Art. 17) devient dû au premier compte réel, signalement d'avis,
  états dégradés complets, import à la demande au lieu du jeu gelé.
- *Application → site* : **GATE PRODUCTION** entier (15 exigences — TLS, DNS, mentions légales réelles,
  sauvegarde restaurée, monitoring, secrets hors dépôt, CORS, rate-limit).
- *Site → SaaS* : **accord écrit TMDB obligatoire** (leur usage est non commercial sans accord),
  re-vérification OpenLibrary, obligations DSA de modération dès qu'il y a du contenu public de tiers,
  DPA si NSG est sous-traitant. **Modèle économique : [INCONNU].**

## 9. Ce qui existe DÉJÀ sur disque [PROUVÉ 30/08/2026]

| Chemin | Contenu | Nature |
|---|---|---|
| `contexte/ex.txt` | Brief brut de Kévin — produit complet à 5 ans (~19 chantiers) | Source |
| `contexte/ChatGPT Image 25 avr. 2026…png` | Planche visuelle — monogramme « P » cuivre | Source |
| `logo/ChatGPT Image 22 juin 2026…png` | Masque de théâtre doré — **utilisé par aucune maquette** | Source |
| `page-html/` × 9 | Accueil, Explorer, Collection, Fiche Œuvre, Fiche Personne, Profil, Quiz, Débats | Maquettes statiques |
| `docs/` × 7 | CDC v1.1, périmètre, ADR, plan, arbitrages, analyse DA, scénario démo | Cadrage |
| **Code applicatif** | **RIEN.** Aucun source, aucun compose, aucun dépôt git | — |

## 10. Critère de réussite de la démo

**« La démo est réussie si je peux dérouler devant le commanditaire, hors ligne et en moins de 15 minutes,
le parcours du film vers le livre dont il est tiré puis vers son auteur, noter ce livre en direct et voir
la moyenne se recalculer — sans qu'un seul chiffre affiché contredise un autre écran. »**

La cohérence des chiffres est le critère dur : le commanditaire connaît le produit, une contradiction se
voit en trois secondes (défaut relevé dans les maquettes actuelles — 124 / 127 / 342 pour la même donnée).
[CONSOLIDÉ depuis `docs/06-perimetre-DEMO.md` §1 et §5 — CA-D1, CA-D3, CA-D5]
