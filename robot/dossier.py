"""DOSSIER DU SUJET et PROFONDEUR du récit (04/12, l'auteur après la vidéo Nvidia : « aucun effort… il faudrait que la
vidéo aille bien plus profond dans tout ce qui est dit, et que ça serve de leçon pour toutes les futures vidéos »).

Ce qui manquait à la vidéo Nvidia (8 médias, 41 000 caractères d'articles, et pourtant une vidéo creuse) :
  - personne n'expliquait QUI sont les gens (Alice Huang ? Elizabeth Warren ?) ni les mots techniques (« rapport 10-Q ») ;
  - jamais POURQUOI c'est grave (les puces d'IA les plus puissantes, interdites à l'export vers la Chine) ;
  - les révélations des articles (aveux, « j'aurais dû être plus prudent », la question sur Elvis…) à peine effleurées ;
  - aucune suite (ce qui va se passer, les dates).
Remède pour TOUTES les vidéos :
  1. `preparer` : AVANT l'écriture, un grand modèle lit TOUS les articles et prépare un dossier : l'essentiel, pourquoi c'est
     important, qui est qui, les mots à expliquer, le contexte, la chronologie, les points clés notés par importance, les
     vraies citations, la suite. Rien d'inventé : seulement ce que disent les articles.
  2. `consigne` : l'IA qui écrit reçoit le dossier ET des règles de profondeur (chaque personne présentée à sa 1re
     apparition, chaque mot technique expliqué, une phrase « pourquoi c'est important », les points clés tous racontés, la
     suite à la fin) ; un sujet riche donne une vidéo plus longue (75 à 95 s au lieu de 60 à 75 s).
  3. `manques` + `completer` : après l'écriture et la vérification, une IA compare le texte au dossier ; chaque point clé
     oublié, chaque personne ou mot jamais expliqué est AJOUTÉ à sa place dans le récit (puis revérifié par une 2e IA).
  4. Le dossier sert aussi aux IMAGES (gabarits) : fiche « qui est qui » de chaque personne, frise de la chronologie,
     citations, mots expliqués à l'écran.
"""
import re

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

CONSIGNE_MANQUES = """On te donne le texte d'une vidéo (phrases numérotées) et le DOSSIER du sujet.
Dis ce qui MANQUE au texte pour qu'un spectateur qui ne connaît rien au sujet comprenne tout :
- "points" : les numéros des POINTS CLÉS du dossier que le texte ne raconte pas (même dit autrement = raconté) ;
- "personnes" : les noms de personnes CITÉES dans le texte sans qu'on dise qui elles sont ;
- "termes" : les sigles ou mots techniques EMPLOYÉS dans le texte sans être expliqués ;
- "pourquoi" : true si le texte ne dit jamais pourquoi c'est important / grave / étonnant ;
- "suite" : true si le dossier donne une suite et que le texte ne la dit pas.
Réponds uniquement en JSON : {"points": [numéros], "personnes": [...], "termes": [...], "pourquoi": false, "suite": false}"""

RICHE_POINTS = 8          # un dossier avec au moins 8 points clés = un sujet riche : vidéo plus longue et plus fouillée
POINTS_A_COUVRIR = 5      # (11/12, « droit au but ») les 5 points les plus forts (avant : 8, vidéos de 80 à 95 s)
AJOUTS_MAX = 3            # phrases ajoutées au plus par `completer` (la vidéo ne devient pas un catalogue)
PHRASES_MAX = 16          # jamais plus de 16 phrases avec la question (≈ 70 s)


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


def riche(dossier):
    return len((dossier or {}).get("points") or []) >= RICHE_POINTS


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


def consigne(dossier):
    """Règles de PROFONDEUR ajoutées à la consigne d'écriture (toutes les vidéos qui ont un dossier)."""
    if not dossier:
        return ""
    n = min(POINTS_A_COUVRIR, len(dossier.get("points") or []))
    # (11/12, l'auteur : « des vidéos qui vont droit au but ») : même un sujet riche reste à 13-15 phrases (62 à 70 s) : on
    # garde les points clés les plus forts, jamais tout le dossier
    longueur = ("\nSUJET RICHE : reste à 13 à 15 phrases (62 à 70 s) : choisis les points les plus FORTS, laisse le reste."
                if riche(dossier) else "")
    return f"""
PROFONDEUR (règle de la chaîne pour TOUTES les vidéos) : le spectateur ne connaît RIEN au sujet ; à la fin il doit avoir
tout compris et appris quelque chose. Utilise le DOSSIER DU SUJET :
- raconte les {n} premiers POINTS CLÉS du dossier, chacun dans sa phrase (pas en survol : le fait précis, avec son chiffre,
  sa date ou sa citation) ;
- la 1re fois qu'une personne est citée, dis en quelques mots QUI elle est (« Elizabeth Warren, une sénatrice américaine, … ») ;
- chaque sigle ou mot technique est expliqué simplement la 1re fois (« son rapport financier du trimestre ») ou remplacé
  par des mots simples ;
- une phrase dit POURQUOI c'est important (l'enjeu), juste après l'accroche ou le contexte ;
- utilise au moins une VRAIE citation du dossier, entre guillemets « … », avec qui l'a dite ;
- avant la question finale, dis ce qui va se passer ENSUITE (la suite du dossier), si le dossier en donne une ;
- jamais une phrase vague (« des révélations explosives », « une tempête politique ») sans dire LESQUELLES.{longueur}"""


def _manques_locaux(script, dossier):
    """Sans IA : un point clé est « raconté » si la moitié de ses mots importants sont dans le texte ; une personne est
    « expliquée » si sa phrase dit qui elle est (« , une / un / le / la … , »)."""
    dit = " ".join(p.get("ecrit") or "" for p in script["phrases"]).lower()
    mots = lambda t: {m for m in re.findall(r"[a-zà-ÿ0-9]{5,}", t.lower())}
    texte = mots(dit)
    pts = [k for k, p in enumerate((dossier.get("points") or [])[:POINTS_A_COUVRIR])
           if mots(p["fait"]) and len(mots(p["fait"]) & texte) < len(mots(p["fait"])) / 2]
    return {"points": pts, "personnes": [], "termes": [], "pourquoi": False, "suite": False}


def manques(script, dossier, journal=print):
    """Ce qui manque au texte par rapport au dossier : points clés oubliés, personnes et mots jamais expliqués,
    pourquoi, suite. {} si rien ne manque."""
    if not dossier or not dossier.get("points"):
        return {}
    texte = "TEXTE :\n" + "\n".join(f"{k}. {p['ecrit']}" for k, p in enumerate(script["phrases"]))
    texte += "\n\n" + texte_pour_ia(dossier)
    try:
        d, _ = ia.demander_json(CONSIGNE_MANQUES, texte, temperature=0.1, journal=journal)
    except Exception:
        d = _manques_locaux(script, dossier)
    pts = []
    for x in d.get("points") or []:
        try:
            k = int(x)
        except (TypeError, ValueError):
            continue
        if 0 <= k < min(POINTS_A_COUVRIR, len(dossier["points"])) and k not in pts:
            pts.append(k)
    dit = " ".join(p.get("ecrit") or "" for p in script["phrases"])
    out = {"points": pts,
           "personnes": [str(x)[:60] for x in d.get("personnes") or [] if str(x).strip() and str(x).split()[-1] in dit][:4],
           "termes": [str(x)[:40] for x in d.get("termes") or [] if str(x).strip() and str(x) in dit][:4],
           "pourquoi": bool(d.get("pourquoi")) and bool(dossier.get("pourquoi")),
           "suite": bool(d.get("suite")) and bool(dossier.get("suite"))}
    return out if any(out.values()) else {}


def demandes(m, dossier):
    """Les corrections à demander à l'IA qui réécrit (une ligne par manque)."""
    L = []
    for k in m.get("points") or []:
        L.append(f"- AJOUTER une phrase qui raconte ce point clé : {dossier['points'][k]['fait']}")
    qui = {p["nom"]: p["qui"] for p in dossier.get("personnes") or []}
    for nom in m.get("personnes") or []:
        info = next((v for k, v in qui.items() if nom.split()[-1] in k), "")
        L.append(f"- dire QUI est {nom} la 1re fois qu'on le cite" + (f" ({info})" if info else "") +
                 " : réécris cette phrase (dans \"phrases\")")
    expl = {t["terme"]: t["explication"] for t in dossier.get("termes") or []}
    for t in m.get("termes") or []:
        L.append(f"- expliquer « {t} » simplement" + (f" ({expl[t]})" if t in expl else "") + " : réécris cette phrase")
    if m.get("pourquoi"):
        L.append(f"- AJOUTER, juste après le contexte, une phrase qui dit pourquoi c'est important : {dossier['pourquoi']}")
    if m.get("suite"):
        L.append(f"- AJOUTER, juste avant la question finale, une phrase sur la suite : {dossier['suite']}")
    return L


def completer(script, dossier, articles, journal=print):
    """Ajoute à leur place les points clés oubliés, explique les personnes et les mots, ajoute le pourquoi et la suite.
    Renvoie les numéros des phrases nouvelles ou réécrites (à revérifier par une 2e IA), ou []."""
    from . import controle, nombres
    m = manques(script, dossier, journal)
    if not m:
        journal("  📚 profondeur : tout le dossier est raconté")
        return []
    ph = script["phrases"]
    avant = [p["ecrit"] for p in ph]
    texte = "TEXTE :\n" + "\n".join(f"{k}. {p['ecrit']}" for k, p in enumerate(ph))
    texte += "\n\nÀ CORRIGER :\n" + "\n".join(demandes(m, dossier)[:AJOUTS_MAX + 4])
    texte += "\n\n" + texte_pour_ia(dossier)
    texte += "\n\nARTICLES :\n" + "\n\n".join(f"[{a['media']}] {a['titre']}\n{a.get('texte') or a.get('resume') or ''}"
                                              for a in articles)[:12000]
    try:
        d, qui = ia.demander_json(controle.CONSIGNE_REECRIRE, texte, temperature=0.4, journal=journal, grand=True)
    except Exception as e:
        journal(f"  📚 profondeur : complément impossible ({str(e)[:80]})")
        return []
    for k, p in (d.get("phrases") or {}).items() if isinstance(d.get("phrases"), dict) else []:
        try:
            k = int(k)
        except (TypeError, ValueError):
            continue
        if 0 < k < len(ph) - 1 and isinstance(p, dict) and str(p.get("ecrit") or "").strip() \
                and not controle.phrase_absurde(str(p["ecrit"])):
            e = str(p["ecrit"]).strip()
            ph[k].update(ecrit=e, voix=nombres.dire_les_nombres(str(p.get("voix") or e)))
            ph[k].pop("uid", None)
    ajouts = [a for a in d.get("ajouts") or [] if isinstance(a, dict) and str(a.get("voix") or a.get("ecrit") or "").strip()
              and not controle.phrase_absurde(str(a.get("ecrit") or a.get("voix")))
              and len(re.findall(r"[A-Za-zÀ-ÿ]{2,}", str(a.get("ecrit") or a.get("voix")))) >= 5][:max(0, min(AJOUTS_MAX, PHRASES_MAX - len(ph)))]
    for a in sorted(ajouts, key=lambda a: -(int(a["apres"]) if str(a.get("apres", "")).lstrip("-").isdigit() else 999)):
        e = str(a.get("ecrit") or a["voix"]).strip()
        ph.insert(controle.place_ajout(a, ph), dict(voix=nombres.dire_les_nombres(str(a.get("voix") or e)), ecrit=e,
                                                    ecran=str(a.get("ecran") or "")[:24],
                                                    image=str(a.get("image") or script.get("theme_image", "")),
                                                    entite=str(a.get("entite") or "")[:80]))
    nouvelles = [k for k, p in enumerate(ph) if p["ecrit"] not in avant]
    journal(f"  📚 profondeur ({qui}) : {len(m.get('points') or [])} point(s) clé(s) oublié(s), "
            f"{len(m.get('personnes') or [])} personne(s) et {len(m.get('termes') or [])} mot(s) à expliquer"
            f"{', pourquoi' if m.get('pourquoi') else ''}{', suite' if m.get('suite') else ''} → {len(nouvelles)} phrase(s) nouvelle(s)")
    return nouvelles
