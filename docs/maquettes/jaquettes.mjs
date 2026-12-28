// Couvertures de collection : même œuvre, même dessin. Aucune image tierce.
import { S, scene, palette } from './scenes.mjs'
const hach = (s) => { let h = 2166136261; for (const c of s) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619) } return h >>> 0 }
const alea = (g) => () => { g = (g + 0x6d2b79f5) | 0; let t = Math.imul(g ^ (g >>> 15), 1 | g); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
const n = (x) => +x.toFixed(1)
export const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;')

// [fond, forme A, forme B, accent, encre]. Des papiers clairs, des tons pleins, des nuits.
const P = {
  petrole: ['#0f3d44', '#1c6a6b', '#e9dcc0', '#e2703a', '#f4ead6'],
  sable: ['#e8d9b9', '#c96f3b', '#7c2f2a', '#1e3a40', '#1d2a2e'],
  brique: ['#a63d2a', '#d9643a', '#f0c9a0', '#2a1413', '#fff1df'],
  sapin: ['#1f3b2c', '#3f6b46', '#d8c98a', '#e0a13c', '#f3edd2'],
  papier: ['#efe6d6', '#b8412f', '#22313f', '#d9a441', '#1c2430'],
  ocre: ['#d79b32', '#8a3b1e', '#f3dfb0', '#23303a', '#1c1a17'],
  ardoise: ['#26333d', '#4d6575', '#d5dde0', '#dd5b43', '#eef2f2'],
  encre: ['#14161c', '#3a3f4a', '#d8d3c8', '#c8372d', '#f3efe6'],
  rose: ['#e7b7a8', '#b13e4b', '#f6e4d8', '#3b1f2b', '#2c1620'],
  bordeaux: ['#4f1722', '#8f2c38', '#e8b9a4', '#e39a3b', '#fbe9dd'],
  ciel: ['#b9d0d3', '#2f6373', '#f2ead8', '#d4582f', '#142b33'],
  vert: ['#c9d2ac', '#4f6f3f', '#f3efd9', '#b5482a', '#1e2b1c'],
  gris: ['#cfcabf', '#6d6a63', '#23262a', '#c8462f', '#1b1c1e'],
  moutarde: ['#33301f', '#7b6a2c', '#d9c46a', '#d8663a', '#f5efcf'],
  corail: ['#d9583f', '#f2a07b', '#fbe3c8', '#1f3a44', '#1d1210'],
  marine: ['#16304a', '#2f5f86', '#dfe4d8', '#e6a93e', '#f1f0e4'],
}
const DECOR = {
  'science-fiction': ['orbite', 'petrole ardoise corail sable marine'],
  fantasy: ['arches', 'sapin ocre bordeaux vert'],
  drame: ['rideau', 'bordeaux rose papier ardoise ocre brique'],
  thriller: ['store', 'encre moutarde ardoise brique gris'],
  policier: ['fenetres', 'ardoise encre papier marine gris'],
  horreur: ['pointes', 'encre bordeaux gris brique'],
  romance: ['disques', 'rose bordeaux corail papier ciel'],
  documentaire: ['trame lignes releve colonnes horizon', 'gris papier ciel moutarde vert ardoise sable corail'],
  'bande-originale': ['egaliseur', 'marine petrole sable'],
  jazz: ['vagues', 'ocre marine brique papier'],
  aventure: ['dunes', 'sable corail petrole ciel ocre'],
  western: ['dunes', 'brique sable ocre'],
  comedie: ['pieces', 'corail ciel ocre papier rose vert'],
  historique: ['colonnade arches horizon rideau', 'sable brique marine papier vert'],
  theatre: ['colonnade rideau', 'bordeaux papier ocre'],
  action: ['eclats', 'brique encre ocre corail'],
  animation: ['pieces', 'ciel corail vert ocre petrole'],
  guerre: ['barres', 'moutarde gris sapin encre'],
  espionnage: ['oeil', 'encre gris petrole'],
  'comedie-musicale': ['arcs', 'corail rose marine'],
  rock: ['eclats barres', 'encre brique papier corail ardoise ocre'],
  pop: ['arcs pieces', 'corail rose ciel ocre petrole papier'],
  soul: ['vagues disques', 'brique ocre bordeaux sable sapin'],
  'hip-hop': ['blocs egaliseur', 'encre ocre papier gris brique marine'],
  electronique: ['egaliseur orbite', 'petrole encre corail ciel'],
  folk: ['dunes', 'vert sable sapin ciel'],
  reggae: ['arcs', 'sapin ocre brique'],
  roman: ['pages feuille disques', 'papier sable vert ciel bordeaux petrole ocre'],
  nouvelles: ['pages', 'papier vert rose'],
  essai: ['releve pages', 'papier gris ciel'],
  poesie: ['feuille vagues', 'vert papier marine rose'],
}
const DEFAUT = { film: ['disques', 'ardoise papier sable'], serie: ['pieces', 'ciel papier marine'], book: ['pages feuille', 'papier sable vert ciel'], album: ['vagues arcs', 'petrole papier ocre'] }

// Chaque décor remplit une boîte w × h, recadré : c'est une composition, pas une icône.
const D = {
  orbite(w, h, c, r) {
    const R = w * (0.3 + r() * 0.28), x = w * (0.25 + r() * 0.55), y = h * (0.42 + r() * 0.3), a = -35 + r() * 70
    let s = `<circle cx="${n(x)}" cy="${n(y)}" r="${n(R)}" fill="${c[1]}"/><path d="M${n(x - R)} ${n(y)}a${n(R)} ${n(R)} 0 0 0 ${n(2 * R)} 0z" fill="${c[2]}" transform="rotate(${n(a)} ${n(x)} ${n(y)})"/>`
    for (let i = 0; i < 2 + r() * 2; i++) s += `<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(R * (1.35 + i * 0.28))}" ry="${n(R * (0.3 + i * 0.09))}" fill="none" stroke="${c[4]}" stroke-width="1.4" transform="rotate(${n(a)} ${n(x)} ${n(y)})"/>`
    return s + `<circle cx="${n(w * r())}" cy="${n(h * r() * 0.3)}" r="${n(4 + r() * 7)}" fill="${c[3]}"/>`
  },
  arches(w, h, c, r) {
    const k = 3 + Math.floor(r() * 3), x = w * (0.35 + r() * 0.3), W = w * (0.75 + r() * 0.3); let s = ''
    for (let i = 0; i < k; i++) { const l = W * (1 - i / k), t = h * 0.06 + (h * 0.72 * i) / k; s += `<path d="M${n(x - l / 2)} ${h}V${n(t + l / 2)}A${n(l / 2)} ${n(l / 2)} 0 0 1 ${n(x + l / 2)} ${n(t + l / 2)}V${h}z" fill="${[c[1], c[2], c[0], c[3]][i % 4]}"/>` }
    return s
  },
  rideau(w, h, c, r) {
    const k = 5 + Math.floor(r() * 4), g = r() < 0.5, o = 0.3 + r() * 0.4; let s = `<circle cx="${n(w * (g ? 0.72 : 0.28))}" cy="${n(h * (0.35 + r() * 0.4))}" r="${n(w * (0.12 + r() * 0.12))}" fill="${c[3]}"/>`
    for (let i = 0; i < k; i++) { const a = (w / k) * i * 0.95, b = a + (w / k) * 0.62, X = (v, t) => n(g ? v * t : w - v * t); s += `<path d="M${X(a, 1)} 0C${X(a, 1)} ${n(h * 0.5)} ${X(a, o)} ${n(h * 0.6)} ${X(a, o * 0.8)} ${h}H${X(b, o * 0.8)}C${X(b, o)} ${n(h * 0.6)} ${X(b, 1)} ${n(h * 0.5)} ${X(b, 1)} 0z" fill="${i % 3 === 2 ? c[2] : c[1]}"/>` }
    return s
  },
  store(w, h, c, r) {
    const k = 7 + Math.floor(r() * 5), p = h / k, i0 = Math.floor(r() * k), a = (r() - 0.5) * w * 0.9; let s = ''
    for (let i = 0; i < k; i++) s += `<path d="M0 ${n(p * i + a * 0.12)}L${w} ${n(p * i - a * 0.12)}v${n(p * (0.3 + 0.45 * (i / k)))}L0 ${n(p * i + a * 0.12 + p * (0.3 + 0.45 * (i / k)))}z" fill="${i === i0 ? c[3] : c[1]}"/>`
    const x = w * (0.2 + r() * 0.5); return s + `<path d="M${n(x)} 0h${n(w * 0.2)}L${n(x + a * 0.5 + w * 0.36)} ${h}H${n(x + a * 0.5)}z" fill="${c[2]}" opacity=".88"/>`
  },
  fenetres(w, h, c, r) {
    const q = 4 + Math.floor(r() * 3), p = w / q, k = Math.ceil(h / (p * 1.3)), lit = Math.floor(r() * q * k); let s = ''
    for (let i = 0; i < q * k; i++) { const x = (i % q) * p, y = Math.floor(i / q) * p * 1.3; s += `<rect x="${n(x + p * 0.16)}" y="${n(y + p * 0.16)}" width="${n(p * 0.68)}" height="${n(p * 0.98)}" fill="${i === lit ? c[3] : r() < 0.18 ? c[2] : c[1]}"/>` }
    return s
  },
  pointes(w, h, c, r) {
    const k = 5 + Math.floor(r() * 4), p = w / k; let s = `<circle cx="${n(w * (0.25 + r() * 0.5))}" cy="${n(h * 0.68)}" r="${n(w * (0.16 + r() * 0.12))}" fill="${c[3]}"/>`
    for (let i = 0; i < k; i++) s += `<path d="M${n(i * p)} 0h${n(p)}L${n(i * p + p * r())} ${n(h * (0.35 + r() * 0.6))}z" fill="${r() < 0.25 ? c[2] : c[1]}"/>`
    return s
  },
  disques(w, h, c, r) {
    const R = Math.min(w, h * 0.95) * (0.26 + r() * 0.1), x = w / 2, y = h * (0.4 + r() * 0.2), d = R * (0.45 + r() * 0.35), a = r() * 180, i = Math.sqrt(R * R - d * d)
    return `<g transform="rotate(${n(a)} ${n(x)} ${n(y)})"><circle cx="${n(x - d)}" cy="${n(y)}" r="${n(R)}" fill="${c[1]}"/><circle cx="${n(x + d)}" cy="${n(y)}" r="${n(R)}" fill="${c[2]}"/><path d="M${n(x)} ${n(y - i)}A${n(R)} ${n(R)} 0 0 1 ${n(x)} ${n(y + i)}A${n(R)} ${n(R)} 0 0 1 ${n(x)} ${n(y - i)}z" fill="${c[3]}"/></g>`
  },
  trame(w, h, c, r) {
    const p = w / (9 + Math.floor(r() * 5)), fx = w * r(), fy = h * r(), m = Math.hypot(w, h) * 0.8; let s = ''
    for (let y = p / 2; y < h; y += p) for (let x = p / 2; x < w; x += p) { const t = 1 - Math.hypot(x - fx, y - fy) / m; if (t > 0.12) s += `<circle cx="${n(x)}" cy="${n(y)}" r="${n(p * 0.56 * t)}"/>` }
    return `<g fill="${c[r() < 0.5 ? 1 : 3]}">${s}</g>`
  },
  lignes(w, h, c, r) {
    const k = 14 + Math.floor(r() * 8), p = h / k, x = w * (0.3 + r() * 0.4), y = h * (0.35 + r() * 0.3), R = w * (0.28 + r() * 0.12); let s = ''
    for (let i = 0; i < k; i++) { const Y = p * (i + 0.5), d = Math.abs(Y - y), q = d < R ? Math.sqrt(R * R - d * d) : 0; s += `<path d="M0 ${n(Y)}H${w}" stroke="${c[1]}" stroke-width="${n(p * 0.16)}"/>`; if (q) s += `<path d="M${n(x - q)} ${n(Y)}H${n(x + q)}" stroke="${c[3]}" stroke-width="${n(p * 0.72)}"/>` }
    return s
  },
  releve(w, h, c, r) {
    const x = w * (0.25 + r() * 0.5), y = h * (0.3 + r() * 0.4), f = [r() * 6, r() * 6]; let s = ''
    for (let i = 8; i > 0; i--) { let d = ''; for (let a = 0; a < 24; a++) { const t = (a / 24) * Math.PI * 2, R = i * w * 0.105 * (1 + 0.2 * Math.sin(2 * t + f[0]) + 0.11 * Math.sin(3 * t + f[1])); d += `${a ? 'L' : 'M'}${n(x + R * Math.cos(t))} ${n(y + R * Math.sin(t))}` } s += `<path d="${d}z" fill="${i === 1 ? c[3] : i % 2 ? c[1] : c[0]}" stroke-linejoin="round"/>` }
    return s
  },
  colonnes(w, h, c, r) {
    const k = 6 + Math.floor(r() * 6), p = w / k, j = Math.floor(r() * k); let s = ''
    for (let i = 0; i < k; i++) { const H = h * (0.15 + r() * 0.8); s += `<rect x="${n(i * p + p * 0.12)}" y="${n(h - H)}" width="${n(p * 0.76)}" height="${n(H)}" fill="${i === j ? c[3] : c[1]}"/>` }
    return s
  },
  horizon(w, h, c, r) {
    const y = h * (0.45 + r() * 0.2), x = w * (0.25 + r() * 0.5), R = w * (0.2 + r() * 0.14), k = 4 + Math.floor(r() * 3); let s = `<path d="M${n(x - R)} ${n(y)}a${n(R)} ${n(R)} 0 0 1 ${n(2 * R)} 0z" fill="${c[3]}"/>`
    for (let i = 0; i < k; i++) { const t = (h - y) / k; s += `<rect x="${n(w * r() * 0.3 * (i ? 1 : 0))}" y="${n(y + t * i)}" width="${n(i ? w * (0.4 + r() * 0.5) : w)}" height="${n(t * 0.62)}" fill="${c[i % 3 === 1 ? 2 : 1]}"/>` }
    return s
  },
  vagues(w, h, c, r) {
    const k = 5 + Math.floor(r() * 3), A = h * (0.05 + r() * 0.1), ph = r() * 6, f = 0.8 + r() * 0.9; let s = ''
    for (let i = 0; i < k; i++) { let d = `M0 ${h}`; for (let j = 0; j <= 16; j++) { const X = (w * j) / 16; d += `L${n(X)} ${n(h * (0.1 + (0.85 * i) / k) + A * Math.sin((X / w) * Math.PI * 2 * f + ph + i * 0.55))}` } s += `<path d="${d}V${h}z" fill="${[c[1], c[2], c[3], c[0]][i % 4]}"/>` }
    return s
  },
  dunes(w, h, c, r) {
    const x = w * (0.2 + r() * 0.6), R = w * (0.13 + r() * 0.12); let s = `<circle cx="${n(x)}" cy="${n(h * (0.24 + r() * 0.16))}" r="${n(R)}" fill="${c[3]}"/>`
    for (let i = 0; i < 4; i++) { const b = h * (0.46 + i * 0.14), a = (r() - 0.5) * h * 0.36, m = w * (0.25 + r() * 0.5); s += `<path d="M0 ${n(b + a)}Q${n(m)} ${n(b - Math.abs(a) - h * 0.06)} ${w} ${n(b - a * 0.6)}V${h}H0z" fill="${[c[2], c[1], c[4], c[0]][i]}"${i === 2 ? ' opacity=".85"' : ''}/>` }
    return s
  },
  pieces(w, h, c, r) {
    const q = 3 + Math.floor(r() * 2), p = w / q, k = Math.ceil(h / p); let s = ''
    for (let i = 0; i < q * k; i++) { const x = (i % q) * p, y = Math.floor(i / q) * p, a = Math.floor(r() * 4) * 90, f = [c[1], c[2], c[3]][Math.floor(r() * 3)], t = r(); s += `<g transform="translate(${n(x)} ${n(y)}) rotate(${a} ${n(p / 2)} ${n(p / 2)})" fill="${f}">${t < 0.45 ? `<path d="M0 0H${n(p)}A${n(p)} ${n(p)} 0 0 1 0 ${n(p)}z"/>` : t < 0.65 ? `<circle cx="${n(p / 2)}" cy="${n(p / 2)}" r="${n(p * 0.36)}"/>` : t < 0.85 ? `<path d="M0 0H${n(p)}L0 ${n(p)}z"/>` : ''}</g>` }
    return s
  },
  colonnade(w, h, c, r) {
    const k = 4 + Math.floor(r() * 3), p = w / (k + 0.4), t = h * (0.24 + r() * 0.14); let s = `<path d="M0 ${n(t)}L${n(w * (0.35 + r() * 0.3))} ${n(h * 0.04)}L${w} ${n(t)}z" fill="${c[1]}"/><rect y="${n(t + 4)}" width="${w}" height="${n(h * 0.06)}" fill="${c[3]}"/>`
    const j = Math.floor(r() * k); for (let i = 0; i < k; i++) s += `<rect x="${n(p * (i + 0.34))}" y="${n(t + h * 0.1)}" width="${n(p * 0.62)}" height="${n(i === j ? h * 0.25 : h)}" fill="${i % 2 ? c[1] : c[2]}"/>`
    return s
  },
  eclats(w, h, c, r) {
    const k = 9 + Math.floor(r() * 7), x = w * (0.15 + r() * 0.7), y = h * (0.2 + r() * 0.7), R = Math.hypot(w, h); let s = '', a = r() * 6
    for (let i = 0; i < k; i++) { const e = (Math.PI * 2) / k, b = a + e * (0.3 + r() * 0.35); s += `<path d="M${n(x)} ${n(y)}L${n(x + R * Math.cos(a))} ${n(y + R * Math.sin(a))}L${n(x + R * Math.cos(b))} ${n(y + R * Math.sin(b))}z" fill="${[c[1], c[2], c[1], c[3]][i % 4]}"/>`; a += e }
    return s
  },
  barres(w, h, c, r) {
    const k = 4 + Math.floor(r() * 3), a = (r() < 0.5 ? -1 : 1) * (22 + r() * 30); let s = ''
    for (let i = 0; i < k; i++) s += `<rect x="${-w}" y="${n(h * (0.02 + (i * 1) / k))}" width="${w * 3}" height="${n((h / k) * (0.25 + r() * 0.45))}" fill="${[c[1], c[2], c[3]][i % 3]}"/>`
    return `<g transform="rotate(${n(a)} ${n(w / 2)} ${n(h / 2)})">${s}</g>`
  },
  oeil(w, h, c, r) {
    const y = h * (0.4 + r() * 0.2), a = w * 0.46
    return `<path d="M${n(w / 2 - a)} ${n(y)}Q${w / 2} ${n(y - a * 1.1)} ${n(w / 2 + a)} ${n(y)}Q${w / 2} ${n(y + a * 1.1)} ${n(w / 2 - a)} ${n(y)}z" fill="${c[2]}"/><circle cx="${w / 2}" cy="${n(y)}" r="${n(a * 0.48)}" fill="${c[1]}"/><circle cx="${n(w / 2 + (r() - 0.5) * 12)}" cy="${n(y)}" r="${n(a * 0.2)}" fill="${c[3]}"/>`
  },
  arcs(w, h, c, r) {
    const k = 5 + Math.floor(r() * 2), x = [0, w / 2, w][Math.floor(r() * 3)], y = r() < 0.5 ? h : h * 0.7; let s = ''
    const R = x === w / 2 ? w * 0.62 : w * 1.05; for (let i = 0; i < k; i++) s += `<circle cx="${n(x)}" cy="${n(y)}" r="${n(R * (1 - i / k))}" fill="${[c[1], c[2], c[3], c[0]][i % 4]}"/>`
    return s
  },
  egaliseur(w, h, c, r) {
    const q = 8 + Math.floor(r() * 5), p = w / q, e = p * 0.62; let s = ''
    for (let i = 0; i < q; i++) { const k = 2 + Math.floor((h / e - 2) * (0.25 + 0.65 * Math.abs(Math.sin(i * (0.5 + r() * 0.12) + r() * 0.8)))); for (let j = 0; j < k; j++) s += `<rect x="${n(i * p + p * 0.1)}" y="${n(h - (j + 1) * e)}" width="${n(p * 0.8)}" height="${n(e * 0.7)}" fill="${j === k - 1 ? c[3] : j > k * 0.6 ? c[2] : c[1]}"/>` }
    return s
  },
  blocs(w, h, c, r) {
    let s = '', y = 0; while (y < h) { const H = h * (0.12 + r() * 0.2), a = w * (0.2 + r() * 0.6); s += `<rect y="${n(y)}" width="${n(a)}" height="${n(H + 0.5)}" fill="${[c[1], c[2], c[0]][Math.floor(r() * 3)]}"/><rect x="${n(a)}" y="${n(y)}" width="${n(w - a)}" height="${n(H + 0.5)}" fill="${[c[3], c[0], c[1], c[2]][Math.floor(r() * 4)]}"/>`; y += H }
    return s
  },
  pages(w, h, c, r) {
    const k = 3 + Math.floor(r() * 3), x = w * (0.4 + r() * 0.2), d = (r() < 0.5 ? -1 : 1) * 1; let s = ''
    for (let i = 0; i < k; i++) { const t = h * (0.08 + 0.13 * i), o = w * 0.52 * (1 - i * 0.12); s += `<path d="M${n(x)} ${n(t + h * 0.14)}L${n(x + d * o)} ${n(t)}V${n(t + h * 0.62)}L${n(x)} ${n(t + h * 0.78)}z" fill="${[c[1], c[2], c[3]][i % 3]}"/><path d="M${n(x)} ${n(t + h * 0.14)}L${n(x - d * o)} ${n(t)}V${n(t + h * 0.62)}L${n(x)} ${n(t + h * 0.78)}z" fill="${[c[2], c[1], c[0]][i % 3]}"/>` }
    return s
  },
  feuille(w, h, c, r) {
    const x = w * (0.35 + r() * 0.3), k = 4 + Math.floor(r() * 3); let s = `<path d="M${n(x)} ${h}V${n(h * 0.06)}" stroke="${c[4]}" stroke-width="2"/>`
    for (let i = 0; i < k; i++) { const y = h * (0.95 - (0.8 * i) / k), g = i % 2 ? 1 : -1, l = w * (0.46 - i * 0.035), e = h * 0.17; s += `<path d="M${n(x)} ${n(y)}Q${n(x + g * l * 0.3)} ${n(y - e * 1.5)} ${n(x + g * l)} ${n(y - e * 1.1)}Q${n(x + g * l * 0.8)} ${n(y - e * 0.05)} ${n(x)} ${n(y)}z" fill="${i === k - 1 ? c[3] : i % 3 ? c[1] : c[2]}"/>` }
    return s
  },
}

const LARG = { titre: 0.565, etroit: 0.43, capitales: 0.475 }
function lignes(t, large, corps, k) {
  const max = large / (corps * k), out = []; let l = ''
  for (const m of t.split(/\s+(?![!?:;»])/)) { const e = l ? `${l} ${m}` : m; if (e.length <= max || !l) l = e; else { out.push(l); l = m } }
  out.push(l); return out
}
function poser(t, large, haut, police, tailles) {
  const k = LARG[police]
  for (const c of tailles) { const l = lignes(t, large, c, k); if (l.length * c * 1.06 <= haut && l.every((x) => x.length * c * k <= large)) return [c, l] }
  const c = tailles.at(-1), l = lignes(t, large, c, k).slice(0, Math.floor(haut / (c * 1.06))); l[l.length - 1] = l.at(-1).replace(/[\s,.;:]+$/, '') + '…'; return [c, l]
}
const F = { titre: "font-family=\"'Playfair Display',Georgia,serif\" font-weight=\"700\"", etroit: "font-family=\"'Barlow Condensed','Arial Narrow',sans-serif\" font-weight=\"700\"", petit: "font-family=\"'Barlow Condensed','Arial Narrow',sans-serif\" font-weight=\"500\"" }
const txt = (f, x, y, c, coul, s, a = '') => `<text ${F[f]} x="${n(x)}" y="${n(y)}" font-size="${c}" fill="${coul}"${a}>${esc(s)}</text>`

const clair = (h) => [1, 3, 5].reduce((a, i, j) => a + parseInt(h.slice(i, i + 2), 16) * [0.3, 0.59, 0.11][j], 0) > 120
// Marques de Personae : on reconnaît le type avant de lire le titre.
const MARQUE = {
  // Pellicule : deux bandes perforées, en haut et en bas.
  film: (H, nuit, trou) => [0, H - 11].map((y) => `<rect y="${y}" width="150" height="11" fill="${nuit}"/>` + Array.from({ length: 11 }, (_, i) => `<rect x="${n(3.5 + i * 13.7)}" y="${y + 3}" width="7" height="5" rx="1" fill="${trou}"/>`).join('')).join(''),
  // Portée : quelques notes, différentes d'un album à l'autre.
  album: (y, encre, acc, r) => {
    let m = `<path d="${[0, 1, 2, 3, 4].map((i) => `M0 ${n(y + i * 4.2)}H150`).join('')}" stroke="${encre}" stroke-width=".7" opacity=".55"/>`
    const k = 4 + Math.floor(r() * 2), v = Array.from({ length: k }, () => Math.floor(r() * 7)), j = Math.floor(r() * (k - 1))
    const X = (i) => 20 + (i * 112) / (k - 1), Y = (i) => y + 1.5 + v[i] * 2.1
    for (let i = 0; i < k; i++) { const lie = i === j || i === j + 1, t = lie ? Math.min(Y(j), Y(j + 1)) - 13 : Y(i) - 14; m += `<ellipse cx="${n(X(i))}" cy="${n(Y(i))}" rx="4" ry="2.9" transform="rotate(-20 ${n(X(i))} ${n(Y(i))})" fill="${i === j ? acc : encre}"/><path d="M${n(X(i) + 3.4)} ${n(Y(i) - 1)}V${n(t)}" stroke="${i === j ? acc : encre}" stroke-width="1.3"/>`; if (i === j) m += `<path d="M${n(X(i) + 2.8)} ${n(t + 1)}H${n(X(i + 1) + 4)}" stroke="${encre}" stroke-width="3"/>` }
    return m
  },
  // Épisodes : quatre cases, la première vue.
  serie: (encre, acc) => [0, 1, 2, 3].map((i) => `<rect x="${103 + i * 10}" y="8" width="7" height="7" fill="${i ? 'none' : acc}" stroke="${i ? encre : acc}" stroke-width="1.2"/>`).join(''),
  // Tranche reliée : nerfs et charnière.
  book: (H, acc, encre) => `<rect width="11" height="${H}" fill="${acc}"/>${[16, 22, H - 24, H - 18].map((y) => `<rect y="${y}" width="11" height="2" fill="${encre}" opacity=".55"/>`).join('')}<path d="M13.5 0V${H}" stroke="${encre}" stroke-width=".8" opacity=".35"/>`,
  // Viseur : les coins du cadre. Pas de point central, qui ferait viseur d'arme.
  viseur: (y, h, c) => `<path d="M12 ${n(y + 20)}V${n(y + 9)}H23M127 ${n(y + 9)}H138V${n(y + 20)}M12 ${n(y + h - 20)}V${n(y + h - 9)}H23M127 ${n(y + h - 9)}H138V${n(y + h - 20)}" fill="none" stroke="${c}" stroke-width="2.4"/>`,
}

export function jaquette({ t, k, an, g, c }, id = '') {
  const graine = hach(`${t}|${k}|${an}`), r = alea(graine), H = k === 'album' ? 150 : 220, W = 150
  // Le genre le plus parlant d'abord : « drame » ne sert que s'il est seul.
  const gs = (g || []).filter((x) => DECOR[x]), rares = gs.filter((x) => x !== 'drame' && x !== 'roman')
  const doc = gs.includes('documentaire'), choix = doc ? ['documentaire'] : rares.length ? rares : gs
  const [ds, ps] = choix.length ? DECOR[choix[Math.floor(r() * choix.length)]] : DEFAUT[k]
  const pick = (s) => { const l = s.split(' '); return l[Math.floor(r() * l.length)] }
  // Une scène du récit si l'œuvre en a une, sinon un décor de genre.
  const sc = scene({ t, k, g }, r), decor = pick(ds), pal = sc ? palette(sc, r) : P[pick(ps)]
  const [fond, , , acc] = pal, encre = pal[5] || pal[4], image = (w, h) => (sc ? S[sc] : D[decor])(w, h, pal, r)
  const cid = `j${id || graine.toString(36)}`, anS = an == null ? '' : an < 0 ? `${-an} av. J.-C.` : String(an)
  const boite = (x, y, w, h, s) => `<svg x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(h)}" viewBox="0 0 ${n(w)} ${n(h)}" overflow="hidden">${s}</svg>`
  const court = (s, m) => (s && s.length > m ? s.slice(0, m - 1).trim() + '…' : s || '')
  let corps = ''
  const nuit = sc ? pal[4] : clair(fond) ? encre : '#0d0f14', trou = clair(fond) ? fond : pal[2]
  if (k === 'film') {
    // Affiche : l'image occupe le haut ou le bas, le titre en capitales étroites.
    const B = 11, h = H - 2 * B, bas = r() < 0.65, T = t.toLocaleUpperCase('fr'), [s, l] = poser(T, 130, 62, 'capitales', [34, 29, 25, 21, 18, 15]), hT = l.length * s * 0.98, z = h - hT - 28, yI = bas ? B : B + hT + 28
    corps = boite(0, yI, W, z, image(W, z)) + (doc ? MARQUE.viseur(yI, z, pal[4]) : '') + l.map((x, i) => txt('etroit', 10, (bas ? B + z + 6 : B + 7) + s * 0.8 + i * s * 0.98, s, encre, x)).join('')
    const y = bas ? H - B - 7 : B + 7 + hT + 11
    corps += txt('petit', 10, y, 10.5, encre, court(c ? `de ${c}` : '', 27)) + txt('petit', 140, y, 10.5, encre, anS, ' text-anchor="end"') + MARQUE.film(H, nuit, trou)
  } else if (k === 'serie') {
    // Série : quatre cases d'un même décor, qui avance d'un épisode à l'autre.
    const [s, l] = poser(t, 130, 58, 'etroit', [29, 25, 21, 18, 15]), hT = l.length * s * 1.0, y0 = hT + 26, z = H - y0 - 22, cols = r() < 0.5 ? 2 : 1, e = 4, wC = (W - 20 - e * (cols - 1)) / cols, rg = 4 / cols, hC = (z - e * (rg - 1)) / rg, g2 = Math.floor(r() * 1e9)
    corps = MARQUE.serie(encre, acc) + l.map((x, i) => txt('etroit', 10, 19 + s * 0.8 + i * s, s, encre, x)).join('')
    if (sc) {
      // La scène en grand, puis trois épisodes dans les tons de la saison.
      const hP = z * 0.7, hE = z - hP - e, wE = (W - 20 - 2 * e) / 3
      corps += boite(10, y0, 130, hP, `<rect width="130" height="${n(hP)}" fill="${pal[2]}"/>` + S[sc](130, hP, [pal[2], pal[1], pal[0], pal[3], pal[4]], r))
      for (let i = 0; i < 3; i++) { const q = [[pal[1], pal[2], pal[4], pal[3]], [pal[4], pal[1], pal[3], pal[2]], [pal[3], pal[4], pal[2], pal[1]]][i]; corps += boite(10 + i * (wE + e), y0 + hP + e, wE, hE, `<rect width="${n(wE)}" height="${n(hE)}" fill="${q[0]}"/>` + D[['disques', 'arcs', 'dunes', 'eclats', 'pieces'][(g2 + i) % 5]](wE, hE, [...q, pal[4]], alea(g2 + i))) }
    } else {
      for (let i = 0; i < 4; i++) { const q = i === 3 ? [pal[3], pal[1], pal[2], pal[0], pal[4]] : i % 2 ? [pal[1], pal[2], pal[0], pal[3], pal[4]] : [pal[2], pal[1], pal[0], pal[3], pal[4]]; const x = 10 + (i % cols) * (wC + e), y = y0 + Math.floor(i / cols) * (hC + e); corps += boite(x, y, wC, hC, `<rect width="${n(wC)}" height="${n(hC)}" fill="${q[0]}"/>` + D[decor](wC, hC, q, alea(g2 + i))) }
    }
    corps += txt('petit', 10, H - 8, 10.5, encre, court(c, 24)) + txt('petit', 140, H - 8, 10.5, encre, anS, ' text-anchor="end"')
  } else if (k === 'album') {
    // Pochette carrée : l'image d'abord, le titre dans un bandeau ou un cartouche.
    const [s, l] = poser(t, 130, 34, 'etroit', [24, 20, 17, 14, 12]), hT = l.length * s, z = 150 - hT - 46
    corps = l.map((x, i) => txt('etroit', 10, 7 + s * 0.8 + i * s, s, encre, x)).join('') + txt('petit', 10, hT + 16, 10.5, encre, court(c, 24)) + txt('petit', 140, hT + 16, 10.5, encre, anS, ' text-anchor="end"') + boite(0, hT + 21, 150, z, image(150, z)) + MARQUE.album(129, encre, clair(fond) === clair(acc) ? encre : acc, r)
  } else {
    // Livre : l'auteur en tête, le titre en romain, un filet, la tranche à gauche.
    const [s, l] = poser(t, 116, 80, 'titre', [24, 21, 18, 16, 14, 12]), hT = l.length * s * 1.08, y0 = 34 + hT + 8, z = H - y0
    corps = txt('petit', 22, 20, 11, encre, court(c, 23)) + l.map((x, i) => txt('titre', 22, 32 + s * 0.8 + i * s * 1.08, s, encre, x)).join('') + boite(11, y0, W - 11, z, image(W - 11, z)) + MARQUE.book(H, acc, encre)
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 150 ${H}" role="img" aria-label="${esc(`Couverture : ${t}`)}" style="display:block;width:100%;height:auto"><clipPath id="${cid}"><rect width="150" height="${H}" rx="3"/></clipPath><g clip-path="url(#${cid})"><rect width="150" height="${H}" fill="${fond}"/>${corps}</g></svg>`
}
