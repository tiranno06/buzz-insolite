"""OpenHistoricalMap (18/12, demande de l'auteur) : lieux HISTORIQUES datés, données sous licence CC0.

OpenHistoricalMap (openhistoricalmap.org) est la carte collaborative du passé : chaque ville, chaque lieu y a une date
de début et de fin (start_date / end_date). On l'interroge par son API Overpass officielle pour retrouver une ville
citée dans le récit qui n'est ni dans GeoNames (villes d'aujourd'hui) ni dans Pleiades (Antiquité) — par exemple
une ville médiévale disparue — en préférant celle qui EXISTAIT à l'année racontée.

- Seulement sur les machines de GitHub (ou avec OHM=1) : les tests restent sans réseau ; le site refuse parfois les
  robots (protection Cloudflare vue depuis une session Claude le 18/12) : dans ce cas on s'en passe, sans contournement.
- Réponses gardées en cache (~/.cache/buzz-ohm) : un nom n'est demandé qu'une fois.
- Nom de robot clair (User-Agent), jamais déguisé en navigateur ; 1 requête à la fois, 20 s au plus.
"""
import json
import os
import re
import urllib.parse
import urllib.request

API = "https://overpass-api.openhistoricalmap.org/api/interpreter"
UA = "CurieuseTerreRobot/1.0 (videos d'histoire ; donnees OpenHistoricalMap CC0)"
CACHE = os.path.expanduser("~/.cache/buzz-ohm")
CREDIT = "Lieux historiques : OpenHistoricalMap (CC0)"
_REFUS = {"n": 0}


def actif():
    return bool(os.environ.get("GITHUB_ACTIONS") or os.environ.get("OHM")) and _REFUS["n"] < 2


def annee_de(date):
    """« -0332-05 » → -332 (année « astronomique » d'OSM : -0332 = 333 av. J.-C.) ; « 1206 » → 1206 ; sinon None."""
    m = re.match(r"\s*(-?)(\d{1,4})", str(date or ""))
    if not m:
        return None
    a = int(m.group(2))
    return -a - 1 if m.group(1) else a


def _requete(nom):
    n = str(nom).replace('"', "").strip()
    q = (f'[out:json][timeout:20];(node["place"]["name"="{n}"];node["place"]["name:fr"="{n}"];'
         f'node["place"]["name:en"="{n}"];node["place"]["name:la"="{n}"];);out 30;')
    req = urllib.request.Request(API, data=urllib.parse.urlencode({"data": q}).encode(),
                                 headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        brut = r.read()
    if not brut.strip().startswith(b"{"):            # page de protection (Cloudflare) : refus, on n'insiste pas
        raise RuntimeError("réponse non JSON (accès refusé aux robots)")
    return json.loads(brut).get("elements") or []


def elements(nom):
    """Lieux d'OpenHistoricalMap portant ce nom (cache, puis l'API)."""
    cle = re.sub(r"[^\w-]+", "_", str(nom).lower())[:80]
    fichier = os.path.join(CACHE, cle + ".json")
    try:
        with open(fichier, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        pass
    if not actif():
        return []
    try:
        els = _requete(nom)
    except Exception as e:
        _REFUS["n"] += 1
        print(f"  🗺️ OpenHistoricalMap indisponible ({str(e)[:80]})")
        return []
    els = [dict(lat=e.get("lat"), lon=e.get("lon"), tags={k: v for k, v in (e.get("tags") or {}).items()
                                                          if k in ("name", "name:fr", "place", "start_date", "end_date")})
           for e in els if e.get("lat") is not None]
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(fichier, "w", encoding="utf-8") as fh:
            json.dump(els, fh, ensure_ascii=False)
    except OSError:
        pass
    return els


def choisir(els, annee=None):
    """Le lieu qui existait à l'année dite d'abord (début ≤ année ≤ fin), puis le plus important (ville > bourg)."""
    rang = {"city": 0, "town": 1, "village": 2}

    def note(e):
        t = e.get("tags") or {}
        a0, a1 = annee_de(t.get("start_date")), annee_de(t.get("end_date"))
        existe = annee is None or ((a0 is None or a0 <= annee) and (a1 is None or annee <= a1))
        return (0 if existe else 1, 0 if a0 is not None else 1, rang.get(t.get("place"), 3))
    return min(els, key=note) if els else None


def lieu(nom, annee=None):
    """{nom, lat, lon, source} d'un lieu historique d'OpenHistoricalMap, ou None."""
    e = choisir(elements(nom), annee)
    if not e:
        return None
    return dict(nom=str(nom).strip(), lat=round(float(e["lat"]), 3), lon=round(float(e["lon"]), 3), source="ohm")
