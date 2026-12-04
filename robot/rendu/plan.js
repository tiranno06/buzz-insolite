// PLAN DU VRAI LIEU (30/11, analyse de 21 vidéos de curioverse.actu, bonnequestion.tv et vudenhaut.fr : leurs cartes montrent
// les VRAIES rues, les vrais bâtiments et les noms des rues, au niveau de la rue ; les nôtres s'arrêtaient à une image satellite
// floue de la NASA, à l'échelle d'un pays). Dessiné par MapLibre GL (BSD) à partir des données OpenStreetMap (ODbL,
// « © OpenStreetMap ») servies gratuitement et sans clé par OpenFreeMap (usage commercial permis) :
//   - mode « plan » (partout dans le monde) : plan sombre, rues claires, noms des rues, bâtiments en relief (hauteurs OSM) ;
//   - mode « photo » (France : IGN, Licence Ouverte 2.0 ; États-Unis : USGS, domaine public) : vraie photo aérienne au
//     mètre près, assombrie, avec les rues et leurs noms par-dessus.
// Rien ne dépend de l'horloge : chaque image place la caméra (centre, zoom, inclinaison, rotation) d'après t, puis attend
// que TOUTES les tuiles soient chargées et dessinées (« idle ») avant la photo : la même seconde donne toujours la même image.
const OFM = "https://tiles.openfreemap.org/planet";
const POLICE = ["Noto Sans Bold"], POLICE_N = ["Noto Sans Regular"];

// vraies photos aériennes GRATUITES et libres pour un usage commercial (sinon : plan seulement)
export function photoAerienne(lon, lat) {
  const france = (lon > -5.6 && lon < 9.9 && lat > 41.2 && lat < 51.3)
    || (lon > -61.9 && lon < -60.7 && lat > 14.3 && lat < 16.6) || (lon > 55.1 && lon < 56 && lat > -21.5 && lat < -20.8);
  if (france) return { tuiles: ["https://data.geopf.fr/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=ORTHOIMAGERY.ORTHOPHOTOS"
    + "&STYLE=normal&TILEMATRIXSET=PM&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}&FORMAT=image/jpeg"], max: 19, credit: "Photo aérienne : IGN" };
  const usa = lon > -125 && lon < -66.5 && lat > 24.3 && lat < 49.5;
  if (usa) return { tuiles: ["https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}"],
    max: 16, credit: "Photo aérienne : USGS" };
  return null;
}

// style du plan : couleurs de la chaîne (bleu nuit, routes claires, jaune pour ce qui compte)
export function stylePlan({ photo = null, nuit = false, masquer = "" } = {}) {
  const fond = nuit ? "#070d1a" : "#0f1a2e", bati = nuit ? "#1c2740" : "#2b3a5a";
  const sources = { osm: { type: "vector", url: OFM, attribution: "© OpenStreetMap · OpenFreeMap" } };
  const couches = [{ id: "fond", type: "background", paint: { "background-color": fond } }];
  if (photo) {
    sources.photo = { type: "raster", tiles: photo.tuiles, tileSize: 256, maxzoom: photo.max, attribution: photo.credit };
    couches.push({ id: "photo", type: "raster", source: "photo",
      paint: { "raster-brightness-max": nuit ? 0.45 : 0.72, "raster-saturation": -0.25, "raster-contrast": 0.08, "raster-fade-duration": 0 } });
  } else {
    couches.push(
      { id: "vert", type: "fill", source: "osm", "source-layer": "landcover", filter: ["in", ["get", "class"], ["literal", ["grass", "wood", "farmland"]]],
        paint: { "fill-color": "#142a26", "fill-opacity": 0.8 } },
      { id: "parc", type: "fill", source: "osm", "source-layer": "park", paint: { "fill-color": "#15302a", "fill-opacity": 0.85 } },
      { id: "quartiers", type: "fill", source: "osm", "source-layer": "landuse", filter: ["in", ["get", "class"], ["literal", ["residential", "commercial", "industrial"]]],
        paint: { "fill-color": "#131f36", "fill-opacity": 0.9 } });
  }
  couches.push(
    { id: "eau", type: "fill", source: "osm", "source-layer": "water", paint: { "fill-color": photo ? "rgba(10,40,80,0.35)" : "#0b2a4a" } },
    { id: "rivieres", type: "line", source: "osm", "source-layer": "waterway", paint: { "line-color": "#16406b", "line-width": 2 } });
  // routes : bordure sombre puis chaussée claire, largeur selon l'importance et le zoom
  const largeur = (k) => ["interpolate", ["exponential", 1.6], ["zoom"], 10, 0.6 * k, 14, 3 * k, 17, 14 * k, 19, 40 * k];
  const classes = [["mineures", ["minor", "service", "track"], 0.55, photo ? "rgba(230,236,248,0.55)" : "#46557a"],
                   ["moyennes", ["secondary", "tertiary"], 0.85, photo ? "rgba(240,244,252,0.75)" : "#6f7fa6"],
                   ["grandes", ["primary", "trunk"], 1.1, photo ? "rgba(255,255,255,0.85)" : "#a4b2d2"],
                   ["autoroutes", ["motorway"], 1.35, photo ? "rgba(255,235,170,0.9)" : "#d9c27a"]];
  for (const [id, cl, k] of classes) couches.push({ id: id + "-bord", type: "line", source: "osm", "source-layer": "transportation",
    filter: ["in", ["get", "class"], ["literal", cl]], layout: { "line-cap": "round", "line-join": "round" },
    paint: { "line-color": "#060b16", "line-width": largeur(k * 1.35), "line-opacity": photo ? 0.35 : 0.9 } });
  for (const [id, cl, k, c] of classes) couches.push({ id, type: "line", source: "osm", "source-layer": "transportation",
    filter: ["in", ["get", "class"], ["literal", cl]], layout: { "line-cap": "round", "line-join": "round" },
    paint: { "line-color": c, "line-width": largeur(k * (photo ? 0.35 : 1)) } });
  couches.push({ id: "rails", type: "line", source: "osm", "source-layer": "transportation", filter: ["==", ["get", "class"], "rail"],
    paint: { "line-color": "#8790a8", "line-width": 1.6, "line-dasharray": [3, 2] } });
  if (!photo) couches.push({ id: "batiments", type: "fill-extrusion", source: "osm", "source-layer": "building", minzoom: 13,
    paint: { "fill-extrusion-color": ["interpolate", ["linear"], ["coalesce", ["get", "render_height"], 8], 0, bati, 60, nuit ? "#2a3a5c" : "#3f5278"],
      "fill-extrusion-height": ["coalesce", ["get", "render_height"], 8], "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0],
      "fill-extrusion-opacity": 0.92, "fill-extrusion-vertical-gradient": true } });
  couches.push(
    { id: "noms-rues", type: "symbol", source: "osm", "source-layer": "transportation_name", minzoom: 13,
      filter: ["in", ["get", "class"], ["literal", ["motorway", "trunk", "primary", "secondary", "tertiary", "minor"]]],
      layout: { "symbol-placement": "line", "text-field": ["coalesce", ["get", "name:fr"], ["get", "name:latin"], ["get", "name"], ["get", "ref"]],
        "text-font": POLICE_N, "text-size": ["interpolate", ["linear"], ["zoom"], 13, 22, 17, 32], "text-max-angle": 30, "text-padding": 6 },
      paint: { "text-color": "#e8eefc", "text-halo-color": "#070d1a", "text-halo-width": 2.4 } },
    { id: "noms-lieux", type: "symbol", source: "osm", "source-layer": "place", maxzoom: 15,
      // le nom déjà porté par notre épingle n'est pas écrit une 2e fois (« LOS A●Los Angeles »)
      filter: ["all", ["in", ["get", "class"], ["literal", ["city", "town", "village", "suburb", "quarter", "neighbourhood"]]],
        ["!=", ["downcase", ["coalesce", ["get", "name:latin"], ["get", "name"]]], String(masquer).toLowerCase()],
        ["!=", ["downcase", ["coalesce", ["get", "name:fr"], ["get", "name"]]], String(masquer).toLowerCase()]],
      layout: { "text-field": ["coalesce", ["get", "name:fr"], ["get", "name:latin"], ["get", "name"]], "text-font": POLICE,
        "text-size": ["interpolate", ["linear"], ["zoom"], 8, 26, 14, 40], "text-transform": "uppercase", "text-letter-spacing": 0.08 },
      paint: { "text-color": "#ffffff", "text-halo-color": "#070d1a", "text-halo-width": 3 } });
  return { version: 8, glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf", sources, layers: couches,
    light: { anchor: "map", position: [1.4, 210, 35], color: "#ffffff", intensity: 0.42 } };
}

// la carte est créée UNE fois par scène ; vue(t) renvoie une promesse tenue quand l'image est entièrement dessinée
export async function creerPlan(conteneur, { lon, lat, nuit = false, photo = true, masquer = "" } = {}) {
  const maplibregl = globalThis.maplibregl;
  if (!maplibregl) throw new Error("MapLibre absent");
  const aerienne = photo ? photoAerienne(lon, lat) : null;
  const div = document.createElement("div");
  div.style.cssText = "position:absolute;inset:0;width:1080px;height:1920px";
  conteneur.appendChild(div);
  const carte = new maplibregl.Map({ container: div, style: stylePlan({ photo: aerienne, nuit, masquer }), center: [lon, lat], zoom: 12,
    interactive: false, attributionControl: false, fadeDuration: 0, preserveDrawingBuffer: true, antialias: true,
    pixelRatio: 1, maxPitch: 70, renderWorldCopies: false, crossSourceCollisions: false });
  await new Promise((ok, ko) => { carte.once("load", ok); carte.once("error", e => ko(e.error || e)); setTimeout(() => ko(new Error("plan : délai")), 45000); });
  const pret = () => new Promise(ok => {
    if (carte.loaded() && carte.areTilesLoaded() && !carte.isMoving()) return requestAnimationFrame(() => ok());
    const fini = setTimeout(ok, 20000);                     // jamais bloqué : au pire l'image part avec ce qui est chargé
    carte.once("idle", () => { clearTimeout(fini); ok(); });
  });
  return {
    carte, credit: aerienne ? `${aerienne.credit} · Carte © OpenStreetMap` : "Carte © OpenStreetMap · OpenFreeMap",
    vue: async ({ zoom, pitch = 0, bearing = 0, centre = [lon, lat], padding }) => {
      carte.jumpTo({ center: centre, zoom, pitch, bearing, padding });
      carte.triggerRepaint();
      await pret();
    },
    projeter: (ll) => { const p = carte.project(ll); return [p.x, p.y]; },
  };
}
