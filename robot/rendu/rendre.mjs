// Enregistre une vidéo « 100 % fabriquée » : ouvre page.html dans Chromium sans écran, dessine chaque image (rendre(t))
// et l'envoie à ffmpeg. 30 images par seconde, 1080 × 1920, H.264 de haute qualité. Le son est ajouté ensuite (Python).
//   node robot/rendu/rendre.mjs storyboard.json sortie.mp4 [--debut 0] [--fin 10] [--ips 30] [--processus 2]
//   node robot/rendu/rendre.mjs storyboard.json dossier --boites 1.2,5.8,…   (12/12) boîtes des textes (boites.json)
//   node robot/rendu/rendre.mjs storyboard.json dossier --images 1.2,5.8,…   (28/11) quelques IMAGES FIXES seulement (img00.jpg…),
//   en quelques secondes : l'IA contrôle la 3D AVANT le rendu complet (avant : vidéo entière redessinée à chaque défaut vu)
// Plusieurs morceaux de la vidéo peuvent être dessinés en même temps (--processus, un par paire de cœurs), puis recollés.
import { createRequire } from "node:module";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const { chromium } = createRequire(import.meta.url)("playwright");   // installé à part (npm), pas dans le dépôt
const ICI = path.dirname(fileURLToPath(import.meta.url)), RACINE = path.resolve(ICI, "../..");
const args = process.argv.slice(2), opt = n => { const i = args.indexOf("--" + n); return i >= 0 ? args[i + 1] : null; };
const [fichierSb, sortie] = args.filter((a, i) => !a.startsWith("--") && !(i && args[i - 1].startsWith("--")));
const sb = JSON.parse(fs.readFileSync(fichierSb, "utf8"));
const IPS = +(opt("ips") || sb.ips || 30), DEBUT = +(opt("debut") || 0), FIN = +(opt("fin") || sb.duree);
const PROC = Math.max(1, +(opt("processus") || Math.max(1, Math.floor(os.cpus().length / 2))));

// petit serveur local : le navigateur refuse de lire les fichiers (cartes, polices) directement sur le disque
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".geojson": "application/json",
  ".ttf": "font/ttf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml" };
// tuiles satellite de la NASA (GIBS, domaine public) : téléchargées une fois, gardées en cache sur le disque
const CACHE_TUILES = path.join(process.env.ROBOT_CACHE || path.join(os.homedir(), ".cache", "buzz-insolite"), "tuiles");
async function servirTuile(url, r) {
  const m = url.match(/^\/tuile\/(BlueMarble_NextGeneration|VIIRS_Black_Marble)\/(\d+)\/(\d+)\/(\d+)\.(jpeg|png)$/);
  if (!m) { r.writeHead(404); return r.end(); }
  const [, couche, z, y, x, ext] = m, fichier = path.join(CACHE_TUILES, couche, z, y, `${x}.${ext}`);
  try {
    if (!fs.existsSync(fichier)) {
      const date = couche === "VIIRS_Black_Marble" ? "2016-01-01/" : "";
      const src = `https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${couche}/default/${date}GoogleMapsCompatible_Level8/${z}/${y}/${x}.${ext}`;
      let rep = null;
      for (let essai = 0; essai < 3 && !(rep && rep.ok); essai++) {
        rep = await fetch(src, { headers: { "User-Agent": "buzz-insolite-robot" } }).catch(() => null);
        if (!(rep && rep.ok)) await new Promise(ok => setTimeout(ok, 800 * (essai + 1)));
      }
      if (!rep || !rep.ok) { r.writeHead(404); return r.end(); }
      fs.mkdirSync(path.dirname(fichier), { recursive: true });
      fs.writeFileSync(fichier, Buffer.from(await rep.arrayBuffer()));
    }
    r.writeHead(200, { "Content-Type": ext === "png" ? "image/png" : "image/jpeg" }); fs.createReadStream(fichier).pipe(r);
  } catch { r.writeHead(404); r.end(); }
}
const serveur = http.createServer((q, r) => {
  if (q.url.startsWith("/tuile/")) return servirTuile(q.url, r);
  const p = path.join(RACINE, decodeURIComponent(q.url.split("?")[0]));
  if (!p.startsWith(RACINE) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "Content-Type": TYPES[path.extname(p)] || "application/octet-stream" }); fs.createReadStream(p).pipe(r);
});
await new Promise(ok => serveur.listen(0, "127.0.0.1", ok));
const ADRESSE = `http://127.0.0.1:${serveur.address().port}/robot/rendu/page.html`;
// les fichiers du storyboard (photos…) sont servis par le même serveur s'ils sont dans le dépôt, sinon copiés à côté
for (const sc of sb.scenes) if (sc.fichier && path.isAbsolute(sc.fichier)) {
  const dest = path.join(RACINE, "robot/rendu/.medias", path.basename(sc.fichier));
  fs.mkdirSync(path.dirname(dest), { recursive: true }); fs.copyFileSync(sc.fichier, dest); sc.fichier = "./.medias/" + path.basename(sc.fichier);
}

const navigateur = await chromium.launch({
  executablePath: process.env.CHROME || undefined,
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--disable-gpu-vsync", "--font-render-hinting=none"],
});

// (12/12) une image-clé aussi au DÉBUT DE CHAQUE PHRASE (sb.coupes_images, temps absolu) : la vidéo est rangée en un morceau
// par phrase, et une phrase corrigée est redessinée seule (robot/morceaux.py)
const CLES = premiere => [`eq(mod(n+${premiere},${IPS}),0)`, ...(sb.coupes_images || []).map(c => `eq(n+${premiere},${c})`)].join("+");
async function morceau(n, a, b, fichier) {   // dessine les images de a à b (secondes) dans `fichier`
  const page = await navigateur.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const erreurs = [];
  page.on("pageerror", e => erreurs.push(e.message));
  page.on("console", m => { if (m.type() === "error") erreurs.push(m.text()); });
  await page.goto(ADRESSE);
  await page.waitForFunction(() => typeof window.charger === "function", null, { timeout: 60000 }).catch(() => {});
  if (erreurs.length) throw new Error("page de rendu : " + erreurs.join(" | "));
  await page.evaluate(s => window.charger(s), sb);
  const cdp = await page.context().newCDPSession(page);
  const premiere = Math.round(a * IPS), derniere = Math.round(b * IPS);
  // (28/11) une image-clé à CHAQUE seconde entière de la vidéo (temps absolu) : un passage corrigé peut être redessiné seul
  // et recollé à sa place sans réencoder le reste (realisateur.rendre_partiel)
  const ff = spawn("ffmpeg", ["-v", "error", "-y", "-f", "image2pipe", "-framerate", String(IPS), "-c:v", "mjpeg", "-i", "-",
    "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", String(IPS),
    "-force_key_frames", `expr:${CLES(premiere)}`, "-movflags", "+faststart", fichier],
    { stdio: ["pipe", "inherit", "inherit"] });
  for (let i = premiere; i < derniere; i++) {
    await page.evaluate(t => window.rendre(t), i / IPS);
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 94, optimizeForSpeed: true });
    if (!ff.stdin.write(Buffer.from(data, "base64"))) await new Promise(ok => ff.stdin.once("drain", ok));
    if (n === 0 && (i - premiere) % (IPS * 5) === 0) console.log(`rendu : ${Math.round(100 * (i - premiere) / (derniere - premiere))} %`);
  }
  if (erreurs.length) throw new Error("page de rendu : " + erreurs.join(" | "));
  ff.stdin.end();
  await new Promise((ok, ko) => ff.on("close", c => (c ? ko(new Error("ffmpeg : code " + c)) : ok())));
  await page.close();
}

async function imagesFixes(temps, dossier) {   // une image (540 × 960) à chaque instant demandé, pour le contrôle de l'IA
  fs.mkdirSync(dossier, { recursive: true });
  const page = await navigateur.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  const erreurs = [];
  page.on("pageerror", e => erreurs.push(e.message));
  await page.goto(ADRESSE);
  await page.waitForFunction(() => typeof window.charger === "function", null, { timeout: 60000 }).catch(() => {});
  await page.evaluate(s => window.charger(s), sb);
  const cdp = await page.context().newCDPSession(page);
  for (const [k, t] of temps.entries()) {
    await page.evaluate(x => window.rendre(x), Math.round(t * IPS) / IPS);
    if (process.env.DEBUG_RENDU) console.log(t, await page.evaluate(() => JSON.stringify(globalThis.__plongee || null)));
    const { data } = await cdp.send("Page.captureScreenshot", { format: "jpeg", quality: 80,
      clip: { x: 0, y: 0, width: 1080, height: 1920, scale: 0.5 } });
    fs.writeFileSync(path.join(dossier, `img${String(k).padStart(2, "0")}.jpg`), Buffer.from(data, "base64"));
  }
  if (erreurs.length) throw new Error("page de rendu : " + erreurs.join(" | "));
  await page.close();
}

// (12/12, recherche d'outils) BOÎTES DES TEXTES à chaque instant demandé, sans IA : chaque texte écrit dans la page (DOM) et
// chaque texte dessiné sur un canvas (fillText / strokeText, avec sa transformation) est relevé, pour repérer deux textes qui
// se chevauchent ou un texte qui sort de l'écran. Sortie : boites.json dans le dossier.
const ESPION = () => {
  window.__textes = [];
  for (const nom of ["fillText", "strokeText"]) {
    const orig = CanvasRenderingContext2D.prototype[nom];
    CanvasRenderingContext2D.prototype[nom] = function (txt, x, y, ...r) {
      try {
        const s = String(txt).trim();
        if (s.length >= 2 && this.globalAlpha > 0.3 && this.canvas.isConnected) {
          const m = this.measureText(s), T = this.getTransform(), c = this.canvas.getBoundingClientRect();
          const kx = c.width / this.canvas.width, ky = c.height / this.canvas.height;
          const al = this.textAlign, w = m.width, x0 = al === "center" ? x - w / 2 : (al === "right" || al === "end") ? x - w : x;
          const pts = [[x0, y - m.actualBoundingBoxAscent], [x0 + w, y + m.actualBoundingBoxDescent]].map(([a, b]) =>
            [c.left + (T.a * a + T.c * b + T.e) * kx, c.top + (T.b * a + T.d * b + T.f) * ky]);
          const op = parseFloat(getComputedStyle(this.canvas).opacity || "1");
          if (op > 0.3) window.__textes.push({ t: s, x1: Math.min(pts[0][0], pts[1][0]), y1: Math.min(pts[0][1], pts[1][1]),
            x2: Math.max(pts[0][0], pts[1][0]), y2: Math.max(pts[0][1], pts[1][1]), o: "canvas",
            ...(this.canvas.dataset.planche ? { p: 1 } : {}) });
        }
      } catch (e) {}
      return orig.call(this, txt, x, y, ...r);
    };
  }
};
const LIRE_DOM = () => {
  const out = [];
  const opacite = el => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const st = getComputedStyle(e);
    if (st.display === "none" || st.visibility === "hidden") return 0; o *= parseFloat(st.opacity || "1"); } return o; };
  const marche = document.createTreeWalker(document.getElementById("video") || document.body, NodeFilter.SHOW_TEXT);
  const vus = new Set();
  for (let n = marche.nextNode(); n; n = marche.nextNode()) {
    const s = n.textContent.trim(), el = n.parentElement;
    if (s.length < 2 || !el || vus.has(el)) continue;
    vus.add(el);
    if (opacite(el) <= 0.3) continue;
    const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect();
    if (b.width < 2 || b.height < 2) continue;
    const bloc = (el.closest("#calque > [id], #scenes > *") || el).id || "scene";
    out.push({ t: s.slice(0, 80), x1: b.left, y1: b.top, x2: b.right, y2: b.bottom, o: el.id || String(el.className || el.tagName), bloc });
  }
  return out;
};
async function boitesTextes(temps, dossier) {
  fs.mkdirSync(dossier, { recursive: true });
  const page = await navigateur.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.addInitScript(ESPION);
  await page.goto(ADRESSE);
  await page.waitForFunction(() => typeof window.charger === "function", null, { timeout: 60000 }).catch(() => {});
  await page.evaluate(s => window.charger(s), sb);
  const res = [];
  for (const t of temps) {
    await page.evaluate(() => { window.__textes = []; });
    await page.evaluate(x => window.rendre(x), Math.round(t * IPS) / IPS);
    const canvas = await page.evaluate(() => window.__textes);
    const dom = await page.evaluate(LIRE_DOM);
    res.push({ t, boites: dom.concat(canvas) });
  }
  fs.writeFileSync(path.join(dossier, "boites.json"), JSON.stringify(res));
  await page.close();
}

const debutCalcul = Date.now();
try {
  if (opt("boites") !== null) {
    await boitesTextes(opt("boites").split(",").filter(Boolean).map(Number), sortie);
    console.log(`boîtes des textes relevées en ${Math.round((Date.now() - debutCalcul) / 1000)} s : ${sortie}`);
  } else if (opt("images") !== null) {
    await imagesFixes(opt("images").split(",").filter(Boolean).map(Number), sortie);
    console.log(`images fixes terminées en ${Math.round((Date.now() - debutCalcul) / 1000)} s : ${sortie}`);
  } else {
  const duree = FIN - DEBUT, n = Math.min(PROC, Math.max(1, Math.floor(duree / 4)));
  if (n === 1) await morceau(0, DEBUT, FIN, sortie);
  else {
    const dossier = fs.mkdtempSync(path.join(os.tmpdir(), "rendu-")), parts = [];
    await Promise.all(Array.from({ length: n }, (_, k) => {
      const a = DEBUT + duree * k / n, b = DEBUT + duree * (k + 1) / n, f = path.join(dossier, `part${k}.mp4`); parts.push(f);
      return morceau(k, Math.round(a * IPS) / IPS, Math.round(b * IPS) / IPS, f);
    }));
    fs.writeFileSync(path.join(dossier, "liste.txt"), parts.map(p => `file '${p}'`).join("\n"));
    const r = spawnSync("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", path.join(dossier, "liste.txt"), "-c", "copy", "-movflags", "+faststart", sortie]);
    if (r.status) throw new Error("recollage : " + r.stderr);
    fs.rmSync(dossier, { recursive: true, force: true });
  }
  console.log(`rendu terminé en ${Math.round((Date.now() - debutCalcul) / 1000)} s : ${sortie}`);
  }
} finally {
  await navigateur.close(); serveur.close();
}
