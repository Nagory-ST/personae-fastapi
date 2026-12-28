import { EtatHorsPerimetre } from '@/components/Etats'

/** Quiz — pas encore dans la bêta, comme les débats. */
export default function PageQuiz() {
  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-6)' }}>
      <h1 className="font-display" style={{ fontSize: 'var(--text-display)', fontWeight: 700 }}>
        Quiz
      </h1>
      <EtatHorsPerimetre
        titre="Les quiz viendront plus tard"
        quand="Cinq questions par semaine sur les œuvres notées."
      />
    </div>
  )
}
