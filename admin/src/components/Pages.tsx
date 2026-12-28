/** Pagination d'une liste ; rien s'il n'y a qu'une page. */
export function Pages({ numero, pages, onAller }: { numero: number; pages: number; onAller: (page: string) => void }) {
  if (pages <= 1) return null
  return (
    <nav className="pages" aria-label="Pages">
      <button className="bouton trait" disabled={numero <= 1} onClick={() => onAller(numero > 2 ? String(numero - 1) : '')}>
        Précédente
      </button>
      <span>
        Page {numero} sur {pages}
      </span>
      <button className="bouton trait" disabled={numero >= pages} onClick={() => onAller(String(numero + 1))}>
        Suivante
      </button>
    </nav>
  )
}
