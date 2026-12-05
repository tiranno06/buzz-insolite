"""VRAIES données sur la carte (05/12, choix n° 2 de l'auteur).

Au lieu d'une simple épingle, la carte d'ouverture montre les données officielles de l'événement :
- SÉISME : l'épicentre (ondes qui partent de lui) et les courbes d'INTENSITÉ RESSENTIE (ShakeMap de l'USGS, domaine public) ;
- FEUX : chaque foyer de feu vu par satellite ces 7 derniers jours (NASA FIRMS, VIIRS NOAA-20, données ouvertes).
La carte reste alors à l'échelle de la région (on voit toute la zone touchée) au lieu de plonger jusqu'à la rue.
Tout est téléchargé UNE fois et rangé dans l'animation (`anim["donnees_reelles"]`) : les rendus suivants ne refont rien.
Rien n'est inventé : pas de données officielles = carte habituelle.
"""
import csv
import io
import json
import math
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from .commun import ROBOT_UA

FDSN = "https://earthquake.usgs.gov/fdsnws/event/1/query"
FIRMS = "https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Global_7d.csv"
SEISME = re.compile(r"s[ée]isme|tremblement de terre|secousse|magnitude|earthquake", re.I)
FEU = re.compile(r"feux? de for[êe]t|incendies? (?:de for[êe]t|de v[ée]g[ée]tation|g[ée]ant)|wildfire|hectares? (?:br[ûu]l|parti)|"
                 r"m[ée]gafeu|brasier .{0,30}for[êe]t", re.I)
RAYON_FEU_KM = 120
POINTS_MAX = 450


def _ouvrir(url, delai=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ROBOT_UA}), timeout=delai)


def _json(url, delai=40):
    with _ouvrir(url, delai) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def distance_km(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = map(math.radians, (lat1, lon1, lat2, lon2))
    return 2 * 6371 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))


def simplifier(ligne, pas_deg=0.01):
    """Garde un point tous les `pas_deg` degrés environ (une courbe de 400 points devient ~60 : storyboard léger)."""
    out = []
    for p in ligne:
        if not out or abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) >= pas_deg:
            out.append([round(p[0], 4), round(p[1], 4)])
    if ligne and out[-1] != [round(ligne[-1][0], 4), round(ligne[-1][1], 4)]:
        out.append([round(ligne[-1][0], 4), round(ligne[-1][1], 4)])
    return out if len(out) >= 2 else []


def seisme(lat, lon, alerte=None, journal=print, now=None):
    """Épicentre, magnitude et courbes d'intensité ressentie du plus fort séisme près du lieu (10 derniers jours)."""
    now = now or time.time()
    detail = (alerte or {}).get("detail") if (alerte or {}).get("source") == "USGS" else None
    if not detail:
        debut = datetime.fromtimestamp(now, timezone.utc) - timedelta(days=10)
        q = urllib.parse.urlencode(dict(format="geojson", latitude=round(lat, 3), longitude=round(lon, 3), maxradiuskm=250,
                                        starttime=f"{debut:%Y-%m-%d}", minmagnitude=3.5, orderby="magnitude", limit=1))
        trouves = _json(f"{FDSN}?{q}").get("features") or []
        if not trouves:
            return None
        detail = trouves[0]["properties"]["detail"]
    ev = _json(detail)
    p, (elon, elat, prof) = ev["properties"], ev["geometry"]["coordinates"]
    out = dict(type="seisme", source="USGS", epicentre=[round(elon, 4), round(elat, 4)], magnitude=p.get("mag"),
               profondeur_km=round(prof or 0), contours=[])
    sm = (p.get("products") or {}).get("shakemap") or []
    url = ((sm[0].get("contents") or {}).get("download/cont_mmi.json") or {}).get("url") if sm else None
    if url:
        try:
            for f in _json(url).get("features") or []:
                g, pr = f.get("geometry") or {}, f.get("properties") or {}
                lignes = g.get("coordinates") or []
                if g.get("type") == "LineString":
                    lignes = [lignes]
                lignes = [x for x in (simplifier(l) for l in lignes) if x]
                if lignes and pr.get("value") is not None:
                    out["contours"].append(dict(v=float(pr["value"]), c=pr.get("color") or "#ffaa00", lignes=lignes))
        except Exception as e:
            journal(f"  🗺️ ShakeMap illisible : {str(e)[:80]}")
    out["contours"].sort(key=lambda c: c["v"])
    if out["contours"]:                                   # les courbes à peine ressenties (loin, très découpées) brouillent la carte
        vmax = out["contours"][-1]["v"]
        out["contours"] = [c for c in out["contours"] if c["v"] >= max(2.5, vmax - 3.5)] or out["contours"][-1:]
    pts = [q for c in out["contours"] for l in c["lignes"] for q in l] + [out["epicentre"]]
    out["boite"] = [min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)]
    return out


def feux(lat, lon, journal=print, rayon_km=RAYON_FEU_KM):
    """Foyers de feu vus par satellite (7 derniers jours) à moins de `rayon_km` du lieu. None s'il y en a trop peu."""
    trouves = []
    dlat = rayon_km / 111.0
    dlon = rayon_km / max(10.0, 111.0 * math.cos(math.radians(lat)))
    with _ouvrir(FIRMS, 180) as r:
        lecteur = csv.DictReader(io.TextIOWrapper(r, encoding="utf-8", errors="replace"))
        for x in lecteur:
            try:
                fy, fx = float(x["latitude"]), float(x["longitude"])
            except (KeyError, ValueError):
                continue
            if abs(fy - lat) > dlat or abs(fx - lon) > dlon or distance_km(lat, lon, fy, fx) > rayon_km:
                continue
            if x.get("confidence") == "low":
                continue
            trouves.append([round(fx, 4), round(fy, 4), round(float(x.get("frp") or 1), 1), x.get("acq_date", "")])
    if len(trouves) < 8:
        return None
    trouves.sort(key=lambda p: p[3])                      # dans l'ordre où le satellite les a vus : le feu « avance »
    if len(trouves) > POINTS_MAX:
        pas = len(trouves) / POINTS_MAX
        trouves = [trouves[int(i * pas)] for i in range(POINTS_MAX)]
    xs, ys = [p[0] for p in trouves], [p[1] for p in trouves]
    return dict(type="feux", source="NASA FIRMS", foyers=[p[:3] for p in trouves], nombre=len(trouves),
                jours=sorted({p[3] for p in trouves}), boite=[min(xs), min(ys), max(xs), max(ys)])


def chercher(script, lieu, journal=print):
    """Les vraies données de l'événement (séisme ou feux), ou None. `lieu` = {lat, lon} du lieu de la vidéo."""
    alerte = script.get("alerte") or {}
    texte = " ".join([script.get("titre", ""), script.get("sujet_titre", "")]
                     + [p.get("ecrit", "") for p in script.get("phrases") or []])
    lat = lon = None
    if alerte.get("lat") is not None:
        lat, lon = alerte["lat"], alerte["lon"]
    elif lieu:
        lat, lon = lieu.get("lat"), lieu.get("lon")
    if lat is None or lon is None:
        return None
    try:
        if alerte.get("type") == "seisme" or SEISME.search(texte):
            d = seisme(float(lat), float(lon), alerte, journal)
            if d:
                journal(f"  🗺️ vraies données : séisme M{d['magnitude']} (USGS), {len(d['contours'])} courbes d'intensité")
            return d
        if alerte.get("type") == "feu_de_foret" or FEU.search(texte):
            d = feux(float(lat), float(lon), journal)
            if d:
                journal(f"  🗺️ vraies données : {d['nombre']} foyers de feu vus par satellite (NASA FIRMS)")
            return d
    except Exception as e:
        journal(f"  🗺️ vraies données impossibles : {str(e)[:100]}")
    return None


def appliquer(sb, anim):
    """Pose les données rangées dans `anim["donnees_reelles"]` sur la 1re carte du storyboard : carte régionale (pas de
    plongée jusqu'à la rue), cadrée sur la zone touchée, étiquette et crédit officiels."""
    d = anim.get("donnees_reelles")
    if not d:
        return False
    carte = next((s for s in sb.get("scenes") or [] if s.get("type") == "carte"), None)
    if not carte:
        return False
    carte["donnees"] = d
    carte["plan"] = False
    carte["depart_zoom"] = min(float(carte.get("depart_zoom") or 4), 4)
    carte["marge"] = 1.25
    texte = "INTENSITÉ RESSENTIE" if d["type"] == "seisme" else "FEUX VUS PAR SATELLITE"
    etiqs = carte.setdefault("etiquettes", [])
    if not any(e.get("texte") == texte for e in etiqs):
        etiqs.append(dict(texte=texte, a=1.6, style="rouge" if d["type"] == "feux" else ""))
    credit = "Données : USGS (ShakeMap)" if d["type"] == "seisme" else "Données : NASA FIRMS (satellite NOAA-20)"
    if credit not in (carte.get("mention") or ""):
        carte["mention"] = ((carte.get("mention") or "") + " · " + credit).strip(" ·")
    return True
