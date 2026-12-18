/**
 * Réglages du compte (lot P) : profil, visibilité, goûts, affichage.
 *
 * Tout est enregistré côté serveur et suit le compte. Chaque section a son
 * propre bouton : modifier son affichage ne renvoie pas son profil, et une
 * erreur dans une section ne fait pas perdre la saisie des autres.
 */

'use client'

import { useEffect, useState } from 'react'
import { EtatChargement, EtatErreur, EtatVide } from '@/components/Etats'
import { couleursGenre } from '@/components/Jaquette'
import { useTitrePage } from '@/components/Navigation'
import { useAnnonce } from '@/components/Toast'
import { api, ErreurApi } from '@/lib/api'
import { EVENEMENT_COMPTE } from '@/lib/reglages'
import type { Genre, Gouts, Reglages, Utilisateur, Visibilite } from '@/lib/types'

type TypeOeuvre = { code: string; label: string }

const BIO_MAX = 280
const GENRES_MAX = 10

export default function PageReglages() {
  useTitrePage('Réglages')
  const annoncer = useAnnonce()
  const [moi, setMoi] = useState<Utilisateur | null>(null)
  const [nonConnecte, setNonConnecte] = useState(false)
  const [erreur, setErreur] = useState<string | null>(null)
  const [genres, setGenres] = useState<Genre[]>([])
  const [types, setTypes] = useState<TypeOeuvre[]>([])

  // Brouillons de chaque section.
  const [nom, setNom] = useState('')
  const [bio, setBio] = useState('')
  const [banniere, setBanniere] = useState<string | null>(null)
  const [themeProfil, setThemeProfil] = useState<'personae' | 'banniere'>('personae')
  const [visibilite, setVisibilite] = useState<Visibilite>('prive')
  const [gouts, setGouts] = useState<Gouts>({ types: [], genres: [] })
  const [reglages, setReglages] = useState<Reglages | null>(null)
  const [enCours, setEnCours] = useState<string | null>(null)

  useEffect(() => {
    api
      .get<Utilisateur | null>('/auth/session')
      .then((u) => {
        if (!u) return setNonConnecte(true)
        setMoi(u)
        setNom(u.display_name ?? '')
        setBio(u.bio ?? '')
        setBanniere(u.banniere_genre)
        setThemeProfil(u.reglages.theme_profil)
        setVisibilite(u.visibilite)
        setGouts(u.gouts)
        setReglages(u.reglages)
      })
      .catch((e: ErreurApi) => setErreur(e.message))
    api.get<Genre[]>('/genres').then(setGenres).catch(() => setGenres([]))
    api.get<TypeOeuvre[]>('/types').then(setTypes).catch(() => setTypes([]))
  }, [])

  async function enregistrer(section: string, chemin: string, corps: unknown, message: string) {
    setEnCours(section)
    try {
      const u = await api.put<Utilisateur>(chemin, corps)
      setMoi(u)
      window.dispatchEvent(new Event(EVENEMENT_COMPTE))
      annoncer(message)
    } catch (e) {
      annoncer((e as ErreurApi).message)
    } finally {
      setEnCours(null)
    }
  }

  if (nonConnecte) {
    return (
      <EtatVide
        titre="Vos réglages vous attendent"
        message="Connectez-vous pour régler votre profil, vos goûts et l'affichage."
        action={{ libelle: 'Se connecter', href: '/connexion' }}
      />
    )
  }
  if (erreur) return <EtatErreur message={erreur} />
  if (!moi || !reglages) return <EtatChargement lignes={4} />

  const basculer = (liste: string[], valeur: string, max: number) =>
    liste.includes(valeur)
      ? liste.filter((v) => v !== valeur)
      : liste.length >= max
        ? liste
        : [...liste, valeur]

  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-12)', maxWidth: 720 }}>
      <header>
        <h1 className="titre-page">Réglages</h1>
        <p style={{ color: 'var(--color-text-secondary)', marginTop: 'var(--space-2)' }}>
          Enregistrés sur votre compte : ils vous suivent sur tous vos appareils.
        </p>
      </header>

      {/* --- Profil et visibilité ------------------------------------------ */}
      <Section titre="Profil" id="profil">
        <Champ id="nom" libelle="Nom affiché" aide="Laissez vide pour afficher votre pseudo.">
          <input
            id="nom"
            aria-describedby="nom-aide"
            value={nom}
            onChange={(e) => setNom(e.target.value)}
            maxLength={60}
            placeholder={moi.pseudo}
            className="champ"
          />
        </Champ>
        <Champ id="bio" libelle="Présentation" aide={`${bio.length} / ${BIO_MAX} caractères`}>
          <textarea
            id="bio"
            aria-describedby="bio-aide"
            value={bio}
            onChange={(e) => setBio(e.target.value)}
            maxLength={BIO_MAX}
            rows={3}
            className="champ"
          />
        </Champ>
        <fieldset>
          <legend className="reglage-legende">Couleur de la bannière</legend>
          <div className="flex flex-wrap" style={{ gap: 'var(--space-2)' }}>
            {[{ slug: '', label: 'Par défaut' }, ...genres].map((g) => {
              const choisi = (banniere ?? '') === g.slug
              return (
                <label key={g.slug || 'defaut'} className="pastille" data-choisi={choisi}>
                  <input
                    type="radio"
                    name="banniere"
                    className="sr-only"
                    checked={choisi}
                    onChange={() => setBanniere(g.slug || null)}
                  />
                  <span
                    className="pastille-couleur"
                    style={{ background: couleursGenre(g.slug || null).fond, borderColor: couleursGenre(g.slug || null).encre }}
                    aria-hidden="true"
                  />
                  {g.label}
                </label>
              )
            })}
          </div>
        </fieldset>

        <fieldset>
          <legend className="reglage-legende">Thème du profil</legend>
          <div className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            <Choix
              nom="theme_profil"
              choisi={themeProfil === 'personae'}
              onChoisir={() => setThemeProfil('personae')}
              titre="Personae (par défaut)"
              texte="Accents cuivre, comme le reste de l’application."
            />
            <Choix
              nom="theme_profil"
              choisi={themeProfil === 'banniere'}
              onChoisir={() => setThemeProfil('banniere')}
              titre="Assorti à ma bannière"
              texte="Les chiffres, titres, liens et filets de votre profil prennent la couleur du genre de la bannière. Les visiteurs voient le thème que vous choisissez. Sans couleur de bannière, le profil reste cuivre."
            />
          </div>
        </fieldset>

        <fieldset>
          <legend className="reglage-legende">Visibilité du profil</legend>
          <div className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            <Choix
              nom="visibilite"
              choisi={visibilite === 'prive'}
              onChoisir={() => setVisibilite('prive')}
              titre="Privé (par défaut)"
              texte="Vous seul voyez votre profil : présentation, statistiques, vitrine, collection, liste de vos avis et abonnés. Les autres ne voient que votre nom affiché et votre pseudo, et ne peuvent pas s'abonner à vous."
            />
            <Choix
              nom="visibilite"
              choisi={visibilite === 'public'}
              onChoisir={() => setVisibilite('public')}
              titre="Public"
              texte="Tout le monde peut voir votre profil : présentation, statistiques (avis, collection, répartition, goûts), badges, vitrine, coups de cœur, liste de vos avis et nombre d'abonnés. On peut s'abonner à vous et voir vos avis dans son fil. Sauf choix contraire plus bas, vous apparaissez aussi dans le classement de vos amis mutuels."
            />
          </div>
          {/* Écrit noir sur blanc, au moment du choix (demande de Kévin). */}
          <p className="reglage-note">
            Dans les deux cas, chacun de vos avis reste visible sur la fiche de l'œuvre, sous
            votre pseudo : un avis est une contribution publique au catalogue.
          </p>
        </fieldset>

        <Enregistrer
          enCours={enCours === 'profil'}
          onClick={() =>
            enregistrer(
              'profil',
              '/moi/profil',
              { display_name: nom, bio, banniere_genre: banniere, visibilite, theme_profil: themeProfil },
              visibilite === 'public' ? 'Profil enregistré — il est public.' : 'Profil enregistré — il est privé.',
            )
          }
        />
      </Section>

      {/* --- Goûts ------------------------------------------------------------ */}
      <Section
        titre="Vos goûts"
        id="gouts"
        description="Ils servent aux suggestions tant que vous avez peu noté. Rien d'autre : ils ne sont montrés à personne."
      >
        <fieldset>
          <legend className="reglage-legende">Domaines</legend>
          <div className="flex flex-wrap" style={{ gap: 'var(--space-2)' }}>
            {types.map((t) => (
              <Case
                key={t.code}
                libelle={t.label}
                coche={gouts.types.includes(t.code)}
                onBasculer={() => setGouts({ ...gouts, types: basculer(gouts.types, t.code, 4) })}
              />
            ))}
          </div>
        </fieldset>
        <fieldset>
          <legend className="reglage-legende">
            Genres <span className="reglage-compte">({gouts.genres.length} / {GENRES_MAX})</span>
          </legend>
          <div className="flex flex-wrap" style={{ gap: 'var(--space-2)' }}>
            {genres.map((g) => (
              <Case
                key={g.slug}
                libelle={g.label}
                coche={gouts.genres.includes(g.slug)}
                desactive={!gouts.genres.includes(g.slug) && gouts.genres.length >= GENRES_MAX}
                onBasculer={() =>
                  setGouts({ ...gouts, genres: basculer(gouts.genres, g.slug, GENRES_MAX) })
                }
              />
            ))}
          </div>
        </fieldset>
        <Enregistrer
          enCours={enCours === 'gouts'}
          onClick={() => enregistrer('gouts', '/moi/gouts', gouts, 'Goûts enregistrés.')}
        />
      </Section>

      {/* --- Affichage ------------------------------------------------------- */}
      <Section titre="Affichage" id="affichage">
        <fieldset>
          <legend className="reglage-legende">Échelle des notes</legend>
          <div className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            <Choix
              nom="echelle"
              choisi={reglages.echelle === 'dix'}
              onChoisir={() => setReglages({ ...reglages, echelle: 'dix' })}
              titre="Sur 10 (par défaut)"
              texte="8,4 — au dixième près, comme vous notez."
            />
            <Choix
              nom="echelle"
              choisi={reglages.echelle === 'cinq'}
              onChoisir={() => setReglages({ ...reglages, echelle: 'cinq' })}
              titre="Sur 5"
              texte="4,2/5 — l'affichage seulement : vous continuez à noter sur 10."
            />
          </div>
        </fieldset>
        <fieldset>
          <legend className="reglage-legende">Animations</legend>
          <div className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            <Choix
              nom="mouvement"
              choisi={reglages.mouvement === 'systeme'}
              onChoisir={() => setReglages({ ...reglages, mouvement: 'systeme' })}
              titre="Suivre mon appareil (par défaut)"
              texte="Les animations s'arrêtent si votre système demande moins de mouvement."
            />
            <Choix
              nom="mouvement"
              choisi={reglages.mouvement === 'reduit'}
              onChoisir={() => setReglages({ ...reglages, mouvement: 'reduit' })}
              titre="Réduites"
              texte="Aucune animation ni pellicule qui défile, sur tous vos appareils."
            />
          </div>
        </fieldset>
        <fieldset>
          <legend className="reglage-legende">Taille des cartes</legend>
          <div className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            <Choix
              nom="densite"
              choisi={reglages.densite === 'confortable'}
              onChoisir={() => setReglages({ ...reglages, densite: 'confortable' })}
              titre="Confortables (par défaut)"
              texte="Grandes couvertures, titres lisibles de loin."
            />
            <Choix
              nom="densite"
              choisi={reglages.densite === 'compacte'}
              onChoisir={() => setReglages({ ...reglages, densite: 'compacte' })}
              titre="Compactes"
              texte="Plus d'œuvres à l'écran d'un coup d'œil."
            />
          </div>
        </fieldset>
        <Enregistrer
          enCours={enCours === 'affichage'}
          onClick={() =>
            enregistrer(
              'affichage',
              '/moi/reglages',
              // Seulement les réglages de cette section : un choix de classement
              // modifié mais non enregistré ne part pas avec (audit du lot K).
              {
                ...(moi?.reglages ?? reglages),
                echelle: reglages.echelle,
                mouvement: reglages.mouvement,
                densite: reglages.densite,
              },
              'Affichage enregistré.',
            )
          }
        />
      </Section>

      {/* --- Classement entre amis (lot K) ---------------------------------- */}
      <Section
        titre="Classement entre amis"
        id="classement"
        description="Le classement compare les œuvres terminées et notées entre amis mutuels (vous vous suivez des deux côtés). Vous y voyez toujours votre propre ligne."
      >
        <fieldset>
          <legend className="reglage-legende">Apparaître dans le classement de mes amis</legend>
          <div className="flex flex-col" style={{ gap: 'var(--space-3)' }}>
            <Choix
              nom="classement_amis"
              choisi={reglages.classement_amis === 'auto'}
              onChoisir={() => setReglages({ ...reglages, classement_amis: 'auto' })}
              titre="Selon la visibilité de mon profil (par défaut)"
              texte={
                moi?.visibilite === 'public'
                  ? 'Votre profil est public : vous apparaissez.'
                  : 'Votre profil est privé : vous n’apparaissez pas. Si vous le rendez public, vous apparaîtrez.'
              }
            />
            <Choix
              nom="classement_amis"
              choisi={reglages.classement_amis === 'oui'}
              onChoisir={() => setReglages({ ...reglages, classement_amis: 'oui' })}
              titre="Oui"
              texte="Vos amis mutuels voient votre nom, votre nombre d’œuvres terminées et notées par domaine, ce mois-ci et depuis le début, et un lien vers votre profil, même si votre profil est privé (il reste fermé)."
            />
            <Choix
              nom="classement_amis"
              choisi={reglages.classement_amis === 'non'}
              onChoisir={() => setReglages({ ...reglages, classement_amis: 'non' })}
              titre="Non"
              texte="Vous n’apparaissez chez personne. Vous voyez toujours le classement de vos amis qui l’acceptent, et vos badges restent sur votre profil."
            />
          </div>
        </fieldset>
        <Enregistrer
          enCours={enCours === 'classement'}
          onClick={() =>
            enregistrer(
              'classement',
              '/moi/reglages',
              { ...(moi?.reglages ?? reglages), classement_amis: reglages.classement_amis },
              'Choix du classement enregistré.',
            )
          }
        />
      </Section>
    </div>
  )
}

function Section({
  titre,
  id,
  description,
  children,
}: {
  titre: string
  id: string
  description?: string
  children: React.ReactNode
}) {
  return (
    <section aria-labelledby={`titre-${id}`} className="flex flex-col" style={{ gap: 'var(--space-5)' }}>
      <div>
        <h2 id={`titre-${id}`} style={{ fontSize: 'var(--text-title)', fontWeight: 700 }}>
          {titre}
        </h2>
        {description && <p className="reglage-note">{description}</p>}
      </div>
      {children}
    </section>
  )
}

/** Libellé relié au champ, aide reliée par aria-describedby : le compteur de
 *  caractères n'entre pas dans le NOM du champ annoncé au lecteur d'écran. */
function Champ({
  id,
  libelle,
  aide,
  children,
}: {
  id: string
  libelle: string
  aide?: string
  children: React.ReactNode
}) {
  return (
    <div className="flex flex-col" style={{ gap: 'var(--space-2)' }}>
      <label htmlFor={id} className="reglage-legende">
        {libelle}
      </label>
      {children}
      {aide && (
        <span id={`${id}-aide`} className="reglage-note">
          {aide}
        </span>
      )}
    </div>
  )
}

function Choix({
  nom,
  choisi,
  onChoisir,
  titre,
  texte,
}: {
  nom: string
  choisi: boolean
  onChoisir: () => void
  titre: string
  texte: string
}) {
  return (
    <label className="choix" data-choisi={choisi}>
      <input type="radio" name={nom} checked={choisi} onChange={onChoisir} />
      <span className="flex flex-col" style={{ gap: 2 }}>
        <span style={{ fontWeight: 600 }}>{titre}</span>
        <span className="reglage-note" style={{ marginTop: 0 }}>
          {texte}
        </span>
      </span>
    </label>
  )
}

function Case({
  libelle,
  coche,
  desactive,
  onBasculer,
}: {
  libelle: string
  coche: boolean
  desactive?: boolean
  onBasculer: () => void
}) {
  return (
    <label className="pastille" data-choisi={coche} data-desactive={desactive}>
      <input type="checkbox" className="sr-only" checked={coche} disabled={desactive} onChange={onBasculer} />
      {libelle}
    </label>
  )
}

function Enregistrer({ enCours, onClick }: { enCours: boolean; onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={enCours}
      className="bouton-presse self-start rounded-md font-semibold"
      style={{
        padding: 'var(--btn-padding)',
        fontSize: 'var(--text-ui)',
        background: 'var(--btn-bg-primary)',
        color: 'var(--btn-fg-primary)',
        opacity: enCours ? 0.5 : 1,
      }}
    >
      {enCours ? 'Enregistrement…' : 'Enregistrer'}
    </button>
  )
}
