/**
 * Entrée de la console : mot de passe, puis code OTP. À la première connexion,
 * le mot de passe provisoire est remplacé et le téléphone enregistré.
 */

'use client'

import { useEffect, useRef, useState } from 'react'
import { api, ErreurApi, type Etat } from '@/lib/api'

type Etape = 'connexion' | 'activation' | 'code' | 'codes'

function useEnvoi(action: () => Promise<void>, surErreur?: (e: ErreurApi) => void) {
  const [erreur, setErreur] = useState<string | null>(null)
  const [enCours, setEnCours] = useState(false)
  async function envoyer(e: React.FormEvent) {
    e.preventDefault()
    if (enCours) return
    setErreur(null)
    setEnCours(true)
    try {
      await action()
    } catch (x) {
      setErreur((x as ErreurApi).message)
      surErreur?.(x as ErreurApi)
    } finally {
      setEnCours(false)
    }
  }
  return { erreur, enCours, envoyer }
}

function Erreur({ texte }: { texte: string | null }) {
  // La région reste montée : un lecteur d'écran n'annonce pas celle qui apparaît déjà remplie.
  return (
    <p role="alert" className="erreur">
      {texte}
    </p>
  )
}

export function Connexion({ depart, onOuverte }: { depart: Etat['etape']; onOuverte: () => void }) {
  const [etape, setEtape] = useState<Etape>(depart === 'ouverte' ? 'connexion' : depart)
  const [codes, setCodes] = useState<string[]>([])
  const titre = useRef<HTMLHeadingElement>(null)
  const premier = useRef(true)

  // À chaque changement d'étape, le focus suit (sauf au premier affichage).
  useEffect(() => {
    if (premier.current) premier.current = false
    else titre.current?.focus()
  }, [etape])

  return (
    <div className="entree">
      <header className="entree-marque">
        <p className="marque-nom">Personae</p>
        <p className="marque-role">Administration</p>
        <p className="marque-note">
          Accès réservé. Chaque connexion et chaque modification sont inscrites au journal.
        </p>
      </header>
      <main className="entree-corps">
        {etape === 'connexion' && <MotDePasse titre={titre} onSuite={setEtape} />}
        {etape === 'code' && (
          <Code titre={titre} onOuverte={onOuverte} onRetour={() => setEtape('connexion')} />
        )}
        {etape === 'activation' && (
          <Activation
            titre={titre}
            onRetour={() => setEtape('connexion')}
            onCodes={(c) => {
              setCodes(c)
              setEtape('codes')
            }}
          />
        )}
        {etape === 'codes' && <CodesSecours titre={titre} codes={codes} onOuverte={onOuverte} />}
      </main>
    </div>
  )
}

type Titre = { titre: React.RefObject<HTMLHeadingElement | null> }

function MotDePasse({ titre, onSuite }: Titre & { onSuite: (e: Etape) => void }) {
  const [email, setEmail] = useState('')
  const [mdp, setMdp] = useState('')
  const { erreur, enCours, envoyer } = useEnvoi(async () => {
    const etat = await api<Etat>('POST', '/connexion', { email, mot_de_passe: mdp })
    onSuite(etat.etape as Etape)
  })
  return (
    <form onSubmit={envoyer} className="formulaire">
      <h1 ref={titre} tabIndex={-1}>
        Connexion
      </h1>
      <p>Avec votre compte d’administration. Votre compte Personae ne fonctionne pas ici.</p>
      <label className="champ">
        <span>Adresse électronique</span>
        <input type="email" required autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <label className="champ">
        <span>Mot de passe</span>
        <input type="password" required autoComplete="current-password" value={mdp} onChange={(e) => setMdp(e.target.value)} />
      </label>
      <Erreur texte={erreur} />
      <button className="bouton plein" disabled={enCours}>
        {enCours ? 'Vérification…' : 'Continuer'}
      </button>
    </form>
  )
}

function ChampCode({ valeur, onChange }: { valeur: string; onChange: (v: string) => void }) {
  return (
    <label className="champ">
      <span>Code à 6 chiffres</span>
      <input
        className="code"
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="[0-9]{6}"
        title="6 chiffres"
        required
        value={valeur}
        onChange={(e) => onChange(e.target.value.replace(/\D/g, '').slice(0, 6))}
      />
    </label>
  )
}

function Code({ titre, onOuverte, onRetour }: Titre & { onOuverte: () => void; onRetour: () => void }) {
  const [code, setCode] = useState('')
  const [secours, setSecours] = useState(false)
  const { erreur, enCours, envoyer } = useEnvoi(
    async () => {
      await api<Etat>('POST', '/code', { code })
      onOuverte()
    },
    () => setCode(''),
  )
  return (
    <form onSubmit={envoyer} className="formulaire">
      <h1 ref={titre} tabIndex={-1}>
        {secours ? 'Code de secours' : 'Code de vérification'}
      </h1>
      <p>
        {secours
          ? 'Saisissez l’un de vos codes de secours. Chacun ne sert qu’une fois.'
          : 'Ouvrez votre application d’authentification et saisissez le code affiché pour « Personae Administration ».'}
      </p>
      {secours ? (
        <label className="champ">
          <span>Code de secours</span>
          <input required minLength={16} maxLength={24} autoComplete="off" spellCheck={false} placeholder="XXXX-XXXX-XXXX-XXXX" value={code} onChange={(e) => setCode(e.target.value)} />
        </label>
      ) : (
        <ChampCode valeur={code} onChange={setCode} />
      )}
      <Erreur texte={erreur} />
      <button className="bouton plein" disabled={enCours}>
        {enCours ? 'Vérification…' : 'Se connecter'}
      </button>
      <div className="liens">
        <button
          type="button"
          className="lien"
          onClick={() => {
            setSecours(!secours)
            setCode('')
          }}
        >
          {secours ? 'Utiliser mon application' : 'Téléphone perdu : utiliser un code de secours'}
        </button>
        <button type="button" className="lien" onClick={onRetour}>
          Changer de compte
        </button>
      </div>
    </form>
  )
}

function Activation({ titre, onCodes, onRetour }: Titre & { onCodes: (c: string[]) => void; onRetour: () => void }) {
  const [qr, setQr] = useState<{ cle: string; qr: string } | null>(null)
  const [mdp, setMdp] = useState('')
  const [confirme, setConfirme] = useState('')
  const [code, setCode] = useState('')
  const [chargement, setChargement] = useState<string | null>(null)
  const { erreur, enCours, envoyer } = useEnvoi(async () => {
    if (mdp !== confirme) throw new ErreurApi(422, 'Les deux mots de passe sont différents.')
    const r = await api<{ codes_secours: string[] }>('POST', '/activation', {
      nouveau_mot_de_passe: mdp,
      code,
    })
    onCodes(r.codes_secours)
  })

  useEffect(() => {
    api<{ cle: string; qr: string }>('GET', '/activation')
      .then(setQr)
      .catch((e: ErreurApi) => setChargement(e.message))
  }, [])

  return (
    <form onSubmit={envoyer} className="formulaire">
      <h1 ref={titre} tabIndex={-1}>
        Activer votre compte
      </h1>
      <p>À faire une seule fois, avec votre téléphone à portée de main.</p>
      <fieldset>
        <legend>1. Votre mot de passe</legend>
        <label className="champ">
          <span>Nouveau mot de passe (14 caractères au moins)</span>
          <input type="password" required minLength={14} autoComplete="new-password" value={mdp} onChange={(e) => setMdp(e.target.value)} />
        </label>
        <label className="champ">
          <span>Le même, une seconde fois</span>
          <input type="password" required autoComplete="new-password" value={confirme} onChange={(e) => setConfirme(e.target.value)} />
        </label>
      </fieldset>
      <fieldset>
        <legend>2. Votre téléphone</legend>
        <p>
          Scannez ce QR code avec une application d’authentification (Google Authenticator, Microsoft
          Authenticator, Aegis…).
        </p>
        <div className="qr">
          {qr ? (
            // Image générée par notre serveur en `data:` : rien à optimiser, rien d'externe.
            <img src={qr.qr} alt="QR code à scanner" width={190} height={190} />
          ) : (
            <span className="qr-vide">{chargement ?? 'Chargement…'}</span>
          )}
          {qr && (
            <details>
              <summary>Impossible de scanner ?</summary>
              <p>Saisissez cette clé dans l’application :</p>
              <code>{qr.cle.replace(/(.{4})/g, '$1 ').trim()}</code>
            </details>
          )}
        </div>
        <ChampCode valeur={code} onChange={setCode} />
      </fieldset>
      <Erreur texte={erreur} />
      <button className="bouton plein" disabled={enCours || !qr}>
        {enCours ? 'Activation…' : 'Activer'}
      </button>
      <button type="button" className="lien" onClick={onRetour}>
        Revenir à la connexion
      </button>
    </form>
  )
}

function CodesSecours({ titre, codes, onOuverte }: Titre & { codes: string[]; onOuverte: () => void }) {
  const [garde, setGarde] = useState(false)
  const [message, setMessage] = useState('')
  async function copier() {
    try {
      await navigator.clipboard.writeText(codes.join('\n'))
      setMessage('Codes copiés.')
    } catch {
      setMessage('Copie impossible ici : sélectionnez les codes à la main.')
    }
  }
  return (
    <div className="formulaire">
      <h1 ref={titre} tabIndex={-1}>
        Vos codes de secours
      </h1>
      <p>
        Si vous perdez votre téléphone, l’un d’eux remplace le code à 6 chiffres. Ils ne seront{' '}
        <strong>plus jamais affichés</strong> : rangez-les dans un gestionnaire de mots de passe ou sur
        papier.
      </p>
      <ul className="codes">
        {codes.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ul>
      <div className="rangee">
        <button type="button" className="bouton trait" onClick={copier}>
          Copier les 8 codes
        </button>
        <span role="status">{message}</span>
      </div>
      <label className="case">
        <input type="checkbox" checked={garde} onChange={(e) => setGarde(e.target.checked)} />
        Je les ai mis en lieu sûr
      </label>
      <button type="button" className="bouton plein" disabled={!garde} onClick={onOuverte}>
        Entrer dans la console
      </button>
    </div>
  )
}
