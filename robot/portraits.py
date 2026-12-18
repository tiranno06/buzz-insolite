"""Portraits d'époque des personnages des vidéos d'histoire (12/12, proposition n° 12 de l'auteur).

Pour chaque PERSONNE centrale d'une phrase (champ "personne" écrit par la grande IA, recit.py), la première fois qu'elle est
citée : l'image principale de sa page Wikipédia FR, gardée SEULEMENT si Wikimedia Commons la dit du DOMAINE PUBLIC ou CC0
(licence relue fichier par fichier : jamais une photo protégée ni « CC BY-NC »). Petite vignette (360 px) rangée dans le
script (`script["_portraits"]` = {numéro de phrase: {data, nom, dates, credit}}), dessinée en médaillon par moteur.js.
Réseau seulement sur GitHub (ou PORTRAITS=1) ; 3 portraits au plus par vidéo.
"""
import base64
import json
import os
import re
import urllib.parse
import urllib.request

UA = "BuzzInsoliteRobot/1.0 (robot de videos educatives ; depot GitHub buzz-insolite)"
LIBRE = re.compile(r"public domain|domaine public|^pd\b|^pd-|cc0", re.I)
MAXI = 3
CREDIT = "Portraits : Wikimedia Commons (domaine public)"


def actif():
    v = os.environ.get("PORTRAITS")
    return v == "1" or (v != "0" and bool(os.environ.get("GITHUB_ACTIONS")))


def _json(url, lire=None):
    if lire:
        return lire(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def licence_libre(meta):
    """Vrai si les métadonnées Commons disent domaine public ou CC0 (et rien de « non commercial »)."""
    lic = " ".join(str((meta.get(k) or {}).get("value") or "") for k in ("LicenseShortName", "License", "UsageTerms"))
    return bool(LIBRE.search(lic.strip())) and not re.search(r"\bnc\b|non.?commercial", lic, re.I)


def image_de(titre, lire=None, telecharger=None):
    """{data, credit, fichier} du portrait libre de la page Wikipédia FR `titre`, sinon None."""
    q = urllib.parse.urlencode(dict(action="query", prop="pageimages", piprop="name", titles=titre, format="json", redirects=1))
    d = _json(f"https://fr.wikipedia.org/w/api.php?{q}", lire)
    nom = next((p.get("pageimage") for p in (d.get("query") or {}).get("pages", {}).values() if p.get("pageimage")), None)
    if not nom:
        return None
    q = urllib.parse.urlencode(dict(action="query", titles=f"File:{nom}", prop="imageinfo", iiprop="extmetadata|url",
                                    iiurlwidth=360, format="json"))
    d = _json(f"https://commons.wikimedia.org/w/api.php?{q}", lire)
    info = next((p.get("imageinfo", [{}])[0] for p in (d.get("query") or {}).get("pages", {}).values() if p.get("imageinfo")), None)
    if not info or not licence_libre(info.get("extmetadata") or {}):
        return None
    url = info.get("thumburl") or info.get("url")
    if not url or not re.search(r"\.(jpe?g|png)$", url.split("?")[0], re.I):
        return None
    if telecharger:
        brut = telecharger(url)
    else:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            brut = r.read()
    if not brut or len(brut) > 600_000:
        return None
    typ = "png" if url.lower().split("?")[0].endswith(".png") else "jpeg"
    return dict(data=f"data:image/{typ};base64," + base64.b64encode(brut).decode("ascii"), fichier=nom, credit=CREDIT)


def _dates(nom, script):
    w = (script.get("_wikidata") or {})
    for k, v in w.items():
        if nom.lower() in k.lower() or k.lower() in nom.lower():
            n, m = v.get("naissance"), v.get("mort")
            if n and m:
                return f"{n[0]} – {m[0]}"
    return ""


def chercher(script, sujet=None, journal=print, lire=None, telecharger=None):
    """Remplit script["_portraits"] (déjà fait = rien) ; jamais bloquant."""
    if "_portraits" in script:
        return script["_portraits"]
    out = {}
    if lire is None and not actif():
        return out
    vus = set()
    for i, p in enumerate(script.get("phrases") or []):
        nom = str(p.get("personne") or "").strip()
        if not nom or nom.lower() in vus or len(out) >= MAXI:
            continue
        from .histoire import nomme_dans               # (18/12) personne du plan mais pas NOMMÉE dans la phrase : pas de portrait
        if not nomme_dans(nom, p.get("ecrit")):
            continue
        vus.add(nom.lower())
        titre = p.get("entite") if str(p.get("entite") or "").lower() == nom.lower() else nom
        try:
            im = image_de(titre, lire, telecharger)
        except Exception:
            im = None
        if im:
            out[str(i)] = dict(im, nom=nom[:28], dates=_dates(nom, script))
    script["_portraits"] = out
    journal(f"  🖼️ portraits d'époque (domaine public) : {', '.join(v['nom'] for v in out.values()) or 'aucun'}")
    return out
