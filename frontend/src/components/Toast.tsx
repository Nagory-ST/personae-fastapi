/**
 * Confirmation discrète avec « Annuler » — vu partout dans le comparatif
 * (Gmail, Letterboxd, SensCritique) et absent de la démo.
 *
 * Une action se défait pendant quelques secondes au lieu d'être précédée d'une
 * boîte « Êtes-vous sûr ? ». Le message est annoncé aux lecteurs d'écran
 * (`aria-live`) et le bouton reste atteignable au clavier.
 */

'use client'

import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'

type Annonce = { id: number; message: string; annuler?: () => void | Promise<void> }

// 10 s, et la minuterie s'arrête tant que la souris ou le focus est dessus
// (WCAG 2.2.1) : au clavier, « Annuler » reste atteignable sans course.
const DUREE_MS = 10000

const Contexte = createContext<(message: string, annuler?: Annonce['annuler']) => void>(
  () => undefined,
)

/** `annoncer("Retiré de ma collection", () => remettre())` */
export function useAnnonce() {
  return useContext(Contexte)
}

export function FournisseurAnnonces({ children }: { children: React.ReactNode }) {
  const [annonce, setAnnonce] = useState<Annonce | null>(null)
  const [suspendue, setSuspendue] = useState(false)
  const compteur = useRef(0)

  const annoncer = useCallback((message: string, annuler?: Annonce['annuler']) => {
    compteur.current += 1
    setAnnonce({ id: compteur.current, message, annuler })
  }, [])

  useEffect(() => {
    if (!annonce || suspendue) return
    const minuterie = window.setTimeout(() => setAnnonce(null), DUREE_MS)
    return () => window.clearTimeout(minuterie)
  }, [annonce, suspendue])

  return (
    <Contexte.Provider value={annoncer}>
      {children}
      {/* La région existe en permanence : un lecteur d'écran n'annonce que les
          changements d'une région DÉJÀ présente dans la page. */}
      <div aria-live="polite" role="status" className="annonces">
        {annonce && (
          <div
            key={annonce.id}
            onMouseEnter={() => setSuspendue(true)}
            onMouseLeave={() => setSuspendue(false)}
            onFocus={() => setSuspendue(true)}
            onBlur={() => setSuspendue(false)}
            className="flex items-center rounded-md border border-border"
            style={{
              gap: 'var(--space-4)',
              padding: 'var(--space-3) var(--space-4)',
              background: 'var(--color-surface)',
              fontSize: 'var(--text-ui)',
              color: 'var(--color-text)',
            }}
          >
            <span>{annonce.message}</span>
            {annonce.annuler && (
              <button
                type="button"
                onClick={async () => {
                  const annuler = annonce.annuler
                  setAnnonce(null)
                  await annuler?.()
                }}
                className="font-semibold"
                style={{ color: 'var(--color-text-accent)' }}
              >
                Annuler
              </button>
            )}
            <button
              type="button"
              onClick={() => setAnnonce(null)}
              aria-label="Fermer le message"
              style={{ color: 'var(--color-text-secondary)', padding: '0 var(--space-1)' }}
            >
              ×
            </button>
          </div>
        )}
      </div>
    </Contexte.Provider>
  )
}
