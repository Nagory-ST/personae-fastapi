'use client'

import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { FormulaireOeuvre } from '@/components/FormulaireOeuvre'
import { api, ErreurApi, type References } from '@/lib/api'

export default function Nouvelle() {
  const router = useRouter()
  const [references, setReferences] = useState<References | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  useEffect(() => {
    api<References>('GET', '/references')
      .then(setReferences)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [])
  return (
    <>
      <p className="fil">
        <Link href="/oeuvres">Œuvres</Link>
      </p>
      <div className="tete">
        <h1>Ajouter une œuvre</h1>
      </div>
      {erreur && <p role="alert" className="erreur">{erreur}</p>}
      {!references && !erreur && <p role="status">Chargement…</p>}
      {references && (
        <FormulaireOeuvre fiche={null} references={references} onEnregistre={(f) => router.push(`/oeuvres/${f.id}?ajoutee=1`)} />
      )}
    </>
  )
}
