/** Projet et lot ont les mêmes champs, à l'état près. */

'use client'

import { ETATS } from '@/lib/api'
import { Fiche } from './Dialogue'
import { useFiche } from './Saisie'

export type SaisieProjet = { nom: string; description: string | null; echeance: string | null; etat?: keyof typeof ETATS }

export function FicheProjet({
  titre,
  depart,
  relire,
  bouton,
  suppression,
  onEnvoyer,
  onSupprimer,
  onFermer,
}: {
  titre: string
  depart: { saisie: SaisieProjet; empreinte?: string }
  relire?: () => Promise<{ saisie: SaisieProjet; empreinte?: string }>
  bouton: string
  suppression?: string
  onEnvoyer: (s: SaisieProjet, empreinte?: string) => Promise<void>
  onSupprimer?: (empreinte?: string) => Promise<void>
  onFermer: () => void
}) {
  const { s, empreinte, modifie, maj, reprendre } = useFiche<SaisieProjet>(
    depart,
    (c, a) => ({ nom: `nom « ${a.nom} »`, description: `description « ${a.description ?? ''} »`, echeance: `pour quand « ${a.echeance ?? ''} »`, etat: `état ${ETATS[a.etat ?? 'a_venir']}` })[c],
    relire,
  )
  return (
    <Fiche
      titre={titre}
      modifie={modifie}
      bouton={bouton}
      suppression={suppression}
      onEnvoyer={() => onEnvoyer(s, empreinte)}
      onSupprimer={onSupprimer && (() => onSupprimer(empreinte))}
      onReprendre={reprendre}
      onFermer={onFermer}
    >
      <label className="champ">
        <span>Nom</span>
        <input required autoFocus maxLength={120} value={s.nom} onChange={(e) => maj({ nom: e.target.value })} />
      </label>
      <label className="champ">
        <span>En une phrase</span>
        <textarea rows={2} maxLength={500} value={s.description ?? ''} onChange={(e) => maj({ description: e.target.value || null })} />
      </label>
      <div className="grille">
        {s.etat && (
          <label className="champ deux">
            <span>État</span>
            <select value={s.etat} onChange={(e) => maj({ etat: e.target.value as SaisieProjet['etat'] })}>
              {Object.entries(ETATS).map(([c, l]) => (
                <option key={c} value={c}>
                  {l}
                </option>
              ))}
            </select>
          </label>
        )}
        <label className="champ deux">
          <span>Pour quand</span>
          <input maxLength={60} placeholder="avril 2027 (estimé)" value={s.echeance ?? ''} onChange={(e) => maj({ echeance: e.target.value || null })} />
        </label>
      </div>
    </Fiche>
  )
}
