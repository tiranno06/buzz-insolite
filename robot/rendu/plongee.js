// PLONGÉES des vidéos « L'Histoire en cartes » (13/12, l'auteur : « à chaque action, un gros zoom réaliste avec l'action
// qui correspond au texte, puis un dézoom où on revoit la carte »). Voir robot/plans_histoire.py (catalogue et règles).
// Une plongée = un paysage 3D au VRAI lieu (relief réel s'il est connu, sinon un terrain du bon décor), et l'action du
// plan : cavaliers au galop dans la vraie direction, siège d'une ville, bataille, rassemblement, couronnement, mort du
// chef, partage, flotte… La caméra descend du ciel (entrée) et remonte à la fin (la carte reprend, zoomée sur le lieu).
// Tout est calculé d'après t seulement : la même seconde donne toujours la même image (rendu réparti, morceaux par phrase).
// Le nord est en haut de l'écran (z négatif), l'est à droite (x positif), comme sur la carte (règle C4).
import { borne, prog, ease, mix, hasard, el, echapper, couleur } from "./moteur.js";
import { moteurRendu, prechargerModeles, modele, modelePret, poseAnimal, chargerCiel, hauteurRelief } from "./scenes3d.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const W = 1080, H = 1920;
const BIOMES = {   // sol (bas, haut), herbe, brume, ciel par défaut
  steppe:   { sol: ["#6f7d3c", "#a8a05c"], herbe: "#7f8a42", brume: "#b9c8d6", relief: 22, touffes: 2600 },
  desert:   { sol: ["#c99a5c", "#e8c88c"], herbe: null, brume: "#d9d2c4", relief: 16, touffes: 0, dunes: true },
  plaine:   { sol: ["#5f7d3a", "#7a9448"], herbe: "#6d8a3e", brume: "#c4d0d6", relief: 10, touffes: 2600, arbres: 160 },
  foret:    { sol: ["#3f5a2f", "#56703c"], herbe: "#4f6b35", brume: "#b9c6c9", relief: 18, touffes: 1200, arbres: 900 },
  montagne: { sol: ["#6e6a58", "#8c8670"], herbe: "#7a7a50", brume: "#c8d0d6", relief: 140, touffes: 900, neige_haut: true },
  neige:    { sol: ["#dfe6ec", "#f4f7fa"], herbe: null, brume: "#dfe6ee", relief: 24, touffes: 0, arbres: 220, sapins: true },
  cote:     { sol: ["#c9b78a", "#7d8f4c"], herbe: "#7d8f4c", brume: "#c8d6de", relief: 14, touffes: 900, mer: true },
  riviere:  { sol: ["#5f7d3a", "#7a9448"], herbe: "#6d8a3e", brume: "#c4d0d6", relief: 12, touffes: 1800, riviere: true, arbres: 120 },
};
const CIELS = { jour: "jour", soir: "coucher", aube: "crepuscule", nuit: "nuit" };
const LUMIERE = { jour: [0xfff2dd, 2.6, 2.2], soir: [0xffb070, 2.2, 1.5], aube: [0xffc89a, 2.0, 1.6], nuit: [0xb8c8ff, 1.1, 1.1] };

// ------------------------------------------------------------------ terrain
function bruit(x, z, graine) {                  // bruit doux et fixe (somme de sinus décalés)
  let v = 0, a = 1, f = 1 / 260;
  for (let o = 0; o < 4; o++) {
    v += a * (Math.sin(x * f + graine * 1.7 + o) * Math.cos(z * f * 1.3 - graine * 0.9 + o * 2.1) + 0.5 * Math.sin((x + z) * f * 0.7 + o * 3.3));
    a *= 0.5; f *= 2.1;
  }
  return v / 1.6;
}
function fabriqueHauteur(sc) {
  const B = BIOMES[sc.biome] || BIOMES.steppe, g = (sc.graine || 3) % 97, rel = sc.relief;
  return (x, z) => {
    const d = Math.hypot(x, z), plat = borne((d - 90) / 260);            // l'action se passe sur un terrain presque plat
    let h = bruit(x, z, g) * B.relief * plat * plat + bruit(x * 3.1, z * 3.1, g + 5) * 1.2;
    if (B.dunes) h += Math.sin(x / 38 + Math.sin(z / 90) * 2) * 3.5 * plat;
    if (rel) h = hauteurRelief(rel, x, z) * 0.6 + h * 0.4;
    if (B.mer && z < -140) h = Math.min(h, -6 - (-140 - z) * 0.05);         // la mer au nord
    if (B.riviere && Math.abs(z + 150) < 26) h = Math.min(h, -2.5);         // un fleuve qui barre le nord
    return h;
  };
}
function terrain(T, scene, sc, hauteur) {
  const B = BIOMES[sc.biome] || BIOMES.steppe, cote = 2600, seg = 150;
  const geo = new T.PlaneGeometry(cote, cote, seg, seg); geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position, coul = [], c0 = new T.Color(B.sol[0]), c1 = new T.Color(B.sol[1]), c = new T.Color();
  const neige = new T.Color("#f2f5f8"), roche = new T.Color("#7b766a");
  for (let k = 0; k < pos.count; k++) {
    const x = pos.getX(k), z = pos.getZ(k), y = hauteur(x, z); pos.setY(k, y);
    c.copy(c0).lerp(c1, borne(0.5 + bruit(x * 2, z * 2, 9) * 0.6));
    const tache = bruit(x * 0.6 + 400, z * 0.6 - 200, 4), fin_ = bruit(x * 7, z * 7, 13);   // grandes taches et grain : le sol vit
    c.multiplyScalar(0.82 + 0.22 * tache + 0.08 * fin_);
    if (B.neige_haut) { c.lerp(roche, borne((y - 60) / 80)); c.lerp(neige, borne((y - 150) / 60)); }
    if (B.mer && y < -1) c.set("#b9a679");
    coul.push(c.r, c.g, c.b);
  }
  geo.setAttribute("color", new T.Float32BufferAttribute(coul, 3)); geo.computeVertexNormals();
  scene.add(new T.Mesh(geo, new T.MeshLambertMaterial({ vertexColors: true })));
  if (B.mer || B.riviere || sc.plan === "flotte") {
    const eau = new T.Mesh(new T.PlaneGeometry(cote, cote), new T.MeshPhongMaterial({ color: 0x2f6f8f, shininess: 90, specular: 0x8fb8d0, transparent: true, opacity: 0.92 }));
    eau.rotation.x = -Math.PI / 2; eau.position.y = -1.2; scene.add(eau);
  }
  const r = hasard((sc.graine || 3) * 17 + 1);
  if (B.touffes) {                                 // touffes d'herbe (une seule géométrie répétée : rapide)
    const m = new T.InstancedMesh(new T.ConeGeometry(0.5, 1.1, 5), new T.MeshLambertMaterial({ color: B.herbe }), B.touffes);
    const M = new T.Matrix4(), q = new T.Quaternion(), s = new T.Vector3(), p = new T.Vector3();
    for (let i = 0; i < B.touffes; i++) {
      const x = (r() - 0.5) * 900, z = (r() - 0.5) * 900, y = hauteur(x, z);
      s.setScalar(0.6 + r() * 1.2); p.set(x, y + 0.3, z); M.compose(p, q, s); m.setMatrixAt(i, M);
    }
    scene.add(m);
  }
  if (B.arbres) {                                  // arbres (sapins dans le froid), jamais au milieu de l'action
    const n = B.arbres, tronc = new T.InstancedMesh(new T.CylinderGeometry(0.25, 0.35, 3, 5), new T.MeshLambertMaterial({ color: "#5a3e26" }), n);
    const tete = new T.InstancedMesh(B.sapins ? new T.ConeGeometry(2.2, 7, 7) : new T.IcosahedronGeometry(2.8, 0),
                                     new T.MeshLambertMaterial({ color: B.sapins ? "#2f4b35" : "#3d6b2e" }), n);
    const M = new T.Matrix4(), q = new T.Quaternion(), s = new T.Vector3(1, 1, 1), p = new T.Vector3();
    for (let i = 0; i < n; i++) {
      let x, z; do { x = (r() - 0.5) * 1400; z = (r() - 0.5) * 1400; } while (Math.hypot(x, z) < 140);
      const y = hauteur(x, z), k = 0.8 + r() * 0.7; s.setScalar(k);
      p.set(x, y + 1.5 * k, z); M.compose(p, q, s); tronc.setMatrixAt(i, M);
      p.set(x, y + (B.sapins ? 5.5 : 5) * k, z); M.compose(p, q, s); tete.setMatrixAt(i, M);
    }
    scene.add(tronc, tete);
  }
}

// ------------------------------------------------------------------ sprites (poussière, feu, fumée) dessinés une fois
const TEX = {};
function texRonde(T, nom, c0, c1) {
  if (TEX[nom]) return TEX[nom];
  const cv = document.createElement("canvas"); cv.width = cv.height = 64; const g = cv.getContext("2d");
  const d = g.createRadialGradient(32, 32, 0, 32, 32, 32); d.addColorStop(0, c0); d.addColorStop(1, c1);
  g.fillStyle = d; g.fillRect(0, 0, 64, 64);
  return (TEX[nom] = new T.CanvasTexture(cv));
}
function nuage(T, scene, n, nom, c0, c1, additif = false) {
  const tex = texRonde(T, nom, c0, c1), out = [];
  for (let i = 0; i < n; i++) {
    const s = new T.Sprite(new T.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, blending: additif ? T.AdditiveBlending : T.NormalBlending }));
    s.visible = false; scene.add(s); out.push(s);
  }
  return out;
}

// ------------------------------------------------------------------ une ARMÉE de cavaliers (ou de soldats après 1870)
function pieces(T, moderne) {
  const B = (l, h, p, x, y, z, rz = 0) => { const g = new T.BoxGeometry(l, h, p); if (rz) g.rotateZ(rz); g.translate(x, y, z); return g; };
  if (moderne) return { corps: mergeGeometries([B(0.45, 0.75, 0.32, 0, 1.25, 0), B(0.2, 0.75, 0.2, 0, 0.45, 0.1), B(0.2, 0.75, 0.2, 0, 0.45, -0.1),
                                                new T.SphereGeometry(0.16, 6, 5).translate(0, 1.78, 0), B(0.08, 0.08, 1.1, 0.35, 1.3, 0, 0)]), cheval: null };
  const tete = new T.ConeGeometry(0.2, 0.32, 6).translate(0, 2.78, 0);
  return {
    cheval: mergeGeometries([B(2.0, 0.78, 0.62, 0, 1.38, 0), B(0.36, 0.9, 0.36, 0.98, 1.85, 0, -0.55), B(0.66, 0.32, 0.3, 1.38, 2.12, 0, -0.25),
                             B(0.6, 0.12, 0.14, -1.18, 1.35, 0, 0.6), B(0.12, 0.3, 0.38, 1.0, 2.25, 0)]),
    corps: mergeGeometries([B(0.42, 0.72, 0.36, -0.15, 2.12, 0), new T.SphereGeometry(0.17, 6, 5).translate(-0.12, 2.62, 0), tete,
                            B(0.1, 0.5, 0.62, -0.15, 1.75, 0)]),
    lance: new T.CylinderGeometry(0.025, 0.025, 2.8, 4).rotateZ(-0.35).translate(0.35, 2.5, 0.22),
    jambe: new T.BoxGeometry(0.15, 1.0, 0.15).translate(0, -0.5, 0),
  };
}
const TEINTES_CHEVAUX = ["#5a3a22", "#7a4e2d", "#2b2018", "#8a6a48", "#4a3020", "#b8a58a", "#3a2a1e"];
function armee(T, scene, o, hauteur) {
  // o = {n, x, z, cap (degrés : 0 = nord), vitesse (m/s), couleur, a (départ), arrivee (s, arrêt), rangs, moderne, rotation}
  const n = Math.max(1, Math.min(420, o.n | 0)), P = pieces(T, o.moderne), r = hasard(o.graine || 11);
  const mat = c => new T.MeshLambertMaterial({ color: c });
  const meshCorps = new T.InstancedMesh(P.corps, mat("#ffffff"), n);
  const meshCheval = P.cheval ? new T.InstancedMesh(P.cheval, mat("#ffffff"), n) : null;
  const meshJambes = P.cheval ? new T.InstancedMesh(P.jambe, mat("#ffffff"), n * 4) : null;
  const nl = Math.ceil(n / 3), meshLance = P.lance ? new T.InstancedMesh(P.lance, mat("#3a3128"), nl) : null;
  const habit = new T.Color(couleur(o.couleur || "rouge")), c = new T.Color();
  const largeur = o.rangs || Math.max(6, Math.round(Math.sqrt(n * 2.2)));
  const gens = [];
  for (let i = 0; i < n; i++) {
    const rang = Math.floor(i / largeur), col = i % largeur;
    gens.push({ dx: -rang * (o.moderne ? 1.6 : 4.2) + (r() - 0.5) * 1.6, dz: (col - (largeur - 1) / 2) * (o.moderne ? 1.3 : 2.5) + (r() - 0.5) * 0.9,
                ph: r() * 6.28, v: 0.92 + r() * 0.16 });
    c.copy(habit).multiplyScalar(0.75 + r() * 0.45); meshCorps.setColorAt(i, c);
    if (meshCheval) { c.set(TEINTES_CHEVAUX[i % TEINTES_CHEVAUX.length]); meshCheval.setColorAt(i, c); for (let j = 0; j < 4; j++) meshJambes.setColorAt(i * 4 + j, c); }
  }
  [meshCorps, meshCheval, meshJambes, meshLance].forEach(m => { if (m) { m.frustumCulled = false; scene.add(m); } });
  // bannières (une pour 30 cavaliers) : mât + étoffe qui flotte
  const nb = Math.max(1, Math.round(n / 30)), banniere = [];
  for (let b = 0; b < nb; b++) {
    const g = new T.Group(), mat_ = new T.Mesh(new T.CylinderGeometry(0.04, 0.04, 4.2, 4), mat("#3a3128")); mat_.position.y = 2.1; g.add(mat_);
    const tissu = new T.Mesh(new T.PlaneGeometry(1.4, 0.9, 6, 2), new T.MeshLambertMaterial({ color: habit, side: T.DoubleSide })); tissu.position.set(-0.7, 3.7, 0); g.add(tissu);
    g.userData = { i: Math.floor((b + 0.5) * n / nb), tissu, base: tissu.geometry.attributes.position.array.slice() };
    scene.add(g); banniere.push(g);
  }
  const ang = (90 - (o.cap ?? 90)) * Math.PI / 180, dir = new T.Vector3(Math.cos(ang), 0, -Math.sin(ang));   // cap → monde (nord = -z)
  const yaw = Math.atan2(-dir.z, dir.x), M = new T.Matrix4(), L = new T.Matrix4(), q = new T.Quaternion(), un = new T.Vector3(1, 1, 1), p = new T.Vector3();
  const tete = new T.Vector3(), poussiere = o.poussiere === false ? [] : nuage(T, scene, o.moderne ? 0 : 70, "poussiere", "rgba(205,185,150,.55)", "rgba(205,185,150,0)");
  const avance = t => {                         // distance parcourue : déjà en mouvement dès la 1re image (règle A8)
    const v = o.vitesse ?? 13, t0 = o.a ?? 0, t1 = o.arrivee ?? 1e9;
    if (t < t0) return 0;
    const u = Math.min(t, t1) - t0, frein = t > t1 ? v * Math.min(1.5, (t - t1)) * 0.5 : 0;
    return v * u + frein;
  };
  const etat = { tete, dir, gens, n };
  etat.maj = t => {
    const d = avance(t), arrete = t > (o.arrivee ?? 1e9) + 1.2, cx = (o.x || 0) + dir.x * d, cz = (o.z || 0) + dir.z * d;
    tete.set(cx, hauteur(cx, cz), cz);
    let il = 0;
    for (let i = 0; i < n; i++) {
      const G = gens[i], dd = G.dx * (arrete ? 1 : 1) + (arrete ? 0 : Math.sin(t * 0.7 + G.ph) * 0.6);
      const x = cx + dir.x * dd - dir.z * G.dz, z = cz + dir.z * dd + dir.x * G.dz, y = hauteur(x, z);
      const w = (arrete ? 2.0 : 9.5) * G.v, phase = t * w + G.ph, saut = arrete ? 0 : Math.abs(Math.sin(phase)) * 0.22;
      q.setFromAxisAngle(new T.Vector3(0, 1, 0), yaw + (o.moderne ? 0 : Math.sin(phase * 0.5) * 0.03));
      p.set(x, y + saut, z); M.compose(p, q, un);
      meshCorps.setMatrixAt(i, M);
      if (meshCheval) {
        meshCheval.setMatrixAt(i, M);
        const LEGS = [[0.78, 0.22, 0], [0.78, -0.22, Math.PI], [-0.78, 0.22, Math.PI * 0.5], [-0.78, -0.22, Math.PI * 1.5]];
        for (let j = 0; j < 4; j++) {
          const [lx, lz, dec] = LEGS[j], s = arrete ? 0.05 * Math.sin(phase + dec) : 0.7 * Math.sin(phase + dec);
          L.makeRotationZ(s).setPosition(lx, 1.05, lz); meshJambes.setMatrixAt(i * 4 + j, M.clone().multiply(L));
        }
      }
      if (meshLance && i % 3 === 0 && il < nl) meshLance.setMatrixAt(il++, M);
    }
    [meshCorps, meshCheval, meshJambes, meshLance].forEach(m => { if (m) m.instanceMatrix.needsUpdate = true; });
    for (const b of banniere) {
      const G = gens[b.userData.i], dd = G.dx, x = cx + dir.x * dd - dir.z * G.dz, z = cz + dir.z * dd + dir.x * G.dz;
      b.position.set(x, hauteur(x, z) + 0.4, z); b.rotation.y = yaw;
      const a = b.userData.tissu.geometry.attributes.position, base = b.userData.base;
      for (let v = 0; v < a.count; v++) a.setZ(v, base[v * 3 + 2] + Math.sin(t * 7 + base[v * 3] * 3) * 0.12 * (0.7 - base[v * 3]));
      a.needsUpdate = true;
    }
    poussiere.forEach((s, k) => {                // poussière soulevée derrière les rangs
      const vie = 1.6, age = ((t + k * 0.37) % vie + vie) % vie, G = gens[(k * 37) % n];
      const t0 = t - age, d0 = avance(t0), bx = (o.x || 0) + dir.x * (d0 + G.dx) - dir.z * G.dz, bz = (o.z || 0) + dir.z * (d0 + G.dx) + dir.x * G.dz;
      s.visible = !arrete && t > (o.a ?? 0);
      s.position.set(bx - dir.x * 1.5, hauteur(bx, bz) + 0.8 + age * 1.6, bz - dir.z * 1.5);
      const k2 = 2.5 + age * 5; s.scale.set(k2, k2, 1); s.material.opacity = 0.55 * (1 - age / vie);
    });
  };
  return etat;
}

// ------------------------------------------------------------------ une VILLE fortifiée (B10)
function ville(T, scene, o, hauteur) {
  const R = o.rayon || 70, asie = !!o.asie, r = hasard(o.graine || 5), g = new T.Group(), y0 = hauteur(o.x || 0, o.z || 0);
  g.position.set(o.x || 0, y0, o.z || 0); scene.add(g);
  const pierre = new T.MeshLambertMaterial({ color: asie ? "#8d8676" : "#a99c84" }), toit = new T.MeshLambertMaterial({ color: asie ? "#3d4a52" : "#8a4a32" });
  const mur = (l, x, z, ry) => { const m = new T.Mesh(new T.BoxGeometry(l, 10, 4), pierre); m.position.set(x, 5, z); m.rotation.y = ry; g.add(m);
    for (let k = -l / 2 + 2; k < l / 2; k += 4) { const c = new T.Mesh(new T.BoxGeometry(1.8, 1.6, 4.2), pierre); c.position.set(x + Math.cos(ry) * k, 10.8, z - Math.sin(ry) * k); c.rotation.y = ry; g.add(c); } };
  mur(2 * R, 0, -R, 0); mur(2 * R, 0, R, 0); mur(2 * R, -R, 0, Math.PI / 2); mur(2 * R, R, 0, Math.PI / 2);
  for (const [x, z] of [[-R, -R], [R, -R], [-R, R], [R, R], [0, -R], [-R, 0], [R, 0]]) {
    const tour = new T.Mesh(new T.CylinderGeometry(4.5, 5.2, 16, 8), pierre); tour.position.set(x, 8, z); g.add(tour);
    const tt = asie ? new T.Mesh(new T.ConeGeometry(7.5, 4, 4), toit) : new T.Mesh(new T.ConeGeometry(5.6, 5, 8), toit);
    tt.position.set(x, 18, z); if (asie) tt.rotation.y = Math.PI / 4; g.add(tt);
  }
  const porte = new T.Mesh(new T.BoxGeometry(9, 12, 6), new T.MeshLambertMaterial({ color: "#4a3a2a" })); porte.position.set(0, 6, R); g.add(porte);
  const nb = 140, maisons = new T.InstancedMesh(new T.BoxGeometry(1, 1, 1), new T.MeshLambertMaterial({ color: "#ffffff" }), nb);
  const toits = new T.InstancedMesh(asie ? new T.ConeGeometry(0.9, 0.5, 4) : new T.ConeGeometry(0.8, 0.6, 4), new T.MeshLambertMaterial({ color: "#ffffff" }), nb);
  const M = new T.Matrix4(), q = new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 1, 0), Math.PI / 4), s = new T.Vector3(), p = new T.Vector3(), c = new T.Color();
  const places = [];
  for (let i = 0; i < nb; i++) {
    let x, z; do { x = (r() - 0.5) * 1.75 * R; z = (r() - 0.5) * 1.75 * R; } while (Math.hypot(x, z) < 16);
    const l = 5 + r() * 6, h = 4 + r() * 5; s.set(l, h, l * (0.7 + r() * 0.5)); p.set(x, h / 2, z); M.compose(p, new T.Quaternion(), s); maisons.setMatrixAt(i, M);
    c.set(asie ? "#cfc3a8" : "#d8cdb5").multiplyScalar(0.85 + r() * 0.2); maisons.setColorAt(i, c);
    s.set(l * 1.25, asie ? 3 : 4, l * 1.25); p.set(x, h + (asie ? 1.2 : 1.8), z); M.compose(p, q, s); toits.setMatrixAt(i, M);
    c.set(asie ? "#3d4a52" : "#9a5436").multiplyScalar(0.85 + r() * 0.25); toits.setColorAt(i, c);
    places.push([x, h, z]);
  }
  g.add(maisons, toits);
  // palais au centre (pagode en Asie de l'Est)
  for (let e = 0; e < 3; e++) {
    const b = new T.Mesh(new T.BoxGeometry(22 - e * 6, 7, 18 - e * 5), new T.MeshLambertMaterial({ color: asie ? "#b4372f" : "#e2d6bd" })); b.position.set(0, 3.5 + e * 9, 0); g.add(b);
    const tt = new T.Mesh(new T.ConeGeometry((26 - e * 6) * 0.75, 3, 4), toit); tt.rotation.y = Math.PI / 4; tt.position.set(0, 8.5 + e * 9, 0); g.add(tt);
  }
  const drapeau = new T.Mesh(new T.PlaneGeometry(5, 3.2), new T.MeshLambertMaterial({ color: couleur(o.drapeau || "bleu"), side: T.DoubleSide }));
  drapeau.position.set(2.5, 36, 0); g.add(drapeau);
  const hampe = new T.Mesh(new T.CylinderGeometry(0.15, 0.15, 12, 5), new T.MeshLambertMaterial({ color: "#3a3128" })); hampe.position.set(0, 32, 0); g.add(hampe);
  // le feu : des foyers qui s'allument un à un à partir de o.feu (secondes), fumée qui monte
  const foyers = o.feu != null ? places.filter((_, i) => i % 4 === 0).slice(0, 26) : [];
  const flammes = nuage(T, scene, foyers.length * 3, "flamme", "rgba(255,230,140,1)", "rgba(255,80,0,0)", true);
  const fumees = nuage(T, scene, foyers.length * 3, "fumee", "rgba(60,55,52,.75)", "rgba(60,55,52,0)");
  const lueur = o.feu != null ? new T.PointLight(0xff7a2a, 0, 420, 1.4) : null;
  if (lueur) { lueur.position.set(o.x || 0, y0 + 40, o.z || 0); scene.add(lueur); }
  const etat = { centre: new T.Vector3(o.x || 0, y0, o.z || 0), R };
  etat.maj = t => {
    if (o.drapeau_apres && t >= (o.drapeau_a ?? 1e9)) drapeau.material.color.set(couleur(o.drapeau_apres));
    drapeau.rotation.y = Math.sin(t * 3) * 0.25;
    if (o.porte_a != null) porte.position.y = 6 + 10 * ease.douce(prog(t, o.porte_a, 1.2));
    let allumes = 0;
    foyers.forEach(([x, h, z], i) => {
      const t0 = (o.feu ?? 0) + i * 0.18, on = t >= t0; if (on) allumes++;
      for (let k = 0; k < 3; k++) {
        const f = flammes[i * 3 + k], u = ((t * 1.7 + k * 0.33 + i * 0.11) % 1);
        f.visible = on; f.position.set(g.position.x + x + Math.sin(i + k) * 1.5, y0 + h + 1 + u * 5, g.position.z + z + Math.cos(i * 2 + k));
        const k_ = (4.5 - u * 2.5) * (0.6 + 0.4 * borne((t - t0) / 1.2)); f.scale.set(k_, k_ * 1.5, 1); f.material.opacity = 0.95 * (1 - u * 0.8);
        const fu = fumees[i * 3 + k], v = ((t * 0.35 + k * 0.33 + i * 0.07) % 1);
        fu.visible = on; fu.position.set(g.position.x + x + v * 9, y0 + h + 6 + v * 45, g.position.z + z - v * 4);
        const kf = 6 + v * 22; fu.scale.set(kf, kf, 1); fu.material.opacity = 0.55 * (1 - v) * borne((t - t0) / 1.5);
      }
    });
    if (lueur) lueur.intensity = allumes ? 2.2 + 0.6 * Math.sin(t * 13) : 0;
  };
  return etat;
}

// ------------------------------------------------------------------ campements, tentes, bateaux, catapultes, flèches
function yourte(T, g, x, z, y, coul = "#efe7d6", noire = false) {
  const m = new T.MeshLambertMaterial({ color: noire ? "#24201c" : coul });
  const c = new T.Mesh(new T.CylinderGeometry(3, 3, 2.2, 14), m); c.position.set(x, y + 1.1, z); g.add(c);
  const t = new T.Mesh(new T.ConeGeometry(3.25, 1.6, 14), new T.MeshLambertMaterial({ color: noire ? "#1a1714" : "#d8cdb8" })); t.position.set(x, y + 3, z); g.add(t);
  const p = new T.Mesh(new T.BoxGeometry(0.1, 1.5, 1.1), new T.MeshLambertMaterial({ color: "#c2402e" })); p.position.set(x + 2.98, y + 0.8, z); g.add(p);
}
function campement(T, scene, o, hauteur) {
  const g = new T.Group(); scene.add(g); const r = hasard(o.graine || 9), n = o.n || 18, R = o.rayon || 34;
  for (let i = 0; i < n; i++) {
    const a = i / n * 6.283 + r() * 0.2, d = R * (0.75 + r() * 0.4), x = (o.x || 0) + Math.cos(a) * d, z = (o.z || 0) + Math.sin(a) * d;
    yourte(T, g, x, z, hauteur(x, z), o.couleurs ? o.couleurs[i % o.couleurs.length] : undefined);
  }
  return { maj: () => {} };
}
function bannierePlantee(T, scene, x, y, z, c, noire = false) {
  const g = new T.Group(); g.position.set(x, y, z); scene.add(g);
  const m = new T.Mesh(new T.CylinderGeometry(0.12, 0.12, 9, 5), new T.MeshLambertMaterial({ color: "#3a3128" })); m.position.y = 4.5; g.add(m);
  const tissu = new T.Mesh(new T.PlaneGeometry(3.4, 2.2, 8, 2), new T.MeshLambertMaterial({ color: noire ? "#151515" : couleur(c), side: T.DoubleSide }));
  tissu.position.set(1.7, 7.6, 0); g.add(tissu);
  const base = tissu.geometry.attributes.position.array.slice();
  return { maj: t => { const a = tissu.geometry.attributes.position;
    for (let v = 0; v < a.count; v++) a.setZ(v, base[v * 3 + 2] + Math.sin(t * 4 + base[v * 3] * 1.6) * 0.3 * (base[v * 3] + 1.7) / 3.4); a.needsUpdate = true; } };
}
function bateaux(T, scene, o) {
  const out = [], r = hasard(o.graine || 4);
  for (let i = 0; i < (o.n || 14); i++) {
    const g = new T.Group(), coque = new T.Mesh(new T.BoxGeometry(14, 2.4, 4.2), new T.MeshLambertMaterial({ color: "#5a3c22" }));
    coque.position.y = 0.4; g.add(coque);
    const mat_ = new T.Mesh(new T.CylinderGeometry(0.18, 0.18, 11, 5), new T.MeshLambertMaterial({ color: "#3a3128" })); mat_.position.y = 6; g.add(mat_);
    const voile = new T.Mesh(new T.PlaneGeometry(0.1, 1), new T.MeshLambertMaterial({ color: o.asie ? "#b4643a" : "#efe7d6", side: T.DoubleSide }));
    voile.geometry = new T.BoxGeometry(0.2, 7, 7.5); voile.position.set(0.3, 7, 0); g.add(voile);
    const x = (r() - 0.5) * 160 - 40, z = (r() - 0.5) * 140;
    scene.add(g); out.push({ g, x, z, ph: r() * 6 });
  }
  const ang = (90 - (o.cap ?? 90)) * Math.PI / 180, dx = Math.cos(ang), dz = -Math.sin(ang);
  return { centre: new T.Vector3(), maj: t => { for (const b of out) { const d = (o.vitesse ?? 6) * t;
    b.g.position.set(b.x + dx * d, Math.sin(t * 1.4 + b.ph) * 0.4, b.z + dz * d); b.g.rotation.y = Math.atan2(-dz, dx); b.g.rotation.x = Math.sin(t * 1.1 + b.ph) * 0.05; } } };
}
function catapultes(T, scene, o, hauteur, cible) {
  const out = [], boules = nuage(T, scene, (o.n || 4) * 2, "boule", "rgba(255,220,120,1)", "rgba(255,60,0,0)", true);
  for (let i = 0; i < (o.n || 4); i++) {
    const g = new T.Group(), bois = new T.MeshLambertMaterial({ color: "#6b4a2b" });
    const base = new T.Mesh(new T.BoxGeometry(5, 1, 3.2), bois); base.position.y = 0.9; g.add(base);
    const bras = new T.Group(), b = new T.Mesh(new T.BoxGeometry(0.4, 7, 0.4), bois); b.position.y = 3.5; bras.add(b); bras.position.y = 1.4; g.add(bras);
    const x = (o.x || 0) + (i - (o.n - 1) / 2) * 16, z = (o.z || 0);
    g.position.set(x, hauteur(x, z), z); g.rotation.y = Math.PI / 2; scene.add(g); out.push({ g, bras, x, z, ph: i * 0.7 });
  }
  return { maj: t => out.forEach((c, i) => {
    const cycle = 2.6, u = ((t + c.ph) % cycle) / cycle; c.bras.rotation.z = u < 0.15 ? -1.2 + u / 0.15 * 2.0 : u < 0.6 ? 0.8 : 0.8 - (u - 0.6) / 0.4 * 2.0;
    for (let k = 0; k < 2; k++) { const s = boules[i * 2 + k], v = ((t + c.ph + k * cycle / 2) % (cycle)) / cycle;
      const p0 = new T.Vector3(c.x, c.g.position.y + 8, c.z), p1 = cible.clone().add(new T.Vector3((i - 1.5) * 18, 6, (k - 0.5) * 20));
      s.visible = v < 0.7; const w = v / 0.7; s.position.lerpVectors(p0, p1, w); s.position.y += Math.sin(w * Math.PI) * 55; s.scale.setScalar(4.5); s.material.opacity = 0.95; }
  }) };
}
function volees(T, scene, depart, cible, n = 60) {
  const m = new T.InstancedMesh(new T.BoxGeometry(1.1, 0.05, 0.05), new T.MeshBasicMaterial({ color: "#2a2420" }), n), r = hasard(77), F = [];
  for (let i = 0; i < n; i++) F.push({ dx: (r() - 0.5) * 50, dz: (r() - 0.5) * 30, ph: r() * 2.2, ex: (r() - 0.5) * 40, ez: (r() - 0.5) * 30 });
  m.frustumCulled = false; scene.add(m);
  const M = new T.Matrix4(), q = new T.Quaternion(), un = new T.Vector3(1, 1, 1), p = new T.Vector3(), p2 = new T.Vector3();
  return { maj: t => { F.forEach((f, i) => { const u = ((t + f.ph) % 2.2) / 2.2;
    const a = new T.Vector3(depart.x + f.dx, depart.y + 2, depart.z + f.dz), b = new T.Vector3(cible.x + f.ex, cible.y + 4, cible.z + f.ez);
    p.lerpVectors(a, b, u); p.y += Math.sin(u * Math.PI) * 40; p2.lerpVectors(a, b, Math.min(1, u + 0.02)); p2.y += Math.sin(Math.min(1, u + 0.02) * Math.PI) * 40;
    q.setFromUnitVectors(new T.Vector3(1, 0, 0), p2.clone().sub(p).normalize()); M.compose(p, q, un); m.setMatrixAt(i, M); }); m.instanceMatrix.needsUpdate = true; } };
}

// ------------------------------------------------------------------ les PLANS (ce que montre chaque plongée)
// chaque recette pose les éléments et renvoie { maj(t), cible(t) → Vector3 (ce que la caméra filme), axe : direction de l'action }
async function recette(T, scene, sc, h) {
  const plan = sc.plan, coul = sc.couleur || "rouge", adv = sc.adversaire || "bleu", N = sc.armee || 160, mod = !!sc.moderne;
  const els = [], ajoute = e => (els.push(e), e);
  const capPlan = sc.cap ?? (plan === "accroche" ? 180 : 270);
  const V = T.Vector3, gv = (sc.variante || 0) * 13, C = sc.composition || {};
  if (plan === "accroche" || plan === "apogee") {
    // A1 : la charge, droit vers la caméra (l'armée vient du nord, la caméra l'attend au sud) ; apogée : parade immense
    const a = ajoute(armee(T, scene, { n: Math.max(N, 260), x: 0, z: -120, cap: 180, vitesse: plan === "apogee" ? 8 : 15, couleur: coul, moderne: mod, graine: 21 + gv }, h));
    for (let i = 0; i < 6; i++) ajoute(bannierePlantee(T, scene, -60 + i * 24, h(-60 + i * 24, 60), 60 + (i % 2) * 8, coul));
    return { els, cible: () => a.tete, axe: new V(0, 0, 1), armee: a };
  }
  if (plan === "chevauchee" || plan === "invasion" || plan === "traversee" || plan === "commerce") {
    const cols = plan === "invasion" ? 3 : 1, a = [];
    const ang = (90 - capPlan) * Math.PI / 180, dir = new V(Math.cos(ang), 0, -Math.sin(ang)), perp = new V(-dir.z, 0, dir.x);
    for (let c = 0; c < cols; c++) {
      const off = (c - (cols - 1) / 2) * 70;
      a.push(ajoute(armee(T, scene, { n: plan === "commerce" ? 40 : Math.round(N / cols), x: -dir.x * 90 + perp.x * off, z: -dir.z * 90 + perp.z * off,
        cap: capPlan, vitesse: plan === "commerce" ? 3 : 14, couleur: plan === "commerce" ? "#8a6a48" : coul, moderne: mod, graine: 31 + c + gv }, h)));
    }
    if (plan === "invasion") {                   // villages qui brûlent au loin
      ajoute(ville(T, scene, { x: dir.x * 260 + perp.x * 120, z: dir.z * 260 + perp.z * 120, rayon: 28, feu: C.feu === false ? null : 0.5, asie: sc.asie_est, graine: 3 + gv }, h));
    }
    return { els, cible: () => a[0].tete, axe: dir, armee: a[0] };
  }
  if (plan === "siege" || plan === "soumission" || plan === "fondation" || plan === "chute") {
    const vi = ajoute(ville(T, scene, { x: 0, z: -40, rayon: 62, asie: sc.asie_est, drapeau: adv, graine: 7 + gv,
      feu: plan === "siege" ? (C.feu ? 0.6 : 0.12) : plan === "chute" ? 0.35 : null,
      porte_a: plan === "soumission" ? 1.6 : null, drapeau_apres: plan === "soumission" ? coul : null, drapeau_a: 2.4 }, h));
    if (plan !== "fondation") {
      const a = ajoute(armee(T, scene, { n: N, x: 0, z: plan === "siege" ? 140 : 170, cap: 0, vitesse: plan === "siege" ? 0.6 : 11,
        arrivee: plan === "soumission" ? 1.4 : null, couleur: coul, moderne: mod, graine: 41 + gv, rangs: 26 }, h));
      if (plan === "siege") {
        ajoute(catapultes(T, scene, { n: 4, x: 0, z: 118 }, h, vi.centre));
        ajoute(volees(T, scene, new V(0, h(0, 130), 130), vi.centre));
      }
      // A10 (13/12) : le plan d'ensemble vise le MILIEU entre la ville et l'armée : on voit les deux
      const mi = new V();
      return { els, cible: () => mi.copy(vi.centre).lerp(a.tete, 0.42), axe: new V(0, 0, -1), ville: vi, armee: a,
        ancres: plan === "chute" ? { chef: () => vi.centre } : null };   // la chute d'une dynastie : son nom sur SA ville
    }
    return { els, cible: () => vi.centre, axe: new V(0, 0, -1), ville: vi };
  }
  if (plan === "bataille") {                     // deux armées qui se chargent et se percutent à t = 1,6 s (C6)
    const choc = 1.7;
    const a = ajoute(armee(T, scene, { n: N, x: -14 * choc - 4, z: 0, cap: 90, vitesse: 14, arrivee: choc, couleur: coul, moderne: mod, graine: 51 + gv, rangs: 18 }, h));
    const b = ajoute(armee(T, scene, { n: Math.round(N * 0.9), x: 14 * choc + 4, z: 0, cap: 270, vitesse: 14, arrivee: choc, couleur: adv, moderne: mod, graine: 52 + gv, rangs: 18 }, h));
    ajoute(volees(T, scene, new V(-120, h(-120, 0), 0), new V(40, h(40, 0), 0), 50));
    return { els, cible: () => new V(0, h(0, 0), 0), axe: new V(1, 0, 0), choc, armee: a, autre: b };
  }
  if (plan === "rassemblement" || plan === "partage" || plan === "traite") {
    const camp = ajoute(campement(T, scene, { n: plan === "traite" ? 4 : 22, rayon: plan === "traite" ? 14 : 38,
      couleurs: plan === "partage" ? ["#c0392b", "#d4a017", "#2e86c1", "#7d3c98"].map(x => x) : null, graine: 61 + gv }, h));
    const caps = plan === "partage" ? [0, 90, 180, 270] : [90, 180, 270, 0, 135];
    const cols = plan === "partage" ? ["rouge", "jaune", "bleu", "violet"] : [coul, coul, coul, coul, coul];
    caps.forEach((c, i) => {
      const ang = (90 - c) * Math.PI / 180, d = new V(Math.cos(ang), 0, -Math.sin(ang));
      // rassemblement : les colonnes ARRIVENT vers le centre ; partage : elles PARTENT du centre dans 4 directions
      const depart = plan === "partage" ? d.clone().multiplyScalar(30) : d.clone().multiplyScalar(-260);
      ajoute(armee(T, scene, { n: Math.round(N / caps.length), x: depart.x, z: depart.z, cap: c, vitesse: plan === "partage" ? 9 : 15,
        arrivee: plan === "rassemblement" ? 13 : null, couleur: cols[i], moderne: mod, graine: 70 + i + gv }, h));
      ajoute(bannierePlantee(T, scene, d.x * 20, h(d.x * 20, d.z * 20), d.z * 20, cols[i]));
    });
    void camp;
    return { els, cible: () => new V(0, h(0, 0), 0), axe: new V(0, 0, -1) };
  }
  if (plan === "couronnement" || plan === "revolte") {
    await prechargerModeles(["personne"]);
    const estrade = new T.Mesh(new T.BoxGeometry(16, 3, 10), new T.MeshLambertMaterial({ color: "#8a5a33" })); estrade.position.set(0, h(0, -10) + 1.5, -10); scene.add(estrade);
    const gens = [];
    if (modelePret("personne")) {
      const chef = modele(T, "personne", { id: "chef", role: "chef" }, 5); chef.position.set(0, estrade.position.y + 1.5, -10); chef.rotation.y = Math.PI / 2; chef.scale.setScalar(1.25); scene.add(chef); gens.push([chef, "parle"]);
      for (let i = 0; i < 10; i++) { const p = modele(T, "personne", { id: `p${i}` }, i * 3 + 1); p.position.set(-14 + (i % 5) * 7, h(0, 6), 8 + Math.floor(i / 5) * 5); p.rotation.y = -Math.PI / 2; scene.add(p); gens.push([p, plan === "revolte" ? "torche" : "repos"]); }
    }
    for (let i = 0; i < 5; i++) ajoute(bannierePlantee(T, scene, -16 + i * 8, estrade.position.y + 1.5, -15, coul));
    let vi = null;
    if (C.decor === "ville") vi = ajoute(ville(T, scene, { x: 0, z: -120, rayon: 58, asie: sc.asie_est, drapeau: coul, graine: 17 + gv }, h));
    else ajoute(campement(T, scene, { n: 26, rayon: 70, z: -20, graine: 19 + gv }, h));
    ajoute(armee(T, scene, { n: N, x: 0, z: 40, cap: 0, vitesse: C.defile ? 4 : 0.3, couleur: coul, moderne: mod, graine: 81 + gv, rangs: 30 }, h));
    els.push({ maj: t => gens.forEach(([g, geste]) => poseAnimal(g, geste, t)) });
    const chef = new V(0, estrade.position.y + 4, -10);
    const vise = new V(0, chef.y, vi ? -40 : 8);
    return { els, cible: () => vise, axe: new V(0, 0, -1), ancres: { chef: () => chef, cible: vi ? () => vi.centre : null } };
  }
  if (plan === "mort" || plan === "enfance" || plan === "epidemie") {
    await prechargerModeles(["personne"]);
    const g = new T.Group(); scene.add(g);
    yourte(T, g, 0, -6, h(0, -6), undefined, plan === "mort");
    if (plan === "mort") {
      ajoute(bannierePlantee(T, scene, 6, h(6, -2), -2, "noir", true));
      ajoute(campement(T, scene, { n: 22, rayon: 60, graine: 23 + gv }, h));
      if (C.campagne) ajoute(armee(T, scene, { n: N, x: 0, z: -150, cap: 0, vitesse: 0.2, couleur: coul, moderne: mod, graine: 25 + gv, rangs: 30 }, h));
    }
    const gens = [];
    if (modelePret("personne")) {
      const n = plan === "enfance" ? 1 : 5;
      for (let i = 0; i < n; i++) { const p = modele(T, "personne", { id: `d${i}` }, i * 5 + 2); const a = Math.PI * (0.15 + i * 0.17);
        p.position.set(Math.cos(a) * 9, h(0, 0), Math.sin(a) * 9 - 2); p.rotation.y = Math.atan2(Math.sin(a), -Math.cos(a)); scene.add(p); gens.push(p); }
    }
    if (plan === "enfance") ajoute(armee(T, scene, { n: 40, x: 60, z: -160, cap: 60, vitesse: 4, couleur: "gris", moderne: mod, graine: 91 + gv }, h));   // le camp qui s'éloigne
    els.push({ maj: t => gens.forEach(g_ => poseAnimal(g_, "repos", t)) });
    const yo = new V(0, h(0, -4) + 6, -4);
    return { els, cible: () => yo, axe: new V(0, 0, -1), ancres: { chef: () => yo } };
  }
  if (plan === "flotte") {
    const b = ajoute(bateaux(T, scene, { n: 16, cap: capPlan, asie: sc.asie_est, vitesse: 5 }));
    return { els, cible: t => new V(0, 0, 0), axe: new V(1, 0, 0), bateaux: b };
  }
  const a = ajoute(armee(T, scene, { n: N, x: -80, z: 0, cap: capPlan, couleur: coul, moderne: mod, graine: 99 + gv }, h));
  return { els, cible: () => a.tete, axe: a.dir };
}

// ------------------------------------------------------------------ la CAMÉRA de chaque plan (règles C1 à C11)
// (13/12, l'auteur : « aucun zoom, un plan global du sujet et de tout ce qui l'entoure », règle A10) : chaque caméra est un
// PLAN D'ENSEMBLE à distance fixe (jamais de poussée vers l'avant), qui glisse doucement sur le côté ; la variante (plan
// déjà joué ailleurs dans la vidéo, règle A9) change le côté d'où l'on filme.
export const LARGES = { charge: [190, 60], travelling: [200, 75], survol: [240, 125], survol_haut: [270, 175], orbite: [240, 95],
  approche: [220, 85], bataille: [210, 80], descente: [230, 110], contre_plongee: [170, 50], lente: [170, 55], defaut: [210, 80] };
const COTES_VAR = [0, -0.75, 0.75, -1.25, 1.25];
function cameraDe(sc, R, h, T) {
  const V = T.Vector3, v = sc.variante || 0, cote = v % 2 ? -1 : 1;
  const [D0, H0] = LARGES[sc.camera] || LARGES.defaut, petit = /^(couronnement|mort|enfance|epidemie|revolte|traite)$/.test(sc.plan);
  const D = petit ? D0 * 0.62 : D0, Hc = petit ? H0 * 0.7 : H0;
  let a0 = COTES_VAR[v % COTES_VAR.length];
  if (sc.camera === "travelling") {                 // de trois quarts devant la colonne (écran vertical), côté sud
    const ax = R.axe; a0 = Math.atan2(ax.x, ax.z) * 0.5 + cote * 0.55;
  }
  return (t, duree) => {
    const c = R.cible(t).clone(), p = new V();
    if (sc.camera === "envol") {                    // fin de l'accroche : on s'élève jusqu'à la carte
      const k = ease.douce(prog(t, 0.6, Math.max(1.5, duree - 0.8))); p.set(c.x + 80, c.y + mix(60, 300, k), c.z + mix(190, 240, k));
    } else {
      const a = a0 + cote * 0.012 * t;              // glissement latéral lent, à distance CONSTANTE
      p.set(c.x + Math.sin(a) * D, c.y + Hc, c.z + Math.cos(a) * D);
      if (sc.camera === "bataille") { const u = t - (R.choc ?? 99); if (u >= 0 && u < 0.7) { const f = 2.2 * (1 - u / 0.7); p.x += Math.sin(u * 70) * f; p.y += Math.cos(u * 55) * f; } }
    }
    // C1 : entrée — la caméra descend doucement du ciel (1 s) ; sortie — elle remonte (0,5 s) vers la carte qui reprend
    const e = sc.plan === "accroche" ? 0 : 1 - ease.sortie(prog(t, 0, 1.0));
    p.y += e * 220; p.z += e * 60;
    if (sc.camera !== "envol") { const s = ease.douce(prog(t, duree - 0.55, 0.55)); p.y += s * 380; p.z += s * 120; }
    else { const s = ease.douce(prog(t, duree - 0.9, 0.9)); p.y += s * 700; }
    const sol = h(p.x, p.z) + 1.8; if (p.y < sol) p.y = sol;             // C11 : jamais sous le sol
    return { p, c };
  };
}

// (13/12, règle B13) les personnes et les peuples DITS dans la phrase, écrits dans la scène sur ce qu'ils désignent
function etiquette(cx, x, y, texte, couleur, dessous = false) {
  cx.save(); cx.font = "800 34px Poppins, sans-serif"; const w = cx.measureText(texte).width + 36, hb = 54;
  const bx = Math.max(24, Math.min(W - 24 - w, x - w / 2)), by = Math.max(300, Math.min(1300, dessous ? y + 70 : y - 120));
  cx.strokeStyle = "rgba(255,255,255,.85)"; cx.lineWidth = 3; cx.beginPath(); cx.moveTo(x, y); cx.lineTo(Math.max(bx + 10, Math.min(bx + w - 10, x)), dessous ? by : by + hb); cx.stroke();
  cx.beginPath(); cx.arc(x, y, 7, 0, 6.283); cx.fillStyle = couleur; cx.fill(); cx.stroke();
  cx.fillStyle = "rgba(12,16,30,.82)"; cx.beginPath(); cx.roundRect(bx, by, w, hb, 14); cx.fill();
  cx.fillStyle = couleur; cx.fillRect(bx, by + 10, 6, hb - 20);
  cx.fillStyle = "#fff"; cx.textBaseline = "middle"; cx.shadowColor = "rgba(0,0,0,.6)"; cx.shadowBlur = 6; cx.fillText(texte, bx + 22, by + hb / 2 + 1);
  cx.restore();
}

// ------------------------------------------------------------------ la scène
export async function creerPlongee(sc, couche, T) {
  const cv = el("canvas", "", couche); cv.width = W; cv.height = H; const cx = cv.getContext("2d");
  const B = BIOMES[sc.biome] || BIOMES.steppe, moment = sc.moment || "jour";
  const scene = new T.Scene(), h = fabriqueHauteur(sc);
  const ciel = await chargerCiel(T, CIELS[moment] || "jour");
  scene.background = ciel || new T.Color(B.brume);
  const brume = new T.Color(moment === "soir" ? "#d9a27a" : moment === "nuit" ? "#26304a" : moment === "aube" ? "#d8b49a" : B.brume);
  scene.fog = new T.Fog(brume, 320, 1900);
  const [cl, fort, ciel_] = LUMIERE[moment] || LUMIERE.jour;
  scene.add(new T.HemisphereLight(0xffffff, 0x6a6a55, ciel_));
  const soleil = new T.DirectionalLight(cl, fort); soleil.position.set(moment === "soir" ? -300 : -160, moment === "soir" ? 90 : 260, 120); scene.add(soleil);
  terrain(T, scene, sc, h);
  const R = await recette(T, scene, sc, h);
  const camera = new T.PerspectiveCamera(sc.focale ?? 50, W / H, 1, 5000), cam = cameraDe(sc, R, h, T);
  const An = R.ancres || {}, ancres = [];
  const vChef = An.chef || (R.armee ? () => R.armee.tete : null), vCible = An.cible || (R.ville ? () => R.ville.centre : R.autre ? () => R.autre.tete : null);
  if (sc.chef && vChef) ancres.push([sc.chef, vChef, "#f5c518"]);
  if (sc.cible && vCible) ancres.push([sc.cible, vCible, "#e74c3c"]);
  const ecran = new T.Vector3();
  // A7 : le nom du lieu et l'année en grand au début (et la vraie direction d'une chevauchée, B2)
  const carton = sc.titre_lieu || sc.annee ? el("div", "carton-lieu", couche,
    `${sc.titre_lieu ? `<b>${echapper(sc.titre_lieu)}</b>` : ""}${sc.annee ? `<i>${echapper(sc.annee)}</i>` : ""}` +
    (sc.direction ? `<span>${/OUEST/.test(sc.direction) ? "⟵ " : ""}${echapper(sc.direction)}${/OUEST/.test(sc.direction) ? "" : " ⟶"}</span>` : "")) : null;
  const flash = el("div", "flash-plongee", couche);
  return (t, duree) => {
    for (const e of R.els) e.maj && e.maj(t);
    const { p, c } = cam(t, duree);
    camera.position.copy(p); camera.lookAt(c); camera.updateMatrixWorld();
    globalThis.__plongee = { p: p.toArray(), c: c.toArray(), plan: sc.plan };
    const Rn = moteurRendu(T); Rn.toneMappingExposure = moment === "nuit" ? 1.4 : 1.05; Rn.render(scene, camera);
    cx.clearRect(0, 0, W, H); cx.drawImage(Rn.domElement, 0, 0, W, H);
    // vignette de cinéma (bords sombres) : l'œil va au centre (C3)
    const g = cx.createRadialGradient(W / 2, H * 0.45, H * 0.25, W / 2, H * 0.45, H * 0.75);
    g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, "rgba(0,0,0,.45)"); cx.fillStyle = g; cx.fillRect(0, 0, W, H);
    const va = borne((t - 1.1) / 0.4) * (1 - borne((t - (duree - 0.7)) / 0.4));
    if (va > 0.01) for (const [txt, f, col] of ancres) {
      ecran.copy(f(t)); ecran.y += 4; ecran.project(camera);
      if (ecran.z > 1 || Math.abs(ecran.x) > 0.95 || Math.abs(ecran.y) > 0.95) continue;
      cx.globalAlpha = va; etiquette(cx, (ecran.x + 1) / 2 * W, (1 - ecran.y) / 2 * H, txt, col, col !== "#f5c518"); cx.globalAlpha = 1;
    }
    flash.style.opacity = String(0.85 * (1 - borne(t / 0.35)));
    if (carton) {
      const a = borne((t - 0.45) / 0.35) * (1 - borne((t - 2.9) / 0.4));
      carton.style.opacity = String(a); carton.style.transform = `translate(-50%, ${(1 - a) * 18}px) scale(${0.96 + 0.04 * a})`;
    }
  };
}
