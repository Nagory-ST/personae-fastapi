'use client'

import Link from 'next/link'
import { useCallback, useEffect, useState } from 'react'
import { useRetourSession } from '@/components/Garde'
import { api, aujourdhui, ErreurApi, jourCourt, pluriel, type Tableau } from '@/lib/api'
import { ACTIONS } from '@/lib/journal'

const quand = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })
const nombre = new Intl.NumberFormat('fr-FR')
const SERVICES: Record<string, string> = { 'personae-api': 'Personae', 'personae-admin': 'Console' }
const ETATS = { en_marche: 'En marche', muet: 'Ne répond plus', jamais_vu: 'Jamais vu' }
const IMPORTS = { running: 'En cours', ok: 'Terminé', partial: 'Terminé', failed: 'Interrompu' }
const FREQUENCE = 60_000

const taille = (o: number) => (o < 1e9 ? `${Math.round(o / 1e6)} Mo` : `${(o / 1e9).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} Go`)

export default function PageTableau() {
  const [t, setT] = useState<Tableau | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const lire = useCallback(() => {
    api<Tableau>('GET', '/tableau')
      .then((r) => {
        setT(r)
        setErreur(null)
      })
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [])
  // Relu chaque minute, seulement si l'onglet est regardé.
  useEffect(() => {
    lire()
    const h = setInterval(() => document.visibilityState === 'visible' && lire(), FREQUENCE)
    return () => clearInterval(h)
  }, [lire])
  useRetourSession(lire)

  return (
    <>
      <h1>Tableau de bord</h1>
      <p role="alert" className="erreur">
        {erreur && `${erreur}${t ? ' Les chiffres ci-dessous datent de la dernière lecture.' : ''}`}
      </p>
      {!t && !erreur && <p role="status">Chargement…</p>}
      {t && (
        <div className="bord">
          <div>
            <AFaire t={t} />
            <Chiffres t={t} />
          </div>
          <div>
            <Etat t={t} />
            <Dernieres t={t} />
          </div>
        </div>
      )}
    </>
  )
}

function AFaire({ t }: { t: Tableau }) {
  const f = t.a_faire
  const jour = aujourdhui()
  const rappels = [
    f.bloquants > 0 && { href: '/projets', texte: `${pluriel(f.bloquants, 'point bloque', 'points bloquent')} l’ouverture`, lien: 'Voir les projets' },
    f.corbeille > 0 && { href: '/corbeille', texte: `${pluriel(f.corbeille, 'œuvre')} à la corbeille, effacement définitif sous 7 jours`, lien: 'Ouvrir la corbeille' },
    f.a_completer > 0 && { href: '/oeuvres?a_completer=true', texte: `${pluriel(f.a_completer, 'fiche')} sans résumé, sans date ou sans équipe`, lien: 'Compléter' },
  ].filter((x) => !!x)
  return (
    <section className="panneau" aria-labelledby="a-faire">
      <h2 id="a-faire">À faire</h2>
      {f.taches.length === 0 && <p className="aide">Aucune tâche à rendre dans les 7 jours.</p>}
      {f.taches.length > 0 && (
        <ul className="lignes">
          {f.taches.map((x) => (
            <li key={x.id}>
              <span>
                <Link href={`/taches?tache=${x.id}`}>{x.titre}</Link>
                <small>{x.responsable ?? 'Personne ne s’en charge'}</small>
              </span>
              <span className={x.en_retard ? 'ko' : undefined}>
                {x.en_retard && 'En retard, '}
                {jourCourt(x.echeance, jour)}
              </span>
            </li>
          ))}
        </ul>
      )}
      {f.retards > f.taches.filter((x) => x.en_retard).length && (
        <p>
          <Link href="/taches">{pluriel(f.retards, 'tâche')} en retard en tout</Link>
        </p>
      )}
      {rappels.length > 0 && (
        <ul className="lignes">
          {rappels.map((x) => (
            <li key={x.href}>
              <span>{x.texte}</span>
              <Link href={x.href}>{x.lien}</Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function Chiffres({ t }: { t: Tableau }) {
  const c = t.chiffres
  const lignes = [
    ...c.oeuvres.map((o) => ({ nom: o.label, n: o.nombre, href: `/oeuvres?type=${o.code}` })),
    { nom: 'Personnes', n: c.personnes, href: '/personnes' },
    { nom: 'Comptes', n: c.comptes, href: '/comptes', detail: c.desactives ? `dont ${pluriel(c.desactives, 'désactivé')}` : undefined },
    { nom: 'Avis publiés', n: c.avis, href: '/avis' },
  ]
  return (
    <section className="panneau" aria-labelledby="chiffres">
      <h2 id="chiffres">Dans Personae</h2>
      <ul className="lignes">
        {lignes.map((l) => (
          <li key={l.nom}>
            <span>
              <Link href={l.href}>{l.nom}</Link>
              {'detail' in l && l.detail && <small>{l.detail}</small>}
            </span>
            <strong>{nombre.format(l.n)}</strong>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Etat({ t }: { t: Tableau }) {
  const e = t.etat
  const i = e.import_
  return (
    <section className="panneau" aria-labelledby="etat">
      <h2 id="etat">État</h2>
      <ul className="lignes">
        {e.services.map((s) => (
          <li key={s.service}>
            <span>
              {SERVICES[s.service] ?? s.service}
              <small>
                {s.etat === 'muet' && s.vu_le && `Dernier signe : ${quand.format(new Date(s.vu_le))}`}
                {s.etat === 'en_marche' && s.demarre_le && `Depuis le ${quand.format(new Date(s.demarre_le))}`}
                {s.etat === 'jamais_vu' && 'Pas encore démarré avec cette version'}
                {!s.a_jour && ' · code et base de versions différentes'}
              </small>
            </span>
            <span className={s.etat === 'en_marche' && s.a_jour ? 'ok' : 'ko'}>{ETATS[s.etat]}</span>
          </li>
        ))}
        <li>
          <span>
            Base de données
            <small>
              {taille(e.taille_base)}, version {e.schema_base}
            </small>
          </span>
          <span className={e.schema_a_jour ? 'ok' : 'ko'}>{e.schema_a_jour ? 'À jour' : 'À migrer'}</span>
        </li>
        <li>
          <span>Nettoyage de la corbeille</span>
          <span>{e.purge_le ? quand.format(new Date(e.purge_le)) : 'Jamais passé'}</span>
        </li>
        <li>
          <span>
            Import du catalogue
            {i && (
              <small>
                {pluriel(i.importees, 'œuvre importée', 'œuvres importées')}, {i.a_verifier} à vérifier{i.echecs > 0 && `, ${pluriel(i.echecs, 'échec')}`}
              </small>
            )}
          </span>
          <span className={i?.statut === 'failed' ? 'ko' : undefined}>
            {i ? IMPORTS[i.statut] : 'Jamais lancé'}
            {i && <small>{quand.format(new Date(i.fin ?? i.debut))}</small>}
          </span>
        </li>
        <li>
          <span>
            Sauvegarde
            <small>Automatique à partir de l’hébergement chez OVH</small>
          </span>
          <span className="ko">Aucune</span>
        </li>
      </ul>
      <h3>Erreurs sur 7 jours</h3>
      {e.nb_erreurs === 0 ? (
        <p className="ok">Aucune erreur comptée.</p>
      ) : (
        <ul className="lignes">
          {e.erreurs.map((x) => (
            <li key={`${x.service}${x.methode}${x.route}${x.type}`}>
              <span>
                {x.type}
                <small>
                  {SERVICES[x.service] ?? x.service}, {x.methode} {x.route}
                </small>
              </span>
              <span>
                <strong>{nombre.format(x.nombre)}</strong>
                <small>{quand.format(new Date(x.derniere))}</small>
              </span>
            </li>
          ))}
        </ul>
      )}
      <p className="aide">Ne voit pas tout : les pages web elles-mêmes ne sont pas surveillées, et une erreur survenue base coupée n’est pas comptée.</p>
    </section>
  )
}

function Dernieres({ t }: { t: Tableau }) {
  return (
    <section className="panneau" aria-labelledby="dernieres">
      <h2 id="dernieres">Derniers changements</h2>
      {t.actions.length === 0 && <p className="aide">Rien pour l’instant.</p>}
      <ul className="lignes">
        {t.actions.map((a, i) => (
          <li key={i}>
            <span>
              {a.acteur} : {ACTIONS[a.action] ?? a.action} {a.cible}
              <small>{quand.format(new Date(a.moment))}</small>
            </span>
          </li>
        ))}
      </ul>
      <p>
        <Link href="/journal">Tout le journal</Link>
      </p>
    </section>
  )
}
