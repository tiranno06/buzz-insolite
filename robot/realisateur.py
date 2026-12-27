"""Du story-board de la niche (histoire.py, explication.py) au dessin : `pour_rendu` traduit les numéros de phrases en
secondes, `rendre` dessine la vidéo (robot/rendu, réparti sur plusieurs machines GitHub, un morceau par phrase), `apercus`
donne des images fixes, `evenements_sonores` place les bruitages."""
import json
import os
import re
import subprocess

from .commun import RACINE

BASES = ("carte", "photo", "fond", "explication", "plongee")                    # décors qui restent à l'écran (le moteur pose le reste par-dessus)


PICTOS = [(("volcan", "supervolcan", "éruption", "magma", "caldeira", "lave"), "🌋"), (("capteur", "surveill", "sismograph"), "📡"),
          (("geyser", "fumerolle", "vapeur"), "♨️"), (("récolte", "agricol", "famine", "culture"), "🌾"),
          (("température", "refroid", "réchauff", "climat"), "🌡️"), (("séisme", "tremblement"), "📳"), (("police", "gendarm", "arrestation", "arrêté par", "arrêtée par", "arrêtés par", "interpell"), "🚔"), (("hôpital", "médec", "santé", "malade", "soin"), "🏥"),
          (("tribunal", "juge", "procès", "condamn", "justice"), "⚖️"), (("pluie", "orage", "inond"), "🌧️"), (("vent", "tempête", "rafale"), "💨"), (("défilé", "parade", "fête", "ballon"), "🎈"), (("neige", "froid", "gel"), "❄️"),
          (("feu", "incendie", "brûl", "flamme"), "🔥"), (("voiture", "route", "accident", "camion"), "🚗"), (("avion", "vol ", "aéroport"), "✈️"),
          (("bateau", "navire", "mer ", "cargo"), "🚢"), (("argent", "euro", "prix", "dollar", "coût"), "💶"), (("école", "élève", "université", "étud"), "🎓"),
          (("femme", "fille"), "👩"), (("enfant", "bébé"), "👶"), (("loi", "décret", "règle", "interdi"), "📜"), (("téléphone", "message", "réseau"), "📱"),
          (("jeu vidéo", "jeux vidéo", "console", "gta"), "🎮"), (("animal", "chien", "chat"), "🐾"), (("guerre", "armée", "soldat", "militaire"), "🪖"),
          (("vote", "élection", "président", "gouvernement"), "🏛️"), (("question", "et toi"), "💬")]


# ------------------------------------------------------------------ numéros de phrases → secondes (après la voix)
def _etiquette(script):
    """« HISTOIRE », « ET SI… ? », sinon le nom de la chaîne (Réglages → Ma chaîne)."""
    from . import niches
    if script.get("etiquette") or script.get("format") in niches.ETIQUETTES:
        return script.get("etiquette") or niches.ETIQUETTES[script["format"]]
    from .commun import reglages
    return str((reglages().get("chaine") or {}).get("nom") or "Curieuse Terre").upper()


# ------------------------------------------------------------------ bruitages des reconstitutions (sons/reconstitution, CC0)
EFFETS = {"choc": ("choc.mp3", 0.85), "explosion": ("explosion.mp3", 1.0), "debris": ("debris.mp3", 0.5),
          "feu": ("feu.mp3", 0.30), "sirene": ("sirene.mp3", 0.22),
          # (28/11) ambiances des décors et cris des animaux, tous CC0 (sons/reconstitution/LICENCES.md)
          "foule": ("foule.mp3", 0.16), "applaudissements": ("applaudissements.mp3", 0.2), "oiseaux": ("oiseaux.mp3", 0.12),
          "riviere": ("riviere.mp3", 0.14), "vent": ("vent.mp3", 0.12), "marteau": ("marteau.mp3", 0.6), "fusee": ("fusee.mp3", 0.6),
          "chien": ("chien.mp3", 0.45), "chat": ("chat.mp3", 0.45), "mouton": ("mouton.mp3", 0.4), "vache": ("vache.mp3", 0.4),
          "cheval": ("cheval.mp3", 0.3), "tambours": ("tambours.mp3", 0.28),
          "impact": ("impact.mp3", 0.55)}   # (18/12) impact grave fabriqué par le robot (scènes historiques, flash)


def _sons_spectacle(sb):
    """(22/12) sons des grandes scènes : de vrais bruits de la scène (tambours, vent, explosion…), jamais de « ding » ni de woosh."""
    out = []
    for sc in sb.get("scenes") or []:
        if sc.get("type") != "spectacle":
            continue
        d, f = float(sc["debut"]), float(sc["fin"])
        st, ph = sc.get("style"), sc.get("phase")
        if sc.get("boucle"):                             # sous la question : rien ne couvre la voix
            continue
        L = {"bataille": [("tambours", 0.1, 6.0)] + ([("choc", 1.0, 0)] if ph != "face" else []),
             "ville": [("marteau", 0.3, 5.0), ("foule", 0.6, 5.0)], "ocean": [("vent", 0.1, 6.5)] + ([("riviere", 0.2, 6.5)] if ph != "calme" else []),
             "volcan": ([("explosion", min(1.1, (f - d) * 0.28), 0), ("debris", 2.0, 0)] if ph == "explosion" else [("vent", 0.2, 5.0)] if ph == "calme" else [("feu", 0.1, 6.0)]),
             "seisme": [("impact", 0.35, 0), ("debris", 0.7, 0)], "galeres": [("riviere", 0.1, 6.0), ("tambours", 0.2, 6.0)],
             "fouilles": [("vent", 0.1, 5.0)], "moulage": [],
             "soleil": [("vent", 0.3, 6.0)] if ph in ("gel", "nuit") else [], "descente": [], "temps": [],
             "lune": [("impact", 0.1, 0), ("debris", 0.6, 0)] if (sc.get("etat") or {}).get("dechire", [1])[0] == 0 else [("vent", 0.2, 5.0)]}
        if (sc.get("etat") or {}).get("abandon"):
            L["ville"] = [("vent", 0.2, 6.0)]
        for son, dt, du in L.get(st, []):
            if d + dt < f - 0.3:
                out.append(dict(son=son, t=round(d + dt, 2), **({"duree": round(min(du, f - d - dt), 2)} if du else {})))
    return out


def sons_histoire(sb):
    """(12/12, Mongols) cartes d'histoire : tambours de guerre sous une bataille racontée (épingle ⚔️), galop des
    cavaliers quand une flèche de conquête part ; jamais deux fois le même son à moins de 6 s, 6 sons au plus."""
    out = _sons_spectacle(sb)
    if not sb.get("histoire") and not any(s.get("histoire") for s in sb.get("scenes") or []):
        return out
    # (13/12, règles E1 à E3) son de chaque PLONGÉE : galop, tambours, feu, foule, vent
    SONS_PLANS = {"accroche": ["cheval"], "chevauchee": ["cheval"], "invasion": ["cheval", "feu"], "apogee": ["cheval", "foule"],
                  "traversee": ["cheval", "riviere"], "soumission": ["cheval"], "bataille": ["tambours", "choc"], "siege": ["tambours", "feu"],
                  "rassemblement": ["foule", "cheval"], "couronnement": ["foule"], "revolte": ["foule", "feu"], "mort": ["vent"],
                  "enfance": ["vent"], "partage": ["vent"], "chute": ["feu", "vent"], "epidemie": ["vent"], "flotte": ["vent"],
                  "fondation": ["marteau"], "commerce": ["vent"], "traite": ["vent"]}
    scenes = sb.get("scenes") or []
    for i, sc in enumerate(scenes):
        if sc.get("type") != "plongee":
            continue
        d = float(sc.get("debut") or 0)
        f = next((float(x["debut"]) for x in scenes[i + 1:] if x.get("type") in BASES), float(sb.get("duree") or d + 4))
        for j, son in enumerate(SONS_PLANS.get(sc.get("plan"), [])):
            t = d + 0.15 + (1.7 if son == "choc" else 0.0)
            if son == "choc" and sc.get("plan") == "bataille":
                out.append(dict(son="choc", t=round(d + 1.7, 2)))
            elif t < f - 0.3:
                out.append(dict(son=son, t=round(t, 2), duree=round(min(6.5, f - t), 2)))
    for sc in scenes:
        if sc.get("type") != "carte" or sc.get("boucle"):
            continue
        d, f = float(sc.get("debut") or 0), float(sc.get("fin") or 0)
        if any(p.get("bataille") for p in sc.get("points") or []):
            out.append(dict(son="tambours", t=round(d + 0.3, 2), duree=round(min(7.5, f - d), 2)))
        elif sc.get("fleches"):
            t = d + float(sc["fleches"][0].get("a") or 1.0)
            out.append(dict(son="cheval", t=round(t, 2), duree=round(min(4.0, f - t), 2)))
    # (18/12, P7 du prompt de ChatGPT) chaque scène historique a son son, et une entrée « flash » un impact grave
    SONS_EVT = {"bataille": [("tambours", 0.0, 5.0), ("choc", 1.4, 0)], "siege": [("tambours", 0.0, 5.0), ("impact", 2.8, 0)],
                "conquete": [("cheval", 0.0, 3.5)], "couronnement": [("impact", 0.0, 0), ("foule", 0.2, 3.5)],
                "chute": [("impact", 0.0, 0), ("vent", 0.3, 4.0)]}
    for sc in scenes:
        if sc.get("type") != "carte":
            continue
        d, f = float(sc.get("debut") or 0), float(sc.get("fin") or 0)
        if sc.get("transition") == "flash" and d > 0.5:
            out.append(dict(son="impact", t=round(d, 2)))
        ev = sc.get("evenement") or {}
        for son, dt, du in SONS_EVT.get(ev.get("type"), []):
            if son == "impact" and ev.get("type") == "siege" and not ev.get("pris"):
                continue
            t = d + float(ev.get("a") or 0.4) + dt
            if t < f - 0.2:
                out.append(dict(son=son, t=round(t, 2), **({"duree": round(min(du, f - t), 2)} if du else {})))
    garde = []
    for e in sorted(out, key=lambda e: e["t"]):
        if not any(g["son"] == e["son"] and e["t"] - g["t"] < 6 for g in garde) and e.get("duree", 1) > 0.5:
            garde.append(e)
    return garde[:24]


def evenements_sonores(sb):
    """Instants des sons de la vidéo (en secondes depuis le début)."""
    total, out = sb["duree"], sons_histoire(sb)
    return [e for e in out if 0 <= e["t"] < total and e.get("duree", 1) > 0.3]


def etiquettes_prioritaires(etiquettes, maxi=3):
    """(29/11, r13 : « 21 BLESSÉS » perdu derrière « FLAMMES NOIR » et « DEGAGER », 3 étiquettes au plus) : les chiffres du
    bilan d'abord ; jamais un verbe seul à l'infinitif (« DÉGAGER ») ni une étiquette en double."""
    vus, bilan, autres = set(), [], []
    for e in etiquettes or []:
        t = str(e if isinstance(e, str) else (e or {}).get("texte", "")).strip()
        if not t or t.upper() in vus or re.fullmatch(r"[A-ZÀ-Ÿa-zà-ÿ]+(?:ER|IR|RE)", t.upper()) and len(t.split()) == 1 \
                and t.upper() not in ("INCENDIE", "CITERNE", "COLÈRE", "MÈRE", "PÈRE", "FRÈRE", "VERRE", "TERRE", "GUERRE", "PIERRE", "LIVRE", "AFFAIRE"):
            continue
        vus.add(t.upper())
        (bilan if re.search(r"\d", t) else autres).append(e)
    return (bilan + autres)[:maxi]


def pour_rendu(anim, script, debuts, mots, total, mention_source=""):
    """Storyboard pour rendre.mjs : `debuts` = début de chaque phrase (s), `mots` = [{m, d, f, cle}] de toute la vidéo."""
    from . import affichage, liste_controle            # (06/12) la réalisation elle-même nettoyée (gardée pour les reprises)
    if script.get("animation") is anim:                # (06/12, Fort Hood) liste de contrôle de la 3D et du motion design
        liste_controle.nettoyer(script, None, lambda *_: None)
    else:
        liste_controle.nettoyer(dict(script, animation=anim), None, lambda *_: None)
    affichage.nettoyer(anim, lambda *_: None)
    try:                                               # (19/12) planches d'une vidéo refaite : rejugées avec les règles du jour
        from . import explication as EX
        EX.revalider(anim, script, print)
    except Exception as e:
        print(f"  ⚠️ planches non revues : {e}")
    try:                                               # (20/12, porte 2) story-board contrôlé et réparé sans IA avant le dessin
        from . import verif_storyboard as VS
        script["_storyboard_restant"] = VS.reparer(anim, script, print)
    except Exception as e:
        print(f"  ⚠️ story-board non contrôlé : {e}")
    try:                                               # (27/12) phrase datée changée après les images : horloge et frise justes
        from . import plans_histoire as PH
        for k in PH.accorder_annees(anim, script):
            print(f"  🕰️ phrase {k + 1} : l'année affichée suit maintenant l'année dite")
    except Exception as e:
        print(f"  ⚠️ années affichées non revues : {e}")
    scenes = []
    for k, sc in enumerate(anim["scenes"]):
        a = debuts[sc["phrases"][0]]
        b = debuts[sc["phrases"][-1] + 1] if sc["phrases"][-1] + 1 < len(debuts) else total
        if sc.get("debut_part"):                          # (13/12) la carte reprend APRÈS la plongée, au milieu de la phrase
            k0 = sc["phrases"][0]
            a += float(sc["debut_part"]) * max(0.0, (debuts[k0 + 1] if k0 + 1 < len(debuts) else total) - debuts[k0])
        s = {k2: v for k2, v in sc.items() if k2 not in ("phrases", "debut_part", "_copie_remontee", "_remontee")}
        s.update(debut=round(a, 3), fin=round(b, 3))
        quand = lambda x, defaut=0.3: round(max(0.0, debuts[int(x)] - a), 2) if str(x).isdigit() and int(x) < len(debuts) else defaut
        s["etiquettes"] = [dict(texte=str(e if isinstance(e, str) else e.get("texte", ""))[:28].upper(),
                                a=quand(e["phrase"]) + 0.2 if isinstance(e, dict) and "phrase" in e else 0.25 + 0.45 * n,
                                style=(e.get("style") if isinstance(e, dict) else None) or ("rouge" if n == 0 and sc["type"] == "carte" else ""))
                           for n, e in enumerate(etiquettes_prioritaires(sc.get("etiquettes"))) if e]
        if anim.get("style") == "histoire":              # (13/12, Mongols) « MORT DE GENGIS KHAN » restait sous 1241 et 1260 :
            for e0, e in zip([x for x in etiquettes_prioritaires(sc.get("etiquettes")) if x], s["etiquettes"]):
                k = e0.get("phrase") if isinstance(e0, dict) else None   # une étiquette de carte s'efface à la fin de SA phrase
                if str(k).isdigit() and int(k) + 1 < len(debuts) and debuts[int(k) + 1] < b - 0.3:
                    e["z"] = round(max(e["a"] + 1.0, debuts[int(k) + 1] - a), 2)
        pt = s.get("portrait")
        if anim.get("style") == "histoire" and isinstance(pt, dict) and str(pt.get("phrase")).isdigit():
            # (16/12, Rome : le portrait de Marc Antoine restait pendant « Octave reçoit le titre d'Auguste ») : le portrait
            # apparaît sur SA phrase et s'efface à la fin de celle-ci
            k = int(pt["phrase"])
            pt = dict(pt, a=quand(k) + 0.2)
            if k + 1 < len(debuts) and debuts[k + 1] < b - 0.3:
                pt["z"] = round(max(pt["a"] + 1.5, debuts[k + 1] - a), 2)
            s["portrait"] = pt
        for cle_t in ("campagne", "voyage", "evenement", "tableau"):   # (18/12) + scène historique et typographie du réalisateur
            cp = s.get(cle_t)
            if isinstance(cp, dict) and str(cp.get("phrase")).isdigit():
                # (18/12) trajet d'une campagne / d'un voyage : il part au début de SA phrase et avance jusqu'à sa fin
                k = int(cp["phrase"])
                fin_k = debuts[k + 1] if k + 1 < len(debuts) else b
                a_cp = quand(k) + 0.25
                s[cle_t] = dict(cp, a=a_cp, duree=round(max(1.6, min(7.0, fin_k - a - a_cp - 0.3)), 2))
                if cle_t in ("evenement", "tableau") and a_cp > max(0.5, (b - a) - 0.8):     # phrase hors de la scène (découpée) : rien plutôt qu'un effet coupé
                    s.pop(cle_t)
        if sc["type"] in ("explication", "calque"):     # (05/12) planches du motion design plein écran : phrases → secondes
            pls = []
            for pl in sc.get("planches") or []:
                ks = [int(k) for k in pl.get("phrases") or [] if str(k).isdigit() and int(k) < len(debuts)]
                if not ks:
                    continue
                fin_pl = debuts[ks[-1] + 1] if ks[-1] + 1 < len(debuts) else total
                pls.append(dict({k2: v for k2, v in pl.items() if k2 != "phrases"}, _ks=ks,
                                debut=round(max(0.0, debuts[ks[0]] - a), 3), fin=round(max(0.0, fin_pl - a), 3)))
            # (06/12) une même phrase partagée par plusieurs planches (relance d'un écran figé) : la phrase est partagée
            # en parts égales, chaque planche a la sienne
            i = 0
            while i < len(pls):
                j = i
                while j + 1 < len(pls) and pls[j + 1]["_ks"] == pls[i]["_ks"]:
                    j += 1
                if j > i:
                    d0, d1 = pls[i]["debut"], pls[j]["fin"]
                    pas = (d1 - d0) / (j - i + 1)
                    for x in range(i, j + 1):
                        pls[x]["debut"], pls[x]["fin"] = round(d0 + pas * (x - i), 3), round(d0 + pas * (x - i + 1), 3)
                i = j + 1
            from . import explication as EX
            for pl in pls:                              # (06/12) chaque élément apparaît sur le mot qui le dit
                pl.pop("_ks", None)
                d0 = a + pl["debut"]
                ici = [dict(m=m.get("m"), d=round(float(m.get("d") or 0) - d0, 2)) for m in mots or []
                       if d0 - 0.05 <= float(m.get("d") or 0) < a + pl["fin"]]
                EX.caler(pl, ici, pl["fin"] - pl["debut"])
            s["planches"] = pls
            s["mention"] = "Motion design" + (f" · d'après {mention_source}" if mention_source else "")
        if sc["type"] == "carte":
            s["departements"] = [dict(x, a=0.4 + 0.25 * n) for n, x in enumerate(sc.get("departements") or [])]
            s["pays"] = [dict(x, a=0.4 + 0.25 * n) for n, x in enumerate(sc.get("pays") or [])]
            s["points"] = [dict(p, a=1.0 + 0.4 * n) for n, p in enumerate(sc.get("points") or [])]
            s["nuit"] = bool(sc.get("nuit")) or bool(anim.get("nuit"))
            if sc.get("histoire"):                      # (12/12) carte de l'Histoire : frontières de l'époque, crédit
                from . import frontieres
                fond = "Fond : Natural Earth" if sc.get("espace") or sc.get("fond_carte") == "relief" else "Images : NASA"   # (12/12) relief Natural Earth
                s["mention"] = " · ".join([frontieres.credit(), *(sc.get("credits") or []), fond]
                                          + (["Relief : AWS Terrain Tiles"] if anim.get("ombrage") else []))
                if sc.get("lignes"):
                    s["lignes"] = sc["lignes"]
        scenes.append(s)
    if scenes and scenes[0]["type"] not in BASES:        # jamais un encadré sur du vide : un fond animé dessous
        fin_ = next((x["debut"] for x in scenes if x["type"] in BASES), total)
        scenes.insert(0, dict(type="fond", debut=0, fin=round(fin_, 3), implicite=True, famille=script.get("famille") or "decouverte"))
    sb = dict(ips=30, duree=round(total, 3), titre=anim["titre"], lieu_date=anim["lieu_date"], source=anim["source"],
              etiquette=_etiquette(script), mots=mots, scenes=scenes)
    # horloge des faits et chapitres (d'après bonnequestion.tv) : l'heure s'affiche quand la phrase qui la dit commence
    def _instant(c):                                     # (12/12) année intermédiaire : une fraction de la scène
        a = debuts[c["phrase"]]
        fp = c.get("fin_phrase")
        if isinstance(fp, int) and c.get("f"):
            b = debuts[fp] if fp < len(debuts) else total
            a += float(c["f"]) * max(0.0, b - a)
        return round(a, 3)
    chrono = [dict(a=_instant(c), heure=c["heure"], chapitre=c.get("chapitre") or "", **({"groupe": c["groupe"]} if c.get("groupe") else {}))
              for c in anim.get("chrono") or [] if isinstance(c.get("phrase"), int) and c["phrase"] < len(debuts)]
    if len(chrono) >= 2 or (chrono and anim.get("style") == "histoire"):
        sb["chrono"] = chrono
    if anim.get("style") == "histoire":
        sb["chrono_geant"] = True
        if anim.get("ombrage"):
            sb["ombrage"] = anim["ombrage"]
        if anim.get("ombrage_local"):
            sb["ombrage_local"] = anim["ombrage_local"]
        fr = anim.get("frise")                           # (12/12) frise du temps : chaque repère à l'instant de sa phrase
        if isinstance(fr, dict) and fr.get("marques"):
            sb["frise"] = dict(fr, marques=[dict(annee=m["annee"], a=round(debuts[m["phrase"]], 3)) for m in fr["marques"]
                                            if isinstance(m.get("phrase"), int) and m["phrase"] < len(debuts)])
            if len(debuts) >= 1:
                sb["frise_fin"] = round(debuts[-1], 3)
    try:                                                 # (12/12) logo de la chaîne (Réglages → Ma chaîne)
        from .commun import reglages
        logo = (reglages().get("chaine") or {}).get("logo") or "logo-a.png"
        if logo != "logo-a.png" and os.path.exists(os.path.join(os.path.dirname(__file__), "..", "docs", "marque", logo)):
            sb["logo"] = f"../../docs/marque/{logo}"
    except Exception:
        pass
    # (12/12) « Et si la glace fondait » : côtes noyées calculées sur les vraies hauteurs (avant / après)
    from . import satellite
    if "satellite" not in anim and (os.environ.get("GITHUB_ACTIONS") or os.environ.get("DONNEES_REELLES")):
        from . import inondation
        anim["satellite"] = inondation.chercher(script)
    satellite.appliquer(sb, anim, script, debuts, total)
    from . import spectacle                            # (22/12) grandes scènes plein écran (bataille, volcan, Lune…)
    spectacle.appliquer(sb, anim, script, debuts, total)
    from . import affichage                            # (06/12, Nvidia r5) jamais « voix_off », « CEO_Nvidia », « …de p » à l'écran
    affichage.nettoyer(sb, lambda *_: None)
    return sb


def _rendre_local(fichier, sortie, journal, debut=None, fin=None):
    cmd = ["node", os.path.join(RACINE, "robot", "rendu", "rendre.mjs"), fichier, sortie]
    if debut is not None:
        cmd += ["--debut", f"{debut:.4f}", "--fin", f"{fin:.4f}"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3 * 3600)
    for ligne in (r.stdout or "").splitlines():
        if "terminé" in ligne:
            journal(f"  {ligne}")
    if r.returncode or not os.path.exists(sortie):
        raise RuntimeError(f"rendu animé impossible : {(r.stderr or r.stdout)[-400:]}")
    return sortie


def _gh(*args, timeout=120):
    return subprocess.run(["gh", *args], capture_output=True, text=True, timeout=timeout)


# (25/12) temps de dessin d'une image, mesuré scène par scène (ms sur 4 cœurs) : un volcan ou des galères coûtent 3 fois une carte
COUT_SCENE = {"volcan": 760, "ville": 800, "seisme": 850, "galeres": 1000, "fouilles": 1000, "ocean": 900, "bataille": 600, "moulage": 270,
              "temps": 270, "lune": 400, "soleil": 500, "descente": 600}


def partager(sb, images, n, ips=30):
    """n + 1 bornes (numéros d'images) : chaque machine reçoit le même TRAVAIL, pas la même durée (Pompéi 4 : la machine qui
    avait trois volcans faisait attendre toutes les autres)."""
    scenes = sb.get("scenes") or []
    couts = []
    for i in range(images):
        t = (i + 0.5) / ips
        ici = [s for s in scenes if float(s.get("debut") or 0) <= t < float(s.get("fin") or 0)]
        sp = next((s for s in ici if s.get("type") == "spectacle"), None)
        couts.append(70 + (COUT_SCENE.get(sp.get("style"), 700) if sp else 350 if any(s.get("espace") for s in ici) else 200))
    total, cumul, bornes = sum(couts), 0, [0]
    for i, c in enumerate(couts):
        cumul += c
        if len(bornes) < n and cumul >= total * len(bornes) / n:
            bornes.append(max(bornes[-1] + 1, i + 1))
    return bornes + [images]


def _rendre_reparti(fichier, sortie, n, duree, journal):
    """(28/11) RENDU RÉPARTI sur n machines GitHub (gratuites : dépôt public) : la vidéo est coupée en n plages
    qui demandent le même travail (`partager`, sur des images entières), dessinées en même temps, puis recollées SANS réencodage."""
    import shutil
    ips = 30
    with open(fichier, encoding="utf-8") as f:
        bornes = [x / ips for x in partager(json.load(f), int(round(duree * ips)), n, ips)]
    dossier = os.path.join(os.path.dirname(sortie) or ".", "rendu-tout")
    os.makedirs(dossier, exist_ok=True)
    try:
        fichiers = _rendre_plages(fichier, list(zip(bornes[:-1], bornes[1:])), dossier, journal, machines=n)
        from . import morceaux
        morceaux.recoller(fichiers, sortie)
        return sortie
    finally:
        shutil.rmtree(dossier, ignore_errors=True)


def _rendre_plages(fichier, plages, dossier, journal, machines=None):
    """(12/12) Dessine des PLAGES de la vidéo [(début, fin) en secondes] et renvoie leurs fichiers. La 1re est dessinée ici ;
    sur GitHub, les autres partent sur d'autres machines (Release temporaire + rendu.yml) ; une plage en retard ou en échec
    est dessinée ici (la vidéo est toujours terminée)."""
    import secrets
    import time
    os.makedirs(dossier, exist_ok=True)
    n = len(plages)
    if machines is None:
        machines = 1
        if n > 1 and os.environ.get("GITHUB_ACTIONS") and os.environ.get("GH_TOKEN") \
                and sum(b - a for a, b in plages[1:]) >= 8:
            libres = places_libres()
            machines = n if libres is None else min(n, libres + 1)
    if machines <= 1 or n == 1:
        return [_rendre_local(fichier, os.path.join(dossier, f"plage-{k}.mp4"), journal, a, b) for k, (a, b) in enumerate(plages)]
    tag = f"rendu-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}"
    sbj = os.path.join(dossier, "storyboard.json")
    if os.path.abspath(sbj) != os.path.abspath(fichier):
        import shutil
        shutil.copy(fichier, sbj)
    r = _gh("release", "create", tag, sbj, "--prerelease", "--title", "rendu temporaire", "--notes", "morceaux d'un rendu en cours")
    if r.returncode:
        journal(f"  Release temporaire impossible ({r.stderr[-120:]}) : tout est dessiné ici")
        return [_rendre_local(fichier, os.path.join(dossier, f"plage-{k}.mp4"), journal, a, b) for k, (a, b) in enumerate(plages)]
    try:
        for k in range(1, n):
            _gh("workflow", "run", "rendu.yml", "-f", f"etiquette={tag}", "-f", f"morceau={k}",
                "-f", f"debut={plages[k][0]:.4f}", "-f", f"fin={plages[k][1]:.4f}")
        journal(f"  rendu réparti : {n} machine(s) pour {sum(b - a for a, b in plages):.0f} s de vidéo")
        t0 = time.time()
        faits = {0: _rendre_local(fichier, os.path.join(dossier, "morceau-0.mp4"), journal, *plages[0])}
        par_seconde = (time.time() - t0) / max(1.0, plages[0][1] - plages[0][0])
        attente = max(600.0, par_seconde * max(b - a for a, b in plages) * 2.5 + 300)   # (+ installation des machines)
        while time.time() - t0 < attente and len(faits) < n:
            r = _gh("release", "view", tag, "--json", "assets")
            noms = {a["name"] for a in (json.loads(r.stdout).get("assets") if not r.returncode else [])}
            for k in range(1, n):
                if k not in faits and f"morceau-{k}.mp4" in noms:
                    d = _gh("release", "download", tag, "--pattern", f"morceau-{k}.mp4", "--dir", dossier, "--clobber", timeout=600)
                    if not d.returncode and os.path.exists(os.path.join(dossier, f"morceau-{k}.mp4")):
                        faits[k] = os.path.join(dossier, f"morceau-{k}.mp4")
            if len(faits) < n:
                time.sleep(8)
        for k in range(1, n):
            if k not in faits:
                journal(f"  morceau {k} non reçu : dessiné sur cette machine")
                faits[k] = _rendre_local(fichier, os.path.join(dossier, f"morceau-{k}.mp4"), journal, *plages[k])
        journal(f"  rendu réparti terminé en {time.time() - t0:.0f} s")
        return [faits[k] for k in range(n)]
    finally:
        _gh("release", "delete", tag, "--yes", "--cleanup-tag")


# (28/11, l'auteur : « active le maximum de machines possible sans créer aucun problème ») GitHub accepte 20 tâches en même
# temps pour un compte gratuit ; d'autres tournent déjà (métronome, garde, autres vidéos) : le robot les compte et ne prend que
# les places LIBRES, avec une marge de 2. Au-delà de 12 machines, chacune passerait plus de temps à s'installer (~2-3 min)
# qu'à dessiner. Les cœurs : le moteur 3D (SwiftShader) occupe déjà les 4 cœurs de chaque machine (mesuré : même temps avec 2
# ou 4 dessins en parallèle).
LIMITE_GITHUB, MARGE_MACHINES, MACHINES_MAX = 20, 2, 12


def places_libres():
    """Nombre de machines GitHub encore libres (None si inconnu). Une création de vidéo en cours compte pour 2 (sa machine et
    ses morceaux), les autres tâches pour 1."""
    import datetime
    occupees, maintenant = 0, datetime.datetime.now(datetime.timezone.utc)

    def fantome(x):                                                     # (25/12) 9 tâches du 7/12 restées « en attente » pour toujours
        try:                                                            # chez GitHub : comptées, elles prenaient la moitié des machines
            return maintenant - datetime.datetime.fromisoformat(x["createdAt"].replace("Z", "+00:00")) > datetime.timedelta(hours=7)
        except (KeyError, TypeError, ValueError):
            return False
    for statut in ("in_progress", "queued"):
        r = _gh("run", "list", "--status", statut, "--limit", "100", "--json", "workflowName,createdAt", timeout=60)
        if r.returncode:
            return None
        try:
            occupees += sum(2 if "créer" in (x.get("workflowName") or "").lower() or "creer" in (x.get("workflowName") or "").lower()
                            else 1 for x in json.loads(r.stdout or "[]") if not fantome(x))
        except ValueError:
            return None
    return max(0, LIMITE_GITHUB - MARGE_MACHINES - occupees)


def apercus(sb, temps, dossier, journal=print):
    """(28/11) IMAGES FIXES de la reconstitution aux instants demandés, sans dessiner la vidéo : quelques secondes au lieu
    de plusieurs minutes. Sert au contrôle de la 3D par l'IA AVANT le rendu complet. Renvoie la liste des fichiers."""
    from .commun import reglages
    sb = dict(sb, echelle_3d=float(reglages()["video"].get("echelle_3d") or 0.6667))
    os.makedirs(dossier, exist_ok=True)
    fichier = os.path.join(dossier, "storyboard.json")
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(sb, f, ensure_ascii=False)
    r = subprocess.run(["node", os.path.join(RACINE, "robot", "rendu", "rendre.mjs"), fichier, dossier,
                        "--images", ",".join(f"{t:.3f}" for t in temps)], capture_output=True, text=True, timeout=1800)
    if r.returncode:
        raise RuntimeError(f"images fixes impossibles : {(r.stderr or r.stdout)[-300:]}")
    for ligne in (r.stdout or "").splitlines():
        if "terminées" in ligne:
            journal(f"  {ligne}")
    return [os.path.join(dossier, f"img{k:02d}.jpg") for k in range(len(temps))]


def _images_cles(video):
    """Instants (s) des images-clés d'une vidéo (là où on peut la couper sans réencoder)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-skip_frame", "nokey", "-show_entries",
                        "frame=pts_time", "-of", "csv=p=0", video], capture_output=True, text=True, timeout=300)
    out = set()
    for x in r.stdout.split():
        try:
            out.add(round(float(x.strip(",")), 2))
        except ValueError:
            pass
    return out


def _nb_images(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", video], capture_output=True, text=True, timeout=300)
    return int((r.stdout.strip() or "0").split(",")[0] or 0)


def image_changee(a, b):
    """Deux images de la reconstitution diffèrent-elles VRAIMENT ? Mesuré le 28/11 sur Gizeh : deux dessins de la même
    version diffèrent au plus de 0,01 en moyenne et d'aucun pixel net (petit bruit de la carte satellite) ; une étiquette
    changée = 0,68 % des pixels nettement différents. Seuils : 0,01 % de pixels nets ou 0,03 de moyenne."""
    try:
        from PIL import Image, ImageChops
        d = ImageChops.difference(Image.open(a).convert("L"), Image.open(b).convert("L")).histogram()
    except Exception:
        return True                                                    # image illusible : on redessine, par prudence
    n = sum(d) or 1
    moyenne = sum(i * c for i, c in enumerate(d)) / n
    nets = sum(d[41:]) / n
    return nets > 0.0001 or moyenne > 0.03


def rendre_partiel(ancien_json, sb, video, sortie, journal=print, pas=0.5):
    """(28/11, idée de l'auteur) Après une correction, ne redessine QUE les passages qui changent vraiment.
    Le moteur est exact au pixel près (même storyboard = même image) : on compare, toutes les `pas` secondes, l'image de
    l'ancienne et de la nouvelle version ; les passages différents (±1 s de marge, arrondis aux secondes entières où sont
    les images-clés) sont redessinés et recollés SANS réencoder le reste. Renvoie sortie, ou None = rendu complet."""
    import shutil
    import tempfile
    ips = 30
    with open(ancien_json, encoding="utf-8") as f:
        ancien = json.load(f)
    duree = float(sb.get("duree") or 0)
    if abs(float(ancien.get("duree") or 0) - duree) > 1 / ips or duree < 4:
        return None                                                    # durée changée (voix refaite) : tout a bougé
    cles = _images_cles(video)
    if not {1.0, 2.0, 3.0} <= cles:
        return None                                                    # vidéo d'avant le 28/11 (sans image-clé par seconde)
    temps = [round(k * pas, 3) for k in range(int(duree / pas) + 1) if k * pas < duree - 1 / ips]
    tmp = tempfile.mkdtemp(prefix="partiel-", dir=os.path.dirname(sortie) or None)
    try:
        fichiers = [apercus(x, temps, os.path.join(tmp, nom), journal=lambda *a: None)
                    for nom, x in (("ancien", ancien), ("nouveau", sb))]
        changes = [t for t, a, b in zip(temps, *fichiers) if image_changee(a, b)]
        if not changes:
            shutil.copy(video, sortie)
            journal("  correction sans effet visible : vidéo gardée telle quelle")
            return sortie
        fenetres = []
        for t in changes:                                              # passages à redessiner (secondes entières)
            a, b = max(0, int(t - pas - 1)), min(int(duree) + 1, int(t + pas + 1) + 1)
            if fenetres and a <= fenetres[-1][1]:
                fenetres[-1][1] = max(fenetres[-1][1], b)
            else:
                fenetres.append([a, b])
        fenetres = [(a, min(b, duree)) for a, b in fenetres]
        refait = sum(b - a for a, b in fenetres)
        # (Gizeh r9, 28/11 : 42 s redessinées sur UNE machine = 18 min, quand 12 machines font toute la vidéo en 4 min) le
        # redessin partiel se fait sur cette machine : il ne vaut que pour un court passage, sinon rendu complet réparti
        if refait > max(10.0, 0.15 * duree):
            journal(f"  {refait:.0f} s à redessiner : rendu complet sur toutes les machines (plus rapide)")
            return None
        nouveau_json = os.path.join(tmp, "nouveau.json")
        with open(nouveau_json, "w", encoding="utf-8") as f:
            json.dump(sb, f, ensure_ascii=False)
        # la vidéo actuelle est découpée en tranches d'1 s, pile sur ses images-clés (sans réencoder) ; les tranches des
        # passages corrigés sont remplacées par le nouveau dessin
        tranches = os.path.join(tmp, "tranches")
        os.makedirs(tranches)
        bornes = ",".join(str(k) for k in range(1, int(duree) + (0 if duree == int(duree) else 1)))
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-map", "0:v", "-c", "copy", "-f", "segment",
                            "-segment_times", bornes, "-segment_time_delta", f"{0.5 / ips:.4f}", "-reset_timestamps", "1", os.path.join(tranches, "t%04d.mp4")],
                           capture_output=True, text=True)
        noms = sorted(os.listdir(tranches))
        if r.returncode or len(noms) != int(-(-duree // 1)):
            journal("  découpage de la vidéo impossible : rendu complet")
            return None
        liste, k = [], 0
        for a, b in fenetres:
            liste += [f"file '{os.path.join(tranches, n)}'\n" for n in noms[k:int(a)]]
            seg = os.path.join(tmp, f"passage{int(a)}.mp4")
            _rendre_local(nouveau_json, seg, journal, a, b)
            liste.append(f"file '{os.path.abspath(seg)}'\n")
            k = int(-(-b // 1))
        liste += [f"file '{os.path.join(tranches, n)}'\n" for n in noms[k:]]
        lst = os.path.join(tmp, "liste.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.writelines(liste)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                            "-movflags", "+faststart", sortie], capture_output=True, text=True)
        attendu = int(round(duree * ips))
        if r.returncode or _nb_images(sortie) != attendu:
            journal("  recollage des passages corrigés impossible : rendu complet")
            return None
        journal(f"  correction : {refait:.0f} s redessinées sur {duree:.0f} s ("
                + ", ".join(f"{a:.0f}-{b:.0f} s" for a, b in fenetres) + "), le reste gardé")
        return sortie
    except Exception as e:
        journal(f"  redessin partiel impossible ({str(e)[:100]}) : rendu complet")
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def rendre(sb, sortie, journal=print):
    """Lance le rendu (Chromium + ffmpeg) ; vidéo SANS son, 30 images par seconde. Sur GitHub, réparti sur plusieurs
    machines (réglage video.rendu_machines) ; en cas de souci, tout est dessiné sur cette machine."""
    from .commun import reglages
    V_ = reglages()["video"]
    sb = dict(sb, echelle_3d=float(V_.get("echelle_3d") or 0.6667))
    fichier = sortie + ".json"
    from . import morceaux
    # (12/12, idée de l'auteur) UNE PHRASE = UN MORCEAU : après une correction, seuls les morceaux (phrases) qui changent
    # sont redessinés, les autres sont repris tels quels, même si leur phrase a glissé dans le temps
    if sb.get("coupes_images") and os.path.exists(fichier) and os.path.isdir(morceaux.dossier_de(sortie)):
        try:
            fait = morceaux.corriger(fichier, sb, sortie, lambda f, pl, d: _rendre_plages(f, pl, d, journal),
                                     lambda s_, t, d: apercus(s_, t, d, journal=lambda *a: None), image_changee, journal)
        except Exception as e:
            journal(f"  ✂️ correction par morceaux impossible ({str(e)[:120]}) : rendu complet")
            fait = None
        if fait:
            with open(fichier, "w", encoding="utf-8") as f:
                json.dump(sb, f, ensure_ascii=False)
            return sortie
    # (28/11) vidéo déjà dessinée (correction du contrôle final) : seuls les passages qui changent sont redessinés
    elif os.path.exists(sortie) and os.path.exists(fichier):
        provisoire = sortie + ".partiel.mp4"
        if rendre_partiel(fichier, sb, sortie, provisoire, journal):
            os.replace(provisoire, sortie)
            with open(fichier, "w", encoding="utf-8") as f:
                json.dump(sb, f, ensure_ascii=False)
            return sortie
    with open(fichier, "w", encoding="utf-8") as f:
        json.dump(sb, f, ensure_ascii=False)
    n = max(1, min(MACHINES_MAX, int(V_.get("rendu_machines") or 1)))
    duree = float(sb.get("duree") or 0)
    if n > 1 and os.environ.get("GITHUB_ACTIONS"):
        libres = places_libres()
        if libres is not None:
            journal(f"  machines GitHub libres : {libres} (sur {LIMITE_GITHUB} au plus pour un compte gratuit)")
            n = max(1, min(n, libres + 1))                              # (+1 : cette machine dessine aussi)
    # (12/12, Mongols : 4 rendus de cartes de 25 min chacun sur UNE machine) : toute vidéo est répartie, pas seulement la 3D
    # (cartes, motion design : le dessin ne dépend que de t, chaque morceau est identique d'une machine à l'autre)
    fait = None
    if n > 1 and duree >= 20 and os.environ.get("GITHUB_ACTIONS") and os.environ.get("GH_TOKEN"):
        try:
            fait = _rendre_reparti(fichier, sortie, n, duree, journal)
        except Exception as e:                                         # secours : tout ici, comme avant
            journal(f"  rendu réparti impossible ({str(e)[:120]}) : rendu sur cette machine")
    if not fait:
        fait = _rendre_local(fichier, sortie, journal)
    if sb.get("coupes_images") is not None:
        morceaux.decouper(sortie, sb, journal)                         # un morceau par phrase, pour les corrections
    return fait

