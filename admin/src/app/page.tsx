'use client'

import { useEffect, useState } from 'react'
import { useEtat } from '@/components/Garde'
import { api, ErreurApi, type Action } from '@/lib/api'

const LIBELLES: Record<string, string> = {
  connexion: 's’est connecté',
  connexion_secours: 's’est connecté avec un code de secours',
  connexion_echec: 'Échec de connexion sur ce compte',
  deconnexion: 's’est déconnecté',
  compte_cree: 'Compte créé en ligne de commande',
  compte_active: 'a activé son compte',
  compte_reinitialise: 'Compte réinitialisé en ligne de commande',
  compte_desactive: 'Compte désactivé en ligne de commande',
  avatar_retire: 'a retiré une photo de profil',
  banniere_retiree: 'a retiré une bannière',
  oeuvre_ajoutee: 'a ajouté',
  oeuvre_modifiee: 'a modifié',
  oeuvre_corbeille: 'a mis à la corbeille',
  oeuvre_restauree: 'a restauré',
  oeuvre_effacee: 'Effacement définitif de',
  personne_modifiee: 'a modifié la fiche de',
  personne_fusionnee: 'a réuni un double dans la fiche de',
  personne_supprimee: 'a supprimé la fiche de',
  genre_renomme: 'a renommé le genre',
  genres_ordre: 'a changé l’ordre des genres',
  selection_creee: 'a créé la sélection',
  selection_modifiee: 'a modifié la sélection',
  selection_supprimee: 'a supprimé la sélection',
  selections_ordre: 'a changé l’ordre des sélections',
}

const quand = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })

export default function Journal() {
  const etat = useEtat()
  const [actions, setActions] = useState<Action[] | null>(null)
  const [erreur, setErreur] = useState<string | null>(null)
  const restants = etat?.codes_secours_restants ?? 0

  useEffect(() => {
    api<Action[]>('GET', '/journal')
      .then(setActions)
      .catch((e: ErreurApi) => setErreur(e.message))
  }, [])

  return (
    <>
      <h1>Journal</h1>
      <p className="sous-titre">Les 20 dernières actions. Une ligne écrite ne se modifie pas.</p>
      {restants <= 2 && (
        <p className="alerte">
          {restants === 0
            ? 'Vous n’avez plus de code de secours.'
            : `Il vous reste ${restants} code${restants > 1 ? 's' : ''} de secours.`}{' '}
          Faites réinitialiser votre compte en ligne de commande pour en obtenir huit nouveaux.
        </p>
      )}
      {erreur && <p role="alert" className="erreur">{erreur}</p>}
      {!actions && !erreur && <p role="status">Chargement…</p>}
      {actions && (
        <div className="tableau" role="region" aria-label="Dernières actions" tabIndex={0}>
          <table>
            <thead>
              <tr>
                <th scope="col">Quand</th>
                <th scope="col">Qui</th>
                <th scope="col">Action</th>
                <th scope="col">Détail</th>
              </tr>
            </thead>
            <tbody>
              {actions.map((a) => (
                <tr key={a.id} data-echec={a.action === 'connexion_echec' || undefined}>
                  <td>
                    <time dateTime={a.moment}>{quand.format(new Date(a.moment))}</time>
                  </td>
                  <td>{a.acteur}</td>
                  <td>
                    {LIBELLES[a.action] ?? a.action}
                    {a.cible && <em> {a.cible}</em>}
                  </td>
                  <td>{a.motif}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
