/**
 * Client de l'API de la console (même origine, cookie `httpOnly`).
 *
 * Un 401 sur n'importe quel appel prévient la garde (`Garde.tsx`), qui revient
 * à la connexion : aucune page n'a à gérer la fin de session.
 */

import type { Couverture } from '@/components/Jaquette'

export const SESSION_FINIE = 'console:session-finie'

export class ErreurApi extends Error {
  constructor(
    public readonly statut: number,
    message: string,
  ) {
    super(message)
    this.name = 'ErreurApi'
  }
}

export async function api<T>(methode: 'GET' | 'POST' | 'PUT', chemin: string, corps?: unknown): Promise<T> {
  let reponse: Response
  try {
    reponse = await fetch(`/api${chemin}`, {
      method: methode,
      headers: { 'Content-Type': 'application/json' },
      body: methode !== 'GET' ? JSON.stringify(corps ?? {}) : undefined,
      cache: 'no-store',
    })
  } catch {
    throw new ErreurApi(0, 'Le service ne répond pas. Vérifiez qu’il est démarré.')
  }
  if (!reponse.ok) {
    const detail = (await reponse.json().catch(() => null))?.detail
    // Refus de validation : le premier message écrit par nous, sinon un texte général.
    const ecrit = Array.isArray(detail) && detail.find((d) => d?.type === 'value_error')?.msg
    const message =
      typeof detail === 'string'
        ? detail
        : ecrit
          ? String(ecrit).replace(/^Value error, /, '')
          : 'Vérifiez les champs saisis.'
    // Un 401 pendant la connexion elle-même veut seulement dire « mauvais code ».
    const connexion = methode === 'POST' && /^\/(connexion|code|activation)$/.test(chemin)
    if (reponse.status === 401 && !connexion) window.dispatchEvent(new Event(SESSION_FINIE))
    throw new ErreurApi(reponse.status, reponse.status >= 500 ? 'Une erreur est survenue.' : message)
  }
  return reponse.status === 204 ? (undefined as T) : ((await reponse.json()) as T)
}

export type Etat = {
  etape: 'connexion' | 'activation' | 'code' | 'ouverte'
  nom: string | null
  codes_secours_restants: number | null
  mode: string | null
  personae_url: string | null
}

export type Action = {
  id: string
  moment: string
  acteur: string
  action: string
  cible: string | null
  cible_type: string
  cible_id: string
  cible_compte: string | null
  motif: string | null
}
export type PageJournal = { items: Action[]; total: number; admins: { id: string; nom: string }[] }

export type LigneCompte = {
  id: string
  pseudo: string
  nom: string | null
  formule: 'gratuite' | 'prime'
  profil: 'prive' | 'public'
  actif: boolean
  avis: number
  collection: number
  inscrit_le: string
}
export type PageComptes = { items: LigneCompte[]; total: number; actifs: number; desactives: number }
export type Compte = LigneCompte & {
  avis_retires: number
  photo: string | null
  banniere: string | null
  lien_console: boolean
  historique: Historique
}
export type AvisModere = {
  id: string
  compte_id: string
  pseudo: string
  compte_actif: boolean
  oeuvre_id: string
  oeuvre: string
  corbeille: boolean
  empreinte: string
  note: number
  texte: string | null
  publie_le: string
  retire: boolean
  motif: string | null
}
export type PageAvis = { items: AvisModere[]; total: number; publies: number; retires: number }
export const FORMULES = { gratuite: 'Gratuite', prime: 'Prime' }

export type Reference = { code: string; label: string }
export type References = {
  types: Reference[]
  genres: Reference[]
  roles: (Reference & { pour: string | null })[]
  relations: Reference[]
  selections: Reference[]
  ambiances: Reference[]
}

export type Ligne = {
  id: string
  slug: string
  titre: string
  type: string
  annee: number | null
  genre_label: string | null
  couverture: Couverture
  manuelle: boolean
  credits: number
  avis: number
  collections: number
  manque: string[]
  supprimee_le: string | null
  effacee_le: string | null
}
export type PageOeuvres = { items: Ligne[]; total: number; par_type: Record<string, number> }

export type Credit = { personne_id: string | null; nom: string; role: string; personnage: string | null }
export type Relation = {
  oeuvre_id: string
  type: string
  titre: string
  oeuvre_type: string
  annee: number | null
  corbeille: boolean
}
export type Fiche = {
  id: string
  slug: string
  version: number
  supprimee_le: string | null
  effacee_le: string | null
  type: string
  titre: string
  titre_original: string | null
  date_sortie: string | null
  precision: 'day' | 'year'
  /** « 431 av. J.-C. » : quand la date ne s'écrit pas autrement. */
  date_libelle: string | null
  langue: string | null
  synopsis: string | null
  /** Article d'où vient le résumé. Nul : il est de nous. */
  resume: { langue: string; article: string; url: string; modifie: boolean } | null
  duree: number | null
  attributs: Record<string, string | number>
  /** Choix enregistré ; nul : automatique. */
  ambiance: string | null
  couverture: Couverture
  genres: string[]
  credits: Credit[]
  relations: Relation[]
  selections: string[]
  historique: { moment: string; acteur: string; action: string; detail: string | null }[]
}

export type Impact = {
  oeuvres: number
  avis: number
  collections: number
  epingles: number
  personnes: string[]
  limite: string
}

export const TYPES: Record<string, string> = { film: 'Film', serie: 'Série', book: 'Livre', album: 'Album' }

export const jour = (d: string) => new Intl.DateTimeFormat('fr-FR', { dateStyle: 'long' }).format(new Date(d))
export const pluriel = (n: number, un: string, plusieurs = `${un}s`) => `${n} ${n > 1 ? plusieurs : un}`

export type Historique = Fiche['historique']

export type LignePersonne = {
  id: string
  nom: string
  roles: string[]
  oeuvres: number
  naissance: string | null
  deces: string | null
  manque: string[]
}
export type PagePersonnes = { items: LignePersonne[]; total: number }
export type FichePersonne = {
  id: string
  empreinte: string
  nom: string
  bio: string | null
  naissance: string | null
  deces: string | null
  visible: boolean
  participations: {
    oeuvre_id: string
    titre: string
    type: string
    annee: number | null
    role: string
    personnage: string | null
    corbeille: boolean
  }[]
  proches: Suggestion[]
  historique: Historique
}
export type Suggestion = { id: string; nom: string; oeuvres: string[] }

export type Genres = { genres: { code: string; label: string; oeuvres: number }[]; empreinte: string }

export type Selections = {
  selections: { code: string; label: string; description: string | null; publiee: boolean; oeuvres: number }[]
  empreinte: string
}
export type OeuvreRangee = { id: string; titre: string; type: string; annee: number | null; corbeille: boolean }
export type Selection = {
  code: string
  label: string
  description: string | null
  publiee: boolean
  oeuvres: OeuvreRangee[]
  empreinte: string
  historique: Historique
}

/** Une date de personne est connue au jour (« 1961-10-31 ») ou à l'année (« 1961 »). */
export const dateEcrite = (d: string | null) => (d && d.length > 4 ? d.split('-').reverse().join('/') : d ? String(Number(d)) : '')
/** L'inverse. `undefined` : illisible. */
export function dateLue(v: string): string | null | undefined {
  const t = v.trim()
  if (!t) return null
  if (/^\d{1,4}$/.test(t)) return t.padStart(4, '0')
  const m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(t)
  return m ? `${m[3]}-${m[2].padStart(2, '0')}-${m[1].padStart(2, '0')}` : undefined
}

export const oeuvresPour = async (q: string) =>
  (await api<PageOeuvres>('GET', `/oeuvres?q=${encodeURIComponent(q)}`)).items

/* Équipe (AD4) */
export const STATUTS = { a_faire: 'À faire', en_cours: 'En cours', a_verifier: 'À vérifier', fait: 'Fait' }
export type Statut = keyof typeof STATUTS
export const PRIORITES = { haute: 'Haute', normale: 'Normale', basse: 'Basse' }
export const ETATS = { a_venir: 'À venir', en_cours: 'En cours', fait: 'Fait' }
export type SaisieTache = {
  titre: string
  description: string | null
  lot_id: string | null
  statut: Statut
  priorite: keyof typeof PRIORITES
  bloquant: boolean
  responsable_id: string | null
  echeance: string | null
}
export type Tache = SaisieTache & {
  id: string
  lot: string | null
  projet: string | null
  responsable: string | null
  en_retard: boolean
  fait_le: string | null
  empreinte: string
}
export type Taches = { items: Tache[]; faites: number; aujourdhui: string }
/** `ferme` : compte désactivé ou projet archivé. On filtre encore dessus, on ne le choisit plus. */
export type Organisation = { admins: { id: string; nom: string; ferme: boolean }[]; lots: { id: string; nom: string; ferme: boolean; projet_id: string; projet: string }[] }
export type LigneProjet = { id: string; nom: string; description: string | null; echeance: string | null; archive: boolean; lots: number; lots_faits: number; bloquants: number }
export type Lot = {
  id: string
  nom: string
  description: string | null
  etat: keyof typeof ETATS
  echeance: string | null
  taches: number
  taches_faites: number
  empreinte: string
}
export type Projet = { id: string; nom: string; description: string | null; echeance: string | null; archive: boolean; empreinte: string; lots: Lot[]; bloquants: Tache[] }
export type Note = {
  id: string
  titre: string
  texte: string | null
  etiquette: string | null
  auteur: string | null
  creee_le: string
  tache_id: string | null
  empreinte: string
}
export type Notes = { items: Note[]; etiquettes: string[] }

/** « 2027-01-15 » → « 15 janv. », avec l'année si ce n'est pas l'année en cours. */
export const jourCourt = (d: string, aujourdhui: string) =>
  new Intl.DateTimeFormat('fr-FR', {
    day: 'numeric',
    month: 'short',
    year: d.slice(0, 4) === aujourdhui.slice(0, 4) ? undefined : 'numeric',
    timeZone: 'UTC',
  }).format(new Date(d))

const jourParis = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Paris' })
export const aujourdhui = () => jourParis.format(new Date())
export const moisCourant = () => aujourdhui().slice(0, 7)

/* Tableau de bord (AD5) */
export type Tableau = {
  a_faire: { taches: { id: string; titre: string; echeance: string; en_retard: boolean; responsable: string | null }[]; retards: number; bloquants: number; corbeille: number; a_completer: number }
  chiffres: { oeuvres: { code: string; label: string; nombre: number }[]; personnes: number; comptes: number; desactives: number; avis: number }
  etat: {
    services: { service: string; etat: 'en_marche' | 'muet' | 'jamais_vu'; vu_le: string | null; demarre_le: string | null; a_jour: boolean }[]
    schema_base: string
    schema_a_jour: boolean
    taille_base: number
    purge_le: string | null
    erreurs: { service: string; methode: string; route: string; type: string; nombre: number; derniere: string }[]
    nb_erreurs: number
    import_: { debut: string; fin: string | null; statut: 'running' | 'ok' | 'partial' | 'failed'; importees: number; a_verifier: number; echecs: number } | null
  }
  actions: { moment: string; acteur: string; action: string; cible: string | null }[]
}
