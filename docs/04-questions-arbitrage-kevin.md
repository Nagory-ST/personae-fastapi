# Questions d'arbitrage — décisions actées et décisions restantes

> **Mission PERSONAE-001** · Le Général · 19/08/2026 · **Révision v1.2 — 30/08/2026 : GO de construction donné.**
> Plan d'exécution opérationnel : `07-plan-execution-demo.md` (13 lots, 13 portes de vérification).
> *Historique : v1.1 — PERSONAE-002 (19/08/2026).*
> Les décisions rendues par Kévin sont **actées** en section A (avec leur date) et retirées du flux de questions.
> La section B ne contient QUE ce qui reste ouvert. **Tant que la section B n'est pas traitée et que le
> périmètre démo a été validé et **le GO de construction a été donné le 30/08/2026** (D-7).
> Les questions restées ouvertes n'arrêtent plus le chantier : leurs valeurs par défaut sont appliquées
> et listées dans `07-plan-execution-demo.md` §6. Une seule reste réellement ouverte : **Q-16**.**

---

## A. Décisions actées le 19/08/2026 (PERSONAE-002)

| # | Décision de Kévin | Conséquences intégrées |
|---|---|---|
| **D-1** | **Cible = PRÉ-PROD / DÉMO PRÉSENTABLE, pas production.** « Juste une version démo pour la présenter, la prod se fera plus tard ensuite » | CDC v1.1 §6bis (exigences DÉMO vs PRODUCTION — registre de dette rattaché au GATE PRODUCTION), plan replanifié, scénario `06-perimetre-DEMO.md` créé |
| **D-2** | **Domaines : Films, Séries, Livres. Personnes : auteurs, acteurs.** Musique, podcasts, vidéos, documentaires → backlog. *(Tranche l'ex-Q-03 : le 2e domaine est **Livres** — ma reco Musique n'est pas retenue, actée sans re-plaidoirie.)* | F-04/F-05/F-07 révisés ; source Livres = OpenLibrary avec **point de vigilance juridique conservé au dossier** (CDC §8 : au passage commercial → dumps + re-vérification des conditions) ; MusicBrainz documenté pour le jour où la musique reviendra |
| **D-3** | **Débats : hors périmètre confirmé** (« arrivera aussi plus tard »). Les autres coupes (quiz, MP, badges, épingles, traduction…) ne sont pas contestées | Ex-Q-05 close. `01-perimetre-V1.md` §3 mis à jour. La maquette `Debats.html` reste au dossier pour la future V2 sociale |
| **D-4** | **Timing : pas d'attente du 21/09.** Le Site Web NSG avance bien, sa date sera sûrement avancée | Ex-Q-01 close — mon option « build après le 21/09 » n'est pas retenue. **DS-010** consignée (amendement de fait de DS-009 : deux chantiers actifs assumés par Kévin). Ma mise en garde reste écrite au dossier (rapport PERSONAE-001), je ne la re-plaide pas. Parade résiduelle au plan (B-02) : pause déclarée de Personae si le Site NSG re-mobilise |
| **D-5** | **Public de la démo** [DÉCLARÉ 19/08] : « la personne avec qui je bosse sur l'application — **c'est une commande à NSG** » | Ex-Q-11 close. Le scénario `06-perimetre-DEMO.md` est calibré **partenaire de conception** : valider les parcours structurants et les partis pris, pas vendre du rêve. Exigence renforcée : **cohérence interne totale du jeu de données** (quelqu'un qui connaît le produit voit la moindre contradiction — leçon des maquettes 124/127/342). ⚠️ Ce fait ouvre le bloc de questions Q-14→Q-18 ci-dessous |
| **D-6** | **Données de démo** [DÉCLARÉ 19/08] : « fictives ou réelles mais **libres de droit** » | Contrainte intégrée : politique de contenus au CDC §8 (« Droits sur les contenus affichés ») — métadonnées factuelles réelles OK (non protégeables), textes réécrits maison (RG-27), visuels **V-C jaquettes maison + V-B libres vérifiés**, zéro photo réelle de personne. Reco détaillée : Q-12 et `06-perimetre-DEMO.md` |

### Décisions actées le 30/08/2026

| # | Décision de Kévin | Conséquences intégrées |
|---|---|---|
| **D-7** | **GO DE CONSTRUCTION.** « Passe à la prod de la démo » en partant des maquettes HTML. Deux exigences : **tout planifier pour ne rien oublier**, et **vérifier à chaque étape** | `07-plan-execution-demo.md` créé : 13 lots, **une porte de vérification par lot** avec preuve exigible, registre récapitulatif, 4 portes bloquantes |
| **D-8** | **PI : NSG détient** le code, le nom « Personae » et l'identité visuelle. **Le commanditaire est client** | **Q-15 close.** Q-17 tranchée par voie de conséquence : NSG sera **responsable de traitement** s'il exploite (pas sous-traitant → pas de DPA, mais registre et mentions légales à son nom). Q-18 : **NSG** porte la relation TMDB / OpenLibrary. ⚠️ **Q-16 reste ouverte** — posséder n'est pas avoir écrit le périmètre convenu |
| **D-9** | **Origine des données de démo : option A** — jeu figé hybride, import unique puis gel | **Q-12 close.** Conséquence non anticipée au 19/08 : **deux ADR deviennent périmées** — D-15 (import paresseux) et D-19 (hotlink CDN). Révision inscrite au lot L1 (`07-plan-execution-demo.md` §2.1) |
| **D-10** | **Identité visuelle : à décider avec le commanditaire** | **Q-02b reportée, pas close.** Conséquence d'architecture immédiate : le logo devient un **composant unique `<Logo/>` alimenté par un token** — changer d'identité doit coûter une ligne, pas une reprise des 9 écrans. Inscrit à l'ordre du jour de la démo |
| **Constat 30/08** | **Q-07 (visuels) est close par le code existant** | Vérification sur les 10 maquettes : **`<img>` → 0, `<svg>` inline → 175**. Les jaquettes sont **déjà dessinées en SVG maison**. La politique V-C n'est pas un chantier à ouvrir, c'est un existant à conserver. Zéro risque de droit d'image en démo |

---

## B. Décisions RESTANTES — j'attends tes réponses

### Q-02 — Identité visuelle (le rattachement est partiellement tranché par D-5)
**Q-02a partiellement close** : « c'est une commande à NSG » [DÉCLARÉ 19/08] → **NSG est prestataire/éditeur de la réalisation.** Ce que ça ne dit PAS : à qui appartiennent le produit et la marque Personae — c'est le bloc Q-14→Q-18. Règle inchangée quel que soit le montage (LL-012) : **zéro annonce publique avant démo existante.**
- **Q-02b — Identité visuelle, toujours ouverte** : ton dossier contient DEUX identités — le masque de théâtre **doré** de `logo\` (utilisé nulle part) et le monogramme « P » **cuivre** de la planche de `contexte\` (celui que les 9 maquettes implémentent). Ma lecture : le code a déjà voté — le monogramme cuivre. ⚠️ Si l'identité appartient au commanditaire (Q-15), cette décision se prend AVEC lui. Ta décision : ______

### Q-04 — La section « API » de ton brief : dis-moi ton intention
Toujours ouverte — rien n'est construit dessus. Lectures possibles : (A) l'API backend interne avec permissions strictes — couverte par l'ADR + RG-20 ; (B) un moteur de recommandation autonome encadré — chantier futur distinct ; (C) un agent IA sous contraintes — autre chantier encore. Mes 4 sous-questions : que veut dire « écriture vlogue » ? c'est quoi les niveaux 1 et 2 ? le moteur génère ou ordonne ? y a-t-il une intention IA/LLM ?
**Sans réponse, la démo implémente la lecture A + reco simple par similarité (F-10), rien d'autre.** Ta réponse : ______

### Q-06 — Échelle de notation : j'entérine le /10 ?
Tes maquettes notent **sur 10 avec une décimale** (9.2, 9.0, 8.9 dans le code [PROUVÉ 19/08]). Proposition : **/10 au pas de 0,1**, stocké `NUMERIC(3,1)` (réversible vers des étoiles, l'inverse ne l'est pas — ADR). Ta décision : ______
*(La question des multi-comptes est absorbée par le mode démo : comptes fictifs créés par toi. Rappel CDC §6bis : si une personne réelle crée un compte pendant une présentation, le RGPD self-service redevient dû immédiatement.)*

### Q-07 — Visuels (re-révisée après l'analyse « droits sur les contenus affichés », CDC §8)
Une démo hors ligne ne peut pas hotlinker — et ta contrainte « libres de droit » (D-6) exclut de copier les affiches récentes. Reco finale pour la démo : **V-C (jaquettes maison à la DA Personae) par défaut + V-B (visuels domaine public / CC vérifiés) en renfort** — détail et chiffrage de risque au CDC §8. Pour la production : la question vraies affiches (hotlink licencié vs accords) est reportée nominativement au GATE PRODUCTION avec consultation juridique. Tu valides cette politique ? ______

### Q-08 — Purge Art. 17 : suppression dure ou pseudonymisation ?
Moins urgente en démo (comptes fictifs) mais **le schéma se conçoit maintenant** pour ne pas coûter une refonte. Ma reco inchangée : **suppression dure** (simple, incontestable, testable). À trancher au plus tard avant tout compte réel. Ta décision : ______

### Q-09 — Contenu éditorial (thèmes, « sélection de la semaine »)
**Réglée de fait pour la démo** : contenu seedé dans le jeu de données. Reste ouverte pour la production : qui alimente ces blocs en continu (toi en super admin, coût récurrent), ou les retire-t-on ? Ta décision (pour la prod, sans urgence) : ______

### Q-10 — Qui corrige une métadonnée fausse ?
Ma reco : **super admin uniquement**, correction par champ tracée et protégée du refresh (ADR D-18). Faible urgence en démo (jeu contrôlé), mais la leçon des maquettes (un film de Bergman rangé en « Livre ») montre que le cas arrivera. Ta décision : ______

### Q-11 — RÉPONDUE le 19/08 → actée en D-5 (public = partenaire/commanditaire de la commande NSG)
Reste ouvert uniquement le **quand** — sans urgence, mais il calibrera la répétition générale. Ta réponse : ______

### Q-12 — Origine des données de démo — reco affûtée sous ta contrainte D-6 (« fictives ou réelles mais libres de droit »)
| Option | Contenu | Verdict |
|---|---|---|
| **A — Jeu figé hybride** : métadonnées factuelles d'œuvres RÉELLES (constituées par UN import unique puis GELÉES — les faits ne sont pas protégeables, CDC §8) + textes réécrits maison (RG-27) + visuels V-C/V-B + comptes et avis FICTIFS cohérents | Crédibilité maximale devant un partenaire qui connaît le produit, **démo 100 % hors ligne, déterministe, resetable**, conforme à ta contrainte | **Ma reco.** |
| **B — Tout fictif** (œuvres inventées) | Zéro question de droits | Tue la crédibilité : un partenaire de conception veut voir Personae sur de vraies œuvres, pas sur un faux catalogue. Et la saisie manuelle produit des erreurs factuelles (leçon des maquettes : un Bergman rangé en « Livre ») |
| **C — Import live pendant la présentation** | « Regarde, ça importe en direct » | **Déconseillé formellement** : dépendre du réseau et d'une API tierce en pleine présentation est le cliché de la démo qui plante. Au mieux : bonus optionnel de fin, jamais sur le chemin principal |
Exigence transverse quelle que soit l'option (D-5) : **cohérence interne totale** — chaque chiffre affiché (nb d'œuvres, moyennes, compteurs) est calculé depuis les mêmes données, jamais saisi en dur (CA-D3). Ta décision : ______

### Q-13 — L'acte TMDB commercial (toujours en attente)
Tu n'as pas encore répondu : **« aucun revenu, aucune exposition commerciale de Personae sans accord écrit TMDB préalable »** — OUI / NON : ______
(Sans objet pour la démo non commerciale ; structurant pour la « prod plus tard ensuite » que tu annonces.)

---

## Le bloc « COMMANDE NSG » — ouvert par D-5, à trancher AVANT tout engagement [ajouté 19/08, complément PERSONAE-002]

> « C'est une commande à NSG » change la nature du projet : il y a un **tiers impliqué**. Je ne présume RIEN de son rôle ni du montage — ces questions sont posées, pas tranchées. Aucune n'est bloquante pour construire la démo ; **plusieurs le deviennent avant toute exploitation.** C'est aussi la première commande réelle de NSG : ce qu'on écrit ici fera jurisprudence interne.

### Q-14 — Quel est le rôle exact de cette personne ?
Associé ? Client qui paie une prestation ? Co-fondateur du produit ? Partenaire informel ? Chaque réponse change les questions suivantes. Ta réponse : ______

### Q-15 — Qui détient la propriété intellectuelle du code et de la marque Personae ?
Par défaut en prestation, le code appartient au prestataire jusqu'à cession écrite — mais rien n'est écrit nulle part [INCONNU]. Idem pour le nom « Personae », le logo, la DA (dont la planche de `contexte\` — qui l'a produite ?). À clarifier PAR ÉCRIT avant que le code existe, pas après. Ta réponse : ______

### Q-16 — Quel est le cadre contractuel de la commande ?
Devis ? Périmètre signé ? Contrepartie (facturation, échange, participation) ? Échéance convenue avec le commanditaire ? Il n'existe à ma connaissance **aucun document contractuel au dossier** [INCONNU]. Une commande sans périmètre écrit est le terreau classique du conflit — et du feature creep imposé de l'extérieur (mes garde-fous de `01-perimetre-V1.md` §5 ne tiennent que si le périmètre est opposable). Ta réponse : ______

### Q-17 — Qui sera responsable de traitement RGPD le jour de l'exposition ?
Si le produit est exploité par le commanditaire : NSG est-il **sous-traitant** (Art. 28 — DPA obligatoire) ou **co-responsable** ? Sans objet pour la démo à comptes fictifs ; **bloquant au GATE PRODUCTION** (la ligne DPA y existe déjà). Ta réponse : ______

### Q-18 — Qui portera la relation avec TMDB/OpenLibrary au passage commercial ?
L'accord commercial TMDB (Q-13) se négocie au nom d'une entité : NSG, le commanditaire, ou une structure commune ? Celui qui signe porte aussi la conformité d'usage. Ta réponse : ______

---

## Récapitulatif section B

| Q | Décision attendue | Ma reco | Urgence |
|---|---|---|---|
| Q-02b | Identité visuelle (masque doré vs monogramme cuivre) | Monogramme cuivre — à confirmer avec le commanditaire si l'identité lui revient (Q-15) | Avant la DA (Phase 1) |
| Q-04 | Sens de la section « API » | Lecture A pour la démo | Avant le gel de l'ADR |
| Q-06 | Notation | **/10 au pas de 0,1** (tes maquettes) | Avant le gel de l'ADR |
| Q-07 | Politique visuels | **V-C jaquettes maison + V-B libres vérifiés** (CDC §8) | Avant le build |
| Q-08 | Purge Art. 17 | Suppression dure | Avant tout compte réel |
| Q-09 | Éditorial (prod) | Super admin assumé, sinon retrait des blocs | Sans urgence |
| Q-10 | Correction métadonnées | Super admin seul, tracée | Sans urgence |
| Q-11 | Échéance de la démo (le public est acté, D-5) | — | Dès que tu sais |
| **Q-12** | **Origine des données de démo** | **A — jeu figé hybride : œuvres réelles (faits) + textes maison + visuels V-C/V-B + comptes fictifs cohérents** | **Avant le build** |
| Q-13 | Acte TMDB commercial | OUI | Avant toute trajectoire commerciale |
| **Q-14** | **Rôle du commanditaire** | — [ne rien présumer] | **Avant tout engagement** |
| **Q-15** | **PI code + marque Personae** | Clarifier PAR ÉCRIT avant le code | **Avant le build** |
| **Q-16** | **Cadre contractuel de la commande** | Périmètre écrit opposable, même simple | **Avant le build** |
| Q-17 | Responsable RGPD à l'exposition | Sous-traitant (DPA) sauf montage contraire | GATE PRODUCTION |
| Q-18 | Qui porte la relation TMDB/OL au commercial | Celui qui exploite | Avant trajectoire commerciale |

*Général — armée NSG. Le périmètre démo révisé (CDC v1.1 + `01-perimetre-V1.md` + `06-perimetre-DEMO.md`) attend ta validation. Rien ne se construit avant.*
