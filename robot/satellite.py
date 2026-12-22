"""AVANT / APRÈS plein écran posé sur la phrase qui en parle (scène `satellite` de moteur.js) : côtes noyées calculées par
inondation.py (« Et si la glace fondait ? »)."""
import re

APRES_COUP = re.compile(r"d[ée]g[âa]ts|d[ée]bord|d[ée]truit|ravag|d[ée]vast|inond|submerg|br[ûu]l|hectares|effondr|sinistr|bilan|"
                        r"paysage|vu du ciel|images satellite|zone touch[ée]e|quartiers?|village", re.I)


def appliquer(sb, anim, script, debuts, total):
    """Ajoute la scène « avant / après » (plein écran, 4 à 7 s) sur la phrase qui parle des dégâts, sans gêner un encadré.
    Jamais sur l'accroche (phrase 0) ni sur la question finale."""
    d = anim.get("satellite")
    if not d or not debuts:
        return False
    phrases = script.get("phrases") or []
    n = len(phrases)
    autres = [(s["debut"], s["fin"]) for s in sb.get("scenes") or [] if s.get("type") not in ("carte", "3d", "photo", "fond", "suite")]
    candidates = [i for i in range(1, n - 1) if APRES_COUP.search(phrases[i].get("ecrit", ""))] or list(range(max(1, n // 2), n - 1))
    for i in candidates:
        a = debuts[i]
        b = min(a + 7.0, max(a + 4.0, debuts[i + 1] if i + 1 < len(debuts) else total))
        if b > total - 2 or any(x < b and a < y for x, y in autres):
            continue
        sb["scenes"].append(dict(type="satellite", debut=round(a, 3), fin=round(b, 3), avant=d["avant"], apres=d["apres"],
                                 date_avant=d["date_avant"], date_apres=d["date_apres"], credit=d["credit"],
                                 **{k: d[k] for k in ("texte_avant", "texte_apres") if d.get(k)}))
        sb["scenes"].sort(key=lambda s: s["debut"])
        return True
    return False
