"""Textes qui se chevauchent ou sortent de l'écran, SANS IA (12/12, recherche d'outils : idée tirée de Code2Video / ManimCode).

Le moteur sait où il écrit chaque texte : `rendre.mjs --boites` relève, à quelques instants, la boîte de chaque texte de la
page (titre, sous-titres, étiquettes, chapitres…) et de chaque texte dessiné sur un canvas (cartes, planches de motion
design). On en tire trois défauts :
- « chevauchement » : deux textes différents qui se recouvrent (plus de 25 % de la plus petite boîte) ;
- « hors_ecran » : un texte qui dépasse du bord de l'image ;
- « zone_tiktok » : un texte sous la colonne des boutons de TikTok (à droite, au milieu de l'écran), donc caché.
Les émojis seuls (cavaliers, flammes…) sont des dessins, jamais jugés. Deux textes d'un même bloc de la page (lignes des
sous-titres, mot clé dans le titre) ne sont jamais comparés entre eux."""
import json
import os
import re
import subprocess

LARGEUR, HAUTEUR = 1080, 1920
PART_MIN = 0.25                       # part de la plus petite boîte recouverte pour parler de chevauchement
ZONE_BOUTONS = (907, 640, 1550)       # x à partir duquel, entre y = 640 et y = 1550, les boutons de TikTok cachent le texte
# (13/12, recherche « Motion 3D » : aucune règle officielle, on prend la plus stricte des guides, 173 px à droite ; avant 95 px)
MARGE = 4


def _lettres(t):
    return re.sub(r"[^\w]", "", str(t or ""), flags=re.U)


def est_dessin(b):
    """Émoji ou symbole seul (pas de vraie lettre) : un dessin, pas un texte à lire."""
    return len(re.sub(r"[\d\W_]", "", str(b.get("t") or ""), flags=re.U)) < 2


def _aire(b):
    return max(0.0, b["x2"] - b["x1"]) * max(0.0, b["y2"] - b["y1"])


def _inter(a, b):
    return max(0.0, min(a["x2"], b["x2"]) - max(a["x1"], b["x1"])) * max(0.0, min(a["y2"], b["y2"]) - max(a["y1"], b["y1"]))


def _meme_texte(a, b):
    x, y = _lettres(a["t"]).lower(), _lettres(b["t"]).lower()
    return x == y or (x and y and (x in y or y in x))      # contour + remplissage, ombre, texte et son reflet


def analyser(releves):
    """releves = [{t, boites: [...]}] (boites.json) → liste de défauts {type, t, textes, detail}."""
    out, vus = [], set()
    for r in releves or []:
        boites = [b for b in r.get("boites") or [] if not est_dessin(b) and _aire(b) > 30]
        for i, a in enumerate(boites):
            if a["x1"] < -MARGE or a["x2"] > LARGEUR + MARGE or a["y1"] < -MARGE or a["y2"] > HAUTEUR + MARGE:
                cle = ("hors_ecran", a["t"])
                if cle not in vus:
                    vus.add(cle)
                    out.append(dict(type="hors_ecran", t=r["t"], textes=[a["t"]], detail=f"« {a['t'][:40]} » sort de l'écran"))
            x0, ya, yb = ZONE_BOUTONS
            if a["x2"] > x0 + 15 and a["y2"] > ya and a["y1"] < yb and a.get("bloc") not in ("logo",):
                cle = ("zone_tiktok", a["t"])
                if cle not in vus:
                    vus.add(cle)
                    out.append(dict(type="zone_tiktok", t=r["t"], textes=[a["t"]],
                                    detail=f"« {a['t'][:40]} » passe sous les boutons de TikTok (à droite)"))
            for b in boites[i + 1:]:
                if a.get("bloc") and a.get("bloc") == b.get("bloc") and a.get("o") != "canvas":
                    continue
                if _meme_texte(a, b):
                    continue
                petite = min(_aire(a), _aire(b))
                if petite and _inter(a, b) / petite > PART_MIN:
                    cle = ("chevauchement",) + tuple(sorted((a["t"], b["t"])))
                    if cle not in vus:
                        vus.add(cle)
                        out.append(dict(type="chevauchement", t=r["t"], textes=[a["t"], b["t"]],
                                        detail=f"« {a['t'][:30]} » et « {b['t'][:30]} » se chevauchent"))
    return out


def instants(sb, debuts=None):
    """Instants à contrôler : le milieu de chaque phrase (sinon toutes les 3 s), plus 0,5 s après le début de chaque scène."""
    duree = float(sb.get("duree") or 0)
    ts = set()
    if debuts:
        bornes = list(debuts) + [duree]
        ts |= {round((a + b) / 2, 2) for a, b in zip(bornes, bornes[1:]) if b > a}
    else:
        ts |= {round(x * 3.0 + 1.5, 2) for x in range(int(duree // 3))}
    for s in sb.get("scenes") or []:
        if isinstance(s, dict) and isinstance(s.get("debut"), (int, float)):
            ts.add(round(float(s["debut"]) + 0.5, 2))
    return sorted(t for t in ts if 0 < t < duree)


def relever(sb, temps, dossier, racine):
    """Lance le moteur en mode « boîtes » ; renvoie les relevés (liste) ou [] si impossible."""
    os.makedirs(dossier, exist_ok=True)
    f = os.path.join(dossier, "storyboard_boites.json")
    with open(f, "w", encoding="utf-8") as o:
        json.dump(sb, o, ensure_ascii=False)
    r = subprocess.run(["node", os.path.join(racine, "robot", "rendu", "rendre.mjs"), f, dossier, "--boites",
                        ",".join(f"{t:.3f}" for t in temps)], capture_output=True, text=True, timeout=1200)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout)[-300:])
    with open(os.path.join(dossier, "boites.json"), encoding="utf-8") as o:
        return json.load(o)


def phrase_a(t, debuts):
    return max([i for i, a in enumerate(debuts or []) if a <= t] or [None]) if debuts else None
