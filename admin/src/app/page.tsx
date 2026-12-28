'use client'

import Link from 'next/link'
import { useEtat } from '@/components/Garde'
import { Pages } from '@/components/Pages'
import { pluriel, type PageJournal } from '@/lib/api'
import { useListe } from '@/lib/liste'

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
  membre_desactive: 'a désactivé un compte',
  membre_reactive: 'a réactivé un compte',
  membre_formule: 'a changé la formule d’un compte',
  membre_email: 'a affiché une adresse e-mail',
  membre_cherche: 'a trouvé un compte par son adresse',
  membre_introuvable: 'a cherché une adresse sans compte',
  avis_retire: 'a retiré un avis sur',
  avis_republie: 'a republié un avis sur',
  tache_creee: 'a créé la tâche',
  tache_statut: 'a déplacé la tâche',
  tache_supprimee: 'a supprimé la tâche',
  projet_cree: 'a créé le projet',
  projet_archive: 'a archivé le projet',
  projet_rouvert: 'a rouvert le projet',
  projet_supprime: 'a supprimé le projet',
  lot_cree: 'a créé le lot',
  lot_etat: 'a changé l’état du lot',
  lot_supprime: 'a supprimé le lot',
  note_creee: 'a écrit la note',
  note_supprimee: 'a supprimé la note',
}
const CATEGORIES = [
  ['', 'Toutes'],
  ['securite', 'Connexions et comptes admin'],
  ['communaute', 'Communauté'],
  ['catalogue', 'Catalogue'],
  ['equipe', 'Équipe'],
]
// Seules les fiches qui existent encore ont une page ; un avis n'en a pas.
const FICHES: Record<string, string> = { app_user: '/comptes/', work: '/oeuvres/', person: '/personnes/', equipe_tache: '/taches?tache=', equipe_projet: '/projets/' }
const EFFACES = ['oeuvre_effacee', 'personne_supprimee', 'tache_supprimee', 'projet_supprime']

const quand = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })

export default function Journal() {
  const etat = useEtat()
  const { params, filtrer, page, erreur, pagination } = useListe<PageJournal>('/journal')
  const restants = etat?.codes_secours_restants ?? 0

  return (
    <>
      <h1>Journal</h1>
      <p className="sous-titre">Qui a fait quoi, du plus récent au plus ancien. Une ligne écrite ne se modifie pas.</p>
      {restants <= 2 && (
        <p className="alerte">
          {restants === 0
            ? 'Vous n’avez plus de code de secours.'
            : `Il vous reste ${restants} code${restants > 1 ? 's' : ''} de secours.`}{' '}
          Faites réinitialiser votre compte en ligne de commande pour en obtenir huit nouveaux.
        </p>
      )}
      <div className="filtres">
        <label className="champ">
          <span>Qui</span>
          <select
            value={params.get('automatique') ? 'auto' : (params.get('acteur') ?? '')}
            onChange={(e) => filtrer(e.target.value === 'auto' ? { automatique: 'true', acteur: '' } : { automatique: '', acteur: e.target.value })}
          >
            <option value="">Tout le monde</option>
            {page?.admins.map((a) => (
              <option key={a.id} value={a.id}>
                {a.nom}
              </option>
            ))}
            <option value="auto">Automatique</option>
          </select>
        </label>
        <label className="champ">
          <span>Quoi</span>
          <select value={params.get('categorie') ?? ''} onChange={(e) => filtrer('categorie', e.target.value)}>
            {CATEGORIES.map(([c, l]) => (
              <option key={c} value={c}>
                {l}
              </option>
            ))}
          </select>
        </label>
        <label className="champ">
          <span>Du</span>
          <input type="date" value={params.get('du') ?? ''} onChange={(e) => filtrer('du', e.target.value)} />
        </label>
        <label className="champ">
          <span>Au</span>
          <input type="date" value={params.get('au') ?? ''} onChange={(e) => filtrer('au', e.target.value)} />
        </label>
      </div>
      <p role="status" className="compte">
        {page ? pluriel(page.total, 'action') : 'Chargement…'}
      </p>
      {erreur && <p role="alert" className="erreur">{erreur}</p>}
      {page?.items.length === 0 && <p className="vide">Rien dans le journal avec ces filtres.</p>}
      {page && page.items.length > 0 && (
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
              {page.items.map((a) => (
                <tr key={a.id} data-echec={a.action === 'connexion_echec' || undefined}>
                  <td>
                    <time dateTime={a.moment}>{quand.format(new Date(a.moment))}</time>
                  </td>
                  <td>{a.acteur}</td>
                  <td>
                    {LIBELLES[a.action] ?? a.action}
                    {a.cible && <em> {a.cible}</em>}{' '}
                    {a.cible_compte && <Link href={`/comptes/${a.cible_compte}`}>Ouvrir le compte de l’auteur</Link>}
                    {FICHES[a.cible_type] && !EFFACES.includes(a.action) && (
                      <Link href={FICHES[a.cible_type] + a.cible_id} aria-label={`Ouvrir la fiche${a.cible ? ` de ${a.cible}` : ' du compte'}`}>
                        Ouvrir
                      </Link>
                    )}
                  </td>
                  <td>{a.motif}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Pages {...pagination} />
    </>
  )
}
