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


DROITE, GAUCHE, REDUIT_MIN = 900, 44, 0.62        # place d'une planche : à gauche des boutons ; jamais réduite de plus de 38 %
CENTRE = 540


def _planches(sb):
    for s in sb.get("scenes") or []:
        if isinstance(s, dict) and s.get("type") in ("explication", "calque"):
            for pl in s.get("planches") or []:
                if isinstance(pl, dict) and isinstance(pl.get("debut"), (int, float)) and isinstance(pl.get("fin"), (int, float)):
                    d = float(s.get("debut") or 0)
                    yield pl, d + float(pl["debut"]), d + float(pl["fin"])


def resserrer(sb, releves):
    """(26/12, Terre, Lune, Cannes : 12 textes sous les boutons de TikTok, signalés mais jamais réparés) chaque planche dont un texte
    dépasse est réduite et glissée vers la gauche, juste ce qu'il faut, d'après les boîtes MESURÉES. Renvoie le nombre de planches."""
    n = 0
    for pl, a, b in _planches(sb):
        bs = [x for r in releves or [] if a + 0.4 <= r["t"] < b for x in r.get("boites") or [] if x.get("p") and not est_dessin(x)]
        ya, yb = ZONE_BOUTONS[1:]
        if not any((x["x2"] > DROITE + 7 and x["y2"] > ya and x["y1"] < yb) or x["x2"] > LARGEUR - 20 or x["x1"] < 20 for x in bs):
            continue
        x1, x2 = min(x["x1"] for x in bs), max(x["x2"] for x in bs)
        k = max(REDUIT_MIN, min(1.0, (DROITE - GAUCHE) / max(1.0, x2 - x1)))
        g, d = CENTRE + k * (x1 - CENTRE), CENTRE + k * (x2 - CENTRE)
        dx = min(0.0, DROITE - d)
        if g + dx < GAUCHE:
            dx = max(dx, GAUCHE - g) if d + GAUCHE - g <= DROITE + 7 else dx
        avant = pl.get("serre") or dict(k=1.0, dx=0.0)       # 2e tour : par-dessus le premier réglage
        neuf = dict(k=round(k * avant["k"], 3), dx=round(k * avant["dx"] + dx, 1))
        if neuf != avant:
            pl["serre"] = neuf
            n += 1
    return n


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
    for _pl, a, b in _planches(sb):                      # (26/12) la caméra avance : une planche est la plus large à la fin
        ts |= {round(a + (b - a) * f, 2) for f in (0.5, 0.97) if b - a > 0.6}
    sorties = [b for _pl, _a, b in _planches(sb)]        # une planche qui s'en va grossit une demi-seconde : on regarde juste après
    ts = {next((round(b + 0.65, 2) for b in sorties if b < t < b + 0.6), t) for t in ts}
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
