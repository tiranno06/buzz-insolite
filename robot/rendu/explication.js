// (05/12, l'auteur après l'essai Nvidia : « oui vas-y ») MOTION DESIGN PLEIN ÉCRAN comme BASE de la vidéo pour les sujets
// SANS action physique (procès, économie, décision, techno, science, santé…) ; la 3D reste pour les accidents, feux, catastrophes.
// Un fond animé reste toute la vidéo ; chaque « planche » raconte une étape du récit (entrée qui glisse, sortie vers la
// gauche), un chapitre « 2 · L'AUDITION » sous le titre. Rien ne dépend de l'horloge : image = f(t).
import { el, borne, prog, ease, mix, auMot } from "./moteur.js";
import { FORMES } from "./motion.js";
import { schema, prechargerSchemas } from "./schemas.js";

const W = 1080, H = 1920, JAUNE = "#ffd600", ROUGE = "#e8323f", VERT = "#2ecc71", BLEU = "#3b8cff";
const EMOJI = '"Noto Color Emoji", "Apple Color Emoji", sans-serif';
const Y = 860;                                   // centre de la zone libre (sous le titre, au-dessus des sous-titres)
const ENTREE = 0.45, SORTIE = 0.35;

// ---------------------------------------------------------------- fond qui vit toute la vidéo
// (18/12, P4 du prompt de ChatGPT) direction artistique propre à chaque niche : « science » pour les « Et si… ? »
// (bleu nuit, cyan, papier millimétré de laboratoire, orbites), le rouge et jaune de la chaîne sinon
const PALETTES = {
  chaine: { fond: ["#070d1d", "#0f1d3d"], halos: [["232,50,63", 0, 620], ["255,214,0", 2.1, 520], ["59,140,255", 4.2, 700]], trame: "143,182,255" },
  science: { fond: ["#030b16", "#06253a"], halos: [["0,200,255", 0, 680], ["120,255,214", 2.1, 520], ["90,110,255", 4.2, 700]], trame: "110,220,255" },
};
function fond(cx, t, points, palette = "chaine") {
  const P = PALETTES[palette] || PALETTES.chaine;
  const g = cx.createLinearGradient(0, 0, W * (0.7 + 0.2 * Math.sin(t * 0.15)), H);
  g.addColorStop(0, P.fond[0]); g.addColorStop(0.5 + 0.08 * Math.sin(t * 0.22), P.fond[1]); g.addColorStop(1, P.fond[0]);
  cx.fillStyle = g; cx.fillRect(0, 0, W, H);
  if (palette === "science") {                        // papier millimétré + orbites qui tournent lentement
    cx.strokeStyle = "rgba(110,220,255,.035)"; cx.lineWidth = 1;
    for (let x = 0; x < W; x += 20) { cx.beginPath(); cx.moveTo(x, 0); cx.lineTo(x, H); cx.stroke(); }
    for (let y = 0; y < H; y += 20) { cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke(); }
    cx.save(); cx.translate(W / 2, H * 0.46); cx.strokeStyle = "rgba(110,220,255,.09)"; cx.lineWidth = 2;
    for (let i = 0; i < 3; i++) {
      cx.save(); cx.rotate(t * (0.05 + i * 0.03) + i); cx.beginPath(); cx.ellipse(0, 0, 300 + i * 140, 110 + i * 60, 0, 0, 7); cx.stroke();
      cx.fillStyle = "rgba(120,255,214,.5)"; cx.beginPath(); cx.arc(300 + i * 140, 0, 6, 0, 7); cx.fill(); cx.restore();
    }
    cx.restore();
  }
  // halos qui dérivent (couleurs de la chaîne, ou de la niche)
  for (const [c, ph, r] of P.halos) {
    const x = W / 2 + Math.sin(t * 0.24 + ph) * 420, y = H * 0.45 + Math.cos(t * 0.19 + ph) * 520;   // (12/12, « je m'endors ») plus vif
    const h = cx.createRadialGradient(x, y, 0, x, y, r); h.addColorStop(0, `rgba(${c},.16)`); h.addColorStop(1, `rgba(${c},0)`);
    cx.fillStyle = h; cx.fillRect(0, 0, W, H);
  }
  // trame « dossier d'enquête » qui glisse lentement
  cx.strokeStyle = `rgba(${P.trame},.07)`; cx.lineWidth = 2;
  const d = (t * 14) % 60;
  for (let x = -60 + d; x < W; x += 60) { cx.beginPath(); cx.moveTo(x, 0); cx.lineTo(x, H); cx.stroke(); }
  for (let y = -60 + d; y < H; y += 60) { cx.beginPath(); cx.moveTo(0, y); cx.lineTo(W, y); cx.stroke(); }
  // (12/12, l'auteur : « pas assez vivant ») traits de lumière qui traversent l'écran en diagonale, toutes les 2,6 s
  for (let k = 0; k < 2; k++) {
    const u = ((t + k * 1.3) % 2.6) / 2.6, x = -400 + u * (W + 800);
    const g2 = cx.createLinearGradient(x - 120, 0, x + 120, 0);
    g2.addColorStop(0, "rgba(255,255,255,0)"); g2.addColorStop(0.5, `rgba(${k ? "255,214,0" : "143,182,255"},.07)`); g2.addColorStop(1, "rgba(255,255,255,0)");
    cx.save(); cx.translate(x, H / 2); cx.rotate(0.35); cx.translate(-x, -H / 2); cx.fillStyle = g2; cx.fillRect(x - 120, -400, 240, H + 800); cx.restore();
  }
  for (const [x, y, rr, ph] of points) {
    const yy = (y - t * (28 + ph * 46)) % H, a = 0.25 + 0.25 * Math.sin(t * 1.3 + ph * 9);
    cx.globalAlpha = Math.max(0, a); cx.fillStyle = ph > 0.6 ? JAUNE : "#9fc2ff";
    cx.beginPath(); cx.arc(x + Math.sin(t * 0.8 + ph * 6) * 12, yy < 0 ? yy + H : yy, rr, 0, 7); cx.fill();
  }
  cx.globalAlpha = 1;
}

// ---------------------------------------------------------------- petits outils
function texte(cx, s, x, y, taille, poids = 900, couleur = "#fff", align = "center", maxw = W - 140) {
  cx.font = `${poids} ${taille}px Poppins`;
  const lw = cx.measureText(s).width;                // (06/12, r10 : « CATHERINE CORTEZ MASTO » sortait de l'écran) : la taille s'adapte
  if (lw > maxw) { taille = Math.max(18, Math.floor(taille * maxw / lw)); cx.font = `${poids} ${taille}px Poppins`; } cx.fillStyle = couleur; cx.textAlign = align; cx.textBaseline = "alphabetic";
  cx.shadowColor = "rgba(0,0,0,.8)"; cx.shadowBlur = 14; cx.fillText(s, x, y); cx.shadowBlur = 0;
}
function lignesDe(cx, s, larg) {
  const mots = String(s || "").split(/\s+/), out = []; let l = "";
  for (const m of mots) { const e = (l + " " + m).trim(); if (cx.measureText(e).width > larg && l) { out.push(l); l = m; } else l = e; }
  if (l) out.push(l); return out;
}
// une personne : avatar stylisé (aucune vraie photo), nom, rôle ; l'anneau prend la couleur de son camp
function avatar(cx, x, y, r, couleur, t, a0 = 0, pl = null) {
  const p = ease.ressort(prog(t, a0, 0.6));
  cx.save(); cx.translate(x, y); cx.scale(p, p); cx.globalAlpha = borne(prog(t, a0, 0.25));
  const g = cx.createLinearGradient(0, -r, 0, r); g.addColorStop(0, "#22324f"); g.addColorStop(1, "#0d1527");
  cx.fillStyle = g; cx.beginPath(); cx.arc(0, 0, r, 0, 7); cx.fill();
  cx.save(); cx.beginPath(); cx.arc(0, 0, r - 6, 0, 7); cx.clip();
  if (pl && pl._img) {                                 // (14/12, histoire) le vrai portrait d'époque (domaine public)
    const im = pl._img, k = Math.max((2 * r) / im.width, (2 * r) / im.height);
    cx.drawImage(im, -im.width * k / 2, -im.height * k * 0.42, im.width * k, im.height * k);
  } else if (pl && pl.initiales) {                     // (14/12, histoire) sans portrait : un médaillon gravé, jamais un bonhomme moderne
    const g2 = cx.createRadialGradient(-r * 0.3, -r * 0.3, 10, 0, 0, r); g2.addColorStop(0, "#f3d98a"); g2.addColorStop(1, "#8a6a1f");
    cx.fillStyle = g2; cx.fillRect(-r, -r, 2 * r, 2 * r);
    cx.strokeStyle = "rgba(60,40,5,.55)"; cx.lineWidth = 5; cx.beginPath(); cx.arc(0, 0, r * 0.8, 0, 7); cx.stroke();
    cx.fillStyle = "#3b2a06"; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.font = `900 ${Math.round(r * 0.78)}px Cinzel, Poppins`;
    cx.fillText(pl.initiales, 0, r * 0.06);
  } else {
    cx.fillStyle = "#c9d6ee"; cx.beginPath(); cx.arc(0, -r * 0.18, r * 0.36, 0, 7); cx.fill();
    cx.beginPath(); cx.ellipse(0, r * 0.78, r * 0.68, r * 0.52, 0, Math.PI, 0); cx.fill();
  }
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
// (20/12, Yellowstone : compteurs arrêtés à « 12 592 » ou « 0 » quand la planche partait) : un compteur a FINI de compter
// 0,5 s avant la fin de sa planche, même si le chiffre est dit tard
const finCompte = (pl, a0, d) => Math.max(0.35, Math.min(d, (Number(pl.duree) || 99) - a0 - 0.5));

// (06/12) instant où la voix dit un élément (posé par robot/explication.caler), sinon l'instant prévu
const At = (pl, k, d) => (pl.a && pl.a[k] != null ? pl.a[k] : d);
// un élément apparaît à a0 : fondu + petit rebond ; rien avant a0
function apparait(cx, t, a0, x, y, fn, glisse = 40) {
  if (t < a0) return;
  const p = ease.ressort(prog(t, a0, 0.45));
  cx.save(); cx.globalAlpha *= borne(prog(t, a0, 0.2)); cx.translate(x, y + (1 - ease.sortie(prog(t, a0, 0.4))) * glisse);
  cx.scale(mix(0.7, 1, p), mix(0.7, 1, p)); fn(); cx.restore();
}
function pastille(cx, s, x, y, couleur = ROUGE, taille = 46) {
  cx.font = `900 ${taille}px Poppins`;
  const lw0 = cx.measureText(s).width + 64;
  if (lw0 > W - 120) { taille = Math.max(18, Math.floor(taille * (W - 184) / (lw0 - 64))); cx.font = `900 ${taille}px Poppins`; } const lw = Math.min(W - 120, cx.measureText(s).width + 64);
  cx.fillStyle = couleur; cx.beginPath(); cx.roundRect(x - lw / 2, y - taille - 4, lw, taille * 1.75, taille); cx.fill();
  cx.fillStyle = couleur === JAUNE ? "#111" : "#fff"; cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.fillText(s, x, y + taille * 0.38);
}
function tampon(cx, s, x, y, t, a0, rot = -0.12) {
  if (!s || t < a0) return;
  const p = ease.ressort(prog(t, a0, 0.35));
  cx.save(); cx.globalAlpha = borne(prog(t, a0, 0.12)) * 0.95; cx.translate(x, y); cx.rotate(rot); cx.scale(mix(2.2, 1, p), mix(2.2, 1, p));
  cx.font = "900 70px Poppins"; const lw = Math.min(W - 160, cx.measureText(s).width + 60);
  cx.strokeStyle = ROUGE; cx.lineWidth = 10; cx.strokeRect(-lw / 2, -66, lw, 96); cx.lineWidth = 3; cx.strokeRect(-lw / 2 + 10, -56, lw - 20, 76);
  cx.fillStyle = ROUGE; cx.textAlign = "center"; cx.textBaseline = "alphabetic"; cx.fillText(s, 0, 8); cx.restore();
}
function emojiDe(nom) {                       // pictogramme d'un nœud qui n'est pas une personne
  const n = String(nom || "").toLowerCase();
  if (/espion|renseignement|agence/.test(n)) return "🕵️";
  if (/banque|fonds|argent/.test(n)) return "🏦";
  if (/gouvern|état|etat|ministère|ministere|maison blanche|sénat|senat|congrès|chambre|commission|comité|comite/.test(n)) return "🏛️";
  if (/police|fbi|justice|tribunal/.test(n)) return "⚖️";
  return "";
}
const estPersonne = nom => /^[A-ZÀ-Ý][a-zà-ÿ-]+(\s+[A-ZÀ-Ý][a-zà-ÿ-]+)+$/.test(String(nom || "").trim()) && !emojiDe(nom);
// un nœud : une personne (silhouette) ou une organisation (pictogramme), son nom dessous
function noeud(cx, n, x, y, t, a0, r = 95, couleur = JAUNE) {
  if (t < a0) return;
  const b = Math.sin(t * 1.6 + x * 0.01) * 6;
  if (estPersonne(n.nom) || !n.emoji && !emojiDe(n.nom) && !/^[A-ZÀ-Ý][\wÀ-ÿ-]+$/.test(String(n.nom || "").trim())) avatar(cx, x, y + b, r, couleur, t, a0);
  else {
    const p = ease.ressort(prog(t, a0, 0.5));
    cx.save(); cx.translate(x, y + b); cx.scale(p, p);
    cx.fillStyle = "rgba(255,255,255,.08)"; cx.beginPath(); cx.arc(0, 0, r, 0, 7); cx.fill();
    cx.strokeStyle = couleur; cx.lineWidth = 8; cx.stroke();
    cx.font = `${Math.round(r * 1.05)}px ${EMOJI}`; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillStyle = "#fff";
    cx.fillText(n.emoji || emojiDe(n.nom) || "🏢", 0, 6); cx.textBaseline = "alphabetic"; cx.restore();
  }
  cx.save(); cx.globalAlpha *= borne(prog(t, a0 + 0.2, 0.3));
  cx.font = "900 40px Poppins"; const ls = lignesDe(cx, String(n.nom || "").toUpperCase(), 360).slice(0, 2);
  ls.forEach((l, i) => texte(cx, l, x, y + r + 52 + i * 44 + b, 40, 900, "#fff"));
  if (n.role) { cx.font = "700 30px Poppins"; texte(cx, auMot(String(n.role), 30), x, y + r + 52 + ls.length * 44 - 6 + b, 30, 700, "rgba(255,255,255,.8)"); }
  cx.restore();
}
function bulleSimple(cx, s, x, y, larg, t, a0, pointe = "bas", guillemets = true, maxi = 4) {   // bulle qui s'écrit, pointe vers celui qui parle
  if (!s || t < a0) return 0;
  const p = ease.sortie(prog(t, a0, 0.35));
  cx.save(); cx.globalAlpha *= p; cx.font = "800 44px Poppins";
  const txt = guillemets ? "« " + s + " »" : s, ls = lignesDe(cx, txt, larg - 70).slice(0, maxi), h = ls.length * 54 + 44;
  const n = Math.floor(txt.length * borne(prog(t, a0 + 0.1, Math.max(0.8, txt.length * 0.045))));
  cx.translate(0, (1 - p) * 20);
  cx.fillStyle = "#fff"; cx.beginPath(); cx.roundRect(x - larg / 2, y, larg, h, 28); cx.fill();
  cx.beginPath(); if (pointe === "bas") { cx.moveTo(x - 26, y + h); cx.lineTo(x, y + h + 30); cx.lineTo(x + 26, y + h); }
  else { cx.moveTo(x - 26, y); cx.lineTo(x, y - 30); cx.lineTo(x + 26, y); } cx.fill();
  let reste = n; cx.fillStyle = "#111"; cx.textAlign = "center"; cx.textBaseline = "alphabetic";
  ls.forEach((l, i) => { cx.fillText(l.slice(0, Math.max(0, reste)), x, y + 62 + i * 54); reste -= l.length + 1; });
  cx.restore(); return h;
}
const SYMBOLE = v => /euro|€/i.test(v) ? "€" : /livre/i.test(v) ? "£" : /yuan/i.test(v) ? "¥" : "$";

// ---------------------------------------------------------------- les planches
const PLANCHES = {
  personne(cx, pl, t) {
    avatar(cx, W / 2, Y - 170, 150, pl.couleur || JAUNE, t, 0, pl);
    apparait(cx, t, At(pl, "nom", 0.15), W / 2, Y + 60, () => texte(cx, auMot(String(pl.nom || "").toUpperCase(), 22), 0, 0, 76, 900, "#fff"), 25);
    cx.font = "700 40px Poppins";
    lignesDe(cx, pl.role || "", W - 240).slice(0, 2).forEach((l, i) => apparait(cx, t, At(pl, "role", 0.4), W / 2, Y + 120 + i * 48,
      () => texte(cx, l, 0, 0, 40, 700, "rgba(255,255,255,.85)"), 15));
    if (pl.citation) bulle(cx, pl.citation, W / 2, Y + 240, W - 200, t, At(pl, "citation", 0.8), pl.bulle || "#fff");
    const yPoints = pl.citation ? Y + 240 + hauteurBulle(cx, pl.citation, W - 200) + 90 : Y + 270;
    tampon(cx, pl.tampon, W / 2, Y + 300, t, At(pl, "tampon", 1.3), -0.07);
    (pl.points || []).forEach((q, i) => apparait(cx, t, At(pl, `points.${i}`, 0.8 + i * 0.6), W / 2, yPoints + i * 120,
      () => pastille(cx, q.toUpperCase(), 0, 0, pl.couleur && pl.couleur !== JAUNE ? pl.couleur : ROUGE, 46)));
    if (pl.emoji) { cx.font = `110px ${EMOJI}`; cx.textAlign = "center"; cx.fillStyle = "#fff"; cx.globalAlpha = borne(prog(t, 0.5, 0.3));
      cx.fillText(pl.emoji, W / 2 + 150, Y - 50 + Math.sin(t * 2) * 8); cx.globalAlpha = 1; }
  },
  duree(cx, pl, t) {                                 // une personne + une horloge qui tourne autant d'heures que dit
    const h = Math.max(1, Math.min(48, parseFloat(String(pl.valeur).replace(",", ".")) || 1)), av = At(pl, "valeur", 0.4);
    if (pl.nom) {
      avatar(cx, 290, Y - 150, 130, pl.couleur || JAUNE, t, 0);
      texte(cx, auMot(String(pl.nom).toUpperCase(), 18), 290, Y + 40, 50);
      if (pl.role) texte(cx, auMot(String(pl.role), 26), 290, Y + 90, 34, 700, "rgba(255,255,255,.85)");
    }
    const x = pl.nom ? 790 : W / 2;
    horloge(cx, x, Y - 150, 170, t - av + 0.3, /heure/i.test(pl.valeur) ? h : 12);
    const p = ease.sortie(prog(t, av, finCompte(pl, av, 2.6))), num = String(pl.valeur).match(/[\d,.]+/);
    if (t >= av) texte(cx, (num ? String(Math.round(parseFloat(num[0].replace(",", ".")) * p)) : "") + String(pl.valeur).replace(/^[\d,.\s]+/, " ").toUpperCase().slice(0, 14), x, Y + 100, 74, 900, JAUNE);
    if (pl.texte) texte(cx, auMot(String(pl.texte), 24), x, Y + 150, 36, 700);
    if (pl.mention) apparait(cx, t, At(pl, "mention", av + 1.2), W / 2, Y + 320, () => pastille(cx, "🔒 " + String(pl.mention).toUpperCase(), 0, 0, ROUGE, 52));
  },
  lieu(cx, pl, t) {                                   // un lieu (pictogramme) + 1 ou 2 cartes d'infos (date, durée…)
    cx.font = `260px ${EMOJI}`; cx.textAlign = "center"; cx.fillStyle = "#fff"; cx.globalAlpha = borne(prog(t, 0, 0.3));
    cx.fillText(pl.emoji || "🏛️", W / 2, Y - 60 + Math.sin(t * 1.4) * 6); cx.globalAlpha = 1;
    if (pl.titre) apparait(cx, t, At(pl, "titre", 0.2), W / 2, Y + 50, () => texte(cx, auMot(String(pl.titre).toUpperCase(), 32), 0, 0, 46, 900, JAUNE));
    const cartes = (pl.cartes || []).slice(0, 2), n = cartes.length;
    cartes.forEach((c, i) => apparait(cx, t, At(pl, `cartes.${i}`, 0.6 + i * 0.4), n === 1 ? W / 2 : 300 + i * 480, Y + 220, () => {
      cx.fillStyle = "rgba(255,255,255,.08)"; cx.beginPath(); cx.roundRect(-210, -90, 420, 190, 26); cx.fill();
      cx.fillStyle = [BLEU, ROUGE][i]; cx.fillRect(-210, -90, 420, 14);
      // (17/12, Rome et Alexandre : « 390 AV. », « 331 AV. » — l'année coupée avant « J.-C. ») : une année reste entière
      const g = String(c.grand || "").toUpperCase(), an = /J\.-C/.test(g);
      texte(cx, an ? g : auMot(g, 10), 0, 25, an || g.length > 9 ? 52 : 72);
      texte(cx, auMot(String(c.petit || "").toUpperCase(), 22), 0, 75, 28, 700, "rgba(255,255,255,.85)");
    }));
  },
  contraste(cx, pl, t) {                              // avant / après : ce qui était dit (✗) puis ce qui est vrai (✓)
    (pl.lignes || []).slice(0, 2).forEach((l, i) => {
      const a0 = At(pl, `lignes.${i}`, i ? 1.4 : 0.3), ok = l.ok !== false, p = ease.sortie(prog(t, a0, 0.45)), y = Y - 230 + i * 300;
      if (t < a0) return;
      cx.save(); cx.globalAlpha = p; cx.translate((1 - p) * 80, 0);
      cx.fillStyle = "rgba(255,255,255,.07)"; cx.beginPath(); cx.roundRect(110, y, W - 220, 230, 28); cx.fill();
      cx.fillStyle = ok ? VERT : ROUGE; cx.beginPath(); cx.arc(210, y + 115, 58, 0, 7); cx.fill();
      texte(cx, ok ? "✓" : "✗", 210, y + 140, 72, 900, "#fff");
      // (17/12, Yellowstone : « 2.46 », « 4.66 » écrits au-dessus des lignes — l'instant de la voix pris pour le « quand »)
      texte(cx, auMot(typeof l.quand === "string" ? l.quand.toUpperCase() : "", 22), 300, y + 85, 40, 900, ok ? VERT : ROUGE, "left");
      cx.font = "800 44px Poppins"; lignesDe(cx, l.quoi, W - 460).slice(0, 2).forEach((x, k) => texte(cx, x, 300, y + 145 + k * 52, 44, 800, "#fff", "left"));
      cx.restore();
    });
    if (pl.conclusion) apparait(cx, t, At(pl, "conclusion", 2.3), W / 2, Y + 345, () => texte(cx, auMot(String(pl.conclusion).toUpperCase(), 18), 0, 0, 64, 900, JAUNE));   // (18/12, Lune : jamais sur les sous-titres)
  },
  duel(cx, pl, t) {                                   // deux personnes face à face (vert = soutient, rouge = s'oppose)
    (pl.gens || []).slice(0, 2).forEach((g, i) => {
      const x = 290 + i * 500, c = g.couleur || (g.plus ? VERT : ROUGE), a0 = At(pl, `gens.${i}`, i * 0.5);
      if (t < a0) return;
      avatar(cx, x, Y - 120 + Math.sin(t * 1.5 + i) * 6, 130, c, t, a0);
      texte(cx, auMot(String(g.nom || "").toUpperCase(), 16), x, Y + 70, 48); texte(cx, auMot(String(g.role || ""), 24), x, Y + 118, 32, 700, "rgba(255,255,255,.85)");
    });
    const a1 = Math.max(At(pl, "gens.1", 0.5), 0.5) + 0.3, p = ease.ressort(prog(t, a1, 0.45));
    if (p > 0) { cx.save(); cx.translate(W / 2 + 15, Y - 120); cx.scale(p * (1 + 0.06 * Math.sin(t * 6)), p * (1 + 0.06 * Math.sin(t * 6))); texte(cx, "VS", 0, 30, 90, 900, JAUNE); cx.restore(); }
    if (pl.titre) apparait(cx, t, At(pl, "titre", a1 + 0.4), W / 2, Y + 300, () => texte(cx, auMot(String(pl.titre).toUpperCase(), 26), 0, 0, 50, 900, JAUNE));
  },
  // ------------------------------------------------ (06/12) formes qui RACONTENT ce qui est dit
  trajet(cx, pl, t) {                                 // quelque chose part de A vers B (contrebande, exportation…)
    const A = [230, Y + 150], B = [850, Y - 170], C = [520, Y - 360], aA = At(pl, "depuis", 0.1), aB = Math.max(aA + 0.6, At(pl, "vers", 0.9));
    const pt = u => [(1 - u) * (1 - u) * A[0] + 2 * (1 - u) * u * C[0] + u * u * B[0], (1 - u) * (1 - u) * A[1] + 2 * (1 - u) * u * C[1] + u * u * B[1]];
    if (pl.titre) apparait(cx, t, At(pl, "titre", 0), W / 2, Y - 290, () => texte(cx, String(pl.titre).toUpperCase(), 0, 0, 50, 900, JAUNE));
    const d = ease.douce(prog(t, aA + 0.3, Math.max(0.8, aB - aA)));
    if (d > 0) {                                      // la route qui se dessine, pointillés qui avancent
      cx.save(); cx.strokeStyle = "rgba(255,214,0,.85)"; cx.lineWidth = 9; cx.setLineDash([22, 18]); cx.lineDashOffset = -t * 60; cx.beginPath();
      for (let u = 0; u <= d + 1e-6; u += 0.02) { const [x, y] = pt(Math.min(u, d)); u ? cx.lineTo(x, y) : cx.moveTo(x, y); } cx.stroke(); cx.restore();
    }
    noeud(cx, pl.depuis || { nom: "" }, A[0], A[1], t, aA, 100, BLEU);
    if (pl.etape) noeud(cx, pl.etape, 540, Y - 140, t, At(pl, "etape", (aA + aB) / 2), 70, BLEU);
    noeud(cx, pl.vers || { nom: "" }, B[0], B[1], t, aB, 110, ROUGE);
    if (d >= 0.99) {                                  // ce qui voyage passe en boucle de A à B
      const puce = /puce|processeur|semi|chip|composant/i.test(pl.quoi || "");
      for (let i = 0; i < 4; i++) {
        const u = (t * 0.32 + i / 4) % 1, [x, y] = pt(u), a = Math.sin(u * Math.PI);
        cx.save(); cx.globalAlpha = a; cx.translate(x, y); cx.rotate(Math.sin(t * 3 + i) * 0.2);
        if (puce) { cx.fillStyle = "#1d2a44"; cx.fillRect(-30, -30, 60, 60); cx.strokeStyle = JAUNE; cx.lineWidth = 4; cx.strokeRect(-30, -30, 60, 60);
          cx.fillStyle = "#8fb6ff"; cx.fillRect(-16, -16, 32, 32); for (let k = -20; k <= 20; k += 10) { cx.fillStyle = JAUNE; cx.fillRect(k - 2, -40, 4, 10); cx.fillRect(k - 2, 30, 4, 10); } }
        else { cx.font = `70px ${EMOJI}`; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillStyle = "#fff"; cx.fillText(pl.emoji_quoi || "📦", 0, 0); }
        cx.restore();
      }
    }
    if (pl.quoi) apparait(cx, t, Math.max(At(pl, "quoi", aA + 0.6), aA + 0.6), 300, Y - 210, () => pastille(cx, String(pl.quoi).toUpperCase(), 0, 0, BLEU, 38));
    tampon(cx, pl.tampon, 640, Y + 150, t, At(pl, "tampon", aB + 0.8));
  },
  reseau(cx, pl, t) {                                 // qui est lié à qui ; un lien suspect est rouge, en pointillés, avec « ? »
    const ns = (pl.noeuds || []).slice(0, 4), n = ns.length;
    const pos = n === 2 ? [[290, Y - 40], [790, Y - 40]] : n === 3 ? [[290, Y - 200], [790, Y - 200], [540, Y + 130]] : [[290, Y - 210], [790, Y - 210], [290, Y + 130], [790, Y + 130]];
    if (pl.titre) apparait(cx, t, At(pl, "titre", 0.2), W / 2, Y - 300, () => pastille(cx, String(pl.titre).toUpperCase(), 0, 0, BLEU, 40));
    const aN = ns.map((x, i) => At(pl, `noeuds.${i}`, i * 0.6));
    for (let i = 1; i < n; i++) aN[i] = Math.max(aN[i], aN[i - 1] + 0.3);
    (pl.liens || []).forEach((l, j) => {               // les liens SOUS les nœuds
      const a = pos[l.de], b = pos[l.a]; if (!a || !b) return;
      const a0 = Math.max(aN[l.a] ?? 0, aN[l.de] ?? 0) + 0.15, d = ease.douce(prog(t, a0, 0.7)); if (d <= 0) return;
      cx.save(); cx.strokeStyle = l.suspect ? ROUGE : JAUNE; cx.lineWidth = l.suspect ? 9 : 8;
      if (l.suspect) { cx.setLineDash([20, 14]); cx.lineDashOffset = -t * 50; cx.globalAlpha = 0.75 + 0.25 * Math.sin(t * 5); }
      cx.beginPath(); cx.moveTo(a[0], a[1]); cx.lineTo(mix(a[0], b[0], d), mix(a[1], b[1], d)); cx.stroke(); cx.restore();
      const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
      if (d >= 1 && l.texte) { cx.save(); cx.globalAlpha = borne(prog(t, a0 + 0.6, 0.3)); pastille(cx, String(l.texte).toUpperCase(), mx, my + 10, l.suspect ? ROUGE : JAUNE, 34); cx.restore(); }
      if (d >= 1 && l.suspect) { const q = 1 + 0.15 * Math.sin(t * 6); cx.save(); cx.translate(mx + (Math.abs(a[1] - b[1]) < 20 ? 0 : 110), my - 60); cx.scale(q, q);
        cx.fillStyle = ROUGE; cx.beginPath(); cx.arc(0, 0, 38, 0, 7); cx.fill(); texte(cx, "?", 0, 18, 56, 900, "#fff"); cx.restore(); }
    });
    ns.forEach((x, i) => noeud(cx, x, pos[i][0], pos[i][1], t, aN[i], n === 2 ? 115 : 82, i === 0 ? JAUNE : BLEU));
  },
  audition(cx, pl, t) {                               // une audition : les élus en haut, le témoin en bas, celui qui parle s'éclaire
    const face = pl.face || {}, tem = pl.temoin || {}, parleFace = pl.parle === "face", aP = At(pl, "orateur", 0.3);
    const dit = pl.citation || pl.propos;
    // le banc des élus : une tribune en arc et 7 silhouettes
    cx.save(); cx.globalAlpha *= borne(prog(t, 0, 0.3));
    cx.fillStyle = "#3a2a1c"; cx.beginPath(); cx.ellipse(W / 2, Y - 175, 470, 70, 0, Math.PI, 0, true); cx.fill();
    cx.fillStyle = "#5a4027"; cx.fillRect(70, Y - 205, W - 140, 40);
    cx.restore();
    for (let i = 0; i < 7; i++) {
      const x = 150 + i * 130, central = i === 3 && parleFace && pl.orateur, r = central ? 56 : 42;
      avatar(cx, x, Y - 250 + Math.sin(t * 1.2 + i) * 3 - (central ? 8 : 0), r, central && t >= aP ? JAUNE : "rgba(143,182,255,.7)", t, i * 0.06);
    }
    if (face.nom) { cx.font = "900 36px Poppins"; lignesDe(cx, String(face.nom).toUpperCase(), W - 220).slice(0, 2)
      .forEach((l, i, ls) => apparait(cx, t, At(pl, "face", 0.2), W / 2, Y - 315 - (ls.length - 1 - i) * 40, () => texte(cx, l, 0, 0, 36, 900, parleFace ? JAUNE : "#fff"), 10)); }
    if (parleFace && pl.orateur) apparait(cx, t, aP, W / 2, Y - 140, () =>
      texte(cx, auMot(String(pl.orateur).toUpperCase(), 24) + (pl.role_orateur ? " · " + auMot(String(pl.role_orateur).toUpperCase(), 18) : ""), 0, 0, 34, 900, JAUNE), 8);
    // le témoin à sa table, micro devant lui (plus petit quand une bulle parle au-dessus)
    const xt = W / 2, yt = Y + 190, rt = dit ? 78 : 100;
    avatar(cx, xt, yt - 30 + Math.sin(t * 1.4) * 3, rt, !parleFace && t >= aP ? JAUNE : "rgba(255,255,255,.6)", t, At(pl, "temoin", 0.1));
    cx.fillStyle = "#4a3520"; cx.beginPath(); cx.roundRect(xt - 240, yt + 40, 480, 56, 14); cx.fill();
    cx.strokeStyle = "#ccc"; cx.lineWidth = 6; cx.beginPath(); cx.moveTo(xt + 95, yt + 40); cx.lineTo(xt + 70, yt); cx.stroke();
    cx.fillStyle = "#222"; cx.beginPath(); cx.ellipse(xt + 66, yt - 8, 13, 19, -0.4, 0, 7); cx.fill();
    if (tem.nom) apparait(cx, t, At(pl, "temoin", 0.3), xt, yt + 140, () => {
      texte(cx, auMot(String(tem.nom).toUpperCase(), 24), 0, 0, 46, 900, "#fff");
      if (tem.role) texte(cx, auMot(String(tem.role), 30), 0, 40, 30, 700, "rgba(255,255,255,.85)");
    }, 8);
    if (dit) bulleSimple(cx, dit, W / 2, Y - 105, W - 180, t, At(pl, pl.citation ? "citation" : "propos", aP + 0.4), parleFace ? "haut" : "bas", !!pl.citation, 3);
    if (pl.valeur) {                                  // la durée : une petite horloge à côté du témoin
      const av = At(pl, "valeur", 0.6), h = parseFloat(String(pl.valeur).replace(",", ".")) || 1;
      if (t >= av) { horloge(cx, 885, yt - 20, 72, t - av + 0.3, /heure/i.test(pl.valeur) ? Math.min(48, h) : 12);
        const num = String(pl.valeur).match(/[\d,.]+/), p = ease.sortie(prog(t, av, finCompte(pl, av, 2.2)));
        texte(cx, (num ? String(Math.round(parseFloat(num[0].replace(",", ".")) * p)) : "") + String(pl.valeur).replace(/^[\d,.\s]+/, " ").toUpperCase(), 885, yt + 110, 44, 900, JAUNE); }
    }
    if (pl.date) apparait(cx, t, At(pl, "date", 0.2), 195, yt - 50, () => pastille(cx, String(pl.date).toUpperCase(), 0, 0, BLEU, 28));
    if (pl.mention) apparait(cx, t, At(pl, "mention", 1.4), 195, yt + 40, () => pastille(cx, "🔒 " + String(pl.mention).toUpperCase(), 0, 0, ROUGE, 28));
  },
  argent(cx, pl, t) {                                 // une somme : la pile de billets monte avec le compteur
    const av = At(pl, "valeur", 0.4), sym = SYMBOLE(pl.valeur), p = ease.sortie(prog(t, av, finCompte(pl, av, 2.4))), xp = pl.nom ? 690 : W / 2;
    if (pl.nom) { avatar(cx, 260, Y - 40, 110, JAUNE, t, At(pl, "nom", 0)); apparait(cx, t, At(pl, "nom", 0.1), 260, Y + 140, () => {
      texte(cx, auMot(String(pl.nom).toUpperCase(), 18), 0, 0, 46); if (pl.role) texte(cx, auMot(String(pl.role), 26), 0, 44, 28, 700, "rgba(255,255,255,.85)"); }, 10); }
    const nb = Math.round(16 * p);
    for (let i = 0; i < nb; i++) {                    // les billets s'empilent
      const y = Y + 300 - i * 24, dx = Math.sin(i * 1.7) * 14;
      cx.save(); cx.translate(xp + dx, y); cx.rotate(Math.sin(i * 2.3) * 0.05);
      cx.fillStyle = i % 2 ? "#2f8f4e" : "#3aa35d"; cx.beginPath(); cx.roundRect(-170, -40, 340, 80, 10); cx.fill();
      cx.strokeStyle = "#cfe8d4"; cx.lineWidth = 3; cx.strokeRect(-156, -28, 312, 56);
      cx.fillStyle = "#e6f5ea"; cx.font = "900 46px Poppins"; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillText(sym, 0, 2); cx.restore();
    }
    if (t >= av) for (let i = 0; i < 6; i++) {        // et d'autres tombent en continu
      const u = (t * 0.45 + i / 6) % 1, x = xp - 260 + ((i * 97) % 520), y = Y - 200 + u * 420;
      cx.save(); cx.globalAlpha = Math.sin(u * Math.PI) * 0.8; cx.translate(x, y); cx.rotate(Math.sin(t * 2 + i) * 0.6);
      cx.fillStyle = "#3aa35d"; cx.fillRect(-60, -26, 120, 52); cx.fillStyle = "#e6f5ea"; cx.font = "900 30px Poppins"; cx.textAlign = "center"; cx.textBaseline = "middle"; cx.fillText(sym, 0, 2); cx.restore();
    }
    if (t >= av) { const m = String(pl.valeur || "");
      const s = compteArgent(m, p).toUpperCase(), fin_ = compteArgent(m, 1).toUpperCase();
      cx.font = "900 86px Poppins"; const taille = Math.min(86, Math.floor(86 * (W - 220) / Math.max(1, cx.measureText(fin_).width)));
      texte(cx, s, W / 2, Y - 300, taille, 900, JAUNE); }
    if (pl.texte) apparait(cx, t, At(pl, "texte", av + 0.6), W / 2, Y - 235, () => texte(cx, String(pl.texte).toUpperCase(), 0, 0, 42, 800, "#fff"), 10);
    (pl.points || []).forEach((q, i) => apparait(cx, t, At(pl, `points.${i}`, 0.5), 270, Y + 270, () => pastille(cx, q.toUpperCase(), 0, 0, BLEU, 28)));
  },
  document(cx, pl, t) {                               // rapport, loi, assignation : la feuille s'écrit, puis le tampon tombe
    const sway = Math.sin(t * 0.8) * 0.02, HF = 330;
    cx.save(); cx.translate(W / 2, Y + 10); cx.rotate(-0.03 + sway); cx.globalAlpha *= borne(prog(t, 0, 0.3));
    cx.fillStyle = "rgba(0,0,0,.35)"; cx.beginPath(); cx.roundRect(-290 + 14, -HF + 18, 580, 2 * HF, 22); cx.fill();
    cx.fillStyle = "#f4f1ea"; cx.beginPath(); cx.roundRect(-290, -HF, 580, 2 * HF, 22); cx.fill();
    cx.fillStyle = ROUGE; cx.fillRect(-290, -HF, 580, 16);
    cx.font = `76px ${EMOJI}`; cx.textAlign = "left"; cx.textBaseline = "alphabetic"; cx.fillStyle = "#111"; cx.fillText(pl.emoji || "📄", -255, -HF + 110);
    const tt = String(pl.titre || "").toUpperCase(), at = At(pl, "titre", 0.3), nt = Math.floor(tt.length * borne(prog(t, at, Math.max(0.6, tt.length * 0.04))));
    cx.font = "900 42px Poppins"; lignesDe(cx, tt, 400).slice(0, 2).reduce((reste, l, i) => { cx.fillText(l.slice(0, Math.max(0, reste)), -150, -HF + 75 + i * 48); return reste - l.length - 1; }, nt);
    cx.font = "700 28px Poppins"; cx.fillStyle = "#555";
    if (pl.nom && t >= At(pl, "nom", 0.3)) cx.fillText(auMot(("DE : " + pl.nom).toUpperCase(), 32), -255, -HF + 175);
    if (pl.vers && t >= At(pl, "vers", 0.8)) cx.fillText(auMot(("À : " + pl.vers).toUpperCase(), 32), -255, -HF + 215);
    const lignes = pl.lignes || [];
    for (let i = 0; i < 7; i++) {                      // des lignes qui s'écrivent l'une après l'autre
      const ya = -HF + 285 + i * 50, vraie = lignes[i], ai = vraie ? At(pl, `lignes.${i}`, 0.9 + i * 0.4) : 0.9 + i * 0.35, d = ease.douce(prog(t, ai, 0.6));
      if (d <= 0) continue;
      if (vraie) { cx.font = "800 29px Poppins"; cx.fillStyle = "#111"; const v = String(vraie); cx.fillText(v.slice(0, Math.floor(v.length * d)), -255, ya); }
      else { cx.fillStyle = "#c9c4b8"; cx.fillRect(-255, ya - 16, (400 + ((i * 53) % 100)) * d, 14); }
      if (d < 1) { cx.font = `46px ${EMOJI}`; cx.fillText("✒️", -255 + 430 * d, ya); }
    }
    cx.restore();
    tampon(cx, pl.tampon, W / 2 + 90, Y + 230, t, At(pl, "tampon", 1.8));
  },
  chronologie(cx, pl, t) {                            // les étapes dans l'ordre, un curseur qui avance
    const et = (pl.etapes || []).slice(0, 4), n = et.length, y0 = Y - 290, pas = 580 / Math.max(1, n - 1);
    const ai = et.map((e, i) => At(pl, `etapes.${i}`, 0.3 + i * 0.9));
    cx.strokeStyle = "rgba(255,255,255,.25)"; cx.lineWidth = 10; cx.beginPath(); cx.moveTo(190, y0); cx.lineTo(190, y0 + 580); cx.stroke();
    let cur = 0; ai.forEach((a, i) => { if (t >= a) cur = i; });
    const yc = y0 + pas * cur * ease.douce(borne(prog(t, ai[cur], 0.6)) || 1);
    cx.strokeStyle = JAUNE; cx.beginPath(); cx.moveTo(190, y0); cx.lineTo(190, yc); cx.stroke();
    et.forEach((e, i) => apparait(cx, t, ai[i], 0, y0 + i * pas, () => {
      cx.fillStyle = i === cur ? JAUNE : "#fff"; cx.beginPath(); cx.arc(190, 0, i === cur ? 30 + 4 * Math.sin(t * 5) : 22, 0, 7); cx.fill();
      texte(cx, typeof e.quand === "string" ? e.quand.toUpperCase() : "", 250, -10, 46, 900, JAUNE, "left");
      cx.font = "700 36px Poppins"; lignesDe(cx, e.quoi, W - 320).slice(0, 2).forEach((l, k) => texte(cx, l, 250, 40 + k * 42, 36, 700, "#fff", "left"));
    }, 0));
  },
  mot(cx, pl, t) {                                     // les mots forts de la phrase, en très grand, un par un
    const mots = (pl.mots || []).slice(0, 3), n = mots.length, zoom = 1 + 0.05 * Math.sin(t * 0.6);
    if (pl.emoji) { cx.font = `160px ${EMOJI}`; cx.textAlign = "center"; cx.fillStyle = "#fff"; cx.globalAlpha = borne(prog(t, 0, 0.3));
      cx.fillText(pl.emoji, W / 2, Y - 225 + Math.sin(t * 1.6) * 10); cx.globalAlpha = 1; }
    cx.save(); cx.translate(W / 2, Y); cx.scale(zoom, zoom);
    mots.forEach((m, i) => {
      const a0 = At(pl, `mots.${i}`, 0.2 + i * 0.7); if (t < a0) return;
      const p = ease.ressort(prog(t, a0, 0.4)), y = (i - (n - 1) / 2) * 170 + (pl.emoji ? 60 : 0);
      cx.font = "900 150px Poppins"; const taille = Math.min(150, Math.floor(150 * (W - 400) / Math.max(1, cx.measureText(m).width)));   // (17/12) marge pour le zoom ; (18/12, Lune : « GRAVITATIONNELLE » sous les boutons de TikTok) 200 px de chaque côté
      cx.save(); cx.translate(0, y); cx.rotate((i % 2 ? 1 : -1) * 0.03 * (1 - p)); cx.scale(mix(1.6, 1, p), mix(1.6, 1, p)); cx.globalAlpha = borne(prog(t, a0, 0.15));
      texte(cx, m, 0, taille * 0.12, taille, 900, "#fff");
      if (i === n - 1) {                               // le dernier mot : un surligneur jaune passe dessous, le mot devient noir
        cx.font = `900 ${taille}px Poppins`; const L = cx.measureText(m).width, lw = (L + 40) * ease.douce(prog(t, a0 + 0.3, 0.5));
        cx.save(); cx.beginPath(); cx.rect(-L / 2 - 20, -taille, lw, taille * 1.5); cx.clip();
        const haut = /[À-ÖØ-Ý]/.test(m) ? 0.88 : 0.66;   // (26/12, Terre : « ÉQUATEUR ») l'accent d'une majuscule tient dans le jaune
        cx.fillStyle = JAUNE; cx.fillRect(-L / 2 - 20, -taille * haut, L + 40, taille * (haut + 0.24));
        texte(cx, m, 0, taille * 0.12, taille, 900, "#111"); cx.restore();
      }
      cx.restore();
    });
    cx.restore();
    // (20/12, Yellowstone : « SE RÉVEILLAI », « DE CEND » encore coupés à la fin de la planche) le texte finit de s'écrire
    // 0,5 s avant la fin de sa planche, même s'il est long ou qu'il arrive tard
    if (pl.sous) { const a0 = Math.min(At(pl, "sous", 0.8), Math.max(0, (Number(pl.duree) || 99) - 1.4)), s = String(pl.sous),
      nn = Math.floor(s.length * borne(prog(t, a0, finCompte(pl, a0, Math.max(0.6, s.length * 0.04)))));
      if (t >= a0) {
        let c = 42; cx.font = `800 ${c}px Poppins`;          // (26/12, Lune : « …EXTRÊMES À TRÈS LONG ») deux lignes au plus, sans jamais couper la fin
        while (c > 28 && lignesDe(cx, s.toUpperCase(), W - 200).length > 2) cx.font = `800 ${--c}px Poppins`;
        lignesDe(cx, s.slice(0, nn).toUpperCase(), W - 200).slice(0, 2).forEach((l, i) => texte(cx, l, W / 2, Y + 300 + i * 50, c, 800, "rgba(255,255,255,.9)")); } }
  },
  question(cx, pl, t) {},
};
function compteArgent(v, p) {                         // « 53 millions de dollars » : 0… 53, le reste tel quel
  const m = String(v).match(/^([^\d]*)(\d+(?:[\s ]\d{3})*(?:[.,]\d+)?)(.*)$/);
  if (!m) return String(v);
  const n = parseFloat(m[2].replace(/\s/g, "").replace(",", ".")), dec = (m[2].split(/[.,]/)[1] || "").length;
  return m[1] + (n * p).toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec }).replace(/[  ]/g, " ") + m[3];
}

// (14/12) voile d'une planche posée sur la carte : sombre au centre (la planche se lit), la carte reste visible sur les bords
function voileCalque(cx, t, pl) {
  const a = pl ? borne(prog(t, pl.debut ?? 0, 0.35)) * (1 - borne(prog(t, pl.fin ?? 1e9, 0.35))) : 1;
  const g = cx.createRadialGradient(W / 2, Y, 120, W / 2, Y, 900);
  g.addColorStop(0, `rgba(6,10,24,${0.86 * a})`); g.addColorStop(0.55, `rgba(6,10,24,${0.7 * a})`); g.addColorStop(1, `rgba(6,10,24,${0.22 * a})`);
  cx.fillStyle = g; cx.fillRect(0, 0, W, H);
}

// ---------------------------------------------------------------- la scène
// (06/12, Nvidia r9 : chaque planche glissait de la même façon puis restait figée) : la CAMÉRA bouge toujours (poussée lente,
// légère dérive), chaque planche entre et sort d'une façon différente (glisse, zoom, monte, rideau), un éclair jaune marque
// le passage d'une planche à l'autre
const TRANSITIONS = ["glisse", "zoom", "monte", "rideau"];
export const explication = async (sc, couche) => {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; cv.dataset.planche = "1"; const cx = cv.getContext("2d");
  const r = (k => () => (k = (k * 16807) % 2147483647) / 2147483647)(41);
  const points = Array.from({ length: 110 }, () => [r() * W, r() * H, 1.5 + r() * 4, r()]);
  const planches = sc.planches || [];
  if (sc.calque) { try { await document.fonts.load('900 84px "Cinzel"'); } catch (e) { /* Poppins reste */ } }
  for (const pl of planches) {                         // (14/12) portraits d'époque chargés AVANT la 1re image
    if (!pl.portrait) continue;
    const im = new Image(); im.src = pl.portrait;
    try { await im.decode(); pl._img = im; } catch (e) { pl._img = null; }
  }
  if (planches.some(p => p.forme === "schema")) await prechargerSchemas();   // (22/12) scènes dessinées : la carte de la Terre
  const calque = !!sc.calque;                         // (14/12) Histoire : la planche se pose SUR la carte qui continue derrière
  return t => {
    cx.clearRect(0, 0, W, H);
    if (calque) voileCalque(cx, t, planches[0]); else fond(cx, t, points, sc.palette);
    planches.forEach((pl, i) => {
      const fin = pl.fin, visible = t >= pl.debut - 0.01 && t < fin + SORTIE;
      if (!visible) return;
      const tl = t - pl.debut, dur = Math.max(1, fin - pl.debut), mode = TRANSITIONS[i % TRANSITIONS.length];
      const ent = ease.sortie(prog(tl, 0, ENTREE)), sor = i === planches.length - 1 ? 0 : ease.douce(prog(t, fin, SORTIE));
      cx.save();
      // chapitre (fixe)
      if (pl.chapitre && !calque && !window.SANS_HABILLAGE) {
        cx.globalAlpha = Math.min(ent, 1 - sor);
        cx.font = "900 32px Poppins"; const s = pl.chapitre.toUpperCase(), lw = cx.measureText(s).width + 50;
        cx.fillStyle = ROUGE; cx.beginPath(); cx.roundRect(70, 400, lw, 54, 14); cx.fill();
        cx.fillStyle = "#fff"; cx.textAlign = "left"; cx.textBaseline = "alphabetic"; cx.fillText(s, 95, 439);
      }
      cx.globalAlpha = mode === "rideau" ? 1 - sor : Math.min(ent, 1 - sor);
      if (mode === "rideau") { cx.beginPath(); cx.rect(sor * W, 0, W * ent, H); cx.clip(); }
      // la caméra : poussée lente + dérive, toujours en mouvement
      // (12/12, « je m'endors ») coup de zoom à l'entrée (12 % → 0 en 0,35 s), poussée plus forte, petit « battement »
      // chaque fois qu'un élément apparaît sur la voix (pl.a), dérive plus ample
      const punch = 0.12 * (1 - ease.sortie(prog(tl, 0, 0.35)));
      const bat = Math.max(0, ...(Array.isArray(pl.a) ? pl.a : Object.values(pl.a || {})).filter(a => typeof a === "number" && tl >= a)
        .map(a => 1 - borne(prog(tl, a, 0.28))));
      const k = 1 + punch + 0.035 * bat + 0.13 * ease.douce(borne(tl / dur)) + (mode === "zoom" ? 0.35 * (1 - ent) + 0.5 * sor : 0);
      const dx = Math.sin(tl * 0.7 + i * 1.7) * 30 + (mode === "glisse" ? (1 - ent) * 160 - sor * 220 : 0);
      const dy = Math.cos(tl * 0.6 + i) * 20 + (mode === "monte" ? (1 - ent) * 160 - sor * 140 : 0);
      if (pl.serre) { cx.translate(W / 2 + pl.serre.dx, Y); cx.scale(pl.serre.k, pl.serre.k); cx.translate(-W / 2, -Y); }   // (26/12) mesurée trop large : tient à gauche des boutons de TikTok (chevauchements.resserrer)
      cx.translate(W / 2 + dx, Y + dy); cx.scale(k, k); cx.translate(-W / 2, -Y);
      if (pl.forme === "schema") schema(cx, pl, tl);
      else if (PLANCHES[pl.forme]) PLANCHES[pl.forme](cx, pl, tl);
      else if (FORMES[pl.forme]) FORMES[pl.forme](cx, pl, tl, Y);
      cx.restore();
      if ((i > 0 || calque) && tl < 0.4) {                        // éclair jaune du changement de planche
        const u = tl / 0.4; cx.save(); cx.globalAlpha = 0.55 * (1 - u); cx.fillStyle = JAUNE;
        cx.translate(-300 + u * (W + 600), 0); cx.rotate(0.25); cx.fillRect(-40, -200, 80, H + 400); cx.restore();
      }
    });
  };
};
