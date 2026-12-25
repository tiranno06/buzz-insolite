// (22/12, styles validés par l'auteur : « ajoute les cinq nouveaux styles ») MOTEUR DES SCÈNES SPECTACULAIRES.
//  - creerEspace(...)  : la carte de l'Histoire devient « la nuit vue de l'espace » (ou « le duel »), avec les VRAIES
//    frontières de la scène ; les noms, trajets et repères du moteur restent posés au bon endroit (projection rendue) ;
//  - spectacle(sc, couche) : scène plein écran (bataille, volcan, ville, océan, tunnel du temps, Lune, Soleil, descente)
//    posée par robot/spectacle.py sur les phrases qui en parlent.
// Tout dépend du temps de la scène seulement. Le dessin est calculé en 540 × 960 puis agrandi ; les textes restent nets.
import { ESP, BAT, VIL, NAV, TPS, LUN, SOL, FOS, MOU, POST } from "./shaders.js";

const W = 1080, H = 1920, LW = 540, LH = 960;
const borne = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const mix = (a, b, x) => a + (b - a) * x, mix3 = (a, b, x) => a.map((v, i) => mix(v, b[i], x));
const doux = (a, b, x) => { x = borne((x - a) / (b - a)); return x * x * (3 - 2 * x); };

// ------------------------------------------------------------------ petit moteur WebGL2 partagé par toutes les scènes
let gl = null, toile = null, FB = null;
const PROG = {}, TEX = {};
function compiler(src) {
  const p = gl.createProgram();
  for (const [type, code] of [[gl.VERTEX_SHADER, "#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0,1);}"], [gl.FRAGMENT_SHADER, src]]) {
    const h = gl.createShader(type); gl.shaderSource(h, code); gl.compileShader(h);
    if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error("scène spectaculaire : " + gl.getShaderInfoLog(h));
    gl.attachShader(p, h);
  }
  gl.bindAttribLocation(p, 0, "p"); gl.linkProgram(p);
  return { p, lieux: {} };
}
function texture(w, h, interne, format, type, donnees, { mip = false, repete = false } = {}) {
  const x = gl.createTexture(); gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, x);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, interne, w, h, 0, format, type, donnees);
  if (mip) gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, repete ? gl.REPEAT : gl.CLAMP_TO_EDGE);
  return x;
}
function demarrer() {
  if (gl) return;
  toile = document.createElement("canvas"); toile.width = LW; toile.height = LH;
  gl = toile.getContext("webgl2", { preserveDrawingBuffer: true, antialias: false });
  if (!gl) throw new Error("scène spectaculaire : WebGL2 absent");
  gl.getExtension("EXT_color_buffer_float"); gl.getExtension("EXT_color_buffer_half_float"); gl.getExtension("OES_texture_float_linear");
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  let r = 1234567; const N = new Uint8Array(256 * 256 * 4);          // bruit toujours identique (aucun hasard)
  for (let i = 0; i < N.length; i++) { r = (Math.imul(r, 1103515245) + 12345) & 0x7fffffff; N[i] = r >> 16; }
  TEX.N = texture(256, 256, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, N, { repete: true });
  TEX.I = texture(LW, LH, gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT, null, { mip: true });
  FB = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, FB);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, TEX.I, 0);
}
function passe(src, u, cible, textures) {
  const P = PROG[src] || (PROG[src] = compiler(src)), lieu = k => (k in P.lieux ? P.lieux[k] : (P.lieux[k] = gl.getUniformLocation(P.p, k)));
  gl.useProgram(P.p); gl.bindFramebuffer(gl.FRAMEBUFFER, cible); gl.viewport(0, 0, LW, LH);
  Object.entries(textures).forEach(([k, x], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, x); gl.uniform1i(lieu(k), i); });
  for (const [k, v] of Object.entries({ R: [LW, LH], ...u })) {
    const l = lieu(k); if (!l) continue;
    if (k === "M") gl.uniform1i(l, v); else if (typeof v === "number") gl.uniform1f(l, v); else gl["uniform" + v.length + "fv"](l, v);
  }
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}
const ZERO = [0, 0, 0, 0];
function dessiner(cx, S, t, textures = {}) {     // une scène (S : programme, caméra, réglages) → sur le canvas 1080 × 1920
  passe(S.src, { M: 0, a: ZERO, b: ZERO, v: ZERO, fr: [9, 0, 0, 0], ce: [0.5, 0.5], ...S.u, t }, FB, { N: TEX.N, ...textures });
  gl.activeTexture(gl.TEXTURE7); gl.bindTexture(gl.TEXTURE_2D, TEX.I); gl.generateMipmap(gl.TEXTURE_2D);
  passe(POST, { t, fx: S.fx || [1, 0, 0, 0] }, null, { I: TEX.I, N: TEX.N });
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.imageSmoothingEnabled = true; cx.imageSmoothingQuality = "high";
  cx.drawImage(toile, 0, 0, W, H);
}

// ------------------------------------------------------------------ LA NUIT VUE DE L'ESPACE / LE DUEL (vraies frontières)
let NC = 1024; const PORTEE = 96;                 // carré de 1024 points ; distances gardées jusqu'à 96 points d'une frontière
function distances(dedans) {                      // distance exacte (Felzenszwalb) de chaque point au point « dedans » le plus proche
  const n = NC, INF = 1e9, g = new Float32Array(n * n), f = new Float64Array(n), v = new Int32Array(n), z = new Float64Array(n + 1), out = new Float32Array(n * n);
  for (let x = 0; x < n; x++) {
    let d = INF; for (let y = 0; y < n; y++) { d = dedans[y * n + x] ? 0 : d + 1; g[y * n + x] = d; }
    d = INF; for (let y = n - 1; y >= 0; y--) { d = dedans[y * n + x] ? 0 : d + 1; if (d < g[y * n + x]) g[y * n + x] = d; }
  }
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) { const q = Math.min(g[y * n + x], 1e4); f[x] = q * q; }
    let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
    for (let q = 1; q < n; q++) {
      let s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]);
      while (s <= z[k]) { k--; s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2 * q - 2 * v[k]); }
      k++; v[k] = q; z[k] = s; z[k + 1] = INF;
    }
    k = 0;
    for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; const e = q - v[k]; out[y * n + q] = Math.sqrt(e * e + f[v[k]]); }
  }
  return out;
}
const rgb = c => { const x = document.createElement("canvas").getContext("2d"); x.fillStyle = c; x.fillRect(0, 0, 1, 1); return [...x.getImageData(0, 0, 1, 1).data].slice(0, 3); };

const IMAGES = new Map();                         // hauteurs réelles (une image pour toute la vidéo)
async function imageDe(data) {
  if (!IMAGES.has(data)) { const im = new Image(); im.src = data; try { await im.decode(); IMAGES.set(data, im); } catch (e) { IMAGES.set(data, null); } }
  return IMAGES.get(data);
}

// `vues` : vues de début et de fin {x, y, s} de la carte ; `etats` : [{f, zones: [{p (Path2D), couleur}]}] dans l'ordre
// (le 1er = le territoire d'avant), f = fraction de la scène ; `terres` : contours des pays (côtes).
export async function creerEspace({ vues, etats, terres, hauteur, boiteHauteur, duel, fin = false }) {
  demarrer();
  const demi = Math.max(...vues.map(v => 540 / v.s)), dx = Math.abs(vues[0].x - vues.at(-1).x), dy = Math.abs(vues[0].y - vues.at(-1).y);
  const cote = Math.min(1.25, Math.max(dx, dy) + demi * 5.2);
  const X0 = (vues[0].x + vues.at(-1).x) / 2 - cote / 2, Y0 = (vues[0].y + vues.at(-1).y) / 2 - cote / 2;
  const relief = hauteur ? await imageDe(hauteur) : null;
  const cv = document.createElement("canvas"); cv.width = cv.height = fin ? 1536 : 1024; const c2 = cv.getContext("2d", { willReadFrequently: true });
  const poser = f => { const NC = cv.width; for (const d of [-1, 0, 1]) { c2.setTransform(NC / cote, 0, 0, NC / cote, (d - X0) * NC / cote, -Y0 * NC / cote); f(); } c2.setTransform(1, 0, 0, 1, 0, 0); };
  const lire = () => c2.getImageData(0, 0, NC, NC).data;
  let pret = null;
  const preparer = () => {
    if (pret) return pret;
    NC = cv.width;
    c2.fillStyle = "#000"; c2.fillRect(0, 0, NC, NC);
    if (relief) poser(() => c2.drawImage(relief, boiteHauteur[0], boiteHauteur[1], boiteHauteur[2] - boiteHauteur[0], boiteHauteur[3] - boiteHauteur[1]));
    const h = lire().slice();
    c2.fillStyle = "#000"; c2.fillRect(0, 0, NC, NC); c2.fillStyle = "#fff"; poser(() => { for (const p of terres) c2.fill(p); });
    const m = lire(), n = NC * NC, dans = new Uint8Array(n), hors = new Uint8Array(n), TH = new Uint8Array(n * 4);
    for (let i = 0; i < n; i++) { dans[i] = m[i * 4] > 127 ? 1 : 0;
      if (fin && relief) {                       // gros plan : la côte vient des vraies hauteurs (les contours des pays sont trop grossiers)
        const x = X0 + (i % NC + 0.5) / NC * cote, y = Y0 + (((i / NC) | 0) + 0.5) / NC * cote;
        if (x > boiteHauteur[0] && x < boiteHauteur[2] && y > boiteHauteur[1] && y < boiteHauteur[3]) dans[i] = h[i * 4] >= 3 ? 1 : 0;
      } hors[i] = 1 - dans[i]; }
    const a = distances(hors), b = distances(dans);
    for (let i = 0; i < n; i++) { TH[i * 4] = h[i * 4]; TH[i * 4 + 1] = borne(0.5 + (a[i] - b[i]) / (2 * PORTEE)) * 255; }
    const rgba = d => texture(NC, NC, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, d);
    const calculs = etats.map(e => {               // territoires : couleur (débordée d'un trait) + distance signée à la frontière
      const camp = new Uint8Array(n), T = new Uint8Array(n * 4), couleurs = [];
      e.zones.forEach((z, k) => {
        c2.fillStyle = "#000"; c2.fillRect(0, 0, NC, NC); c2.fillStyle = "#fff"; poser(() => c2.fill(z.p)); const d = lire();
        for (let i = 0; i < n; i++) if (d[i * 4] > 127) camp[i] = k + 1;
        couleurs.push(rgb(z.couleur).map(v => 255 * Math.pow(v / 255, 1.8)));
      });
      if (fin && relief && e.zones.length) {      // gros plan : le territoire s'arrête à la vraie côte (son contour est grossier)
        const pres = distances(Uint8Array.from(camp, c => (c ? 1 : 0)));
        for (let i = 0; i < n; i++) camp[i] = !dans[i] ? 0 : camp[i] || (pres[i] < 70 ? 1 : 0);
      }
      const bord = new Uint8Array(n), dedans = new Uint8Array(n), dehors = new Uint8Array(n);
      for (let i = 0; i < n; i++) { dedans[i] = camp[i] ? 1 : 0; dehors[i] = 1 - dedans[i];
        const y = (i / NC) | 0, x = i % NC; bord[i] = !camp[i] || (x < NC - 1 && camp[i + 1] !== camp[i]) || (y < NC - 1 && camp[i + NC] !== camp[i]) ? 1 : 0; }
      const di = distances(bord), de = distances(dedans);
      e.zones.forEach((z, k) => {                 // la couleur déborde de 14 points pour le halo autour de la frontière
        const w = new Uint8Array(n); let y = 0; for (let i = 0; i < n; i++) if (camp[i] === k + 1) { w[i] = 1; y = 1; }
        if (!y) return; const d = e.zones.length > 1 ? distances(w) : de;
        for (let i = 0; i < n; i++) if (camp[i] === k + 1 || (!camp[i] && d[i] <= de[i] + 0.01 && d[i] < PORTEE)) { T[i * 4] = couleurs[k][0]; T[i * 4 + 1] = couleurs[k][1]; T[i * 4 + 2] = couleurs[k][2]; }
      });
      for (let i = 0; i < n; i++) T[i * 4 + 3] = borne(0.5 + (camp[i] ? di[i] + 0.5 : -de[i]) / (2 * PORTEE)) * 255;
      return { camp, cles: e.zones.map(z => z.couleur), tex: rgba(T), f: e.f };
    });
    const change = [];
    for (let k = 1; k < calculs.length; k++) {     // la conquête AVANCE depuis le territoire déjà tenu
      const A = calculs[k - 1], B = calculs[k], C = new Uint8Array(n * 4), graines = new Uint8Array(n), bouge = new Uint8Array(n); let g = 0, nb = 0, sx = 0, sy = 0;
      for (let i = 0; i < n; i++) {
        const ca = A.camp[i] ? A.cles[A.camp[i] - 1] : "", cb = B.camp[i] ? B.cles[B.camp[i] - 1] : "";
        if (ca !== cb) { bouge[i] = 1; nb++; sx += i % NC; sy += (i / NC) | 0; } else if (cb) { graines[i] = 1; g++; }
      }
      if (!g && nb) graines[Math.round(sy / nb) * NC + Math.round(sx / nb)] = 1;
      if (nb) { const d = distances(graines); let mx = 1; for (let i = 0; i < n; i++) if (bouge[i] && d[i] > mx) mx = d[i];
        for (let i = 0; i < n; i++) { C[i * 4] = Math.min(1, Math.pow(d[i] / mx, 0.8)) * 255; C[i * 4 + 1] = bouge[i] * 255; } }
      change.push({ tex: rgba(C), nb });
    }
    return (pret = { TH: rgba(TH), calculs, change });
  };
  const DEC = (960 - 840) / 540, FO = 2.0;        // centre de la zone utile (sous le titre, au-dessus des sous-titres)
  const deg = cote * 360, relKm = Math.min(0.03, Math.max(0.0045, 0.011 * Math.pow(53 / deg, 0.62)));
  return {
    dessiner(cx, { camx, camy, s, rot = 0, t, duree }) {
      const P = preparer(), hw = 540 / s / cote, tx = (camx - X0) / cote, ty = (camy - Y0) / cote;
      // quelle conquête est en cours ? chacune dure jusqu'à la suivante (3 s au plus)
      let k = 0; P.calculs.forEach((e, i) => { if (i && t >= e.f * duree + 0.1) k = i; });
      let q = 1.1, A = P.calculs[Math.max(0, k - 1)], B = P.calculs[k];
      if (!k) { A = B = P.calculs[0]; q = 1.1; }
      else { const d0 = P.calculs[k].f * duree + 0.1, suite = P.calculs[k + 1] ? P.calculs[k + 1].f * duree + 0.1 : duree; q = mix(-0.04, 1.1, borne((t - d0) / Math.min(2.6, Math.max(0.35, suite - d0)))); }
      const pi = (duel ? 47 : 52) * Math.PI / 180 + 0.05 * Math.sin(t * 0.21), ya = (rot * 3 + 5 * Math.sin(t * 0.16 + 0.6)) * Math.PI / 180, D = hw * FO * 1.04;
      const ta = [tx, 0, ty], ro = [tx + D * Math.sin(ya) * Math.cos(pi), D * Math.sin(pi), ty + D * Math.cos(ya) * Math.cos(pi)];
      const courbe = 0.42 * Math.min(1, hw * 3.2);
      // éclairs du duel : instants fixes dans la scène
      const ec = duel ? [0.9, 2.7, 4.1, 6.3, 8.2, 10.4, 13.1].reduce((m, x) => (t > x ? Math.max(m, Math.exp(-(t - x) * 7) * (1 + 0.6 * Math.sin(t * 60))) : m), 0) : 0;
      dessiner(cx, { src: ESP, u: { M: duel ? 1 : 0, ro, ta, fo: FO, ce: [tx, ty], a: [q, 0, borne(0.30 / Math.max(hw, 0.05), 0.8, 2.6), 0], b: [ec * 0.6, 0, 0, 0], fr: [0, relKm, courbe, DEC] },
        fx: [duel ? 1.75 : 2.0, 0.08 + ec * 0.2, 0, 0] }, t, { TH: P.TH, TA: A.tex, TB: B.tex, TC: (P.change[Math.max(0, k - 1)] || P.vide || (P.vide = { tex: texture(1, 1, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)) })).tex });
      // la même caméra pour les noms, trajets et repères : coordonnées « monde » → écran
      const n3 = v => { const l = Math.hypot(...v); return v.map(x => x / l); }, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      const f = n3([ta[0] - ro[0], ta[1] - ro[1], ta[2] - ro[2]]), r = n3([-f[2], 0, f[0]]), v = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
      return ([wx, wy]) => {
        const x = (wx - X0) / cote, z = (wy - Y0) / cote, y = -((x - tx) ** 2 + (z - ty) ** 2) * courbe + 0.0016, o = [x - ro[0], y - ro[1], z - ro[2]], p = Math.max(1e-4, dot(o, f));
        return [540 + 540 * FO * dot(o, r) / p, 960 - 540 * (FO * dot(o, v) / p + DEC)];
      };
    },
  };
}

// ------------------------------------------------------------------ LES SCÈNES PLEIN ÉCRAN
// chaque style : (t, d, sc) → {src, u : réglages du dessin, fx : lumière}. sc.etat = {nom: [au début, à la fin]} vient de
// robot/spectacle.py ; sc.plan = numéro du point de vue (deux scènes du même style n'ont jamais la même caméra).
const secousse = (t, a) => [a * (Math.sin(t * 31) + 0.6 * Math.sin(t * 47.3)), a * (Math.sin(t * 37.7) + 0.6 * Math.sin(t * 53.1))];
const val = (sc, nom, x, defaut = 0) => { const e = sc.etat?.[nom]; return Array.isArray(e) ? mix(+e[0], +e[1], x) : e ?? defaut; };
const eclairs = (t, l) => l.reduce((m, k) => (t > k ? Math.max(m, Math.exp(-(t - k) * 5) * (1 + 0.5 * Math.sin(t * 60))) : m), 0);
const milliers = x => Math.round(x).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
const annee = a => (a < 0 ? `${-a}` : `${a}`);

const lin = v => Math.pow(v / 255, 2.2);

const STYLES = {
  // deux armées vues du ciel. phase : « face » (elles avancent), « choc » (la mêlée), « piege » (le centre recule, les ailes se referment)
  bataille(t, d, sc) {
    const x = borne(t / d), e = doux(0, 1, x), ph = sc.phase || "choc", piege = ph === "piege";
    const av = ph === "face" ? mix(0, 0.45, e) : piege ? 1 : doux(0, Math.min(2.2, d * 0.5), t) * 0.65 + 0.35;
    const C = [[[-0.42, 0.10, 0.98], [-0.05, 0.44, 1.16]], [[-0.72, 0.17, 0.52], [-0.10, 0.36, 1.00]], [[0.05, 1.22, 1.02], [0.02, 0.98, 0.86]], [[0.62, 0.15, 0.80], [0.10, 0.62, 1.06]]][(sc.plan || 0) % 4];
    const [sx, sy] = secousse(t, ph === "choc" ? 0.0022 : 0.0006);
    return { src: BAT, u: { ro: mix3(C[0], C[1], e), ta: [sx, sy, 0.16], fo: 1.75,
      a: [piege ? mix(0.35, 1, doux(0, 0.75, x)) : 0.40, av, piege ? doux(0.15, 0.85, x) : 0, piege ? doux(0.05, 1, x) : 0],
      b: [ph === "face" ? doux(0.2, 0.5, x) : 0.25, sc.boucliers === "longs" ? 1 : 0, sc.egales ? 1 : 0, 0], ca: rgb(sc.couleurs?.[0] || "#d8301f").map(lin), cb: rgb(sc.couleurs?.[1] || "#1c5fd0").map(lin) }, fx: [1.18, 0, 0, 0] };
  },
  // la ville qui pousse, jours et nuits en accéléré. etat : taille 0-1, abandon 0-1
  ville(t, d, sc) {
    const x = borne(t / d), g = val(sc, "taille", doux(0, 0.92, x), 0.5), ab = val(sc, "abandon", doux(0.1, 0.9, x), 0);
    let an = (1.05 + (sc.plan || 0) * 0.9 + t * 1.15) % (2 * Math.PI);
    const pose = an / (2 * Math.PI) < 0.64 ? an / 0.64 * 0.51 : Math.PI + (an - 0.64 * 2 * Math.PI) / 0.36 * 0.5;
    const o = 0.35 + (sc.plan || 0) * 1.15 + t * 0.055, R0 = mix(0.72, 1.70, g), h = mix(0.30, 0.86, g);
    return { src: VIL, u: { M: 0, ro: [0.08 + Math.sin(o) * R0, h, Math.cos(o) * R0], ta: [0.08, mix(0.02, -0.10, g), 0], fo: 1.7, a: [g, pose, 0, ab], b: [0, sc.colisee ? 1 : 0, 0, 0] }, fx: [1.3, 0, 0, 0] };
  },
  // le volcan. phase : « calme », « explosion », « nuage », « cendres » ; vue : « rouge » (la nuit), « jour » (panache gris), « pluie »
  // (pierres ponces qui tombent sur la ville), « pin » (le nuage en forme de pin parasol, vu de la mer)
  volcan(t, d, sc) {
    const ph = sc.phase || "explosion", x = borne(t / d), t0 = Math.min(1.1, d * 0.28), k = t - t0, expl = ph === "explosion", feu = ph !== "calme" && (!expl || k > 0);
    const er = !feu ? 0 : expl ? 0.04 + 0.96 * doux(0, 1.1, k) : 1, T = !feu ? 0 : expl ? 1 - Math.exp(-k * 0.55) : ph === "nuage" ? mix(0.72, 1, x) : 1;
    const vue = feu ? sc.vue || "rouge" : "rouge", pin = vue === "pin";
    const [sx, sy] = secousse(t, expl && k > 0 ? 0.012 * Math.exp(-k * 0.9) + 0.0015 : feu ? 0.0012 : 0);
    let C = [[-0.28, 0.30, 1.75, 0.10, 0.36, 1.35], [0.62, 0.22, 1.10, 0.30, 0.30, 0.85], [-0.75, 0.62, 1.55, -0.30, 0.44, 1.30], [0.20, 0.95, 1.95, 0.05, 0.70, 1.50]][(sc.plan || 0) % 4];
    if (pin) C = [-0.9, 0.16, 2.6, 0.3, 0.22, 1.7];
    const vis = expl ? mix(0.62, 1.05, doux(-0.3, 2.4, k)) : ph === "calme" ? 0.60 : pin ? 1.75 : ph === "nuage" ? 1.35 : 0.85;
    return { src: VIL, u: { M: 1, ro: [mix(C[0], C[3], x), mix(C[1], C[4], x), mix(C[2], C[5], x)], ta: [0.10 + sx, vis + sy, -4.6], fo: feu ? 1.18 : 1.35,
      v: [vue === "rouge" ? 0 : pin ? 0.8 : 1, vue === "pluie" ? doux(-0.4, 0.9, t) : 0, pin ? 1 : 0, 0],
      a: [er, T, vue === "pluie" ? 0.4 : ph === "cendres" ? 1 : ph === "nuage" ? 0.35 : expl ? doux(1.2, 3.4, k) : 0, 0], b: [expl && k > 0 ? Math.exp(-k * 3.2) : 0, sc.sans_ville ? 1 : 0, 0, 0] },
      fx: [vue !== "rouge" ? 0.95 : feu ? 1.42 : 1.15, expl && k > 0 ? Math.exp(-k * 2.5) : 0, expl && k > 0 ? 0.12 * Math.exp(-k * 6) : 0, 0] };
  },
  // un tremblement de terre dans une ville antique : le sol tremble, des murs tombent, la poussière monte
  seisme(t, d, sc) {
    const x = borne(t / d), f = Math.max(0, t - 0.35), force = 0.030 * Math.exp(-Math.max(0, f - d * 0.45) * 1.1) * borne(f * 4), [sx, sy] = secousse(t, force), o = 0.9 + (sc.plan || 0) * 1.3 + t * 0.03;
    return { src: VIL, u: { M: 0, ro: [Math.sin(o) * 0.95 + sx * 0.4, 0.40 + sy * 0.4, Math.cos(o) * 0.95], ta: [sx, -0.04 + sy, 0], fo: 1.55, a: [0.72, 1.0, 0, 0], b: ZERO, v: [doux(0.05, 0.75, x) * 1.1, 0.42 * doux(0.10, 0.65, x), 0, 0] }, fx: [1.3, borne(force * 12), 0, 0] };
  },
  // les galères antiques, à la rame et à la voile. etat : lueur (0-1, une éruption à l'horizon)
  galeres(t, d, sc) {
    const x = borne(t / d), s = (sc.plan || 0) % 2 ? -1 : 1, o = s * mix(0.95, 0.45, x), R0 = mix(5.6, 4.6, x);
    return { src: NAV, u: { ro: [Math.sin(o) * R0, 1.55 + 0.10 * Math.sin(t * 0.8), Math.cos(o) * R0], ta: [0, 0.72 + 0.05 * Math.sin(t), -0.6], fo: 1.5, a: [0.30, 0, Math.min(5, sc.nombre || 4), sc.lueur ? 0.85 : 0.45], b: [-o * 0.4, 1, 0, 0], fr: [9, 1, 0, 0] }, fx: [1.75, 0, 0, 0] };
  },
  // les fouilles : la cendre se retire, les murs et les rues réapparaissent, le volcan au fond
  fouilles(t, d, sc) {
    const x = borne(t / d), s = (sc.plan || 0) % 2 ? -1 : 1;
    return { src: VIL, u: { M: 1, ro: [s * mix(-0.70, -0.25, x), mix(0.62, 0.44, x), mix(1.75, 1.35, x)], ta: [s * 0.10, mix(-0.45, 0.0, x), -1.6], fo: 1.35, a: ZERO, b: ZERO, v: [0, 0, 0, mix(0.10, 1, doux(0, 0.92, x))] }, fx: [0.95, 0, 0, 0] };
  },
  // le moulage au plâtre du vide laissé dans la cendre
  moulage(t, d) {
    const x = borne(t / d);
    return { src: MOU, u: { ro: [0, 0, mix(1.02, 1.14, x)], ta: [0.0, mix(0.06, 0.10, x), 1], fo: 1, a: [doux(0.10, 0.58, x), doux(0.60, 0.92, x), 0, 0] }, fx: [0.92, 0, 0, 0] };
  },
  // seuls sur l'océan. etat : navires (au début, à la fin), houle, aube
  ocean(t, d, sc) {
    const n0 = Math.round(sc.navires?.[0] ?? 3), n1 = Math.round(sc.navires?.[1] ?? n0), x = borne(t / d), pertes = [];
    for (let i = 0; i < n0 - n1; i++) pertes.push(d * (0.22 + 0.5 * i / Math.max(1, n0 - n1)));
    const r = n0 - pertes.filter(p => t > p).length, la = pertes.filter(p => t > p).pop(), au = val(sc, "aube", x, 0), calme = sc.phase === "calme";
    const E = calme ? 0 : eclairs(t, [0.7, ...pertes, d * 0.8]), g = calme ? 0.42 : mix(0.88, 1.10, x) * (1 - 0.40 * au);
    const o = mix(-0.40, 0.40, x) * ((sc.plan || 0) % 2 ? -1 : 1) + [0, 0.5, -0.4][(sc.plan || 0) % 3], R0 = mix(8.8, 6.4, x);
    return { src: NAV, u: { ro: [Math.sin(o) * R0, 2.85 + 0.18 * Math.sin(t * 0.9), Math.cos(o) * R0], ta: [0, 1.25 + 0.08 * Math.sin(t * 1.1), -1], fo: 1.6, a: [g, E * 0.55, r, au], b: [-0.30 + 0.35 * Math.sin(r * 2.1) - o * 0.5, calme ? 1 : 0, 0, 0], fr: [la ? t - la : 0, 0, 0, 0] }, fx: [1.35, E * 0.05, 0, 0] };
  },
  // le tunnel du temps : on remonte de l'année de départ à celle où l'histoire commence, en croisant de vrais repères
  temps(t, d, sc) {
    const REP = [[1969, -14], [1889, -28], [80, -42], [-2560, -60]], but = sc.arrivee ?? -400, vus = REP.filter(([a]) => a > but && a < (sc.depart ?? 2026)), n = vus.length;
    const fin = n ? vus[n - 1][1] - 7.5 : -8, x = borne(t / Math.max(0.5, d - 0.15)), e = mix(x, doux(0, 1, x), 0.45), z = mix(0, fin, e), v = 0.30 + 0.35 * Math.sin(Math.PI * x);
    let j = 0; while (j < 3 && z < REP[j][1] - 1.5) j++;
    // l'année affichée passe exactement par la date de chaque repère quand on le croise
    const pts = [[0, sc.depart ?? 2026], ...vus.map(([a, zz]) => [zz + 2.2, a]), [fin, but]]; let i = 0; while (i < pts.length - 2 && z < pts[i + 1][0]) i++;
    const u = borne((z - pts[i][0]) / (pts[i + 1][0] - pts[i][0])), y = Math.round(mix(pts[i][1], pts[i + 1][1], u)), [sx, sy] = secousse(t, 0.006 * v);
    return { src: TPS, u: { ro: [sx, sy, z], ta: [sx * 2 + 0.25 * Math.sin(t * 0.7), sy * 2 + 0.06, z - 6], fo: mix(1.55, 1.05, v), a: [z, v, Math.min(j, 2), 0], b: [0, n - 1, 0, 0] }, fx: [1.15, v * 0.7, 0.5 * Math.pow(borne((t - d + 0.35) / 0.35), 2), 0], annee: x > 0.985 ? but : y };
  },
  // la Lune. etat : approche 0-1, dechire 0-1, absente 0-1
  lune(t, d, sc) {
    const x = borne(t / d), e = doux(0, 1, x), p = val(sc, "approche", e, 0), br = val(sc, "dechire", x, 0), ab = val(sc, "absente", doux(0.1, 0.75, x), 0), pl = (sc.plan || 0) % 3;
    const r = mix(0.075, 0.46, Math.pow(p, 1.8)), mer = pl === 1, [sx, sy] = secousse(t, 0.004 * p + (br > 0 ? 0.03 * Math.exp(-t * 1.5) * (sc.etat?.dechire?.[0] ? 0 : 1) : 0));
    const y = mix(2.1, 2.5, p) + (mer ? 0.5 : 0), hau = mix(0.34, 0.37, p), vis = mix(1.35, 2.1, p) - (mer ? 1.1 : 0), cote = [0, 0.25, -0.28][pl] * (0.4 + 0.6 * x);
    return { src: LUN, u: { ro: [0, y + 0.10 * Math.sin(t * 1.3), 0], ta: [cote + sx - 0.05, y + vis + sy, 8], fo: mer ? 1.35 : 1.55, a: [r, val(sc, "vagues", e, mix(0.5, 1.25, p)), br, mix(0, 0.8, p)], b: [0.075, hau, mix(-0.9, 0.75, p), ab] }, fx: [mix(1.55, 1.35, p), br > 0 && !sc.etat?.dechire?.[0] ? Math.exp(-t * 2) : 0, 0, 0] };
  },
  // le Soleil qui s'éteint. phase : « astre », « jour » (sa dernière lumière arrive encore), « nuit », « gel »
  soleil(t, d, sc) {
    const ph = sc.phase || "nuit", x = borne(t / d), pl = (sc.plan || 0) % 3;
    if (ph === "astre") return { src: SOL, u: { M: 0, ro: [0, 0, 0], ta: [0, 0, 1], fo: 1, a: [val(sc, "eclat", doux(0.15, 0.95, x), 1), mix(0.62, 0.95, x), 0, 0] }, fx: [1.1, 0, 0, 0] };
    const J = ph === "jour" ? mix(1, 0.92, x) : ph === "nuit" ? 1 - doux(0.5, 1.5, t) : 0, g = ph === "gel" ? val(sc, "gel", doux(0, 0.9, x), 1) : 0;
    const C = [[-0.35, 0.40, -1.70, 0.12, 0.33, -0.95], [0.35, 0.62, -1.75, 0.05, 0.45, -1.15], [0.55, 0.30, -1.25, -0.25, 0.32, -1.30]][pl];
    return { src: SOL, u: { M: 1, ro: [mix(C[0], C[3], x), mix(C[1], C[4], x), mix(C[2], C[5], x)], ta: [0, mix(0.72, 0.66, x), 3], fo: 1.45, a: [J, g, ph === "gel" ? val(sc, "eteint", x, 0) : 0, 0] }, fx: [mix(1.9, 1.15, J), 0, 0, 0] };
  },
  // la descente au fond de l'océan. etat : profondeur (mètres)
  descente(t, d, sc) {
    const x = borne(t / d), D = val(sc, "profondeur", doux(0, 0.96, x), 200), D0 = sc.etat?.profondeur?.[0] ?? 0, vit = Math.abs((sc.etat?.profondeur?.[1] ?? D0) - D0) / d > 700 ? 1 : 0.25;
    const pr = doux(-0.1, 1, Math.pow(D / 900, 0.55)), w = t * 0.16 + 0.2 + (sc.plan || 0) * 1.3, rz = mix(3.7, 2.6, x), [sx, sy] = secousse(t, vit > 0.5 ? 0.005 : 0.001);
    return { src: FOS, u: { ro: [Math.sin(w) * rz * 0.62, mix(0.7, -0.1, x), -Math.abs(Math.cos(w)) * rz], ta: [sx, -0.22 + sy, 0], fo: 1.6, a: [t * 2.5 + D * 0.0042, pr, doux(120, 420, D), doux(500, 1500, D)], b: [vit, 0, 0, 0] }, fx: [mix(1.25, 1.85, pr), 0, 0, 0], profondeur: D };
  },
};
export const STYLES_CONNUS = Object.keys(STYLES);

function ecrire(cx, txt, y, taille, couleurs, police = "Poppins, sans-serif", opacite = 1) {   // jamais sous les boutons de TikTok
  cx.save(); cx.textAlign = "center"; cx.textBaseline = "middle"; cx.font = `900 ${taille}px ${police}`;
  const l = cx.measureText(txt).width; if (l > 780) cx.font = `900 ${Math.floor(taille * 780 / l)}px ${police}`;
  cx.globalAlpha = opacite; cx.lineJoin = "round"; cx.lineWidth = Math.max(5, taille * 0.09); cx.strokeStyle = "rgba(0,0,0,.72)"; cx.shadowColor = couleurs[1]; cx.shadowBlur = 34;
  cx.strokeText(txt, 480, y); cx.fillStyle = couleurs[0]; cx.fillText(txt, 480, y); cx.restore();
}

export async function spectacle(sc, couche) {
  demarrer();
  const cv = document.createElement("canvas"); cv.width = W; cv.height = H; cv.style.cssText = "position:absolute;inset:0"; couche.appendChild(cv);
  const cx = cv.getContext("2d"), style = STYLES[sc.style];
  if (!style) throw new Error("style de scène inconnu : " + sc.style);
  return (t, duree) => {
    const d = Math.max(0.5, (sc.fin ?? duree) - (sc.debut ?? 0));
    // boucle (sous la question) : la caméra revient doucement au tout début de la scène ; la dernière image = la première de la vidéo
    const d0 = sc.boucle ? sc.boucle : d, S = style(sc.boucle ? Math.max(0, d0 * (1 - t / d)) : Math.max(0, t), d0, sc);
    dessiner(cx, S, sc.boucle ? t - d : t);
    if (S.annee != null) {                        // tunnel du temps : l'année qui recule
      ecrire(cx, annee(S.annee), 1010, 210, ["#fff", "rgba(90,110,255,.95)"], "Cinzel, Poppins, serif");
      ecrire(cx, S.annee < 0 ? "AV. J.-C." : "", 1130, 50, ["#cfd8ff", "rgba(0,0,0,.9)"]);
    }
    if (S.profondeur != null && sc.mesure) ecrire(cx, `– ${milliers(S.profondeur)} m`, 520, 120, ["#fff", "rgba(0,40,70,.95)"]);
    if (sc.texte) { const k = doux(0.25, 0.65, t); ecrire(cx, sc.texte, 520 + (1 - k) * 26, 84, ["#fff", "rgba(0,0,0,.9)"], "Cinzel, Poppins, serif", k); }
  };
}
