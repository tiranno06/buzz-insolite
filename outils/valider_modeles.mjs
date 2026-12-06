// Vérifie chaque modèle 3D (.glb / .gltf) de robot/rendu/modeles avec le validateur OFFICIEL du Khronos Group
// (gltf-validator, Apache 2.0), le même que celui des grands logiciels 3D (06/12, plan « tout intégrer », point B).
// Usage : node outils/valider_modeles.mjs  → une ligne JSON {modele, erreurs, avertissements, messages}
// Sortie 0 = aucun modèle en erreur. Le validateur est installé avec le moteur (npm install --prefix robot/rendu).
import { createRequire } from "module";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const ICI = path.dirname(fileURLToPath(import.meta.url));
const RENDU = path.join(ICI, "..", "robot", "rendu");
const require = createRequire(path.join(RENDU, "package.json"));
let validator;
try { validator = require("gltf-validator"); } catch { console.log(JSON.stringify({ absent: true })); process.exit(0); }

function fichiers(d) {
  return fs.readdirSync(d, { withFileTypes: true }).flatMap(e => {
    const p = path.join(d, e.name);
    return e.isDirectory() ? fichiers(p) : /\.(glb|gltf)$/i.test(e.name) ? [p] : [];
  });
}

let enErreur = 0;
for (const f of fichiers(path.join(RENDU, "modeles")).sort()) {
  const dossier = path.dirname(f);
  const rapport = await validator.validateBytes(new Uint8Array(fs.readFileSync(f)), {
    uri: path.basename(f), maxIssues: 50,
    // ressources externes (.bin, textures) lues à côté du modèle
    externalResourceFunction: (uri) => new Promise((ok, non) => {
      try { ok(new Uint8Array(fs.readFileSync(path.join(dossier, decodeURIComponent(uri))))); } catch (e) { non(e.toString()); }
    }),
  });
  const n = rapport.issues;
  if (n.numErrors) enErreur++;
  console.log(JSON.stringify({ modele: path.relative(RENDU, f), erreurs: n.numErrors, avertissements: n.numWarnings,
    messages: n.messages.filter(m => m.severity === 0).slice(0, 5).map(m => `${m.code} ${m.pointer || ""} ${m.message}`) }));
}
process.exit(enErreur ? 1 : 0);
