// TABLEAUX « MOTION 3D » des vidéos « L'Histoire en cartes » (13/12, l'auteur : « repasser sur ce style-là », « une
// reconstruction 3D uniquement en motion design »). Remplace les plongées en vraie 3D (plongee.js) quand
// `sc.rendu === "motion"` (réglage video.histoire_rendu, « motion » par défaut).
// Une MAQUETTE posée sur la VRAIE carte : la carte satellite autour du vrai lieu est couchée en perspective (vue de
// 3/4, l'horizon dans la brume) et des figurines illustrées en relief (Fluent Emoji 3D, MIT) jouent l'action de la phrase :
// cavaliers au galop dans la vraie direction, ville assiégée, deux armées qui se chargent, couronnement, deuil, ville qui
// s'effondre, flotte, caravane… Même plan, mêmes acteurs, même composition que plans_histoire.py (rien n'est inventé).
// Plan d'ENSEMBLE fixe (règle A10) : la caméra glisse doucement de côté, jamais de zoom. Le nord est en haut de l'écran
// (vers l'horizon), l'est à droite (règle C4). Tout est calculé d'après t seulement (rendu en morceaux identique).
// Sans carte graphique : du Canvas 2D (carte couchée par bandes, figurines triées par profondeur) — très rapide.
import { borne, prog, ease, mix, hasard, el, echapper, couleur, merc, tuile } from "./moteur.js";
import { imageEmoji } from "./emoji3d.js";
import { figure } from "./kit.js";

const W = 1080, H = 1920;
// emojis utilisés par les tableaux (préchargés avec ceux de la vidéo)
export const EMOJIS_TABLEAU = "🐫🐪🚢🔥💥✨";   // (14/12) le reste est dessiné par kit.js, dans le style de l'époque

// ---------------------------------------------------------------- caméra et projection (carte couchée)
const F = 1500;          // focale en pixels
const HC = 40;           // hauteur de la caméra (km de la maquette)
const D0 = 70;           // distance horizontale caméra → centre de l'action (km)
const YH = 330;          // ligne d'horizon à l'écran
const S = 520;           // côté de la carte posée au sol (km)
const GN = 2048;         // taille de l'image de la carte au sol
const DBRUME = 330;      // au-delà : la brume cache tout

const MOMENTS = {        // ciel (haut, bas), brume, teinte du sol
  jour: { ciel: ["#5d9be0", "#cfe4f5"], brume: "#d9e6ef", teinte: null },
  soir: { ciel: ["#3b4a86", "#f3a86a"], brume: "#f0c39a", teinte: "rgba(255,140,60,.16)" },
  aube: { ciel: ["#5a6fa8", "#f4c9a8"], brume: "#efd5c2", teinte: "rgba(255,190,150,.12)" },
  nuit: { ciel: ["#0b1430", "#2d3d6a"], brume: "#33406a", teinte: "rgba(10,20,60,.45)" },
};
const BIOMES = {         // couleur de secours du sol (si la carte satellite manque) et petits décors
  steppe: ["#7f8a46", "#a9a463", ["touffe", "touffe", "rocher"]], desert: ["#cfa564", "#e9cd92", ["rocher", "dune", "touffe"]],
  plaine: ["#5f7d3a", "#86a052", ["arbre", "touffe", "arbre"]], foret: ["#3f5a2f", "#5b7640", ["sapin", "arbre", "sapin"]],
  montagne: ["#77725f", "#9a9378", ["rocher", "sapin", "rocher"]], neige: ["#dfe6ec", "#f4f7fa", ["sapin_neige", "rocher"]],
  cote: ["#7d8f4c", "#c9b78a", ["touffe", "arbre", "rocher"]], riviere: ["#5f7d3a", "#7a9448", ["roseau", "arbre", "touffe"]],
};

function projeteur(camX) {
  return (x, z, lift = 0) => {
    const d = D0 + 0 - z;                         // la caméra est en z = D0, elle regarde le nord (z négatif)
    if (d < 6) return null;
    const s = F / d;
    return { x: W / 2 + (x - camX) * s, y: YH + HC * s - lift * s, s, d };
  };
}

// ---------------------------------------------------------------- la carte au sol (une fois par scène)
async function carteAuSol(sc) {
  const g = document.createElement("canvas"); g.width = g.height = GN;
  const c = g.getContext("2d"), B = BIOMES[sc.biome] || BIOMES.steppe, r = hasard((sc.graine || 7) + 3);
  // 1) sol de secours : la couleur du décor, en grandes taches (si une tuile manque, rien n'est noir)
  c.fillStyle = B[0]; c.fillRect(0, 0, GN, GN);
  for (let k = 0; k < 260; k++) {
    c.fillStyle = k % 2 ? B[1] : B[0]; c.globalAlpha = 0.25;
    c.beginPath(); c.arc(r() * GN, r() * GN, 40 + r() * 220, 0, 6.283); c.fill();
  }
  c.globalAlpha = 1;
  // 2) la VRAIE carte satellite autour du lieu (NASA Blue Marble, domaine public)
  const L = sc.lieu || {};
  if (Number.isFinite(L.lat) && Number.isFinite(L.lon) && sc.satellite !== false) {
    const [mx, my] = merc(L.lon, L.lat), u = S / (40075 * Math.cos(L.lat * Math.PI / 180));   // côté en unités « monde »
    const z = Math.max(3, Math.min(8, Math.round(Math.log2(GN / (256 * u))))), n = 2 ** z;
    const x0 = Math.floor((mx - u / 2) * n), x1 = Math.floor((mx + u / 2) * n), y0 = Math.floor((my - u / 2) * n), y1 = Math.floor((my + u / 2) * n);
    const ims = [];
    for (let x = x0; x <= x1; x++) for (let y = Math.max(0, y0); y <= Math.min(n - 1, y1); y++) ims.push([x, y, tuile("jour", z, ((x % n) + n) % n, y)]);
    await Promise.all(ims.map(([, , im]) => im._pret || (im.decode ? im.decode().catch(() => {}) : null)));
    c.save(); c.scale(GN / u, GN / u); c.translate(-(mx - u / 2), -(my - u / 2));
    for (const [x, y, im] of ims) if (im.naturalWidth) c.drawImage(im, x / n, y / n, 1.004 / n, 1.004 / n);
    c.restore();
  }
  // 3) maquette : couleurs un peu plus franches, lumière douce, territoire de l'acteur qui rayonne au centre
  c.globalCompositeOperation = "soft-light"; c.fillStyle = "rgba(255,240,210,.35)"; c.fillRect(0, 0, GN, GN);
  c.globalCompositeOperation = "source-over";
  const coul = couleur(sc.couleur || "rouge"), gr = c.createRadialGradient(GN / 2, GN / 2, 10, GN / 2, GN / 2, GN * 0.2);
  gr.addColorStop(0, coul + "55"); gr.addColorStop(1, coul + "00"); c.fillStyle = gr; c.fillRect(0, 0, GN, GN);
  const M = MOMENTS[sc.moment] || MOMENTS.jour;
  if (M.teinte) { c.fillStyle = M.teinte; c.fillRect(0, 0, GN, GN); }
  // petits décors du terrain (touffes, arbres, rochers) : la maquette n'est jamais vide
  return g;
}

function dessinerSol(cx, g, camX, M) {
  const k = GN / S, pas = 2;
  for (let y = YH + 40; y < H; y += pas) {
    const d = HC * F / (y - YH); if (d > DBRUME + 40) continue;
    const z = D0 - d, hw = d * (W / 2) / F, dd = HC * F / ((y - YH) * (y - YH)) * pas;
    const sx = (camX - hw + S / 2) * k, sy = (z + S / 2) * k;
    cx.drawImage(g, sx, sy, 2 * hw * k, Math.max(1, dd * k), 0, y, W, pas + 0.6);
  }
  // brume vers l'horizon (le loin se perd : profondeur de la maquette)
  const yb = YH + HC * F / DBRUME, b = cx.createLinearGradient(0, YH, 0, yb + 140);
  b.addColorStop(0, M.brume); b.addColorStop(0.45, M.brume + "cc"); b.addColorStop(1, M.brume + "00");
  cx.fillStyle = b; cx.fillRect(0, YH - 2, W, yb + 142 - YH);
}

function dessinerCiel(cx, t, M, graine) {
  const g = cx.createLinearGradient(0, 0, 0, YH + 40); g.addColorStop(0, M.ciel[0]); g.addColorStop(1, M.ciel[1]);
  cx.fillStyle = g; cx.fillRect(0, 0, W, YH + 42);
  const r = hasard(graine + 11);
  cx.fillStyle = M === MOMENTS.nuit ? "rgba(200,210,255,.10)" : "rgba(255,255,255,.55)";
  for (let k = 0; k < 7; k++) {                       // nuages qui passent lentement
    const y = 120 + r() * (YH - 200), w = 160 + r() * 260, x = ((r() * 1400 + t * (8 + r() * 10)) % 1500) - 200;
    cx.beginPath(); cx.ellipse(x, y, w / 2, 22 + r() * 18, 0, 0, 6.283); cx.ellipse(x + w * 0.2, y - 16, w / 3, 20, 0, 0, 6.283); cx.fill();
  }
}

// ---------------------------------------------------------------- dessins historiques (game-icons.net, CC BY 3.0)
// « Moulinette de style » (recherche du 13/12) : chaque silhouette devient une PIÈCE DE MAQUETTE de la même famille que les
// Fluent Emoji : couleur de la palette, épaisseur (relief vers le bas), contour sombre, reflet en haut. Faite une fois.
export const TEINTES = { bois: "#9a6a3c", pierre: "#b9b2a4", or: "#e8b923", fer: "#6f7680", toile: "#e9dcc0", rouge: "#c8323c",
  bleu: "#3b6fd1", pagode: "#c23b2e", sombre: "#4a3a2c" };
const PIECES = new Map();
async function piece(nom, teinte) {
  const cle = `${nom}|${teinte}`;
  if (PIECES.has(cle)) return PIECES.get(cle);
  PIECES.set(cle, null);
  try {
    const img = new Image(); img.src = `./dessins/${nom}.svg`; await img.decode();
    const N = 256, ep = 16, m = 8, coul = TEINTES[teinte] || teinte;
    const sil = (c) => { const k = document.createElement("canvas"); k.width = k.height = N; const x = k.getContext("2d");
      x.drawImage(img, 0, 0, N, N); x.globalCompositeOperation = "source-in"; x.fillStyle = c; x.fillRect(0, 0, N, N); return k; };
    const plein = sil(coul), dessous = sil("rgba(40,28,20,1)"), bord = sil("#1d1712");
    const out = document.createElement("canvas"); out.width = N + 2 * m; out.height = N + 2 * m + ep; const o = out.getContext("2d");
    for (let k = ep; k > 0; k--) { o.globalAlpha = 0.55; o.drawImage(dessous, m, m + k); }               // épaisseur
    o.globalAlpha = 1;
    for (const [dx, dy] of [[-3, 0], [3, 0], [0, -3], [0, 3], [-2, -2], [2, 2], [-2, 2], [2, -2]]) o.drawImage(bord, m + dx, m + dy);
    o.drawImage(plein, m, m);
    o.globalCompositeOperation = "source-atop";                                                          // reflet et ombrage doux
    const g = o.createLinearGradient(0, m, 0, m + N); g.addColorStop(0, "rgba(255,255,255,.38)"); g.addColorStop(0.5, "rgba(255,255,255,0)");
    g.addColorStop(1, "rgba(0,0,0,.28)"); o.fillStyle = g; o.fillRect(0, 0, out.width, out.height);
    PIECES.set(cle, out);
  } catch (e) { PIECES.set(cle, null); }                // dessin absent : la figurine emoji reste
  return PIECES.get(cle);
}

// ---------------------------------------------------------------- figurines
function figurine(cx, P, it) {
  const img = (it.d && PIECES.get(it.d)) || imageEmoji(it.e); const p = P(it.x, it.z, it.lift || 0); if (!p) return null;
  const taille = it.h * p.s; if (taille < 3 || p.y < YH - 40) return p;
  const a = it.alpha ?? 1; if (a <= 0.01) return p;
  cx.save(); cx.globalAlpha = a;
  if (!it.lift && it.ombre !== false) {               // ombre au sol : la figurine est POSÉE sur la carte
    cx.fillStyle = "rgba(0,0,0,.32)"; cx.beginPath(); cx.ellipse(p.x + taille * 0.08, p.y, taille * 0.36, taille * 0.09, 0, 0, 6.283); cx.fill();
  }
  cx.translate(p.x, p.y - (it.bob || 0) * p.s); cx.rotate(it.rot || 0); cx.scale(it.flip ? -1 : 1, it.ecrase || 1);
  if (img) cx.drawImage(img, -taille / 2, -taille * 0.94, taille, taille);
  else if (it.e) { cx.font = `${Math.round(taille)}px "Noto Color Emoji"`; cx.textAlign = "center"; cx.textBaseline = "bottom"; cx.fillStyle = "#fff"; cx.fillText(it.e, 0, 0); }
  cx.restore();
  if (it.fanion) fanion(cx, p.x + (it.flip ? -1 : 1) * taille * 0.15, p.y - taille * 0.9 - (it.bob || 0) * p.s, taille, it.fanion, it.flip);
  return p;
}
function fanion(cx, x, y, taille, coul, flip) {     // petit drapeau de la couleur de l'armée (on sait qui est qui)
  const h = taille * 0.55, w = taille * 0.32 * (flip ? 1 : -1);
  cx.save(); cx.strokeStyle = "#3a2a1a"; cx.lineWidth = Math.max(1.5, taille * 0.035);
  cx.beginPath(); cx.moveTo(x, y); cx.lineTo(x, y - h); cx.stroke();
  cx.fillStyle = coul; cx.beginPath(); cx.moveTo(x, y - h); cx.lineTo(x + w, y - h + h * 0.16); cx.lineTo(x, y - h + h * 0.32); cx.fill();
  cx.restore();
}

// une armée : n figurines en formation qui vont de A à B entre t0 et t1, galop qui sautille
function armee({ n = 24, rangs = 4, x, z, versX = 0, versZ = 0, t0 = 0, t1 = 4, e = "", d = null, h = 7, ecart = 4.2, flip = false,
                 fanion: fa = null, graine = 1, galop = true }) {
  const r = hasard(graine), u = [];
  const par = Math.ceil(n / rangs);
  for (let k = 0; k < n; k++) {
    const i = k % par, j = Math.floor(k / par);
    u.push({ dx: (i - (par - 1) / 2) * ecart + (r() - 0.5) * 1.6, dz: (j - (rangs - 1) / 2) * ecart * 0.9 + (r() - 0.5) * 1.4,
             ph: r() * 6.283, v: 0.9 + r() * 0.2, fan: k % 5 === 2, i: (k * 7 + j) % 11 });
  }
  return t => u.map(q => {
    const a = ease.douce(borne((t - t0) / Math.max(0.1, t1 - t0) * q.v));
    const bouge = t > t0 && t < t1 + 0.3 && galop;
    return { e, d: d ? d[q.i % d.length] : null, h, x: x + q.dx + versX * a, z: z + q.dz + versZ * a, flip,
             bob: bouge ? Math.abs(Math.sin(t * 9 + q.ph)) * h * 0.12 : 0, rot: bouge ? Math.sin(t * 9 + q.ph) * 0.05 : 0,
             fanion: fa && q.fan ? fa : null };
  });
}
const tasDe = (liste, n, centre, rayon, h, graine, extra = {}) => {          // objets posés en tas (maisons, tentes…)
  const r = hasard(graine), out = [];
  for (let k = 0; k < n; k++) {
    const a = r() * 6.283, d = Math.sqrt(r()) * rayon;
    out.push({ e: liste[k % liste.length], h: h * (0.8 + r() * 0.4), x: centre[0] + Math.cos(a) * d, z: centre[1] + Math.sin(a) * d * 0.8, ...extra });
  }
  return out;
};

// ---------------------------------------------------------------- effets
function feu(x, z, h, t, ph = 0) {                    // flammes qui dansent + fumée qui monte
  const out = [];
  for (let k = 0; k < 3; k++) {
    const s = 0.75 + 0.25 * Math.sin(t * 11 + ph + k * 2.1);
    out.push({ e: "🔥", h: h * s, x: x + (k - 1) * h * 0.25, z: z + 0.5 * k, ecrase: 0.9 + 0.2 * Math.sin(t * 13 + k + ph), ombre: false });
  }
  return out;
}
function fumee(cx, P, x, z, t, taille, ph = 0, noire = false) {
  for (let k = 0; k < 7; k++) {
    const age = ((t * 0.35 + k / 7 + ph) % 1), p = P(x + age * 6 + Math.sin(k + ph) * 2, z, 4 + age * taille * 2.4); if (!p) continue;
    cx.fillStyle = noire ? `rgba(40,36,34,${0.42 * (1 - age)})` : `rgba(120,115,110,${0.34 * (1 - age)})`;
    cx.beginPath(); cx.arc(p.x, p.y, (taille * 0.25 + age * taille * 0.7) * p.s, 0, 6.283); cx.fill();
  }
}
function voleeDeFleches(cx, P, A, B, t, t0, periode, n, graine) {   // flèches qui partent en arc et retombent
  const r = hasard(graine);
  const decal = [...Array(n)].map(() => [r() * periode, (r() - 0.5) * 10, (r() - 0.5) * 8]);
  cx.save(); cx.strokeStyle = "rgba(30,22,14,.85)"; cx.lineCap = "round";
  for (const [dt, ox, oz] of decal) {
    const u = ((t - t0 - dt) % periode) / periode; if (t - t0 - dt < 0 || u < 0) continue;
    const pt = v => P(mix(A[0] + ox, B[0] + ox * 0.4, v), mix(A[1] + oz, B[1] + oz * 0.4, v), Math.sin(Math.PI * v) * 28);
    const a = pt(u), b = pt(Math.min(1, u + 0.04)); if (!a || !b) continue;
    cx.lineWidth = Math.max(1.5, 0.35 * a.s); cx.beginPath(); cx.moveTo(a.x, a.y); cx.lineTo(b.x, b.y); cx.stroke();
  }
  cx.restore();
}
function pierres(cx, P, A, B, t, t0, periode, graine) {     // boulets des catapultes / trébuchets, en arc haut
  const r = hasard(graine);
  for (let k = 0; k < 3; k++) {
    const dt = r() * periode, u = ((t - t0 - dt) % periode) / periode; if (t - t0 - dt < 0) continue;
    const p = P(mix(A[0], B[0], u), mix(A[1], B[1], u), 5 + Math.sin(Math.PI * u) * 24); if (!p) continue;
    cx.fillStyle = "#3b3530"; cx.beginPath(); cx.arc(p.x, p.y, Math.max(2.5, 1.1 * p.s), 0, 6.283); cx.fill();
  }
}
function poussiere(cx, P, items, t) {                 // nuage de poussière derrière ce qui galope
  cx.save();
  for (let k = 0; k < items.length; k += 3) {
    const it = items[k]; if (!it.bob) continue;
    const p = P(it.x + (it.flip ? -3 : 3), it.z + 1); if (!p) continue;
    cx.fillStyle = `rgba(190,165,120,${0.16 + 0.08 * Math.sin(t * 5 + k)})`;
    cx.beginPath(); cx.arc(p.x, p.y - 4, 4.5 * p.s, 0, 6.283); cx.fill();
  }
  cx.restore();
}
function eclat(cx, P, x, z, t, t0, taille = 14) {     // le choc : un éclair blanc + 💥
  const u = t - t0; if (u < 0 || u > 1.4) return [];
  const p = P(x, z); if (p && u < 0.35) {
    cx.save(); cx.globalAlpha = 0.55 * (1 - u / 0.35); cx.fillStyle = "#fff8d0"; cx.beginPath(); cx.arc(p.x, p.y - 30, (30 + 240 * u) * p.s / 8, 0, 6.283); cx.fill(); cx.restore();
  }
  return [{ e: "💥", h: taille * (0.6 + 0.6 * ease.sortie(borne(u / 0.4))), x, z: z + 0.5, alpha: 1 - borne((u - 0.9) / 0.5), lift: 3, ombre: false }];
}

// ---------------------------------------------------------------- les recettes (une par plan)
// Chaque recette rend { scene(t, duree) → liste de figurines, effets(cx, P, t, duree), ancres: {chef, cible} → [x, z, haut] }.
function recette(sc) {
  const v = sc.variante || 0, gv = v * 13, cote = v % 2 ? -1 : 1;
  const C = sc.composition || {};
  const an = Number.isFinite(sc.an) ? sc.an : (() => { const m = /(\d+)/.exec(String(sc.annee || "")); return m ? (/av/.test(sc.annee) ? -m[1] : +m[1]) : 1200; })();
  // (14/12) cultures : celle du PEUPLE du récit (armée, chef, camp) et celle du LIEU (ville, habitants, adversaire)
  const cN = sc.culture || (sc.moderne ? "moderne" : sc.asie_est ? "chine" : an < 500 ? "antique" : an < 1500 ? "europe_medievale" : "europe_moderne");
  const cL = sc.culture_lieu || cN;
  const nous = couleur(sc.couleur || "rouge"), eux = couleur(sc.adversaire || "bleu");
  const sens = /OUEST/.test(sc.direction || "") ? -1 : /EST/.test(sc.direction || "") ? 1
    : Number.isFinite(sc.cap) ? (Math.sin(sc.cap * Math.PI / 180) >= 0 ? 1 : -1) : cote;
  const R = { fig: [], fx: [], sol: [], ancres: {}, besoins: [], cultures: [cN, cL] };   // sol = dessiné SOUS les figurines
  const D = (nom, teinte) => { R.besoins.push([nom, teinte]); return `${nom}|${teinte}`; };   // pièce de maquette (game-icons)
  const K = (cul, nom, i = 0, col = null) => {        // figurine d'époque (kit.js), rangée avec les pièces
    const cle = `kit|${cul}|${nom}|${i}|${an}|${col}`; if (!PIECES.has(cle)) PIECES.set(cle, figure(cul, nom, i, an, col)); return cle;
  };
  const KS = (cul, nom, n = 4) => [...Array(n)].map((_, i) => K(cul, nom, i));
  const cav = KS(cN, "cavalier"), fant = KS(cN, "fantassin"), cavE = KS(cL, "cavalier"), fantE = KS(cL, "fantassin");
  const maisons = KS(cL, "maison", 3), gens = KS(cL, "personne", 5), tentes = KS(cN, "tente", 3);
  const couronne = ["europe_medievale", "europe_moderne", "antique", "chine", "steppe"].includes(cN);   // insigne du pouvoir de SA culture
  const steppe = cN === "steppe", canon = cN === "moderne" || cN === "europe_moderne" || an >= 1450;
  const n = Math.max(12, Math.min(48, sc.armee || 28));
  const fixe = liste => R.fig.push(() => liste);
  const anim = f => R.fig.push(f);
  const villeEn = (x, z, graine) => {
    fixe([{ d: K(cL, "ville", v), e: "", h: 36, x, z }, ...tasDe(maisons, 14, [x, z + 6], 26, 12, graine).map(q => ({ ...q, d: q.e, e: "" })),
          ...[-24, -8, 8, 24].map(dx => ({ d: K(cL, "rempart"), e: "", h: 10, x: x + dx, z: z + 17 + Math.abs(dx) * 0.15 }))]);
    return [x, z];
  };
  const chefCheval = (a, k) => t => { const u = a(t)[k]; return [{ ...u, d: K(cN, "chef_cavalier"), e: "", h: u.h * 1.12, z: u.z + 0.2, fanion: null }]; };
  const etendards = (pos, col) => pos.map(([x, z]) => ({ d: K(cN, "etendard", 0, col), e: "", h: 15, x, z }));
  switch (sc.plan) {
    case "accroche": {      // A1 : la charge, droit vers la caméra (de biais), poussière
      const a = armee({ n: 40, rangs: 5, x: -30 * cote, z: -70, versX: 34 * cote, versZ: 95, t0: 0, t1: 4.5, d: cav, h: 8, flip: cote > 0, fanion: steppe ? null : nous, graine: 3 + gv });
      anim(a); anim(chefCheval(a, 37)); R.fx.push((cx, P, t) => poussiere(cx, P, a(t), t));
      if (steppe) anim(t => a(t).filter((_, i) => i % 9 === 4).map(u => ({ d: K(cN, "etendard", 0, nous), e: "", h: 13, x: u.x + 1, z: u.z - 0.5, bob: u.bob, flip: u.flip })));
      R.ancres.chef = t => { const u = a(t)[20]; return [u.x, u.z, 10]; };
      break;
    }
    case "chevauchee": case "invasion": case "traversee": {
      const a = armee({ n, rangs: 4, x: -48 * sens, z: -10 + (v % 3) * 6, versX: 92 * sens, versZ: -14, t0: 0.2, t1: 6.5, d: cav, h: 7.5,
                        flip: sens > 0, fanion: steppe ? null : nous, graine: 5 + gv });
      const tete = n - 1 - Math.floor(n / 8);        // le chef galope en tête de colonne
      anim(a); anim(chefCheval(a, sens > 0 ? n - 1 : 0)); R.fx.push((cx, P, t) => poussiere(cx, P, a(t), t));
      anim(t => a(t).filter((_, i) => i % 7 === 3).map(u => ({ d: K(cN, "etendard", 0, nous), e: "", h: 12, x: u.x + 1, z: u.z - 0.5, bob: u.bob, flip: u.flip })));
      if (sc.plan === "invasion") {        // les villages sur le passage brûlent seulement si le texte le dit (composition)
        const vill = [[30 * sens, -30], [10 * sens, -48], [52 * sens, -16]];
        fixe(vill.flatMap(([x, z], i) => tasDe(maisons, 4, [x, z], 7, 10, 40 + i + gv).map(q => ({ ...q, d: q.e, e: "" }))));
        if (C.feu !== false) { anim(t => vill.flatMap(([x, z], i) => (t > 2 + i * 0.8 ? feu(x, z + 2, 9, t, i) : []))); R.fx.push((cx, P, t) => vill.forEach(([x, z], i) => t > 2 + i * 0.8 && fumee(cx, P, x, z, t, 10, i * 0.3, true))); }
      }
      if (sc.plan === "traversee") fixe(tasDe([K("nature", "montagne", 0), K("nature", "montagne", 1), K("nature", "sapin", 0)], 12, [0, -120], 90, 30, 70 + gv).map(q => ({ ...q, d: q.e, e: "" })));
      R.ancres.chef = t => { const u = a(t)[Math.min(n - 1, tete)]; return [u.x, u.z, 10]; };
      break;
    }
    case "siege": case "soumission": {
      const c = villeEn(0, -18, 90 + gv);
      const a = armee({ n, rangs: 4, x: -46 * cote, z: 8, versX: 18 * cote, versZ: -4, t0: 0, t1: 3.5, d: cav, h: 7, flip: cote > 0, fanion: steppe ? null : nous, graine: 7 + gv });
      const b = armee({ n: 16, rangs: 2, x: 40 * cote, z: 10, versX: -12 * cote, t0: 0.4, t1: 3.8, d: fant, h: 6.5, flip: cote < 0, fanion: steppe ? null : nous, graine: 9 + gv });
      anim(a); anim(b); fixe(tasDe(tentes, 8, [-30 * cote, 24], 12, 9, 30 + gv).map(q => ({ ...q, d: q.e, e: "" })));
      fixe(etendards([[-36 * cote, 16], [36 * cote, 18]], nous));
      if (sc.plan === "siege") {
        const engin = canon ? "cannon" : an < 1150 && cN !== "chine" && cN !== "steppe" ? "catapult" : "trebuchet";
        const engins = [[-30 * cote, 14, engin], [-14 * cote, 18, canon ? "cannon" : "catapult"], [24 * cote, 16, canon ? "cannon" : an < 1150 ? "ballista" : "trebuchet"]];
        fixe(engins.map(([x, z, nm]) => ({ d: D(nm, "bois"), e: "", h: 11, x, z, flip: x > 0 })));
        R.fx.push((cx, P, t) => engins.forEach(([x, z], i) => pierres(cx, P, [x, z - 2], [c[0] + (i - 1) * 6, c[1] + 4], t, 0.8 + i * 0.4, 2.2, 7 + i + gv)));
        if (!canon) anim(t => [{ d: D("siege-tower", "bois"), e: "", h: 16, x: mix(-22 * cote, -9 * cote, ease.douce(borne((t - 0.5) / 4))), z: c[1] + 13 },
                   { d: D("siege-ram", "bois"), e: "", h: 8, x: mix(10 * cote, 3 * cote, ease.douce(borne((t - 0.8) / 3.5))), z: c[1] + 17,
                     bob: Math.max(0, Math.sin(t * 6)) * 0.4 }]);
        R.fx.push((cx, P, t) => voleeDeFleches(cx, P, [-28 * cote, 6], [c[0], c[1]], t, 1.2, 1.6, 26, 3 + gv));
        const forts = C.feu ? 3 : 1;
        anim(t => [...Array(forts)].flatMap((_, i) => t > 2.2 + i * 0.7 ? feu(c[0] + (i - 1) * 10, c[1] + 4, 12, t, i) : []));
        R.fx.push((cx, P, t) => { for (let i = 0; i < forts; i++) if (t > 2.2 + i * 0.7) fumee(cx, P, c[0] + (i - 1) * 10, c[1], t, 12, i * 0.27, true); });
      } else {      // soumission : les notables sortent de la ville et s'agenouillent devant le vainqueur
        const env = [...Array(6)].map((_, i) => [c[0] + (i - 2.5) * 4, c[1] + 22 + (i % 2) * 2]);
        anim(t => env.map(([x, z], i) => { const u = borne((t - 1.2 - i * 0.15) / 1.4);
          return { d: u < 1 ? K(cL, "personne", i) : K(cL, "agenouille", i), e: "", h: 5.5, x: mix(c[0], x, ease.douce(u)), z: mix(c[1] + 16, z, ease.douce(u)), alpha: borne((t - 1.0 - i * 0.15) / 0.4), flip: cote < 0 }; }));
      }
      R.ancres.chef = t => { const u = a(t)[Math.floor(n / 2)]; return [u.x, u.z, 10]; };
      R.ancres.cible = () => [c[0], c[1], 30];
      break;
    }
    case "bataille": {
      const a = armee({ n, rangs: 4, x: -58 * cote, z: -4, versX: 46 * cote, t0: 0.2, t1: 3.2, d: cav, h: 7.5, flip: cote > 0, fanion: steppe ? null : nous, graine: 11 + gv });
      const b = armee({ n: Math.round(n * 0.9), rangs: 4, x: 56 * cote, z: -6, versX: -44 * cote, t0: 0.2, t1: 3.2,
                        d: v % 2 ? fantE : cavE, h: 7.2, flip: cote < 0, fanion: eux, graine: 13 + gv });
      anim(a); anim(b);
      anim(t => [[a(t)[1], cN, nous], [b(t)[1], cL, eux]].map(([u, cul, col]) => ({ d: K(cul, "etendard", 0, col), e: "", h: 14, x: u.x, z: u.z - 4, flip: u.flip })));
      anim(t => [0, 1, 2, 3].flatMap(i => eclat(null, () => null, (i - 1.5) * 9, -5 + (i % 2) * 6, t, 3.0 + i * 0.45, 12)));
      R.fx.push((cx, P, t) => { poussiere(cx, P, a(t), t); poussiere(cx, P, b(t), t); [0, 1, 2, 3].forEach(i => eclat(cx, P, (i - 1.5) * 9, -5 + (i % 2) * 6, t, 3.0 + i * 0.45)); });
      if (cN !== "moderne") R.fx.push((cx, P, t) => voleeDeFleches(cx, P, [-44 * cote, -6], [30 * cote, -4], t, 0.6, 1.8, steppe ? 30 : 14, 17 + gv));
      R.ancres.chef = t => { const u = a(t)[Math.floor(n / 2)]; return [u.x, u.z, 10]; };
      R.ancres.cible = t => { const u = b(t)[Math.floor(n / 2)]; return [u.x, u.z, 10]; };
      break;
    }
    case "rassemblement": case "couronnement": case "enfance": {
      const camp = C.decor === "ville" ? null : [0, -20];
      if (camp) fixe([...tasDe(tentes, sc.plan === "enfance" ? 8 : 22, camp, 46, 10, 20 + gv).map(q => ({ ...q, d: q.e, e: "" })),
                      { d: K(cN, "grande_tente"), e: "", h: 22, x: 0, z: -34 }]);
      else villeEn(0, -42, 21 + gv);
      // la foule qui se rassemble autour du chef (gens de SON peuple : guerriers et habitants)
      const pf = [...KS(cN, "personne", 3), ...KS(cN, "fantassin", 2)];
      const fo = hasard(60 + gv), foule = [...Array(sc.plan === "enfance" ? 6 : 34)].map((_, k) => {
        const a = fo() * 6.283, d = 12 + fo() * 22; return { a, d, k, ph: fo() * 6 };
      });
      const sacre = sc.plan === "couronnement";
      anim(t => foule.map(g => {
        const u = ease.sortie(borne((t - 0.2 - g.ph * 0.1) / 1.6)), incline = sacre && t > 2.2 + g.ph * 0.05;
        return { d: incline ? K(cN, "agenouille", g.k % 4) : pf[g.k % pf.length], e: "", h: 5.5, x: Math.cos(g.a) * mix(g.d + 30, g.d, u),
                 z: -6 + Math.sin(g.a) * mix(g.d + 20, g.d, u) * 0.7, alpha: u, flip: Math.cos(g.a) < 0,
                 bob: incline ? 0 : Math.abs(Math.sin(t * 3 + g.ph)) * 0.4 };
      }));
      const centre = [0, -6];
      if (sacre) {
        // le chef sur le siège du pouvoir de SA culture (feutre blanc du kurultaï, trône du dragon, trône d'Europe…)
        fixe([{ d: K(cN, "trone"), e: "", h: 15, x: centre[0], z: centre[1] - 3 }, { d: K(cN, "chef"), e: "", h: 11, x: centre[0], z: centre[1] }]);
        if (steppe) fixe(etendards([...Array(9)].map((_, i) => [centre[0] + (i - 4) * 5, centre[1] - 12 - Math.abs(i - 4) * 1.2]), "#f2ede2"));   // les 9 étendards blancs
        else if (couronne) anim(t => { const u = ease.sortie(borne((t - 1.4) / 1.2)); return [{ d: K(cN, "insigne"), e: "", h: 7, x: centre[0], z: centre[1] + 0.2, lift: mix(30, 11, u), alpha: borne((t - 1.2) / 0.3), ombre: false }]; });
        anim(t => (t > 2.6 ? [{ e: "✨", h: 8 + 2 * Math.sin(t * 6), x: centre[0] + 5, z: centre[1], lift: 12, ombre: false }] : []));
        if (C.defile) anim(armee({ n: 16, rangs: 2, x: -50, z: 16, versX: 100, t0: 0.5, t1: 7, d: cav, h: 6.5, flip: true, fanion: steppe ? null : nous, graine: 31 + gv }));
      } else if (sc.plan === "enfance") {
        anim(t => [{ d: t < 2.4 ? K(cN, "bebe") : K(cN, "enfant"), e: "", h: t < 2.4 ? 7 : 9, x: centre[0], z: centre[1], alpha: 1 },
                   { d: K(cN, "personne", 1), e: "", h: 7, x: centre[0] - 6, z: centre[1] - 1 },
                   { d: K(cN, "cheval", 1), e: "", h: 10, x: centre[0] + 12, z: centre[1] + 2, alpha: borne((t - 2.6) / 0.6) }]);
      } else {
        fixe([{ d: K(cN, "chef"), e: "", h: 9, x: centre[0], z: centre[1] }, ...etendards([[-6, centre[1] - 2], [6, centre[1] - 2]], nous)]);
      }
      R.ancres.chef = () => [centre[0], centre[1], 14];
      break;
    }
    case "mort": {
      fixe([...tasDe(tentes, 16, [0, -24], 40, 9, 40 + gv).map(q => ({ ...q, d: q.e, e: "" })), { d: K(cN, "grande_tente"), e: "", h: 20, x: 0, z: -30 }]);
      fixe([{ d: K(cN, "catafalque"), e: "", h: 10, x: 0, z: -4 }]);
      fixe([...Array(18)].map((_, k) => { const a = k / 18 * 6.283; return { d: K(cN, k % 3 ? "agenouille" : "personne", k % 4), e: "", h: 5.5, x: Math.cos(a) * 14, z: -4 + Math.sin(a) * 9, flip: Math.cos(a) < 0 }; }));
      const feux = [[-9, 3], [9, 3]];
      fixe(feux.map(([x, z]) => ({ d: K(cN, "brasero"), e: "", h: 5, x, z })));
      anim(t => feux.flatMap(([x, z], k) => [{ e: "🔥", h: 3.4 + 0.4 * Math.sin(t * 7 + k), x, z: z + 0.1, lift: 3.4, ombre: false, alpha: borne((t - 0.5 - k * 0.3) / 0.5) }]));
      if (steppe) fixe(etendards([[-14, -12], [14, -12]], "#2a2018"));   // étendards noirs du deuil (tug de guerre)
      if (C.campagne) anim(armee({ n: 20, rangs: 2, x: -60 * cote, z: -46, versX: 20 * cote, t0: 0, t1: 6, d: cav, h: 6, flip: cote > 0, fanion: steppe ? null : nous, graine: 43 + gv, galop: false }));
      R.ancres.chef = () => [0, -4, 10];
      break;
    }
    case "chute": {
      const c = [0, -16];
      fixe(tasDe(maisons, 12, [c[0], c[1] + 6], 26, 12, 50 + gv).map(q => ({ ...q, d: q.e, e: "" })));
      anim(t => {      // la grande ville s'effondre : elle penche, s'enfonce, devient ruine
        const u = Math.pow(borne((t - 1.0) / 2.2), 2);
        return [{ e: "", d: u < 0.85 ? K(cL, "ville", v) : K(cL, "ruine"), h: 36 * (1 - 0.35 * u), x: c[0], z: c[1], rot: 0.22 * u * cote, ecrase: 1 - 0.25 * u },
                ...(t > 1.4 ? feu(c[0] - 6, c[1] + 3, 11, t, 1) : []), ...(t > 2.0 ? feu(c[0] + 8, c[1] + 5, 9, t, 2) : [])];
      });
      R.fx.push((cx, P, t) => { if (t > 1.2) { fumee(cx, P, c[0], c[1], t, 16, 0, true); fumee(cx, P, c[0] + 8, c[1] + 4, t, 10, 0.5, true); } });
      R.ancres.chef = () => [c[0], c[1], 30];
      break;
    }
    case "partage": {
      const coins = [[-28, -28, "rouge"], [28, -28, "bleu"], [-28, 18, "vert"], [28, 18, "jaune"]];
      R.sol.push((cx, P, t) => {     // le territoire se découpe en 4 couleurs, les traits se tracent
        const u = ease.sortie(borne((t - 0.4) / 1.6));
        coins.forEach(([x, z, c]) => { const a = P(x - 26, z - 22), b = P(x + 26, z + 22); if (!a || !b) return;
          cx.save(); cx.globalAlpha = 0.28 * u; cx.fillStyle = couleur(c);
          const p1 = P(x - 26, z - 22), p2 = P(x + 26, z - 22), p3 = P(x + 26, z + 22), p4 = P(x - 26, z + 22);
          cx.beginPath(); cx.moveTo(p1.x, p1.y); cx.lineTo(p2.x, p2.y); cx.lineTo(p3.x, p3.y); cx.lineTo(p4.x, p4.y); cx.fill(); cx.restore(); });
        cx.save(); cx.strokeStyle = "#fff"; cx.lineWidth = 5; cx.setLineDash([18, 12]);
        const h1 = P(-56, -5), h2 = P(mix(-56, 56, u), -5), v1 = P(0, -52), v2 = P(0, mix(-52, 42, u));
        cx.beginPath(); cx.moveTo(h1.x, h1.y); cx.lineTo(h2.x, h2.y); cx.moveTo(v1.x, v1.y); cx.lineTo(v2.x, v2.y); cx.stroke(); cx.restore();
      });
      anim(t => coins.map(([x, z, c], i) => ({ d: K(cN, "etendard", 0, couleur(c)), e: "", h: 13 * ease.sortie(borne((t - 1.6 - i * 0.35) / 0.5)), x, z })));
      anim(t => coins.map(([x, z], i) => ({ d: K(cN, "cavalier", i), e: "", h: 7, x: x + 5, z: z + 1, alpha: borne((t - 2.0 - i * 0.35) / 0.4) })));
      break;
    }
    case "fondation": case "apogee": {
      const c = [0, -16];
      if (sc.plan === "fondation") anim(t => { const u = borne((t - 0.6) / 2.6), r = hasard(80 + gv);
        return [{ d: u < 0.4 ? K(cL, "echafaudage") : K(cL, "ville", v), e: "", h: 28 * (0.6 + 0.4 * u), x: c[0], z: c[1] },
                ...[...Array(16)].map((_, k) => { const a = r() * 6.283, d = 12 + r() * 22; return { d: maisons[k % maisons.length], e: "", h: 11 * ease.sortie(borne(u * 1.6 - k / 16)), x: c[0] + Math.cos(a) * d, z: c[1] + 6 + Math.sin(a) * d * 0.7 }; })]; });
      else {
        villeEn(c[0], c[1], 81 + gv); fixe(tasDe([K(cL, "ville", v + 1), ...maisons], 10, [0, -40], 80, 16, 82 + gv).map(q => ({ ...q, d: q.e, e: "" })));
        anim(t => [...(couronne ? [{ d: K(cN, "insigne"), e: "", h: 16 + Math.sin(t * 2) * 0.6, x: c[0], z: c[1] + 2, lift: 22, ombre: false, alpha: borne((t - 0.6) / 0.6) }] : []),
                   { d: K(cN, "coffre"), e: "", h: 9, x: c[0] + 18, z: c[1] + 12, alpha: borne((t - 1.6) / 0.6) }]);
      }
      R.ancres.chef = () => [c[0], c[1], 30];
      break;
    }
    case "flotte": {
      R.sol.push((cx, P, t) => {      // la mer : bande bleue qui ondule sur la carte
        const a = P(-200, -60), b = P(200, -60), c = P(200, 40), d = P(-200, 40); if (!a || !c) return;
        cx.save(); cx.fillStyle = "rgba(40,110,170,.62)"; cx.beginPath(); cx.moveTo(a.x, a.y); cx.lineTo(b.x, b.y); cx.lineTo(c.x, c.y); cx.lineTo(d.x, d.y); cx.fill();
        cx.strokeStyle = "rgba(255,255,255,.35)"; cx.lineWidth = 2;
        for (let k = 0; k < 14; k++) { const z = -55 + k * 7, p = P(-60 + ((t * 6 + k * 23) % 120), z); if (p) { cx.beginPath(); cx.arc(p.x, p.y, 10 * p.s / 6, Math.PI * 1.1, Math.PI * 1.9); cx.stroke(); } }
        cx.restore();
      });
      const navire = K(cN, "bateau", 0, nous);
      const a = armee({ n: 16, rangs: 3, x: -46 * sens, z: -16, versX: 80 * sens, t0: 0, t1: 7, d: [navire], h: 14, ecart: 11, flip: sens > 0, graine: 91 + gv, galop: false });
      anim(t => a(t).map((q, i) => ({ ...q, bob: Math.sin(t * 2.2 + i) * 0.5, rot: Math.sin(t * 1.7 + i) * 0.04, ombre: false })));
      R.ancres.chef = t => { const u = a(t)[8]; return [u.x, u.z, 14]; };
      break;
    }
    case "commerce": {
      // bête de bât de l'époque : chameau (route de la soie, désert), cheval de bât (Europe), porteurs (Amériques avant 1520)
      const chameaux = ["steppe", "chine", "islam", "sahel", "antique"].includes(cN), porteurs = cN === "amerique";
      const bete = chameaux ? { e: ["steppe", "chine"].includes(cN) ? "🐫" : "🐪" } : { e: "", d: porteurs ? KS(cN, "personne", 3) : KS(cN, "cheval", 3) };
      const a = armee({ n: 12, rangs: 1, x: -60 * sens, z: -8, versX: 110 * sens, t0: 0, t1: 8, ...bete, h: porteurs ? 6 : 8, ecart: 7, flip: sens > 0, graine: 95 + gv, galop: false });
      anim(t => a(t).map((q, i) => ({ ...q, bob: Math.abs(Math.sin(t * 4 + i)) * 0.5 })));
      anim(t => a(t).filter((_, i) => porteurs || i % 3 === 1).map(q => ({ d: K(cN, "ballot"), e: "", h: porteurs ? 3 : 4, x: q.x, z: q.z + 0.1, lift: porteurs ? 5 : 6.5, ombre: false })));
      anim(t => a(t).filter((_, i) => i % 4 === 0).map(q => ({ d: K(cN, "personne", 2), e: "", h: 5.5, x: q.x - 3 * sens, z: q.z + 1.5, flip: q.flip })));
      fixe([...tasDe(maisons, 6, [-64 * sens, -20], 10, 10, 96 + gv), ...tasDe(maisons, 6, [64 * sens, -24], 10, 10, 97 + gv)].map(q => ({ ...q, d: q.e, e: "" })));
      break;
    }
    case "revolte": {
      const c = villeEn(0, -30, 98 + gv);
      const r = hasard(99 + gv), ins = KS(cL, "insurge", 4), foule = [...Array(30)].map((_, i) => [r() * 70 - 35, 18 + r() * 16, r() * 6, i]);
      anim(t => foule.map(([x, z, ph, i]) => ({ d: ins[i % 4], e: "", h: 6, x: mix(x, x * 0.5, borne(t / 5)), z: mix(z, z - 22, borne(t / 5)), bob: Math.abs(Math.sin(t * 6 + ph)) * 0.8 })));
      anim(t => (t > 2.5 ? feu(c[0] + 8, c[1] + 6, 10, t, 0) : []));
      R.fx.push((cx, P, t) => { if (t > 2.5) fumee(cx, P, c[0] + 8, c[1] + 4, t, 10, 0.2, true); });
      R.ancres.cible = () => [c[0], c[1], 30];
      break;
    }
    case "epidemie": {      // la maladie : malades couchés, proches agenouillés, miasmes sombres (jamais un microbe moderne)
      villeEn(0, -20, 100 + gv);
      const r = hasard(101 + gv), pos = [...Array(12)].map(() => [r() * 60 - 30, r() * 18 + 2]);
      anim(t => pos.flatMap(([x, z], i) => { const a = borne((t - 0.4 - i * 0.18) / 0.6);
        return [{ d: K(cL, "malade"), e: "", h: 7, x, z, alpha: a }, ...(i % 2 ? [{ d: K(cL, "agenouille", i), e: "", h: 5.5, x: x + 5, z: z - 0.5, alpha: a, flip: true }] : [])]; }));
      R.fx.push((cx, P, t) => { for (let k = 0; k < 5; k++) fumee(cx, P, -30 + k * 15, -14, t * 0.6, 14, k * 0.2, true); });
      break;
    }
    case "traite": {        // deux chefs face à face, le traité sur la table, chaque camp avec ses étendards
      fixe([{ d: K(cN, "table"), e: "", h: 9, x: 0, z: -4 }, { d: K(cN, "chef"), e: "", h: 9, x: -9, z: -3, flip: true },
            { d: K(cL === cN ? cN : cL, "chef"), e: "", h: 9, x: 9, z: -3 },
            { d: K(cN, "etendard", 0, nous), e: "", h: 14, x: -18, z: -7 }, { d: K(cL, "etendard", 0, eux), e: "", h: 14, x: 18, z: -7 }]);
      anim(t => [{ e: "", d: D("scroll-quill", "toile"), h: 7, x: 0, z: -2, lift: 8, ombre: false, alpha: borne((t - 0.5) / 0.5) }]);
      fixe([...tasDe(tentes, 6, [-24, -26], 16, 8, 110 + gv), ...tasDe(KS(cL, "tente", 3), 6, [24, -26], 16, 8, 111 + gv)].map(q => ({ ...q, d: q.e, e: "" })));
      R.ancres.chef = () => [-9, -3, 12];
      break;
    }
    default: break;
  }
  // décor du terrain selon le biome (touffes, arbres, rochers dessinés), toujours au même endroit
  const B = BIOMES[sc.biome] || BIOMES.steppe, rd = hasard(200 + (sc.graine || 1));
  const decos = B[2].map((nm, i) => K("nature", nm, i));
  const deco = [...Array(150)].map((_, i) => ({ d: decos[i % decos.length], e: "", h: 3.5 + rd() * 3, x: rd() * 220 - 110, z: rd() * 250 - 240 }))
    .filter(d => Math.abs(d.x) > 44 || d.z < -64);
  R.fig.unshift(() => deco);
  return R;
}

function grainFixe() {                                // grain toujours le même (graine fixe), 4 positions qui tournent
  const k = document.createElement("canvas"); k.width = W + 256; k.height = H + 256; const c = k.getContext("2d"), r = hasard(4242);
  const im = c.createImageData(k.width, k.height);
  for (let i = 0; i < im.data.length; i += 4) { const v = 110 + r() * 145; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
  c.putImageData(im, 0, 0); return k;
}

function etiquette(cx, x, y, texte, coul, dessous = false) {
  cx.save(); cx.font = "800 34px Poppins, sans-serif"; const w = cx.measureText(texte).width + 36, hb = 54;
  const bx = Math.max(60, Math.min(W - 173 - w, x - w / 2))   /* zones sûres de TikTok (13/12) */, by = Math.max(300, Math.min(1300, dessous ? y + 60 : y - 120));
  cx.strokeStyle = "rgba(255,255,255,.85)"; cx.lineWidth = 3; cx.beginPath(); cx.moveTo(x, y); cx.lineTo(Math.max(bx + 10, Math.min(bx + w - 10, x)), dessous ? by : by + hb); cx.stroke();
  cx.beginPath(); cx.arc(x, y, 7, 0, 6.283); cx.fillStyle = coul; cx.fill(); cx.stroke();
  cx.fillStyle = "rgba(12,16,30,.82)"; cx.beginPath(); cx.roundRect(bx, by, w, hb, 14); cx.fill();
  cx.fillStyle = coul; cx.fillRect(bx, by + 10, 6, hb - 20);
  cx.fillStyle = "#fff"; cx.textBaseline = "middle"; cx.shadowColor = "rgba(0,0,0,.6)"; cx.shadowBlur = 6; cx.fillText(texte, bx + 22, by + hb / 2 + 1);
  cx.restore();
}

// ---------------------------------------------------------------- la scène
export async function creerTableau(sc, couche) {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const M = MOMENTS[sc.moment] || MOMENTS.jour, g = await carteAuSol(sc), R = recette(sc);
  await Promise.all(R.besoins.map(([n, c]) => piece(n, c)));
  try { await document.fonts.load('900 84px "Cinzel"'); } catch (e) { /* Poppins reste */ }
  const grain = grainFixe();
  const v = sc.variante || 0, cote = [1, -1, 0.5, -0.5, 0][v % 5];
  const ancres = [];
  if (sc.chef && R.ancres.chef) ancres.push([sc.chef, R.ancres.chef, "#f5c518", false]);
  if (sc.cible && R.ancres.cible) ancres.push([sc.cible, R.ancres.cible, "#e74c3c", true]);
  const carton = sc.titre_lieu || sc.annee ? el("div", "carton-lieu", couche,
    `${sc.titre_lieu ? `<b>${echapper(sc.titre_lieu)}</b>` : ""}${sc.annee ? `<i>${echapper(sc.annee)}</i>` : ""}` +
    (sc.direction ? `<span>${/OUEST/.test(sc.direction) ? "⟵ " : ""}${echapper(sc.direction)}${/OUEST/.test(sc.direction) ? "" : " ⟶"}</span>` : "")) : null;
  const flash = el("div", "flash-plongee", couche);
  return (t, duree) => {
    const camX = cote * 12 - cote * 0.9 * t;          // A10 : plan d'ensemble FIXE, simple glissement de côté
    const P = projeteur(camX);
    globalThis.__plongee = { plan: sc.plan, rendu: "motion", camX };
    dessinerCiel(cx, t, M, sc.graine || 1);
    dessinerSol(cx, g, camX, M);
    for (const f of R.sol) f(cx, P, t, duree);
    const items = R.fig.flatMap(f => f(t, duree)).filter(Boolean);
    items.sort((a, b) => a.z - b.z);                  // du plus loin au plus proche
    for (const it of items) figurine(cx, P, it);
    for (const f of R.fx) f(cx, P, t, duree);
    // étalonnage chaud de maquette + grain de pellicule (fabriqués ici : aucune licence)
    cx.save(); cx.globalCompositeOperation = "soft-light"; cx.fillStyle = "rgba(255,214,160,.22)"; cx.fillRect(0, 0, W, H); cx.restore();
    cx.save(); cx.globalAlpha = 0.07; const o = Math.floor(t * 30) % 4; cx.drawImage(grain, -o * 37 % 256, -o * 53 % 256); cx.restore();
    // vignette de cinéma (l'œil va au centre)
    const vg = cx.createRadialGradient(W / 2, H * 0.5, H * 0.28, W / 2, H * 0.5, H * 0.78);
    vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.42)"); cx.fillStyle = vg; cx.fillRect(0, 0, W, H);
    const va = borne((t - 1.1) / 0.4) * (1 - borne((t - (duree - 0.7)) / 0.4));
    if (va > 0.01) for (const [txt, f, col, dessous] of ancres) {
      const [x, z, h] = f(t), p = P(x, z, h); if (!p || p.x < 40 || p.x > W - 40) continue;
      cx.globalAlpha = va; etiquette(cx, p.x, p.y, txt, col, dessous); cx.globalAlpha = 1;
    }
    flash.style.opacity = String(0.85 * (1 - borne(t / 0.35)));
    if (carton) {
      const a = borne((t - 0.45) / 0.35) * (1 - borne((t - 2.9) / 0.4));
      carton.style.opacity = String(a); carton.style.transform = `translate(-50%, ${(1 - a) * 18}px) scale(${0.96 + 0.04 * a})`;
    }
  };
}
