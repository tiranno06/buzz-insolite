// EMOJIS EN 3D (12/12, recherche d'outils) : Fluent Emoji de Microsoft (MIT), 256 × 256 px, dans emoji3d/.
// Tout emoji SEUL écrit sur un canvas (fillText) ou dans la page (classe .emoji) est remplacé par son image 3D, si elle
// existe ; sinon la police Noto reste. Les images sont TOUTES chargées avant la 1re image (`prechargerEmojis`) : le dessin
// reste une fonction du temps seulement (rendu en morceaux identique).
const IMAGES = new Map();
let INDEX = null;
const EST_EMOJI = /^(?:\p{Extended_Pictographic}|\p{Regional_Indicator}|[#*0-9]️?⃣)(?:️|‍|\p{Emoji_Modifier}|\p{Extended_Pictographic}|\p{Regional_Indicator})*$/u;

export const estEmoji = s => typeof s === "string" && s.length <= 16 && EST_EMOJI.test(s.trim());

function nomFichier(s) {
  const cp = [...s.trim()].map(c => c.codePointAt(0).toString(16));
  const essais = [cp.join("-"), cp.filter(c => c !== "fe0f").join("-"), cp.concat(["fe0f"]).join("-")];
  return essais.find(n => INDEX && INDEX.has(n)) || null;
}

export async function prechargerEmojis(textes) {
  if (!INDEX) {
    try { INDEX = new Set(await (await fetch("./emoji3d/index.json")).json()); } catch (e) { INDEX = new Set(); }
  }
  const tous = new Set();
  for (const t of textes) for (const m of String(t).matchAll(/(?:\p{Extended_Pictographic}|\p{Regional_Indicator}|[#*0-9]️?⃣)(?:️|‍\p{Extended_Pictographic}|\p{Emoji_Modifier}|\p{Regional_Indicator})*/gu)) tous.add(m[0]);
  await Promise.all([...tous].map(async e => {
    const n = nomFichier(e);
    if (!n || IMAGES.has(e)) return;
    const img = new Image(); img.src = `./emoji3d/${n}.webp`;
    try { await img.decode(); IMAGES.set(e, img); } catch (er) { /* pas d'image : la police reste */ }
  }));
}

export const imageEmoji = s => IMAGES.get(String(s || "").trim()) || null;

// (18/12, demande de l'auteur) EMOJIS ANIMÉS de Google (Noto Emoji Animation, Lottie, CC BY 4.0) : un emoji qui a son
// animation est dessiné image par image (lottie-web, goToAndStop à l'image exacte du temps t : le rendu reste une
// fonction du temps seulement). Sinon l'image 3D (Fluent), sinon la police.
const ANIMS = new Map();
let INDEX_ANIMS = null, TEMPS = 0;
export const tempsEmojis = t => { TEMPS = t; };
const cpAnime = s => [...s.trim()].map(c => c.codePointAt(0).toString(16)).join("_");

// (18/12, vidéo d'essai des Mongols : le 💔 de « querelles » se recollait en ❤️ pendant son animation) : emojis dont
// l'animation DIT AUTRE CHOSE que l'emoji (un cœur brisé qui guérit…) : toujours l'image fixe
export const ANIMATION_TROMPEUSE = new Set(["💔", "❤️‍🩹"]);

export async function prechargerAnimes(textes) {
  if (typeof lottie === "undefined") return;
  if (!INDEX_ANIMS) {
    try { INDEX_ANIMS = new Set(await (await fetch("./emoji_animes/index.json")).json()); } catch (e) { INDEX_ANIMS = new Set(); }
  }
  const tous = new Set();
  for (const t of textes) for (const m of String(t).matchAll(/(?:\p{Extended_Pictographic}|\p{Regional_Indicator})(?:️|‍\p{Extended_Pictographic}|\p{Emoji_Modifier})*/gu)) tous.add(m[0]);
  await Promise.all([...tous].map(async e => {
    if (ANIMATION_TROMPEUSE.has(e)) return;
    const cp = cpAnime(e), n = [cp, cp.replace(/_fe0f/g, ""), cp + "_fe0f"].find(x => INDEX_ANIMS.has(x));
    if (!n || ANIMS.has(e)) return;
    try {
      const data = await (await fetch(`./emoji_animes/${n}.json`)).json();
      const cv = document.createElement("canvas"); cv.width = cv.height = 256;
      const anim = lottie.loadAnimation({ renderer: "canvas", loop: false, autoplay: false, animationData: data,
        rendererSettings: { context: cv.getContext("2d"), clearCanvas: true, preserveAspectRatio: "xMidYMid meet" } });
      await new Promise(ok => { if (anim.isLoaded) ok(); else { anim.addEventListener("DOMLoaded", ok); setTimeout(ok, 3000); } });
      ANIMS.set(e, { anim, cv, fr: data.fr || 30, ip: data.ip || 0, op: data.op || 60, t: null });
    } catch (er) { /* animation illisible : l'image 3D reste */ }
  }));
}

// image de l'emoji animé à l'instant TEMPS (une seule fois par image, même s'il est dessiné plusieurs fois)
export function imageAnimee(s) {
  const a = ANIMS.get(String(s || "").trim());
  if (!a) return null;
  if (a.t !== TEMPS) {
    const n = a.op - a.ip, f = a.ip + ((TEMPS * a.fr) % n + n) % n;
    a.anim.goToAndStop(Math.min(a.op - 0.01, f), true);
    a.t = TEMPS;
  }
  return a.cv;
}
export const aDesAnimes = () => ANIMS.size > 0;

// fillText d'un emoji seul → son image 3D, à la même place et à la même taille que le dessin de la police
const original = CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText = function (txt, x, y, ...r) {
  const img = estEmoji(txt) ? (imageAnimee(txt) || imageEmoji(txt)) : null;
  if (!img) return original.call(this, txt, x, y, ...r);
  const px = parseFloat((this.font.match(/(\d+(?:\.\d+)?)px/) || [0, 40])[1]), s = px * 1.12;
  const al = this.textAlign, bl = this.textBaseline;
  const x0 = al === "center" ? x - s / 2 : (al === "right" || al === "end") ? x - s : x;
  const y0 = bl === "middle" ? y - s / 2 : (bl === "top" || bl === "hanging") ? y : bl === "bottom" ? y - s : y - s * 0.86;
  this.drawImage(img, x0, y0, s, s);
};

// emojis de la page (pictogramme géant, pastilles des fiches…) : une image à la place du caractère
const ANIMES_PAGE = [];
export function emojisDeLaPage(racine) {
  for (const e of racine.querySelectorAll(".emoji")) {
    const txt = (e.textContent || "").trim();
    if (ANIMS.has(txt) && !e.querySelector("canvas.e3d")) {   // (18/12) emoji animé dans la page : un petit canvas
      e.textContent = "";
      const c = document.createElement("canvas"); c.width = c.height = 256; c.className = "e3d";
      c.style.cssText = "width:1.12em;height:1.12em;display:inline-block;vertical-align:-0.18em";
      e.appendChild(c); ANIMES_PAGE.push([c, txt]);
      continue;
    }
    const img = imageEmoji(txt);
    if (!img || e.querySelector("img.e3d")) continue;
    e.textContent = "";
    const i = img.cloneNode(); i.className = "e3d"; i.alt = txt;
    i.style.cssText = "width:1.12em;height:1.12em;display:inline-block;vertical-align:-0.18em";
    e.appendChild(i);
  }
}

// à chaque image : les emojis animés de la page prennent l'image du temps t (seulement ceux qui sont visibles)
export function animerEmojisDeLaPage() {
  for (const [c, txt] of ANIMES_PAGE) {
    if (!c.offsetParent) continue;
    const src = imageAnimee(txt); if (!src) continue;
    const cx = c.getContext("2d"); cx.clearRect(0, 0, 256, 256); cx.drawImage(src, 0, 0);
  }
}
