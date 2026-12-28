/** Types miroirs des schémas de l'API (`backend/app/schemas/`). */

import type { Couverture } from '@/components/Jaquette'

export type WorkBref = {
  id: string
  slug: string
  title: string
  type: string
  type_label: string
  release_year: number | null
  /** « 431 av. J.-C. », quand l'année ne s'écrit pas en date. */
  date_libelle: string | null
  /** Premier genre (ordre éditorial) : il choisit la couleur d'accent. */
  genre: string | null
  couverture: Couverture
  rating_average: string | null
  rating_count: number
}

export type PersonBref = {
  id: string
  full_name: string
  role: string | null
  character_name: string | null
}

export type Genre = { slug: string; label: string }

export type Avis = {
  id: string
  rating: string
  body: string | null
  created_at: string
  auteur_pseudo: string
  auteur_id: string
}

export type Relation = { label: string; work: WorkBref }

export type WorkDetail = {
  id: string
  slug: string
  title: string
  original_title: string | null
  type: string
  type_label: string
  couverture: Couverture
  synopsis: string | null
  release_date: string | null
  date_precision: string
  date_libelle: string | null
  original_language: string | null
  runtime_minutes: number | null
  attributes: Record<string, unknown>
  genres: Genre[]
  credits: PersonBref[]
  relations: Relation[]
  similaires: WorkBref[]
  avis: Avis[]
  rating_average: string | null
  rating_count: number
  distribution: { tranche: number; nombre: number }[]
  sources: { code: string; label: string; attribution_text: string; url: string | null }[]
  /** Résumé tiré de Wikipédia : ce que la licence CC BY-SA oblige à dire. */
  resume: { langue: string; article: string; url: string; licence_url: string; raccourci: boolean; modifie: boolean } | null
  ma_note: string | null
  mon_avis: string | null
  /** Motif, si la modération a retiré mon avis. */
  mon_avis_retire: string | null
  mon_statut_collection: string | null
  dans_ma_vitrine: boolean
  vitrine_pleine: boolean
}

export type Source = {
  code: string
  label: string
  attribution_text: string
  nb_oeuvres: number
}

export type PersonDetail = {
  id: string
  full_name: string
  bio: string | null
  birth_date: string | null
  death_date: string | null
  filmographie: Record<string, WorkBref[]>
  nb_oeuvres: number
}

export type Reglages = {
  echelle: 'dix' | 'cinq'
  mouvement: 'systeme' | 'reduit'
  densite: 'confortable' | 'compacte'
  /** Apparaître dans le classement de ses amis mutuels ; « auto » suit la visibilité. */
  classement_amis: 'auto' | 'oui' | 'non'
  /** Lot T : accents du profil assortis à la bannière, ou ceux de l'application. */
  theme_profil: 'personae' | 'banniere'
  /** Lot X : ambiance et place de la bande de navigation (ordinateur). */
  ambiance: Ambiance
  position_barre: PositionBarre
  raccourci_recherche: boolean
}

export type Ambiance = 'cinema' | 'musique' | 'lecture' | 'series'
export type PositionBarre = 'haut' | 'bas' | 'gauche' | 'droite'

export type Gouts = { types: string[]; genres: string[] }

export type MotifAvatar =
  | 'masque'
  | 'bobine'
  | 'plume'
  | 'vinyle'
  | 'clap'
  | 'loupe'
  | 'lune'
  | 'coeur'
  | 'casque'
  | 'camera'

/** Lot U : `motif` toujours rempli ; `image_version` si une photo est visible. */
export type Avatar = { motif: MotifAvatar; image_version: string | null }

export type Visibilite = 'prive' | 'public'

export type Utilisateur = {
  id: string
  pseudo: string
  display_name: string | null
  bio: string | null
  /** AD1 : adresse de la console admin, pour les seuls comptes désignés. */
  console_url: string | null
  visibilite: Visibilite
  banniere_genre: string | null
  reglages: Reglages
  gouts: Gouts
  avatar: Avatar
  /** Lot U2 : bannière importée (null = bannière dessinée du genre). */
  banniere_version: string | null
}

export type StatsGouts = {
  genres: { slug: string; label: string; nombre: number; moyenne: string | null }[]
  notes: { tranche: number; nombre: number }[]
  decennies: { decennie: number; nombre: number }[]
  activite: { mois: string; nombre: number }[]
}

export type Suggestion = { work: WorkBref; raison: string }

export type Profil = {
  id: string
  pseudo: string
  display_name: string | null
  /** Vrai quand ce profil est privé ET que le visiteur n'en est pas titulaire. */
  prive: boolean
  est_moi: boolean
  visibilite: Visibilite
  banniere_genre: string | null
  theme_profil: 'personae' | 'banniere'
  avatar: Avatar
  banniere_version: string | null
  bio: string | null
  nb_avis: number
  nb_collection: number
  nb_vus: number
  note_moyenne: string | null
  repartition: Record<string, number>
  coups_de_coeur: WorkBref[]
  vitrine: WorkBref[]
  gouts: StatsGouts | null
  badges_epingles: Badge[]
  nb_badges: number
  nb_badges_total: number
  nb_abonnements: number
  nb_abonnes: number
  je_le_suis: boolean | null
}

export type EntreeCollection = {
  id: string
  statut: string
  is_favorite: boolean
  is_highlight: boolean
  consumed_at: string | null
  work: WorkBref
}

export type Activite = {
  auteur_pseudo: string
  auteur_id: string
  rating: string
  body: string | null
  created_at: string
  work: WorkBref
}

export type Theme = {
  slug: string
  label: string
  description: string | null
  oeuvres: WorkBref[]
  /** Lot Y : paires [œuvre d'origine, adaptation], par slug. */
  paires: [string, string][]
}

export type Accueil = {
  selections: Theme[]
  activite: Activite[]
  decouverte: WorkBref[]
}

export type Liste<T> = {
  items: T[]
  total: number
  limite: number
  decalage: number
}

/** Lot K — badges et classement entre amis. */
export type Domaine = 'film' | 'serie' | 'book' | 'album'

export type Badge = {
  code: string
  /** Clé de la famille : un domaine (« film »…) ou une famille du lot W (« explorateur »…). */
  domaine: string
  famille: string
  palier: number
  nom: string
  /** Jour (heure de Paris) où le seuil a été atteint ; null tant que non obtenu. */
  obtenu_le: string | null
  /** Lot W : dessin, niveau visuel 0 à 7, critère écrit, chiffre affiché ou non. */
  forme: string
  rang: number
  critere: string
  chiffre: boolean
}

export type FamilleBadges = {
  domaine: string
  famille: string
  groupe: string
  /** Badge d'état : suit la situation actuelle (amis, vitrine) et se perd si elle change. */
  etat: boolean
  compte: number
  badges: Badge[]
}

export type Badges = {
  familles: FamilleBadges[]
  epingles: Badge[]
  epingles_max: number
}

export type LigneClassement = {
  rang: number
  user_id: string
  pseudo: string
  display_name: string | null
  score: number
  par_domaine: Record<Domaine, number>
  moi: boolean
}

export type Classement = {
  periode: 'mois' | 'total'
  depuis: string | null
  lignes: LigneClassement[]
  amis_absents: number
}
