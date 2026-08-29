# Périmètre V1 DÉMO — la coupe

> **Mission PERSONAE-001** · Le Général · 19/08/2026 · **Révision v1.1 — PERSONAE-002 (19/08/2026).**
> Décisions de Kévin intégrées : **la cible est une DÉMO présentable en pré-prod** (pas un service exploité) ·
> domaines : **Films/Séries + Livres**, personnes **auteurs + acteurs** · **débats confirmés hors périmètre** ·
> musique, podcasts, vidéos, documentaires → backlog. Scénario de démonstration : `06-perimetre-DEMO.md`.
> Les éléments « pour le futur » du brief `ex.txt` sont du **backlog documenté**, pas du périmètre à couvrir.
> Règle de ce document : **une V1 locale qui fait 3 choses bien vaut mieux qu'un CDC de 40 fonctions.**
> Le brief `ex.txt` décrit un produit complet à 5 ans. Ce document décrit ce qu'une seule personne,
> en alternance + BTS + CCA-F, peut construire et maintenir. Tout le reste est au backlog — daté
> « plus tard », **sans aucune promesse** (P-VERITE).

---

## 1. Le principe de coupe

Le brief contient, comptées une à une : **6 types de contenus + personnes + 2 systèmes de recommandation + recherche sémantique + épingles 48 h + débats publics + groupes privés (max 10) + messages/partage + amis + follows + amis proches + notifications + favoris + match de goûts + quiz hebdomadaire + badges + traduction + sous-catégories + « jeux vidéo ? »**. Soit ~19 chantiers. C'est un produit de série B avec une équipe de 15. Kévin est seul, à temps partiel, avec un CCA-F à passer avant le 21/09.

**La V1 prouve exactement 3 choses :**
1. **Le catalogue transversal fonctionne** — 2 domaines culturels dans un même modèle, fiches riches importées, fiches Personne croisant les domaines. C'est la promesse différenciante de Personae ; avec 1 seul domaine, ce serait un clone de Letterboxd.
2. **Contribuer est agréable** — noter, écrire un avis, tenir sa collection.
3. **Découvrir fonctionne** — chercher, explorer par genre, similaires cohérents.

Plus le socle non négociable : comptes, RGPD self-service (gate P-SEC-DATA), signalement minimal.

Tout ce qui ne sert pas ces 3 preuves est coupé. **Couper n'est pas renoncer : c'est ordonner.**

---

## 2. V1 locale — CE QU'ON FAIT

| F | Fonction | Notes de cadrage |
|---|---|---|
| F-01 | Comptes & auth locale | Multi-comptes sur l'instance (nécessaire pour tester le social minimal) |
| F-02 | Profil | Sobre : pseudo, avatar, bio, stats de base |
| F-03 | Admin minimale | Comptes, retraits d'avis, imports — pas de back-office complet |
| F-04 | Catalogue polymorphe **2 domaines** | **Films/Séries + Livres** [TRANCHÉ par Kévin le 19/08] |
| F-05 | Métadonnées sources tierces | **Jeu de données figé recommandé pour la démo** (Q-12) ; attribution TMDB/OpenLibrary due dès la démo ; import à la demande = mécanisme de prod |
| F-06 | Fiche Œuvre | La maquette existe — l'écran le plus abouti du dossier |
| F-07 | Fiche Personne | Le croisement inter-domaines = LA démo de la vision |
| F-08 | Recherche titre/personne/genre | Lexicale simple. Pas de sémantique |
| F-09 | Explorer par domaine/genre | + tris de sous-facettes légers (note du brief respectée) |
| F-10 | Reco par similarité | Métadonnées partagées + « similar » de la source. Zéro IA |
| F-11 | Notes & avis | 1 avis/œuvre/utilisateur, modifiable |
| F-12 | Collection à statuts | vu / à voir / coup de cœur |
| F-13 | Follow simple | Voir profils et avis des autres comptes, fil chronologique simple |
| F-14 | RGPD export + effacement | **Conditionnel démo** (CDC §6bis) : reportable si 100 % comptes fictifs ; **redevient dû au premier compte réel**. Schéma de purge conçu dès maintenant |
| F-15 | Signalement d'avis | **Reporté au GATE PRODUCTION** (CDC §6bis) : pas de contenu public de tiers en démo |

**15 fonctions, dont F-14 conditionnel et F-15 reporté en mode démo (CDC §6bis) — soit 13 à construire réellement pour la démo.** Si elle doit encore maigrir, l'ordre de sacrifice est : F-13 (follow) → F-10 (reco) → Livres (repli Films/Séries seuls). Le cœur irréductible est : catalogue + fiches Œuvre/Personne + recherche + avis + collection.

---

## 3. BACKLOG — CE QU'ON NE FAIT PAS (et pourquoi)

> Chaque ligne : pourquoi c'est coupé, ce qui devrait être vrai pour l'ouvrir. « Plus tard » = jamais daté. Aucune de ces lignes n'est une promesse.

### Social complet
| Coupé | Pourquoi | Condition de réouverture |
|---|---|---|
| **Chat public par œuvre** (« débats », maquette existante) — **hors périmètre CONFIRMÉ par Kévin le 19/08** (« arrivera aussi plus tard ») | Temps réel (WebSocket, présence, historique) = chantier lourd ; en V1 locale il n'y a personne avec qui débattre ; et tout espace public exposé = **obligations DSA de modération en charge humaine récurrente** (voir chiffrage §4) | Base d'utilisateurs réelle + décision d'exposition + dispositif de modération assumé |
| **Groupes de débat privés (max 10)** | Même coût technique que le chat + invitations + cycle de vie de groupe ; données de conversation = PII sensibles (opinions) | Idem chat public |
| **Messages privés / partage par message** | Messagerie = confidentialité, chiffrement, signalement dans les MP, rétention… un produit dans le produit | Base réelle + arbitrage explicite |
| **Amis (réciprocité)** | Le follow simple suffit à prouver la valeur ; la réciprocité ajoute états et notifications | V2 sociale, si la V1 prouve l'usage |
| **Amis proches** (notifications sur actions, mise en avant des avis) | Dépend des notifications, absentes de la V1 | Après amis + notifications |
| **Notifications** | Infrastructure transverse (préférences, digest, temps réel) sans valeur en mono-poste local | Première version exposée |
| **Épingles coup de cœur 48 h sur profil** | Gadget de polish social ; le TTL 48 h est trivial mais sans audience, une épingle ne sert à rien. Le statut « coup de cœur » de la collection (F-12) en garde l'esprit | V2 sociale |
| **Match de goûts / suggestions de follow** | C'est un moteur de similarité inter-profils — chantier data réel, et sensible (profilage) | Base réelle + analyse d'impact RGPD |

### Contenu et découverte
| Coupé | Pourquoi | Condition de réouverture |
|---|---|---|
| **4 domaines restants** : **musique, podcasts, vidéos, documentaires** [décision Kévin 19/08] | Chaque domaine = source de métadonnées + licence + mapping + variantes de fiche + genres propres. Le modèle polymorphe les accueillera **sans refonte** — c'est le contrat d'architecture. Pour la musique, le jour venu : MusicBrainz CC0 (dossier juridique déjà au CDC §8) | Un par un, quand Films/Séries + Livres tournent |
| **Jeux vidéo** (« ? » dans le brief) | Même pas cadré par Kévin — un « ? » n'est pas un périmètre | Si Kévin le décide un jour, domaine comme un autre |
| **Recherche sémantique** (« par description, thème ou idée ») | Embeddings/moteur sémantique : gros chantier data, hors de proportion V1 | Catalogue riche + usage réel de la recherche lexicale prouvé |
| **Moteur de recommandation autonome** (la section « API » du brief) | La section est **ambiguë** — désambiguïsation demandée à Kévin (Q-04) avant tout cadrage. Rien ne se construit sur une intention devinée | Réponse de Kévin à Q-04, puis cadrage dédié |
| **Sous-catégories en dur** | Le brief lui-même demande de ne pas alourdir l'arborescence — les tris de facettes légers (F-09) répondent au besoin | Si les facettes s'avèrent insuffisantes à l'usage |

### Engagement et confort
| Coupé | Pourquoi | Condition de réouverture |
|---|---|---|
| **Quiz hebdomadaire (5 questions)** | Demande une **production de contenu récurrente chaque semaine** (ou un générateur + validation) : coût permanent, pas un coût de build. La maquette existe, elle attendra | Base d'utilisateurs active qui le réclame |
| **Badges** | Section vide dans le brief (aucune règle définie) ; gamification sans audience = zéro effet | Cadrage réel + V2 sociale |
| **Traduction / i18n active** | Section vide dans le brief. La V1 est FR ; les chaînes seront externalisées (NF-09) pour ne pas fermer la porte | Perspective d'audience non francophone |

### Infrastructure et business
| Coupé | Pourquoi | Condition de réouverture |
|---|---|---|
| **Toute exposition réseau** (LAN, homelab, Internet) | Ordre de mission : local Docker Desktop strict. Et toute exposition déclenche le GATE PRODUCTION (15 exigences) | Décision explicite de Kévin + GATE PRODUCTION complet |
| **Déploiement homelab Proxmox** | Hors ordre de mission ; homelab [INCONNU] (injoignable au 07/08, ticket ENV-003) | Homelab prouvé joignable + arbitrage |
| **Monétisation / SaaS / comptes publics Internet** | Trajectoire déclarée mais lointaine ; **préalable juridique : accord commercial TMDB** (risque structurant n°1, voir CDC §8) | V1 utilisée réellement + arbitrage business + licences réglées |
| **Application mobile** | « V1 locale → application → site web → SaaS » est la trajectoire déclarée de Kévin ; la V1 est une web-app locale, point | Après V1 |

---

## 4. Le coût que personne ne veut voir : la modération

À chiffrer honnêtement dès maintenant, parce qu'il conditionne le backlog social :

- **En code** (le moins cher) : signalement, files de traitement, masquage motivé, journal — F-15 en pose la base.
- **En obligations** (dès exposition UE) : point de contact, traitement des notifications de contenus illicites, motivation des décisions, voie de recours — même une micro-entreprise n'est **pas** exemptée de ces obligations de base du DSA (CDC §8).
- **En humain** (le vrai coût) : chaque espace public (chat par œuvre × nombre d'œuvres, débats) doit être **relu par quelqu'un**. Pour un fondateur solo, c'est structurellement impossible au-delà d'une poignée d'espaces actifs. C'est LA raison de fond pour laquelle le social complet n'entre pas en V1 : **pas parce que c'est dur à coder, mais parce que c'est impossible à opérer seul.**

---

## 5. Garde-fous anti-feature-creep pendant le build

1. **Toute idée nouvelle en cours de build va au backlog de ce fichier**, jamais dans le sprint courant. Zéro exception, y compris venant de Kévin — elle sera traitée au jalon suivant.
2. **Le périmètre V1 ne grandit pas sans qu'une fonction n'en sorte** (échange 1 pour 1, arbitré par le Général, validé par Kévin).
3. **L'ordre de sacrifice est pré-décidé** (§2) : si le build patine, on coupe F-13, puis F-10, puis le 2e domaine — on ne rabote pas la qualité du cœur.

---

*Général — armée NSG. Ce découpage est une proposition ferme : je le défends, mais Kévin tranche (Q-05 de `04-questions-arbitrage-kevin.md`).*
