/** Ce que partagent les écrans où l'on saisit : ne rien perdre, et dire où on en est. */

'use client'

import { useEffect, useRef, useState } from 'react'

/** Quitter avec une saisie en cours demande confirmation. */
export function useRetenir(modifie: boolean) {
  useEffect(() => {
    if (!modifie) return
    const garder = (e: BeforeUnloadEvent) => e.preventDefault()
    // Les liens internes ne rechargent pas la page : `beforeunload` ne les voit pas.
    const lien = (e: MouseEvent) => {
      const cible = (e.target as Element).closest('a[href]:not([target]):not([href^="#"]), [data-quitte]')
      if (cible && !window.confirm('Quitter sans enregistrer vos modifications ?')) {
        e.preventDefault()
        e.stopPropagation()
      }
    }
    window.addEventListener('beforeunload', garder)
    window.addEventListener('click', lien, true)
    return () => {
      window.removeEventListener('beforeunload', garder)
      window.removeEventListener('click', lien, true)
    }
  }, [modifie])
}

/** Envoi en cours. Un formulaire figé pendant l'envoi fait perdre le focus au
 *  navigateur : on le rend, au clavier, là où il était. */
export function useEnvoi() {
  const [enCours, setEnCours] = useState(false)
  const avant = useRef<Element | null>(null)
  useEffect(() => {
    if (enCours || !avant.current) return
    if (document.activeElement === document.body) (avant.current as HTMLElement).focus()
    avant.current = null
  }, [enCours])
  return [
    enCours,
    (v: boolean) => {
      if (v) avant.current = document.activeElement
      setEnCours(v)
    },
  ] as const
}

/** Avant de retirer une ligne : le focus passe à la suivante, sinon à la précédente. */
export function quitterLigne(bouton: Element) {
  const li = bouton.closest('li')
  const voisine = li?.nextElementSibling ?? li?.previousElementSibling
  const cible = voisine?.querySelector<HTMLElement>('.outils button:last-child') ?? li?.closest('section')?.querySelector<HTMLElement>('[role=combobox]')
  cible?.focus()
}

/** Barre du bas : état, annulation, enregistrement. */
export function Pied({
  modifie,
  enCours,
  erreur,
  etat,
  libelle = 'Enregistrer',
  onAnnuler,
  children,
}: {
  modifie: boolean
  enCours: boolean
  erreur?: string | null
  etat?: string
  libelle?: string
  onAnnuler?: () => void
  children?: React.ReactNode
}) {
  return (
    <div className="pied" data-modifie={modifie || undefined}>
      <div>
        <p role="alert" className="erreur">
          {erreur}
        </p>
        {!erreur && <p>{modifie ? 'Modifications non enregistrées' : (etat ?? 'Tout est enregistré')}</p>}
      </div>
      {children}
      {modifie && onAnnuler && (
        <button type="button" className="bouton trait" onClick={onAnnuler}>
          Annuler les modifications
        </button>
      )}
      <button className="bouton plein" disabled={enCours} aria-disabled={!modifie}>
        {enCours ? 'Enregistrement…' : libelle}
      </button>
    </div>
  )
}

/** Monter, descendre : au clavier comme à la souris, le focus suit la ligne. */
export function Ordre({ nom, i, total, onDeplacer }: { nom: string; i: number; total: number; onDeplacer: (pas: number) => void }) {
  return (
    <>
      <button type="button" aria-label={`Monter ${nom}`} aria-disabled={i === 0} onClick={() => i > 0 && onDeplacer(-1)}>
        ↑
      </button>
      <button type="button" aria-label={`Descendre ${nom}`} aria-disabled={i === total - 1} onClick={() => i < total - 1 && onDeplacer(1)}>
        ↓
      </button>
    </>
  )
}

export function deplacer<T>(liste: T[], i: number, pas: number): T[] {
  const l = [...liste]
  ;[l[i], l[i + pas]] = [l[i + pas], l[i]]
  return l
}

const quand = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })

export function Historique({
  lignes,
  actions,
}: {
  lignes: { moment: string; acteur: string; action: string; detail: string | null }[]
  actions: Record<string, string>
}) {
  return (
    <section className="panneau">
      <h2>Historique</h2>
      {lignes.length === 0 && <p>Aucune modification depuis la console.</p>}
      <ul className="historique">
        {lignes.map((h, i) => (
          <li key={i}>
            <time dateTime={h.moment}>{quand.format(new Date(h.moment))}</time>
            <span>
              {h.acteur} : {[actions[h.action], h.detail].filter(Boolean).join(' ') || h.action}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}
