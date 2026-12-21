/**
 * Réglages d'affichage du compte connecté (lot P) : échelle des notes,
 * mouvement, densité des cartes.
 *
 * Ils vivent sur le SERVEUR (ils suivent le compte d'un appareil à l'autre ;
 * rien dans le stockage du navigateur). Ici, une simple copie en mémoire que
 * l'en-tête met à jour à chaque lecture de la session, plus les attributs de
 * <html> que lit la feuille de style.
 */

import type { Reglages } from './types'

export const REGLAGES_PAR_DEFAUT: Reglages = {
  echelle: 'dix',
  mouvement: 'systeme',
  densite: 'confortable',
  classement_amis: 'auto',
  theme_profil: 'personae',
  ambiance: 'cinema',
  position_barre: 'haut',
  raccourci_recherche: true,
}

let courants: Reglages = REGLAGES_PAR_DEFAUT

export function reglagesCourants(): Reglages {
  return courants
}

/** Applique des réglages et renvoie leur signature (sert de clé de rendu). */
export function appliquerReglages(r: Partial<Reglages> | null | undefined): string {
  courants = { ...REGLAGES_PAR_DEFAUT, ...(r ?? {}) }
  if (typeof document !== 'undefined') {
    const racine = document.documentElement
    racine.dataset.mouvement = courants.mouvement
    racine.dataset.densite = courants.densite
  }
  return signature()
}

export function signature(): string {
  return `${courants.echelle}-${courants.densite}`
}

/** Prévient l'en-tête qu'il doit relire la session (réglages enregistrés). */
export const EVENEMENT_COMPTE = 'personae:compte-modifie'
