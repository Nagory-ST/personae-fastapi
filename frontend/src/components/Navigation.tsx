/**
 * Retour contextuel et titres de page.
 *
 * Constat du comparatif (17/12) : un « Retour » nu, branché sur
 * `history.back()`, sort du site quand on arrive par un lien direct, et ne dit
 * jamais OÙ il ramène. Ici le bouton annonce sa destination (« Retour à Blade
 * Runner ») et, sans page précédente dans l'application, mène à un parent
 * logique au lieu de quitter Personae.
 *
 * La piste vit en mémoire du module : elle survit aux navigations internes
 * (l'application ne se recharge pas) et disparaît au rechargement. Aucun
 * stockage navigateur — règle du banc commun.
 */

'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useEffect, useState } from 'react'
import { Icon } from './Icon'

/** `chemin` identifie la page ; `href` y ramène avec ses filtres (?genre=…). */
type Etape = { chemin: string; href: string; titre: string }

const PISTE: Etape[] = []
const PROFONDEUR_MAX = 30
// Le bouton se monte AVANT que sa page ne s'enregistre (les effets des
// enfants passent d'abord) : il doit être prévenu quand la piste change.
const ECOUTEURS = new Set<() => void>()
const prevenir = () => ECOUTEURS.forEach((f) => f())

/** Enregistre la page courante et son titre ; met aussi à jour `<title>`. */
export function useTitrePage(titre: string | null | undefined): void {
  const chemin = usePathname()
  useEffect(() => {
    if (!titre) return
    document.title = `${titre} — Personae`
    const href = window.location.pathname + window.location.search
    const derniere = PISTE[PISTE.length - 1]
    if (PISTE[PISTE.length - 2]?.chemin === chemin) {
      // Retour arrière (navigateur ou aller-retour A → B → A) : on dépile au
      // lieu d'empiler, sinon le bouton annoncerait la page qu'on vient de
      // quitter.
      PISTE.pop()
      Object.assign(PISTE[PISTE.length - 1], { titre, href })
    } else if (derniere?.chemin === chemin) {
      Object.assign(derniere, { titre, href })
    } else {
      PISTE.push({ chemin, href, titre })
      if (PISTE.length > PROFONDEUR_MAX) PISTE.shift()
    }
    prevenir()
  }, [titre, chemin])
}

/** À appeler quand une page change son adresse sans changer de titre (filtres
 *  d'Explorer) : le retour ramènera aux filtres EN COURS, pas aux anciens. */
export function majHrefCourant(): void {
  const derniere = PISTE[PISTE.length - 1]
  if (derniere?.chemin === window.location.pathname) {
    derniere.href = window.location.pathname + window.location.search
  }
}

/** Page précédente connue, hors page courante. */
function precedente(chemin: string): Etape | null {
  for (let i = PISTE.length - 1; i >= 0; i -= 1) {
    if (PISTE[i].chemin !== chemin) return PISTE[i]
  }
  return null
}

export function BoutonRetour({
  repli,
}: {
  /** Destination quand on n'a pas de page précédente (arrivée par lien direct). */
  repli: { href: string; libelle: string }
}) {
  const chemin = usePathname()
  // Lu après montage : la piste n'existe pas côté serveur.
  const [avant, setAvant] = useState<Etape | null>(null)
  useEffect(() => {
    const lire = () => setAvant(precedente(chemin))
    lire()
    ECOUTEURS.add(lire)
    return () => {
      ECOUTEURS.delete(lire)
    }
  }, [chemin])

  const style = {
    gap: 'var(--space-2)',
    fontSize: 'var(--text-ui)',
    color: 'var(--color-text-secondary)',
  }

  if (!avant) {
    return (
      <Link href={repli.href} className="flex items-center self-start hover:text-text" style={style}>
        <Icon nom="back" taille={16} />
        {repli.libelle}
      </Link>
    )
  }

  return (
    <Link
      href={avant.href}
      onClick={(evenement) => {
        // Ctrl-clic, clic molette : nouvel onglet, la piste de CET onglet reste.
        if (evenement.button !== 0 || evenement.ctrlKey || evenement.metaKey || evenement.shiftKey) return
        // On RETOURNE à la page annoncée (pas un history.back() aveugle) : le
        // libellé et la destination ne peuvent pas diverger. La piste est
        // rabattue jusqu'à elle, qui se réenregistrera à l'arrivée.
        while (PISTE.length && PISTE[PISTE.length - 1] !== avant) PISTE.pop()
        PISTE.pop()
      }}
      className="flex items-center self-start hover:text-text"
      style={style}
    >
      <Icon nom="back" taille={16} />
      Retour à {avant.titre}
    </Link>
  )
}
