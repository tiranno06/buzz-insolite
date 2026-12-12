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

// fillText d'un emoji seul → son image 3D, à la même place et à la même taille que le dessin de la police
const original = CanvasRenderingContext2D.prototype.fillText;
CanvasRenderingContext2D.prototype.fillText = function (txt, x, y, ...r) {
  const img = estEmoji(txt) ? imageEmoji(txt) : null;
  if (!img) return original.call(this, txt, x, y, ...r);
  const px = parseFloat((this.font.match(/(\d+(?:\.\d+)?)px/) || [0, 40])[1]), s = px * 1.12;
  const al = this.textAlign, bl = this.textBaseline;
  const x0 = al === "center" ? x - s / 2 : (al === "right" || al === "end") ? x - s : x;
  const y0 = bl === "middle" ? y - s / 2 : (bl === "top" || bl === "hanging") ? y : bl === "bottom" ? y - s : y - s * 0.86;
  this.drawImage(img, x0, y0, s, s);
};

// emojis de la page (pictogramme géant, pastilles des fiches…) : une image à la place du caractère
export function emojisDeLaPage(racine) {
  for (const e of racine.querySelectorAll(".emoji")) {
    const txt = (e.textContent || "").trim(), img = imageEmoji(txt);
    if (!img || e.querySelector("img.e3d")) continue;
    e.textContent = "";
    const i = img.cloneNode(); i.className = "e3d"; i.alt = txt;
    i.style.cssText = "width:1.12em;height:1.12em;display:inline-block;vertical-align:-0.18em";
    e.appendChild(i);
  }
}
