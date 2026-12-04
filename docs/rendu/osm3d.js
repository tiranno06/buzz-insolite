// VRAIS BÂTIMENTS ET VRAIES RUES DU LIEU dans la reconstitution 3D (04/12). Quand l'endroit exact est connu (robot/osm.py :
// `sc.reel` = {lat, lon, cap} sur la vraie route), on lit les tuiles vectorielles OpenStreetMap d'OpenFreeMap (gratuites, sans
// clé ; © OpenStreetMap, ODbL) autour de ce point : la forme et la hauteur des vrais bâtiments, le tracé des vraies rues.
// Tout est tourné pour que la vraie route suive l'axe x de notre scène (l'action se joue toujours sur l'axe x) ; les
// bâtiments trop près de notre chaussée sont écartés (jamais un immeuble au milieu de l'accident).
const TILEJSON = "https://tiles.openfreemap.org/planet";
const Z = 14;                                   // (les tuiles d'OpenFreeMap s'arrêtent au niveau 14 : plus loin, elles sont vides)

// ---- lecture d'une tuile MVT (protobuf) : couches → objets {type, props, geom (coordonnées 0..1 dans la tuile)}
function varint(b, p) { let r = 0, s = 0, c; do { c = b[p.i++]; r += (c & 0x7f) * 2 ** s; s += 7; } while (c >= 0x80); return r; }
function champs(b, debut = 0, fin = b.length) {
  const p = { i: debut }, out = [];
  while (p.i < fin) {
    const cle = varint(b, p), num = Math.floor(cle / 8), typ = cle & 7;
    if (typ === 0) out.push([num, varint(b, p)]);
    else if (typ === 2) { const n = varint(b, p); out.push([num, b.subarray(p.i, p.i + n)]); p.i += n; }
    else if (typ === 1) { out.push([num, b.subarray(p.i, p.i + 8)]); p.i += 8; }
    else if (typ === 5) { out.push([num, b.subarray(p.i, p.i + 4)]); p.i += 4; }
    else throw new Error("tuile illisible");
  }
  return out;
}
const paquet = b => { const p = { i: 0 }, out = []; while (p.i < b.length) out.push(varint(b, p)); return out; };
const texte = b => new TextDecoder().decode(b);
function valeur(b) {
  for (const [n, v] of champs(b)) {
    if (n === 1) return texte(v);
    if (n === 2) return new DataView(v.buffer, v.byteOffset, 4).getFloat32(0, true);
    if (n === 3) return new DataView(v.buffer, v.byteOffset, 8).getFloat64(0, true);
    if (n === 4 || n === 5) return v;
    if (n === 6) return (v % 2 ? -(v + 1) / 2 : v / 2);
    if (n === 7) return !!v;
  }
  return null;
}
export function lireTuile(octets, voulues) {
  const out = {};
  for (const [n, couche] of champs(octets)) {
    if (n !== 3) continue;
    let nom = "", feats = [], cles = [], vals = [], etendue = 4096;
    for (const [m, v] of champs(couche)) {
      if (m === 1) nom = texte(v); else if (m === 2) feats.push(v); else if (m === 3) cles.push(texte(v));
      else if (m === 4) vals.push(valeur(v)); else if (m === 5) etendue = v;
    }
    if (voulues && !voulues.has(nom)) continue;
    out[nom] = feats.map(f => {
      let tags = [], type = 0, geo = [];
      for (const [m, v] of champs(f)) { if (m === 2) tags = paquet(v); else if (m === 3) type = v; else if (m === 4) geo = paquet(v); }
      const props = {}; for (let k = 0; k + 1 < tags.length; k += 2) props[cles[tags[k]]] = vals[tags[k + 1]];
      const lignes = []; let cur = [], x = 0, y = 0;
      for (let i = 0; i < geo.length;) {
        const c = geo[i++], op = c & 7, nb = c >> 3;
        if (op === 1 || op === 2) for (let k = 0; k < nb; k++) {
          const dx = geo[i++], dy = geo[i++]; x += (dx >> 1) ^ -(dx & 1); y += (dy >> 1) ^ -(dy & 1);
          if (op === 1 && cur.length) { lignes.push(cur); cur = []; }
          cur.push([x / etendue, y / etendue]);
        } else if (op === 7 && cur.length) cur.push(cur[0]);
      }
      if (cur.length) lignes.push(cur);
      return { type, props, geom: lignes };
    });
  }
  return out;
}

// ---- coordonnées : tuile → longitude / latitude → mètres le long de la route (x) et en travers (z)
const tuileDe = (lon, lat, z) => { const n = 2 ** z, l = lat * Math.PI / 180;
  return [(lon + 180) / 360 * n, (1 - Math.log(Math.tan(l) + 1 / Math.cos(l)) / Math.PI) / 2 * n]; };
const lonlat = (z, tx, ty, px, py) => { const n = 2 ** z;
  return [(tx + px) / n * 360 - 180, Math.atan(Math.sinh(Math.PI * (1 - 2 * (ty + py) / n))) * 180 / Math.PI]; };
function repere(reel) {
  const c = (reel.cap || 0) * Math.PI / 180, kx = 111320 * Math.cos(reel.lat * Math.PI / 180), ky = 110540;
  return ([lon, lat]) => { const e = (lon - reel.lon) * kx, n = (lat - reel.lat) * ky;
    return [e * Math.sin(c) + n * Math.cos(c), e * Math.cos(c) - n * Math.sin(c)]; };   // [le long de la route, en travers]
}

let MODELE = null;
async function urlTuile(z, x, y) {
  if (!MODELE) MODELE = (await (await fetch(TILEJSON)).json()).tiles[0];
  return MODELE.replace("{z}", z).replace("{x}", x).replace("{y}", y);
}

// bâtiments [{points: [[x, z]…], hauteur}] et rues [{points, largeur}] dans un rayon de `rayon` mètres
export async function lieuReel(reel, rayon = 380) {   // (rien de lu = on garde nos immeubles dessinés)
  const [fx, fy] = tuileDe(reel.lon, reel.lat, Z), vers = repere(reel), batiments = [], rues = [];
  const n = Math.ceil(rayon / (40075000 * Math.cos(reel.lat * Math.PI / 180) / 2 ** Z)) ;
  const lots = [];
  for (let tx = Math.floor(fx) - n; tx <= Math.floor(fx) + n; tx++)
    for (let ty = Math.floor(fy) - n; ty <= Math.floor(fy) + n; ty++)
      lots.push(urlTuile(Z, tx, ty).then(u => fetch(u)).then(r => r.ok ? r.arrayBuffer() : null)
        .then(a => a && { tx, ty, t: lireTuile(new Uint8Array(a), new Set(["building", "transportation"])) }).catch(() => null));
  const LARG = { motorway: 16, trunk: 14, primary: 12, secondary: 10, tertiary: 8, minor: 6.5, service: 4.5 };
  for (const lot of await Promise.all(lots)) {
    if (!lot) continue;
    for (const f of lot.t.building || []) for (const anneau of f.geom) {
      const pts = anneau.map(([px, py]) => vers(lonlat(Z, lot.tx, lot.ty, px, py)));
      if (pts.length < 4 || pts.every(([x, z]) => Math.hypot(x, z) > rayon)) continue;
      batiments.push({ points: pts, hauteur: Math.max(4, Math.min(220, +(f.props.render_height || 0) || 9)) });
    }
    for (const f of lot.t.transportation || []) {
      const l = LARG[f.props.class]; if (!l || f.props.brunnel === "tunnel") continue;
      for (const ligne of f.geom) rues.push({ points: ligne.map(([px, py]) => vers(lonlat(Z, lot.tx, lot.ty, px, py))), largeur: l });
    }
  }
  return { batiments, rues };
}

// pose les vrais bâtiments et les vraies rues dans la scène ; `libre` = demi-largeur de notre chaussée à garder vide
export function poserLieuReel(T, scene, lieu, { libre = 14, nuit = false, materiau = null } = {}) {
  const matRue = new T.MeshLambertMaterial({ color: nuit ? 0x262c3c : 0x3c414b });
  for (const r of lieu.rues) for (let i = 0; i + 1 < r.points.length; i++) {
    const [ax, az] = r.points[i], [bx, bz] = r.points[i + 1], lg = Math.hypot(bx - ax, bz - az);
    if (lg < 0.5 || (Math.abs(az) < libre && Math.abs(bz) < libre)) continue;   // notre propre route est déjà dessinée
    const m = new T.Mesh(new T.PlaneGeometry(lg + r.largeur * 0.5, r.largeur), matRue);
    m.rotation.x = -Math.PI / 2; m.rotation.z = -Math.atan2(bz - az, bx - ax);
    m.position.set((ax + bx) / 2, 0.01, (az + bz) / 2); scene.add(m);
  }
  const couleurs = nuit ? [0x7f8db3, 0x8e9ac0, 0x6f7ea6] : [0xc9c3b6, 0xb7b1a5, 0xd6d0c4, 0xa9a49a];
  let k = 0;
  for (const b of lieu.batiments) {
    if (b.points.some(([, z]) => Math.abs(z) < libre + 3)) continue;               // jamais sur la chaussée de l'action
    const forme = new T.Shape(b.points.map(([x, z]) => new T.Vector2(x, -z)));
    const geo = new T.ExtrudeGeometry(forme, { depth: b.hauteur, bevelEnabled: false });
    // murs avec FENÊTRES (allumées la nuit, comme nos immeubles dessinés), toit uni
    const mats = materiau ? [new T.MeshLambertMaterial({ color: nuit ? 0x3a4560 : 0x9a968c }), materiau(k)]
                          : new T.MeshLambertMaterial({ color: couleurs[k % couleurs.length] });
    k++;
    const m = new T.Mesh(geo, mats);
    m.rotation.x = -Math.PI / 2; m.castShadow = m.receiveShadow = true; m.userData.fixe = true; scene.add(m);
  }
  return lieu.batiments.length;
}
