// (22/12, demande n° 6 de l'auteur) SCÈNES DESSINÉES des « Et si… ? » : à la place d'un écran de mots (« GRAVITATIONNELLE »,
// « PROJETTE »), on VOIT le phénomène : la Lune qui s'efface, la marée qui retombe, l'axe qui vacille, le volcan qui explose…
// Choisies par robot/schemas.py d'après la phrase dite, sans IA. Tout est dessiné par le code ; image = f(t), jamais l'horloge.
import { borne, prog, ease, mix, hasard } from "./moteur.js";
import { imageAnimee, imageEmoji } from "./emoji3d.js";

const W = 1080, CX = 520, JAUNE = "#ffd600", ROUGE = "#ff4b4b", CYAN = "#5fe0ff", VERT = "#4be38a", TAU = Math.PI * 2;
const SOL = 1040;                                      // ligne du sol des scènes de paysage
let TEX = null;                                        // carte de la Terre (fonds/globe.jpg), lue une fois
const GLOBE = {};

export async function prechargerSchemas() {
  if (TEX) return;
  const img = new Image(); img.src = "./fonds/globe.jpg"; await img.decode().catch(() => {});
  if (!img.naturalWidth) return;
  const c = document.createElement("canvas"); c.width = 900; c.height = 450; const x = c.getContext("2d");
  x.drawImage(img, 0, 0, 900, 450); TEX = x.getImageData(0, 0, 900, 450).data;
}

// ---------------------------------------------------------------- outils
const cercle = (cx, x, y, r) => { cx.beginPath(); cx.arc(x, y, Math.max(0, r), 0, TAU); };
function halo(cx, x, y, r, c, a = 0.6) {
  const g = cx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, `rgba(${c},${a})`); g.addColorStop(1, `rgba(${c},0)`);
  cx.fillStyle = g; cercle(cx, x, y, r); cx.fill();
}
function txt(cx, s, x, y, t, c = "#fff", maxw = 800, poids = 900, align = "center") {
  cx.font = `${poids} ${t}px Poppins`; const l = cx.measureText(s).width;
  if (l > maxw) cx.font = `${poids} ${Math.floor(t * maxw / l)}px Poppins`;
  cx.textAlign = align; cx.textBaseline = "alphabetic"; cx.fillStyle = c; cx.shadowColor = "rgba(0,0,0,.85)"; cx.shadowBlur = 14;
  cx.fillText(s, x, y); cx.shadowBlur = 0;
}
function fleche(cx, x0, y0, x1, y1, c, ep = 12, tete = 34) {
  const a = Math.atan2(y1 - y0, x1 - x0), L = Math.hypot(x1 - x0, y1 - y0);
  if (L < 8) return;
  cx.save(); cx.translate(x0, y0); cx.rotate(a); cx.fillStyle = c; cx.shadowColor = "rgba(0,0,0,.5)"; cx.shadowBlur = 10;
  cx.fillRect(0, -ep / 2, Math.max(0, L - tete * 0.8), ep);
  cx.beginPath(); cx.moveTo(L, 0); cx.lineTo(L - tete, -tete * 0.62); cx.lineTo(L - tete, tete * 0.62); cx.fill(); cx.restore();
}
function croix(cx, x, y, r, p, c = ROUGE) {
  if (p <= 0) return;
  cx.save(); cx.translate(x, y); cx.scale(p, p); cx.strokeStyle = c; cx.lineWidth = r * 0.28; cx.lineCap = "round"; cx.shadowColor = "#000"; cx.shadowBlur = 18;
  cx.beginPath(); cx.moveTo(-r, -r); cx.lineTo(r, r); cx.moveTo(r, -r); cx.lineTo(-r, r); cx.stroke(); cx.restore();
}
function pictogramme(cx, s, x, y, t) {
  const im = imageAnimee(s) || imageEmoji(s);
  if (im) { cx.drawImage(im, x - t / 2, y - t / 2, t, t); return; }
  cx.font = `${t * 0.86}px "Noto Color Emoji", sans-serif`; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillStyle = "#fff"; cx.fillText(s, x, y);
}
function etoiles(cx, t, n = 70) {
  const r = hasard(7);
  for (let i = 0; i < n; i++) {
    const x = 40 + r() * 1000, y = 480 + r() * 620, s = 1 + r() * 2.6; cx.globalAlpha *= 1;
    cx.fillStyle = `rgba(255,255,255,${0.35 + 0.35 * Math.sin(t * 2 + i)})`; cx.fillRect(x, y, s, s);
  }
}
// la vraie Terre qui tourne (texture projetée) ; `nuit` 0 → 1 : assombrie ; `teinte` [r,v,b,part]
function terre(cx, x, y, R, lon, { lat = 18, nuit = 0, teinte = null, soleilX = -0.45 } = {}) {
  const N = 260;
  if (!GLOBE.c) { GLOBE.c = document.createElement("canvas"); GLOBE.c.width = GLOBE.c.height = N; GLOBE.x = GLOBE.c.getContext("2d"); GLOBE.d = GLOBE.x.createImageData(N, N); }
  halo(cx, x, y, R * 1.22, "120,190,255", 0.45 * (1 - nuit * 0.8));
  if (!TEX) { cx.fillStyle = "#2b6cb8"; cercle(cx, x, y, R); cx.fill(); return; }
  const d = GLOBE.d.data, h = N / 2, rad = Math.PI / 180, sl = Math.sin(lat * rad), cl = Math.cos(lat * rad), base = 1 - 0.85 * nuit;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const a = (i - h) / h, b = (h - j) / h, r2 = a * a + b * b, o = (j * N + i) * 4;
    if (r2 > 1) { d[o + 3] = 0; continue; }
    const z = Math.sqrt(1 - r2), la = Math.asin(b * cl + z * sl), lo = lon + Math.atan2(a, z * cl - b * sl) / rad;
    const u = (((lo + 180) / 360) % 1 + 1) % 1, v = (90 - la / rad) / 180, q = (Math.min(449, v * 450 | 0) * 900 + (u * 900 | 0)) * 4;
    const l = (0.22 + 0.85 * Math.max(0, a * soleilX + b * 0.35 + z * 0.8)) * base;
    for (let k = 0; k < 3; k++) { const c = TEX[q + k] * 1.15; d[o + k] = (teinte ? mix(c, teinte[k], teinte[3]) : c) * l; }
    d[o + 3] = r2 > 0.985 ? 255 * (1 - r2) / 0.015 : 255;
  }
  GLOBE.x.putImageData(GLOBE.d, 0, 0); cx.imageSmoothingEnabled = true; cx.drawImage(GLOBE.c, x - R, y - R, 2 * R, 2 * R);
}
function lune(cx, x, y, R, a = 1) {
  if (a <= 0) return;
  cx.save(); cx.globalAlpha *= a; halo(cx, x, y, R * 1.7, "220,230,255", 0.35);
  const g = cx.createRadialGradient(x - R * 0.35, y - R * 0.35, R * 0.1, x, y, R); g.addColorStop(0, "#fdfdf6"); g.addColorStop(0.7, "#c9cbd2"); g.addColorStop(1, "#7d818d");
  cx.fillStyle = g; cercle(cx, x, y, R); cx.fill();
  cx.fillStyle = "rgba(110,115,130,.45)";
  for (const [a0, b0, r0] of [[-0.3, -0.2, 0.22], [0.25, 0.1, 0.28], [-0.1, 0.45, 0.16], [0.45, -0.4, 0.13], [-0.55, 0.25, 0.1]]) { cercle(cx, x + a0 * R, y + b0 * R, r0 * R); cx.fill(); }
  cx.restore();
}
function soleil(cx, x, y, R, t, a = 1) {
  halo(cx, x, y, R * 2.6, "255,190,60", 0.55 * a);
  const g = cx.createRadialGradient(x, y, 0, x, y, R);
  g.addColorStop(0, a > 0.5 ? "#fffbe0" : `rgb(${mix(70, 255, a)},${mix(40, 240, a)},${mix(40, 200, a)})`);
  g.addColorStop(1, `rgb(${mix(50, 255, a)},${mix(25, 160, a)},${mix(25, 20, a)})`);
  cx.fillStyle = g; cercle(cx, x, y, R * (1 + 0.015 * Math.sin(t * 5))); cx.fill();
}
function ciel(cx, h, b, y1 = SOL, y0 = 480) {           // tableau arrondi : un paysage dans un cadre
  const g = cx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, h); g.addColorStop(1, b); cx.fillStyle = g; cx.fillRect(70, y0, 900, y1 - y0);
}
function cadre(cx, fn, y0 = 480, y1 = 1090) {
  cx.save(); cx.beginPath(); cx.roundRect(70, y0, 900, y1 - y0, 44); cx.save(); cx.clip(); fn(); cx.restore();
  cx.beginPath(); cx.roundRect(70, y0, 900, y1 - y0, 44);        // (le contenu a changé le tracé en cours)
  cx.strokeStyle = "rgba(255,255,255,.28)"; cx.lineWidth = 5; cx.stroke(); cx.restore();
}
const gris = (v, a, chaud = 6) => `rgba(${Math.round(v + chaud)},${Math.round(v)},${Math.round(v - chaud * 0.4)},${a})`;   // fumée, cendres
const mel = (a, b, k) => `rgb(${a.map((v, i) => Math.round(mix(v, b[i], borne(k)))).join(",")})`;
function vagues(cx, y, amp, t, c, x0 = 70, x1 = 970, bas = 1100, pas = 14) {
  cx.fillStyle = c; cx.beginPath(); cx.moveTo(x0, bas);
  for (let x = x0; x <= x1; x += pas) cx.lineTo(x, y + Math.sin(x * 0.018 + t * 2.4) * amp + Math.sin(x * 0.041 - t * 1.7) * amp * 0.45);
  cx.lineTo(x1, bas); cx.fill();
}
function immeubles(cx, sol, allume, t, graine = 5, h0 = 130, h1 = 340) {   // ville ; allume(i) : 0 à 1
  const r = hasard(graine); let x = 90, i = 0;
  while (x < 940) {
    const l = 62 + r() * 58, h = mix(h0, h1, r()); if (x + l > 965) break;
    const g = cx.createLinearGradient(x, 0, x + l, 0); g.addColorStop(0, "#33476b"); g.addColorStop(1, "#1c2a47"); cx.fillStyle = g; cx.fillRect(x, sol - h, l, h);
    for (let a = x + 10; a < x + l - 14; a += 22) for (let b = sol - h + 16; b < sol - 22; b += 30) {
      const on = r() < 0.72 ? allume(i, x) : 0; cx.fillStyle = on > 0.05 ? `rgba(255,214,110,${0.25 + 0.75 * on})` : "rgba(8,14,30,.75)"; cx.fillRect(a, b, 12, 17);
    }
    x += l + 8; i++;
  }
}
function personne(cx, x, y, h, c) {
  cx.fillStyle = c; cercle(cx, x, y - h * 0.84, h * 0.15); cx.fill();
  cx.beginPath(); cx.roundRect(x - h * 0.19, y - h * 0.66, h * 0.38, h * 0.42, h * 0.12); cx.fill();
  cx.fillRect(x - h * 0.15, y - h * 0.3, h * 0.12, h * 0.3); cx.fillRect(x + h * 0.03, y - h * 0.3, h * 0.12, h * 0.3);
}

// ---------------------------------------------------------------- les scènes : (cx, t = secondes, p = 0 → 1 sur la planche, etat)
const S = {
  lune(cx, t, p, e) {
    etoiles(cx, t);
    const a = 0.55 - t * 0.15, x = CX - 70, y = 830, R = 175, ox = x + Math.cos(a) * 415, oy = y - 40 + Math.sin(a) * 190, devant = Math.sin(a) > 0;
    const part = e === "disparait" ? 1 - ease.douce(prog(t, 1.1, 0.7)) : 1;
    cx.strokeStyle = "rgba(255,255,255,.25)"; cx.setLineDash([10, 14]); cx.lineWidth = 4; cx.beginPath(); cx.ellipse(x, y - 40, 415, 190, 0, 0, TAU); cx.stroke(); cx.setLineDash([]);
    const L = () => {
      lune(cx, ox, oy, 66, part);
      if (e === "disparait" && part < 1) {
        const u = prog(t, 1.1, 1.4), r = hasard(3);
        for (let i = 0; i < 46; i++) { const b = r() * TAU, d = 20 + r() * 190 * ease.sortie(u); cx.fillStyle = `rgba(230,235,255,${(1 - u) * 0.9})`; cercle(cx, ox + Math.cos(b) * d, oy + Math.sin(b) * d, 3 + r() * 7); cx.fill(); }
        cx.strokeStyle = `rgba(255,255,255,${0.5 * borne(u * 2)})`; cx.setLineDash([8, 10]); cx.lineWidth = 4; cercle(cx, ox, oy, 66); cx.stroke(); cx.setLineDash([]);
      }
    };
    if (!devant) L();
    terre(cx, x, y, R, -20 - t * 8);
    if (e === "attraction" || e === "stop") {            // force qui tire l'eau vers la Lune (coupée : la flèche tombe)
      const f = e === "stop" ? 1 - ease.douce(prog(t, 1.4, 0.4)) : 1, b = Math.atan2(oy - y, ox - x);
      for (const k of [-0.22, 0, 0.22]) {
        const o = 0.75 + 0.25 * Math.sin(t * 5 + k * 9), D = Math.hypot(ox - x, oy - y);
        fleche(cx, x + Math.cos(b + k) * (R + 8), y + Math.sin(b + k) * (R + 8), x + Math.cos(b + k * 0.4) * mix(R + 10, Math.max(R + 40, D - 84), f * o), y + Math.sin(b + k * 0.4) * mix(R + 10, Math.max(R + 40, D - 84), f * o), CYAN, 11);
      }
      if (e === "stop") croix(cx, (x + ox) / 2, (y + oy) / 2, 44, ease.sortie(prog(t, 1.6, 0.35)));
    }
    if (devant) L();
  },
  nuit(cx, t, p) {                                         // la Lune s'efface, le paysage devient noir, les étoiles ressortent
    const k = ease.douce(prog(t, 0.6, 1.8));
    cadre(cx, () => {
      ciel(cx, mel([30, 58, 104], [2, 4, 12], k), mel([86, 120, 170], [8, 14, 34], k)); const r = hasard(37);
      for (let i = 0; i < 150; i++) { const a = r(); cx.fillStyle = `rgba(255,255,255,${(0.1 + 0.8 * k) * (0.5 + 0.5 * Math.sin(t * 2 + i)) * a})`; cx.fillRect(75 + r() * 890, 485 + r() * 380, 2 + a * 3, 2 + a * 3); }
      lune(cx, 740, 610, 66, 1 - k);
      for (const [y, h, c] of [[900, 120, [52, 82, 118]], [960, 90, [32, 54, 82]], [1010, 60, [18, 32, 52]]]) { cx.fillStyle = mel(c, [3, 5, 11], k); cx.beginPath(); cx.moveTo(70, 1100); for (let x = 70; x <= 970; x += 20) cx.lineTo(x, y - h * (0.5 + 0.5 * Math.sin(x * 0.008 + y))); cx.lineTo(970, 1100); cx.fill(); }
      cx.fillStyle = mel([26, 40, 62], [6, 8, 15], k); cx.fillRect(250, 900, 110, 80); cx.beginPath(); cx.moveTo(236, 902); cx.lineTo(305, 846); cx.lineTo(374, 902); cx.fill(); cx.fillStyle = "#ffcf66"; cx.fillRect(290, 928, 30, 30); halo(cx, 305, 943, 60, "255,200,90", 0.5);
    });
  },
  maree(cx, t, p, e) {
    cadre(cx, () => {
      const nuit = e === "faible" ? ease.douce(prog(t, 0.8, 1.6)) : 0;
      ciel(cx, mel([20, 60, 110], [8, 16, 38], nuit), mel([110, 175, 215], [40, 62, 100], nuit));
      if (e === "soleil") soleil(cx, 770, 610, 62, t); else lune(cx, 770, 610, 58, 1 - nuit);
      const ampl = e === "faible" ? mix(120, 16, nuit) : e === "soleil" ? 34 : 120, haut = 900 - Math.sin(t * 1.5 + 0.6) * ampl;
      cx.fillStyle = "#6b5a45"; cx.beginPath(); cx.moveTo(70, 1100); cx.lineTo(70, 700); cx.bezierCurveTo(200, 700, 230, 790, 330, 870); cx.bezierCurveTo(430, 960, 560, 1050, 760, 1100); cx.fill();
      cx.fillStyle = "#4b8a4a"; cx.beginPath(); cx.moveTo(70, 716); cx.lineTo(70, 690); cx.bezierCurveTo(190, 690, 230, 770, 330, 850); cx.lineTo(318, 874); cx.bezierCurveTo(220, 790, 190, 716, 70, 716); cx.fill();
      cx.fillStyle = "#eee"; cx.fillRect(120, 560, 44, 132); cx.fillStyle = ROUGE; cx.fillRect(120, 592, 44, 28); cx.fillRect(120, 648, 44, 28); cx.fillRect(112, 540, 60, 24);
      vagues(cx, haut, 9, t, "rgba(24,110,170,.94)"); vagues(cx, haut + 26, 9, t * 1.2 + 2, "rgba(12,74,130,.7)");
      const bx = 690, by = haut + Math.sin(t * 2.2) * 6; cx.save(); cx.translate(bx, by); cx.rotate(Math.sin(t * 1.8) * 0.06);
      cx.fillStyle = "#fff"; cx.beginPath(); cx.moveTo(6, -130); cx.lineTo(6, -22); cx.lineTo(92, -22); cx.fill(); cx.fillStyle = "#c8323b"; cx.beginPath(); cx.moveTo(-80, -16); cx.lineTo(104, -16); cx.lineTo(70, 26); cx.lineTo(-52, 26); cx.fill(); cx.restore();
    });
    const y0 = e === "faible" ? 860 : 780, y1 = e === "faible" ? 940 : 1020;          // règle : amplitude de la marée
    if (e !== "faible" || t > 1.8) { fleche(cx, 900, (y0 + y1) / 2, 900, y0, JAUNE, 9, 28); fleche(cx, 900, (y0 + y1) / 2, 900, y1, JAUNE, 9, 28); }
  },
  axe(cx, t, p, e) {
    etoiles(cx, t);
    const x = CX, y = 830, R = 205, k = e === "vacille" ? ease.douce(prog(t, 0.9, 1)) : 0, inc = 0.409 + k * (0.42 * Math.sin(t * 2.1) + 0.12 * Math.sin(t * 5.3));
    cx.strokeStyle = "rgba(255,255,255,.35)"; cx.lineWidth = 4; cx.setLineDash([12, 14]); cx.beginPath(); cx.moveTo(x, y - 330); cx.lineTo(x, y + 290); cx.stroke(); cx.setLineDash([]);
    if (k > 0) for (let i = 1; i < 5; i++) {              // traînée du vacillement
      const b = 0.409 + k * 0.42 * Math.sin((t - i * 0.09) * 2.1); cx.strokeStyle = `rgba(255,214,0,${0.22 - i * 0.04})`; cx.lineWidth = 12; cx.beginPath(); cx.moveTo(x + Math.sin(b) * R, y - Math.cos(b) * R); cx.lineTo(x + Math.sin(b) * 330, y - Math.cos(b) * 330); cx.stroke();
    }
    cx.save(); cx.translate(x, y); cx.rotate(inc); cx.strokeStyle = JAUNE; cx.lineWidth = 12; cx.lineCap = "round"; cx.beginPath(); cx.moveTo(0, -330); cx.lineTo(0, 285); cx.stroke();
    terre(cx, 0, 0, R, 20 - t * 40, { lat: 0 }); cx.fillStyle = JAUNE; cercle(cx, 0, -330, 15); cx.fill(); cx.restore();
    cx.strokeStyle = ROUGE; cx.lineWidth = 8; cx.beginPath(); cx.arc(x, y, 290, -Math.PI / 2, -Math.PI / 2 + inc, inc < 0); cx.stroke();
  },
  rotation(cx, t, p, e) {
    etoiles(cx, t); const x = CX, y = 820, R = 230;
    const v = e === "arret" ? 1 - ease.douce(prog(t, 0.9, 1)) : e === "ralentit" ? 1 - 0.75 * ease.douce(prog(t, 0.6, 2)) : 1;
    const A = 70, lon = e === "arret" ? A * (Math.min(t, 0.9) + (t > 0.9 ? mix(0, 0.5, ease.sortie(prog(t, 0.9, 1))) : 0)) : e === "ralentit" ? A * (t - 0.75 * Math.max(0, t - 1.6) * ease.douce(prog(t, 1.6, 1))) : A * t;
    terre(cx, x, y, R, 20 - lon, { soleilX: -0.9 });
    cx.save(); cx.translate(2 * x, 0); cx.scale(-1, 1);           // la Terre tourne vers l'est : flèche vers la droite
    cx.strokeStyle = e === "arret" && t > 1.9 ? ROUGE : JAUNE; cx.lineWidth = 14; cx.lineCap = "round";
    const L = Math.PI * 0.9 * (0.35 + 0.65 * v); cx.beginPath(); cx.ellipse(x, y + 30, 330, 120, 0, 0.1, 0.1 + L); cx.stroke();
    const b = 0.1 + L; cx.save(); cx.translate(x + Math.cos(b) * 330, y + 30 + Math.sin(b) * 120); cx.rotate(Math.atan2(Math.cos(b) * 120, -Math.sin(b) * 330)); cx.fillStyle = cx.strokeStyle; cx.beginPath(); cx.moveTo(38, 0); cx.lineTo(-14, -30); cx.lineTo(-14, 30); cx.fill(); cx.restore(); cx.restore();
    if (e === "arret") croix(cx, x, y + 150, 52, ease.sortie(prog(t, 1.9, 0.35)));
    if (e === "arret" && t > 0.9) {                       // tout ce qui n'est pas attaché continue tout droit
      const r = hasard(9); for (let i = 0; i < 26; i++) { const u = ((t - 0.9) * (0.5 + r() * 0.6) + r()) % 1, yy = y - 170 + r() * 340; cx.strokeStyle = `rgba(200,240,255,${0.7 * (1 - u)})`; cx.lineWidth = 5; cx.beginPath(); cx.moveTo(x - 150 + u * 560, yy); cx.lineTo(x - 70 + u * 560, yy); cx.stroke(); }
    }
  },
  volcan(cx, t, p, e) {
    const erup = e === "eruption", eff = e === "effondre" ? ease.douce(prog(t, 0.9, 0.9)) : 0, sec = (erup || eff > 0 || e === "pression") ? Math.sin(t * 47) * (e === "pression" ? 3 + 5 * p : 7) : 0;
    cadre(cx, () => {
      cx.save(); cx.translate(sec, 0);
      ciel(cx, e === "calme" ? "#2b6fae" : "#1b1420", e === "calme" ? "#a9d6ee" : "#7a3020", 830);
      cx.fillStyle = "#54402f"; cx.fillRect(40, 800, 1000, 340);
      for (const [y, c] of [[870, "#47352a"], [950, "#3a2b24"], [1030, "#2d221f"]]) { cx.fillStyle = c; cx.beginPath(); cx.moveTo(40, y); for (let x = 40; x <= 1040; x += 40) cx.lineTo(x, y + Math.sin(x * 0.02 + y) * 8); cx.lineTo(1040, 1140); cx.lineTo(40, 1140); cx.fill(); }
      const cr = 70 + eff * 90, haut = 640 + eff * 110;
      cx.fillStyle = e === "calme" ? "#4f6f58" : "#3c3029"; cx.beginPath(); cx.moveTo(150, 805); cx.quadraticCurveTo(360, 770, CX - cr, haut); cx.lineTo(CX - cr * 0.5, haut + 26 + eff * 90); cx.lineTo(CX + cr * 0.5, haut + 26 + eff * 90); cx.lineTo(CX + cr, haut); cx.quadraticCurveTo(690, 770, 900, 805); cx.fill();
      const pr = e === "pression" ? 1 + 0.16 * ease.douce(p) + 0.02 * Math.sin(t * 9) : erup ? 1 - 0.3 * p : 1 - eff * 0.45;   // chambre magmatique
      halo(cx, CX, 990, 330 * pr, "255,90,20", 0.5);
      const g = cx.createRadialGradient(CX, 990, 10, CX, 990, 250 * pr); g.addColorStop(0, "#fff0a0"); g.addColorStop(0.4, "#ff9a1f"); g.addColorStop(1, "#c42a10"); cx.fillStyle = g;
      cx.beginPath(); cx.ellipse(CX, 990, 270 * pr, 84 * pr, 0, 0, TAU); cx.fill();
      const r = hasard(4); for (let i = 0; i < 18; i++) { const u = (t * (0.3 + r() * 0.4) + r()) % 1; cx.fillStyle = `rgba(255,245,180,${0.6 * (1 - u)})`; cercle(cx, CX + (r() - 0.5) * 430 * pr, 1040 - u * 90, 4 + r() * 8); cx.fill(); }
      const monte = erup ? 1 : e === "pression" ? 0.35 + 0.5 * ease.douce(p) : e === "calme" ? 0.12 : 0.5;                    // conduit
      const yh = mix(920, haut + 20, monte); cx.fillStyle = "#ff8a1c"; cx.fillRect(CX - 20, yh, 40, 960 - yh);
      if (e === "pression") {
        for (const s of [-1, 1]) fleche(cx, CX + s * 150, 910, CX + s * (150 + 40 + 20 * Math.sin(t * 6)), 840, JAUNE, 12);
        const f = prog(t, 0.5, 2.4); cx.strokeStyle = "#ffcf5a"; cx.lineWidth = 7; cx.shadowColor = "#ff7a00"; cx.shadowBlur = 20;    // fissures
        const q = hasard(11); for (let i = 0; i < 6; i++) { let x = CX + (i - 2.5) * 105, y = 900; cx.beginPath(); cx.moveTo(x, y); for (let j = 0; j < 5; j++) { if (j / 5 > f) break; x += (q() - 0.5) * 46; y -= 22; cx.lineTo(x, y); } cx.stroke(); } cx.shadowBlur = 0;
      }
      if (eff > 0) { const q = hasard(6); for (let i = 0; i < 22; i++) { const u = borne((t - 0.9 - q() * 0.5) / 0.8); cx.fillStyle = "#5b4736"; cx.save(); cx.translate(CX + (q() - 0.5) * 230, mix(650, 900 + q() * 70, u * u)); cx.rotate(q() * 6 + u * 3); cx.fillRect(-16, -12, 32, 24); cx.restore(); } }
      if (erup) {
        const q = hasard(8);
        for (let i = 0; i < 70; i++) {                     // colonne de cendres
          const u = (t * 0.45 + i / 70) % 1, h = 640 - u * 260, l = 30 + Math.pow(u, 1.6) * 330, a = q() * TAU;
          cx.fillStyle = gris(62 + q() * 50, 0.75 * (1 - u * 0.5)); cercle(cx, CX + Math.cos(a) * l * 0.7, h + Math.sin(a) * 26, 26 + u * 60); cx.fill();
        }
        for (let i = 0; i < 40; i++) { const u = (t * 0.8 + q()) % 1, a = -Math.PI / 2 + (q() - 0.5) * 1.5, v = 260 + q() * 260; cx.fillStyle = i % 3 ? "#ff8a1c" : "#ffe08a"; cercle(cx, CX + Math.cos(a) * v * u, 640 + Math.sin(a) * v * u + 420 * u * u, 5 + q() * 8); cx.fill(); }
        halo(cx, CX, 640, 170, "255,140,40", 0.7);
      }
      if (e === "calme") for (let i = 0; i < 7; i++) { const u = (t * 0.25 + i / 7) % 1; cx.fillStyle = `rgba(255,255,255,${0.3 * (1 - u)})`; cercle(cx, CX + Math.sin(i + t) * 14, 640 - u * 120, 12 + u * 26); cx.fill(); }
      cx.restore();
    });
  },
  coulee(cx, t, p) {                                       // nuée ardente qui dévale et avale la forêt
    cadre(cx, () => {
      ciel(cx, "#22161c", "#96432a"); cx.fillStyle = "#3a2d27"; cx.beginPath(); cx.moveTo(70, 600); cx.quadraticCurveTo(330, 760, 520, 960); cx.lineTo(970, 1010); cx.lineTo(970, 1100); cx.lineTo(70, 1100); cx.fill();
      const f = 120 + ease.douce(prog(t, 0.2, 3)) * 820, r = hasard(12);
      for (let i = 0; i < 13; i++) { const x = 430 + i * 42, y = 940 + i * 5.5, m = borne((f - x + 40) / 90); cx.save(); cx.translate(x, y); cx.rotate(m * 1.3); cx.fillStyle = "#5b3b22"; cx.fillRect(-5, -26, 10, 30); cx.fillStyle = mel([46, 130, 72], [30, 24, 22], m); cx.beginPath(); cx.moveTo(0, -120); cx.lineTo(32, -22); cx.lineTo(-32, -22); cx.fill(); cx.restore(); }
      for (let i = 0; i < 95; i++) { const u = r(), x = 70 + u * (f - 70), y = 610 + (x - 70) * 0.62 - (x > 520 ? (x - 520) * 0.5 : 0), a = t * 3 + i; const c = r(); cx.fillStyle = c > 0.82 ? `rgba(255,130,40,.55)` : gris(82 + c * 60, 0.8, 10); cercle(cx, x + Math.cos(a) * 12, y - 20 - r() * 110 + Math.sin(a) * 12, 26 + r() * 46); cx.fill(); }
    });
  },
  nuage(cx, t, p) {
    etoiles(cx, t); const x = CX, y = 820, R = 260, lon = -105 - t * 3; terre(cx, x, y, R, lon, { lat: 34 });
    const k = ease.douce(prog(t, 0.3, 3.2)), r = hasard(21);
    cx.save(); cercle(cx, x, y, R); cx.clip();
    for (let i = 0; i < 170; i++) { const a = r() * TAU, d = Math.sqrt(r()) * k * 330, gx = x - 40 + Math.cos(a) * d * 1.25 + k * 40, gy = y - 20 + Math.sin(a) * d * 0.8; cx.fillStyle = gris(96 + r() * 55, 0.42 * borne(t * 2)); cercle(cx, gx + Math.sin(t + i) * 6, gy, 16 + r() * 34); cx.fill(); }
    cx.restore();
    halo(cx, x - 40, y - 20, 46, "255,120,40", 0.9 * (0.7 + 0.3 * Math.sin(t * 8)));
  },
  ombre(cx, t, p, e) {                                     // la lumière du Soleil bloquée, ou le Soleil qui s'éteint
    etoiles(cx, t); const et = e === "eteint" ? 1 - ease.douce(prog(t, 0.7, 1.4)) : 1, k = e === "eteint" ? 1 - et : ease.douce(prog(t, 0.6, 2));
    soleil(cx, 230, 640, 105, t, et);
    for (let i = 0; i < 7; i++) {
      const b = 0.12 + i * 0.085, u0 = 150, fin = e === "eteint" ? 520 * et : mix(620, 330, k); if (fin <= u0) continue;
      cx.strokeStyle = `rgba(255,214,90,${0.8 * et})`; cx.lineWidth = 9; cx.setLineDash([34, 20]); cx.lineDashOffset = -t * 130; cx.beginPath(); cx.moveTo(230 + Math.cos(b) * u0, 640 + Math.sin(b) * u0); cx.lineTo(230 + Math.cos(b) * fin, 640 + Math.sin(b) * fin); cx.stroke(); cx.setLineDash([]);
    }
    terre(cx, 730, 880, 175, -10 - t * 8, { nuit: 0.8 * k, soleilX: -0.8 });
    if (e !== "eteint") { const r = hasard(5); for (let i = 0; i < 80; i++) { const b = 2.35 + r() * 2.0, d = 215 + r() * 60; cx.fillStyle = gris(108 + r() * 45, 0.5 * k); cercle(cx, 730 + Math.cos(b + Math.sin(t * 0.4) * 0.1) * d, 880 + Math.sin(b) * d, 20 + r() * 26); cx.fill(); } }
  },
  jour(cx, t) {                                            // une journée : le Soleil passe, la nuit tombe, l'aiguille fait le tour
    const a = t * 1.5 - 1.1, j = borne(0.5 + 1.6 * Math.cos(a)), sx = CX + Math.sin(a) * 400, sy = 860 - Math.cos(a) * 300;
    cadre(cx, () => {
      ciel(cx, mel([8, 12, 34], [60, 140, 215], j), mel([24, 26, 58], [190, 225, 245], j));
      cx.fillStyle = `rgba(255,255,255,${0.8 * (1 - j)})`; const r = hasard(12); for (let i = 0; i < 60; i++) cx.fillRect(80 + r() * 880, 490 + r() * 330, 4, 4);
      if (sy < 960) { halo(cx, sx, sy, 170, "255,215,90", 0.7); cx.fillStyle = "#ffd94d"; cercle(cx, sx, sy, 52); cx.fill(); }
      cx.fillStyle = mel([14, 26, 30], [70, 122, 74], j); cx.fillRect(70, 890, 900, 220);
      immeubles(cx, 900, () => 1 - j, t, 5, 60, 150);
    });
    const y = 760, R = 150; cx.fillStyle = "rgba(8,14,30,.82)"; cx.strokeStyle = "#fff"; cx.lineWidth = 10; cercle(cx, CX, y, R); cx.fill(); cx.stroke();
    for (let i = 0; i < 24; i++) { const b = i / 24 * TAU, l = i % 6 ? 12 : 26; cx.strokeStyle = "#fff"; cx.lineWidth = i % 6 ? 4 : 8; cx.beginPath(); cx.moveTo(CX + Math.sin(b) * (R - 14), y - Math.cos(b) * (R - 14)); cx.lineTo(CX + Math.sin(b) * (R - 14 - l), y - Math.cos(b) * (R - 14 - l)); cx.stroke(); }
    const b = a + Math.PI; cx.strokeStyle = JAUNE; cx.lineWidth = 12; cx.lineCap = "round"; cx.beginPath(); cx.moveTo(CX, y); cx.lineTo(CX + Math.sin(b) * 100, y - Math.cos(b) * 100); cx.stroke(); cx.fillStyle = JAUNE; cercle(cx, CX, y, 15); cx.fill();
  },
  thermo(cx, t, p, e) {
    const fou = e === "deregle", bas = e === "baisse" || (fou && Math.cos(t * 1.7) < 0), k = ease.douce(prog(t, 0.4, fou ? 0.6 : 2)), n = fou ? 0.53 + 0.38 * k * Math.sin(t * 1.7) : bas ? mix(0.78, 0.14, k) : mix(0.3, 0.92, k), x = 330, y0 = 520, y1 = 960;
    halo(cx, x, 800, 430, bas ? "90,180,255" : "255,90,60", 0.35);
    cx.fillStyle = "rgba(255,255,255,.16)"; cx.strokeStyle = "#fff"; cx.lineWidth = 9; cx.beginPath(); cx.roundRect(x - 46, y0 - 24, 92, y1 - y0 + 60, 46); cx.fill(); cx.stroke(); cercle(cx, x, y1 + 52, 82); cx.fill(); cx.stroke();
    const c = mel([80, 180, 255], [255, 70, 50], n), h = mix(y1, y0, n); cx.fillStyle = c; cx.beginPath(); cx.roundRect(x - 27, h, 54, y1 - h + 60, 27); cx.fill(); cercle(cx, x, y1 + 52, 62); cx.fill();
    cx.fillStyle = "#fff"; for (let i = 0; i <= 8; i++) cx.fillRect(x + 62, mix(y1, y0, i / 8) - 3, i % 2 ? 24 : 44, 6);
    fleche(cx, 480, bas ? 600 : 920, 480, bas ? mix(620, 930, k) : mix(900, 590, k), bas ? CYAN : ROUGE, 22, 60);
    const r = hasard(2); for (let i = 0; i < 26; i++) { const u = (t * (0.15 + r() * 0.2) + r()) % 1, xx = 590 + r() * 330; if (bas) { cx.save(); cx.translate(xx + Math.sin(t + i) * 14, 520 + u * 520); cx.rotate(t + i); cx.strokeStyle = `rgba(220,245,255,${0.9 * k * (1 - u * 0.5)})`; cx.lineWidth = 4; const q = 8 + r() * 14; for (let j = 0; j < 3; j++) { cx.rotate(TAU / 6); cx.beginPath(); cx.moveTo(-q, 0); cx.lineTo(q, 0); cx.stroke(); } cx.restore(); } else { cx.strokeStyle = `rgba(255,150,70,${0.6 * k * (1 - u)})`; cx.lineWidth = 9; cx.beginPath(); for (let j = 0; j < 6; j++) cx.lineTo(xx + Math.sin(j + t * 3) * 12, 1040 - u * 420 - j * 14); cx.stroke(); } }
    pictogramme(cx, bas ? "🥶" : "🥵", 760, 780, 250);
  },
  gel(cx, t, p) {
    const k = ease.douce(prog(t, 0.4, 2.6));
    cadre(cx, () => {
      ciel(cx, mel([60, 140, 205], [66, 82, 112], k), mel([180, 224, 244], [152, 170, 196], k)); soleil(cx, 800, 590, 46, t, 1 - 0.4 * k);
      for (const [x, h, l] of [[250, 300, 270], [560, 360, 330], [850, 270, 250]]) { cx.fillStyle = mel([74, 106, 92], [196, 212, 228], k); cx.beginPath(); cx.moveTo(x - l, SOL - 60); cx.lineTo(x, SOL - 60 - h); cx.lineTo(x + l, SOL - 60); cx.fill(); }
      cx.fillStyle = mel([84, 158, 82], [240, 247, 252], k); cx.fillRect(70, SOL - 70, 900, 160);
      for (let i = 0; i < 9; i++) { const x = 130 + i * 98, y = SOL - 40 + (i % 3) * 18; cx.fillStyle = "#5b3f28"; cx.fillRect(x - 6, y - 20, 12, 26); for (let j = 0; j < 3; j++) { cx.fillStyle = mel([38, 118, 66], [214, 230, 240], borne(k * 1.6 - j * 0.2)); cx.beginPath(); cx.moveTo(x, y - 128 + j * 30); cx.lineTo(x + 26 + j * 12, y - 66 + j * 24); cx.lineTo(x - 26 - j * 12, y - 66 + j * 24); cx.fill(); } }
      const r = hasard(14); for (let i = 0; i < 130; i++) { const u = (t * (0.18 + r() * 0.2) + r()) % 1; cx.fillStyle = `rgba(255,255,255,${0.9 * k})`; cercle(cx, 70 + ((r() * 900 + Math.sin(t + i) * 30 + 900) % 900), 480 + u * 620, 2 + r() * 5); cx.fill(); }
    });
  },
  mer(cx, t, p, e) {                                       // la mer qui monte sur la ville ; « vide » : l'océan qui disparaît
    const k = ease.douce(prog(t, 0.4, 2.8)), y = e === "vide" ? mix(760, 1150, k) : e === "tsunami" ? 1010 : mix(1030, 870, k);
    cadre(cx, () => {
      if (e === "vide") {
        ciel(cx, "#3b78b4", "#e8c790"); cx.fillStyle = "#b08a58"; cx.beginPath(); cx.moveTo(70, 740); cx.bezierCurveTo(240, 760, 300, 1010, 520, 1030); cx.bezierCurveTo(720, 1040, 800, 900, 970, 800); cx.lineTo(970, 1100); cx.lineTo(70, 1100); cx.fill();
        vagues(cx, y, 7, t, "rgba(26,112,172,.92)"); cx.save(); cx.translate(500, Math.min(y, 1024)); cx.rotate(k > 0.8 ? 0.3 * prog(k, 0.8, 0.2) : Math.sin(t * 2) * 0.04); cx.fillStyle = "#c8323b"; cx.beginPath(); cx.moveTo(-90, -40); cx.lineTo(96, -40); cx.lineTo(66, 8); cx.lineTo(-62, 8); cx.fill(); cx.fillStyle = "#fff"; cx.fillRect(-34, -84, 72, 44); cx.restore();
        const r = hasard(3); for (let i = 0; i < 26; i++) { const u = (t * 0.35 + r()) % 1; cx.fillStyle = `rgba(255,255,255,${0.28 * (1 - u)})`; cercle(cx, 200 + r() * 640, y - u * 260, 14 + u * 34); cx.fill(); }
        return;
      }
      ciel(cx, "#16365e", "#7fb2d2"); immeubles(cx, 1040, () => 0.5, t, 5, 150, 390); cx.fillStyle = "#3b4a3f"; cx.fillRect(70, 1036, 900, 70);
      if (e === "tsunami") { const x = mix(1250, 330, ease.douce(prog(t, 0.2, 3.2))), H = 430; const g = cx.createLinearGradient(0, 600, 0, 1080); g.addColorStop(0, "#5fb8dd"); g.addColorStop(1, "#0b3f6d"); cx.fillStyle = g; cx.beginPath(); cx.moveTo(1100, 1100); cx.lineTo(1100, 1050 - H * 0.8); cx.quadraticCurveTo(x + 260, 1050 - H, x + 40, 1050 - H * 0.96); cx.quadraticCurveTo(x - 60, 1050 - H * 0.8, x - 30, 1050 - H * 0.62); cx.quadraticCurveTo(x + 70, 1050 - H * 0.72, x + 60, 900); cx.quadraticCurveTo(x + 40, 1040, x - 40, 1100); cx.fill(); const r = hasard(8); for (let i = 0; i < 60; i++) { cx.fillStyle = "rgba(255,255,255,.8)"; cercle(cx, x - 40 + r() * 170 + Math.sin(t * 9 + i) * 8, 1050 - H * (0.6 + r() * 0.42), 4 + r() * 12); cx.fill(); } }
      vagues(cx, y, 9, t, "rgba(22,104,164,.86)"); vagues(cx, y + 30, 8, t * 1.3 + 1, "rgba(10,66,120,.6)");
    });
    if (!e || e === "monte") { cx.strokeStyle = JAUNE; cx.lineWidth = 7; cx.setLineDash([18, 12]); cx.beginPath(); cx.moveTo(90, 1030); cx.lineTo(850, 1030); cx.stroke(); cx.setLineDash([]); fleche(cx, 860, 1030, 860, Math.min(1000, y), JAUNE, 13, 40); }
  },
  ville(cx, t, p, e) {                                     // la ville s'éteint, quartier après quartier
    const f = prog(t, 0.7, 1.9) * 1000;
    cadre(cx, () => {
      ciel(cx, "#050a1c", "#1b2c55"); lune(cx, 830, 580, 40, 0.8); const r = hasard(31); for (let i = 0; i < 60; i++) { cx.fillStyle = `rgba(255,255,255,${borne(f / 1000) * 0.8})`; cx.fillRect(80 + r() * 880, 490 + r() * 250, 3, 3); }
      immeubles(cx, 1040, (i, x) => (x - 70 < f ? (x - 70 > f - 120 && Math.sin(t * 40 + i) > 0 ? 0.5 : 0) : 1), t, 5, 160, 420); cx.fillStyle = "#0a1020"; cx.fillRect(70, 1036, 900, 70);
    });
    const a = 0.6 + 0.4 * Math.sin(t * 7); cx.globalAlpha *= f > 0 ? 1 : a; pictogramme(cx, "⚡", 200, 600, 150); if (f > 200) croix(cx, 200, 600, 56, ease.sortie(prog(f, 200, 200)));
  },
  reseau(cx, t, p) {                                       // Internet : les liaisons coupées une à une
    const r = hasard(17), N = Array.from({ length: 15 }, (_, i) => [130 + (i % 5) * 190 + (r() - 0.5) * 70, 560 + Math.floor(i / 5) * 210 + (r() - 0.5) * 80]), liens = [];
    for (let i = 0; i < N.length; i++) for (let j = i + 1; j < N.length; j++) if (Math.hypot(N[i][0] - N[j][0], N[i][1] - N[j][1]) < 270) liens.push([i, j, r()]);
    const f = prog(t, 0.7, 2.1); liens.forEach(([i, j, s], k) => { const mort = s < f; cx.strokeStyle = mort ? "rgba(255,75,75,.35)" : "rgba(95,224,255,.75)"; cx.lineWidth = 6; if (mort) cx.setLineDash([12, 16]); cx.beginPath(); cx.moveTo(...N[i]); cx.lineTo(...N[j]); cx.stroke(); cx.setLineDash([]); if (!mort) { const u = (t * 0.9 + k * 0.37) % 1; cx.fillStyle = JAUNE; cercle(cx, mix(N[i][0], N[j][0], u), mix(N[i][1], N[j][1], u), 9); cx.fill(); } });
    N.forEach(([x, y], i) => { const v = liens.some(([a, b, s]) => (a === i || b === i) && s >= f); halo(cx, x, y, 60, v ? "95,224,255" : "255,75,75", 0.4); cx.fillStyle = v ? "#0e4a68" : "#4a1620"; cercle(cx, x, y, 34); cx.fill(); cx.strokeStyle = v ? CYAN : ROUGE; cx.lineWidth = 6; cx.stroke(); });
  },
  foule(cx, t, p, e) {
    const bas = e === "baisse", k = ease.douce(prog(t, 0.4, 2.2)), n = 48, vis = bas ? mix(n, n * 0.3, k) : mix(n * 0.45, n, k), r = hasard(19), ordre = Array.from({ length: n }, (_, i) => i).sort((a, b) => ((a * 37) % n) - ((b * 37) % n));
    ordre.forEach((q, i) => { const x = 140 + (q % 8) * 108, y = 610 + Math.floor(q / 8) * 92, a = borne(vis - i); personne(cx, x, y + Math.sin(t * 3 + r() * 6) * 3, 82, a > 0.05 ? (bas ? `rgba(255,255,255,${0.25 + 0.75 * a})` : i > n * 0.45 ? `rgba(255,214,0,${a})` : "#fff") : "rgba(255,255,255,.12)"); });
  },
  plantes(cx, t, p, e) {
    const fane = e !== "pousse", k = ease.douce(prog(t, 0.5, 2.2));
    cadre(cx, () => {
      ciel(cx, mel([70, 150, 210], [110, 100, 92], fane ? k : 0), mel([198, 232, 246], [196, 176, 146], fane ? k : 0)); cx.fillStyle = mel([106, 74, 46], [126, 104, 78], fane ? k : 0); cx.fillRect(70, 960, 900, 140);
      for (let i = 0; i < 8; i++) {
        const x = 135 + i * 108, s = fane ? 1 : 0.2 + 0.8 * borne(k * 1.4 - i * 0.05), b = fane ? borne(k * 1.5 - (i % 4) * 0.12) : 0, h = 250 * s; cx.save(); cx.translate(x, 972); cx.rotate(b * 0.55 * (i % 2 ? 1 : -1) + Math.sin(t * 1.6 + i) * 0.03);
        cx.strokeStyle = mel([58, 140, 62], [122, 92, 54], b); cx.lineWidth = 13; cx.lineCap = "round"; cx.beginPath(); cx.moveTo(0, 0); cx.quadraticCurveTo(b * 40, -h * 0.6, b * 110, -h * (1 - b * 0.3)); cx.stroke();
        for (let j = 1; j < 5; j++) { cx.save(); cx.translate(b * 22 * j, -h * j / 5.4); cx.rotate((j % 2 ? -0.7 : 0.7) + b * (j % 2 ? -1 : 1)); cx.fillStyle = mel([72, 172, 78], [142, 104, 58], b); cx.beginPath(); cx.ellipse((j % 2 ? -1 : 1) * 32, 0, 36 * s, 14 * s, 0, 0, TAU); cx.fill(); cx.restore(); }
        cx.fillStyle = mel([255, 206, 50], [104, 76, 46], b); cercle(cx, b * 110, -h * (1 - b * 0.3), 25 * s); cx.fill(); cx.restore();
      }
      if (fane) { const r = hasard(10); for (let i = 0; i < 24; i++) { const u = (t * 0.3 + r()) % 1; cx.fillStyle = `rgba(150,110,60,${0.8 * k * (1 - u)})`; cx.save(); cx.translate(90 + r() * 860 + Math.sin(t * 2 + i) * 30, 700 + u * 330); cx.rotate(t * 2 + i); cx.fillRect(-9, -4, 18, 8); cx.restore(); } }
    });
  },
  asteroide(cx, t, p, e) {
    etoiles(cx, t); const T = e === "fonce" ? 99 : 1.3, x = 640, y = 900, R = 230; terre(cx, x, y, R, 20 - t * 6, { teinte: t > T ? [255, 110, 40, 0.35 * prog(t, T, 0.8)] : null });
    const u = e === "fonce" ? borne(0.15 + 0.5 * ease.douce(p)) : prog(t, 0, T), X = x - R * 0.62, Y = y - R * 0.68, ax = mix(90, X, u * u), ay = mix(500, Y, u * u);
    if (t < T) {
      const r = hasard(3); for (let i = 0; i < 44; i++) { const q = r(); cx.fillStyle = `rgba(255,${110 + q * 130},40,${0.55 * (1 - q)})`; cercle(cx, ax - q * 170 + (r() - 0.5) * 20, ay - q * 135 + (r() - 0.5) * 20, 36 * (1 - q) + 6); cx.fill(); }
      cx.fillStyle = "#6f6259"; cx.beginPath(); for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + t; const d = 48 + 9 * Math.sin(i * 2.7); cx.lineTo(ax + Math.cos(a) * d, ay + Math.sin(a) * d); } cx.fill(); cx.fillStyle = "#574b44"; cercle(cx, ax - 12, ay - 8, 12); cx.fill(); cercle(cx, ax + 16, ay + 13, 8); cx.fill();
    } else {
      const v = t - T; halo(cx, X, Y, 90 + 260 * ease.sortie(prog(v, 0, 0.7)), "255,200,90", 0.95 * (1 - 0.6 * prog(v, 0.5, 2)));
      cx.save(); cercle(cx, x, y, R); cx.clip(); for (const d of [0, 0.45, 0.9]) { const q = prog(v, d, 1.8); if (q > 0 && q < 1) { cx.strokeStyle = `rgba(255,230,160,${0.9 * (1 - q)})`; cx.lineWidth = 16; cercle(cx, X, Y, q * R * 2.1); cx.stroke(); } } cx.restore();
      const r = hasard(5); for (let i = 0; i < 50; i++) { const a = -2.3 + (r() - 0.5) * 2, s = 150 + r() * 300, q = borne(v * (0.4 + r() * 0.3)); cx.fillStyle = `rgba(255,${130 + r() * 90},50,${1 - q})`; cercle(cx, X + Math.cos(a) * s * q, Y + Math.sin(a) * s * q, 5 + r() * 9); cx.fill(); }
      if (v < 0.25) { cx.fillStyle = `rgba(255,255,255,${0.7 * (1 - v / 0.25)})`; cx.fillRect(0, 440, W, 760); }
    }
  },
  sismo(cx, t, p, e) {
    const calme = e !== "secousse", y = 800; cx.fillStyle = "#f3efe2"; cx.beginPath(); cx.roundRect(80, 540, 880, 520, 28); cx.fill(); cx.strokeStyle = "rgba(200,90,80,.28)"; cx.lineWidth = 2;
    for (let x = 80 - (t * 90) % 44; x < 960; x += 44) { if (x < 80) continue; cx.beginPath(); cx.moveTo(x, 542); cx.lineTo(x, 1058); cx.stroke(); } for (let i = 584; i < 1060; i += 44) { cx.beginPath(); cx.moveTo(80, i); cx.lineTo(960, i); cx.stroke(); }
    const s = u => (calme ? 5 * Math.sin(u * 9) + 3 * Math.sin(u * 23) : (Math.sin(u * 31) * 0.6 + Math.sin(u * 57) * 0.4) * (20 + 170 * borne((u - 0.9) * 1.2))); const xf = 780;
    cx.strokeStyle = calme ? "#1c8a4d" : "#c4212b"; cx.lineWidth = 7; cx.lineJoin = "round"; cx.beginPath(); for (let x = 80; x <= xf; x += 3) { const u = t - (xf - x) / 240; cx.lineTo(x, y + (u > 0 ? s(u) : 0)); } cx.stroke();
    const yy = y + s(t); cx.fillStyle = "#222"; cx.beginPath(); cx.moveTo(xf, yy); cx.lineTo(xf + 46, yy - 15); cx.lineTo(xf + 46, yy + 15); cx.fill(); cx.fillRect(xf + 40, yy - 8, 150, 16);
    if (calme) { const q = ease.sortie(prog(t, 0.8, 0.4)); cx.save(); cx.translate(520, 640); cx.scale(q, q); cx.fillStyle = VERT; cercle(cx, 0, 0, 58); cx.fill(); cx.strokeStyle = "#fff"; cx.lineWidth = 15; cx.lineCap = "round"; cx.beginPath(); cx.moveTo(-26, 2); cx.lineTo(-6, 24); cx.lineTo(30, -20); cx.stroke(); cx.restore(); }
  },
  trounoir(cx, t, p, e) {
    etoiles(cx, t, 110); const x = CX + 90, y = 800, disque = (a, b) => { for (let i = 0; i < 9; i++) { const R = 175 + i * 24; cx.strokeStyle = `rgba(255,${210 - i * 16},${120 - i * 12},${0.75 - i * 0.06})`; cx.lineWidth = 15; cx.setLineDash([260 + i * 14, 9]); cx.lineDashOffset = -t * (260 - i * 18); cx.beginPath(); cx.ellipse(x, y, R, R * 0.27, -0.12, a, b); cx.stroke(); } cx.setLineDash([]); };
    halo(cx, x, y, 420, "255,140,40", 0.35); disque(Math.PI, TAU); cx.strokeStyle = "#ffe2a0"; cx.lineWidth = 9; cercle(cx, x, y, 141); cx.stroke(); cx.fillStyle = "#000"; cercle(cx, x, y, 136); cx.fill(); disque(0, Math.PI);
    const k = ease.douce(prog(t, 0.3, 3)), px = mix(110, x - 150, k), l = 1 + k * 2.6; cx.save(); cx.translate(px, y - 60 * (1 - k)); cx.rotate(Math.PI / 2 - 0.1); cx.scale(1 / Math.sqrt(l), l); personne(cx, 0, 50, 112, "#fff"); cx.restore();
  },
  aimant(cx, t, p, e) {                                    // bouclier magnétique de la Terre, vent solaire qui frappe
    etoiles(cx, t); const x = 610, y = 800, f = e === "faible" ? 1 - 0.72 * ease.douce(prog(t, 0.7, 1.6)) : 1, inv = e === "inverse" ? Math.PI * ease.douce(prog(t, 0.8, 1.8)) : 0;
    cx.save(); cx.translate(x, y); cx.rotate(0.2 + inv); for (let i = 1; i < 6; i++) for (const s of [-1, 1]) { const R = 95 + i * 47 * f; cx.strokeStyle = `rgba(95,224,255,${(0.85 - i * 0.12) * (0.3 + 0.7 * f)})`; cx.lineWidth = 7; cx.setLineDash([26, 14]); cx.lineDashOffset = -t * 60 * s; cx.beginPath(); cx.ellipse(s * R * 0.62, 0, R * 0.62, R * 0.92, 0, 0, TAU); cx.stroke(); } cx.setLineDash([]); cx.restore();
    terre(cx, x, y, 128, 20 - t * 16); cx.save(); cx.translate(x, y); cx.rotate(0.2 + inv); txt(cx, "N", 0, -150, 58, ROUGE); txt(cx, "S", 0, 194, 58, CYAN); cx.restore();
    const r = hasard(23), stop = x - 150 - 190 * f; for (let i = 0; i < 60; i++) { const u = (t * (0.5 + r() * 0.4) + r()) % 1, yy = 520 + r() * 560, X = 60 + u * 620, dv = Math.abs(yy - y) < 300 * f && X > stop; cx.fillStyle = f < 0.6 || !dv ? "rgba(255,190,70,.9)" : "rgba(255,190,70,.0)"; if (X < x - 110) { cercle(cx, X, yy, 7); cx.fill(); } }
  },
  air(cx, t, p, e) {                                       // couche d'air autour de la Terre
    etoiles(cx, t); const x = CX, y = 830, R = 190, k = e === "perdu" ? 1 - ease.douce(prog(t, 0.7, 1.7)) : 1;
    for (let i = 4; i > 0; i--) { cx.fillStyle = `rgba(${90 + i * 10},${190 - i * 10},255,${0.16 * k})`; cercle(cx, x, y, R + i * 34 * (0.4 + 0.6 * k)); cx.fill(); }
    terre(cx, x, y, R, 20 - t * 10, { teinte: e === "perdu" ? [150, 140, 130, 0.5 * (1 - k)] : null });
    const r = hasard(29); for (let i = 0; i < 70; i++) { const a = r() * TAU + t * 0.15, d = R + 16 + r() * 110 + (1 - k) * (200 + r() * 260); cx.fillStyle = i % 5 ? `rgba(190,235,255,${0.85 * Math.max(k, 0.12)})` : `rgba(255,110,110,${0.95 * Math.max(k, 0.12)})`; cercle(cx, x + Math.cos(a) * d, y + Math.sin(a) * d * 0.95, 8); cx.fill(); }
  },
  avions(cx, t, p) {
    cadre(cx, () => {
      ciel(cx, "#59606e", "#b4aca4"); const r = hasard(41); for (let i = 0; i < 60; i++) { cx.fillStyle = gris(84 + r() * 40, 0.5, 3); cercle(cx, 70 + ((r() * 1000 + t * 30) % 1000), 500 + r() * 210, 40 + r() * 60); cx.fill(); }
      cx.fillStyle = "#3e434b"; cx.fillRect(70, 900, 900, 200); cx.fillStyle = "#fff"; for (let x = 90; x < 970; x += 120) cx.fillRect(x, 1040, 64, 9);
      for (let i = 0; i < 3; i++) { const x = 230 + i * 290, y = 940; cx.fillStyle = "#eef2f6"; cx.beginPath(); cx.roundRect(x - 120, y - 30, 230, 52, 26); cx.fill(); cx.beginPath(); cx.moveTo(x - 112, y - 20); cx.lineTo(x - 138, y - 88); cx.lineTo(x - 104, y - 88); cx.lineTo(x - 62, y - 24); cx.fill(); cx.fillStyle = "#c2cad4"; cx.beginPath(); cx.moveTo(x - 10, y); cx.lineTo(x - 66, y + 46); cx.lineTo(x - 34, y + 46); cx.lineTo(x + 40, y); cx.fill(); cx.fillStyle = "#2f7fc4"; for (let j = 0; j < 7; j++) cx.fillRect(x - 66 + j * 21, y - 14, 11, 12); cx.fillStyle = "#222"; cercle(cx, x + 66, y + 30, 11); cx.fill(); cercle(cx, x - 40, y + 34, 11); cx.fill(); }
    });
    croix(cx, CX, 680, 74, ease.sortie(prog(t, 0.6, 0.4)));
  },
  gravite(cx, t, p, e) {
    const lourd = e === "forte", k = ease.douce(prog(t, 0.6, 1.8));
    cadre(cx, () => {
      ciel(cx, "#16304f", "#5d8fb4"); cx.fillStyle = "#466b46"; cx.fillRect(70, 1010, 900, 90);
      const obj = [["🚗", 230, 170], ["🐕", 430, 120], ["🌳", 640, 190], ["🏠", 850, 200]];
      obj.forEach(([s, x, q], i) => { const h = lourd ? 0 : k * (150 + i * 46) + (t > 1 ? Math.sin(t * 1.3 + i * 2) * 16 * k : 0); cx.save(); cx.translate(x, 1015 - q * 0.42 - h); if (!lourd) cx.rotate(Math.sin(t * 0.8 + i * 2) * 0.35 * k); else cx.scale(1 + 0.16 * k, 1 - 0.3 * k), cx.translate(0, q * 0.12 * k); pictogramme(cx, s, 0, 0, q); cx.restore(); });
    });
    for (const x of [150, 330, 540, 750, 930]) { const u = (t * 0.8 + x * 0.01) % 1; cx.globalAlpha *= 1; if (lourd) fleche(cx, x, 540 + u * 90, x, 640 + u * 90, ROUGE, 14, 42); else fleche(cx, x, 1000 - u * 160, x, 920 - u * 160, CYAN, 11, 34); }
  },
  courant(cx, t, p, e) {                                   // le Gulf Stream : tapis roulant de l'Atlantique
    const k = e === "arret" ? 1 - ease.douce(prog(t, 0.9, 1.4)) : 1; terre(cx, CX, 810, 300, -42, { lat: 38 });
    const ch = (pts, c, s) => { cx.strokeStyle = c; cx.lineWidth = 24; cx.lineCap = "round"; cx.setLineDash([44, 30]); cx.lineDashOffset = -s; cx.shadowColor = "rgba(0,0,0,.6)"; cx.shadowBlur = 12; cx.beginPath(); cx.moveTo(...pts[0]); cx.bezierCurveTo(...pts[1], ...pts[2], ...pts[3]); cx.stroke(); cx.setLineDash([]); cx.shadowBlur = 0; };
    const av = e === "arret" ? 150 * (Math.min(t, 0.9) + ease.sortie(prog(t, 0.9, 1.4)) * 0.7) : 150 * t;
    ch([[354, 850], [420, 740], [520, 765], [626, 655]], mel([120, 130, 150], [255, 90, 60], k), av); ch([[592, 676], [545, 720], [500, 800], [545, 965]], mel([120, 130, 150], [70, 170, 255], k), av);
    if (e === "arret") croix(cx, 530, 790, 58, ease.sortie(prog(t, 2.1, 0.35)));
  },
  corps(cx, t, p, e) {                                     // le corps humain : organe touché qui clignote
    const x = CX, y = 1060, a = 0.55 + 0.45 * Math.sin(t * 6), k = ease.douce(p); halo(cx, x, 780, 380, "95,224,255", 0.22); cx.fillStyle = "#274a6e"; cx.strokeStyle = CYAN; cx.lineWidth = 7;
    cercle(cx, x, 610, 105); cx.fill(); cx.stroke(); cx.beginPath(); cx.moveTo(x - 38, 705); cx.lineTo(x - 38, 745); cx.bezierCurveTo(x - 230, 770, x - 235, 900, x - 240, y); cx.lineTo(x + 240, y); cx.bezierCurveTo(x + 235, 900, x + 230, 770, x + 38, 745); cx.lineTo(x + 38, 705); cx.fill(); cx.stroke();
    const org = { cerveau: ["🧠", x, 600, 150], coeur: ["🫀", x + 34, 860, 140], reins: ["", x, 950, 150] }[e] || ["🧠", x, 600, 150];
    halo(cx, org[1], org[2], 170 + 40 * a, "255,75,75", 0.35 + 0.5 * a * (0.4 + k)); if (org[0]) pictogramme(cx, org[0], org[1], org[2], org[3] * (1 + 0.06 * a));
    else for (const s of [-1, 1]) {                        // les deux reins
      cx.save(); cx.translate(org[1] + s * 62, org[2]); cx.scale(s * (1 + 0.06 * a), 1 + 0.06 * a); cx.fillStyle = "#b8483f";
      cx.beginPath(); cx.moveTo(-8, -52); cx.bezierCurveTo(50, -70, 62, 50, 2, 56); cx.bezierCurveTo(-34, 58, -26, 18, -10, 4); cx.bezierCurveTo(-20, -10, -36, -44, -8, -52); cx.fill();
      cx.fillStyle = "rgba(255,255,255,.25)"; cx.beginPath(); cx.ellipse(22, -16, 9, 24, -0.2, 0, TAU); cx.fill(); cx.restore();
    }
    for (const d of [0, 0.5]) { const u = (t * 0.7 + d) % 1; cx.strokeStyle = `rgba(255,90,90,${0.8 * (1 - u)})`; cx.lineWidth = 7; cercle(cx, org[1], org[2], 80 + u * 130); cx.stroke(); }
  },
  vitesse(cx, t, p) {
    const x = CX, y = 800, r = hasard(33); for (let i = 0; i < 130; i++) { const a = r() * TAU, u = (t * (0.5 + r() * 0.6) + r()) % 1, d0 = 40 + u * u * 520, d1 = d0 + 20 + u * 150; cx.strokeStyle = `rgba(${180 + r() * 75},${220 + r() * 35},255,${0.25 + 0.7 * u})`; cx.lineWidth = 2 + u * 7; cx.beginPath(); cx.moveTo(x + Math.cos(a) * d0, y + Math.sin(a) * d0 * 0.72); cx.lineTo(x + Math.cos(a) * d1, y + Math.sin(a) * d1 * 0.72); cx.stroke(); }
    halo(cx, x, y, 200, "255,255,255", 0.8); pictogramme(cx, "🚀", x + Math.sin(t * 9) * 5, y + 30 + Math.cos(t * 11) * 4, 230);
  },
};

export const SCENES_SCHEMA = Object.keys(S);

// une planche « schema » : la scène, puis sa légende (chiffre dit en grand compteur + ce qu'il compte, ou quelques mots)
export function schema(cx, pl, t) {
  const f = S[pl.scene]; if (!f) return;
  const dur = Math.max(1, pl.duree || 4); cx.save();
  cx.translate(W / 2, 880); cx.scale(0.87, 0.87); cx.translate(-CX, -860);   // la caméra pousse de 16 % : marge gardée
  cx.save(); f(cx, t, borne(t / dur), pl.etat || ""); cx.restore();
  const a = (pl.a && (pl.a.valeur ?? pl.a.texte)) ?? 0.5, q = ease.sortie(prog(t, a, 0.4)); if (q <= 0) { cx.restore(); return; }
  cx.save(); cx.globalAlpha *= q; cx.translate(0, (1 - q) * 40);
  if (pl.valeur) { txt(cx, pl.valeur, CX, 1190, 96, JAUNE, 800); if (pl.texte) txt(cx, pl.texte.toUpperCase(), CX, 1238, 36, "#fff", 760, 800); }
  else if (pl.texte) txt(cx, pl.texte.toUpperCase(), CX, 1185, 56, "#fff", 800);
  cx.restore(); cx.restore();
}
