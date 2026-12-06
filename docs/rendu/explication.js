// (05/12, l'auteur après l'essai Nvidia : « oui vas-y ») MOTION DESIGN PLEIN ÉCRAN comme BASE de la vidéo pour les sujets
// SANS action physique (procès, économie, décision, techno, science, santé…) ; la 3D reste pour les accidents, feux, catastrophes.
// Un fond animé reste toute la vidéo ; chaque « planche » raconte une étape du récit (entrée qui glisse, sortie vers la
// gauche), un chapitre « 2 · L'AUDITION » sous le titre. Rien ne dépend de l'horloge : image = f(t).
import { el, borne, prog, ease, mix } from "./moteur.js";
import { FORMES } from "./motion.js";

const W = 1080, H = 1920, JAUNE = "#ffd600", ROUGE = "#e8323f", VERT = "#2ecc71", BLEU = "#3b8cff";
const EMOJI = '"Noto Color Emoji", "Apple Color Emoji", sans-serif';
const Y = 860;                                   // centre de la zone libre (sous le titre, au-dessus des sous-titres)
const ENTREE = 0.45, SORTIE = 0.35;

// ---------------------------------------------------------------- fond qui vit toute la vidéo
function fond(cx, t, points) {
  const g = cx.createLinearGradient(0, 0, W * (0.7 + 0.2 * Math.sin(t * 0.15)), H);
  g.addColorStop(0, "#070d1d"); g.addColorStop(0.5 + 0.08 * Math.sin(t * 0.22), "#0f1d3d"); g.addColorStop(1, "#070d1d");
  cx.fillStyle = g; cx.fillRect(0, 0, W, H);
  // halos rouge et jaune qui dérivent (couleurs de la chaîne)
  for (const [c, ph, r] of [["232,50,63", 0, 620], ["255,214,0", 2.1, 520], ["59,140,255", 4.2, 700]]) {
    const x = W / 2 + Math.sin(t * 0.11 + ph) * 420, y = H * 0.45 + Math.cos(t * 0.09 + ph) * 520;
    const h = cx.createRadialGradient(x, y, 0, x, y, r); h.addColorStop(0, `rgba(${c},.16)`); h.addColorStop(1, `rgba(${c},0)`);
    cx.fillStyle = h; cx.fillRect(0, 0, W, H);
  }
  // trame « dossier d'enquête » qui glisse lentement
  cx.strokeStyle = "rgba(143,182,255,.07)"; cx.lineWidth = 2;
  const d = (t * 14) % 60;
  for (let x = -60 + d; x < W; x += 60) { cx.beginPath(); cx.moveTo(x, 0); cx.lineTo(x, H); cx.stroke(); }
  for (let y = -60 + d; y < H; y += 60) { cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke(); }
  for (const [x, y, rr, ph] of points) {
    const yy = (y - t * (10 + ph * 16)) % H, a = 0.25 + 0.25 * Math.sin(t * 1.3 + ph * 9);
    cx.globalAlpha = Math.max(0, a); cx.fillStyle = ph > 0.6 ? JAUNE : "#9fc2ff";
    cx.beginPath(); cx.arc(x + Math.sin(t * 0.8 + ph * 6) * 12, yy < 0 ? yy + H : yy, rr, 0, 7); cx.fill();
  }
  cx.globalAlpha = 1;
}

// ---------------------------------------------------------------- petits outils
function texte(cx, s, x, y, taille, poids = 900, couleur = "#fff", align = "center") {
  cx.font = `${poids} ${taille}px Poppins`; cx.fillStyle = couleur; cx.textAlign = align; cx.textBaseline = "alphabetic";
  cx.shadowColor = "rgba(0,0,0,.8)"; cx.shadowBlur = 14; cx.fillText(s, x, y); cx.shadowBlur = 0;
}
function lignesDe(cx, s, larg) {
  const mots = String(s || "").split(/\s+/), out = []; let l = "";
  for (const m of mots) { const e = (l + " " + m).trim(); if (cx.measureText(e).width > larg && l) { out.push(l); l = m; } else l = e; }
  if (l) out.push(l); return out;
}
// une personne : avatar stylisé (aucune vraie photo), nom, rôle ; l'anneau prend la couleur de son camp
function avatar(cx, x, y, r, couleur, t, a0 = 0) {
  const p = ease.ressort(prog(t, a0, 0.6));
  cx.save(); cx.translate(x, y); cx.scale(p, p); cx.globalAlpha = borne(prog(t, a0, 0.25));
  const g = cx.createLinearGradient(0, -r, 0, r); g.addColorStop(0, "#22324f"); g.addColorStop(1, "#0d1527");
  cx.fillStyle = g; cx.beginPath(); cx.arc(0, 0, r, 0, 7); cx.fill();
  cx.save(); cx.beginPath(); cx.arc(0, 0, r - 6, 0, 7); cx.clip();
  cx.fillStyle = "#c9d6ee"; cx.beginPath(); cx.arc(0, -r * 0.18, r * 0.36, 0, 7); cx.fill();
  cx.beginPath(); cx.ellipse(0, r * 0.78, r * 0.68, r * 0.52, 0, Math.PI, 0); cx.fill();
  cx.restore();
  cx.strokeStyle = couleur; cx.lineWidth = 10; cx.beginPath();
  cx.arc(0, 0, r, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * ease.douce(prog(t, a0 + 0.2, 0.8))); cx.stroke();
  // onde « il parle »
  const q = (t * 0.9) % 1; cx.globalAlpha *= (1 - q) * 0.6; cx.lineWidth = 4;
  cx.beginPath(); cx.arc(0, 0, r + 10 + q * 50, 0, 7); cx.stroke();
  cx.restore();
}
function bulle(cx, s, x, y, larg, t, a0, couleur = "#fff") {
  const p = ease.sortie(prog(t, a0, 0.4)); if (p <= 0) return;
  const n = Math.floor(s.length * borne(prog(t, a0 + 0.1, Math.max(0.6, s.length * 0.035))));   // le texte s'écrit
  cx.save(); cx.globalAlpha = p; cx.translate(0, (1 - p) * 30);
  cx.font = "800 50px Poppins"; const ls = lignesDe(cx, "« " + s + " »", larg - 70), h = ls.length * 62 + 50;
  cx.fillStyle = couleur; cx.beginPath(); cx.roundRect(x - larg / 2, y, larg, h, 30); cx.fill();
  cx.beginPath(); cx.moveTo(x - 30, y); cx.lineTo(x, y - 34); cx.lineTo(x + 30, y); cx.fill();
  let reste = n + 4;                                   // « + espace comptés
  cx.fillStyle = "#111"; cx.textAlign = "center"; cx.textBaseline = "alphabetic";
  ls.forEach((l, i) => { const v = l.slice(0, Math.max(0, reste)); reste -= l.length + 1; cx.fillText(v, x, y + 70 + i * 62); });
  cx.restore();
  return h;
}
function hauteurBulle(cx, s, larg) {
  cx.save(); cx.font = "800 50px Poppins"; const h = lignesDe(cx, "« " + s + " »", larg - 70).length * 62 + 50; cx.restore(); return h;
}
function horloge(cx, x, y, r, t, heures) {
  const p = ease.sortie(prog(t, 0.3, 0.4));
  cx.save(); cx.translate(x, y); cx.globalAlpha = p;
  cx.fillStyle = "rgba(255,255,255,.08)"; cx.beginPath(); cx.arc(0, 0, r, 0, 7); cx.fill();
  cx.strokeStyle = "#fff"; cx.lineWidth = 6; cx.stroke();
  const u = ease.douce(prog(t, 0.5, 3.2)) * heures;   // la grande aiguille fait « heures » tours
  cx.fillStyle = "rgba(255,214,0,.25)"; cx.beginPath(); cx.moveTo(0, 0); cx.arc(0, 0, r - 8, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * (u / 12)); cx.fill();
  for (let k = 0; k < 12; k++) { const a = k * Math.PI / 6; cx.fillStyle = "#fff"; cx.fillRect(Math.cos(a) * (r - 22) - 3, Math.sin(a) * (r - 22) - 3, 6, 6); }
  cx.strokeStyle = JAUNE; cx.lineWidth = 8; cx.lineCap = "round";
  cx.beginPath(); cx.moveTo(0, 0); cx.lineTo(Math.sin(u * 2 * Math.PI) * (r - 30), -Math.cos(u * 2 * Math.PI) * (r - 30)); cx.stroke();
  cx.strokeStyle = "#fff"; cx.beginPath(); cx.moveTo(0, 0); cx.lineTo(Math.sin(u / 12 * 2 * Math.PI) * (r - 60), -Math.cos(u / 12 * 2 * Math.PI) * (r - 60)); cx.stroke();
  cx.restore();
}
const compteur = (v, p) => String(Math.round(v * p));

// ---------------------------------------------------------------- les planches propres à l'essai
const PLANCHES = {
  personne(cx, pl, t) {
    avatar(cx, W / 2, Y - 170, 150, pl.couleur || JAUNE, t, 0);
    texte(cx, String(pl.nom || "").toUpperCase().slice(0, 22), W / 2, Y + 60, 76, 900, "#fff");
    cx.font = "700 40px Poppins"; lignesDe(cx, pl.role || "", W - 240).slice(0, 2).forEach((l, i) => texte(cx, l, W / 2, Y + 120 + i * 48, 40, 700, "rgba(255,255,255,.85)"));
    if (pl.citation) bulle(cx, pl.citation, W / 2, Y + 240, W - 200, t, 0.8, pl.bulle || "#fff");
    // (06/12, Nvidia r6 : la pastille « PASSE 11 HEURES D'AUDITION » cachait la bulle) : les pastilles passent SOUS la bulle
    const yPoints = pl.citation ? Y + 240 + hauteurBulle(cx, pl.citation, W - 200) + 90 : Y + 270;
    if (pl.tampon) {
      const p = ease.ressort(prog(t, 1.3, 0.35)); if (t > 1.3) {
        cx.save(); cx.globalAlpha = borne(prog(t, 1.3, 0.15)); cx.translate(W / 2, Y + 300); cx.rotate(-0.07); cx.scale(mix(2, 1, p), mix(2, 1, p));
        cx.font = "900 64px Poppins"; const lw = Math.min(W - 160, cx.measureText(pl.tampon).width + 50);
        cx.strokeStyle = ROUGE; cx.lineWidth = 9; cx.strokeRect(-lw / 2, -62, lw, 88);
        cx.fillStyle = ROUGE; cx.textAlign = "center"; cx.fillText(pl.tampon, 0, 4); cx.restore();
      }
    }
    (pl.points || []).forEach((q, i) => {           // ce qu'il ou elle fait (accuse, réclame, soutient…)
      const a0 = 0.8 + i * 0.6, p = ease.ressort(prog(t, a0, 0.45)); if (t < a0) return;
      cx.save(); cx.translate(W / 2, yPoints + i * 120); cx.scale(p, p); cx.globalAlpha = borne(prog(t, a0, 0.2));
      cx.font = "900 50px Poppins"; const lw = cx.measureText(q.toUpperCase()).width + 70;
      cx.fillStyle = pl.couleur || ROUGE; cx.beginPath(); cx.roundRect(-lw / 2, -55, lw, 90, 45); cx.fill();
      cx.fillStyle = "#fff"; cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.fillText(q.toUpperCase(), 0, 8); cx.restore();
    });
    if (pl.emoji) { cx.font = `120px ${EMOJI}`; cx.textAlign = "center"; cx.fillStyle = "#fff"; cx.globalAlpha = borne(prog(t, 1, 0.3));
      cx.fillText(pl.emoji, W / 2 + 150, Y - 40 + Math.sin(t * 2) * 8); cx.globalAlpha = 1; }
  },
  duree(cx, pl, t) {                                 // une personne + une horloge qui tourne autant d'heures que dit
    const h = Math.max(1, Math.min(48, parseFloat(String(pl.valeur).replace(",", ".")) || 1));
    if (pl.nom) {
      avatar(cx, 290, Y - 150, 130, pl.couleur || JAUNE, t, 0);
      texte(cx, String(pl.nom).toUpperCase().slice(0, 18), 290, Y + 40, 50);
      if (pl.role) texte(cx, String(pl.role).slice(0, 26), 290, Y + 90, 34, 700, "rgba(255,255,255,.85)");
    }
    const x = pl.nom ? 790 : W / 2;
    horloge(cx, x, Y - 150, 170, t, /heure/i.test(pl.valeur) ? h : 12);
    const p = ease.sortie(prog(t, 0.5, 3.2)), num = String(pl.valeur).match(/[\d,.]+/);
    texte(cx, (num ? String(Math.round(parseFloat(num[0].replace(",", ".")) * p)) : "") + String(pl.valeur).replace(/^[\d,.\s]+/, " ").toUpperCase().slice(0, 14), x, Y + 100, 74, 900, JAUNE);
    if (pl.texte) texte(cx, String(pl.texte).slice(0, 24), x, Y + 150, 36, 700);
    const f = ease.douce(prog(t, 1.6, 0.6));
    if (pl.mention && f > 0) {
      cx.save(); cx.globalAlpha = f; cx.fillStyle = "rgba(255,255,255,.08)"; cx.beginPath(); cx.roundRect(170, Y + 230, W - 340, 140, 30); cx.fill();
      cx.font = `80px ${EMOJI}`; cx.textAlign = "center"; cx.fillStyle = "#fff"; cx.fillText(pl.emoji || "🔒", 290, Y + 330);
      texte(cx, String(pl.mention).toUpperCase().slice(0, 16), 620, Y + 325, 58, 900, "#fff"); cx.restore();
    }
  },
  lieu(cx, pl, t) {                                   // un lieu (pictogramme) + 1 ou 2 cartes d'infos (date, durée…)
    cx.font = `260px ${EMOJI}`; cx.textAlign = "center"; cx.fillStyle = "#fff"; cx.globalAlpha = borne(prog(t, 0, 0.3));
    cx.fillText(pl.emoji || "🏛️", W / 2, Y - 60 + Math.sin(t * 1.4) * 6); cx.globalAlpha = 1;
    if (pl.titre) texte(cx, String(pl.titre).toUpperCase().slice(0, 32), W / 2, Y + 50, 46, 900, JAUNE);
    const cartes = (pl.cartes || []).slice(0, 2), n = cartes.length;
    cartes.forEach((c, i) => {
      const p = ease.ressort(prog(t, 0.6 + i * 0.4, 0.5)), x = n === 1 ? W / 2 : 300 + i * 480;
      cx.save(); cx.translate(x, Y + 220); cx.scale(p, p); cx.globalAlpha = borne(prog(t, 0.6 + i * 0.4, 0.2));
      cx.fillStyle = "rgba(255,255,255,.08)"; cx.beginPath(); cx.roundRect(-210, -90, 420, 190, 26); cx.fill();
      cx.fillStyle = [BLEU, ROUGE][i]; cx.fillRect(-210, -90, 420, 14);
      texte(cx, String(c.grand || "").toUpperCase().slice(0, 10), 0, 25, 72);
      texte(cx, String(c.petit || "").toUpperCase().slice(0, 22), 0, 75, 28, 700, "rgba(255,255,255,.85)"); cx.restore();
    });
  },
  contraste(cx, pl, t) {                              // avant / après : ce qui était dit (✗) puis ce qui est vrai (✓)
    (pl.lignes || []).slice(0, 2).forEach((l, i) => {
      const a0 = i ? 1.4 : 0.3, ok = l.ok !== false, p = ease.sortie(prog(t, a0, 0.45)), y = Y - 230 + i * 300;
      cx.save(); cx.globalAlpha = p; cx.translate((1 - p) * 80, 0);
      cx.fillStyle = "rgba(255,255,255,.07)"; cx.beginPath(); cx.roundRect(110, y, W - 220, 230, 28); cx.fill();
      cx.fillStyle = ok ? VERT : ROUGE; cx.beginPath(); cx.arc(210, y + 115, 58, 0, 7); cx.fill();
      texte(cx, ok ? "✓" : "✗", 210, y + 140, 72, 900, "#fff");
      texte(cx, String(l.quand || "").toUpperCase().slice(0, 22), 300, y + 85, 40, 900, ok ? VERT : ROUGE, "left");
      cx.font = "800 44px Poppins"; lignesDe(cx, l.quoi, W - 460).slice(0, 2).forEach((x, k) => texte(cx, x, 300, y + 145 + k * 52, 44, 800, "#fff", "left"));
      cx.restore();
    });
    if (pl.conclusion && t > 2.3) { const p = ease.ressort(prog(t, 2.3, 0.4)); cx.save(); cx.translate(W / 2, Y + 400); cx.scale(p, p);
      texte(cx, String(pl.conclusion).toUpperCase().slice(0, 18), 0, 0, 92, 900, JAUNE); cx.restore(); }
  },
  duel(cx, pl, t) {                                   // deux personnes face à face
    // (06/12, Nvidia r6 : deux barres jaune et bleue qui ne mesuraient RIEN) : plus de barres ; un éclair « face à face »
    // entre les deux, la couleur dit le camp (vert = soutient, rouge = s'oppose)
    (pl.gens || []).slice(0, 2).forEach((g, i) => {
      const x = 290 + i * 500, c = g.couleur || (g.plus ? VERT : ROUGE);
      avatar(cx, x, Y - 120, 130, c, t, i * 0.3);
      texte(cx, String(g.nom || "").toUpperCase().slice(0, 16), x, Y + 70, 48); texte(cx, String(g.role || "").slice(0, 24), x, Y + 118, 32, 700, "rgba(255,255,255,.85)");
    });
    const p = ease.ressort(prog(t, 0.9, 0.45));
    if (p > 0) { cx.save(); cx.translate(W / 2 + 15, Y - 120); cx.scale(p, p); texte(cx, "VS", 0, 30, 90, 900, JAUNE); cx.restore(); }
    if (pl.titre) texte(cx, String(pl.titre).toUpperCase().slice(0, 26), W / 2, Y + 300, 50, 900, JAUNE);
  },
  question(cx, pl, t) {},
};

// ---------------------------------------------------------------- la scène
export const explication = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const r = (k => () => (k = (k * 16807) % 2147483647) / 2147483647)(41);
  const points = Array.from({ length: 50 }, () => [r() * W, r() * H, 1.5 + r() * 4, r()]);
  const planches = sc.planches || [];
  return t => {
    cx.clearRect(0, 0, W, H);
    fond(cx, t, points);
    planches.forEach((pl, i) => {
      const fin = pl.fin, visible = t >= pl.debut - 0.01 && t < fin + SORTIE;
      if (!visible) return;
      const tl = t - pl.debut, ent = ease.sortie(prog(tl, 0, ENTREE)), sor = i === planches.length - 1 ? 0 : ease.douce(prog(t, fin, SORTIE));
      cx.save();
      cx.globalAlpha = Math.min(ent, 1 - sor);
      cx.translate((1 - ent) * 140 - sor * 200, 0);
      // chapitre
      if (pl.chapitre) {
        cx.font = "900 34px Poppins"; const s = pl.chapitre.toUpperCase(), lw = cx.measureText(s).width + 50;
        cx.fillStyle = ROUGE; cx.beginPath(); cx.roundRect(70, 440, lw, 58, 14); cx.fill();
        cx.fillStyle = "#fff"; cx.textAlign = "left"; cx.textBaseline = "alphabetic"; cx.fillText(s, 95, 481);
      }
      if (PLANCHES[pl.forme]) PLANCHES[pl.forme](cx, pl, tl);
      else if (FORMES[pl.forme]) FORMES[pl.forme](cx, pl, tl, Y);
      cx.restore();
    });
  };
};
