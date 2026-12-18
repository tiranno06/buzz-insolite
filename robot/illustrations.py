"""Banque d'ILLUSTRATIONS HISTORIQUES (18/12, priorité 3 du prompt de ChatGPT validé par l'auteur).

Pour les grands moments d'une vidéo d'histoire (bataille, siège, couronnement, chute, conquête : `sc["evenement"]` posé par
robot/cinema.py), une œuvre d'art ANCIENNE de Wikimedia Commons : tableau, gravure, miniature, mosaïque, fresque… gardée
SEULEMENT si :
  - sa licence est le domaine public ou CC0 (relue fichier par fichier, jamais « non commercial ») ;
  - c'est bien une ŒUVRE (mots du titre / de la description : painting, tableau, engraving, miniature…), jamais une photo ;
  - son titre ou sa description nomme un des noms propres DITS dans la phrase (« Siege of Baghdad 1258 ») ;
  - sa date de création est connue (l'écran dit « Vision d'artiste · 1850 » : jamais présentée comme une image de l'époque).
3 au plus par vidéo, petite image (480 px) rangée dans le script (`script["_illustrations"]` = {phrase: {data, titre, date,
auteur, fichier}}) → `sc["tableau"]` de la carte, dessiné comme un tableau qui flotte, lent zoom (Ken Burns) ;
auteur et licence partent dans la description TikTok (aucune source à l'écran). Réseau seulement sur GitHub (ou
ILLUSTRATIONS=1) ; jamais bloquant.
"""
import base64
import json
import os
import re
import urllib.parse
import urllib.request

from .portraits import UA, licence_libre

MAXI = 3
CREDIT = "Illustrations : œuvres du domaine public, Wikimedia Commons"
OEUVRE = re.compile(r"\b(painting|peinture|tableau|oil on canvas|huile sur toile|engraving|gravure|etching|eau-forte|"
                    r"lithograph|lithographie|miniature|manuscript|manuscrit|illumination|fresco|fresque|mosaic|mosaique|"
                    r"woodcut|xylograph|drawing|dessin|tapestry|tapisserie|chronicle|chronique|codex|illustration)\b", re.I)
PHOTO = re.compile(r"\b(photo|photograph|photographie|selfie|museum interior|ruins today)\b", re.I)
MOT_TYPE = {"bataille": "battle", "siege": "siege", "couronnement": "coronation", "chute": "fall", "conquete": "conquest"}


def actif():
    v = os.environ.get("ILLUSTRATIONS")
    return v == "1" or (v != "0" and bool(os.environ.get("GITHUB_ACTIONS")))


def _json(url, lire=None):
    if lire:
        return lire(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def _plat(t):
    import unicodedata
    t = unicodedata.normalize("NFD", str(t or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def squelette(t):
    """Forme simplifiée pour comparer un nom français et sa forme étrangère : sans accents, sans h, sans lettres doublées,
    sans s final (« Bagdad » ↔ « Baghdad », « Mongols » ↔ « Mongol »)."""
    t = re.sub(r"h", "", _plat(t))
    t = re.sub(r"(.)\1+", r"\1", t)
    return re.sub(r"s\b", "", t)


def _texte_meta(meta):
    return re.sub(r"<[^>]+>", " ", " ".join(str((meta.get(k) or {}).get("value") or "")
                                             for k in ("ObjectName", "ImageDescription", "Categories")))


def annee_oeuvre(meta):
    """Année de création de l'œuvre (DateTimeOriginal, sinon une année de 3 ou 4 chiffres), ou None."""
    d = re.sub(r"<[^>]+>", " ", str((meta.get("DateTimeOriginal") or {}).get("value") or ""))
    m = re.search(r"\b(1[0-9]{3}|[5-9][0-9]{2}|20[0-2][0-9])\b", d)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(\d{1,2})(?:th|e|ème)[ -](?:century|siecle|siècle)", d, re.I)
    return (int(m.group(1)) - 1) * 100 + 50 if m else None


def oeuvre_valable(titre_fichier, meta, noms):
    """(vrai, raison) : œuvre ancienne libre qui nomme un des noms de la phrase."""
    if not licence_libre(meta):
        return False, "licence"
    texte = titre_fichier + " " + _texte_meta(meta)
    if PHOTO.search(texte) and not OEUVRE.search(titre_fichier):
        return False, "photo"
    if not OEUVRE.search(texte):
        return False, "pas une œuvre"
    p = squelette(texte)
    if not any(len(n) >= 4 and squelette(n) in p for n in noms):
        return False, "ne nomme pas la scène"
    if annee_oeuvre(meta) is None:
        return False, "date inconnue"
    return True, ""


def chercher_oeuvre(noms, mot_type, annee=None, lire=None, telecharger=None):
    """La 1re œuvre valable trouvée par la recherche de Commons, ou None."""
    q = " ".join([mot_type] + list(noms)[:2] + ([str(abs(annee))] if isinstance(annee, int) and annee > 0 else []))
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(
        action="query", generator="search", gsrsearch=q + " filetype:bitmap", gsrnamespace=6, gsrlimit=12,
        prop="imageinfo", iiprop="extmetadata|url", iiurlwidth=480, format="json"))
    d = _json(url, lire)
    pages = sorted(((d.get("query") or {}).get("pages") or {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        ok, _ = oeuvre_valable(p.get("title", ""), meta, noms)
        if not ok:
            continue
        u = info.get("thumburl") or info.get("url")
        if not u or not re.search(r"\.(jpe?g|png)$", u.split("?")[0], re.I):
            continue
        if telecharger:
            brut = telecharger(u)
        else:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                brut = r.read()
        if not brut or len(brut) > 700_000:
            continue
        typ = "png" if u.lower().split("?")[0].endswith(".png") else "jpeg"
        auteur = re.sub(r"<[^>]+>", "", str((meta.get("Artist") or {}).get("value") or "")).strip()[:60]
        return dict(data=f"data:image/{typ};base64," + base64.b64encode(brut).decode("ascii"),
                    fichier=p.get("title", "")[5:], date=annee_oeuvre(meta), auteur=auteur or "auteur inconnu")
    return None


def chercher(anim, script, journal=print, lire=None, telecharger=None):
    """Pose `sc["tableau"]` sur les cartes dont la scène historique a son œuvre ; mémoire dans script["_illustrations"]."""
    from . import plans_histoire as P
    deja = script.get("_illustrations")
    if deja is None:
        deja = {}
        if lire is not None or actif():
            ph = script.get("phrases") or []
            for sc in anim.get("scenes") or []:
                ev = sc.get("evenement")
                if not ev or len(deja) >= MAXI or not str(ev.get("phrase", "")).isdigit():
                    continue
                k = int(ev["phrase"])
                if k >= len(ph):
                    continue
                noms = [n for n in P.noms_propres(ph[k]["ecrit"]) if len(n) >= 4]
                if not noms:
                    continue
                try:
                    o = chercher_oeuvre(noms, MOT_TYPE.get(ev.get("type"), "history"), sc.get("annee"), lire, telecharger)
                except Exception as e:
                    journal(f"  🖼️ illustration introuvable ({e})")
                    o = None
                if o:
                    deja[str(k)] = o
        script["_illustrations"] = deja
        journal(f"  🖼️ œuvres d'art anciennes : {len(deja)} ({', '.join(o['fichier'][:40] for o in deja.values()) or 'aucune'})")
    for sc in anim.get("scenes") or []:
        ev = sc.get("evenement") or {}
        o = deja.get(str(ev.get("phrase")))
        sc.pop("tableau", None)
        if o and sc.get("type") == "carte":
            sc["tableau"] = dict(data=o["data"], date=o.get("date"), phrase=ev["phrase"],
                                 credit=f"Œuvre : {o.get('auteur') or 'auteur inconnu'} ({o.get('date') or 's.d.'}), domaine public, Wikimedia Commons")
    return anim


def credits(script):
    """Lignes de crédit pour la description TikTok (auteur + titre de chaque œuvre)."""
    return [f"{o.get('auteur') or 'auteur inconnu'}, « {o.get('fichier', '')} » ({o.get('date') or 's.d.'}), domaine public"
            for o in (script.get("_illustrations") or {}).values()]
