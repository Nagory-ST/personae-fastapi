import Link from 'next/link'

export default function Introuvable() {
  return (
    <>
      <h1>Page introuvable</h1>
      <p>
        <Link href="/">Revenir au tableau de bord</Link>
      </p>
    </>
  )
}
