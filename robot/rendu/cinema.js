// (18/12, prompt de ChatGPT validé par l'auteur) RÉALISATEUR CINÉMATOGRAPHIQUE des cartes d'histoire.
// Tout dépend du temps t de la scène seulement (vitesse FIXE, jamais selon la durée) : mêmes images sur chaque machine et
// dans chaque morceau de rendu (robot/morceaux.py).
//  - mouvementCamera(sc, t) : la composition choisie par robot/cinema.py (plan général, gros plan, vue aérienne, zoom,
//    travelling, rotation, changement d'échelle, mise au point, parallaxe, morph, typographie, montage rapide, pause)
//  - transitionEntree(sc, v) : volet, iris, zoom, rideau, fondu, flash (jamais deux fois la même de suite)
//  - dessinerEvenement(...) : scènes historiques SYMBOLIQUES (bataille, siège, conquête, couronnement, chute)
const W = 1080, H = 1920;
const borne = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const prog = (t, a, d) => borne((t - a) / Math.max(d, 1e-6));
const mix = (a, b, x) => a + (b - a) * x;
const douce = x => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const sortie = x => 1 - Math.pow(1 - x, 3);
const NEUTRE = { ds: 1, dx: 0, dy: 0, rot: 0, voile: 0 };

export function mouvementCamera(sc, t) {
  const m = sc && sc.mouvement;
  if (!m || !m.type) return NEUTRE;
  const sens = m.sens === -1 ? -1 : 1, e = douce(Math.min(1, Math.max(0, t) / 6)), f = m.intensite ?? 1;
  let ds = 1, dx = 0, dy = 0, rot = 0, voile = 0;
  switch (m.type) {
    case "general": ds = 1 - 0.12 * e; break;                                        // on recule : tout le contexte
    case "gros_plan": ds = 1.32 + 0.08 * e; break;                                    // serré sur le lieu
    case "aerien": ds = 0.8 + 0.16 * e; dy = -70 * (1 - e); break;                    // descente du ciel
    case "zoom": ds = 1 + 0.24 * e; break;                                            // zoom progressif
    case "travelling": dx = sens * mix(-150, 150, e); break;                          // la caméra glisse de côté
    case "rotation": ds = 1.06; rot = sens * mix(-2.6, 2.6, e); break;                 // lente rotation
    case "echelle": ds = Math.exp(mix(Math.log(0.72), Math.log(1.22), sortie(prog(t, 0, 2.4)))); break;
    case "mise_au_point": ds = 1.04 + 0.08 * e; voile = 0.42 * (1 - sortie(prog(t, 0, 2.2))); break;
    case "parallaxe": dx = sens * 110 * e; dy = -40 * e; ds = 1.04; break;
    case "morph": ds = 1 + 0.06 * e; break;
    case "typographie": ds = 1.08 + 0.05 * e; voile = 0.3; break;
    case "montage_rapide": {                                                          // coupes franches toutes les 1,2 s
      const i = Math.floor(Math.max(0, t) / 1.2) % 3;
      ds = [1, 1.2, 1.36][i]; dx = sens * [0, 60, -45][i]; dy = [0, -35, 25][i];
      break;
    }
    case "pause": ds = 1 + 0.03 * e; voile = 0.28; break;                             // pause dramatique : on retient son souffle
    default: return NEUTRE;
  }
  return { ds: Math.pow(ds, f), dx: dx * f, dy: dy * f, rot: rot * f, voile: voile * f };
}

// transition d'entrée d'une carte ; v = 0 → 1 pendant l'entrée. Renvoie {clip, opacite, echelle}
export function transitionEntree(sc, v) {
  const tr = (sc && sc.transition) || "volet";
  if (tr === "iris") return { clip: `circle(${mix(0, 85, v)}% at 50% 55%)`, opacite: 1, echelle: 1 };
  if (tr === "zoom") return { clip: "", opacite: v, echelle: mix(1.25, 1, v) };
  if (tr === "rideau") { const c = (1 - v) * 50; return { clip: `inset(0 ${c}% 0 ${c}%)`, opacite: 1, echelle: 1 }; }
  if (tr === "fondu") return { clip: "", opacite: v, echelle: 1 };
  if (tr === "flash") return { clip: "", opacite: 1, echelle: mix(1.08, 1, v) };      // le flash blanc est dessiné par la carte
  const x = mix(-40, 140, v);
  return { clip: `polygon(0 0, ${x + 30}% 0, ${x - 30}% 100%, 0 100%)`, opacite: 1, echelle: 1 };
}

// flash blanc d'entrée et voile dramatique (après la carte, avant l'habillage)
export function finitionCinema(cx, sc, t, M) {
  if (sc.transition === "flash" && t < 0.3) {
    cx.save(); cx.globalAlpha = 0.45 * (1 - t / 0.3); cx.fillStyle = "#fff8e8"; cx.fillRect(0, 0, W, H); cx.restore();
  }
  if (M.voile > 0.005) {
    const v = cx.createRadialGradient(W / 2, H * 0.44, H * 0.12, W / 2, H * 0.44, H * 0.62);
    v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, `rgba(0,0,0,${Math.min(0.75, M.voile * 1.6)})`);
    cx.fillStyle = v; cx.fillRect(0, 0, W, H);
  }
}

function texteContour(cx, txt, x, y, taille, couleur, police = "Cinzel, Poppins, serif") {
  cx.font = `900 ${taille}px ${police}`; cx.textAlign = "center"; cx.textBaseline = "middle";
  cx.lineJoin = "round"; cx.lineWidth = Math.max(4, taille * 0.12); cx.strokeStyle = "rgba(0,0,0,.85)";
  // (18/12, vidéo d'essai des Mongols : « HONGRIE », « CHINOIS » coupés au bord, sous les boutons de TikTok) : un nom posé
  // sur la carte reste dans la zone sûre (60 px à gauche, 190 px à droite)
  const m = cx.getTransform();
  if (m.a === 1 && m.b === 0 && m.c === 0 && m.d === 1) {
    const w = cx.measureText(txt).width / 2 + cx.lineWidth;
    x = Math.min(Math.max(x + m.e, 60 + w), W - 190 - w) - m.e;
  }
  cx.strokeText(txt, x, y); cx.fillStyle = couleur; cx.fillText(txt, x, y);
}

function ajuster(cx, txt, taille, largeur, police = "Cinzel, Poppins, serif") {
  cx.font = `900 ${taille}px ${police}`;
  const l = cx.measureText(txt).width;
  return l > largeur ? Math.floor(taille * largeur / l) : taille;
}

function bloc(cx, x, y, couleur, nom, alpha, lueur, dessus = false) {   // bloc d'armée SYMBOLIQUE (jamais une vraie disposition des troupes)
  cx.save(); cx.globalAlpha = alpha;
  if (lueur > 0) { cx.shadowColor = couleur; cx.shadowBlur = 40 * lueur; }
  // (18/12, vidéo d'essai des Mongols : le rectangle barré du symbole OTAN ressemblait à une ENVELOPPE) : un ÉCU d'armée
  // (bouclier) aux couleurs du camp, deux épées croisées dessus
  cx.fillStyle = couleur; cx.strokeStyle = "#111"; cx.lineWidth = 5;
  cx.beginPath();
  cx.moveTo(x - 52, y - 50); cx.lineTo(x + 52, y - 50); cx.lineTo(x + 52, y + 2);
  cx.quadraticCurveTo(x + 50, y + 40, x, y + 58); cx.quadraticCurveTo(x - 50, y + 40, x - 52, y + 2); cx.closePath();
  cx.fill(); cx.stroke();
  cx.shadowBlur = 0; cx.strokeStyle = "rgba(255,255,255,.92)"; cx.lineWidth = 6; cx.lineCap = "round";
  for (const sgn of [-1, 1]) {                                                    // épées croisées
    cx.beginPath(); cx.moveTo(x - 26 * sgn, y - 30); cx.lineTo(x + 24 * sgn, y + 28); cx.stroke();
    cx.beginPath(); cx.moveTo(x + 10 * sgn, y + 6); cx.lineTo(x + 24 * sgn, y - 6); cx.stroke();   // garde
  }
  cx.lineCap = "butt";
  if (nom) texteContour(cx, nom, x, y + (dessus ? -72 : 72), ajuster(cx, nom, 34, 300, "Poppins, sans-serif"), "#fff", "Poppins, sans-serif");   // un nom dessous, l'autre dessus : jamais l'un sur l'autre
  cx.restore();
}

// scène historique posée SUR la carte (rien d'inventé : noms et lieu viennent de la phrase, robot/cinema.py)
export function dessinerEvenement(cx, ev, t, proj, merc, zone) {
  if (!ev || !ev.type) return;
  const a = ev.a ?? 0.4, d = ev.duree ?? 3.5, u = t - a;
  if (u < 0) return;
  const sortieEv = 1 - prog(t, a + d + 0.2, 0.5);
  if (sortieEv <= 0) return;
  let [x, y] = ev.lat != null ? proj(merc(ev.lon, ev.lat)) : [W / 2, (zone.haut + zone.bas) / 2];
  x = borne(x, zone.gauche + 170, zone.droite - 190); y = borne(y, zone.haut + 120, zone.bas - 120);
  cx.save(); cx.setTransform(1, 0, 0, 1, 0, 0); cx.globalAlpha = sortieEv;
  if (ev.type === "bataille") {
    const p = sortie(prog(u, 0, 1.4)), choc = u >= 1.4, e = 190 * (1 - p) + 70;
    const [c0, c1] = ev.camps || ["", ""];
    const apres = prog(u, 1.6, 0.8);
    const g = ev.vainqueur === 0 ? apres : 0;
    bloc(cx, x - e, y, "#e9b949", c0, 1, g);
    bloc(cx, x + e + (ev.vainqueur === 0 ? 60 * apres : 0), y, "#c0392b", c1, ev.vainqueur === 0 ? 1 - 0.55 * apres : 1, 0, true);
    if (choc) {                                                                    // éclair du choc + nuage de poussière
      const k = prog(u, 1.4, 0.9);
      cx.globalAlpha = sortieEv * (1 - k);
      const r = mix(30, 170, sortie(k)), gr = cx.createRadialGradient(x, y, 0, x, y, r);
      gr.addColorStop(0, "rgba(255,240,200,.95)"); gr.addColorStop(0.5, "rgba(255,160,60,.55)"); gr.addColorStop(1, "rgba(120,90,60,0)");
      cx.fillStyle = gr; cx.beginPath(); cx.arc(x, y, r, 0, Math.PI * 2); cx.fill();
      cx.globalAlpha = sortieEv;
      for (let i = 0; i < 10; i++) {
        const ang = i * 0.628 + 0.3, rr = 40 + 120 * sortie(k);
        cx.fillStyle = `rgba(150,120,90,${0.35 * (1 - k)})`;
        cx.beginPath(); cx.arc(x + Math.cos(ang) * rr, y + Math.sin(ang) * rr * 0.6, 22 + 18 * k, 0, Math.PI * 2); cx.fill();
      }
    }
  } else if (ev.type === "siege") {
    const p = douce(prog(u, 0, Math.min(2.6, d * 0.7))), r = mix(260, 95, p);
    cx.setLineDash([22, 16]); cx.lineDashOffset = -u * 60;
    cx.strokeStyle = "#ffcf4a"; cx.lineWidth = 9; cx.shadowColor = "rgba(0,0,0,.7)"; cx.shadowBlur = 8;
    cx.beginPath(); cx.arc(x, y, r, 0, Math.PI * 2); cx.stroke(); cx.setLineDash([]);
    const pris = ev.pris && u > 2.8;
    cx.fillStyle = pris ? "#c0392b" : "#fff"; cx.strokeStyle = "#111"; cx.lineWidth = 5;
    cx.beginPath(); cx.arc(x, y, pris ? 26 + 6 * Math.sin(u * 6) : 20, 0, Math.PI * 2); cx.fill(); cx.stroke();
    if (pris) {                                                                    // la ville tombe : onde rouge
      const k = prog(u, 2.8, 1.2); cx.globalAlpha = sortieEv * (1 - k); cx.strokeStyle = "#ff4b3a"; cx.lineWidth = 6;
      cx.beginPath(); cx.arc(x, y, 30 + 140 * k, 0, Math.PI * 2); cx.stroke(); cx.globalAlpha = sortieEv;
    }
    if (ev.ville) texteContour(cx, ev.ville, x, y - r - 40, ajuster(cx, ev.ville, 52, 560), pris ? "#ff8a7a" : "#fff");
  } else if (ev.type === "conquete") {
    const k = douce(prog(u, 0.2, 1.4));
    const col = `rgb(${Math.round(mix(255, 233, k))},${Math.round(mix(255, 185, k))},${Math.round(mix(255, 73, k))})`;
    for (let i = 0; i < 3; i++) {                                                  // ondes de la prise de la ville
      const w = (u * 0.9 + i / 3) % 1;
      cx.globalAlpha = sortieEv * (1 - w) * 0.8; cx.strokeStyle = "#e9b949"; cx.lineWidth = 5;
      cx.beginPath(); cx.arc(x, y, 24 + 110 * w, 0, Math.PI * 2); cx.stroke();
    }
    cx.globalAlpha = sortieEv;
    cx.fillStyle = col; cx.strokeStyle = "#111"; cx.lineWidth = 5;
    cx.beginPath(); cx.arc(x, y, 22, 0, Math.PI * 2); cx.fill(); cx.stroke();
    if (ev.ville) texteContour(cx, ev.ville, x, y - 64, ajuster(cx, ev.ville, 50, 560), "#ffe7a0");
  } else if (ev.type === "couronnement") {                                         // typographie monumentale
    const k = sortie(prog(u, 0, 0.9)), cy = (zone.haut + zone.bas) / 2 - 20;
    const lueur = cx.createRadialGradient(W / 2, cy, 0, W / 2, cy, 460);
    lueur.addColorStop(0, `rgba(255,214,110,${0.32 * k})`); lueur.addColorStop(1, "rgba(255,214,110,0)");
    cx.fillStyle = lueur; cx.fillRect(0, cy - 460, W, 920);
    const g = ev.personne || "", tg = ajuster(cx, g, 128, 900), e = mix(1.35, 1, k);
    cx.save(); cx.translate(W / 2, cy); cx.scale(e, e); cx.globalAlpha = sortieEv * k;
    if (ev.titre) texteContour(cx, ev.titre, 0, -tg * 0.95, ajuster(cx, ev.titre, 46, 820, "Poppins, sans-serif"), "#fff", "Poppins, sans-serif");
    texteContour(cx, g, 0, 0, tg, "#ffd76a");
    cx.strokeStyle = "#ffd76a"; cx.lineWidth = 4; const l = 380 * sortie(prog(u, 0.4, 0.8));
    cx.beginPath(); cx.moveTo(-l, tg * 0.72); cx.lineTo(l, tg * 0.72); cx.stroke();
    if (ev.annee != null) texteContour(cx, ev.annee < 0 ? `${-ev.annee} AV. J.-C.` : String(ev.annee), 0, tg * 1.25, 44, "#fff");
    cx.restore();
  } else if (ev.type === "chute") {                                                // le territoire se fissure
    const k = sortie(prog(u, 0, 2.2));
    cx.strokeStyle = "rgba(20,10,10,.9)"; cx.lineWidth = 6; cx.shadowColor = "rgba(255,80,50,.8)"; cx.shadowBlur = 14;
    for (let i = 0; i < 7; i++) {
      let px = x, py = y, ang = i * 0.9 + 0.4;
      cx.beginPath(); cx.moveTo(px, py);
      const n = Math.ceil(6 * k);
      for (let j = 0; j < n; j++) {
        ang += ((i * 7 + j * 13) % 5 - 2) * 0.22;
        px += Math.cos(ang) * 42; py += Math.sin(ang) * 42; cx.lineTo(px, py);
      }
      cx.stroke();
    }
  }
  cx.restore();
}
