"""DOSSIER DU SUJET : AVANT l'écriture, un grand modèle lit toutes les sources et prépare l'essentiel, le pourquoi, qui est qui, les
mots à expliquer, le contexte, la chronologie, les points clés notés, les vraies citations. Rien d'inventé : seulement ce que
disent les sources. Donné à l'IA qui écrit (recit.py) et au squelette des événements (squelette.py)."""

from . import ia

CONSIGNE = """Tu es documentaliste pour une chaîne TikTok. On te donne des articles (presse, ou encyclopédie pour l'histoire et la science) sur UN sujet.
Prépare le DOSSIER du sujet, SEULEMENT avec ce que disent les articles (rien d'inventé, rien de supposé), EN FRANÇAIS :
- "essentiel" : le fait central en 1 phrase simple ;
- "pourquoi" : pourquoi c'est important ou pourquoi ça fait réagir, en 1 ou 2 phrases simples (l'enjeu, ce qui est grave
  ou étonnant), avec un chiffre des articles si possible ;
- "personnes" : chaque personne ou organisation qui compte dans l'histoire : {"nom", "qui": qui c'est en 8 mots au plus,
  compris par un ado de 15 ans (« sénatrice américaine, elle l'accuse de mentir »), "emoji"} (jamais le nom d'une victime
  ni d'un mineur : mets alors « une victime », « un adolescent ») ;
- "termes" : chaque sigle ou mot technique que le grand public ne comprend pas : {"terme", "explication": 10 mots au plus} ;
- "contexte" : 2 à 4 faits de fond qui aident à comprendre (ce qu'est l'entreprise, la loi, le lieu, l'historique), avec
  leurs chiffres ;
- "chronologie" : les étapes datées, dans l'ordre : {"quand": « mardi 1er décembre », « 2022 », « 21 h 40 », "fait": 8 mots} ;
- "points" : les 8 à 14 faits CLÉS de l'histoire, chacun DIFFÉRENT, du plus important au moins important :
  {"fait": une phrase, "importance": 1 à 10} (révélations, aveux, accusations, réactions, chiffres, décisions) ;
- "citations" : les phrases VRAIMENT prononcées, copiées telles quelles des articles (traduites en français si besoin) :
  {"texte", "auteur"} ;
- "suite" : ce qui va se passer ensuite (prochaine étape, date limite, sanction possible), ou "".
Réponds uniquement en JSON : {"essentiel":…, "pourquoi":…, "personnes":[…], "termes":[…], "contexte":[…],
"chronologie":[…], "points":[…], "citations":[…], "suite":…}"""

def _liste(x, n=20):
    return [e for e in (x if isinstance(x, list) else []) if e][:n]


def nettoyer(d):
    """Dossier propre : champs attendus, textes coupés, points triés par importance."""
    d = d if isinstance(d, dict) else {}
    out = {"essentiel": str(d.get("essentiel") or "").strip()[:300], "pourquoi": str(d.get("pourquoi") or "").strip()[:400],
           "suite": str(d.get("suite") or "").strip()[:300]}
    out["personnes"] = [dict(nom=str(p.get("nom") or "").strip()[:60], qui=str(p.get("qui") or "").strip()[:90],
                             emoji=str(p.get("emoji") or "👤").strip()[:8])
                        for p in _liste(d.get("personnes"), 10) if isinstance(p, dict) and str(p.get("nom") or "").strip()]
    out["termes"] = [dict(terme=str(p.get("terme") or "").strip()[:40], explication=str(p.get("explication") or "").strip()[:120])
                     for p in _liste(d.get("termes"), 8) if isinstance(p, dict) and str(p.get("terme") or "").strip()
                     and str(p.get("explication") or "").strip()]
    out["contexte"] = [str(c).strip()[:250] for c in _liste(d.get("contexte"), 5) if str(c).strip()]
    out["chronologie"] = [dict(quand=str(c.get("quand") or "").strip()[:30], fait=str(c.get("fait") or "").strip()[:80])
                          for c in _liste(d.get("chronologie"), 10) if isinstance(c, dict) and str(c.get("quand") or "").strip()
                          and str(c.get("fait") or "").strip()]
    pts = []
    for p in _liste(d.get("points"), 16):
        if isinstance(p, str):
            p = {"fait": p, "importance": 5}
        if isinstance(p, dict) and str(p.get("fait") or "").strip():
            try:
                imp = max(1, min(10, int(float(p.get("importance") or 5))))
            except (TypeError, ValueError):
                imp = 5
            pts.append(dict(fait=str(p["fait"]).strip()[:250], importance=imp))
    out["points"] = sorted(pts, key=lambda p: -p["importance"])
    out["citations"] = [dict(texte=str(c.get("texte") or "").strip().strip("«»\"“”‘’ ")[:200], auteur=str(c.get("auteur") or "").strip()[:60])
                        for c in _liste(d.get("citations"), 6) if isinstance(c, dict) and len(str(c.get("texte") or "").strip()) >= 8]
    return out


def preparer(sujet, articles, journal=print):
    """Dossier du sujet (dict), ou {} si aucune IA ne répond (l'écriture se fait alors comme avant)."""
    from .ecrire import _articles_texte
    texte = f"SUJET : {sujet.get('titre', '')}\nCE QU'ON SAIT : {sujet.get('resume', '')}\n\nARTICLES :\n{_articles_texte(articles, 24000)}"
    try:
        d, qui = ia.demander_json(CONSIGNE, texte, temperature=0.2, max_tokens=5000, journal=journal, grand=True)
    except Exception as e:                                          # sans dossier, la vidéo se fait quand même
        journal(f"  dossier du sujet impossible ({str(e)[:100]}) : écriture sans dossier")
        return {}
    d = nettoyer(d)
    journal(f"  📚 dossier du sujet ({qui}) : {len(d['points'])} point(s) clé(s), {len(d['personnes'])} personne(s), "
            f"{len(d['termes'])} mot(s) à expliquer, {len(d['chronologie'])} date(s), {len(d['citations'])} citation(s)")
    return d


def texte_pour_ia(dossier):
    """Le dossier écrit pour l'IA qui rédige (bloc « DOSSIER DU SUJET »)."""
    if not dossier:
        return ""
    L = ["DOSSIER DU SUJET (préparé d'après les articles) :", f"L'ESSENTIEL : {dossier.get('essentiel', '')}",
         f"POURQUOI C'EST IMPORTANT : {dossier.get('pourquoi', '')}"]
    if dossier.get("personnes"):
        L.append("QUI EST QUI : " + " ; ".join(f"{p['nom']} = {p['qui']}" for p in dossier["personnes"]))
    if dossier.get("termes"):
        L.append("MOTS À EXPLIQUER : " + " ; ".join(f"{t['terme']} = {t['explication']}" for t in dossier["termes"]))
    if dossier.get("contexte"):
        L.append("CONTEXTE : " + " ; ".join(dossier["contexte"]))
    if dossier.get("chronologie"):
        L.append("CHRONOLOGIE : " + " ; ".join(f"{c['quand']} : {c['fait']}" for c in dossier["chronologie"]))
    if dossier.get("points"):
        L.append("POINTS CLÉS (du plus important au moins important) :")
        L += [f"  {k}. {p['fait']}" for k, p in enumerate(dossier["points"])]
    if dossier.get("citations"):
        L.append("VRAIES CITATIONS : " + " ; ".join(f"« {c['texte']} » ({c['auteur']})" for c in dossier["citations"]))
    if dossier.get("suite"):
        L.append(f"ET MAINTENANT : {dossier['suite']}")
    return "\n".join(L)

