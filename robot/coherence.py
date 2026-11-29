"""COHÉRENCE DE L'HISTOIRE (29/11, l'auteur après Gizeh r10 : « plus on a fait de corrections, plus la cohérence et l'histoire
des événements sont de moins en moins bonnes » ; « que ce régressement ne se reproduise plus sur les futures vidéos »).

Constat : chaque correction réglait UN défaut, mais rien ne vérifiait que la vidéo racontait toujours la MÊME histoire que son
texte. r10 : le bus percutait le camion (le texte : un conducteur de voiture), le bus ne brûlait pas (« les flammes atteignent
des bus »), la voiture coupable roulait à la fin, les ambulances / le bulldozer / la police jamais vus quand on en parle,
un plan de 38 s, aucune épingle sur la carte, aucun chiffre du bilan, 3 questions, « le bilan s'aligne à 31 morts ».

Ce fichier est le dernier mot sur la cohérence, quel que soit le chemin qui a fabriqué la scène (modèle fixe, scénario de
l'IA, IA réalisatrice, critique, règles physiques) :
- `corriger_texte(script)` : avant la voix (une seule question, à la fin ; tournures fautives connues) ;
- `corriger(script)` : sur la reconstitution, AVANT les règles physiques (qui percute = celui que le texte nomme, ce que le
  texte dit brûler brûle, renforts quand le texte en compte plusieurs, la caméra va sur ce dont on parle, chiffres du bilan
  affichés) ;
- `examiner(sb, script)` : sur le storyboard final ; tout écart restant est un problème GRAVE (jamais 100/100).
Le rejeu de Gizeh (tests/test_coherence.py, données réelles de la r10) refait ces contrôles à CHAQUE changement du code :
une régression est vue avant d'arriver sur une vraie vidéo.
"""
import re

VEHICULES = ("voiture", "camion", "citerne", "bus", "moto", "camionnette", "taxi", "police", "ambulance", "pompiers", "bulldozer")
# qui percute, d'après les mots de la phrase qui raconte le choc (le 1er trouvé l'emporte)
QUI_PERCUTE = (("voiture", r"\b(?:voiture|automobile|conducteur|conductrice|automobiliste|berline|4x4|suv)\b"),
               ("moto", r"\b(?:moto|motard|scooter)\b"), ("bus", r"\b(?:bus|autocar|car de)\b"),
               ("camion", r"\b(?:camion|poids lourd|semi-remorque)\b"))
CHOC = r"percut|heurt|collision|percuté|est entré en collision|a embouti|a foncé"
FEU = r"flamme|feu\b|embras|br[ûu]l|incendi|calcin"
# ce que le texte cite et que la caméra doit montrer à cette phrase
CITES = (("ambulance", r"ambulance|secours|blessés? (?:sont|ont été) (?:pris|évacu|transport)"),
         ("pompiers", r"pompier|camion[s]? de pompiers|soldats du feu"),
         ("police", r"polic|gendarm|arrêt[ée]|interpell"),
         ("bulldozer", r"bulldozer|engin|d[ée]blay|d[ée]panneuse|grue"))
UNITES_BILAN = r"morts?|décès|victimes?|blessés?|personnes?|ambulances?|véhicules?|voitures?|maisons?|habitants?|familles?|disparus?"
# tournures fautives déjà vues (une par ligne : motif → remplacement)
TOURNURES = ((r"\bbilan s['’]aligne à\b", "bilan s'élève à"), (r"\bbilan s['’]établit désormais à\b", "bilan s'élève désormais à"),
             (r"\bs['’]aligne à (\d)", r"s'élève à \1"))
PROTEGES = ("bouchon", "circulation", "trafic")


def _p(t):
    return str(t or "").lower()


def _phrases(script):
    return [_p(p.get("ecrit") or p.get("voix")) for p in script.get("phrases") or []]


def _scenes3d(anim):
    return [sc for sc in (anim or {}).get("scenes") or [] if sc.get("type") == "3d"]


def _scene_de(anim, i):
    """Scène 3D qui « joue » la phrase i (la 3D reste à l'écran sous les scènes « suite »)."""
    s3 = _scenes3d(anim)
    avant = [sc for sc in s3 if min(sc.get("phrases") or [99]) <= i]
    return (avant or s3 or [None])[-1]


# ------------------------------------------------------------------------------------------------------------ le texte
def question_finale(script):
    """La question de la carte finale = la DERNIÈRE question dite (sans « Dis-le en commentaire », déjà sur la carte)."""
    ph = script.get("phrases") or []
    q = next((p.get("ecrit") or "" for p in reversed(ph) if "?" in (p.get("ecrit") or "")), "") or script.get("question") or ""
    q = re.sub(r"\s*dis[- ]le (?:nous )?en commentaires?\s*[!.]*\s*$", "", q, flags=re.I).strip()
    return q


CONSIGNE_SANS_QUESTION = """Cette phrase d'une vidéo d'actualité est une question posée au public AU MILIEU de la vidéo. Il ne doit
y avoir qu'UNE question, à la fin. Remplace-la par UNE phrase d'information de même longueur, tirée UNIQUEMENT des articles
(un fait précis : témoignage, détail du lieu, conséquence), sans question ni tutoiement, au présent, en français simple.
Réponds uniquement en JSON : {"ecrit": "phrase avec les nombres en chiffres", "voix": "même phrase, nombres en lettres"}"""


def corriger_texte(script, journal=print, duree_min=62.0, articles=None):
    """Avant la voix : tournures fautives connues ; UNE seule question au public, à la fin (r10 : « Qu'aurais-tu fait… ? » au
    milieu, puis « tu en penses quoi ? », puis une 3e question sur la carte)."""
    from . import commun, controle
    n = 0
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix"):
            for motif, rempl in TOURNURES:
                nouveau = re.sub(motif, rempl, p.get(k) or "", flags=re.I)
                if nouveau != (p.get(k) or ""):
                    p[k] = nouveau; n += 1
    ph = script.get("phrases") or []
    for i in range(len(ph) - 2, 0, -1):                # jamais la 1re (accroche) ni la dernière
        e = ph[i].get("ecrit") or ""
        if "?" in e and re.search(r"\b(?:tu|toi|te|t['’]|ton|ta|tes|vous)\b", e, re.I):
            reste = [q for j, q in enumerate(ph) if j != i]
            if controle.duree_estimee(reste) >= duree_min:
                commun.retirer_phrase(script, i); n += 1
                journal(f"  📏 cohérence : question au public au milieu de la vidéo retirée (« {e[:60]} »)")
            elif articles:                             # trop court sans elle : une phrase d'INFORMATION à la place
                try:
                    from . import ecrire, ia
                    textes = "\n\n".join(str(a.get("texte") or "")[:2500] for a in articles[:5])
                    d, _ = ia.demander_json(CONSIGNE_SANS_QUESTION, f"PHRASE : {e}\n\nARTICLES :\n{textes}",
                                            temperature=0.3, max_tokens=300, journal=lambda *a: None)
                    nouveau = str(d.get("ecrit") or "").strip()
                    if nouveau and "?" not in nouveau and len(nouveau.split()) >= 5:
                        ph[i].update(ecrit=nouveau, voix=str(d.get("voix") or nouveau).strip())
                        ecrire.verifier(script, articles, journal, seulement=[i])   # vérifiée par une 2e IA
                        n += 1
                        journal(f"  📏 cohérence : question du milieu remplacée par une information (« {nouveau[:60]} »)")
                except Exception as ex:
                    journal(f"  cohérence : question du milieu gardée ({str(ex)[:60]})")
    script["question"] = question_finale(script) or script.get("question")
    return n


# ---------------------------------------------------------------------------------------------- la reconstitution
def _qui_percute(textes):
    """Type du véhicule qui percute d'après le texte (celui qui est nommé autour du mot « percute »), ou None."""
    for t in textes:
        for m in re.finditer(CHOC, t):
            autour = t[max(0, m.start() - 90): m.end() + 30]
            for type_, motif in QUI_PERCUTE:
                if re.search(motif, autour):
                    if type_ == "camion" and re.search(r"percut\w* (?:le|un) camion", autour):
                        continue                      # « percuté le camion » : le camion est la CIBLE
                    if type_ == "bus" and re.search(r"percut\w* (?:le|un) bus", autour):
                        continue
                    return type_
    return None


def corriger(script, journal=print):
    """Rend la reconstitution fidèle au texte (avant les règles physiques, qui passent ensuite). Renvoie les corrections."""
    anim = script.get("animation") or {}
    textes = _phrases(script)
    faits = []
    n = len(textes)
    # 1. QUI PERCUTE : celui que le texte nomme (r10 : « bus heurter citerne » alors que le texte accuse un conducteur)
    attendu = _qui_percute(textes)
    for sc in _scenes3d(anim):
        objets = sc.setdefault("objets", [])
        types = {o.get("id"): o.get("type") for o in objets}
        for a in sc.get("actions") or []:
            if a.get("faire") != "heurter" or not attendu:
                continue
            if types.get(a.get("objet")) in (attendu, "taxi" if attendu == "voiture" else attendu):
                continue
            bon = next((o for o in objets if o.get("type") == attendu and o.get("id") != a.get("cible")
                        and not str(o.get("id")).startswith(PROTEGES)), None)
            if not bon:                                # créé à la place de l'ancien (même voie, même position de départ)
                ancien = next((o for o in objets if o.get("id") == a.get("objet")), {})
                bon = {k: v for k, v in ancien.items() if k in ("voie", "position", "x", "z", "sens")}
                bon.update(id=f"{attendu}_choc", type=attendu, role=f"la {attendu} qui percute" if attendu in ("voiture", "moto") else "")
                objets.append(bon)
            faits.append(f"choc : {types.get(a.get('objet'))} → {attendu} (le texte nomme {attendu})")
            a["objet"] = bon["id"]
            types[bon["id"]] = attendu
    # 2. CE QUE LE TEXTE DIT BRÛLER BRÛLE (r10 : « les flammes atteignent des bus » et le bus restait intact)
    for i, t in enumerate(textes[1:n - 1], start=1):
        if not re.search(FEU, t):
            continue
        sc = _scene_de(anim, i)
        if not sc:
            continue
        for mot, type_ in ((r"\bbus\b|autocar", "bus"), (r"\bmotos?\b", "moto"), (r"\bvoitures?\b", "voiture"), (r"\bcamions?\b", "camion")):
            if not re.search(mot, t):
                continue
            k = 0
            for o in sc.get("objets") or []:
                if o.get("type") != type_ or str(o.get("id")).startswith(PROTEGES):
                    continue
                if any(a.get("objet") == o["id"] and a.get("faire") in ("bruler", "exploser") for a in sc.get("actions") or []):
                    continue
                sc.setdefault("actions", []).append(dict(objet=o["id"], faire="bruler", phrase=i, duree=1.0, retard=0.4 + 0.5 * k))
                faits.append(f"feu : « {o['id']} » brûle à la phrase {i} (le texte le dit)"); k += 1
    # 3. RENFORTS : « 40 ambulances » = plusieurs ambulances à l'écran (4 au plus), arrivées une à une
    for i, t in enumerate(textes[1:n - 1], start=1):
        for type_, motif in (("ambulance", r"(\d+)\s+ambulances"), ("pompiers", r"(\d+)\s+(?:camions de pompiers|véhicules de pompiers)"),
                             ("police", r"(\d+)\s+(?:voitures|véhicules) de police")):
            m = re.search(motif, t)
            sc = _scene_de(anim, i) if m else None
            if not sc:
                continue
            existants = [o for o in sc.get("objets") or [] if o.get("type") == type_]
            if not existants:
                continue
            modele = existants[0]
            act = next((a for a in sc.get("actions") or [] if a.get("objet") == modele["id"] and a.get("faire") == "avancer"), None)
            for k in range(len(existants), min(4, int(m.group(1)))):
                nouveau = dict(modele, id=f"{modele['id']}{k + 1}", position=float(modele.get("position") or -80) - 14 * k)
                sc["objets"].append(nouveau)
                if act:
                    sc["actions"].append(dict(act, objet=nouveau["id"], retard=float(act.get("retard") or 0) + 0.7 * k,
                                              vers_position=float(act.get("vers_position") or -40) - 11 * k))
                faits.append(f"renfort : {nouveau['id']} ({m.group(0)})")
    # 4. LA CAMÉRA VA SUR CE DONT ON PARLE (r10 : ambulances, bulldozer, police minuscules ou hors champ)
    for i, t in enumerate(textes[1:n - 1], start=1):
        sc = _scene_de(anim, i)
        if not sc:
            continue
        for type_, motif in CITES:
            if not re.search(motif, t):
                continue
            enleves = {a.get("objet") for a in sc.get("actions") or [] if a.get("faire") == "disparaitre"
                       and int(a.get("phrase") if str(a.get("phrase")).isdigit() else 99) <= i}
            o = next((x for x in sc.get("objets") or [] if x.get("type") == type_ and x.get("id") not in enleves), None)
            if o:
                sc.setdefault("suivis", {})[str(i)] = o["id"]
                faits.append(f"caméra : phrase {i} → {o['id']}")
                break
    # 4 bis. « colonnes de fumée noire » : la fumée devient épaisse et sombre (r10 : presque invisible)
    for i, t in enumerate(textes[1:n - 1], start=1):
        if re.search(r"fum[ée]e noire|colonnes? de fum[ée]e|panache|nuage (?:noir|de fum[ée]e)|fum[ée]e (?:épaisse|dense)", t):
            sc = _scene_de(anim, i)
            if sc and not sc.get("fumee_dense"):
                sc["fumee_dense"] = True; faits.append("fumée épaisse et noire (le texte la décrit)")
    # 5. LE BILAN EN CHIFFRES (r10 : 31 morts, 21 blessés, 40 ambulances jamais affichés)
    vus = {re.sub(r"\D", "", str(e.get("texte") or "")) for sc in anim.get("scenes") or [] for e in sc.get("etiquettes") or []
           if isinstance(e, dict)}
    vus |= {re.sub(r"\D", "", str(sc.get("valeur") or "")) for sc in anim.get("scenes") or []}
    for i, t in enumerate(textes[1:n - 1], start=1):
        for m in re.finditer(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b(?:\s+(?:sont|ont été|sont mortes|ont péri)?\s*(blessée?s?|tuée?s?|mortes?|disparue?s?|évacuée?s?))?", t):
            if m.group(1) in vus:
                continue
            mot = m.group(3) or m.group(2)
            mot = {"blessées": "blessés", "blessée": "blessé", "tuées": "tués", "mortes": "morts"}.get(mot, mot)
            sc = next((s for s in anim.get("scenes") or [] if i in (s.get("phrases") or []) and s.get("type") in ("3d", "suite", "carte")), None)
            if not sc:
                continue
            sc.setdefault("etiquettes", []).append(dict(texte=f"{m.group(1)} {mot.upper()}", phrase=i, style="rouge" if re.match(r"mort|décès|victime|tué", mot) else ""))
            vus.add(m.group(1)); faits.append(f"chiffre affiché : {m.group(0)}")
    for f in faits:
        journal(f"  📏 cohérence : {f}")
    return faits


# ----------------------------------------------------------------------------------------- l'examen du storyboard final
def examiner(sb, script, duree_max_plan=9.5):
    """Écarts entre le storyboard FINAL et le texte. [] = la vidéo raconte la même histoire que son texte."""
    pbs = []
    textes = _phrases(script)
    n = len(textes)
    scenes = sb.get("scenes") or []
    tous_objets, actions = {}, []
    for sc in scenes:
        if sc.get("type") != "3d":
            continue
        for o in sc.get("objets") or []:
            tous_objets[o["id"]] = o.get("type")
        if not sc.get("accroche"):                     # l'accroche rejoue le moment fort à l'avance : hors chronologie
            actions += [dict(a, _t=float(sc.get("debut") or 0) + float(a.get("a") or 0)) for a in sc.get("actions") or []]
        cam = sc.get("camera") or []
        debuts = [float(c["a"]) for c in cam[::2]]
        if not sc.get("accroche"):
            fin = float(sc.get("fin") or 0) - float(sc.get("debut") or 0)
            bornes = debuts + [fin]
            long = max((b - a for a, b in zip(bornes, bornes[1:])), default=0)
            if long > duree_max_plan:
                pbs.append(f"plan de {long:.0f} s sans coupure (8 s au plus)")
    attendu = _qui_percute(textes)
    for a in actions:
        if a.get("faire") == "heurter" and attendu and tous_objets.get(a.get("objet")) not in (attendu, "taxi"):
            pbs.append(f"c'est {tous_objets.get(a.get('objet'))} qui percute, le texte dit {attendu}")
    for a in actions:                                   # un véhicule accidenté ne repart jamais
        if a.get("faire") == "avancer":
            casse = [b["_t"] for b in actions if b.get("objet") == a.get("objet") and b.get("faire") in
                     ("heurter", "bruler", "exploser", "se_coucher") and b["_t"] < a["_t"] - 0.5]
            cible = [b["_t"] for b in actions if b.get("cible") == a.get("objet") and b["_t"] < a["_t"] - 0.5]
            if (casse or cible) and not str(a.get("objet")).startswith(PROTEGES):
                pbs.append(f"« {a.get('objet')} » repart après l'accident")
    for i, t in enumerate(textes[1:n - 1], start=1):
        if re.search(FEU, t) and re.search(r"\bbus\b", t) and any(v == "bus" for v in tous_objets.values()):
            if not any(tous_objets.get(a.get("objet")) == "bus" and a.get("faire") in ("bruler", "exploser") for a in actions):
                pbs.append("le texte dit que le bus brûle, il ne brûle pas")
                break
    questions = [i for i, t in enumerate(textes) if "?" in t]
    if len(questions) > 1 or (questions and questions[-1] != n - 1):
        pbs.append(f"{len(questions)} questions dans la vidéo (une seule, à la fin)")
    for sc in scenes:
        if sc.get("type") == "carte" and not sc.get("points") and not sc.get("cadrer_zones") and (script.get("lieu") or sc.get("lieux")):
            pbs.append("carte sans épingle sur le lieu")
    if sb.get("viseur_heure") is None and any(sc.get("accroche") for sc in scenes):
        pass                                            # (l'horloge est cachée sans heure connue)
    affiches = " ".join(str(e.get("texte") or "") for sc in scenes for e in sc.get("etiquettes") or [] if isinstance(e, dict))
    affiches += " " + " ".join(str(sc.get("valeur") or "") for sc in scenes)
    for i, t in enumerate(textes[1:n - 1], start=1):
        for m in re.finditer(rf"\b(\d{{1,6}})\s+({UNITES_BILAN})\b", t):
            if m.group(1) not in re.findall(r"\d+", affiches):
                pbs.append(f"chiffre du bilan jamais affiché : {m.group(0)}")
    return list(dict.fromkeys(pbs))
