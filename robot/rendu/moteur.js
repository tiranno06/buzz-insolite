// Moteur des vidéos « 100 % fabriquées » (demande de l'auteur du 26/11, d'après curioverse.actu et vudenhaut.fr) :
// tout ce qu'on voit est dessiné ici (cartes, chiffres, étiquettes, 3D) — aucune image reprise d'un autre média.
// charger(storyboard) prépare tout ; rendre(t) dessine l'image de l'instant t (en secondes). Rien ne dépend de l'horloge :
// la même seconde donne toujours la même image (rendu image par image, 30 images par seconde, par rendre.mjs).
import * as THREE from "three";
import { creer3d } from "./scenes3d.js";
import { creerPlongee } from "./plongee.js";
import { creerTableau, EMOJIS_TABLEAU } from "./tableau.js";
import { creerPlan } from "./plan.js";
import { motion } from "./motion.js";
import { explication } from "./explication.js";
import { mouvementCamera, transitionEntree, dessinerEvenement, finitionCinema } from "./cinema.js";
import { creerEspace, spectacle } from "./spectacle.js";
import { prechargerEmojis, emojisDeLaPage, prechargerAnimes, tempsEmojis, animerEmojisDeLaPage } from "./emoji3d.js";

const W = 1080, H = 1920, FONDU = 0.35;
// zone où l'on dessine les cartes et les objets : sous le titre, au-dessus des sous-titres
export const ZONE = { haut: 430, bas: 1250, gauche: 40, droite: 1040 };

// ------------------------------------------------------------------ petits outils
export const borne = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const prog = (t, a, d) => borne((t - a) / Math.max(d, 1e-6));
export const ease = {
  sortie: x => 1 - Math.pow(1 - x, 3),
  douce: x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  ressort: x => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
};
export const mix = (a, b, x) => a + (b - a) * x;
// (06/12, Fort Hood : « DÉNONCE UNE PRÉCIPITATIO », « PROPOSE D'ABORD DE DIFFU ») un texte trop long est coupé au MOT entier,
// jamais en plein mot, sans petit mot qui pend à la fin
const PETITS = /\s+(?:de|du|des|d'|d’|la|le|les|l'|l’|à|au|aux|et|en|ou|par|pour|sur|sous|un|une|ce|ces|son|sa|ses|leur|avec|dans|vers|après|avant)$/i;
export function auMot(s, n) {
  s = String(s ?? "").replace(/\s+/g, " ").trim();
  if (s.length <= n) return s;
  let c = s.slice(0, n + 1);
  c = c.includes(" ") ? c.slice(0, c.lastIndexOf(" ")) : s.slice(0, n);
  for (let i = 0; i < 3; i++) c = c.replace(PETITS, "").replace(/[\s,;:–—-]+$/, "");
  return c;
}
let _grain = null;
function grain() {                          // motif de grain (toujours le même : mêmes images dans chaque morceau de rendu)
  if (_grain) return _grain;
  const c = document.createElement("canvas"); c.width = c.height = 256; const g = c.getContext("2d"), d = g.createImageData(256, 256), r = hasard(42);
  for (let i = 0; i < d.data.length; i += 4) { const v = Math.floor(r() * 255); d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255; }
  g.putImageData(d, 0, 0); _grain = g.createPattern(c, "repeat"); return _grain;
}
export function hasard(graine) {          // nombres « au hasard » mais toujours les mêmes (même vidéo = mêmes images)
  let s = graine >>> 0 || 1;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}
export const el = (tag, cls, parent, html) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html !== undefined) e.innerHTML = html;
  if (parent) parent.appendChild(e);
  return e;
};
export const echapper = s => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
// « **mot** » = mot important (en jaune)
// (20/12, Chute de Rome : titre « La chute de l' / Empire romain ») un mot élidé reste collé au mot surligné qui le suit
export const marques = s => echapper(s)
  .replace(/(\S*['’])\*\*([^\s*]+)([^*]*?)\*\*/g, '<span style="white-space:nowrap">$1<span class="cle">$2</span></span><span class="cle">$3</span>')
  .replace(/\*\*(.+?)\*\*/g, '<span class="cle">$1</span>');
const COULEURS = { orange: "#ff8a1f", rouge: "#e8323f", jaune: "#ffd600", bleu: "#3b8cff", vert: "#2ecc71", violet: "#9b59ff", gris: "#7d8aa5" };
export const couleur = c => COULEURS[c] || c || COULEURS.orange;

// apparition « ressort » d'un élément (étiquette, repère, carte) à l'instant a
export function apparition(e, t, a, { duree = 0.45, glisse = 24, echelle = true } = {}) {
  const p = prog(t, a, duree);
  e.style.opacity = borne(p * 2.2);
  const k = echelle ? mix(0.6, 1, ease.ressort(p)) : 1;
  e.style.transform = (e.dataset.base || "") + ` translateY(${(1 - ease.sortie(p)) * glisse}px) scale(${k})`;
  e.style.visibility = p <= 0 ? "hidden" : "visible";
}

// ------------------------------------------------------------------ données géographiques (chargées une fois)
const GEO = {};
async function geo(nom) {
  if (!GEO[nom]) GEO[nom] = await (await fetch(`./geo/${nom}.geojson`)).json();
  return GEO[nom];
}
// projection de Mercator : longitude / latitude → coordonnées « monde » entre 0 et 1
export const merc = (lon, lat) => {
  const l = borne(lat, -85, 85) * Math.PI / 180;
  return [(lon + 180) / 360, (1 - Math.log(Math.tan(l) + 1 / Math.cos(l)) / Math.PI) / 2];
};
function chemin(geom) {                    // Path2D en coordonnées « monde »
  const p = new Path2D();
  const polys = geom.type === "Polygon" ? [geom.coordinates] : geom.type === "MultiPolygon" ? geom.coordinates : [];
  for (const poly of polys) for (const anneau of poly) {
    anneau.forEach(([lon, lat], i) => { const [x, y] = merc(lon, lat); i ? p.lineTo(x, y) : p.moveTo(x, y); });
    p.closePath();
  }
  return p;
}
function boite(geom, b = [1, 1, 0, 0]) {
  const polys = geom.type === "Polygon" ? [geom.coordinates] : geom.type === "MultiPolygon" ? geom.coordinates : [];
  for (const poly of polys) for (const [lon, lat] of poly[0]) {
    const [x, y] = merc(lon, lat);
    b = [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)];
  }
  return b;
}
// (13/12, recherche « Motion 3D ») flubber (MIT, vendor/flubber.min.js) : un empire se TRANSFORME d'une année à l'autre
// (sa plus grande partie glisse vers sa nouvelle forme) au lieu d'un simple fondu. Chargé une fois, sans réseau extérieur.
let FLUBBER = null;
async function flubber() {
  if (FLUBBER !== null) return FLUBBER;
  try { const ex = {}; new Function("exports", "module", await (await fetch("./vendor/flubber.min.js")).text())(ex, { exports: ex }); FLUBBER = ex.interpolate ? ex : false; }
  catch (e) { FLUBBER = false; }
  return FLUBBER;
}
// (13/12, recherche « Motion 3D ») milsymbol (MIT, vendor/milsymbol.js) : le BLOC D'UNITÉ des cartes militaires (cavalerie)
// posé au départ de chaque flèche de conquête, à la couleur de l'armée.
let MILSYMBOL = null;
async function milsymbol() {
  if (MILSYMBOL !== null) return MILSYMBOL;
  try { const m = { exports: {} }; new Function("exports", "module", await (await fetch("./vendor/milsymbol.js")).text())(m.exports, m); MILSYMBOL = m.exports?.Symbol ? m.exports : false; }
  catch (e) { MILSYMBOL = false; }
  return MILSYMBOL;
}
function grandAnneau(geom) {                // l'anneau extérieur le plus étendu, en coordonnées « monde » × 10 000
  const polys = geom.type === "Polygon" ? [geom.coordinates] : geom.type === "MultiPolygon" ? geom.coordinates : [];
  let meilleur = null, aire = -1;
  for (const poly of polys) {
    const r = (poly[0] || []).map(([lon, lat]) => merc(lon, lat).map(v => v * 1e4));
    let a = 0; for (let i = 0; i < r.length; i++) { const [x1, y1] = r[i], [x2, y2] = r[(i + 1) % r.length]; a += x1 * y2 - x2 * y1; }
    if (Math.abs(a) > aire) { aire = Math.abs(a); meilleur = r; }
  }
  return meilleur && meilleur.length > 2 ? meilleur : null;
}
function morphe(F, ga, gb) {                // fonction q → Path2D (monde) qui passe de l'anneau a à l'anneau b
  try {
    const f = F.interpolate(ga, gb, { string: false, maxSegmentLength: 40 });
    return q => { const pts = f(q), p = new Path2D(); pts.forEach(([x, y], i) => (i ? p.lineTo(x / 1e4, y / 1e4) : p.moveTo(x / 1e4, y / 1e4))); p.closePath(); return p; };
  } catch (e) { return null; }
}

const ZONES = {                            // vues toutes prêtes (longitude ouest, sud, est, nord)
  france: [-5.3, 41.2, 9.8, 51.3], monde: [-170, -58, 190, 78], europe: [-12, 34, 35, 66], usa: [-126, 23, -66, 50],
};

// ------------------------------------------------------------------ fond satellite NASA (domaine public)
// Blue Marble (jour) ou lumières des villes (nuit), servies par rendre.mjs (/tuile/…, gardées en cache). Toutes les tuiles
// nécessaires au zoom de la scène sont chargées AVANT la 1re image : chaque image est complète et toujours la même.
export const SAT = { jour: { couche: "BlueMarble_NextGeneration", ext: "jpeg" }, nuit: { couche: "VIIRS_Black_Marble", ext: "png" },
  // (12/12, recherche d'outils) relief en couleurs de Natural Earth (domaine public), tuiles du dépôt, niveaux 0 à 5
  relief: { couche: "relief", ext: "jpg", local: true, zmax: 5 } };
const zoomFond = (fond, s) => Math.min(zoomPour(s), SAT[fond]?.zmax ?? 8);
const TUILES = new Map();
const zoomPour = s => Math.max(2, Math.min(8, Math.ceil(Math.log2(s / 256))));
function tuilesVisibles(z, cx0, cy0, s) {
  const n = 2 ** z, hw = W / 2 / s, hh = H / 2 / s, out = [];
  for (let x = Math.floor((cx0 - hw) * n); x <= Math.floor((cx0 + hw) * n); x++)
    for (let y = Math.max(0, Math.floor((cy0 - hh) * n)); y <= Math.min(n - 1, Math.floor((cy0 + hh) * n)); y++) out.push([z, ((x % n) + n) % n, y, x]);
  return out;
}
export function tuile(fond, z, x, y) {
  const cle = `${fond}/${z}/${x}/${y}`;
  if (!TUILES.has(cle)) {
    let { couche, ext, local } = SAT[fond];
    const im = new Image();
    im._pret = new Promise(ok => { im.onload = ok; im.onerror = ok; });
    if (local && globalThis.TUILES_DIRECTES) ({ couche, ext } = SAT.jour), local = false;   // aperçu du site : Blue Marble
    // (28/11) aperçu en direct sur le site : pas de serveur local, les tuiles viennent directement de la NASA (GIBS)
    im.src = local ? `./fonds/${couche}/${z}/${y}/${x}.${ext}` : globalThis.TUILES_DIRECTES
      ? `https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${couche}/default/${couche === "VIIRS_Black_Marble" ? "2016-01-01/" : ""}GoogleMapsCompatible_Level8/${z}/${y}/${x}.${ext}`
      : `/tuile/${couche}/${z}/${y}/${x}.${ext}`;
    TUILES.set(cle, im);
  }
  return TUILES.get(cle);
}
function dessinerSatellite(cx, fond, cx0, cy0, s) {
  const z = zoomFond(fond, s), n = 2 ** z;
  for (const [zz, x, y, xbrut] of tuilesVisibles(z, cx0, cy0, s)) {
    let im = tuile(fond, zz, x, y);
    if (im.naturalWidth) { cx.drawImage(im, xbrut / n, y / n, 1.003 / n, 1.003 / n); continue; }
    for (let k = 1; k <= 3 && zz - k >= 1; k++) {   // tuile absente : celle du zoom au-dessus, agrandie
      const m = 2 ** k, p = tuile(fond, zz - k, Math.floor(x / m), Math.floor(y / m));
      if (p.naturalWidth) { const t = 256 / m; cx.drawImage(p, (x % m) * t, (y % m) * t, t, t, xbrut / n, y / n, 1.003 / n, 1.003 / n); break; }
    }
  }
}

// ------------------------------------------------------------------ les scènes
const TYPES = {};
export const BASES = new Set(["carte", "3d", "photo", "fond", "explication", "plongee"]);   // le « monde » qui reste à l'écran ; le reste s'affiche PAR-DESSUS

// ---- CARTE : pays / départements colorés, villes, flèche, pluie / neige, zoom lent
TYPES.carte = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H;
  const cx = cv.getContext("2d");
  const pays = await geo("pays");
  const france = sc.departements?.length || sc.zone === "france" ? await geo("departements") : null;
  const tous = pays.features.map(f => ({ p: chemin(f.geometry), iso: f.properties.iso, nom: f.properties.nom, g: f.geometry }));
  const deps = france ? france.features.map(f => ({ p: chemin(f.geometry), code: f.properties.code, nom: f.properties.nom, g: f.geometry })) : [];
  const allumes = [];                      // zones colorées : {p, couleur, a}
  for (const d of sc.departements || []) {
    const code = String(d.code ?? d).padStart(2, "0"), x = deps.find(z => z.code === code || z.nom === d.nom);
    if (x) allumes.push({ ...x, couleur: couleur(d.couleur || sc.couleur), a: d.a ?? 0.3, etiquette: d.etiquette });
  }
  for (const d of sc.pays || []) {
    const iso = d.iso ?? d, x = tous.find(z => z.iso === iso || z.nom === d.nom);
    if (x) allumes.push({ ...x, couleur: couleur(d.couleur || sc.couleur || "rouge"), a: d.a ?? 0.3, etiquette: d.etiquette });
  }
  // (12/12, cartes de l'HISTOIRE) frontières d'une époque fournies par le robot (historical-basemaps) : territoires colorés
  // à leur vraie forme de l'année, et ceux de la scène d'avant qui s'effacent pendant que les nouveaux apparaissent
  for (const f of sc.formes || []) if (f?.geometry)
    allumes.push({ p: chemin(f.geometry), g: f.geometry, couleur: couleur(f.couleur || sc.couleur || "rouge"), a: f.a ?? 0.2, etiquette: f.etiquette,
      // (12/12, Cliopatria) l'empire GRANDIT pendant la scène : formes successives, chacune à sa fraction de la scène
      etapes: (f.etapes || []).filter(e => e?.geometry).map(e => ({ f: +e.f || 0, p: chemin(e.geometry), g: e.geometry })).sort((x, y) => x.f - y.f) });
  if (sc.histoire && (sc.fleches || []).some(f => f.cavalier)) {   // blocs d'unités (cavalerie), préparés une fois
    const ms = await milsymbol();
    if (ms) for (const f of sc.fleches) if (f.cavalier) {
      try { f._bloc = new ms.Symbol("SFGPUCR----", { size: 46, fillColor: couleur(f.couleur || "jaune"), colorMode: "Light", outlineWidth: 3, outlineColor: "#111" }).asCanvas(); }
      catch (e) { f._bloc = null; }
    }
  }
  if (sc.histoire && sc.morphe !== false) {   // (13/12) morphing d'une étape à la suivante, préparé une fois
    const F = await flubber();
    if (F) for (const z of allumes) (z.etapes || []).forEach((e, k) => {
      if (!k) return;
      const a = grandAnneau(z.etapes[k - 1].g), b = grandAnneau(e.g);
      if (a && b) e.morphe = morphe(F, a, b);
    });
  }
  const avant = (sc.formes_avant || []).filter(f => f?.geometry).map(f => ({ p: chemin(f.geometry), couleur: couleur(f.couleur || "rouge") }));
  const points = (sc.points || []).map(p => ({ ...p, xy: merc(p.lon, p.lat) }));
  // (12/12) voies romaines (Itiner-e) : tracés projetés une seule fois
  // (12/12) relief ombré (ombrage.py) sous les frontières des cartes d'histoire : une image pour toute la vidéo
  let relief = null;
  if (sc.histoire && SB?.ombrage?.data) {
    if (!SB._reliefImg) { const im = new Image(); im.src = SB.ombrage.data; try { await im.decode(); SB._reliefImg = im; } catch (e) { SB._reliefImg = false; } }
    relief = SB._reliefImg || null;
  }
  const lignes = (sc.lignes || []).map(l => ({ pts: (l.c || []).map(([x, y]) => merc(x, y)), p: l.p || 2 }));
  // vue d'arrivée : ce qui est coloré + les villes (sinon la zone demandée)
  let b = [1, 1, 0, 0];
  // un lieu précis (ville) : on plonge sur lui, le pays coloré reste autour ; sinon on cadre ce qui est coloré
  if (!points.length || sc.cadrer_zones) for (const z of allumes) b = boite(z.g, b);
  for (const p of points) b = [Math.min(b[0], p.xy[0]), Math.min(b[1], p.xy[1]), Math.max(b[2], p.xy[0]), Math.max(b[3], p.xy[1])];
  // (05/12) VRAIES données officielles (séisme : courbes d'intensité USGS ; feux : foyers vus par la NASA) : on cadre la zone touchée
  const dn = sc.donnees || null;
  if (dn?.boite) { const [x0, y1] = merc(dn.boite[0], dn.boite[1]), [x1, y0] = merc(dn.boite[2], dn.boite[3]);
    b = [Math.min(b[0], x0), Math.min(b[1], y0), Math.max(b[2], x1), Math.max(b[3], y1)]; }
  const contours = (dn?.contours || []).map((c, i, L) => ({ ...c, a: 1.2 + 1.6 * i / Math.max(1, L.length - 1),
    p: c.lignes.map(l => l.map(q => merc(q[0], q[1]))) }));
  const foyers = (dn?.foyers || []).map((f, i, L) => ({ xy: merc(f[0], f[1]), r: 1 + Math.min(3, Math.sqrt(f[2] || 1) / 3), a: 1.0 + 2.6 * i / Math.max(1, L.length) }));
  const epi = dn?.epicentre ? merc(dn.epicentre[0], dn.epicentre[1]) : null;
  // (12/12) cadre FIXE pour toute une suite de cartes (la caméra ne saute pas d'une époque à l'autre)
  if (sc.cadre?.length === 4) { const [x0, y1] = merc(sc.cadre[0], sc.cadre[1]), [x1, y0] = merc(sc.cadre[2], sc.cadre[3]); b = [x0, y0, x1, y1]; }
  // rien de coloré ni aucun lieu : la zone demandée (un lieu seul = un point : on zoome dessus)
  else if (!allumes.length && !points.length) { const z = ZONES[sc.zone] || ZONES.france; const [x0, y1] = merc(z[0], z[1]), [x1, y0] = merc(z[2], z[3]); b = [x0, y0, x1, y1]; }
  const zw = ZONE.droite - ZONE.gauche, zh = ZONE.bas - ZONE.haut;
  const vueDe = bb => {
    const largeur = Math.max(bb[2] - bb[0], (bb[3] - bb[1]) * zw / zh, dn?.boite ? 0.0008 : points.length && !allumes.length ? 0.0025 : points.length ? 0.012 : 0.0025) * (sc.marge ?? 1.35);
    return { x: (bb[0] + bb[2]) / 2, y: (bb[1] + bb[3]) / 2, s: zw / largeur };
  };
  const fin = vueDe(b);
  // (12/12, proposition n° 10) la caméra VOYAGE de la carte d'avant à celle-ci (avant : la même vue du monde toute la vidéo)
  let debut = { x: fin.x, y: fin.y, s: fin.s / (sc.depart_zoom ?? 2.4) };
  if (sc.cadre_avant?.length === 4) { const [x0, y1] = merc(sc.cadre_avant[0], sc.cadre_avant[1]), [x1, y0] = merc(sc.cadre_avant[2], sc.cadre_avant[3]); debut = vueDe([x0, y0, x1, y1]); }
  const rnd = hasard(sc.graine || 7);
  const taches = [];                       // « taches de pluie » (comme une image radar) dans les zones colorées
  if (sc.effet === "pluie" || sc.effet === "orage")
    for (const z of allumes) { const bb = boite(z.g); for (let i = 0; i < 7; i++) taches.push({ x: mix(bb[0], bb[2], rnd()), y: mix(bb[1], bb[3], rnd()), r: 0.25 + rnd() * 0.35, ph: rnd() * 6 }); }
  const gouttes = Array.from({ length: 220 }, () => ({ x: rnd() * W, y: rnd() * H, v: 0.7 + rnd() * 0.6, l: 18 + rnd() * 26 }));
  // (22/12) la nuit vue de l'espace / le duel : la carte est dessinée en relief, vue du ciel, avec les mêmes vraies frontières
  let espace = null;
  if (sc.espace) {
    const zonesDe = k => allumes.map(z => ({ p: z.etapes?.length ? z.etapes[Math.min(k, z.etapes.length - 1)].p : z.p, couleur: z.couleur }));
    const etats = [{ f: 0, zones: avant.length || sc.boucle ? (avant.length ? avant : zonesDe(0)) : [] }];
    const nb = Math.max(1, ...allumes.map(z => z.etapes?.length || 1)), modele = allumes.find(z => (z.etapes?.length || 1) === nb);
    for (let k = 0; k < nb; k++) etats.push({ f: nb > 1 ? modele.etapes[k].f : 0, zones: zonesDe(k) });
    espace = await creerEspace({ vues: [debut, fin], etats, terres: tous.map(z => z.p), hauteur: SB?.ombrage?.hauteur, boiteHauteur: SB?.ombrage?.boite, duel: sc.espace === "duel" });
  }
  const fondSat = espace || sc.satellite === false ? null : sc.fond_carte === "relief" ? "relief" : (sc.nuit ? "nuit" : "jour");
  if (fondSat) {                           // toutes les tuiles du zoom, chargées d'avance (et celles du zoom au-dessus)
    const a_charger = new Map();
    for (let i = 0; i <= 24; i++) {
      const k = ease.douce(i / 24), s = Math.exp(mix(Math.log(debut.s), Math.log(fin.s), k)) * 1.06;
      const cxx = mix(debut.x, fin.x, k), cyy = mix(debut.y, fin.y, k);
      for (const [z, x, y] of tuilesVisibles(fondSat ? zoomFond(fondSat, s) : zoomPour(s), cxx, cyy, s)) { a_charger.set(`${z}/${x}/${y}`, [z, x, y]); a_charger.set(`${z - 1}/${x >> 1}/${y >> 1}`, [z - 1, x >> 1, y >> 1]); }
    }
    await Promise.all([...a_charger.values()].filter(([z]) => z >= (SAT[fondSat]?.local ? 0 : 1)).map(([z, x, y]) => tuile(fondSat, z, x, y)._pret));
  }
  // (30/11, analyse de 21 vidéos des chaînes modèles) PLAN DU VRAI LIEU : après la plongée satellite, la caméra continue
  // jusqu'au niveau de la rue (vraies rues, leurs noms, bâtiments en relief, vraie photo aérienne en France et aux
  // États-Unis) — avant, la carte s'arrêtait sur une image floue à l'échelle d'un pays
  let plan = null, couchePlan = null;
  const unLieu = points.length === 1 && !sc.cadrer_zones && sc.plan !== false && globalThis.maplibregl;
  if (unLieu) {
    couchePlan = el("div", "", couche); couchePlan.style.cssText = "position:absolute;inset:0;opacity:0";
    try { plan = await creerPlan(couchePlan, { lon: points[0].lon, lat: points[0].lat, nuit: !!sc.nuit, photo: sc.photo_aerienne !== false, masquer: points[0].nom }); }
    catch (e) { console.warn("plan du lieu impossible : " + e.message); couchePlan.remove(); couchePlan = plan = null; }
  }
  // plongée satellite (pays → ville) puis plan de la rue ; une carte qui arrive tard (le bilan) commence directement au plan
  const bascule = plan ? (sc.plan_direct ? 0 : Math.min(sc.zoom_duree ?? 2.6, 1.8)) : null;
  const creditPlan = plan ? el("div", "credit", couche, echapper(plan.credit)) : null;
  if (creditPlan) { creditPlan.style.top = (ZONE.bas - 10) + "px"; creditPlan.style.opacity = 0; }
  const reperes = points.map(p => { const e = el("div", "repere" + (p.bataille ? " bataille" : ""), couche, echapper(p.nom)); return e; });
  const etiqs = allumes.filter(z => z.etiquette).map(z => {
    const e = el("div", "repere", couche, echapper(z.etiquette)); const bb = boite(z.g); e._xy = [(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2]; e._a = z.a; return e; });
  // (12/12, propositions n° 12 et 15) compteur du chiffre fort + portrait d'époque, posés dans un coin de la carte
  let compteur = null, portrait = null;
  if (sc.compteur) {
    compteur = el("div", "compteur", couche, `<b></b><i>${echapper(sc.compteur.unite || "")}</i>` +
      (sc.compteur.comparaison ? `<span>${echapper(sc.compteur.comparaison)}</span>` : ""));
  }
  if (sc.portrait?.data) {
    portrait = el("div", "portrait", couche, `<img src="${sc.portrait.data}"><b>${echapper(sc.portrait.nom || "")}</b>` +
      (sc.portrait.dates ? `<i>${echapper(sc.portrait.dates)}</i>` : ""));
    try { await portrait.querySelector("img").decode(); } catch (e) { portrait.remove(); portrait = null; }
    if (portrait && compteur) portrait.style.top = (ZONE.haut + 230) + "px";
  }
  let tableau = null;
  if (sc.tableau?.data) {                     // (18/12, P3) œuvre d'art ANCIENNE (domaine public), jamais présentée comme de l'époque
    tableau = el("div", "tableau", couche, `<div class="cadre"><img src="${sc.tableau.data}"></div><i>Vision d'artiste` +
      (sc.tableau.date ? ` · ${echapper(String(sc.tableau.date))}` : "") + "</i>");
    try { await tableau.querySelector("img").decode(); } catch (e) { tableau.remove(); tableau = null; }
  }
  const GRAIN = sc.histoire ? grain() : null;
  const dessinCarte = (t, duree) => {
    const k = ease.douce(prog(t, 0, Math.min(duree, sc.zoom_duree ?? 2.6)));
    // tout bouge doucement, toujours ; (12/12) à vitesse FIXE (5 % en 8 s), jamais selon la durée de la scène : une phrase
    // allongée ne change pas les images d'avant (morceaux par phrase, robot/morceaux.py)
    let derive = 1 + 0.05 * Math.min(1, t / 8);
    if (sc.histoire) {                       // (12/12, l'auteur : « je m'endors ») poussée plus forte (14 % en 8 s, vitesse fixe)
      derive = (1 + 0.14 * Math.min(1, t / 8)) * (1 + 0.09 * (1 - ease.sortie(prog(t, 0, 0.45))));   // + coup de zoom d'entrée
    }
    // voyage : on dézoome un peu au milieu du trajet quand la caméra se déplace loin (comme un vol au-dessus de la carte)
    const loin = sc.cadre_avant ? Math.min(1, Math.hypot(fin.x - debut.x, fin.y - debut.y) * fin.s / 900) : 0;
    let s = Math.exp(mix(Math.log(debut.s), Math.log(fin.s), k) - 0.35 * loin * Math.sin(Math.PI * k)) * derive;
    let camx = mix(debut.x, fin.x, k), camy = mix(debut.y, fin.y, k);
    if (sc.plonge_fin) {                     // (13/12, règle C1) la carte plonge sur le lieu de l'action qui suit (zoom fort)
      const kp = Math.pow(prog(t, duree - 0.8, 0.8), 2), [px, py] = merc(sc.plonge_fin.lon, sc.plonge_fin.lat);
      camx = mix(camx, px, Math.min(1, kp * 1.6)); camy = mix(camy, py, Math.min(1, kp * 1.6)); s *= Math.exp(Math.log(16) * kp);
    }
    // (18/12, réalisateur cinématographique) composition choisie par robot/cinema.py, calculée d'après t seulement ;
    // elle s'efface quand la carte plonge sur le lieu suivant (raccord identique avec la scène d'après)
    const M0 = mouvementCamera(sc, t), wM = sc.plonge_fin ? 1 - Math.pow(prog(t, duree - 0.8, 0.8), 2) : 1;
    const M = { ds: Math.pow(M0.ds, wM), dx: M0.dx * wM, dy: M0.dy * wM, rot: M0.rot, voile: M0.voile };
    s *= M.ds; camx -= M.dx / s; camy -= M.dy / s;
    if (sc.histoire) {                       // la caméra flotte (comme un drone), et TREMBLE quand une bataille apparaît
      let sx = Math.sin(t * 0.9) * 7 + Math.sin(t * 2.3) * 2, sy = Math.cos(t * 0.7) * 6;
      for (const p of points) if (p.bataille) {
        const u = t - (p.a ?? 1); if (u >= 0 && u < 0.6) { const f = 22 * (1 - u / 0.6); sx += Math.sin(u * 70) * f; sy += Math.cos(u * 55) * f; }
      }
      camx += sx / s; camy += sy / s;
    }
    // (13/12, Mongols) caméra très près (reprise zoomée après une maquette, plongée vers le lieu) : le territoire remplissait
    // tout l'écran d'un voile rouge → plus on est près, plus son aplat s'efface (la frontière et la carte restent)
    const pres = sc.histoire ? borne(Math.log(Math.max(1, s / (fin.s * derive * M.ds))) / Math.log(5)) : 0, aplat = 1 - 0.82 * pres;
    const ox = (ZONE.gauche + ZONE.droite) / 2 - camx * s, oy = (ZONE.haut + ZONE.bas) / 2 - camy * s;
    let proj = ([x, y]) => [ox + x * s, oy + y * s];
    cx.setTransform(1, 0, 0, 1, 0, 0);
    if (espace) proj = espace.dessiner(cx, { camx, camy, s, rot: M.rot, t, duree });
    else {                                   // cartes à plat (relief, satellite, parchemin)
    const fond = cx.createLinearGradient(0, 0, 0, H);
    if (sc.parchemin) { fond.addColorStop(0, "#a8b9ad"); fond.addColorStop(1, "#8fa49a"); }   // (12/12) carte ancienne : mer grise-verte
    else { fond.addColorStop(0, "#08101f"); fond.addColorStop(1, "#0e1a30"); }
    cx.fillStyle = fond; cx.fillRect(0, 0, W, H);
    cx.setTransform(s, 0, 0, s, ox, oy);
    cx.lineJoin = "round";
    if (sc.parchemin) {                      // (12/12, idée n° 9) style « vieux parchemin » : terres beiges, trait d'encre
      cx.fillStyle = "#ead8aa"; cx.strokeStyle = "rgba(90,60,30,.55)"; cx.lineWidth = 2.2 / s;
      for (const z of tous) { cx.fill(z.p); cx.stroke(z.p); }
    } else if (fondSat) {                           // vraie Terre vue du ciel, un peu assombrie pour que les couleurs ressortent
      cx.fillStyle = "#1a2640"; for (const z of tous) cx.fill(z.p);
      dessinerSatellite(cx, fondSat, camx, camy, s);
      cx.save(); cx.setTransform(1, 0, 0, 1, 0, 0); cx.fillStyle = fondSat === "nuit" ? "rgba(30,45,90,.10)" : "rgba(6,12,28,.34)"; cx.fillRect(0, 0, W, H); cx.restore();
      if (sc.frontieres_actuelles !== false) {   // (12/12) une carte d'histoire ne montre pas les frontières d'aujourd'hui
        cx.strokeStyle = fondSat === "nuit" ? "rgba(140,180,255,.55)" : "rgba(255,255,255,.45)"; cx.lineWidth = 1.8 / s; for (const z of tous) cx.stroke(z.p);
      }
      if (deps.length) { cx.strokeStyle = "rgba(255,255,255,.22)"; cx.lineWidth = 1.1 / s; for (const z of deps) cx.stroke(z.p); }
    } else {
      cx.fillStyle = "#1a2640"; cx.strokeStyle = "rgba(160,180,220,.35)"; cx.lineWidth = 1.4 / s;
      for (const z of tous) { cx.fill(z.p); if (sc.frontieres_actuelles !== false) cx.stroke(z.p); }
      if (deps.length) { cx.fillStyle = "#22314f"; cx.strokeStyle = "rgba(200,215,255,.22)"; cx.lineWidth = 1.2 / s; for (const z of deps) { cx.fill(z.p); cx.stroke(z.p); } }
    }
    if (relief) { const [x0, y0, x1, y1] = SB.ombrage.boite; cx.save(); cx.globalAlpha = 0.85; cx.drawImage(relief, x0, y0, x1 - x0, y1 - y0); cx.restore(); }
    if (sc.histoire) {                       // (12/12, vidéo des Mongols) jamais l'Antarctique en bande grise en bas de l'écran
      const yS = merc(0, -56)[1];
      const g = cx.createLinearGradient(0, yS - 0.01, 0, yS + 0.02);
      g.addColorStop(0, "rgba(8,16,31,0)"); g.addColorStop(1, sc.parchemin ? "#8fa49a" : "#0b1426");
      cx.fillStyle = g; cx.fillRect(-1, yS - 0.01, 3, 2);
    }
    for (const z of avant) {                 // le territoire de l'époque d'avant s'efface
      const q = 1 - ease.douce(prog(t, 0.1, 0.9)); if (q <= 0) continue;
      cx.save(); cx.globalAlpha = (fondSat ? 0.26 : 0.85) * q * aplat; cx.fillStyle = z.couleur; cx.fill(z.p); cx.restore();
      cx.strokeStyle = z.couleur; cx.lineWidth = 3.5 / s; cx.globalAlpha = q; cx.stroke(z.p); cx.globalAlpha = 1;
    }
    for (const z0 of allumes) {
      const p = ease.sortie(prog(t, z0.a, 0.6)); if (p <= 0) continue;
      let z = z0;
      if (z0.etapes?.length) {               // forme de l'étape en cours ; la suivante se dessine en fondu (0,5 s)
        let k = 0; z0.etapes.forEach((e, n) => { if (t >= e.f * duree) k = n; });
        const e = z0.etapes[k];
        z = { ...z0, p: e.p };
        if (k > 0 && e.morphe) {              // (13/12) l'empire se transforme pendant 0,9 s (flubber)
          const q = ease.douce(borne(prog(t, e.f * duree, 0.9)));
          if (q < 1) { const pm = e.morphe(q); z = { ...z0, p: pm }; }
        } else if (k > 0) {                   // fondu de l'étape d'avant vers celle-ci
          const q = borne(prog(t, e.f * duree, 0.5));
          if (q < 1) { cx.save(); cx.globalAlpha = (fondSat ? 0.22 : 0.7) * (1 - q); cx.fillStyle = z0.couleur; cx.fill(z0.etapes[k - 1].p); cx.restore(); }
        }
      }
      // une ville précise dans un grand pays (Iowa, 27/11 : tout l'écran rouge) : le pays n'est plus qu'un voile léger
      const leger = (points.length && !sc.cadrer_zones ? 0.35 : 1) * aplat;
      if (sc.histoire) {                     // (12/12) territoire « en relief » : une ombre portée sous lui, comme un plateau
        cx.save(); cx.translate(0, 7 / s); cx.globalAlpha = 0.45 * p * aplat; cx.fillStyle = "#000"; cx.fill(z.p); cx.restore();
      }
      cx.save(); cx.globalAlpha = ((fondSat ? 0.10 : 0.25) + (fondSat ? 0.16 : 0.6) * p) * leger; cx.shadowColor = z.couleur; cx.shadowBlur = 40 * p;
      // (Gizeh r8 : aplat rouge opaque) sur le satellite, le pays n'est qu'un voile : la Terre reste visible
      cx.fillStyle = z.couleur; cx.fill(z.p); cx.restore();
      if (sc.histoire) {                     // lueur autour de la frontière
        const pouls = 0.5 + 0.5 * Math.sin(t * 3.2);   // (12/12) la frontière « respire »
        cx.save(); cx.strokeStyle = z.couleur; cx.lineWidth = (9 + 6 * pouls) / s; cx.globalAlpha = (0.2 + 0.2 * pouls) * p; cx.shadowColor = z.couleur; cx.shadowBlur = 18 + 22 * pouls; cx.stroke(z.p); cx.restore();
        cx.save(); cx.strokeStyle = "rgba(255,255,255,.75)"; cx.lineWidth = 2.2 / s; cx.globalAlpha = 0.7 * p;   // pointillés qui défilent
        cx.setLineDash([14 / s, 18 / s]); cx.lineDashOffset = -t * 60 / s; cx.stroke(z.p); cx.restore();
        cx.save(); cx.clip(z.p); cx.setTransform(1, 0, 0, 1, 0, 0);   // (12/12) reflet de lumière qui balaie le territoire
        const u = ((t * 0.32) % 1.4) - 0.2, bx = u * (W + 600) - 300, g = cx.createLinearGradient(bx - 140, 0, bx + 140, 0);
        g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(0.5, `rgba(255,255,255,${0.16 * p * aplat})`); g.addColorStop(1, "rgba(255,255,255,0)");
        cx.fillStyle = g; cx.fillRect(0, 0, W, H); cx.restore(); cx.setTransform(s, 0, 0, s, ox, oy);
      }
      cx.strokeStyle = z.couleur; cx.lineWidth = 3.5 / s; cx.globalAlpha = p; cx.stroke(z.p); cx.globalAlpha = 1;
    }
    }                                        // fin des cartes à plat
    // courbes d'intensité ressentie : de la plus faible (loin) à la plus forte (près de l'épicentre), qui s'allument une à une
    for (const c of contours) {
      const p = ease.sortie(prog(t, c.a, 0.7)); if (p <= 0) continue;
      cx.save(); cx.strokeStyle = c.c; cx.globalAlpha = 0.9 * p; cx.shadowColor = c.c; cx.shadowBlur = 18;
      cx.lineWidth = (3 + c.v * 0.6) / s;
      for (const l of c.p) { cx.beginPath(); l.forEach((q, i) => i ? cx.lineTo(q[0], q[1]) : cx.moveTo(q[0], q[1])); cx.stroke(); }
      cx.restore();
    }
    if (epi) {                               // l'épicentre : des ondes qui partent de lui, sans fin
      const [ex, ey] = epi, unite = 1 / s, v = borne(prog(t, 0.8, 0.5));
      cx.save();
      for (let k = 0; k < 3; k++) {
        const ph = ((t * 0.55 + k / 3) % 1), r = (12 + ph * 160) * unite;
        cx.strokeStyle = `rgba(255,80,60,${(1 - ph) * 0.85 * v})`; cx.lineWidth = 5 * unite;
        cx.beginPath(); cx.arc(ex, ey, r, 0, 7); cx.stroke();
      }
      cx.fillStyle = `rgba(255,70,50,${v})`; cx.shadowColor = "#ff3b2f"; cx.shadowBlur = 25;
      cx.beginPath(); cx.arc(ex, ey, 11 * unite, 0, 7); cx.fill(); cx.restore();
    }
    if (foyers.length) {                     // foyers de feu vus par satellite : ils apparaissent dans l'ordre où ils ont été vus
      cx.save(); cx.globalCompositeOperation = "lighter";
      for (const f of foyers) {
        const p = ease.sortie(prog(t, f.a, 0.35)); if (p <= 0) continue;
        const r = (6 + 5 * f.r) / s * (0.85 + 0.15 * Math.sin(t * 5 + f.a * 9));
        const g = cx.createRadialGradient(f.xy[0], f.xy[1], 0, f.xy[0], f.xy[1], r);
        g.addColorStop(0, `rgba(255,230,120,${0.95 * p})`); g.addColorStop(0.4, `rgba(255,110,20,${0.75 * p})`); g.addColorStop(1, "rgba(255,60,0,0)");
        cx.fillStyle = g; cx.beginPath(); cx.arc(f.xy[0], f.xy[1], r, 0, 7); cx.fill();
      }
      cx.restore();
    }
    const visibles = borne(prog(t, 0.6, 1));
    for (const tc of taches) {               // taches qui « respirent » (comme une image radar)
      const r = tc.r * (b[2] - b[0]) / 5 * (1 + 0.15 * Math.sin(t * 1.6 + tc.ph));   // rayon en coordonnées « monde »
      const g = cx.createRadialGradient(tc.x, tc.y, 0, tc.x, tc.y, r);
      g.addColorStop(0, `rgba(255,120,40,${0.6 * visibles})`); g.addColorStop(1, "rgba(255,120,40,0)");
      cx.fillStyle = g; cx.beginPath(); cx.arc(tc.x, tc.y, r, 0, 7); cx.fill();
    }
    if (lignes.length) {                     // voies romaines : fil doré qui s'allume du centre vers les bords
      const q = ease.douce(prog(t, 0.4, 1.4));
      if (q > 0) {
        cx.save(); cx.lineCap = "round";
        const s_ = s; if (espace) { cx.setTransform(1, 0, 0, 1, 0, 0); s = 1; }   // (22/12) vue de l'espace : tracés projetés
        for (const l of lignes) {
          cx.strokeStyle = l.p === 3 ? `rgba(170,220,255,${0.5 * q})` : l.p === 1 ? `rgba(255,214,90,${0.85 * q})` : `rgba(255,214,90,${0.45 * q})`;
          cx.lineWidth = (l.p === 1 ? 2.6 : 1.4) / s;
          cx.setLineDash(l.p === 3 ? [6 / s, 6 / s] : []);   // (18/12) lignes de navigation romaines (ORBIS) en pointillés bleus
          cx.beginPath(); l.pts.forEach((q0, i) => { const pt = espace ? proj(q0) : q0; i ? cx.lineTo(pt[0], pt[1]) : cx.moveTo(pt[0], pt[1]); }); cx.stroke();
        }
        s = s_;
        cx.restore();
      }
    }
    // flèche (perturbation, trajet…) dessinée petit à petit
    // (18/12, demande de l'auteur) VRAI TRAJET d'une campagne : les batailles réelles (Wikidata) reliées dans l'ordre
    // des dates ; la ligne avance de bataille en bataille, chaque arrêt s'allume (⚔️ + année) quand l'armée l'atteint
    if (sc.campagne?.pts?.length >= 2) {
      const cp = sc.campagne, p = ease.douce(prog(t, cp.a ?? 0.6, cp.duree ?? 4));
      if (p > 0) {
        cx.save(); cx.setTransform(1, 0, 0, 1, 0, 0);
        const P = cp.pts.map(q => proj(merc(q.lon, q.lat)));
        const L = [0]; for (let i = 1; i < P.length; i++) L.push(L[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
        const tot = L[L.length - 1] || 1, cible = p * tot;
        const surLigne = d => { let i = 1; while (i < L.length - 1 && L[i] < d) i++;
          const u = (d - L[i - 1]) / Math.max(1e-6, L[i] - L[i - 1]); return [P[i - 1][0] + (P[i][0] - P[i - 1][0]) * u, P[i - 1][1] + (P[i][1] - P[i - 1][1]) * u, i]; };
        const [hx, hy, iTete] = surLigne(cible);
        cx.lineCap = "round"; cx.lineJoin = "round";
        cx.strokeStyle = "rgba(0,0,0,.6)"; cx.lineWidth = 20; cx.beginPath(); cx.moveTo(P[0][0], P[0][1]);
        for (let i = 1; i < iTete; i++) cx.lineTo(P[i][0], P[i][1]); cx.lineTo(hx, hy); cx.stroke();
        cx.strokeStyle = "#ff4a3a"; cx.lineWidth = 12; cx.setLineDash([26, 14]); cx.lineDashOffset = -t * 90; cx.stroke(); cx.setLineDash([]);
        const an = a => a < 0 ? `${-a} av. J.-C.` : String(a);
        cx.textAlign = "center"; cx.textBaseline = "middle";
        const ecrits = [];                     // années écrites : jamais deux fois la même, jamais l'une sur l'autre
        cp.pts.forEach((q, i) => {
          if (L[i] > cible + 0.5) return;
          const age = (cible - L[i]) / tot * (cp.duree ?? 4), k = ease.sortie(borne(age * 3)), [x, y] = P[i];
          if (age < 0.5) { const g = cx.createRadialGradient(x, y, 0, x, y, 140);
            g.addColorStop(0, `rgba(255,235,190,${0.7 * (1 - age * 2)})`); g.addColorStop(1, "rgba(255,90,40,0)"); cx.fillStyle = g; cx.fillRect(x - 140, y - 140, 280, 280); }
          cx.globalAlpha = k; cx.fillStyle = "#fff"; cx.shadowColor = "#000"; cx.shadowBlur = 10;
          cx.font = "58px 'Noto Color Emoji'"; cx.fillText("⚔️", x, y - 6);
          const lx = Math.min(870, Math.max(150, x)), ly = y + 46, txt = an(q.annee);
          if (!ecrits.some(e => e.txt === txt || (Math.abs(e.x - lx) < 150 && Math.abs(e.y - ly) < 40))) {
            ecrits.push({ x: lx, y: ly, txt }); cx.font = "800 30px Poppins, sans-serif"; cx.fillText(txt, lx, ly);
          }
          cx.globalAlpha = 1; cx.shadowBlur = 0;
        });
        if (p < 0.999) {                       // l'armée en marche au bout de la ligne
          const [qx] = surLigne(Math.max(0, cible - 8)), vers = hx >= qx;
          cx.save(); cx.fillStyle = "#fff"; cx.shadowColor = "#000"; cx.shadowBlur = 8; cx.font = "56px 'Noto Color Emoji'";
          cx.translate(hx, hy - 30 + 4 * Math.sin(t * 14)); if (vers && !cp.moderne) cx.scale(-1, 1); cx.fillText(cp.moderne ? "🪖" : "🐎", 0, 0); cx.restore();
        }
        cx.restore();
      }
    }
    // (18/12, ORBIS) un VOYAGE romain : le chemin le plus rapide (route, mer, fleuve), ⛵ sur l'eau, 🐎 sur la route,
    // et sa vraie durée à l'arrivée (« ≈ 21 JOURS »)
    if (sc.voyage?.pts?.length >= 2) {
      const vg = sc.voyage, p = ease.douce(prog(t, vg.a ?? 0.6, vg.duree ?? 4));
      if (p > 0) {
        cx.save(); cx.setTransform(1, 0, 0, 1, 0, 0);
        const P = vg.pts.map(([lo, la]) => proj(merc(lo, la)));
        const L = [0]; for (let i = 1; i < P.length; i++) L.push(L[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
        const tot = L[L.length - 1] || 1, cible = p * tot;
        let i = 1; while (i < L.length - 1 && L[i] < cible) i++;
        const u = (cible - L[i - 1]) / Math.max(1e-6, L[i] - L[i - 1]);
        const hx = P[i - 1][0] + (P[i][0] - P[i - 1][0]) * u, hy = P[i - 1][1] + (P[i][1] - P[i - 1][1]) * u;
        cx.lineCap = "round"; cx.lineJoin = "round";
        cx.beginPath(); cx.moveTo(P[0][0], P[0][1]); for (let j = 1; j < i; j++) cx.lineTo(P[j][0], P[j][1]); cx.lineTo(hx, hy);
        cx.strokeStyle = "rgba(0,0,0,.55)"; cx.lineWidth = 18; cx.stroke();
        cx.strokeStyle = "#ffd84a"; cx.lineWidth = 10; cx.setLineDash([24, 12]); cx.lineDashOffset = -t * 80; cx.stroke(); cx.setLineDash([]);
        cx.fillStyle = "#fff"; cx.shadowColor = "#000"; cx.shadowBlur = 10; cx.textAlign = "center"; cx.textBaseline = "middle";
        for (const q of [P[0], ...(p > 0.999 ? [P[P.length - 1]] : [])]) { cx.beginPath(); cx.arc(q[0], q[1], 12, 0, 7); cx.fill(); }
        if (p < 0.999) {
          const typ = (vg.types || [])[i - 1] || "route", ic = typ === "route" ? "🐎" : "⛵";
          cx.save(); cx.font = "58px 'Noto Color Emoji'"; cx.translate(hx, hy - 30 + 3 * Math.sin(t * 9));
          if (ic === "🐎" && P[i][0] > P[i - 1][0]) cx.scale(-1, 1); cx.fillText(ic, 0, 0); cx.restore();
        } else if (vg.jours) {
          const [ex, ey] = P[P.length - 1], k = ease.sortie(borne((t - (vg.a ?? 0.6) - (vg.duree ?? 4)) * 3));
          const j = vg.jours >= 2 ? Math.round(vg.jours) : vg.jours, txt = `≈ ${String(j).replace(".", ",")} JOUR${j >= 2 ? "S" : ""}`;
          cx.globalAlpha = k; cx.font = "900 44px Poppins, sans-serif";
          const lx = Math.min(870 - cx.measureText(txt).width / 2, Math.max(150 + cx.measureText(txt).width / 2, ex)), ly = ey - 60;
          cx.fillStyle = "rgba(0,0,0,.6)"; const w = cx.measureText(txt).width + 36; cx.fillRect(lx - w / 2, ly - 32, w, 64);
          cx.fillStyle = "#ffd84a"; cx.fillText(txt, lx, ly); cx.globalAlpha = 1;
        }
        cx.restore();
      }
    }
    for (const f of sc.fleches || []) {
      const p = ease.douce(prog(t, f.a ?? 0.8, f.duree ?? 1.6)); if (p <= 0) continue;
      const A = merc(f.de[1], f.de[0]), B = merc(f.vers[1], f.vers[0]);
      const C = [(A[0] + B[0]) / 2 - (B[1] - A[1]) * 0.25, (A[1] + B[1]) / 2 + (B[0] - A[0]) * 0.25];
      cx.save(); cx.setTransform(1, 0, 0, 1, 0, 0);
      const [a, c, bb2] = [proj(A), proj(C), proj(B)];
      cx.strokeStyle = couleur(f.couleur || "jaune"); cx.lineWidth = 10; cx.lineCap = "round"; cx.shadowColor = "#000"; cx.shadowBlur = 12;
      cx.beginPath(); const n = 40;
      for (let i = 0; i <= n * p; i++) { const u = i / n, x = (1 - u) ** 2 * a[0] + 2 * (1 - u) * u * c[0] + u * u * bb2[0], y = (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * c[1] + u * u * bb2[1]; i ? cx.lineTo(x, y) : cx.moveTo(x, y); }
      cx.stroke();
      if (sc.histoire && p > 0.05) {          // (12/12) pointe de flèche + traits clairs qui coulent le long de la flèche
        const pt = u => [(1 - u) ** 2 * a[0] + 2 * (1 - u) * u * c[0] + u * u * bb2[0], (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * c[1] + u * u * bb2[1]];
        const [hx, hy] = pt(p), [qx, qy] = pt(Math.max(0, p - 0.03)), ang = Math.atan2(hy - qy, hx - qx);
        cx.save(); cx.fillStyle = couleur(f.couleur || "jaune"); cx.translate(hx, hy); cx.rotate(ang);
        cx.beginPath(); cx.moveTo(26, 0); cx.lineTo(-14, -20); cx.lineTo(-14, 20); cx.closePath(); cx.fill(); cx.restore();
        cx.save(); cx.strokeStyle = "rgba(255,255,255,.85)"; cx.lineWidth = 4; cx.shadowBlur = 0; cx.setLineDash([16, 34]); cx.lineDashOffset = -t * 160;
        cx.beginPath(); for (let i = 0; i <= n * p; i++) { const [x, y] = pt(i / n); i ? cx.lineTo(x, y) : cx.moveTo(x, y); } cx.stroke(); cx.restore();
        if (f._bloc) {                       // bloc d'unité au départ de la flèche (cartes militaires)
          const b = f._bloc, k = ease.sortie(borne(p * 4));
          cx.save(); cx.globalAlpha = k; cx.shadowBlur = 10; cx.drawImage(b, a[0] - b.width / 2, a[1] - b.height / 2 - 30 * (1 - k)); cx.restore();
        }
        if (f.cavalier) for (const d of [0.09, 0.17]) {   // deux cavaliers de plus derrière le premier : une armée en marche
          const u = p - d; if (u <= 0.02 || p >= 0.999) continue;
          const [x, y] = pt(u); cx.save(); cx.fillStyle = "#fff"; cx.font = "40px 'Noto Color Emoji'"; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.globalAlpha = 0.85;
          cx.translate(x, y - 20 + 4 * Math.sin(t * 14 + d * 40)); if (bb2[0] > a[0]) cx.scale(-1, 1); cx.fillText("🐎", 0, 0); cx.restore();
        }
      }
      if (f.cavalier && p > 0.02 && p < 0.999) {   // (12/12, n° 14) un cavalier avance au bout de la flèche
        const u = p, x = (1 - u) ** 2 * a[0] + 2 * (1 - u) * u * c[0] + u * u * bb2[0], y = (1 - u) ** 2 * a[1] + 2 * (1 - u) * u * c[1] + u * u * bb2[1];
        cx.shadowBlur = 8; cx.font = "54px 'Noto Color Emoji'"; cx.textAlign = "center"; cx.textBaseline = "middle";
        cx.save(); cx.translate(x, y - 26 + 4 * Math.sin(t * 14)); if (bb2[0] > a[0]) cx.scale(-1, 1); cx.fillText("🐎", 0, 0); cx.restore();
      }
      cx.restore();
    }
    cx.setTransform(1, 0, 0, 1, 0, 0);
    if (sc.effet === "pluie" || sc.effet === "orage" || sc.effet === "neige") {   // pluie / neige par-dessus la carte
      cx.strokeStyle = "rgba(170,200,255,.35)"; cx.fillStyle = "rgba(255,255,255,.8)"; cx.lineWidth = 2.2;
      for (const g of gouttes) {
        const y = (g.y + t * (sc.effet === "neige" ? 90 : 1500) * g.v) % H, x = (g.x + (sc.effet === "neige" ? Math.sin(t + g.y) * 20 : -y * 0.12)) % W;
        if (sc.effet === "neige") { cx.beginPath(); cx.arc(x, y, 3 + g.v * 2, 0, 7); cx.fill(); }
        else { cx.beginPath(); cx.moveTo(x, y); cx.lineTo(x - g.l * 0.12, y + g.l); cx.stroke(); }
      }
      if (sc.effet === "orage") { const e = Math.max(0, Math.sin(t * 2.3) - 0.97) * 30; if (e > 0) { cx.fillStyle = `rgba(255,255,255,${e * 0.4})`; cx.fillRect(0, 0, W, H); } }
    }
    // (12/12) étiquettes qui ne se chevauchent jamais : posées dans l'ordre, poussées vers le bas si la place est prise
    if (sc.parchemin) {                      // bords bruns du vieux papier
      cx.save(); cx.setTransform(1, 0, 0, 1, 0, 0);
      const v = cx.createRadialGradient(W / 2, H / 2, H * 0.3, W / 2, H / 2, H * 0.75);
      v.addColorStop(0, "rgba(120,80,30,0)"); v.addColorStop(1, "rgba(80,50,20,.55)");
      cx.fillStyle = v; cx.fillRect(0, 0, W, H); cx.restore();
    }
    if (sc.histoire) {                       // (12/12, « pas assez vivant ») ondes, éclairs de bataille, poussière, reflet
      // (12/12, l'auteur : « bien plus d'éléments vivants ») des cavaliers chevauchent DANS chaque territoire (3 au plus par
      // territoire, trajets fixes : même image à chaque rendu), un petit nuage de poussière derrière eux
      cx.save(); cx.setTransform(s, 0, 0, s, ox, oy);
      const montures = [];
      if (!espace) allumes.slice(0, 4).forEach((z, zi) => {
        const p = ease.sortie(prog(t, (z.a ?? 0.2) + 0.4, 0.6)); if (p <= 0) return;
        const bb = boite(z.etapes?.length ? z.g : z.g), cxw = (bb[0] + bb[2]) / 2, cyw = (bb[1] + bb[3]) / 2;
        for (let k = 0; k < 3; k++) {
          const ph = zi * 2.1 + k * 2.4;
          const wx = cxw + (bb[2] - bb[0]) * 0.32 * Math.sin(t * 0.33 + ph), wy = cyw + (bb[3] - bb[1]) * 0.28 * Math.sin(t * 0.25 + ph * 1.7);
          const [sx, sy] = proj([wx, wy]);
          if (!cx.isPointInPath(z.p, sx, sy)) continue;
          montures.push({ sx, sy, dir: Math.cos(t * 0.33 + ph) >= 0 ? 1 : -1, p, ph });
        }
      });
      cx.restore();
      for (const m of montures) {
        for (let d = 1; d <= 4; d++) {        // poussière soulevée
          cx.fillStyle = `rgba(230,200,150,${0.16 * m.p * (1 - d / 5)})`;
          cx.beginPath(); cx.arc(m.sx - m.dir * d * 13, m.sy + 6 - d * 1.5, 5 + d * 3, 0, 7); cx.fill();
        }
        cx.save(); cx.globalAlpha = m.p; cx.fillStyle = "#fff"; cx.font = "38px 'Noto Color Emoji'"; cx.textAlign = "center"; cx.textBaseline = "middle";
        cx.shadowColor = "#000"; cx.shadowBlur = 6; cx.translate(m.sx, m.sy + 3 * Math.sin(t * 13 + m.ph * 5));
        if (m.dir > 0) cx.scale(-1, 1); cx.fillText((sc.annee ?? 0) < 1870 ? "🐎" : "🪖", 0, 0); cx.restore();   // armée de l'époque
      }
      for (const p of points) {              // bataille : flammes qui dansent et fumée qui monte, tant que la carte reste
        if (!p.bataille || t < (p.a ?? 1)) continue;
        const [x, y] = proj(p.xy), age = t - (p.a ?? 1);
        for (let k = 0; k < 7; k++) {
          const u = ((age * 0.45 + k / 7) % 1), r = 10 + u * 46;
          cx.fillStyle = `rgba(55,50,50,${0.6 * (1 - u) * borne(age / 0.4)})`;
          cx.beginPath(); cx.arc(x + Math.sin(k * 2.7 + age) * 10 + u * 26, y - 22 - u * 150, r, 0, 7); cx.fill();
        }
        const f = 1 + 0.12 * Math.sin(age * 17) + 0.08 * Math.sin(age * 29);
        cx.save(); cx.fillStyle = "#fff"; cx.font = "64px 'Noto Color Emoji'"; cx.textAlign = "center"; cx.textBaseline = "alphabetic";
        cx.translate(x, y - 8); cx.scale(f, 2 - f); cx.globalAlpha = borne(age / 0.3); cx.fillText("🔥", 0, 0); cx.restore();
      }
      if (!espace) for (let k = 0; k < 5; k++) {   // nuages qui passent au-dessus de la carte, avec leur ombre au sol
        const x = ((k * 397 + t * (22 + k * 6)) % (W + 700)) - 350, y = 360 + ((k * 263) % 900);
        const g = cx.createRadialGradient(x + 30, y + 40, 0, x + 30, y + 40, 220);
        g.addColorStop(0, "rgba(0,0,0,.16)"); g.addColorStop(1, "rgba(0,0,0,0)"); cx.fillStyle = g; cx.fillRect(x - 200, y - 180, 460, 460);
        const n = cx.createRadialGradient(x, y, 0, x, y, 200);
        n.addColorStop(0, "rgba(255,255,255,.13)"); n.addColorStop(1, "rgba(255,255,255,0)"); cx.fillStyle = n; cx.fillRect(x - 220, y - 220, 440, 440);
      }
      for (const p of points) {
        const a0 = p.a ?? 1; if (t < a0) continue;
        const [x, y] = proj(p.xy), coul = p.bataille ? "255,70,50" : "255,214,0";
        for (let k = 0; k < 2; k++) {
          const ph = ((t - a0) * 0.8 + k / 2) % 1;
          cx.strokeStyle = `rgba(${coul},${0.8 * (1 - ph)})`; cx.lineWidth = 4; cx.beginPath(); cx.arc(x, y, 10 + ph * 70, 0, 7); cx.stroke();
        }
        if (p.bataille && t - a0 < 0.5) {   // éclair blanc au moment de la bataille
          const u = (t - a0) / 0.5, g = cx.createRadialGradient(x, y, 0, x, y, 260);
          g.addColorStop(0, `rgba(255,240,200,${0.8 * (1 - u)})`); g.addColorStop(1, "rgba(255,120,40,0)");
          cx.fillStyle = g; cx.fillRect(x - 260, y - 260, 520, 520);
        }
      }
      cx.save(); cx.globalCompositeOperation = "lighter";
      for (let i = 0; i < 70; i++) {         // poussière dorée qui monte lentement (positions fixes : même image à chaque rendu)
        const px = (i * 467.3) % W, vit = 18 + (i * 37) % 40, py = H - ((i * 811.7 + t * vit) % H);
        const al = 0.12 + 0.18 * (0.5 + 0.5 * Math.sin(t * 1.7 + i));
        cx.fillStyle = `rgba(255,214,120,${al})`; cx.beginPath(); cx.arc(px + Math.sin(t * 0.8 + i) * 14, py, 1.5 + (i % 4), 0, 7); cx.fill();
      }
      cx.restore();
      if (t < 1.1) {                         // reflet de lumière qui traverse la carte à chaque nouvelle carte
        const u = ease.douce(prog(t, 0.05, 1)), x = -300 + u * (W + 600);
        const g = cx.createLinearGradient(x - 160, 0, x + 160, 0);
        g.addColorStop(0, "rgba(255,255,255,0)"); g.addColorStop(0.5, "rgba(255,255,255,.16)"); g.addColorStop(1, "rgba(255,255,255,0)");
        cx.save(); cx.translate(x, H / 2); cx.rotate(0.3); cx.translate(-x, -H / 2); cx.fillStyle = g; cx.fillRect(x - 160, -400, 320, H + 800); cx.restore();
      }
    }
    if (sc.histoire) {                       // (18/12) scène historique symbolique + flash / voile dramatique du réalisateur
      dessinerEvenement(cx, sc.evenement, t, proj, merc, ZONE);
      finitionCinema(cx, sc, t, M);
    }
    if (sc.histoire && !espace) {            // (12/12, n° 17) finition : vignettage doux + grain de pellicule très léger
      const v = cx.createRadialGradient(W / 2, H * 0.45, H * 0.28, W / 2, H * 0.45, H * 0.72);
      v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.42)");
      cx.fillStyle = v; cx.fillRect(0, 0, W, H);
      if (GRAIN) { cx.save(); cx.globalAlpha = 0.07; const d = Math.floor(t * 24) % 8; cx.fillStyle = GRAIN; cx.translate(d * 37, d * 53); cx.fillRect(-400, -400, W + 800, H + 800); cx.restore(); }
    }
    if (compteur) {
      const k = ease.sortie(prog(t, sc.compteur.a ?? 0.6, 1.6)), v = (sc.compteur.valeur || 0) * k;
      compteur.querySelector("b").textContent = v >= 1e6 ? `${(Math.round(v / 1e5) / 10).toString().replace(".", ",")} million${v >= 2e6 ? "s" : ""}` : Math.round(v).toLocaleString("fr-FR");
      apparition(compteur, t, sc.compteur.a ?? 0.6);
    }
    if (tableau) {                           // Ken Burns : lent zoom et glissement, à vitesse fixe
      const tb = sc.tableau, a0 = tb.a ?? 0.5, d0 = tb.duree ?? 4, u = Math.max(0, t - a0);
      tableau.style.opacity = String(Math.min(prog(t, a0, 0.4), 1 - prog(t, a0 + d0 + 0.3, 0.4)));
      tableau.style.transform = `translateY(${mix(30, 0, ease.sortie(prog(t, a0, 0.5)))}px) rotate(-1.5deg)`;
      tableau.querySelector("img").style.transform = `scale(${1.04 + 0.12 * Math.min(1, u / 6)}) translateX(${-12 * Math.min(1, u / 6)}px)`;
    }
    if (portrait) {
      apparition(portrait, t, sc.portrait.a ?? 0.5);
      // (16/12, Rome) le portrait s'efface à la fin de la phrase de la personne
      if (sc.portrait.z != null && t >= sc.portrait.z) portrait.style.opacity = String(+portrait.style.opacity * (1 - prog(t, sc.portrait.z, 0.4)));
    }
    const poses = [];
    const interdits = [portrait, compteur, tableau].filter(Boolean).map(b => {
      const x0 = b.offsetLeft || 0, y0 = b.offsetTop || 0;
      return { x0, y0, x1: x0 + (b.offsetWidth || 230), y1: y0 + (b.offsetHeight || 280) };
    });
    const placer = (e, x, y) => {
      const l = Math.max(120, e.offsetWidth || (e.textContent || "").length * 24), h = 54;
      // (12/12, contrôle des boîtes de texte) jamais hors de l'écran ni sous les boutons de TikTok (à droite, x > 907)
      // (15/12, Rome : « PARTHES, RIVAUX », « bataille d'Actium » sous les boutons : la carte inclinée est agrandie de
      // 16 % autour du centre APRÈS ce calcul → la borne est ramenée d'autant : bord droit ≤ 890 une fois agrandi)
      const k = sc.inclinaison ? 1.16 : 1;
      const xMin = Math.round(540 - (540 - 60) / k), xMax = Math.round(540 + (890 - 540) / k);
      x = Math.max(xMin, Math.min(x, xMax - l + 14)); y = Math.max(ZONE.haut + 40, Math.min(y, 1240));
      for (let essai = 0; essai < 12; essai++) {
        const gene = poses.find(q => Math.abs(q.y - y) < h && x < q.x + q.l && q.x < x + l);
        if (!gene) break;
        y = gene.y + h;
      }
      // (16/12, Rome : « Rome » posé sur le nom « TRAJAN » du portrait, « FORTIFICATIONS » sur « HADRIEN ») : jamais sur le
      // portrait ni sur le compteur ; leurs boîtes (écran) sont ramenées dans le repère de la carte agrandie de k
      for (const b of interdits) {
        const bx0 = 540 + (b.x0 - 540) / k, bx1 = 540 + (b.x1 - 540) / k, by0 = 960 + (b.y0 - 960) / k, by1 = 960 + (b.y1 - 960) / k;
        if (x < bx1 + 10 && bx0 - 10 < x + l && y + h / 2 > by0 - 6 && y - h / 2 < by1 + 6) {
          if (bx0 - 16 - l >= xMin) x = bx0 - 16 - l; else y = by1 + h / 2 + 8;
        }
      }
      poses.push({ x, y, l });
      e.style.left = x + "px"; e.style.top = y + "px";
    };
    // (18/12, vidéo d'essai des Mongols : « PÉKIN » de la scène historique ET « Pékin » du repère) : pendant la scène, le
    // repère du même nom se tait (un nom n'est jamais écrit deux fois)
    const nomPlat = s => String(s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
    const ev = sc.evenement, evNom = ev && nomPlat(ev.ville), evActif = ev && t >= (ev.a ?? 0.4) - 0.2 && t <= (ev.a ?? 0.4) + (ev.duree ?? 3.5) + 0.7;
    points.forEach((p, i) => { const [x, y] = proj(p.xy); const e = reperes[i]; placer(e, x, y); e.dataset.base = "translate(-14px,-50%)"; apparition(e, t, p.a ?? 1 + i * 0.35);
      if (evActif && evNom && nomPlat(p.nom) === evNom) e.style.opacity = "0"; });
    etiqs.forEach(e => { const [x, y] = proj(e._xy); placer(e, x, y); e.dataset.base = "translate(-14px,-50%)"; apparition(e, t, (e._a ?? 0.3) + 0.4); });
  };
  if (!plan) return dessinCarte;
  const p0 = points[0], zFin = sc.zoom_plan ?? 15.6, zDebut = sc.plan_direct ? zFin - 1.6 : 11.2;
  return async (t, duree) => {
    const fondu = borne(prog(t, bascule, 0.6));
    if (fondu < 1) dessinCarte(t, duree);                    // la plongée satellite, tant que le plan n'a pas tout recouvert
    if (t < bascule - 0.001) { couchePlan.style.opacity = 0; return; }
    const u = t - bascule, k = ease.douce(prog(u, 0, 3.2));
    await plan.vue({ centre: [p0.lon, p0.lat], zoom: mix(zDebut, zFin, k) + 0.25 * prog(u, 0, Math.max(duree - bascule, 1)),
      pitch: mix(0, sc.inclinaison ?? 55, ease.douce(prog(u, 0.4, 2.8))), bearing: (sc.rotation ?? 18) * prog(u, 0, Math.max(duree - bascule, 1)),
      padding: { top: 0, bottom: 260, left: 0, right: 0 } });
    couchePlan.style.opacity = fondu; creditPlan.style.opacity = fondu * 0.9;
    const [x, y] = plan.projeter([p0.lon, p0.lat]), e = reperes[0];
    e.style.left = x + "px"; e.style.top = y + "px"; e.dataset.base = "translate(-14px,-50%)";
    if (fondu >= 1) apparition(e, t, Math.max(bascule + 0.5, p0.a ?? 1));
  };
};

// voile sombre et doux derrière un encadré : on lit le chiffre, et le décor continue de bouger derrière
function voile(cx, y, t) {
  if (cx._fait === y) return;                // dessiné une fois : il ne change pas (rien à recalculer à chaque image)
  cx._fait = y; cx.clearRect(0, 0, W, H);
  cx.fillStyle = "rgba(5,9,20,.30)"; cx.fillRect(0, 0, W, H);          // le décor s'assombrit un peu…
  const g = cx.createRadialGradient(W / 2, y, 60, W / 2, y, 620); g.addColorStop(0, "rgba(5,9,20,.55)"); g.addColorStop(1, "rgba(5,9,20,0)");
  cx.fillStyle = g; cx.fillRect(0, 0, W, H);                             // …et davantage derrière l'encadré
}

// ---- CHIFFRE : un gros nombre qui défile, son unité, une phrase
TYPES.chiffre = async (sc, couche) => {
  const bloc = el("div", "chiffre", couche); bloc.style.top = (sc.y ?? 620) + "px";
  const ligne = el("div", "", bloc); const v = el("span", "valeur", ligne); el("span", "unite", ligne, echapper(sc.unite || ""));
  const tx = el("div", "texte", bloc, marques(sc.texte || ""));
  if (sc.emoji) { const e = el("div", "emoji", bloc, echapper(sc.emoji)); e.style.cssText = "font-size:150px;line-height:1;margin-bottom:10px"; bloc.prepend(e); }
  const brut = String(sc.valeur ?? ""), num = parseFloat(brut.replace(/\s/g, "").replace(",", "."));
  const decimales = (brut.split(/[.,]/)[1] || "").length, prefixe = brut.match(/^[^\d−-]*/)[0];
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; couche.prepend(cv); const cx = cv.getContext("2d");
  return (t, duree) => {
    const p = ease.sortie(prog(t, 0.1, sc.compte ?? 1.1));
    const val = isNaN(num) ? brut : prefixe + (num * p).toLocaleString("fr-FR", { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
    v.textContent = val.replace(/^-/, "−");
    if (isNaN(num)) v.style.fontSize = (brut.length > 9 ? 104 : brut.length > 5 ? 140 : 190) + "px";   // mot-clé géant
    bloc.style.transform = `scale(${mix(0.82, 1, ease.ressort(prog(t, 0, 0.5))) * (1 + 0.04 * prog(t, 0, duree))})`;
    bloc.style.opacity = borne(prog(t, 0, 0.25));
    apparition(tx, t, 0.6, { echelle: false });
    voile(cx, (sc.y ?? 620) + 130, t);
  };
};

// ---- FRISE : les étapes s'allument l'une après l'autre
TYPES.frise = async (sc, couche) => {
  const f = el("div", "frise", couche); f.style.top = (sc.y ?? 480) + "px";
  const etapes = (sc.etapes || []).map(e => { const d = el("div", "etape", f); el("div", "heure", d, echapper(e.heure || "")); el("div", "quoi", d, marques(e.texte || "")); return d; });
  return (t, duree) => etapes.forEach((e, i) => apparition(e, t, (sc.etapes[i].a ?? (0.3 + i * Math.max(0.6, (duree - 1) / etapes.length))), { echelle: false }));
};

// ---- CITATION et QUESTION FINALE : carte blanche / jaune
TYPES.citation = async (sc, couche) => {
  const c = el("div", "carte-texte", couche, `<div class="gros">« ${marques(sc.texte)} »</div>${sc.auteur ? `<div class="petit">— ${echapper(sc.auteur)}</div>` : ""}`);
  c.style.top = (sc.y ?? 600) + "px";
  return (t, duree) => { apparition(c, t, 0.15); c.style.rotate = `${-1.5 + 1.5 * ease.sortie(prog(t, 0, 0.6))}deg`; };
};
TYPES.question = async (sc, couche) => {
  // (06/12, Fort Hood : « Et toi ? » en titre puis « Et toi, que penses-tu… ») : jamais deux fois « Et toi »
  const qTexte = sansEtToi(sc.texte, sc.titre);
  const c = el("div", "carte-texte question", couche, `<div class="titre">${echapper(sc.titre || "Et toi ?")}</div><div class="gros" style="margin-top:22px">${marques(qTexte)}</div><div class="petit" style="color:#333">${echapper(sc.petit || "Dis-le en commentaire 👇")}</div><div class="abonne">＋ ABONNE-TOI POUR LA SUITE</div>`);
  c.style.top = (sc.y ?? 560) + "px";
  return t => { apparition(c, t, 0.1); c.style.scale = String(1 + 0.025 * Math.sin(t * 2.2)); };
};

// ---- PHOTO libre (portrait Wikipédia…) : lent zoom, cadre arrondi, crédit
TYPES.photo = async (sc, couche) => {
  const img = new Image(); img.src = sc.fichier; await img.decode().catch(() => {});
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const cr = el("div", "credit", couche, echapper(sc.credit || "")); cr.style.top = (ZONE.bas - 10) + "px";
  return (t, duree) => {
    cx.clearRect(0, 0, W, H);
    if (!img.naturalWidth) return;
    const bx = 90, by = ZONE.haut + 20, bw = W - 260, bh = ZONE.bas - ZONE.haut - 60;
    const k = 1.06 + 0.08 * prog(t, 0, duree), r = Math.max(bw / img.naturalWidth, bh / img.naturalHeight) * k;
    const w = img.naturalWidth * r, h = img.naturalHeight * r;
    cx.save(); cx.shadowColor = "#000a"; cx.shadowBlur = 40; cx.fillStyle = "#000"; cx.beginPath(); cx.roundRect(bx, by, bw, bh, 28); cx.fill(); cx.restore();
    cx.save(); cx.beginPath(); cx.roundRect(bx, by, bw, bh, 28); cx.clip();
    cx.drawImage(img, bx + (bw - w) / 2 - 20 * prog(t, 0, duree), by + (bh - h) / 2, w, h); cx.restore();
  };
};

// ---- PICTOGRAMME GÉANT (emoji en couleur) : il tombe, rebondit, puis flotte doucement
TYPES.icone = async (sc, couche) => {
  const b = el("div", "icone", couche); b.style.top = (sc.y ?? 520) + "px";
  const p = el("div", "picto emoji", b, echapper(sc.emoji || "📰"));
  const v = sc.valeur ? el("div", "valeur", b, marques(sc.valeur)) : null;
  const tx = sc.texte ? el("div", "texte", b, marques(sc.texte)) : null;
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; couche.prepend(cv); const cx = cv.getContext("2d");
  return (t, duree) => {
    const k = ease.ressort(prog(t, 0, 0.55));
    p.style.transform = `translateY(${(1 - k) * -260 + Math.sin(t * 2) * 10}px) rotate(${Math.sin(t * 1.3) * 4}deg) scale(${mix(0.4, 1, k)})`;
    p.style.opacity = borne(prog(t, 0, 0.2));
    if (v) apparition(v, t, 0.35, { echelle: true });
    if (tx) apparition(tx, t, 0.6, { echelle: false });
    voile(cx, (sc.y ?? 520) + 200, t);
  };
};
TYPES.mot = (sc, couche) => (sc.emoji ? TYPES.icone(sc, couche) : TYPES.chiffre(sc, couche));

// ---- FICHE « QUI EST QUI » / « LE MOT » (04/12, vidéo Nvidia : on ne savait jamais QUI étaient les gens ni ce que voulaient
// dire les mots techniques) : une carte par personne (pastille emoji, NOM en jaune, son rôle en une ligne), ou un mot et son
// explication ; elles glissent l'une après l'autre
TYPES.fiche = async (sc, couche) => {
  const bloc = el("div", "fiche", couche); bloc.style.top = (sc.y ?? 560) + "px";
  if (sc.titre) el("div", "fiche-titre", bloc, echapper(sc.titre));
  const lignes = (sc.fiches || []).slice(0, 3).map(f => {
    const l = el("div", "fiche-ligne", bloc);
    el("div", "fiche-emoji emoji", l, echapper(f.emoji || "👤"));
    const tx = el("div", "fiche-texte", l);
    el("div", "fiche-nom", tx, echapper(f.nom || "")); el("div", "fiche-qui", tx, echapper(f.qui || ""));
    return l;
  });
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; couche.prepend(cv); const cx = cv.getContext("2d");
  return (t, duree) => {
    lignes.forEach((l, i) => {
      const k = ease.sortie(prog(t, 0.15 + i * Math.max(0.5, (duree - 1) / Math.max(1, lignes.length)), 0.45));
      l.style.opacity = k; l.style.transform = `translateX(${(1 - k) * -120}px)`;
    });
    if (!sc.sans_voile) voile(cx, (sc.y ?? 560) + 120, t);   // (05/12) quelqu'un parle dans la 3D : on le laisse bien visible
  };
};

// ---- DOCUMENT OFFICIEL (décret, loi, rapport, plainte) : la feuille arrive, les lignes s'écrivent, le tampon s'abat
TYPES.document = async (sc, couche) => {
  const d = el("div", "document", couche); d.style.top = (sc.y ?? 470) + "px";
  el("div", "entete-doc", d, echapper(sc.entete || "Document officiel"));
  el("div", "titre-doc", d, marques(sc.titre || "DÉCRET"));
  const lignes = Array.from({ length: 6 }, (_, i) => { const l = el("div", "ligne-doc", d); l.style.width = (i % 3 === 2 ? 62 : 100) + "%"; return l; });
  const tampon = sc.tampon ? el("div", "tampon", d, echapper(sc.tampon)) : null;
  const tx = sc.texte ? el("div", "doc-texte", couche, marques(sc.texte)) : null; if (tx) { tx.style.position = "absolute"; tx.style.left = "60px"; tx.style.right = "140px"; tx.style.top = ((sc.y ?? 470) + 670) + "px"; }
  return (t, duree) => {
    const k = ease.sortie(prog(t, 0, 0.6));
    d.style.transform = `translateY(${(1 - k) * 500}px) rotate(${mix(-14, -3, k) + Math.sin(t * 0.8) * 0.6}deg) scale(${1 + 0.03 * prog(t, 0, duree)})`;
    d.style.opacity = borne(k * 1.5);
    lignes.forEach((l, i) => { l.style.transform = `scaleX(${ease.sortie(prog(t, 0.45 + i * 0.12, 0.35))})`; });
    if (tampon) { const s = prog(t, sc.tampon_a ?? 1.4, 0.25); tampon.style.opacity = s > 0 ? 1 : 0;
      tampon.style.transform = `rotate(-12deg) scale(${s < 1 ? mix(2.6, 1, ease.sortie(s)) : 1 + Math.max(0, 0.06 - (t - (sc.tampon_a ?? 1.4) - 0.25) * 0.2)})`; }
    if (tx) apparition(tx, t, 0.8, { echelle: false });
  };
};

// ---- CALENDRIER : la page du jour se retourne
TYPES.calendrier = async (sc, couche) => {
  const c = el("div", "calendrier", couche); c.style.top = (sc.y ?? 440) + "px";
  el("div", "mois", c, echapper(sc.mois || "")); el("div", "jour", c, echapper(sc.jour || "")); el("div", "annee", c, echapper(sc.annee || ""));
  const tx = sc.texte ? el("div", "doc-texte", couche, marques(sc.texte)) : null; if (tx) { tx.style.position = "absolute"; tx.style.left = "60px"; tx.style.right = "140px"; tx.style.top = ((sc.y ?? 500) + 560) + "px"; }
  return t => {
    const k = ease.ressort(prog(t, 0, 0.7));
    c.style.transform = `perspective(1400px) rotateX(${mix(-95, 0, k)}deg) rotate(${Math.sin(t * 0.9) * 1.2}deg)`;
    c.style.opacity = borne(prog(t, 0, 0.25));
    if (tx) apparition(tx, t, 0.7, { echelle: false });
  };
};

// ---- PERSONNAGES : « 3 sur 10 », « 1 femme sur 2 »… les personnages se colorent un par un
const PERSO = c => `<svg class="perso" viewBox="0 0 60 85"><circle cx="30" cy="16" r="14" fill="${c}"/><path d="M6 85 V52 a24 24 0 0 1 48 0 V85 Z" fill="${c}"/></svg>`;
TYPES.personnes = async (sc, couche) => {
  const total = Math.max(2, Math.min(20, +sc.total || 10)), n = Math.max(0, Math.min(total, +sc.colores || 1));
  const f = el("div", "foule", couche); f.style.top = (sc.y ?? 520) + "px";
  const persos = Array.from({ length: total }, () => { const s = el("div", "", f, PERSO("#3a4766")); return s; });
  const tx = el("div", "doc-texte", couche, marques(sc.texte || `${n} sur ${total}`)); tx.style.position = "absolute"; tx.style.left = "60px"; tx.style.right = "140px";
  const parLigne = Math.max(1, Math.floor((W - 300 + 18) / 138)), lignes = Math.ceil(total / parLigne);
  tx.style.top = ((sc.y ?? 520) + lignes * 188 + 30) + "px";            // sous la dernière rangée
  return t => {
    persos.forEach((p, i) => {
      apparition(p, t, 0.05 * i, { glisse: 40 });
      const svg = p.firstChild, on = i < n && t > 0.7 + i * 0.12;
      svg.querySelectorAll("circle,path").forEach(x => x.setAttribute("fill", on ? couleur(sc.couleur || "rouge") : "#3a4766"));
    });
    apparition(tx, t, 0.9, { echelle: false });
  };
};

// ---- COMPARAISON : barres qui poussent (ex. « 9 départements → 60 départements »)
TYPES.barres = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const max = Math.max(...(sc.barres || []).map(b => +b.valeur || 0), 1);
  return t => {
    cx.clearRect(0, 0, W, H);
    (sc.barres || []).forEach((b, i) => {
      const p = ease.sortie(prog(t, 0.3 + i * 0.5, 0.9)), y = (sc.y ?? 560) + i * 210, w = 760 * (+b.valeur / max) * p;
      cx.font = "700 40px Poppins"; cx.fillStyle = "#fff"; cx.globalAlpha = borne(p * 3); cx.fillText(b.texte || "", 100, y);
      cx.fillStyle = couleur(b.couleur || (i ? "jaune" : "gris")); cx.beginPath(); cx.roundRect(100, y + 22, Math.max(w, 8), 84, 16); cx.fill();
      cx.font = "900 64px Poppins"; cx.fillStyle = "#fff"; cx.fillText(Math.round(+b.valeur * p).toLocaleString("fr-FR") + (b.unite ? " " + b.unite : ""), 120 + Math.max(w, 8), y + 88);
      cx.globalAlpha = 1;
    });
  };
};

// ---- FOND ANIMÉ (28/11) : sujet sans lieu (découverte, appli, record en ligne) — jamais un fond figé : un dégradé aux
// couleurs de la famille qui respire, une grille en perspective qui défile, des points lumineux qui flottent
const FONDS = { science_espace: ["#071233", "#1b2f7a", "#7fb2ff"], sante: ["#06231f", "#0f5a50", "#7fe0cf"],
                techno: ["#0b0b24", "#30186b", "#b48cff"], economie: ["#0a1d12", "#185c34", "#8fe3a8"],
                record: ["#24100a", "#7a2a10", "#ffb36b"], sport: ["#0a1d12", "#11592f", "#ffd600"],
                animal: ["#14210b", "#3f6a1c", "#d8f08a"], celebrite: ["#24081d", "#7a1760", "#ff9ad8"],
                decision: ["#0b1222", "#25365e", "#ffd600"], proces: ["#160f0a", "#4a3420", "#e3c38f"] };
TYPES.fond = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const [c1, c2, c3] = FONDS[sc.famille] || ["#0b1222", "#2a1240", "#ffd600"];
  const r = (k => () => (k = (k * 16807) % 2147483647) / 2147483647)(97), points = Array.from({ length: 46 }, () => [r() * W, r() * H, 2 + r() * 5, r()]);
  return t => {
    const g = cx.createLinearGradient(0, 0, W * (0.6 + 0.2 * Math.sin(t * 0.2)), H);
    g.addColorStop(0, c1); g.addColorStop(0.55 + 0.1 * Math.sin(t * 0.3), c2); g.addColorStop(1, c1);
    cx.fillStyle = g; cx.fillRect(0, 0, W, H);
    cx.strokeStyle = c3 + "4d"; cx.lineWidth = 3;                       // grille en perspective qui avance vers nous
    const hz = H * 0.62;
    for (let k = 0; k < 14; k++) { const u = ((k + (t * 0.6) % 1) / 14) ** 2, y = hz + (H - hz) * u; cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke(); }
    for (let k = -8; k <= 8; k++) { cx.beginPath(); cx.moveTo(W / 2 + k * 40, hz); cx.lineTo(W / 2 + k * 260, H); cx.stroke(); }
    for (const [x, y, rr, ph] of points) {                              // poussière lumineuse qui flotte
      const yy = (y - t * (12 + ph * 20)) % H, a = 0.45 + 0.4 * Math.sin(t * 1.5 + ph * 9);
      cx.fillStyle = c3; cx.globalAlpha = Math.max(0, a); cx.beginPath(); cx.arc(x + Math.sin(t + ph * 6) * 14, yy < 0 ? yy + H : yy, rr, 0, 7); cx.fill();
    }
    cx.globalAlpha = 1;
  };
};

// ---- ÉCHELLE (28/11, sujets sans action à reconstituer : record, science, découverte) : deux colonnes qui montent côte à
// côte, le sujet et une référence connue (« 3 fois la tour Eiffel »), avec leur pictogramme au sommet et leur taille
TYPES.echelle = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const a = +String(sc.valeur).replace(",", ".").replace(/[^\d.]/g, "") || 1, b = +String(sc.ref_valeur).replace(",", ".").replace(/[^\d.]/g, "") || 1;
  const max = Math.max(a, b), HAUT = 600, BAS = (sc.y ?? 1260);
  const tx = sc.texte ? el("div", "jauge-texte", couche, marques(sc.texte)) : null; if (tx) tx.style.top = (BAS + 30) + "px";
  const colonnes = [{ v: a, nom: sc.nom || "", emoji: sc.emoji || "📏", unite: sc.unite || "", coul: "#ffd600", x: W / 2 - 250 },
                    { v: b, nom: sc.ref_nom || "", emoji: sc.ref_emoji || "🗼", unite: sc.unite || "", coul: "#8fa3c8", x: W / 2 + 110 }];
  return t => {
    cx.clearRect(0, 0, W, H); voile(cx, BAS - HAUT / 2, t);
    colonnes.forEach((c, i) => {
      const p = ease.sortie(prog(t, 0.2 + i * 0.6, 1.1)), h = Math.max(10, HAUT * (c.v / max) * p), x = c.x, w = 200;
      cx.globalAlpha = borne(prog(t, i * 0.6, 0.3));
      cx.fillStyle = c.coul; cx.beginPath(); cx.roundRect(x, BAS - h, w, h, [18, 18, 0, 0]); cx.fill();
      cx.font = "110px 'Noto Color Emoji'"; cx.textAlign = "center"; cx.textBaseline = "alphabetic";
      cx.fillText(c.emoji, x + w / 2, BAS - h - 18 + Math.sin(t * 2 + i) * 6);
      cx.font = "900 60px Poppins"; cx.fillStyle = "#fff"; cx.shadowColor = "#000"; cx.shadowBlur = 14;
      cx.fillText(Math.round(c.v * p).toLocaleString("fr-FR") + (c.unite ? " " + c.unite : ""), x + w / 2, Math.max(ZONE.haut + 150, BAS - h - 140));
      cx.font = "900 46px Poppins"; cx.fillStyle = i ? "#cfd8ea" : "#ffd600"; cx.fillText(auMot(c.nom.toUpperCase(), 16), x + w / 2, BAS + 58);
      cx.shadowBlur = 0; cx.globalAlpha = 1;
    });
    cx.fillStyle = "rgba(255,255,255,.35)"; cx.fillRect(110, BAS, W - 300, 4);
    if (sc.rapport && t > 1.8) {                       // « × 3 » qui apparaît entre les deux colonnes
      cx.globalAlpha = borne(prog(t, 1.8, 0.4)); cx.font = "900 92px Poppins"; cx.fillStyle = "#ff5a64"; cx.textAlign = "center";
      cx.fillText(sc.rapport, W / 2 + 30, BAS - HAUT * 0.75); cx.globalAlpha = 1;
    }
    if (tx) apparition(tx, t, 1.2, { echelle: false });
  };
};

// ---- AVANT / APRÈS (décision, loi, prix, travaux) : deux cartes, un rideau glisse de AVANT vers APRÈS
TYPES.avant_apres = async (sc, couche) => {
  const Y = sc.y ?? 520;
  const bloc = el("div", "", couche); bloc.style.cssText = `position:absolute;left:70px;right:150px;top:${Y}px;height:560px`;
  const carte = (titre, texte, fond, coul) => {
    const c = el("div", "", bloc, `<div style="font:900 46px Poppins;color:${coul};letter-spacing:.06em">${titre}</div>` +
      `<div style="font:900 78px Poppins;color:#fff;line-height:1.1;margin-top:40px">${marques(texte || "")}</div>`);
    c.style.cssText = `position:absolute;inset:0;border-radius:32px;padding:60px 60px;background:${fond};box-shadow:0 20px 60px #0009;display:flex;flex-direction:column;justify-content:center`;
    return c;
  };
  const av = carte("AVANT", sc.avant, "rgba(40,52,80,.96)", "#9fb3d9"), ap = carte("APRÈS", sc.apres, "rgba(150,20,32,.96)", "#ffd600");
  const tx = sc.texte ? el("div", "jauge-texte", couche, marques(sc.texte)) : null; if (tx) tx.style.top = (Y + 600) + "px";
  return t => {
    apparition(bloc, t, 0, { echelle: true });
    const k = ease.douce(prog(t, sc.bascule ?? 1.6, 0.9));              // le rideau découvre APRÈS de gauche à droite
    ap.style.clipPath = `inset(0 ${100 - k * 100}% 0 0 round 32px)`;
    av.style.opacity = String(1 - 0.35 * k);
    bloc.style.transform += ` rotate(${Math.sin(t * 1.4) * 0.6}deg)`;
    if (tx) apparition(tx, t, 2.4, { echelle: false });
  };
};

// ---- AVANT / APRÈS VU DE L'ESPACE (05/12) : deux vraies images Sentinel-2 (Copernicus), un rideau qui glisse de l'une à l'autre
const MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];
const dateCourte = d => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(d || ""); return m ? `${+m[3]} ${MOIS_COURTS[+m[2] - 1]}` : ""; };
TYPES.satellite = async (sc, couche) => {
  const charger = async src => { const i = new Image(); i.src = src; await i.decode().catch(() => {}); return i; };
  const [av, ap] = await Promise.all([charger(sc.avant), charger(sc.apres)]);
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const etiq = (txt, coul) => { const e = el("div", "repere", couche, echapper(txt)); e.style.cssText += `;font:900 40px Poppins;padding:10px 22px;border-radius:14px;background:${coul};color:#fff;top:${ZONE.haut + 150}px`; return e; };
  const eAv = etiq(sc.texte_avant || `AVANT · ${dateCourte(sc.date_avant)}`, "rgba(30,44,74,.92)"), eAp = etiq(sc.texte_apres || `APRÈS · ${dateCourte(sc.date_apres)}`, "rgba(200,30,40,.95)");
  eAv.style.left = "60px"; eAp.style.right = "150px";
  const cr = el("div", "credit", couche, echapper(sc.credit || "Copernicus Sentinel")); cr.style.top = (ZONE.bas - 10) + "px";
  return (t, duree) => {
    cx.clearRect(0, 0, W, H);
    if (!av.naturalWidth || !ap.naturalWidth) return;
    const z = 1.04 + 0.07 * prog(t, 0, duree);                      // zoom lent : l'image vit toujours
    const r = Math.max(W / av.naturalWidth, H / av.naturalHeight) * z, w = av.naturalWidth * r, h = av.naturalHeight * r;
    const x0 = (W - w) / 2, y0 = (H - h) / 2;
    const k = ease.douce(prog(t, Math.min(1.4, duree * 0.3), Math.min(2.2, duree * 0.4)));   // le rideau découvre APRÈS
    const xr = W * k;
    cx.globalAlpha = borne(prog(t, 0, 0.35));
    cx.drawImage(av, x0, y0, w, h);
    if (xr > 0) { cx.save(); cx.beginPath(); cx.rect(0, 0, xr, H); cx.clip(); cx.drawImage(ap, x0, y0, w, h); cx.restore(); }
    if (k > 0 && k < 1) { cx.fillStyle = "#ffd600"; cx.shadowColor = "#000"; cx.shadowBlur = 20; cx.fillRect(xr - 4, 0, 8, H); cx.shadowBlur = 0; }
    cx.globalAlpha = 1;
    eAv.style.opacity = String(borne(prog(t, 0.2, 0.4)) * (1 - k)); eAp.style.opacity = String(k);
  };
};

// ---- GLOBE D'OUVERTURE (12/12, idée n° 9 du rapport) : la Terre (Natural Earth, domaine public) tourne dans l'espace jusqu'à
// la région de l'histoire, plonge dessus, puis s'efface sur la première carte. Projection orthographique pixel par pixel
// sur Canvas 2D (pas de carte graphique) ; image = f(t) seulement (morceaux par phrase identiques).
TYPES.globe = async (sc, couche) => {
  const img = new Image(); img.src = sc.texture || "./fonds/globe.jpg"; await img.decode().catch(() => {});
  if (!img.naturalWidth) return () => {};
  const tw = img.naturalWidth, th = img.naturalHeight;
  const tc = document.createElement("canvas"); tc.width = tw; tc.height = th;
  const tcx = tc.getContext("2d"); tcx.drawImage(img, 0, 0); const tex = tcx.getImageData(0, 0, tw, th).data;
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const R0 = 300, N = 640;                                   // globe calculé sur 640 px puis agrandi (rapide, lissé)
  const pc = document.createElement("canvas"); pc.width = pc.height = N; const pcx = pc.getContext("2d"); const id = pcx.createImageData(N, N);
  const etoiles = Array.from({ length: 160 }, (_, i) => [(Math.sin(i * 91.7) * 0.5 + 0.5) * W, (Math.sin(i * 47.3 + 1) * 0.5 + 0.5) * H, 0.5 + (i % 3)]);
  const lonC = +sc.lon || 0, latC = +sc.lat || 30, D = sc.duree_globe || 2.6, rad = Math.PI / 180;
  return t => {
    const k = ease.douce(prog(t, 0, D * 0.75));
    const lon0 = lonC + 110 * (1 - k), lat0 = latC * k + 10 * (1 - k);          // tourne vers la région
    const R = R0 * (1 + 1.6 * ease.douce(prog(t, D * 0.45, D)));               // puis plonge dessus
    const alpha = 1 - borne(prog(t, D * 0.8, D + 0.4));
    cx.clearRect(0, 0, W, H);
    if (alpha <= 0) return;
    cx.globalAlpha = alpha; cx.fillStyle = "#03060f"; cx.fillRect(0, 0, W, H);
    cx.fillStyle = "#fff"; for (const [x, y, r] of etoiles) { cx.globalAlpha = alpha * 0.6; cx.fillRect(x, y, r, r); }
    const d = id.data, sl = Math.sin(lat0 * rad), cl = Math.cos(lat0 * rad), h = N / 2;
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
      const x = (i - h) / h, y = (h - j) / h, r2 = x * x + y * y, o = (j * N + i) * 4;
      if (r2 > 1) { d[o + 3] = 0; continue; }
      const z = Math.sqrt(1 - r2);
      const lat = Math.asin(y * cl + z * sl), lon = lon0 * rad + Math.atan2(x, z * cl - y * sl);
      let u = ((lon / rad + 180) / 360) % 1; if (u < 0) u += 1;
      const v = (90 - lat / rad) / 180, q = ((Math.min(th - 1, v * th | 0)) * tw + (u * tw | 0)) * 4;
      const l = 0.35 + 0.65 * Math.max(0, x * -0.35 + y * 0.45 + z * 0.82);   // lumière du nord-ouest
      d[o] = tex[q] * l; d[o + 1] = tex[q + 1] * l; d[o + 2] = tex[q + 2] * l; d[o + 3] = 255;
    }
    pcx.putImageData(id, 0, 0);
    const cy = 760;
    cx.globalAlpha = alpha;
    const halo = cx.createRadialGradient(W / 2, cy, R * 0.95, W / 2, cy, R * 1.18);
    halo.addColorStop(0, "rgba(120,180,255,.55)"); halo.addColorStop(1, "rgba(120,180,255,0)");
    cx.fillStyle = halo; cx.beginPath(); cx.arc(W / 2, cy, R * 1.18, 0, 7); cx.fill();
    cx.imageSmoothingEnabled = true; cx.drawImage(pc, W / 2 - R, cy - R, 2 * R, 2 * R);
    cx.globalAlpha = 1;
  };
};

// ---- COURBE (évolution : prix, températures, nombre de cas) : la ligne se dessine point par point, la dernière valeur grossit
TYPES.courbe = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const pts = (sc.points || []).map(p => ({ l: String(p[0] ?? p.label ?? ""), v: +String(p[1] ?? p.valeur).replace(",", ".").replace(/[^\d.-]/g, "") || 0 })).slice(0, 8);
  const X0 = 150, X1 = W - 360, Y0 = (sc.y ?? 1150), Y1 = Y0 - 520;
  const vmin = Math.min(0, ...pts.map(p => p.v)), vmax = Math.max(...pts.map(p => p.v), 1);
  const xy = (i, v) => [mix(X0, X1, pts.length > 1 ? i / (pts.length - 1) : 0.5), mix(Y0, Y1, (v - vmin) / (vmax - vmin || 1))];
  const tx = sc.texte ? el("div", "jauge-texte", couche, marques(sc.texte)) : null; if (tx) tx.style.top = (Y0 + 80) + "px";
  return t => {
    cx.clearRect(0, 0, W, H); voile(cx, (Y0 + Y1) / 2, t);
    const p = ease.douce(prog(t, 0.3, 1.8)) * (pts.length - 1);
    cx.strokeStyle = "rgba(255,255,255,.18)"; cx.lineWidth = 3; cx.beginPath(); cx.moveTo(X0, Y0); cx.lineTo(X1, Y0); cx.stroke();
    cx.strokeStyle = couleur(sc.couleur || "jaune"); cx.lineWidth = 12; cx.lineJoin = cx.lineCap = "round"; cx.shadowColor = "#000"; cx.shadowBlur = 16;
    cx.beginPath();
    for (let i = 0; i <= Math.floor(p) && i < pts.length; i++) { const [x, y] = xy(i, pts[i].v); i ? cx.lineTo(x, y) : cx.moveTo(x, y); }
    const i0 = Math.floor(p), f = p - i0;
    if (i0 + 1 < pts.length) { const [a, b] = [xy(i0, pts[i0].v), xy(i0 + 1, pts[i0 + 1].v)]; cx.lineTo(mix(a[0], b[0], f), mix(a[1], b[1], f)); }
    cx.stroke(); cx.shadowBlur = 0;
    pts.forEach((q, i) => {
      if (i > p + 0.01) return;
      const [x, y] = xy(i, q.v), dernier = i === pts.length - 1;
      cx.fillStyle = "#fff"; cx.beginPath(); cx.arc(x, y, dernier ? 16 : 10, 0, 7); cx.fill();
      cx.font = "800 40px Poppins"; cx.textAlign = "center"; cx.fillStyle = "rgba(255,255,255,.85)"; cx.fillText(auMot(q.l, 10), x, Y0 + 56);
      cx.font = (dernier ? "900 76px" : "800 48px") + " Poppins"; cx.fillStyle = dernier ? "#ffd600" : "#fff";
      cx.fillText(q.v.toLocaleString("fr-FR") + (dernier && sc.unite ? " " + sc.unite : ""), x, y - (dernier ? 34 : 22));
    });
    if (tx) apparition(tx, t, 1.6, { echelle: false });
  };
};

// ---- JAUGE de vitesse (d'après bonnequestion.tv) : l'aiguille monte jusqu'à la vitesse, zone rouge au-delà de la limite
TYPES.jauge = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const v = +String(sc.valeur).replace(",", ".").replace(/[^\d.]/g, "") || 0, lim = +sc.limite || 0;
  const max = Math.max(50, Math.ceil(Math.max(v, lim) * 1.25 / 50) * 50), X = W / 2 - 50, Y = (sc.y ?? 860), R = 300;
  const A0 = Math.PI * 0.75, A1 = Math.PI * 2.25, ang = x => mix(A0, A1, borne(x / max));
  const tx = sc.texte ? el("div", "jauge-texte", couche, marques(sc.texte)) : null; if (tx) tx.style.top = (Y + R + 40) + "px";
  return t => {
    cx.clearRect(0, 0, W, H); voile(cx, Y - R - 80, t);
    const a = borne(prog(t, 0, 0.35)), k = ease.sortie(prog(t, 0.3, 1.6)), cur = v * k + (k >= 1 ? Math.sin(t * 13) * max * 0.004 : 0);
    cx.globalAlpha = a;
    cx.fillStyle = "rgba(11,18,34,.88)"; cx.beginPath(); cx.arc(X, Y, R + 30, 0, 7); cx.fill();
    cx.lineWidth = 34; cx.lineCap = "butt";
    cx.strokeStyle = "rgba(255,255,255,.16)"; cx.beginPath(); cx.arc(X, Y, R - 20, A0, A1); cx.stroke();
    if (lim) { cx.strokeStyle = "rgba(232,50,63,.55)"; cx.beginPath(); cx.arc(X, Y, R - 20, ang(lim), A1); cx.stroke(); }
    cx.strokeStyle = lim && cur > lim ? "#e8323f" : "#ffd600"; cx.beginPath(); cx.arc(X, Y, R - 20, A0, ang(cur)); cx.stroke();
    cx.fillStyle = "rgba(255,255,255,.7)"; cx.font = "700 30px Poppins"; cx.textAlign = "center"; cx.textBaseline = "middle";
    for (let g = 0; g <= max; g += max / 5) { const q = ang(g); cx.fillText(Math.round(g), X + Math.cos(q) * (R - 80), Y + Math.sin(q) * (R - 80)); }
    const q = ang(cur); cx.strokeStyle = "#fff"; cx.lineWidth = 10; cx.lineCap = "round";
    cx.beginPath(); cx.moveTo(X, Y); cx.lineTo(X + Math.cos(q) * (R - 50), Y + Math.sin(q) * (R - 50)); cx.stroke();
    cx.fillStyle = "#fff"; cx.beginPath(); cx.arc(X, Y, 18, 0, 7); cx.fill();
    cx.font = "900 120px Poppins"; cx.fillStyle = lim && cur > lim ? "#ff5a64" : "#fff"; cx.fillText(Math.round(cur).toLocaleString("fr-FR"), X, Y + 150);
    cx.font = "800 40px Poppins"; cx.fillStyle = "#ffd600"; cx.fillText(sc.unite || "km/h", X, Y + 228);
    if (lim) { cx.font = "800 30px Poppins"; cx.fillStyle = "#fff"; cx.fillText(`LIMITE : ${lim}`, X, Y - R - 60); }
    cx.globalAlpha = 1; cx.textAlign = "start"; cx.textBaseline = "alphabetic";
    if (tx) apparition(tx, t, 1.2, { echelle: false });
  };
};

// ---- MOTION DESIGN (05/12) : animation qui explique la phrase (puce, serveurs, objet, flux A → B, bourse, chiffres, liste)
TYPES.motion = (sc, couche) => motion(sc, couche);
TYPES.explication = (sc, couche) => explication(sc, couche);
TYPES.calque = (sc, couche) => explication(Object.assign({}, sc, { calque: true }), couche);   // (14/12) planche sur la carte (histoire)

// ---- (22/12) SCÈNES SPECTACULAIRES plein écran (bataille, volcan, ville, océan, tunnel du temps, Lune, Soleil, descente)
TYPES.spectacle = (sc, couche) => spectacle(sc, couche);

// ---- SUITE : rien par-dessus, on revoit le décor (la 3D qui reprend après un encadré)
TYPES.suite = async () => () => {};

// ---- 3D (reconstitutions, objets de comparaison) : voir scenes3d.js
TYPES["3d"] = (sc, couche) => creer3d(sc, couche, THREE);
// (13/12, l'auteur : « repasser sur ce style-là ») « Motion 3D » : maquette illustrée posée sur la vraie carte (tableau.js)
TYPES.plongee = (sc, couche) => (sc.rendu === "3d" ? creerPlongee(sc, couche, THREE) : creerTableau(sc, couche));   // (13/12) zoom réaliste sur l'action (histoire)

// ------------------------------------------------------------------ habillage : titre, sous-titres, étiquettes, source
let SB = null, SCENES = [], GROUPES = [], DUREE = 0;
const $ = s => document.querySelector(s);

function groupes(mots) {                  // sous-titres : 2 lignes de ~18 signes au plus, coupés aux pauses et à la ponctuation
  const out = []; let g = [], n = 0;
  mots.forEach((m, i) => {
    const suivant = mots[i + 1], pause = suivant ? suivant.d - m.f : 9;
    g.push(m); n += m.m.length + 1;
    // (19/12, Rome refaite : un écran commençait par « J.-C., la République… ») jamais de coupe après une abréviation
    // (« av. », « apr. », « M. ») ni juste avant « J.-C. »
    const colle = suivant && (/^(av|apr|env|st|ste|m|mme|dr|gal|n°)\.$/i.test(m.m) || /^J\.?-?C/.test(suivant.m)
      // (20/12, Yellowstone : « 1 | 000 km³ » coupé entre deux écrans de sous-titres) jamais au milieu d'un nombre
      || (/^[-−]?\d{1,3}$/.test(m.m) && /^\d{3}\b/.test(suivant.m)));
    if (colle) return;
    if (!suivant || n > 30 || /[.!?…:;]$/.test(m.m) || (pause > 0.32 && n > 8) || (/,$/.test(m.m) && n > 14)) { out.push(g); g = []; n = 0; }
  });
  return out;
}
function soustitres(t) {
  const st = $("#soustitres");
  const i = GROUPES.findIndex((g, k) => t >= g[0].d - 0.08 && (k === GROUPES.length - 1 || t < GROUPES[k + 1][0].d - 0.08));
  if (i < 0 || t > GROUPES[i].at(-1).f + 0.9) { st.innerHTML = ""; st._i = -1; return; }
  if (st._i !== i) {
    st._i = i; st.innerHTML = "";
    const ligne = el("div", "ligne", st);
    GROUPES[i].forEach(m => { const e = el("span", "mot" + (m.cle ? " cle" : ""), ligne, echapper(m.m)); e._m = m; ligne.append(" "); });
  }
  const ligne = st.firstChild, p = prog(t, GROUPES[i][0].d - 0.08, 0.18);
  ligne.style.transform = `translateY(${(1 - ease.sortie(p)) * 18}px) scale(${mix(0.94, 1, ease.sortie(p))})`;
  for (const e of ligne.children) {
    const m = e._m, actif = t >= m.d - 0.02 && t < m.f + 0.05;
    e.classList.toggle("actif", actif);
    e.style.opacity = t < m.d - 0.02 ? 0.5 : 1;          // les mots pas encore dits restent pâles
  }
}

// (12/12, recherche d'outils : typographie animée) chaque mot d'un texte devient un bloc animable séparément
function motsEnBlocs(racine) {
  const marche = document.createTreeWalker(racine, NodeFilter.SHOW_TEXT), noeuds = [];
  for (let n = marche.nextNode(); n; n = marche.nextNode()) noeuds.push(n);
  for (const n of noeuds) {
    const frag = document.createDocumentFragment();
    for (const morceau of n.textContent.split(/(\s+)/)) {
      if (!morceau) continue;
      if (/^\s+$/.test(morceau)) { frag.appendChild(document.createTextNode(morceau)); continue; }
      const sp = document.createElement("span"); sp.className = "tm"; sp.textContent = morceau; sp.style.display = "inline-block";
      frag.appendChild(sp);
    }
    n.parentNode.replaceChild(frag, n);
  }
}

// emojis écrits par le code lui-même (valeurs par défaut des planches, cavaliers, flammes…) : chargés en 3D aussi
const EMOJIS_DU_CODE = "📰🏢📦🏛️📄🐎🪖🔥👤📏🗼⚔️🗓️📅📌💰⏱️🌍🚀🎯✅❌⚠️💥🌊🏆🔬🧪💡🗺️👑🛡️⛵🚢🏰💀🌋🌪️❄️☀️🌙⭐";
window.charger = async sb => {
  globalThis.ECHELLE_3D = sb.echelle_3d ?? 2 / 3;          // 3D aux 2/3 de la résolution (vitesse, 28/11)
  SB = sb;
  if (sb.emoji3d !== false) await prechargerEmojis([JSON.stringify(sb), EMOJIS_DU_CODE, EMOJIS_TABLEAU]);   // (12/12) emojis en 3D
  if (sb.emojis_animes !== false) await prechargerAnimes([JSON.stringify(sb), EMOJIS_DU_CODE]);   // (18/12) emojis animés (Noto)
  $(".lieu").textContent = sb.lieu_date || "";
  $("#titre").innerHTML = marques(sb.titre || "");
  motsEnBlocs($("#titre"));                   // (12/12) titre animé MOT PAR MOT (typographie animée)
  // (12/12, l'auteur : « aucune source décrite sur les vidéos, des vidéos clean ») : ni « Sources : … », ni mention, ni crédit
  // à l'écran ; les crédits des licences vont dans la description TikTok. sb.sources_a_l_ecran = true pour les remontrer.
  SANS_SOURCES = sb.sources_a_l_ecran !== true;
  $("#source").textContent = SANS_SOURCES ? "" : (sb.source || "");
  if (SANS_SOURCES) {
    const st = document.createElement("style"); st.textContent = "#source, #mention, .credit { display: none !important; }";
    document.head.appendChild(st);
  }
  $("#logo").style.backgroundImage = `url(${sb.logo || "../../docs/marque/logo-a.png"})`;
  if (sb.etiquette) $(".pastille").textContent = sb.etiquette;
  GROUPES = groupes(sb.mots || []);
  CHRONO = (sb.chrono || []).filter(c => c && c.heure != null).sort((a, b) => a.a - b.a);
  if (CHRONO.length) {
    $("#chrono").style.display = "flex";
    if (sb.chrono_geant) $("#chrono").classList.add("geant");   // (12/12) cartes de l'Histoire : l'ANNÉE en très gros
    const nb = new Set(CHRONO.map(c => c.chapitre || c.groupe || c.heure)).size;
    for (let i = 0; i < nb; i++) el("div", "barre", $("#chrono .barres"), "<i></i>");
  }
  $("#viseur .rec span").textContent = sb.viseur || "";
  if (sb.sans_habillage) {                                  // (05/12) image propre pour la couverture dessinée
    window.SANS_HABILLAGE = true;                           // (17/12) ni chapitre des planches (couverture de la Lune)
    $("#calque").style.display = "none";
    const st = document.createElement("style"); st.textContent = "#scenes .repere, #scenes .etiquette, #scenes .credit { display: none !important; }";
    document.head.appendChild(st);
  }
  const racine = $("#scenes");
  for (const sc of sb.scenes) {
    const couche = el("div", "couche", racine);
    const dessiner = await (TYPES[sc.type] || TYPES.chiffre)(sc, couche);
    const etiqs = (sc.etiquettes || []).map((e, i) => {
      const d = el("div", "etiquette " + (e.style || ""), couche, marques(e.texte));
      d.style.left = (e.x ?? 70) + "px"; d.style.top = (e.y ?? (ZONE.haut + 10 + i * 70)) + "px"; d._a = e.a ?? 0.25 + i * 0.4; d._auto = e.y == null; d._z = e.z;   // (13/12, Mongols) fin de l'étiquette : la fin de SA phrase
      return d;
    });
    SCENES.push({ sc, couche, dessiner, etiqs });
  }
  DUREE = sb.duree || Math.max(...sb.scenes.map(s => s.fin));
  SCENES.forEach((s, i) => {                 // un décor reste jusqu'au décor suivant (les encadrés passent par-dessus)
    const suivant = SCENES.slice(i + 1).find(x => BASES.has(x.sc.type));
    s.finDecor = suivant ? suivant.sc.debut : DUREE;
  });
  await document.fonts.ready;
  emojisDeLaPage(document);                  // (12/12) pictogrammes de la page en 3D (Fluent Emoji)
  const ti = $("#titre");                    // gros titre : jamais plus de 2 lignes (il chevauchait les étiquettes)
  for (TITRE_MAX = 78; TITRE_MAX > 46; TITRE_MAX -= 2) { ti.style.fontSize = TITRE_MAX + "px"; if (ti.offsetHeight <= TITRE_MAX * 1.02 * 2 + 6) break; }
  return true;
};
let TITRE_MAX = 78, CHRONO = [];

window.rendre = t => {
  tempsEmojis(t);                              // (18/12) les emojis animés prennent l'image de l'instant t
  const attentes = [];
  // encadré (chiffre, pictogramme, document…) affiché : le décor derrière s'assombrit un peu, sans jamais disparaître
  const aPlacer = [];
  const voileDecor = Math.max(0, ...SCENES.filter(s => !BASES.has(s.sc.type) && !s.sc.sans_voile && !["question", "suite", "calendrier", "motion", "globe"].includes(s.sc.type) && t >= s.sc.debut && t < s.sc.fin + FONDU)
    .map(s => Math.min(prog(t, s.sc.debut, FONDU), 1 - prog(t, s.sc.fin, FONDU))));
  SCENES.forEach(({ sc, couche, dessiner, etiqs, finDecor }, i) => {
    const base = BASES.has(sc.type), fin = base ? finDecor : sc.fin, visible = t >= sc.debut - 0.001 && t < fin + FONDU;
    couche.style.display = visible ? "block" : "none";
    if (!visible) return;
    const entree = i === 0 || (base && sc.debut === 0) ? 1 : ease.sortie(prog(t, sc.debut, FONDU)),
          sortie = fin >= DUREE - 0.01 ? 1 : 1 - prog(t, fin, FONDU);
    couche.style.opacity = Math.min(entree, sortie);
    // (12/12, transitions) carte de l'Histoire : la nouvelle carte entre par un VOLET en diagonale (bord lumineux)
    // (18/12) le réalisateur varie l'entrée : volet, iris, zoom, rideau, fondu ou flash (robot/cinema.py, jamais 2 fois de suite)
    let echT = 1;
    if (sc.type === "carte" && (sc.inclinaison || sc.espace) && i > 0 && entree < 1) {
      const T = transitionEntree(sc, ease.douce(prog(t, sc.debut, FONDU * 1.6)));
      couche.style.opacity = Math.min(T.opacite, sortie);
      couche.style.clipPath = T.clip; echT = T.echelle;
    } else couche.style.clipPath = "";
    const rotC = sc.type === "carte" && sc.mouvement ? mouvementCamera(sc, t - sc.debut).rot : 0;
    couche.style.transform = sc.inclinaison ? `perspective(1900px) rotateX(${sc.inclinaison}deg) rotateZ(${rotC}deg) scale(${1.16 * mix(1.04, 1, entree) * echT})`
      : `scale(${mix(1.04, 1, entree)})`;    // petite poussée à chaque nouvelle scène ; (12/12, n° 11) carte d'histoire inclinée
    if (sc.inclinaison) couche.style.transformOrigin = "50% 62%";
    // (pas de filtre CSS : sans carte graphique il doublait le temps de chaque image ; le voile est dessiné par l'encadré)
    const tl = t - sc.debut;
    // (22/12) décor entièrement caché par une scène plein écran : pas la peine de le dessiner (deux fois plus rapide)
    if (base && SCENES.some(x => x.sc.type === "spectacle" && t >= x.sc.debut + FONDU && t < x.sc.fin)) { couche.style.display = "none"; return; }
    const r = dessiner(tl, (base ? finDecor : fin) - sc.debut);
    if (r && r.then) attentes.push(r);                       // plan du lieu : l'image attend que toutes ses tuiles soient là
    // étiquettes juste sous le titre (qui rétrécit) ET sous l'horloge / l'année géante (12/12 : « L'AVÈNEMENT DE GENGIS
    // KHAN » passait sur « 1/5 · Origines », relevé par le contrôle des boîtes de texte)
    etiqs.forEach((e, n) => {
      if (e._auto) aPlacer.push([e, n]);                    // placées à la FIN de l'image (titre et horloge à leur taille)
      apparition(e, tl, e._a);
      if (base && voileDecor > 0) e.style.opacity = String(+e.style.opacity * (1 - voileDecor));   // l'encadré prend la place
      // un décor qui reste à l'écran garde ses étiquettes seulement pendant SES phrases (avant : elles revenaient sous la
      // question et se superposaient à celles de la scène suivante)
      if (e._z != null && tl >= e._z) e.style.opacity = String(+e.style.opacity * (1 - prog(tl, e._z, 0.3)));
      if (base && t >= sc.fin) e.style.opacity = String(+e.style.opacity * (1 - prog(t, sc.fin, 0.25)));
    });
  });
  // titre : grand au début (l'accroche), puis plus petit pour laisser la place
  const ti = $("#titre"), p = ease.douce(prog(t, SB.titre_reduit ?? 3.0, 0.6));
  ti.style.fontSize = mix(TITRE_MAX, Math.min(52, TITRE_MAX), p) + "px";
  ti.style.opacity = borne(prog(t, 0, 0.3));
  ti.style.transform = `scale(${mix(0.9, 1, ease.ressort(prog(t, 0, 0.5)))})`;
  // (12/12) les mots du titre arrivent l'un après l'autre : chacun monte, grossit puis se pose (ressort)
  ti.querySelectorAll(".tm").forEach((m, i) => {
    const q = prog(t, 0.05 + i * 0.075, 0.38), r = ease.ressort(q);
    m.style.opacity = borne(q * 2.2);
    m.style.transform = q >= 1 ? "" : `translateY(${mix(34, 0, r)}px) scale(${mix(0.6, 1, r)}) rotate(${mix(-6, 0, r)}deg)`;
  });
  $("#entete").style.opacity = borne(prog(t, 0, 0.25));
  ajusterMention((SCENES.find(s => t >= s.sc.debut && t < s.sc.fin) || SCENES[0])?.sc.mention || "");
  // horloge des faits + chapitres : l'heure change avec la phrase qui la dit, la barre avance d'étape en étape
  if (CHRONO.length) {
    let i = -1; CHRONO.forEach((c, k) => { if (t >= c.a - 0.05) i = k; });
    const c = $("#chrono"); c.style.opacity = i < 0 ? 0 : borne(prog(t, CHRONO[i].a - 0.05, 0.3));
    if (i >= 0) {
      // (16/12, Rome : « 390 av. J.-C. » s'écrivait en 92 px sur TROIS lignes par-dessus la carte) : le nombre en grand,
      // « av. J.-C. » en petit dessous, toujours sur une ligne chacun
      const h = c.querySelector(".heure"), hh = String(CHRONO[i].heure || "");
      if (h.dataset.v !== hh) {
        h.dataset.v = hh;
        const m = hh.match(/^(-?\d[\d\s]*)\s+((?:av|apr)\..*)$/);
        h.innerHTML = m ? `<span class="pile"><span class="an">${echapper(m[1])}</span><small>${echapper(m[2])}</small></span>` : echapper(hh);
      }
      const chap = [...new Set(CHRONO.map(x => x.chapitre || x.groupe || x.heure))], n = chap.indexOf(CHRONO[i].chapitre || CHRONO[i].groupe || CHRONO[i].heure);
      const suivant = CHRONO.find((x, k) => k > i && (x.chapitre || x.groupe || x.heure) !== chap[n]), fin = suivant ? suivant.a : DUREE;
      const debutChap = CHRONO.find(x => (x.chapitre || x.groupe || x.heure) === chap[n]).a;
      [...c.querySelectorAll(".barre i")].forEach((b, k) => b.style.width = (k < n ? 100 : k > n ? 0 : 100 * borne(prog(t, debutChap, fin - debutChap))) + "%");
      c.querySelector(".chapitre").textContent = CHRONO[i].chapitre ? `${n + 1}/${chap.length} · ${CHRONO[i].chapitre}` : "";
    }
  }
  // (12/12, proposition n° 16) frise du temps : de la 1re à la dernière année, un curseur qui avance avec le récit
  if (SB.frise) {
    const f = $("#frise"); f.style.display = "block"; f.style.opacity = borne(prog(t, 0.4, 0.5)) * (1 - prog(t, (SB.frise_fin ?? DUREE) - 0.3, 0.3));
    const marques = SB.frise.marques || [];
    let an = SB.frise.debut; marques.forEach(m => { if (t >= m.a) an = m.annee; });
    const pos = x => 100 * (x - SB.frise.debut) / Math.max(1, SB.frise.fin - SB.frise.debut);
    if (!f._pret) {
      f.innerHTML = `<div class="ligne"></div><div class="rempli"></div><b class="g">${echapper(SB.frise.debut_txt || "")}</b><b class="d">${echapper(SB.frise.fin_txt || "")}</b>` +
        `<u></u>`;   // (12/12, Mongols r3) plus de repère par carte sur toute la frise : retirer UNE phrase changeait
                     // chaque image de la vidéo (10 morceaux sur 13 redessinés) ; le curseur et la barre suffisent
      f._pret = true;
    }
    const k = ease.douce(borne(prog(t, (marques.find(m => m.annee === an) || {}).a ?? 0, 1.2)));
    const prec = marques.filter(m => m.a <= t).slice(-2)[0], depuis = prec && prec.annee !== an ? pos(prec.annee) : pos(an);
    const x = mix(depuis, pos(an), k);
    f.querySelector(".rempli").style.width = x + "%"; f.querySelector("u").style.left = x + "%";
    [...f.querySelectorAll("i")].forEach((e, n) => e.classList.toggle("vu", t >= (marques[n] || {}).a));
  }
  // viseur de l'accroche : coins de caméra + « ● RECONSTITUTION » + heure qui défile
  const acc = SCENES.find(s => s.sc.accroche && t >= s.sc.debut && t < s.sc.fin);
  const vi = $("#viseur"); vi.style.display = acc ? "block" : "none";
  if (acc) {
    vi.style.opacity = borne(prog(t, 0, 0.2)) * (1 - prog(t, acc.sc.fin - 0.25, 0.25));
    const s0 = (SB.viseur_heure ?? 45177) + Math.floor(t), hh = String(Math.floor(s0 / 3600) % 24).padStart(2, "0"),
          mm = String(Math.floor(s0 / 60) % 60).padStart(2, "0"), ss = String(s0 % 60).padStart(2, "0");
    // (29/11, r10 : « 12:32 » sur une scène de nuit) l'horloge ne s'affiche que si l'heure est CONNUE (dite dans le texte)
    vi.querySelector(".rec span").textContent = SB.viseur_heure == null ? `${SB.viseur || ""}` : `${SB.viseur || ""}   ${hh}:${mm}:${ss}`;
  }
  // (12/12) étiquettes sous le titre ET sous l'horloge / l'année géante, mesurés dans CETTE image (avant : mesurés avant
  // la mise à jour du titre et de l'horloge, l'image dépendait de la précédente et l'étiquette passait sur « 1/5 · Origines »)
  if (aPlacer.length) {
    const chr = $("#chrono"), basChrono = CHRONO.length && chr ? chr.getBoundingClientRect().bottom : 0;
    const basTitre = Math.max($("#entete").getBoundingClientRect().bottom, basChrono);
    aPlacer.forEach(([e, n]) => { e.style.top = Math.max(ZONE.haut - 20, basTitre + 22) + n * 66 + "px"; });
  }
  soustitres(t);
  animerEmojisDeLaPage();                      // (18/12) emojis animés de la page (pictogramme géant, pastilles…)
  return attentes.length ? Promise.all(attentes).then(() => true) : true;
};


// (06/12, Fort Hood) la question sans son « Et toi, » quand le titre de la carte le dit déjà
export function sansEtToi(texte, titre) {
  const q = String(texte || "");
  if (titre && !/^\s*et toi/i.test(titre)) return q;
  const r = q.replace(/^\s*et toi\s*[,?!:…-]*\s*/i, "");
  return r ? r[0].toUpperCase() + r.slice(1) : q;
}

// (06/12, Fort Hood : « … RELIEF : TERRAIN TILES (MAPZEN, AWS OPEN DATA) » sur 2 lignes, par-dessus « Source : … ») :
// la mention tient sur UNE ligne, police réduite s'il le faut
let _mentionVue = null, SANS_SOURCES = true;
function ajusterMention(txt) {
  if (SANS_SOURCES) txt = "";
  const m = $("#mention");
  if (!m || _mentionVue === txt) return;
  _mentionVue = txt; m.textContent = txt; m.style.fontSize = "";
  m.style.whiteSpace = ""; m.style.top = "";
  for (let f = 20; f >= 13 && m.scrollWidth > m.clientWidth + 1; f--) m.style.fontSize = f + "px";
  // (12/12) toujours trop longue (crédits des données) : 2 lignes plutôt qu'un texte qui sort sous les boutons de TikTok
  if (m.scrollWidth > m.clientWidth + 1) { m.style.whiteSpace = "normal"; m.style.fontSize = "15px"; m.style.top = "1452px"; }
}
