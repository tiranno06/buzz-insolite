// MOTION DESIGN (05/12, demande de l'auteur après la vidéo Nvidia : « intègre des motion design, par exemple sur les puces
// Nvidia et toutes les infos qui vont avec, décrites dans la news ; dans toutes les futures vidéos »).
// Une animation EXPLIQUE ce que dit sa phrase, par-dessus le décor (3D ou carte) qui continue derrière :
//   puce      : une puce électronique dessinée (broches, cœurs qui s'allument, pistes où passent des signaux) + ses infos ;
//   serveurs  : baies d'un centre de données (diodes qui clignotent, données qui montent) + ses infos ;
//   objet     : tout autre objet central (pictogramme dans un viseur « plan technique ») + ses infos ;
//   flux      : quelque chose qui va d'un acteur à un autre (A → B), barré « BLOQUÉ » si c'est interdit ;
//   bourse    : une action qui monte ou baisse (▲ / ▼, pourcentage, bandeau qui défile) — aucune courbe inventée ;
//   chiffres  : 2 ou 3 chiffres clés qui défilent, chacun avec sa barre ;
//   liste     : 2 à 4 points clés qui s'affichent avec ✓ ou ✗.
// Tout ce qui est écrit vient du texte DIT (contrôlé par robot/motion.py). Rien ne dépend de l'horloge : image = f(t).
import { el, borne, prog, ease, mix, echapper, auMot } from "./moteur.js";

const W = 1080, H = 1920, JAUNE = "#ffd600", ROUGE = "#e8323f", VERT = "#2ecc71", BLEU = "#3b8cff";
const EMOJI = '"Noto Color Emoji", "Apple Color Emoji", sans-serif';
const frac = x => x - Math.floor(x);
// (05/12, l'auteur : « un motion design qui couvre les 3/4 de l'écran, c'est stupide ») : chaque forme est dessinée en
// PETIT dans une carte posée dans un coin ; G grossit les textes pour qu'ils restent lisibles une fois la forme réduite.
let G = 1, COMPACT = false, ombre = false;

function panneau(cx, y0, y1, t, titre) {
  const a = ease.sortie(prog(t, 0, 0.45));
  cx.save();
  cx.globalAlpha = a;
  const g = cx.createLinearGradient(0, y0, 0, y1); g.addColorStop(0, "rgba(10,18,40,.97)"); g.addColorStop(1, "rgba(6,10,24,.95)");
  cx.fillStyle = g; cx.beginPath(); cx.roundRect(60, y0, W - 120, y1 - y0, 36); cx.fill();
  cx.strokeStyle = "rgba(59,140,255,.35)"; cx.lineWidth = 3; cx.stroke();
  // coins de « viseur » qui se referment sur le panneau
  const k = mix(40, 0, ease.sortie(prog(t, 0, 0.6))), L = 54;
  cx.strokeStyle = JAUNE; cx.lineWidth = 7; cx.lineCap = "round";
  for (const [x, y, sx, sy] of [[60, y0, 1, 1], [W - 60, y0, -1, 1], [60, y1, 1, -1], [W - 60, y1, -1, -1]]) {
    const X = x - sx * k, Y = y - sy * k;
    cx.beginPath(); cx.moveTo(X, Y + sy * L); cx.lineTo(X, Y); cx.lineTo(X + sx * L, Y); cx.stroke();
  }
  // trame « plan technique »
  cx.globalAlpha = a * 0.10; cx.strokeStyle = "#8fb6ff"; cx.lineWidth = 1;
  for (let x = 90; x < W - 90; x += 40) { cx.beginPath(); cx.moveTo(x, y0 + 20); cx.lineTo(x, y1 - 20); cx.stroke(); }
  for (let y = y0 + 40; y < y1 - 20; y += 40) { cx.beginPath(); cx.moveTo(90, y); cx.lineTo(W - 90, y); cx.stroke(); }
  cx.globalAlpha = a;
  if (titre) {
    cx.font = "900 50px Poppins"; cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.fillStyle = JAUNE;
    cx.shadowColor = "#000"; cx.shadowBlur = 14;
    const p = ease.sortie(prog(t, 0.1, 0.5));
    cx.fillText(auMot(titre.toUpperCase(), 28), W / 2, y0 + 78 + (1 - p) * 20);
    cx.shadowBlur = 0;
    const lw = cx.measureText(auMot(titre.toUpperCase(), 28)).width * ease.douce(prog(t, 0.3, 0.6));
    cx.fillStyle = ROUGE; cx.fillRect(W / 2 - lw / 2, y0 + 96, lw, 6);
  }
  cx.restore();
}

// valeur qui défile (« 208 milliards » → 0… 208), le reste du texte tel quel
// (06/12, Nvidia r8 : « Novembre 2023 » défilait en « Novembre 1 380 ») : une DATE ou une ANNÉE ne défile jamais
const DATE = /janv|f[ée]vr|mars|avril|mai\b|juin|juil|ao[ûu]t|sept|octo|nove|d[ée]ce|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|^\D*(1[89]|20)\d\d\D*$|\d{1,2}\/\d{1,2}/i;
// (20/12) un compteur a fini 0,5 s avant la fin de sa planche (Yellowstone : « 0 », « 1 » vus au départ de la planche)
const finC = (sc, a0, d) => Math.max(0.3, Math.min(d, (Number(sc && sc.duree) || 99) - a0 - 0.5));
function compte(valeur, p) {
  if (DATE.test(String(valeur ?? ""))) return String(valeur).replace(/[\u202f\u00a0]/g, " ");
  const s = String(valeur ?? ""), m = s.match(/^([^\d]*)(\d+(?:[\s ]\d{3})*(?:[.,]\d+)?)(.*)$/);
  if (!m) return s;
  const brut = m[2].replace(/\s/g, ""), dec = (brut.split(/[.,]/)[1] || "").length, n = parseFloat(brut.replace(",", "."));
  // (06/12, Fort Hood : « 2 magistrats » et « 29+ » vus en train de défiler) : un petit nombre (12 au plus) s'affiche tout de suite
  if (n <= 12 && !dec) return s.replace(/[\u202f\u00a0]/g, " ");
  // espaces des milliers ordinaires (l'espace fine insécable de toLocaleString n'existe pas dans la police)
  return m[1] + (n * p).toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec }).replace(/[\u202f\u00a0]/g, " ") + m[3];
}

function texteCoupe(cx, s, x, y, larg, haut) {      // 2 lignes au plus
  const mots = String(s || "").split(/\s+/); let l = "", n = 0;
  for (const m of mots) {
    const e = (l + " " + m).trim();
    if (cx.measureText(e).width > larg && l) { cx.fillText(l, x, y + n * haut); l = m; if (++n >= 2) return; } else l = e;
  }
  if (l && n < 2) cx.fillText(l, x, y + n * haut);
}

// bulles d'information reliées à l'objet par un trait qui se dessine
function bulles(cx, infos, t, centre, places, debut = 0.9) {
  if (COMPACT) return;                               // en carte : les infos sont écrites en lignes sous la forme
  (infos || []).slice(0, places.length).forEach((inf, i) => {
    const a0 = inf.quand ?? (debut + i * 0.55), p = ease.sortie(prog(t, a0, 0.5));
    if (p <= 0) return;
    const [bx, by, cote] = places[i], [ox, oy] = centre(i);
    cx.save(); cx.globalAlpha = p;
    cx.strokeStyle = JAUNE; cx.lineWidth = 4;
    const ex = mix(ox, bx, ease.douce(prog(t, a0, 0.35))), ey = mix(oy, by, ease.douce(prog(t, a0, 0.35)));
    cx.beginPath(); cx.moveTo(ox, oy); cx.lineTo(ex, ey); cx.stroke();
    cx.fillStyle = JAUNE; cx.beginPath(); cx.arc(ox, oy, 9, 0, 7); cx.fill();
    cx.textAlign = cote; cx.textBaseline = "alphabetic";
    const x = bx + (cote === "left" ? 14 : cote === "right" ? -14 : 0);
    cx.font = "900 58px Poppins"; cx.fillStyle = "#fff"; cx.shadowColor = "#000"; cx.shadowBlur = 12;
    cx.fillText(compte(inf.valeur, ease.sortie(prog(t, a0 + 0.1, 0.9))), x, by - 8);
    cx.shadowBlur = 0; cx.font = "700 32px Poppins"; cx.fillStyle = "rgba(255,255,255,.85)";
    texteCoupe(cx, inf.texte, x, by + 34, 380, 38);
    cx.restore();
  });
}

const PLACES = (y) => [[110, y - 250, "left"], [W - 110, y - 250, "right"], [110, y + 250, "left"], [W - 110, y + 250, "right"]];

// ---------------------------------------------------------------- les formes
function puce(cx, sc, t, Y) {
  const k = mix(0.5, 1, ease.ressort(prog(t, 0.15, 0.7))) * (1 + 0.02 * Math.sin(t * 1.3));
  cx.save(); cx.translate(W / 2, Y); cx.rotate(-0.06 + 0.03 * Math.sin(t * 0.7)); cx.scale(k, k * 0.92);
  cx.globalAlpha = borne(prog(t, 0.15, 0.3));
  const S = 300, P = 380;
  // pistes vers l'extérieur avec des signaux qui circulent
  cx.lineWidth = 3;
  for (let i = 0; i < 24; i++) {
    const cote = i % 4, j = Math.floor(i / 4) - 2.5, off = j * 46, long = 120 + (i * 37) % 90;
    const [x0, y0, dx, dy] = [[off, -P / 2, 0, -1], [P / 2, off, 1, 0], [off, P / 2, 0, 1], [-P / 2, off, -1, 0]][cote];
    const pl = ease.douce(prog(t, 0.4 + (i % 6) * 0.05, 0.6));
    cx.strokeStyle = "rgba(255,214,0,.35)"; cx.beginPath(); cx.moveTo(x0, y0); cx.lineTo(x0 + dx * long * pl, y0 + dy * long * pl); cx.stroke();
    const q = frac(t * 0.9 + i * 0.137);
    if (pl >= 1) { cx.fillStyle = JAUNE; cx.shadowColor = JAUNE; cx.shadowBlur = 18; cx.beginPath(); cx.arc(x0 + dx * long * q, y0 + dy * long * q, 6, 0, 7); cx.fill(); cx.shadowBlur = 0; }
  }
  // support (circuit imprimé) et broches dorées
  cx.fillStyle = "#0e3b2c"; cx.beginPath(); cx.roundRect(-P / 2, -P / 2, P, P, 22); cx.fill();
  cx.strokeStyle = "#1c6b4f"; cx.lineWidth = 4; cx.stroke();
  const nb = Math.floor(16 * borne(prog(t, 0.3, 0.6)));
  cx.fillStyle = "#e6b54a";
  for (let i = 0; i < nb; i++) {
    const o = -P / 2 + 26 + i * (P - 52) / 15;
    cx.fillRect(o - 5, -P / 2 - 14, 10, 18); cx.fillRect(o - 5, P / 2 - 4, 10, 18); cx.fillRect(-P / 2 - 14, o - 5, 18, 10); cx.fillRect(P / 2 - 4, o - 5, 18, 10);
  }
  // la puce (métal) + ses cœurs qui s'allument en vague
  const g = cx.createLinearGradient(-S / 2, -S / 2, S / 2, S / 2); g.addColorStop(0, "#5b6676"); g.addColorStop(0.5, "#aeb8c6"); g.addColorStop(1, "#3c4552");
  cx.fillStyle = g; cx.beginPath(); cx.roundRect(-S / 2, -S / 2, S, S, 14); cx.fill();
  const N = 8, c = (S - 40) / N;
  for (let a = 0; a < N; a++) for (let b = 0; b < N; b++) {
    const onde = Math.sin((a + b) * 0.7 - t * 4) * 0.5 + 0.5, allume = prog(t, 0.6 + (a + b) * 0.04, 0.2);
    cx.fillStyle = `rgba(${mix(40, 120, onde * allume)},${mix(60, 200, onde * allume)},${mix(90, 255, onde * allume)},.9)`;
    cx.fillRect(-S / 2 + 20 + a * c + 3, -S / 2 + 20 + b * c + 3, c - 6, c - 6);
  }
  // reflet qui balaie
  const bx = mix(-S, S, frac(t * 0.35));
  const r = cx.createLinearGradient(bx - 60, 0, bx + 60, 0); r.addColorStop(0, "rgba(255,255,255,0)"); r.addColorStop(0.5, "rgba(255,255,255,.35)"); r.addColorStop(1, "rgba(255,255,255,0)");
  cx.save(); cx.beginPath(); cx.roundRect(-S / 2, -S / 2, S, S, 14); cx.clip(); cx.fillStyle = r; cx.fillRect(-S / 2, -S / 2, S, S); cx.restore();
  // nom gravé
  if (sc.nom) {
    const nom = auMot(String(sc.nom), 10);
    let taille = 84; cx.font = "900 84px Poppins";
    const largeur = cx.measureText(nom).width, place = S - 60;
    if (largeur > place) { taille = Math.max(30, Math.floor(84 * place / largeur)); cx.font = "900 " + taille + "px Poppins"; }
    cx.textAlign = "center"; cx.textBaseline = "middle";
    cx.fillStyle = "rgba(8,12,24,.75)"; cx.fillRect(-S / 2 + 20, -taille * 0.55, S - 40, taille * 1.1);
    cx.fillStyle = "#fff"; cx.fillText(nom, 0, 4);
  }
  cx.restore();
  bulles(cx, sc.infos, t, i => [W / 2 + (i % 2 ? 1 : -1) * 150 * k, Y + (i < 2 ? -1 : 1) * 150 * k], PLACES(Y));
}

function serveurs(cx, sc, t, Y) {
  const k = mix(0.6, 1, ease.ressort(prog(t, 0.15, 0.7)));
  cx.save(); cx.translate(W / 2, Y); cx.scale(k, k); cx.globalAlpha = borne(prog(t, 0.15, 0.3));
  for (let r = -1; r <= 1; r++) {
    const x = r * 150, h = 420, w = 120, monte = ease.sortie(prog(t, 0.2 + (r + 1) * 0.12, 0.5));
    cx.save(); cx.translate(x, (1 - monte) * 60);
    cx.fillStyle = "#151c2c"; cx.beginPath(); cx.roundRect(-w / 2, -h / 2, w, h, 10); cx.fill();
    cx.strokeStyle = "#2c3a5a"; cx.lineWidth = 4; cx.stroke();
    for (let s = 0; s < 12; s++) {
      const y = -h / 2 + 14 + s * 33;
      cx.fillStyle = "#222d45"; cx.fillRect(-w / 2 + 10, y, w - 20, 26);
      for (let d = 0; d < 3; d++) {
        const on = frac(Math.sin((r + 2) * 91.7 + s * 13.1 + d * 7.3 + Math.floor(t * 7) * 3.1) * 43758.5) > 0.45;
        cx.fillStyle = on ? (d === 2 ? VERT : BLEU) : "#33405e";
        cx.beginPath(); cx.arc(-w / 2 + 24 + d * 16, y + 13, 5, 0, 7); cx.fill();
      }
    }
    // données qui montent
    for (let q = 0; q < 6; q++) {
      const y = h / 2 - frac(t * 0.6 + q / 6 + r * 0.21) * (h + 160);
      cx.fillStyle = `rgba(59,140,255,${0.7 * borne(prog(t, 0.8, 0.4))})`; cx.fillRect(w / 2 + 6, y, 5, 22);
    }
    cx.restore();
  }
  cx.restore();
  bulles(cx, sc.infos, t, i => [W / 2 + (i % 2 ? 1 : -1) * 210 * k, Y + (i < 2 ? -1 : 1) * 160 * k], PLACES(Y));
}

function objet(cx, sc, t, Y) {
  const k = mix(0.4, 1, ease.ressort(prog(t, 0.15, 0.7)));
  cx.save(); cx.translate(W / 2, Y); cx.globalAlpha = borne(prog(t, 0.1, 0.3));
  cx.setLineDash([18, 14]); cx.lineWidth = 4;
  for (const [R, v, c] of [[210, 0.4, "rgba(59,140,255,.7)"], [250, -0.25, "rgba(255,214,0,.6)"]]) {
    cx.save(); cx.rotate(t * v); cx.strokeStyle = c; cx.beginPath(); cx.arc(0, 0, R * k, 0, 7); cx.stroke(); cx.restore();
  }
  cx.setLineDash([]);
  // balayage « scanner »
  cx.save(); cx.rotate(t * 1.6);
  const g = cx.createRadialGradient(0, 0, 0, 0, 0, 210 * k); g.addColorStop(0, "rgba(255,214,0,.0)"); g.addColorStop(1, "rgba(255,214,0,.22)");
  cx.fillStyle = g; cx.beginPath(); cx.moveTo(0, 0); cx.arc(0, 0, 210 * k, 0, 0.6); cx.closePath(); cx.fill(); cx.restore();
  cx.font = `${Math.round(230 * k)}px ${EMOJI}`; cx.fillStyle = "#fff"; cx.textAlign = "center"; cx.textBaseline = "middle";
  cx.fillText(sc.emoji || "📦", 0, 10 + Math.sin(t * 1.8) * 8);
  if (sc.nom && !COMPACT) { cx.font = "900 46px Poppins"; cx.fillStyle = "#fff"; cx.fillText(auMot(String(sc.nom).toUpperCase(), 22), 0, 290 * k); }
  cx.restore();
  bulles(cx, sc.infos, t, i => [W / 2 + (i % 2 ? 1 : -1) * 170 * k, Y + (i < 2 ? -1 : 1) * 140 * k], PLACES(Y));
}

function noeud(cx, n, x, y, t, a0) {
  const p = ease.ressort(prog(t, a0, 0.5));
  cx.save(); cx.globalAlpha = borne(prog(t, a0, 0.25)); cx.translate(x, y); cx.scale(p, p);
  cx.fillStyle = "rgba(255,255,255,.10)"; cx.strokeStyle = JAUNE; cx.lineWidth = 6;
  cx.beginPath(); cx.arc(0, 0, 120, 0, 7); cx.fill(); cx.stroke();
  cx.font = `130px ${EMOJI}`; cx.fillStyle = "#fff"; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillText(n.emoji || "🏢", 0, 6);
  cx.font = `900 ${Math.round(44 * G)}px Poppins`; cx.fillStyle = "#fff"; cx.shadowColor = "#000"; cx.shadowBlur = 10;
  cx.fillText(auMot(String(n.nom || "").toUpperCase(), 14), 0, 150 + 30 * G);
  cx.restore();
}

function flux(cx, sc, t, Y) {
  const A = [250, Y], B = [W - 250, Y], haut = 170;
  noeud(cx, sc.depuis || {}, A[0], A[1], t, 0.15); noeud(cx, sc.vers || {}, B[0], B[1], t, 0.35);
  const pt = u => { const x = mix(A[0] + 130, B[0] - 130, u); return [x, Y - Math.sin(u * Math.PI) * haut]; };
  const tracé = ease.douce(prog(t, 0.6, 0.6)), bloque = !!sc.bloque, tStop = 1.6;
  cx.save(); cx.lineWidth = 8; cx.lineCap = "round"; cx.setLineDash([22, 16]); cx.lineDashOffset = -t * 60;
  cx.strokeStyle = bloque && t > tStop ? "rgba(232,50,63,.8)" : "rgba(255,214,0,.85)";
  cx.beginPath(); for (let u = 0; u <= tracé + 1e-6; u += 0.02) { const [x, y] = pt(u); u ? cx.lineTo(x, y) : cx.moveTo(x, y); } cx.stroke();
  cx.setLineDash([]);
  // flèche au bout
  if (tracé >= 1) {
    const [x, y] = pt(1), [x0, y0] = pt(0.96), ang = Math.atan2(y - y0, x - x0);
    cx.fillStyle = cx.strokeStyle; cx.translate(x, y); cx.rotate(ang);
    cx.beginPath(); cx.moveTo(10, 0); cx.lineTo(-26, -20); cx.lineTo(-26, 20); cx.fill(); cx.setTransform(1, 0, 0, 1, 0, 0);
  }
  // ce qui circule (pictogramme ou points lumineux) ; bloqué : tout s'arrête au milieu
  if (tracé >= 1) for (let q = 0; q < 4; q++) {
    let u = frac((t - 1.2) * 0.35 + q / 4);
    if (bloque && t > tStop) u = Math.min(u, 0.42 - q * 0.04);
    const [x, y] = pt(u);
    cx.globalAlpha = bloque && t > tStop ? 0.5 : 1;
    if (sc.emoji_quoi) { cx.font = `60px ${EMOJI}`; cx.fillStyle = "#fff"; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillText(sc.emoji_quoi, x, y); }
    else { cx.fillStyle = JAUNE; cx.shadowColor = JAUNE; cx.shadowBlur = 20; cx.beginPath(); cx.arc(x, y, 12, 0, 7); cx.fill(); cx.shadowBlur = 0; }
  }
  cx.globalAlpha = 1;
  if (sc.quoi) {
    const p = ease.sortie(prog(t, 0.9, 0.4));
    cx.globalAlpha = p; cx.font = `800 ${Math.round(40 * G)}px Poppins`; cx.fillStyle = "#fff"; cx.textAlign = "center"; cx.textBaseline = "alphabetic";
    cx.shadowColor = "#000"; cx.shadowBlur = 12; cx.fillText(auMot(String(sc.quoi), 30), W / 2, Y - haut - 90); cx.shadowBlur = 0;
  }
  if (sc.tampon && t > tStop) {
    const p = ease.ressort(prog(t, tStop, 0.35));
    cx.save(); cx.globalAlpha = borne(prog(t, tStop, 0.15)); cx.translate(W / 2, Y + 360); cx.rotate(-0.08); cx.scale(mix(2.2, 1, p), mix(2.2, 1, p));
    cx.font = "900 86px Poppins"; const lw = cx.measureText(sc.tampon).width + 60;
    cx.strokeStyle = ROUGE; cx.lineWidth = 10; cx.strokeRect(-lw / 2, -70, lw, 100);
    cx.fillStyle = ROUGE; cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.fillText(sc.tampon, 0, 10); cx.restore();
  }
  if (bloque && t > tStop) {                          // tampon « BLOQUÉ » qui s'abat
    const p = ease.ressort(prog(t, tStop, 0.35));
    cx.globalAlpha = borne(prog(t, tStop, 0.15));
    cx.translate(W / 2, Y - haut * 0.8); cx.rotate(-0.12); cx.scale(mix(2.2, 1, p), mix(2.2, 1, p));
    cx.strokeStyle = ROUGE; cx.lineWidth = 18; cx.lineCap = "round";
    cx.beginPath(); cx.moveTo(-60, -60); cx.lineTo(60, 60); cx.moveTo(60, -60); cx.lineTo(-60, 60); cx.stroke();
    cx.font = `900 ${Math.round(58 * G)}px Poppins`; cx.fillStyle = ROUGE; cx.textAlign = "center"; cx.fillText(auMot(String(sc.mot_bloque || "BLOQUÉ").toUpperCase(), 12), 0, 130);
  }
  cx.restore();
}

function bourse(cx, sc, t, Y) {
  const v = String(sc.variation || ""), baisse = /^[−-]/.test(v.trim()) || sc.sens === "baisse";
  const C = baisse ? ROUGE : VERT, p = ease.ressort(prog(t, 0.2, 0.6));
  cx.save(); cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.globalAlpha = borne(prog(t, 0.15, 0.3));
  cx.font = `900 ${Math.round(64 * G)}px Poppins`; cx.fillStyle = "#fff"; cx.fillText(auMot(String(sc.nom || "").toUpperCase(), 18), W / 2, Y - 190);
  // grande flèche qui monte (ou descend) en boucle douce
  const dy = (baisse ? 1 : -1) * (20 + 14 * Math.sin(t * 2.2));
  cx.save(); cx.translate(W / 2, Y - 20 + dy); cx.scale(p, p); if (baisse) cx.rotate(Math.PI);
  cx.fillStyle = C; cx.shadowColor = C; cx.shadowBlur = 30;
  cx.beginPath(); cx.moveTo(0, -110); cx.lineTo(95, 10); cx.lineTo(36, 10); cx.lineTo(36, 100); cx.lineTo(-36, 100); cx.lineTo(-36, 10); cx.lineTo(-95, 10); cx.closePath(); cx.fill();
  cx.restore();
  cx.font = "900 150px Poppins"; cx.fillStyle = C; cx.shadowColor = "#000"; cx.shadowBlur = 16;
  cx.fillText(compte(v.replace(/^-/, "−"), ease.sortie(prog(t, 0.4, finC(sc, 0.4, 1.0)))), W / 2, Y + 230); cx.shadowBlur = 0;
  if (COMPACT) { cx.restore(); return; }              // en carte : ni phrase ni bandeau, la forme seule
  if (sc.texte) { cx.font = "700 36px Poppins"; cx.fillStyle = "rgba(255,255,255,.85)"; texteCoupe(cx, sc.texte, W / 2, Y + 300, 820, 44); }
  // bandeau qui défile
  cx.globalAlpha = borne(prog(t, 0.8, 0.4));
  cx.fillStyle = "rgba(0,0,0,.55)"; cx.fillRect(60, Y + 360, W - 120, 70);
  cx.save(); cx.beginPath(); cx.rect(60, Y + 360, W - 120, 70); cx.clip();
  cx.font = "800 38px Poppins"; cx.textAlign = "left"; const motif = `${String(sc.nom || "").toUpperCase()}  ${baisse ? "▼" : "▲"} ${v}     `;
  const lw = cx.measureText(motif).width || 300;
  for (let x = 60 - frac(t * 0.25) * lw; x < W; x += lw) { cx.fillStyle = C; cx.fillText(motif, x, Y + 408); }
  cx.restore(); cx.restore();
}

function chiffres(cx, sc, t, Y) {
  const items = (sc.infos || []).slice(0, 3), h = 190, y0 = Y - (items.length * h) / 2 + 20;
  if (items.length === 1) {                            // un seul chiffre clé : en très grand, au centre, avec un anneau qui se remplit
    const inf = items[0], a1 = inf.quand ?? 0.3, p = ease.sortie(prog(t, a1, 0.5)), r = 230;
    cx.save(); cx.globalAlpha = p;
    cx.lineWidth = 22; cx.strokeStyle = "rgba(255,255,255,.10)"; cx.beginPath(); cx.arc(W / 2, Y, r, 0, 7); cx.stroke();
    cx.strokeStyle = JAUNE; cx.lineCap = "round"; cx.beginPath();
    const pc = String(inf.valeur).match(/^(\d+(?:[.,]\d+)?)\s*%/), part = pc ? Math.max(0.01, Math.min(1, parseFloat(pc[1].replace(",", ".")) / 100)) : 1;   // (26/12) « 1 % » : 1 % de l'anneau
    cx.arc(W / 2, Y, r, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * part * ease.douce(prog(t, a1 + 0.1, 1.2))); cx.stroke();
    const v = compte(inf.valeur, ease.sortie(prog(t, a1 + 0.1, finC(sc, a1 + 0.1, 1.0)))), m = String(v).match(/^(\d+(?:[\s\u00a0\u202f]\d{3})*(?:[.,]\d+)?|\S+)\s*(.*)$/) || [0, v, ""];   // (17/12) « 1 000 km³ » entier
    cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.fillStyle = "#fff";
    cx.font = "900 150px Poppins"; const tg = Math.min(150, Math.floor(150 * 380 / Math.max(1, cx.measureText(m[1]).width)));
    cx.font = `900 ${tg}px Poppins`; cx.fillText(m[1], W / 2, Y + 30);
    cx.font = "800 52px Poppins"; cx.fillStyle = JAUNE; cx.fillText(auMot(String(m[2]).toUpperCase(), 16), W / 2, Y + 100);
    cx.font = "700 38px Poppins"; cx.fillStyle = "rgba(255,255,255,.9)"; texteCoupe(cx, inf.texte, W / 2, Y + r + 90, W - 260, 44);
    cx.restore();
    return;
  }
  items.forEach((inf, i) => {
    const a0 = inf.quand ?? (0.3 + i * 0.5), p = ease.sortie(prog(t, a0, 0.5)), y = y0 + i * h;
    cx.save(); cx.globalAlpha = p; cx.translate((1 - p) * -80, 0);
    cx.fillStyle = "rgba(255,255,255,.07)"; cx.beginPath(); cx.roundRect(110, y, W - 220, h - 30, 24); cx.fill();
    cx.fillStyle = [JAUNE, BLEU, ROUGE][i]; cx.fillRect(110, y, 12, h - 30);
    cx.font = "900 72px Poppins"; cx.fillStyle = "#fff"; cx.textAlign = "left"; cx.textBaseline = "alphabetic";
    cx.fillText(compte(inf.valeur, ease.sortie(prog(t, a0 + 0.1, finC(sc, a0 + 0.1, 1.0)))), 150, y + 82);
    cx.font = "700 32px Poppins"; cx.fillStyle = "rgba(255,255,255,.85)"; texteCoupe(cx, inf.texte, 150, y + 126, W - 340, 36);
    cx.restore();
  });
}

function liste(cx, sc, t, Y) {
  const pts = (sc.points || []).slice(0, 4), h = 150, y0 = Y - (pts.length * h) / 2 + 30;
  pts.forEach((q, i) => {
    const a0 = q.quand ?? (0.3 + i * 0.6), p = ease.sortie(prog(t, a0, 0.45)), y = y0 + i * h, ok = q.ok !== false;
    cx.save(); cx.globalAlpha = p;
    if (q.ok !== true && q.ok !== false) {               // (06/12) liste qui ne juge pas : un numéro, jamais une coche
      cx.fillStyle = JAUNE; cx.beginPath(); cx.arc(170, y + 40, 44, 0, 7); cx.fill();
      cx.font = "900 50px Poppins"; cx.fillStyle = "#111"; cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.fillText(String(i + 1), 170, y + 58);
      cx.font = "800 44px Poppins"; cx.fillStyle = "#fff"; cx.textAlign = "left";
      cx.translate((1 - p) * 60, 0); texteCoupe(cx, q.texte, 240, y + 30, W - 360, 50);
      cx.restore(); return;
    }
    cx.fillStyle = ok ? VERT : ROUGE; cx.beginPath(); cx.arc(170, y + 40, 44, 0, 7); cx.fill();
    cx.strokeStyle = "#fff"; cx.lineWidth = 11; cx.lineCap = cx.lineJoin = "round";
    const d = ease.douce(prog(t, a0 + 0.15, 0.35));
    cx.beginPath();
    if (ok) { cx.moveTo(150, y + 42); cx.lineTo(150 + 14 * borne(d * 2), y + 42 + 16 * borne(d * 2)); if (d > 0.5) cx.lineTo(164 + 26 * borne(d * 2 - 1), y + 58 - 36 * borne(d * 2 - 1)); }
    else { cx.moveTo(152, y + 22); cx.lineTo(152 + 36 * d, y + 22 + 36 * d); if (d > 0.5) { cx.moveTo(188, y + 22); cx.lineTo(188 - 36 * borne(d * 2 - 1), y + 22 + 36 * borne(d * 2 - 1)); } }
    cx.stroke();
    cx.font = "800 44px Poppins"; cx.fillStyle = "#fff"; cx.textAlign = "left"; cx.textBaseline = "alphabetic";
    cx.translate((1 - p) * 60, 0); texteCoupe(cx, q.texte, 240, y + 30, W - 360, 50);
    cx.restore();
  });
}

export const FORMES = { puce, serveurs, objet, flux, bourse, chiffres, liste };

// ---------------------------------------------------------------- la carte : petite, dans un coin, la scène continue autour
const CL = 450;                                       // largeur de la carte (moins de la moitié de l'écran)
// forme dessinée en petit : [échelle, hauteur de la zone, centre vertical de la forme par rapport à Y]
const VIGNETTE = { puce: [0.36, 290, 0], serveurs: [0.46, 230, 30], objet: [0.4, 230, 20], flux: [0.48, 250, -40], bourse: [0.46, 250, -10] };

function lignes(sc) {
  // (06/12, Nvidia r5 : « à sanctions » écrit en travers des noms de la petite animation « flux ») : en petit, ce qui circule
  // est écrit en ligne SOUS la forme, jamais dans la forme
  if (sc.forme === "flux" && sc.quoi) return [{ texte: String(sc.quoi), valeur: "" }, ...(sc.infos || []).filter(i => i && (i.valeur || i.texte)).slice(0, 1)];
  if (sc.forme === "liste") return (sc.points || []).slice(0, 3).map((q, k) => ({ liste: true, ok: q.ok, n: k + 1, texte: q.texte }));
  const infos = (sc.infos || []).filter(i => i && (i.valeur || i.texte));
  return infos.slice(0, sc.forme === "chiffres" ? 3 : 2);
}

function ligne(cx, l, i, x, y, t, a0) {
  const p = ease.sortie(prog(t, a0, 0.4));
  if (p <= 0) return;
  cx.save(); cx.globalAlpha = p; cx.translate((1 - p) * 30, 0); cx.textBaseline = "alphabetic"; cx.textAlign = "left";
  if (l.liste) {
    const juge = l.ok === true || l.ok === false;
    cx.fillStyle = !juge ? JAUNE : l.ok ? VERT : ROUGE; cx.beginPath(); cx.arc(x + 22, y + 34, 20, 0, 7); cx.fill();
    cx.font = "900 26px Poppins"; cx.fillStyle = juge ? "#fff" : "#111"; cx.textAlign = "center"; cx.fillText(!juge ? String(l.n) : l.ok ? "✓" : "✗", x + 22, y + 44);
    // (06/12, Fort Hood : texte des points écrit en noir sur la scène, illisible) : le texte est toujours BLANC
    cx.textAlign = "left"; cx.font = "800 28px Poppins"; cx.fillStyle = "#fff"; texteCoupe(cx, l.texte, x + 56, y + 32, CL - 100, 32);
  } else {
    cx.fillStyle = [JAUNE, BLEU, ROUGE][i % 3]; cx.fillRect(x, y + 8, 7, 62);
    cx.font = "900 40px Poppins"; cx.fillStyle = "#fff";
    cx.fillText(compte(l.valeur, ease.sortie(prog(t, a0 + 0.1, 0.9))), x + 20, y + 44);
    if (l.texte) { cx.font = "700 23px Poppins"; cx.fillStyle = "rgba(255,255,255,.85)"; texteCoupe(cx, l.texte, x + 20, y + 72, CL - 70, 26); }
  }
  cx.restore();
}

// contexte de dessin dont l'ombre ne peut pas être retirée par les formes : chaque trait, chaque texte garde son ombre
function fondu(cx) {
  return new Proxy(cx, {
    get(o, k) { const v = o[k]; return typeof v === "function" ? v.bind(o) : v; },
    set(o, k, v) {
      if (ombre && k === "shadowBlur") { o.shadowBlur = Math.max(v, 14); o.shadowColor = "rgba(0,0,0,.85)"; return true; }
      if (ombre && k === "shadowColor") return true;
      o[k] = v; return true;
    },
  });
}

export const motion = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = fondu(cv.getContext("2d"));
  const gauche = sc.cote === "gauche", x0 = gauche ? 34 : W - 34 - CL, y0 = sc.y0 ?? 430;
  const v = VIGNETTE[sc.forme], rangs = lignes(sc), hLigne = rangs[0]?.liste ? 74 : 86;
  const hTitre = sc.titre ? 62 : 18, hForme = v ? v[1] : 0;
  const hNom = sc.nom && ["puce", "serveurs"].includes(sc.forme) ? 40 : 0;
  const haut = hTitre + hForme + hNom + rangs.length * hLigne + 22;
  return t => {
    cx.clearRect(0, 0, W, H);
    ombre = false; cx.shadowBlur = 0; ombre = true; cx.shadowBlur = 14; cx.shadowOffsetY = 3;
    const a = ease.sortie(prog(t, 0, 0.45)), glisse = (1 - a) * (gauche ? -60 : 60);
    cx.save(); cx.translate(glisse, 0); cx.globalAlpha = a;
    // (05/12, l'auteur) PLUS AUCUN FOND : le motion design est posé directement sur la scène, fondu avec elle ; seule une
    // ombre portée douce sous chaque trait et chaque texte le garde lisible sur un décor clair
    ombre = true;
    if (sc.titre) {
      cx.font = "900 32px Poppins"; cx.textAlign = "left"; cx.textBaseline = "alphabetic"; cx.fillStyle = JAUNE;
      const titre = auMot(String(sc.titre).toUpperCase(), 24);
      // (06/12, Fort Hood : « CHEFS D'ACCUSATION LOUR » coupé par le bord) : la police rétrécit jusqu'à tenir dans la carte
      for (let f = 32; f > 20 && cx.measureText(titre).width > CL - 52; f -= 2) cx.font = `900 ${f}px Poppins`;
      cx.fillText(titre, x0 + 26, y0 + 46);
      cx.fillStyle = ROUGE; cx.fillRect(x0 + 26, y0 + 56, Math.min(CL - 52, cx.measureText(titre).width) * ease.douce(prog(t, 0.2, 0.5)), 4);
    }
    let y = y0 + hTitre;
    if (v) {                                          // la forme, en petit, qui reste animée
      cx.save(); cx.beginPath(); cx.rect(x0 + 6, y, CL - 12, hForme); cx.clip();
      const Yf = 960; cx.translate(x0 + CL / 2, y + hForme / 2 + v[2]); cx.scale(v[0], v[0]); cx.translate(-W / 2, -Yf);
      G = 1 / v[0] * 0.55; COMPACT = true;
      try { (FORMES[sc.forme] || objet)(cx, sc.forme === "flux" ? { ...sc, quoi: "" } : sc, t, Yf); } finally { G = 1; COMPACT = false; }
      cx.restore();
      y += hForme;
    }
    if (hNom) {
      cx.font = "900 30px Poppins"; cx.fillStyle = "#fff"; cx.textAlign = "center"; cx.textBaseline = "alphabetic";
      cx.fillText(auMot(String(sc.nom).toUpperCase(), 20), x0 + CL / 2, y + 30); y += hNom;
    }
    rangs.forEach((l, i) => ligne(cx, l, i, x0 + 22, y + i * hLigne, t, 0.6 + i * 0.45));
    cx.restore();
    ombre = false;
  };
};
