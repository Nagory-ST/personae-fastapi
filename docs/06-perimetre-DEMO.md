# Périmètre DÉMO — scénario de démonstration

> **Mission PERSONAE-002** · Le Général · 19/08/2026
> **P-VERITE : RIEN de ce document n'existe.** C'est le script de ce que la démo devra permettre de montrer
> le jour où elle sera construite — aucun écran, aucune donnée, aucun service n'existe à ce jour
> [PROUVÉ 19/08 : `NSG/Personae/` ne contient que des documents et des maquettes statiques]. Aucune date promise.
> Références : CDC v1.1 (`00-CDC-Personae-v1.md`, dont §6bis et §8) · périmètre (`01-perimetre-V1.md`) ·
> questions ouvertes (`04-questions-arbitrage-kevin.md`).

---

## 1. Objet et public

**Public [DÉCLARÉ par Kévin 19/08]** : la personne avec qui il travaille sur l'application — **Personae est
une commande à NSG**. Ce n'est ni un jury, ni un prospect froid, ni du grand public.

Conséquence assumée : **ce n'est pas une démo de séduction, c'est une démo de VALIDATION DE CONCEPTION.**
On montre les parcours structurants et les partis pris à quelqu'un qui connaît le sujet, on recueille ses
décisions, on ne vend pas du rêve. Le pire échec possible n'est pas un écran moche — c'est une
**incohérence de données** (le commanditaire connaît le produit : un profil qui affiche 124 films ici et
342 là est vu en trois secondes — c'est exactement le défaut des maquettes actuelles, `05-analyse-maquettes-et-DA.md` §2.6).

Durée cible : **15 minutes de déroulé + le temps d'échange**. Le scénario tient en 9 étapes.

## 2. Les partis pris qu'on présente EXPLICITEMENT (pour décision)

À dire au commanditaire pendant la démo — ce sont des choix de cadrage qui appellent son regard :
1. **Périmètre démo** : Films/Séries + Livres, auteurs + acteurs. Musique, débats, quiz, MP : backlog assumé, pas oubli.
2. **Notation /10 au pas de 0,1** (héritée de ses maquettes — à entériner, Q-06).
3. **Visuels** : jaquettes maison à la DA Personae + visuels libres vérifiés (politique V-C/V-B, CDC §8) —
   les vraies affiches récentes attendent le cadre juridique de production.
4. **Accueil chronologique simple** (avis des comptes suivis), aucun algorithme d'engagement.
5. **Textes maison** : résumés/bios réécrits, jamais copiés des sources (RG-27).
6. **RGPD** : purge self-service conçue au schéma, activée avant le premier compte réel (CDC §6bis).

## 3. Le parcours — écran par écran

> Chemin principal 100 % hors ligne, données seedées. Une SEULE écriture en direct (étape 6) : tout le
> reste est de la consultation — c'est ce qui rend la démo déterministe et rejouable.

| # | Écran | Ce qu'on montre | Ce que ça prouve |
|---|---|---|---|
| 1 | **Accueil** | Sélection de la semaine (seedée), fil des avis récents des comptes suivis par le compte de démo | La proposition de valeur en un écran ; le social minimal (F-13) |
| 2 | **Explorer → Films** | Navigation par genre, tris de facettes légers | L'arborescence plate voulue par le brief (pas de sous-catégories en dur) — F-09 |
| 3 | **Fiche Œuvre — un film adapté d'un livre** (choisi dans le jeu) | Métadonnées complètes, note moyenne + distribution, avis des comptes fictifs, œuvres similaires, **attribution source visible** | F-06, F-10, RG-23. La richesse d'une fiche |
| 4 | **Fiche Personne — un acteur du film** | Bio courte maison, filmographie | F-07 (volet acteur) |
| 5 | **LE PIVOT TRANSVERSAL** : du film → le livre d'origine ; puis fiche de l'**auteur** montrant ses livres ET l'adaptation | Le lien livre ↔ film dans les deux sens | **La promesse différenciante de Personae** — ce qu'aucun Letterboxd ni Goodreads ne fait. C'est le moment clé de la démo |
| 6 | **Écriture en direct** : noter le livre /10 + avis court | La moyenne et la distribution se recalculent à l'écran | F-11, et la fraîcheur du produit (pas un slide) |
| 7 | **Collection** | L'entrée vient d'apparaître ; filtres domaine + statut (vu / à voir / coup de cœur) | F-12 |
| 8 | **Profil** | Stats calculées (nb d'avis, répartition par domaine), coups de cœur | F-02 — et la cohérence : chaque chiffre sort des mêmes données |
| 9 | *(Bonus, seulement si demandé)* Recherche libre sur le jeu seedé | Recherche titre/personne/genre | F-08. **Jamais d'import live** (Q-12, option C écartée) |

Trous assumés du parcours (si le commanditaire clique ailleurs) : les écrans absents du périmètre démo
renvoient un état « prévu — hors démo » propre, jamais une 404 brute ni un bloc vide menteur
(anti-leçon maquettes : pas de « 58 séries » au-dessus d'un état vide).

## 4. Le jeu de données

**Politique de contenus** (contrainte D-6 de Kévin + CDC §8) : œuvres **réelles** pour les métadonnées
factuelles (non protégeables — import unique puis gel, reco Q-12/A) · résumés et bios **réécrits maison**
(RG-27) · visuels **V-C jaquettes maison + V-B libres vérifiés** · **zéro photo réelle de personne** ·
comptes et avis **entièrement fictifs**, zéro PII réelle.

**Volumes cibles** (petits mais denses — un partenaire de conception n'a pas besoin de masse, il a besoin de justesse) :
- ~40 œuvres : ~25 films/séries + ~15 livres, dont **6 à 8 paires livre ↔ adaptation** (le pivot de l'étape 5 doit être démontrable depuis plusieurs fiches, pas une seule) ;
- ~30 personnes : les acteurs et auteurs des œuvres du jeu, avec les croisements réels ;
- 4 comptes fictifs nommés et typés (dont le compte de démo qui en suit 2) ;
- 60-80 avis répartis, distributions de notes plausibles (pas de moyennes rondes artificielles).

**Règles de crédibilité — non négociables** :
1. **Tout chiffre affiché est CALCULÉ depuis la base, jamais saisi en dur.** C'est la parade structurelle au défaut des maquettes (124/127/342).
2. Zéro erreur factuelle sur les œuvres réelles (un Bergman rangé en « Livre » est disqualifiant — c'est arrivé dans les maquettes).
3. Le jeu est **versionné et déterministe** : reseed → exactement le même état.

## 5. Critères d'acceptation propres à la démo

| # | Critère | Vérification |
|---|---|---|
| CA-D1 | Le scénario §3 se déroule de bout en bout **hors ligne** (réseau coupé), sans erreur visible ni erreur console | Répétition générale, réseau désactivé |
| CA-D2 | **Reset/reseed en une commande**, prouvé **deux fois de suite** avec état final identique | Exécution runbook Élise |
| CA-D3 | **Cohérence inter-écrans** : chaque compteur/moyenne affiché sur Accueil, Fiche, Collection, Profil correspond à la même requête sur les mêmes données | Contrôle croisé QA (Lucie), écran par écran |
| CA-D4 | Attribution des sources visible (À propos + fiches), conforme aux conditions | Contrôle visuel + grep |
| CA-D5 | Déroulé complet **≤ 15 minutes** en répétition générale chronométrée, devant Marc (persona spectateur) | Répétition générale |

## 6. Robustesse — la discipline anti-« démo qui plante »

- **Hors ligne par construction** (jeu figé) : aucune dépendance réseau sur le chemin principal.
- **Reset systématique avant chaque présentation** (CA-D2) — jamais de démo sur un état résiduel.
- **Répétition générale obligatoire** avant la première présentation réelle (plan §Phase 6) : scénario complet, chronométré, réseau coupé, devant Marc.
- Une seule écriture en direct (étape 6) : surface de risque minimale.
- Si un incident survient malgré tout : conduite au runbook de démo (Élise) — on ne débogue pas devant le commanditaire, on bascule sur l'état resetté.

## 7. Ce que la démo NE montre PAS — et ce qu'on répond

| Si le commanditaire demande… | Réponse préparée (honnête, P-VERITE) |
|---|---|
| « Et les débats ? » | Hors périmètre démo — décision de Kévin du 19/08, « arrivera plus tard ». La maquette existe, le chantier est cadré au backlog avec ses obligations de modération (DSA) chiffrées |
| « Et la musique / les podcasts ? » | Backlog. Le modèle de données les accueille sans refonte (démontrable sur le schéma si la discussion est technique) |
| « Et les vraies affiches ? » | Politique volontaire (droits d'auteur — CDC §8) : jaquettes maison en démo, les vraies affiches passent par le cadre juridique de production |
| « On peut le mettre en ligne ? » | Non — c'est une pré-prod locale. La mise en ligne passe par le GATE PRODUCTION (15 exigences nommées, dont RGPD complet, TLS, mentions légales, DPA) |
| « Je peux créer mon compte ? » | Oui techniquement — mais on le dit : au premier compte réel, l'effacement self-service RGPD devient dû (CDC §6bis). En démo : comptes fictifs |
| « Ça vient d'où, les données ? » | Import unique de métadonnées factuelles (TMDB/OpenLibrary, attribution affichée), textes réécrits, jeu gelé et versionné |

## 8. Ce qu'on RECUEILLE du commanditaire (c'est une démo de validation — on en sort avec des décisions)

À l'issue du déroulé, faire trancher ou réagir sur : les 6 partis pris du §2 · le périmètre backlog
(rien ne remonte sans échange 1 pour 1, `01-perimetre-V1.md` §5) · l'identité visuelle (Q-02b — la
décision se prend peut-être avec lui, selon Q-15) · et les questions du bloc « commande NSG »
(Q-14 → Q-18 : rôle, PI, cadre contractuel, RGPD, relation sources) — **avant** d'engager la suite.

---

*Général — armée NSG. Ce scénario s'affûtera à la DA validée et aux réponses de Kévin. Rien n'est construit.*
