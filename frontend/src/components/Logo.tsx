/**
 * Identité visuelle — **point de substitution unique** (contrainte D-10).
 *
 * Depuis le 17/12/2026 : le vrai logo, l'emblème doré au masque (source
 * `logo/ChatGPT Image 22 juin 2026, 14_50_29.png`). Seul le disque intérieur
 * est repris, sans l'anneau ni le texte. Essais à 30, 40, 48 et 96 px : le
 * masque se lit à partir de 40 px, d'où cette taille. Image de 80 px pour les
 * écrans haute densité. Les icônes d'onglet et d'écran d'accueil
 * (`app/icon.png`, `app/apple-icon.png`) en dérivent.
 *
 * **Règle dure** : aucun écran ne redessine la marque ni n'importe une image de
 * logo. Tout passe par ce composant.
 */
export function LogoAvecNom() {
  return (
    <span className="flex items-center gap-3">
      {/* Image fixe servie telle quelle (l'optimiseur de Next demanderait une
       * dépendance de plus au serveur) ; décorative, le nom est écrit à côté. */}
      <img src="/logo-personae.png" width={40} height={40} alt="" className="block shrink-0" />
      <span
        className="font-display font-semibold"
        style={{ fontSize: 'var(--text-heading)', letterSpacing: '0.02em' }}
      >
        Personae
      </span>
    </span>
  )
}
