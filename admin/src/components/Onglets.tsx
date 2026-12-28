/** Un filtre à quelques valeurs, avec leur nombre. */
export function Onglets({ libelle, choix, actif, onChoisir }: { libelle: string; choix: [string, string, number][]; actif: string; onChoisir: (c: string) => void }) {
  return (
    <div className="onglets" role="group" aria-label={libelle}>
      {choix.map(([c, l, n]) => (
        <button key={c} aria-pressed={actif === c} onClick={() => onChoisir(c)}>
          {l} <small>{n}</small>
        </button>
      ))}
    </div>
  )
}
