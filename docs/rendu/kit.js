// Figurines d'époque (14/12, l'auteur : « des bâtiments modernes alors qu'on parle de l'an 1260 », « les personnages
// devraient être des cavaliers mongols ») : chaque personnage, bâtiment, tente, étendard, bateau et décor des maquettes
// « Motion 3D » est DESSINÉ ici dans le style de sa CULTURE et de son ÉPOQUE (yourte et archer à cheval des steppes,
// rempart et toits courbes de Chine, coupoles de Perse, château et chevalier d'Europe, temple et légionnaire de Rome…).
// Plus aucun emoji moderne (garde à bonnet de poil, tente de camping, maison rose, prince de dessin animé).
// Tout est fabriqué par le code (aucune licence), une seule fois par figurine, regardant vers la GAUCHE (comme les
// emojis : la figurine est retournée quand elle va vers l'est), base au bas de l'image, contour sombre et reflet de
// maquette comme les pièces game-icons.

const S = 256, M = 8, BASE = 96;
const CACHE = new Map();

const CHEVAUX = ["#7b5a3a", "#a5784c", "#4a3424", "#c9b18c", "#2e241c", "#8c4a2a"];
const STYLE = {
  steppe: { peau: "#d39a6a", habits: ["#2f5d8a", "#8a3b2e", "#3d6b4f", "#7a5a2b", "#5b3a6e"], jambes: "#3a2a1e", bottes: "#2a1c12",
    chapeau: "fourrure", chapeau_pied: "fourrure", arme: "arc", arme_pied: "arc", bouclier: null, robe: true, poney: true,
    etendard: "tug", tente: "yourte", maison: "yourte", ville: "orda", rempart: "palissade", trone: "feutre",
    chef: { habit: "#1f4e8c", bord: "#d4a531", chapeau: "fourrure_chef" }, civil: { chapeau: "fourrure" }, bateau: "jonque" },
  chine: { peau: "#e0b48a", habits: ["#a8322a", "#2e4d7a", "#5a6b3a", "#8a6a2a"], jambes: "#2b2b33", bottes: "#1b1b1f",
    chapeau: "casque_chine", chapeau_pied: "casque_chine", arme: "hallebarde", arme_pied: "hallebarde", bouclier: "rond_rouge", robe: false,
    etendard: "banniere_chine", tente: "tente_carree", maison: "maison_chine", ville: "porte_chine", rempart: "brique", trone: "trone_chine",
    chef: { habit: "#d9a521", bord: "#8a1f1a", chapeau: "mianguan" }, civil: { chapeau: "paille" }, bateau: "jonque" },
  islam: { peau: "#c98f62", habits: ["#2e6e5a", "#8a2a2a", "#c9b88f", "#3a4f8a"], jambes: "#4a3a2a", bottes: "#3a2418",
    chapeau: "turban_casque", chapeau_pied: "turban_casque", arme: "cimeterre", arme_pied: "lance", bouclier: "rond_metal", robe: false,
    etendard: "banniere", tente: "pavillon_rond", maison: "cube", ville: "coupole", rempart: "terre", trone: "trone_coussin",
    chef: { habit: "#2a7a4a", bord: "#d4a531", chapeau: "grand_turban" }, civil: { chapeau: "turban" }, bateau: "boutre" },
  europe_medievale: { peau: "#e8b996", habits: ["#2f4f9a", "#a0282a", "#2f6a3a", "#c8a23a"], jambes: "#5a5048", bottes: "#3a2a1e",
    chapeau: "heaume", chapeau_pied: "nasal", arme: "lance_chevalier", arme_pied: "lance", bouclier: "ecu", robe: false, caparacon: true,
    etendard: "gonfanon", tente: "pavillon", maison: "colombages", ville: "chateau", rempart: "pierre", trone: "trone",
    chef: { habit: "#a0182a", bord: "#f2eee6", chapeau: "couronne" }, civil: { chapeau: "capuche" }, bateau: "cogue" },
  viking: { peau: "#ecc09c", habits: ["#6a4a2a", "#3a5a7a", "#7a2a2a", "#5a6a3a"], jambes: "#5a4a3a", bottes: "#3a2a1e",
    chapeau: "casque_rond", chapeau_pied: "casque_rond", arme: "lance", arme_pied: "hache", bouclier: "rond_peint", robe: false,
    etendard: "corbeau", tente: "tente_toit", maison: "longue", ville: "halle", rempart: "palissade", trone: "trone_bois",
    chef: { habit: "#3a2a1a", bord: "#cfc2a8", chapeau: "casque_rond" }, civil: { chapeau: null }, bateau: "drakkar" },
  antique: { peau: "#d9a37a", habits: ["#a8282a", "#e8e0cc", "#b8862a", "#4a5a8a"], jambes: "#d9a37a", bottes: "#6a4a2a",
    chapeau: "casque_crete", chapeau_pied: "casque_crete", arme: "lance", arme_pied: "glaive", bouclier: "scutum", robe: false, jambes_nues: true,
    etendard: "aigle", tente: "tente_toit", maison: "domus", ville: "temple", rempart: "pierre_claire", trone: "chaise_curule",
    chef: { habit: "#6a1f5a", bord: "#efe8d6", chapeau: "laurier" }, civil: { chapeau: null }, bateau: "galere" },
  europe_moderne: { peau: "#ecc09c", habits: ["#2a3f7a", "#a8282a", "#e8e4da", "#3a5a3a"], jambes: "#e8e4da", bottes: "#1f1a16",
    chapeau: "shako", chapeau_pied: "shako", arme: "sabre", arme_pied: "fusil", bouclier: null, robe: false,
    etendard: "drapeau", tente: "tente_toit", maison: "maison_pierre", ville: "palais", rempart: "bastion", trone: "trone",
    chef: { habit: "#1f2f5a", bord: "#d4a531", chapeau: "bicorne" }, civil: { chapeau: "feutre" }, bateau: "galion" },
  amerique: { peau: "#b97a4e", habits: ["#e8e0cc", "#2a8a8a", "#c9a23a", "#a8282a"], jambes: "#b97a4e", bottes: "#8a5a3a",
    chapeau: "plumes", chapeau_pied: "plumes", arme: "macuahuitl", arme_pied: "macuahuitl", bouclier: "rond_plume", robe: false, jambes_nues: true,
    etendard: "plumes", tente: "hutte", maison: "adobe", ville: "pyramide", rempart: "pierre_claire", trone: "trone_natte",
    chef: { habit: "#2a8a7a", bord: "#d4a531", chapeau: "coiffe" }, civil: { chapeau: null }, bateau: "pirogue" },
  sahel: { peau: "#7a4a2e", habits: ["#e8e0cc", "#3a5a9a", "#c9a23a", "#8a3a2a"], jambes: "#e8e0cc", bottes: "#5a3a22",
    chapeau: "turban", chapeau_pied: "turban", arme: "lance", arme_pied: "lance", bouclier: "ovale_cuir", robe: true,
    etendard: "banniere", tente: "case", maison: "case", ville: "mosquee_terre", rempart: "terre", trone: "trone_coussin",
    chef: { habit: "#e8c34a", bord: "#8a1f1a", chapeau: "grand_turban" }, civil: { chapeau: null }, bateau: "pirogue" },
  moderne: { peau: "#e0b48a", habits: ["#5a5f3a", "#4a5a6a", "#6a5a3a"], jambes: "#4a4f34", bottes: "#1f1a16",
    chapeau: "casque_moderne", chapeau_pied: "casque_moderne", arme: "fusil", arme_pied: "fusil", bouclier: null, robe: false, a_pied: true,
    etendard: "drapeau", tente: "tente_toit", maison: "immeuble", ville: "edifice", rempart: "beton", trone: "tribune",
    chef: { habit: "#4a4f3a", bord: "#d4a531", chapeau: "casquette" }, civil: { chapeau: "feutre" }, bateau: "vapeur" },
};
export const CULTURES = Object.keys(STYLE);

// ---------------------------------------------------------------- outils de dessin (repère de 100 × 100, base en y = 96)
function toile() {
  const k = document.createElement("canvas"); k.width = k.height = S; const c = k.getContext("2d");
  c.scale(S / 100, S / 100); c.lineJoin = "round"; c.lineCap = "round"; return [k, c];
}
function finir(k) {                                   // contour sombre + reflet de maquette
  const out = document.createElement("canvas"); out.width = out.height = S + 2 * M; const o = out.getContext("2d");
  const bord = document.createElement("canvas"); bord.width = bord.height = S; const b = bord.getContext("2d");
  b.drawImage(k, 0, 0); b.globalCompositeOperation = "source-in"; b.fillStyle = "#1d1712"; b.fillRect(0, 0, S, S);
  for (const [dx, dy] of [[-3, 0], [3, 0], [0, -3], [0, 3], [-2, -2], [2, 2], [-2, 2], [2, -2]]) o.drawImage(bord, M + dx, M + dy);
  o.drawImage(k, M, M);
  o.globalCompositeOperation = "source-atop";
  const g = o.createLinearGradient(0, M, 0, M + S); g.addColorStop(0, "rgba(255,255,255,.30)"); g.addColorStop(0.45, "rgba(255,255,255,0)");
  g.addColorStop(1, "rgba(0,0,0,.24)"); o.fillStyle = g; o.fillRect(0, 0, out.width, out.height);
  return out;
}
function poly(c, pts, f, s, w = 0.8) {
  c.beginPath(); c.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]); c.closePath();
  if (f) { c.fillStyle = f; c.fill(); } if (s) { c.strokeStyle = s; c.lineWidth = w; c.stroke(); }
}
function ell(c, x, y, rx, ry, f, rot = 0) { c.beginPath(); c.ellipse(x, y, rx, ry, rot, 0, 6.283); c.fillStyle = f; c.fill(); }
function rect(c, x, y, w, h, f) { c.fillStyle = f; c.fillRect(x, y, w, h); }
function trait(c, x1, y1, x2, y2, w, col) { c.strokeStyle = col; c.lineWidth = w; c.beginPath(); c.moveTo(x1, y1); c.lineTo(x2, y2); c.stroke(); }
function arcPlein(c, x, y, r, a0, a1, f) { c.beginPath(); c.moveTo(x, y); c.arc(x, y, r, a0, a1); c.closePath(); c.fillStyle = f; c.fill(); }
function fonce(hex, k = 0.7) {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  const f = v => Math.max(0, Math.min(255, Math.round(v * k))).toString(16).padStart(2, "0");
  return `#${f(r)}${f(g)}${f(b)}`;
}
const OR = "#d4a531", ACIER = "#8f969e", BOIS = "#6a4a2a", NOIR = "#1f1a16";

// ---------------------------------------------------------------- coiffures (centre de la tête x, y, rayon r)
function chapeau(c, type, x, y, r, col) {
  switch (type) {
    case "fourrure": case "fourrure_chef": {        // bonnet mongol : bord de fourrure, calotte pointue, rabats
      const chef = type === "fourrure_chef";
      poly(c, [x - r * 1.0, y - r * 0.35, x - r * 0.2, y - r * (chef ? 2.1 : 1.9), x + r * 0.35, y - r * (chef ? 2.0 : 1.75), x + r * 1.0, y - r * 0.35], chef ? OR : col);
      if (chef) { ell(c, x - r * 0.05, y - r * 2.15, r * 0.28, r * 0.28, "#b3261e"); trait(c, x, y - r * 2, x + r * 0.5, y - r * 1.2, r * 0.18, "#b3261e"); }
      ell(c, x, y - r * 0.45, r * 1.18, r * 0.42, chef ? "#4a3220" : "#6a4a2e");
      poly(c, [x + r * 0.55, y - r * 0.4, x + r * 1.15, y - r * 0.3, x + r * 1.05, y + r * 0.7, x + r * 0.6, y + r * 0.5], "#5a3e26");
      break;
    }
    case "casque_chine":                             // casque rond d'acier, protège-nuque, houppe rouge
      arcPlein(c, x, y - r * 0.15, r * 1.08, Math.PI, 0, ACIER);
      poly(c, [x - r * 1.15, y - r * 0.15, x + r * 1.15, y - r * 0.15, x + r * 1.3, y + r * 0.55, x + r * 0.5, y + r * 0.4], fonce(ACIER, 0.8));
      trait(c, x, y - r * 1.2, x, y - r * 1.7, r * 0.18, "#6a6a6a"); ell(c, x, y - r * 1.9, r * 0.35, r * 0.45, "#c0262a");
      break;
    case "paille":
      poly(c, [x - r * 2.0, y - r * 0.2, x, y - r * 1.75, x + r * 2.0, y - r * 0.2], "#d9b96a");
      trait(c, x - r * 1.2, y - r * 0.75, x + r * 1.2, y - r * 0.75, r * 0.12, "#a88a40");
      break;
    case "mianguan":                                // couronne plate de l'empereur de Chine, rangs de perles
      rect(c, x - r * 0.75, y - r * 1.55, r * 1.5, r * 0.9, NOIR);
      poly(c, [x - r * 1.7, y - r * 1.85, x + r * 1.7, y - r * 1.85, x + r * 1.6, y - r * 1.5, x - r * 1.6, y - r * 1.5], NOIR);
      for (const dx of [-1.5, -1.1, 1.1, 1.5]) for (let k = 0; k < 4; k++) ell(c, x + dx * r, y - r * 1.3 + k * r * 0.35, r * 0.11, r * 0.11, k % 2 ? "#e8d27a" : "#c0262a");
      break;
    case "turban": case "grand_turban": {
      const g = type === "grand_turban" ? 1.35 : 1;
      ell(c, x, y - r * 0.75 * g, r * 1.12 * g, r * 0.85 * g, "#f2eee2");
      trait(c, x - r * 0.9 * g, y - r * 0.5 * g, x + r * 0.9 * g, y - r * 1.05 * g, r * 0.16, "#d8d0bc");
      if (g > 1) { ell(c, x - r * 0.3, y - r * 0.9 * g, r * 0.25, r * 0.3, "#c0262a"); poly(c, [x - r * 0.3, y - r * 1.1 * g, x - r * 0.1, y - r * 2.6, x + r * 0.2, y - r * 1.1 * g], "#f2eee2"); }
      break;
    }
    case "turban_casque":                           // casque pointu entouré d'un turban
      poly(c, [x - r * 0.95, y - r * 0.6, x, y - r * 2.1, x + r * 0.95, y - r * 0.6], ACIER);
      ell(c, x, y - r * 0.55, r * 1.12, r * 0.38, "#efe7d4");
      trait(c, x, y - r * 2.1, x, y - r * 2.5, r * 0.15, ACIER);
      break;
    case "heaume":                                  // heaume de chevalier, fente des yeux
      rect(c, x - r * 1.0, y - r * 1.25, r * 2.0, r * 2.05, ACIER);
      arcPlein(c, x, y - r * 1.2, r * 1.0, Math.PI, 0, ACIER);
      trait(c, x - r * 1.0, y - r * 0.2, x + r * 0.2, y - r * 0.2, r * 0.18, NOIR);
      trait(c, x - r * 0.1, y - r * 2.1, x - r * 0.1, y + r * 0.7, r * 0.12, fonce(ACIER, 0.75));
      break;
    case "nasal":                                   // casque conique à nasal
      poly(c, [x - r * 1.05, y - r * 0.35, x, y - r * 1.85, x + r * 1.05, y - r * 0.35], ACIER);
      rect(c, x - r * 0.55, y - r * 0.4, r * 0.22, r * 1.1, ACIER);
      break;
    case "couronne":
      poly(c, [x - r * 0.95, y - r * 0.6, x - r * 0.95, y - r * 1.6, x - r * 0.5, y - r * 1.15, x, y - r * 1.8, x + r * 0.5, y - r * 1.15,
        x + r * 0.95, y - r * 1.6, x + r * 0.95, y - r * 0.6], OR);
      ell(c, x, y - r * 0.95, r * 0.2, r * 0.2, "#c0262a");
      break;
    case "capuche":
      arcPlein(c, x + r * 0.15, y - r * 0.05, r * 1.3, Math.PI * 0.95, Math.PI * 2.15, col);
      break;
    case "casque_rond":                             // casque viking : calotte ronde à nasal (sans cornes !)
      arcPlein(c, x, y - r * 0.3, r * 1.08, Math.PI, 0, ACIER);
      trait(c, x - r * 1.0, y - r * 0.3, x + r * 1.0, y - r * 0.3, r * 0.2, fonce(ACIER, 0.75));
      rect(c, x - r * 0.5, y - r * 0.35, r * 0.22, r * 1.0, ACIER);
      break;
    case "casque_crete":                            // casque romain : crête rouge, couvre-joues
      arcPlein(c, x, y - r * 0.25, r * 1.08, Math.PI, 0, "#b8a06a");
      poly(c, [x + r * 0.6, y - r * 0.3, x + r * 1.1, y - r * 0.3, x + r * 0.95, y + r * 0.7, x + r * 0.55, y + r * 0.6], "#b8a06a");
      arcPlein(c, x, y - r * 1.25, r * 1.1, Math.PI, 0, "#b3261e");
      break;
    case "laurier":
      for (let k = 0; k < 9; k++) { const a = Math.PI * (0.95 + k * 0.13); ell(c, x + Math.cos(a) * r * 1.05, y - r * 0.35 + Math.sin(a) * r * 0.7, r * 0.32, r * 0.16, "#4a7a2a", a); }
      break;
    case "shako":
      rect(c, x - r * 0.85, y - r * 2.1, r * 1.7, r * 1.6, NOIR); rect(c, x - r * 1.05, y - r * 0.6, r * 1.4, r * 0.25, NOIR);
      ell(c, x, y - r * 1.55, r * 0.28, r * 0.28, OR); ell(c, x, y - r * 2.45, r * 0.22, r * 0.5, "#c0262a");
      break;
    case "tricorne":
      poly(c, [x - r * 1.5, y - r * 0.6, x, y - r * 1.6, x + r * 1.5, y - r * 0.6, x, y - r * 0.9], NOIR);
      break;
    case "bicorne":
      c.beginPath(); c.ellipse(x, y - r * 0.8, r * 1.9, r * 1.0, 0, Math.PI, 0); c.fillStyle = NOIR; c.fill();
      ell(c, x - r * 0.3, y - r * 1.2, r * 0.25, r * 0.25, "#3a5aa8");
      break;
    case "feutre":
      ell(c, x, y - r * 0.6, r * 1.6, r * 0.35, "#4a3a2a"); rect(c, x - r * 0.75, y - r * 1.6, r * 1.5, r * 1.0, "#4a3a2a");
      break;
    case "plumes": case "coiffe": {               // bandeau de plumes (aztèque, inca)
      const n = type === "coiffe" ? 9 : 5, h = type === "coiffe" ? 3.2 : 1.9, cols = ["#2a9a5a", "#c0262a", "#e8c34a", "#2a7aa8"];
      for (let k = 0; k < n; k++) { const a = Math.PI * (1.15 + 0.7 * k / (n - 1)); ell(c, x + Math.cos(a) * r * h * 0.55, y - r * 0.5 + Math.sin(a) * r * h * 0.55, r * 0.3, r * h * 0.4, cols[k % 4], a + Math.PI / 2); }
      rect(c, x - r * 1.0, y - r * 0.75, r * 2.0, r * 0.35, OR);
      break;
    }
    case "casque_moderne":
      c.beginPath(); c.ellipse(x, y - r * 0.35, r * 1.2, r * 1.05, 0, Math.PI, 0); c.fillStyle = "#4f5636"; c.fill();
      rect(c, x - r * 1.35, y - r * 0.4, r * 2.7, r * 0.22, "#3f4528");
      break;
    case "casquette":
      rect(c, x - r * 0.95, y - r * 1.35, r * 1.9, r * 0.85, "#4a4f3a"); ell(c, x - r * 0.9, y - r * 0.5, r * 0.75, r * 0.18, NOIR);
      ell(c, x, y - r * 0.95, r * 0.22, r * 0.22, OR);
      break;
    default: break;
  }
}

// ---------------------------------------------------------------- armes et boucliers
function arme(c, type, hx, hy, rider = false) {       // tenue dans la main avant (hx, hy)
  switch (type) {
    case "arc": {                                     // arc composite à double courbure + carquois
      c.strokeStyle = "#5a3a1e"; c.lineWidth = 2.4; c.beginPath();
      c.moveTo(hx + 2, hy - 18); c.quadraticCurveTo(hx - 8, hy - 10, hx - 3, hy); c.quadraticCurveTo(hx - 8, hy + 10, hx + 2, hy + 18); c.stroke();
      trait(c, hx + 2, hy - 18, hx + 2, hy + 18, 0.6, "#e8e0cc");
      break;
    }
    case "lance": trait(c, hx + 2, hy + 30, hx - 3, hy - 44, 2, BOIS); poly(c, [hx - 3, hy - 52, hx - 5.5, hy - 43, hx - 0.5, hy - 43], ACIER); break;
    case "lance_chevalier": trait(c, hx + 22, hy - 8, hx - 40, hy + 6, 2.6, "#d8c8a8"); poly(c, [hx - 46, hy + 7.5, hx - 38, hy + 3.5, hx - 38, hy + 8.5], ACIER);
      poly(c, [hx - 30, hy + 4.5, hx - 22, hy + 6, hx - 30, hy + 10], "#c0262a"); break;
    case "hallebarde":                              // guandao : longue hampe, lame courbe
      trait(c, hx + 2, hy + 30, hx - 3, hy - 42, 2, "#7a2a1a");
      c.beginPath(); c.moveTo(hx - 3, hy - 42); c.quadraticCurveTo(hx - 12, hy - 50, hx - 6, hy - 60); c.quadraticCurveTo(hx - 3, hy - 50, hx - 1, hy - 42);
      c.fillStyle = ACIER; c.fill(); ell(c, hx - 2.5, hy - 40, 1.6, 1.6, "#c0262a"); break;
    case "cimeterre": c.strokeStyle = ACIER; c.lineWidth = 2.2; c.beginPath(); c.moveTo(hx, hy); c.quadraticCurveTo(hx - 4, hy - 14, hx - 12, hy - 22); c.stroke();
      trait(c, hx - 2, hy + 1, hx + 3, hy - 1, 1.6, OR); break;
    case "sabre": c.strokeStyle = ACIER; c.lineWidth = 1.8; c.beginPath(); c.moveTo(hx, hy); c.quadraticCurveTo(hx - 3, hy - 16, hx - 10, hy - 26); c.stroke(); break;
    case "glaive": trait(c, hx, hy, hx - 6, hy - 14, 2.4, ACIER); trait(c, hx + 2, hy + 1, hx - 2, hy - 1, 1.8, OR); break;
    case "hache": trait(c, hx + 2, hy + 10, hx - 2, hy - 22, 2, BOIS);
      c.beginPath(); c.moveTo(hx - 2, hy - 20); c.quadraticCurveTo(hx - 12, hy - 22, hx - 11, hy - 13); c.lineTo(hx - 1, hy - 15); c.fillStyle = ACIER; c.fill(); break;
    case "fusil": trait(c, hx + 10, hy + 8, hx - 8, hy - 38, 2.4, "#5a3a1e"); trait(c, hx - 4, hy - 28, hx - 9, hy - 42, 1.4, ACIER);
      trait(c, hx - 9, hy - 42, hx - 11, hy - 48, 0.9, ACIER); break;
    case "macuahuitl": rect(c, hx - 2, hy - 26, 4, 26, BOIS); for (let k = 0; k < 6; k++) { poly(c, [hx - 2, hy - 24 + k * 4, hx - 5, hy - 23 + k * 4, hx - 2, hy - 21 + k * 4], "#1a1a22"); poly(c, [hx + 2, hy - 24 + k * 4, hx + 5, hy - 23 + k * 4, hx + 2, hy - 21 + k * 4], "#1a1a22"); } break;
    case "fourche": trait(c, hx + 2, hy + 26, hx - 2, hy - 30, 1.8, BOIS); for (const d of [-3, 0, 3]) trait(c, hx - 2 + d, hy - 30, hx - 2 + d, hy - 38, 1.1, ACIER); trait(c, hx - 5, hy - 30, hx + 1, hy - 30, 1.1, ACIER); break;
    case "torche": trait(c, hx, hy + 4, hx - 2, hy - 18, 2.2, BOIS); ell(c, hx - 2, hy - 22, 3.2, 5, "#f08a1a"); ell(c, hx - 2, hy - 21, 1.8, 3, "#ffe07a"); break;
    default: break;
  }
}
function carquois(c, x, y) { poly(c, [x, y, x + 6, y - 2, x + 9, y + 16, x + 3, y + 18], "#7a4a22"); for (const d of [1, 3, 5]) trait(c, x + d, y, x + d - 1, y - 6, 0.8, "#e8e0cc"); }
function bouclier(c, type, x, y, col) {
  switch (type) {
    case "rond_osier": ell(c, x, y, 9, 9, "#a8844a"); for (const r of [6, 3]) { c.strokeStyle = "#7a5a2a"; c.lineWidth = 0.8; c.beginPath(); c.arc(x, y, r, 0, 6.283); c.stroke(); } break;
    case "rond_rouge": ell(c, x, y, 9, 9, "#a8322a"); ell(c, x, y, 3.5, 3.5, OR); break;
    case "rond_metal": ell(c, x, y, 9, 9, "#a8adb3"); ell(c, x, y, 6, 6, col); ell(c, x, y, 2.4, 2.4, "#d8dde2"); break;
    case "ecu": poly(c, [x - 8, y - 11, x + 8, y - 11, x + 8, y + 1, x, y + 12, x - 8, y + 1], col); rect(c, x - 1.8, y - 11, 3.6, 21, "#f2eee6"); break;
    case "rond_peint": ell(c, x, y, 9.5, 9.5, col); arcPlein(c, x, y, 9.5, 0, Math.PI / 2, "#e8e0cc"); arcPlein(c, x, y, 9.5, Math.PI, Math.PI * 1.5, "#e8e0cc"); ell(c, x, y, 2.6, 2.6, ACIER); break;
    case "scutum": rect(c, x - 7.5, y - 14, 15, 28, "#a8282a"); trait(c, x - 5, y - 6, x + 5, y - 9, 1.1, OR); trait(c, x - 5, y + 6, x + 5, y + 9, 1.1, OR); ell(c, x, y, 2.6, 2.6, OR); break;
    case "rond_plume": ell(c, x, y, 9, 9, "#2a7a8a"); ell(c, x, y, 5, 5, "#e8c34a"); for (let k = 0; k < 5; k++) ell(c, x - 6 + k * 3, y + 10, 1.4, 3.2, ["#2a9a5a", "#c0262a"][k % 2]); break;
    case "ovale_cuir": ell(c, x, y, 7, 13, "#a8743a"); trait(c, x, y - 12, x, y + 12, 1, "#6a4a22"); break;
    default: break;
  }
}

// ---------------------------------------------------------------- personnages
// o : { habit, bord, chapeau, arme, bouclier, robe, cape, pose ("debout" | "agenouille" | "bras_leve"), carquois }
function humain(c, st, o) {
  const peau = st.peau, habit = o.habit, bord = o.bord || fonce(habit, 0.65);
  const ag = o.pose === "agenouille", dy = ag ? 18 : 0, dx = ag ? -3 : 0;
  if (o.cape) poly(c, [56 + dx, 42 + dy, 64 + dx, 44 + dy, 70, 92, 54, 92], o.cape);
  if (ag) {                                         // jambes repliées
    poly(c, [42, 76, 60, 74, 62, 84, 44, 86], o.robe ? habit : st.jambes); poly(c, [56, 82, 62, 82, 62, 95, 56, 95], o.robe ? habit : st.jambes);
    ell(c, 41, 93, 5, 3, st.bottes);
  } else if (o.robe) {                             // robe longue (deel mongol, robe chinoise…)
    poly(c, [40, 44, 60, 44, 66, 90, 34, 90], habit); trait(c, 38, 89, 62, 89, 2.2, bord);
    ell(c, 41, 93, 5, 2.6, st.bottes); ell(c, 58, 93, 5, 2.6, st.bottes);
  } else {
    const j = st.jambes_nues ? peau : st.jambes;
    rect(c, 42, 70, 7, 18, j); rect(c, 51, 70, 7, 18, j);
    rect(c, 41, 86, 9, 8, st.bottes); rect(c, 50, 86, 9, 8, st.bottes);
    poly(c, [38, 44, 62, 44, 64, 74, 36, 74], habit); trait(c, 36, 73, 64, 73, 2, bord);
  }
  const H = (x, y) => [x + dx, y + dy];
  if (o.robe && !ag) trait(c, ...H(40, 44), ...H(50, 64), 2.4, bord);   // pan croisé du deel
  if (ag && o.robe) poly(c, [38, 46 + dy, 62, 46 + dy, 64, 82, 38, 82], habit);
  rect(c, ...H(39, 62), 22, 3.4, o.ceinture || "#3a2a1a");
  if (o.carquois) carquois(c, ...H(60, 50));
  // bras arrière
  trait(c, ...H(60, 47), ...H(66, 63), 6, fonce(habit, 0.85)); ell(c, ...H(66, 64), 2.8, 2.8, peau);
  // tête
  ell(c, ...H(50, 34), 8, 8.4, peau);
  ell(c, ...H(45.5, 33), 1.1, 1.3, "#1d1712");
  if (o.barbe) poly(c, [...H(44, 37), ...H(53, 38), ...H(49, 46)], o.barbe);
  if (o.chapeau) chapeau(c, o.chapeau, ...H(50, 34), 8, habit);
  // bras avant + arme
  const levee = o.pose === "bras_leve";
  const main = levee ? H(36, 26) : ag ? H(38, 56) : H(33, 60);
  trait(c, ...H(41, 47), ...main, 6, habit); ell(c, ...main, 2.9, 2.9, peau);
  if (o.arme) arme(c, o.arme, ...main);
  if (o.bouclier) bouclier(c, o.bouclier, ...H(42, 60), o.bouclierCol || habit);
}

function cheval(c, robe, o = {}) {                   // cheval de profil, tête à gauche ; poney trapu dans les steppes
  const p = o.poney ? 1 : 0, ly = o.poney ? 86 : 90;
  const pattes = o.galop ? [[34, -6], [40, 4], [66, -4], [72, 6]] : [[35, 0], [41, 0], [66, 0], [72, 0]];
  for (const [x, a] of pattes) { trait(c, x, 68, x + a, ly + 2, 3.6, fonce(robe, 0.85)); rect(c, x + a - 2.2, ly + 1, 4.4, 3.4, NOIR); }
  if (o.caparacon) poly(c, [30, 58, 78, 58, 80, 86, 28, 86], o.caparacon);
  ell(c, 54, 63, 25, 10 + p * 1.5, robe);
  poly(c, [38, 58, 30 - p, 42, 25 - p, 40, 27, 50, 34, 66], robe);                   // encolure
  ell(c, 20 - p, 46, 9 + p, 5 + p * 0.6, robe, 0.5);                                // tête
  poly(c, [27, 38, 28, 33, 31, 39], robe); ell(c, 17, 44, 1, 1, NOIR);
  c.strokeStyle = fonce(robe, 0.45); c.lineWidth = 3.4; c.beginPath(); c.moveTo(27, 39); c.quadraticCurveTo(33, 46, 39, 57); c.stroke();   // crinière
  c.beginPath(); c.moveTo(78, 59); c.quadraticCurveTo(88, 64, 84, 82); c.lineWidth = 4; c.stroke();                                      // queue
  if (o.caparacon) poly(c, [32, 58, 76, 58, 78, 76, 30, 76], o.caparacon);
  if (o.selle !== false) { poly(c, [46, 53, 62, 53, 64, 59, 44, 59], o.selle || "#5a2a1a"); }
}

function cavalier(c, st, o) {
  const robe = CHEVAUX[(o.v || 0) % CHEVAUX.length];
  cheval(c, robe, { poney: st.poney, caparacon: st.caparacon ? o.habit : null, galop: true, selle: st.poney ? "#8a2a1a" : null });
  // cavalier assis
  const habit = o.habit, bord = o.bord || fonce(habit, 0.65);
  poly(c, [48, 56, 46, 74, 51, 74, 54, 58], st.robe ? habit : st.jambes); rect(c, 44, 70, 8, 6, st.bottes);
  if (o.carquois) carquois(c, 58, 50);
  poly(c, [47, 56, 61, 56, 59, 36, 49, 36], habit);
  if (st.robe) trait(c, 49, 37, 56, 55, 2, bord);
  rect(c, 47.5, 50, 13.5, 3, o.ceinture || "#3a2a1a");
  trait(c, 58, 39, 62, 50, 5, fonce(habit, 0.85));
  ell(c, 54, 29, 7, 7.4, st.peau); ell(c, 50, 28, 1, 1.2, "#1d1712");
  if (o.chapeau) chapeau(c, o.chapeau, 54, 29, 7, habit);
  if (o.arme === "lance_chevalier") { trait(c, 50, 40, 44, 47, 5, habit); arme(c, o.arme, 44, 47, true); }
  else if (o.arme === "arc") { trait(c, 50, 40, 40, 42, 5, habit); ell(c, 40, 42, 2.4, 2.4, st.peau); arme(c, "arc", 40, 42); }
  else { trait(c, 50, 40, 44, 46, 5, habit); ell(c, 44, 46, 2.4, 2.4, st.peau); arme(c, o.arme, 44, 46); }
  if (o.bouclier && o.arme !== "arc") bouclier(c, o.bouclier, 56, 50, o.bouclierCol || habit);
}

// ---------------------------------------------------------------- bâtiments
function batiment(c, type, st, v) {
  const r = (a) => ((Math.sin(v * 12.9898 + a * 78.233) * 43758.5453) % 1 + 1) % 1;
  switch (type) {
    case "yourte": case "grande_yourte": case "orda": {      // ger : mur de feutre, toit en dôme bas, porte peinte
      const g = type === "yourte" ? 1 : 1.15, x0 = 50 - 34 * g, x1 = 50 + 34 * g, feutre = "#efe6d2";
      rect(c, x0, 66, x1 - x0, 28, feutre);
      for (let k = 0; k < 9; k++) trait(c, x0 + k * (x1 - x0) / 8, 68, x0 + (k + 0.5) * (x1 - x0) / 8, 92, 0.5, "rgba(120,90,60,.35)");
      c.beginPath(); c.moveTo(x0 - 3, 67); c.quadraticCurveTo(50, 30 - 6 * g, x1 + 3, 67); c.closePath(); c.fillStyle = "#f4ecdc"; c.fill();
      trait(c, x0, 75, x1, 75, 1.4, "#8a6a44"); trait(c, x0, 86, x1, 86, 1.4, "#8a6a44");
      c.strokeStyle = "#8a6a44"; c.lineWidth = 1.2; c.beginPath(); c.moveTo(x0 + 2, 64); c.quadraticCurveTo(50, 40 - 6 * g, x1 - 2, 64); c.stroke();
      ell(c, 50, 47 - 6 * (g - 1) * 3, 5, 2, "#5a3e26");
      rect(c, 43, 73, 14, 21, type === "yourte" ? "#c0482a" : OR); rect(c, 45, 75, 10, 19, type === "yourte" ? "#e07a2a" : "#b3261e");
      if (type !== "yourte") { trait(c, x0, 69, x1, 69, 2.2, OR); for (const dx of [-30, 30]) { trait(c, 50 + dx, 94, 50 + dx, 40, 1.2, BOIS); tug(c, 50 + dx, 40, 0.55); } }
      break;
    }
    case "maison_chine": {                             // murs blancs, poteaux, toit de tuiles grises aux coins relevés
      rect(c, 22, 70, 56, 24, "#e8e2d4"); for (const x of [22, 38, 62, 76]) rect(c, x, 70, 2.5, 24, "#6a2a1a");
      rect(c, 45, 78, 10, 16, "#4a2a1a");
      toitChinois(c, 50, 70, 36, 14, "#4a525c");
      break;
    }
    case "porte_chine": {                              // rempart de briques grises, porte voûtée, pavillon à 2 toits
      rect(c, 4, 62, 92, 32, "#8d8a82"); for (let x = 4; x < 96; x += 8) rect(c, x, 58, 5, 5, "#8d8a82");
      for (let y = 66; y < 94; y += 5) trait(c, 4, y, 96, y, 0.4, "rgba(60,55,50,.35)");
      c.beginPath(); c.moveTo(42, 94); c.lineTo(42, 78); c.arc(50, 78, 8, Math.PI, 0); c.lineTo(58, 94); c.fillStyle = "#2a2420"; c.fill();
      rect(c, 26, 46, 48, 14, "#b3322a"); for (const x of [28, 38, 50, 61, 71]) rect(c, x, 46, 2, 14, "#7a1a12");
      toitChinois(c, 50, 47, 34, 9, "#3f4650");
      rect(c, 34, 30, 32, 9, "#b3322a"); toitChinois(c, 50, 31, 24, 9, "#3f4650");
      break;
    }
    case "trone_chine": case "palais_chine": break;
    case "cube": {                                    // maison de terre au toit plat (Perse, Proche-Orient)
      const w = 26 + r(1) * 14; rect(c, 50 - w, 66, 2 * w, 28, "#d2b27e"); rect(c, 50 - w - 1, 63, 2 * w + 2, 4, "#c09a62");
      rect(c, 46, 78, 8, 16, "#5a3a22"); rect(c, 50 - w + 6, 72, 5, 6, "#3a2a1a"); rect(c, 50 + w - 11, 72, 5, 6, "#3a2a1a");
      if (r(2) > 0.5) { rect(c, 50 - w + 4, 54, 18, 12, "#d8bc8a"); rect(c, 50 - w + 3, 52, 20, 3, "#c09a62"); }
      break;
    }
    case "coupole": {                                 // grande mosquée / palais : portail en iwan, coupole turquoise, minarets
      rect(c, 10, 60, 80, 34, "#d8bc8a"); rect(c, 34, 48, 32, 46, "#cdb07a");
      c.beginPath(); c.moveTo(40, 94); c.lineTo(40, 66); c.quadraticCurveTo(50, 52, 60, 66); c.lineTo(60, 94); c.fillStyle = "#2a6a8a"; c.fill();
      rect(c, 36, 50, 28, 3, "#2a8a9a");
      rect(c, 40, 38, 20, 12, "#d8bc8a"); c.beginPath(); c.moveTo(38, 39); c.quadraticCurveTo(38, 16, 50, 12); c.quadraticCurveTo(62, 16, 62, 39); c.fillStyle = "#3aa0a8"; c.fill();
      trait(c, 50, 12, 50, 6, 1, OR);
      for (const x of [14, 86]) { rect(c, x - 3.5, 24, 7, 70, "#cdb07a"); rect(c, x - 5, 34, 10, 3, "#a88a5a"); poly(c, [x - 3.5, 24, x, 14, x + 3.5, 24], "#3aa0a8"); rect(c, x - 3.5, 50, 7, 2, "#2a8a9a"); }
      break;
    }
    case "pavillon_rond": case "pavillon": {          // tente ronde à pointe, rayures, fanion
      const col = type === "pavillon_rond" ? "#2e6e5a" : ["#a0282a", "#2f4f9a", "#2f6a3a"][v % 3];
      poly(c, [18, 94, 22, 68, 78, 68, 82, 94], "#efe7d4");
      for (let k = 0; k < 5; k++) poly(c, [22 + k * 12, 94 - 0, 24 + k * 11.5, 68, 29 + k * 11.5, 68, 28 + k * 12, 94], col);
      poly(c, [16, 70, 50, 34, 84, 70], "#efe7d4"); for (let k = 0; k < 4; k++) poly(c, [50, 34, 18 + k * 18, 70, 26 + k * 18, 70], col);
      trait(c, 50, 34, 50, 22, 1.2, BOIS); poly(c, [50, 22, 62, 25, 50, 28], col);
      rect(c, 45, 78, 10, 16, "#3a2a1a");
      break;
    }
    case "tente_carree": {                            // tente militaire chinoise
      poly(c, [14, 94, 18, 66, 82, 66, 86, 94], "#d8ccb0"); toitChinois(c, 50, 66, 36, 12, "#a8322a"); rect(c, 44, 76, 12, 18, "#3a2a1a");
      break;
    }
    case "tente_toit": {                              // tente à deux pans (romaine, de campagne)
      const toile = st === STYLE.moderne ? "#7a7a52" : "#e2d6b8";
      poly(c, [10, 92, 50, 52, 90, 92], toile); poly(c, [50, 52, 90, 92, 96, 86, 58, 50], fonce(toile, 0.8));
      poly(c, [42, 92, 50, 70, 58, 92], "#3a2a1a"); trait(c, 50, 52, 50, 46, 1.2, BOIS);
      break;
    }
    case "hutte": case "case": {                      // case ronde de terre, toit de paille conique
      rect(c, 26, 70, 48, 24, "#b0784a"); c.beginPath(); c.ellipse(50, 94, 24, 3, 0, 0, Math.PI); c.fillStyle = "#9a6a3a"; c.fill();
      poly(c, [18, 72, 50, 38, 82, 72], "#c9a65a"); for (let k = 0; k < 6; k++) trait(c, 50, 40, 22 + k * 11, 71, 0.6, "#9a7a3a");
      rect(c, 45, 80, 10, 14, "#3a2a1a");
      break;
    }
    case "colombages": {                              // maison à colombages, toit pentu
      rect(c, 24, 62, 52, 32, "#efe4c8");
      for (const x of [24, 36, 50, 64, 74]) rect(c, x, 62, 2.2, 32, "#4a3020"); trait(c, 24, 76, 76, 76, 2, "#4a3020");
      trait(c, 26, 64, 36, 76, 1.6, "#4a3020"); trait(c, 64, 64, 74, 76, 1.6, "#4a3020");
      poly(c, [18, 64, 50, 30, 82, 64], ["#8a3a2a", "#6a5a4a", "#b8954a"][v % 3]); rect(c, 46, 80, 8, 14, "#4a3020");
      break;
    }
    case "chateau": {                                 // château de pierre : donjon, tours, créneaux, toits coniques
      const p = "#9a958a";
      rect(c, 14, 60, 72, 34, p); creneaux(c, 14, 86, 57, p);
      rect(c, 36, 36, 28, 58, fonce(p, 0.92)); creneaux(c, 36, 64, 33, fonce(p, 0.92));
      for (const x of [8, 80]) { rect(c, x, 46, 13, 48, p); poly(c, [x - 2, 47, x + 6.5, 30, x + 15, 47], "#3a4a6a"); }
      c.beginPath(); c.moveTo(43, 94); c.lineTo(43, 80); c.arc(50, 80, 7, Math.PI, 0); c.lineTo(57, 94); c.fillStyle = "#2a2420"; c.fill();
      rect(c, 48, 44, 4, 7, "#2a2420"); trait(c, 50, 33, 50, 18, 1, BOIS); poly(c, [50, 18, 62, 21, 50, 25], "#b3261e");
      break;
    }
    case "longue": case "halle": {                    // longue maison viking : toit de gazon courbe
      const g = type === "halle" ? 1.15 : 1;
      rect(c, 14, 70, 72, 24, "#7a5a3a"); for (let x = 14; x < 86; x += 6) trait(c, x, 70, x, 94, 0.6, "#5a3e26");
      c.beginPath(); c.moveTo(8, 72); c.quadraticCurveTo(50, 44 - 10 * (g - 1) * 4, 92, 72); c.closePath(); c.fillStyle = "#6a7a3a"; c.fill();
      rect(c, 45, 80, 10, 14, "#3a2a1a");
      if (type === "halle") { trait(c, 12, 72, 6, 58, 2, BOIS); trait(c, 88, 72, 94, 58, 2, BOIS); ell(c, 5, 57, 3, 2, BOIS); ell(c, 95, 57, 3, 2, BOIS); }
      break;
    }
    case "domus": {                                   // maison romaine : murs blancs, tuiles rouges
      rect(c, 18, 70, 64, 24, "#ece4d2"); poly(c, [12, 72, 50, 58, 88, 72], "#b8502a"); rect(c, 46, 78, 8, 16, "#5a3a22");
      rect(c, 26, 76, 6, 6, "#3a2a1a"); rect(c, 68, 76, 6, 6, "#3a2a1a");
      break;
    }
    case "temple": {                                  // temple : marches, colonnes, fronton, toit de tuiles
      rect(c, 8, 88, 84, 6, "#d8d0bc"); rect(c, 12, 84, 76, 4, "#e4dcc8");
      for (let k = 0; k < 6; k++) { rect(c, 16 + k * 13, 52, 7, 32, "#f0ead8"); trait(c, 19.5 + k * 13, 54, 19.5 + k * 13, 82, 0.5, "#c8c0aa"); }
      rect(c, 12, 46, 76, 7, "#e4dcc8"); poly(c, [10, 47, 50, 28, 90, 47], "#e8e0cc"); poly(c, [20, 45, 50, 32, 80, 45], "#d8ceb6");
      trait(c, 10, 47, 50, 27, 1.6, "#b8502a"); trait(c, 50, 27, 90, 47, 1.6, "#b8502a");
      break;
    }
    case "maison_pierre": {                           // maison de pierre, toit d'ardoise, cheminée
      rect(c, 22, 64, 56, 30, "#c9c0ae"); poly(c, [18, 66, 30, 44, 70, 44, 82, 66], "#4a5260"); rect(c, 62, 38, 6, 10, "#8a7a6a");
      rect(c, 45, 78, 10, 16, "#4a3020"); for (const x of [28, 64]) rect(c, x, 70, 7, 9, "#3a4a5a");
      break;
    }
    case "palais": {                                  // palais classique : fronton, ailes, toit d'ardoise, dôme
      rect(c, 6, 60, 88, 34, "#e2dccb"); poly(c, [4, 62, 10, 52, 90, 52, 96, 62], "#4a5260");
      rect(c, 36, 48, 28, 46, "#ece6d6"); poly(c, [34, 49, 50, 38, 66, 49], "#e2dccb");
      for (let k = 0; k < 4; k++) rect(c, 39 + k * 6.5, 56, 3, 30, "#f6f2e6");
      for (let k = 0; k < 6; k++) { rect(c, 10 + k * 4.2, 68, 2.6, 7, "#3a4a5a"); rect(c, 69 + k * 4.2, 68, 2.6, 7, "#3a4a5a"); }
      c.beginPath(); c.ellipse(50, 38, 9, 10, 0, Math.PI, 0); c.fillStyle = "#4a6a6a"; c.fill(); trait(c, 50, 28, 50, 20, 1, OR);
      break;
    }
    case "adobe": {                                   // maison d'adobe, toit de chaume
      rect(c, 24, 70, 52, 24, "#c8945a"); poly(c, [18, 72, 50, 56, 82, 72], "#c9a65a"); rect(c, 45, 80, 10, 14, "#3a2a1a");
      break;
    }
    case "pyramide": {                                // pyramide à degrés et temple au sommet
      for (let k = 0; k < 5; k++) rect(c, 8 + k * 7, 86 - k * 10, 84 - k * 14, 10, k % 2 ? "#b8a27a" : "#c8b28a");
      poly(c, [44, 94, 44, 44, 56, 44, 56, 94], "#a8926a"); for (let y = 48; y < 94; y += 4) trait(c, 44, y, 56, y, 0.5, "#7a6a4a");
      rect(c, 38, 26, 24, 12, "#e8e0cc"); rect(c, 46, 30, 8, 8, "#3a2a1a"); poly(c, [36, 27, 50, 18, 64, 27], "#2a8a7a");
      break;
    }
    case "mosquee_terre": {                           // mosquée de terre du Sahel : contreforts, pieux de bois
      rect(c, 10, 52, 80, 42, "#b07a4a");
      for (const x of [12, 30, 48, 66, 84]) { rect(c, x - 3, 34, 8, 60, "#c08a58"); poly(c, [x - 3, 34, x + 1, 26, x + 5, 34], "#c08a58"); ell(c, x + 1, 25, 1.6, 1.6, "#e8dcc0"); }
      for (let y = 44; y < 92; y += 10) for (let x = 14; x < 90; x += 9) trait(c, x, y, x + 4, y, 1.2, "#6a4a2a");
      rect(c, 44, 76, 12, 18, "#3a2a1a");
      break;
    }
    case "immeuble": {
      const h = 34 + r(3) * 18; rect(c, 24, 94 - h, 52, h, ["#a8563a", "#c8b89a", "#9a968c"][v % 3]);
      for (let y = 94 - h + 5; y < 86; y += 9) for (let x = 29; x < 72; x += 10) rect(c, x, y, 5, 6, "#2a3a4a");
      rect(c, 45, 84, 10, 10, "#2a2a2a");
      break;
    }
    case "edifice": {                                 // bâtiment officiel : colonnes, dôme
      rect(c, 8, 58, 84, 36, "#d8d2c2"); for (let k = 0; k < 8; k++) rect(c, 12 + k * 10, 62, 4, 30, "#ece6d6");
      poly(c, [6, 60, 50, 46, 94, 60], "#c8c2b2"); c.beginPath(); c.ellipse(50, 46, 14, 16, 0, Math.PI, 0); c.fillStyle = "#5a7a7a"; c.fill();
      trait(c, 50, 30, 50, 22, 1, BOIS); poly(c, [50, 22, 60, 24, 50, 27], "#b3261e");
      break;
    }
    default: break;
  }
}
function toitChinois(c, x, y, demi, h, col) {         // toit de tuiles aux coins relevés (Chine)
  c.beginPath(); c.moveTo(x - demi - 8, y - 4); c.quadraticCurveTo(x - demi - 2, y, x - demi + 4, y - 2);
  c.lineTo(x - demi * 0.55, y - h); c.lineTo(x + demi * 0.55, y - h); c.lineTo(x + demi - 4, y - 2);
  c.quadraticCurveTo(x + demi + 2, y, x + demi + 8, y - 4); c.lineTo(x + demi + 2, y + 1); c.lineTo(x - demi - 2, y + 1); c.closePath();
  c.fillStyle = col; c.fill();
  trait(c, x - demi * 0.58, y - h, x + demi * 0.58, y - h, 1.6, fonce(col, 0.6));
  for (let k = -3; k <= 3; k++) trait(c, x + k * demi * 0.2, y - h + 1, x + k * demi * 0.3, y - 1, 0.5, fonce(col, 0.75));
}
function creneaux(c, x, w, n, col) { const pas = w / 7; for (let k = 0; k < 7; k++) if (k % 2 === 0) rect(c, x + k * pas, n - 5, pas, 5, col); }
function tug(c, x, y, s = 1) {                        // étendard mongol : trident, disque, queues de cheval
  poly(c, [x - 3 * s, y, x, y - 10 * s, x + 3 * s, y], OR); trait(c, x - 3 * s, y - 6 * s, x - 3 * s, y, 1.2 * s, OR); trait(c, x + 3 * s, y - 6 * s, x + 3 * s, y, 1.2 * s, OR);
  ell(c, x, y + 1.5 * s, 4.5 * s, 1.8 * s, "#5a3a1e");
  c.strokeStyle = "#f2ede2"; c.lineWidth = 2.4 * s;
  for (const d of [-3.5, -1.2, 1.2, 3.5]) { c.beginPath(); c.moveTo(x + d * s, y + 2 * s); c.quadraticCurveTo(x + d * 1.6 * s, y + 12 * s, x + d * 1.2 * s, y + 22 * s); c.stroke(); }
}

function rempart(c, type) {
  const mat = { palissade: "#7a5a3a", brique: "#8d8a82", terre: "#c9a671", pierre: "#9a958a", pierre_claire: "#cdbb96",
    bastion: "#a39e92", beton: "#9a968c" }[type] || "#9a958a";
  if (type === "palissade") { for (let x = 4; x < 96; x += 6) poly(c, [x, 94, x, 66, x + 3, 60, x + 6, 66, x + 6, 94], x % 12 ? mat : fonce(mat, 0.85)); return; }
  rect(c, 2, 66, 96, 28, mat); for (let x = 2; x < 98; x += 10) rect(c, x, 60, 6, 7, mat);
  for (let y = 70; y < 94; y += 6) trait(c, 2, y, 98, y, 0.4, "rgba(40,35,30,.3)");
  if (type === "brique") { rect(c, 40, 52, 20, 14, "#b3322a"); toitChinois(c, 50, 53, 14, 6, "#3f4650"); }
}

function ruine(c, st) {
  const mat = { steppe: "#5a4a3a", chine: "#8d8a82", islam: "#c9a671", antique: "#d8d0bc", amerique: "#b8a27a", sahel: "#b07a4a",
    moderne: "#8a8478" }[st.nom] || "#9a958a";
  poly(c, [10, 94, 12, 62, 20, 56, 24, 70, 30, 66, 32, 94], mat);
  poly(c, [60, 94, 62, 50, 70, 44, 72, 60, 80, 58, 82, 94], mat);
  poly(c, [34, 94, 40, 84, 50, 88, 58, 82, 62, 94], fonce(mat, 0.8));
  for (let k = 0; k < 10; k++) ell(c, 14 + k * 7.5, 92 - (k % 3) * 2, 3 + (k % 2) * 2, 2.2, fonce(mat, 0.7 + (k % 3) * 0.08));
  ell(c, 70, 52, 4, 3, "#2a2420");
}

// ---------------------------------------------------------------- étendards (couleur de l'armée)
function etendard(c, type, col) {
  trait(c, 50, 95, 50, type === "tug" ? 30 : 12, 2.2, BOIS);
  switch (type) {
    case "tug": tug(c, 50, 30, 1.3); break;
    case "banniere_chine": rect(c, 50, 14, 22, 40, col); c.strokeStyle = "#e8c34a"; c.lineWidth = 2; c.strokeRect(52, 16, 18, 36);
      for (let k = 0; k < 5; k++) poly(c, [72, 16 + k * 8, 76, 20 + k * 8, 72, 24 + k * 8], "#e8c34a"); break;
    case "banniere": rect(c, 50, 14, 26, 22, col); rect(c, 50, 22, 26, 4, "#f2eee2"); break;
    case "gonfanon": poly(c, [50, 14, 76, 14, 76, 30, 68, 26, 62, 34, 50, 30], col); rect(c, 61, 14, 4, 18, "#f2eee6"); break;
    case "corbeau": poly(c, [50, 14, 78, 22, 50, 32], "#efe4c8"); ell(c, 59, 22, 5, 2.6, NOIR); poly(c, [54, 21, 57, 16, 60, 21], NOIR); break;
    case "aigle": rect(c, 40, 28, 20, 18, col); for (let k = 0; k < 6; k++) trait(c, 41 + k * 3.6, 46, 41 + k * 3.6, 49, 0.8, OR); trait(c, 38, 28, 62, 28, 1.6, BOIS);
      poly(c, [38, 14, 50, 22, 62, 14, 56, 24, 50, 26, 44, 24], OR); ell(c, 50, 18, 2.6, 3, OR); break;
    case "drapeau": rect(c, 50, 14, 30, 20, col); rect(c, 60, 14, 10, 20, "#f2eee2"); break;
    case "plumes": for (let k = 0; k < 7; k++) { const a = Math.PI * (1.1 + 0.8 * k / 6); ell(c, 50 + Math.cos(a) * 9, 18 + Math.sin(a) * 9, 2.2, 7, ["#2a9a5a", "#c0262a", "#e8c34a"][k % 3], a + Math.PI / 2); } ell(c, 50, 18, 4, 4, OR); break;
    default: rect(c, 50, 14, 26, 18, col); break;
  }
}

// ---------------------------------------------------------------- bateaux
function bateau(c, type, col) {
  const coque = type === "vapeur" ? "#2a2a2a" : "#6a4422";
  switch (type) {
    case "jonque":                                  // jonque : voiles lattées en éventail, poupe haute
      poly(c, [10, 76, 90, 70, 84, 90, 20, 90], coque); poly(c, [74, 70, 92, 62, 90, 72], coque);
      for (const [x, h] of [[38, 44], [60, 36]]) { trait(c, x, 72, x, 72 - h, 1.6, BOIS);
        poly(c, [x, 72 - h, x + 16, 72 - h + 4, x + 18, 68, x, 68], "#b8642a"); for (let k = 1; k < 5; k++) trait(c, x, 72 - h + k * h / 5, x + 17, 72 - h + 4 + k * (h - 6) / 5, 0.7, "#6a3a1a"); }
      break;
    case "galere": case "boutre": case "pirogue": {
      poly(c, [8, 74, 92, 74, 82, 88, 18, 88], coque); if (type === "pirogue") break;
      if (type === "galere") for (let k = 0; k < 8; k++) trait(c, 24 + k * 7, 82, 20 + k * 7, 94, 1, BOIS);
      trait(c, 50, 74, 50, 30, 1.8, BOIS); poly(c, [28, 36, 70, 36, 66, 66, 32, 66], type === "boutre" ? "#efe7d4" : col);
      break;
    }
    case "drakkar": poly(c, [10, 78, 90, 78, 80, 90, 20, 90], coque); poly(c, [10, 78, 4, 62, 14, 78], coque); poly(c, [90, 78, 96, 62, 86, 78], coque);
      for (let k = 0; k < 7; k++) ell(c, 22 + k * 9.5, 77, 4, 4, ["#b3261e", "#e8c34a"][k % 2]);
      trait(c, 50, 78, 50, 34, 1.8, BOIS); rect(c, 32, 36, 36, 30, "#efe4c8"); for (let k = 0; k < 4; k++) rect(c, 32 + k * 9, 36, 4.5, 30, "#b3261e"); break;
    case "cogue": poly(c, [10, 72, 90, 72, 82, 90, 18, 90], coque); rect(c, 74, 62, 14, 10, coque);
      trait(c, 48, 72, 48, 24, 2, BOIS); poly(c, [30, 28, 66, 28, 68, 64, 28, 64], "#efe7d4"); rect(c, 44, 28, 8, 36, col); break;
    case "galion": poly(c, [6, 70, 94, 70, 84, 92, 16, 92], coque); rect(c, 70, 56, 22, 14, coque); rect(c, 6, 60, 16, 10, coque);
      for (let k = 0; k < 6; k++) rect(c, 24 + k * 8, 76, 4, 3, NOIR);
      for (const [x, h] of [[34, 50], [56, 58]]) { trait(c, x, 70, x, 70 - h, 1.8, BOIS); for (let k = 0; k < 2; k++) poly(c, [x - 12, 74 - h + k * 22, x + 12, 74 - h + k * 22, x + 14, 90 - h + k * 22, x - 14, 90 - h + k * 22], "#efe7d4"); }
      trait(c, 56, 12, 56, 6, 1, BOIS); poly(c, [56, 6, 66, 8, 56, 10], col); break;
    case "vapeur": poly(c, [6, 72, 94, 72, 86, 90, 14, 90], coque); rect(c, 26, 60, 46, 12, "#e8e4da"); rect(c, 44, 40, 9, 20, "#2a2a2a"); rect(c, 44, 44, 9, 3, "#b3261e"); break;
    default: break;
  }
}

// ---------------------------------------------------------------- objets et nature
function objet(c, nom, st, v, col) {
  switch (nom) {
    case "catafalque":                              // estrade drapée (feutre blanc des steppes, drap sombre ailleurs)
      rect(c, 14, 76, 72, 18, "#5a3a22"); poly(c, [10, 64, 90, 64, 86, 86, 14, 86], st.nom === "steppe" ? "#f2ede2" : "#3a2a4a");
      ell(c, 50, 62, 30, 6, st.nom === "steppe" ? "#e8e0cc" : "#4a3a5a"); trait(c, 12, 68, 88, 68, 2, OR); break;
    case "brasero": trait(c, 40, 94, 50, 74, 1.6, NOIR); trait(c, 60, 94, 50, 74, 1.6, NOIR); c.beginPath(); c.ellipse(50, 72, 12, 5, 0, 0, Math.PI); c.fillStyle = "#4a3a2a"; c.fill(); break;
    case "coffre": rect(c, 22, 66, 56, 28, "#6a4422"); c.beginPath(); c.ellipse(50, 66, 28, 10, 0, Math.PI, 0); c.fillStyle = "#7a5030"; c.fill();
      for (const x of [26, 48, 70]) rect(c, x, 58, 4, 36, OR); for (let k = 0; k < 8; k++) ell(c, 32 + k * 5, 58 - (k % 3) * 2, 3, 2, "#f0c83a"); break;
    case "ballot": ell(c, 50, 78, 22, 14, "#b8955a"); trait(c, 30, 72, 70, 84, 1.4, "#6a4a2a"); trait(c, 34, 88, 68, 66, 1.4, "#6a4a2a"); break;
    case "echafaudage": for (const x of [20, 50, 80]) trait(c, x, 94, x, 20, 2.2, BOIS); for (const y of [40, 64, 86]) trait(c, 16, y, 84, y, 2, BOIS);
      trait(c, 20, 86, 50, 40, 1.2, BOIS); trait(c, 50, 64, 80, 20, 1.2, BOIS); rect(c, 26, 74, 20, 20, "#b8a27a"); break;
    case "table": rect(c, 20, 68, 60, 6, "#5a3a22"); rect(c, 24, 74, 4, 20, "#5a3a22"); rect(c, 72, 74, 4, 20, "#5a3a22"); poly(c, [36, 66, 64, 66, 62, 62, 38, 62], "#efe4c8"); break;
    case "malade": ell(c, 50, 88, 34, 7, "#8a7a62"); ell(c, 20, 84, 7, 6, st.peau); rect(c, 12, 88, 14, 4, "#d8d0bc"); break;
    case "insigne": {                               // la marque du pouvoir propre à la culture
      if (st.nom === "steppe") { trait(c, 50, 94, 50, 34, 2.2, BOIS); tug(c, 50, 34, 1.5); }
      else if (st.nom === "antique") { for (let k = 0; k < 14; k++) { const a = Math.PI * (0.15 + k * 0.13); ell(c, 50 + Math.cos(a) * 24, 60 - Math.sin(a) * 18, 6, 3, "#4a7a2a", -a); } }
      else if (st.nom === "chine") { rect(c, 34, 62, 32, 24, "#6aa87a"); poly(c, [38, 62, 44, 46, 56, 46, 62, 62], "#4a8a5a"); rect(c, 30, 84, 40, 6, OR); }
      else { poly(c, [24, 80, 24, 50, 37, 64, 50, 40, 63, 64, 76, 50, 76, 80], OR); rect(c, 22, 78, 56, 8, OR); ell(c, 50, 66, 5, 5, "#c0262a"); ell(c, 34, 72, 3, 3, "#2a6aa8"); ell(c, 66, 72, 3, 3, "#2a6aa8"); }
      break;
    }
    case "trone": {                                 // siège du pouvoir selon la culture
      const t = st.trone;
      if (t === "feutre") { poly(c, [10, 94, 18, 78, 82, 78, 90, 94], "#f2ede2"); trait(c, 14, 86, 86, 86, 1.6, "#c8b89a"); for (const x of [12, 88]) ell(c, x, 90, 3, 3, "#d8ccb0"); }
      else if (t === "trone_chine") { rect(c, 18, 56, 64, 38, "#b3322a"); rect(c, 14, 50, 72, 8, OR); rect(c, 26, 70, 48, 8, OR); poly(c, [10, 52, 20, 44, 80, 44, 90, 52], OR); }
      else if (t === "trone_coussin") { rect(c, 14, 78, 72, 16, "#8a2a2a"); ell(c, 50, 76, 34, 6, "#c0482a"); ell(c, 22, 70, 8, 10, "#2a6a5a"); ell(c, 78, 70, 8, 10, "#2a6a5a"); }
      else if (t === "chaise_curule") { trait(c, 30, 94, 70, 70, 2.6, "#e8e0cc"); trait(c, 70, 94, 30, 70, 2.6, "#e8e0cc"); rect(c, 26, 68, 48, 5, "#6a1f5a"); }
      else if (t === "trone_bois") { rect(c, 26, 50, 48, 44, "#6a4a2a"); rect(c, 22, 70, 56, 8, "#5a3a1e"); ell(c, 26, 48, 4, 4, "#5a3a1e"); ell(c, 74, 48, 4, 4, "#5a3a1e"); }
      else if (t === "trone_natte") { rect(c, 18, 82, 64, 12, "#c9a65a"); rect(c, 28, 56, 44, 28, "#2a8a7a"); for (let k = 0; k < 5; k++) ell(c, 32 + k * 9, 54, 2.5, 7, ["#2a9a5a", "#c0262a"][k % 2]); }
      else if (t === "tribune") { rect(c, 20, 62, 60, 32, "#5a3a22"); rect(c, 16, 58, 68, 6, "#4a2e1a"); }
      else { rect(c, 26, 40, 48, 54, "#8a1a2a"); rect(c, 22, 70, 56, 10, OR); poly(c, [26, 40, 50, 26, 74, 40], OR); rect(c, 30, 44, 40, 24, "#b3263a"); }
      break;
    }
    default: break;
  }
}
function nature(c, nom, v) {
  const r = (a) => ((Math.sin(v * 91.7 + a * 47.3) * 9731.17) % 1 + 1) % 1;
  switch (nom) {
    case "touffe": for (let k = 0; k < 9; k++) { const x = 30 + k * 5 + r(k) * 4; c.strokeStyle = k % 2 ? "#8a8a3a" : "#a8a24a"; c.lineWidth = 2.4;
      c.beginPath(); c.moveTo(x, 95); c.quadraticCurveTo(x + (r(k + 9) - 0.5) * 18, 80, x + (r(k + 3) - 0.5) * 26, 62 + r(k + 5) * 16); c.stroke(); } break;
    case "rocher": poly(c, [18, 94, 22, 74, 36, 62, 56, 60, 72, 70, 82, 94], ["#8a8274", "#9a8a72", "#7a7468"][v % 3]); poly(c, [36, 62, 56, 60, 60, 74, 40, 78], "#a89e8c"); break;
    case "arbre": rect(c, 47, 66, 6, 28, "#5a3e26"); ell(c, 50, 50, 22, 20, ["#4a6a2a", "#5a7a32", "#3f5f2a"][v % 3]); ell(c, 40, 56, 12, 11, "#557a30"); ell(c, 60, 44, 11, 10, "#6a8a3a"); break;
    case "sapin": case "sapin_neige": rect(c, 47, 80, 6, 14, "#4a3020");
      for (let k = 0; k < 3; k++) poly(c, [26 + k * 5, 84 - k * 18, 50, 56 - k * 18, 74 - k * 5, 84 - k * 18], "#2f4f2a");
      if (nom === "sapin_neige") for (let k = 0; k < 3; k++) poly(c, [38 + k * 4, 64 - k * 18, 50, 56 - k * 18, 62 - k * 4, 64 - k * 18], "#f2f6f8"); break;
    case "palmier": c.strokeStyle = "#7a5a32"; c.lineWidth = 5; c.beginPath(); c.moveTo(52, 95); c.quadraticCurveTo(44, 60, 50, 30); c.stroke();
      for (let k = 0; k < 6; k++) { const a = -Math.PI * (0.05 + k * 0.18); c.strokeStyle = "#3f7a2a"; c.lineWidth = 3.4; c.beginPath(); c.moveTo(50, 30); c.quadraticCurveTo(50 + Math.cos(a) * 18, 22 + Math.sin(a) * 18, 50 + Math.cos(a) * 30, 34 + Math.sin(a) * 10); c.stroke(); } break;
    case "montagne": poly(c, [4, 94, 38, 22, 54, 46, 66, 34, 96, 94], "#7a7468"); poly(c, [30, 38, 38, 22, 46, 38, 40, 34], "#f2f6f8"); poly(c, [62, 40, 66, 34, 72, 44], "#f2f6f8"); break;
    case "roseau": for (let k = 0; k < 7; k++) { trait(c, 34 + k * 5, 95, 32 + k * 5 + r(k) * 6, 50 + r(k + 1) * 20, 1.6, "#7a8a3a"); ell(c, 32 + k * 5 + r(k) * 6, 52 + r(k + 1) * 20, 1.6, 5, "#6a4a2a"); } break;
    case "dune": c.beginPath(); c.moveTo(2, 95); c.quadraticCurveTo(40, 60, 98, 95); c.fillStyle = "#d8b47a"; c.fill(); break;
    default: break;
  }
}

// ---------------------------------------------------------------- point d'entrée
// figure(culture, nom, v, an, couleur) → image (canvas) de la figurine, faite une seule fois
export function figure(culture, nom, v = 0, an = 1200, col = null) {
  const cle = `${culture}|${nom}|${v}|${an}|${col}`;
  if (CACHE.has(cle)) return CACHE.get(cle);
  const st = { ...(STYLE[culture] || STYLE.europe_medievale), nom: culture in STYLE ? culture : "europe_medievale" };
  if (st.nom === "europe_moderne" && an < 1790) { st.chapeau = st.chapeau_pied = "tricorne"; st.jambes = "#e8e4da"; }
  if (st.nom === "moderne" && an < 1914) { st.chapeau = st.chapeau_pied = "casquette"; st.habits = ["#2a3f7a", "#5a5f3a", "#4a5a6a"]; }
  const habit = st.habits[v % st.habits.length];
  const [k, c] = toile();
  try {
    switch (nom) {
      case "cavalier": case "chef_cavalier":
        if (st.a_pied && nom === "cavalier") { humain(c, st, { habit, chapeau: st.chapeau_pied, arme: st.arme_pied, pose: "debout" }); break; }
        cavalier(c, st, nom === "chef_cavalier"
          ? { v: 3, habit: st.chef.habit, bord: st.chef.bord, chapeau: st.chef.chapeau, arme: st.nom === "steppe" ? "arc" : "sabre", ceinture: OR }
          : { v, habit, chapeau: st.chapeau, arme: st.arme, bouclier: st.bouclier, carquois: st.arme === "arc" });
        break;
      case "fantassin":
        humain(c, st, { habit, chapeau: st.chapeau_pied, arme: st.arme_pied, bouclier: st.arme_pied === "arc" ? null : st.bouclier,
                        robe: st.robe, carquois: st.arme_pied === "arc", barbe: st.nom === "viking" ? "#a8743a" : null });
        break;
      case "personne": case "insurge": case "agenouille": {
        const civ = st.civil || {}, h = ["#8a6a4a", "#6a5a4a", ...st.habits][v % (st.habits.length + 2)];
        humain(c, st, { habit: h, chapeau: civ.chapeau, robe: st.robe || st.nom === "chine" || st.nom === "islam",
                        pose: nom === "agenouille" ? "agenouille" : nom === "insurge" ? "bras_leve" : "debout",
                        arme: nom === "insurge" ? (v % 2 ? "torche" : "fourche") : null });
        break;
      }
      case "chef": case "chef_agenouille":
        humain(c, st, { habit: st.chef.habit, bord: st.chef.bord, chapeau: st.chef.chapeau, robe: true, ceinture: OR,
                        cape: ["europe_medievale", "europe_moderne", "viking", "antique"].includes(st.nom) ? (st.nom === "europe_medievale" ? "#f2eee6" : fonce(st.chef.habit, 0.8)) : null,
                        pose: nom === "chef_agenouille" ? "agenouille" : "debout", barbe: ["steppe", "viking", "islam", "europe_medievale"].includes(st.nom) ? "#2a2018" : null });
        break;
      case "enfant": c.save(); c.translate(50, BASE); c.scale(0.68, 0.68); c.translate(-50, -BASE);
        humain(c, st, { habit, chapeau: st.nom === "steppe" ? "fourrure" : null, robe: st.robe }); c.restore(); break;
      case "bebe": ell(c, 50, 84, 20, 10, st.nom === "steppe" ? "#efe6d2" : "#e8e0cc"); trait(c, 34, 84, 62, 84, 1.4, "#c0482a");
        ell(c, 30, 80, 8, 7.5, st.peau); ell(c, 27, 79, 0.9, 0.9, "#1d1712"); break;
      case "cheval": cheval(c, CHEVAUX[v % CHEVAUX.length], { poney: st.poney, selle: st.poney ? "#8a2a1a" : null }); break;
      case "tente": batiment(c, st.tente, st, v); break;
      case "grande_tente": batiment(c, st.nom === "steppe" ? "grande_yourte" : st.tente === "pavillon" ? "pavillon" : st.tente, st, v); break;
      case "maison": batiment(c, st.maison, st, v); break;
      case "ville": batiment(c, st.ville, st, v); break;
      case "rempart": rempart(c, st.rempart); break;
      case "ruine": ruine(c, st); break;
      case "etendard": etendard(c, st.etendard, col || habit); break;
      case "bateau": bateau(c, st.bateau, col || habit); break;
      default:
        if (["touffe", "rocher", "arbre", "sapin", "sapin_neige", "palmier", "montagne", "roseau", "dune"].includes(nom)) nature(c, nom, v);
        else objet(c, nom, st, v, col);
    }
  } catch (e) { /* une figurine ratée reste vide : jamais de plantage du rendu */ }
  const out = finir(k);
  CACHE.set(cle, out);
  return out;
}

// Ce que chaque culture montre (pour les tests et le journal) : bâtiment, tente, étendard, coiffure.
export function signalement(culture) {
  const st = STYLE[culture]; return st ? { ville: st.ville, maison: st.maison, tente: st.tente, etendard: st.etendard, chapeau: st.chapeau, arme: st.arme } : null;
}
