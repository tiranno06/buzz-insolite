"""Fabrication des vidéos (bouton « 🎬 Créer » du site, série de 1 à 10, ou création automatique aux heures choisies).

    python -m robot.principal --format histoire --nombre 3     (les 3 prochains sujets du catalogue de la niche)
    python -m robot.principal --format et_si --sujet <id>      (un sujet précis)
    python -m robot.principal --format histoire --libre "…"    (un sujet écrit à la main)

Deux niches : « L'Histoire en cartes » et « Et si… ? ». Pour chaque vidéo : pages Wikipédia → texte (une grande IA écrit, une
autre vérifie et lit) → voix → story-board (cartes ou motion design) → vérification AVANT le dessin → dessin → contrôle →
Release GitHub (adresse publique pour Buffer) → site. SIMULATION=1 : essai sans réseau ni IA.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import threading
import urllib.error
import urllib.request
import time
import traceback

from . import commun, langue, refaire, regles, avancement, controle, depot, ecrire, ia, montage
from . import voix as V
from .commun import MINIATURES, ROBOT_UA, SORTIE, ecrire as ecrire_donnees, iso, lire, maintenant, noter, reglages, simulation


NICHES = ("histoire", "et_si")                                # (12/12) les niches de la chaîne (robot/niches.py), hors actualité


def planifier(nombre, format_="histoire", sujet="", libre="", paralleles=3, journal=print):
    """Répartit une série entre plusieurs machines qui travaillent en même temps (creer.yml, job « plan ») : un sujet différent
    du catalogue par machine. Renvoie [{"k": n° de machine, "sujets": "id"}]."""
    if libre.strip() or sujet:
        return [{"k": 1, "sujets": sujet}]
    from . import niches
    return [{"k": k + 1, "sujets": s["id"]} for k, s in enumerate(niches.prochains(format_, nombre))]


def choisir_sujets(n, sujet_id="", libre="", journal=print, format_="histoire"):
    """Sujets à traiter : écrit à la main, imposé (« id1,id2 »), sinon les prochains du catalogue de la niche."""
    from . import niches
    if libre.strip():
        return [niches.du_texte(format_, libre)]
    if sujet_id:
        trouves = [niches.trouver(format_, i) for i in sujet_id.split(",") if i]
        if any(trouves):
            return [x for x in trouves if x]
    return niches.prochains(format_, n + 1)


def script_simulation(sujet):
    phrases = [dict(voix=t, ecrit=t, ecran=e, image="") for t, e in (
        ("Ceci est une vidéo d'essai du robot.", "ESSAI"), ("Elle ne contient aucune vraie information.", ""),
        ("Le robot vérifie que le montage fonctionne.", "MONTAGE"), ("Les sous-titres suivent la voix mot à mot.", "SOUS-TITRES"),
        ("Le 24 novembre 2026, tout marche.", "24/11"), ("Les écrans de texte remplacent les images.", ""),
        ("La description et les hashtags sont prêts.", "#"), ("Fin de l'essai.", ""),
        ("Alors, toi, tu aimes ce format ? Dis-le en commentaire !", ""))]
    return dict(titre=f"Essai : {sujet['titre'][:40]}", accroche="ESSAI", phrases=phrases, description="Vidéo d'essai 🧪",
                question="Ça te plaît ?", hashtags=["essai"], sources=[], verifie=True, auteur_ia="simulation")


def voix_simulation(p, chemin):
    d = 0.32 * len(p["ecrit"].split()) + 0.4
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=frequency=440:duration={d}", "-ar", "44100", chemin],
                   check=True)
    mots = V.mots_affiches(p["ecrit"]); pas = d / max(1, len(mots))
    return d, [(m, k * pas, (k + 1) * pas) for k, m in enumerate(mots)]


class IAEpuisees(Exception):
    """(14/12) Aucune IA gratuite n'a répondu pendant `ATTENTE_IA_MIN` minutes : limites du jour atteintes. La création
    s'ARRÊTE avec un message clair (relancer plus tard), au lieu d'attendre des heures."""


ATTENTE_IA_MIN = 15          # (14/12, vidéo des Mongols bloquée 1 h 45 à l'écriture : avant 90 min × 3 essais × 4 tentatives)
IA_EPUISEES = []             # rempli quand une création s'arrête faute d'IA (la tâche finit alors sans « échec »)


def avec_ia(fonction, journal, attente_max_min=None):
    """Appelle une étape qui a besoin d'une IA gratuite ; si toutes sont saturées, attend 5 min et réessaie, 15 min au plus
    (une limite à la minute passe en quelques minutes ; au-delà, c'est la limite du JOUR : IAEpuisees)."""
    attente_max_min = ATTENTE_IA_MIN if attente_max_min is None else attente_max_min
    debut = time.time()
    while True:
        try:
            return fonction()
        except ia.AucuneIA as e:
            if time.time() - debut >= attente_max_min * 60:
                raise IAEpuisees(str(e)[:200]) from e
            journal(f"  IA gratuites saturées ({str(e)[:80]}) : nouvel essai dans 5 minutes")
            time.sleep(300)


MESSAGE_TEXTE_REFUSE = "Texte pas encore assez bon : rien n'est dessiné, il sera réécrit tout seul"
REPRISES_IA_MAX = 14        # (26/12) une création arrêtée faute d'IA repart toute seule (avant : 2 fois, puis l'auteur devait la relancer)


def remettre_apres_remise(base, sujets, refaire=None, etape=None, remarque=""):
    """(15/12, proposition D) Création arrêtée faute d'IA (limites du jour) : remise dans la file d'attente, elle repartira
    toute seule après 9 h 05 (heure de Paris), quand les IA ont de nouveau tout leur crédit. Jamais en simulation, ni plus
    de `REPRISES_IA_MAX` fois pour la même demande (le compte est dans « origine » : « ia_epuisees 1 », « ia_epuisees 2 »)."""
    if simulation() or not depot.en_ligne():
        return []
    from . import credits
    n = reprises_ia(base.get("origine"))
    if n >= REPRISES_IA_MAX:
        noter(f"⏸️ Création arrêtée faute d'IA {n + 1} fois de suite : elle n'est plus relancée toute seule.", "attention")
        return []
    if refaire:
        demandes = [dict(refaire=refaire, etape=etape or "auto", remarque=remarque)]   # (22/12) la remarque de l'auteur était perdue
    elif base.get("libre"):
        demandes = [dict(libre=base["libre"])]
    else:
        demandes = [dict(sujet=s) for s in sujets if s]
    out = []
    for d in demandes:
        inputs = {k: v for k, v in dict({k: v for k, v in base.items() if k in ("format",)}, **d, nombre="1",
                                       origine=f"ia_epuisees {n + 1}").items() if v}
        if ia.epuisees_pour_la_journee():
            credits.mettre_en_attente(inputs, "IA gratuites épuisées pour aujourd'hui", pas_avant=credits.prochaine_remise())
        else:
            # (16/12, Rome du 15/12 : arrêtée « pour aujourd'hui » alors qu'aucune limite du JOUR n'avait été vue — Gemini
            # 503 « forte demande », Mistral limite à la minute, une réponse sans JSON) : nouvel essai dans 1 heure
            credits.mettre_en_attente(inputs, "IA gratuites saturées un moment", pas_avant=credits.dans_minutes(60))
        out.append(inputs)
    return out


def remettre_apres_panne(sujet, format_, libre=""):
    """(26/12, « pas d'abandon ») une vidéo qui plante 4 fois de suite n'est pas oubliée : nouvel essai dans 1 heure, 2 fois au plus
    (une vraie panne du robot ne se répare pas en recommençant sans fin)."""
    m = re.match(r"panne (\d+)$", os.environ.get("ORIGINE") or "")
    n = int(m.group(1)) if m else 0
    if simulation() or not depot.en_ligne() or n >= 2:
        return False
    from . import credits
    inputs = dict(format=format_, nombre="1", origine=f"panne {n + 1}", **(dict(libre=libre) if libre else dict(sujet=sujet.get("id"))))
    credits.mettre_en_attente(inputs, "étape en panne, nouvel essai", pas_avant=credits.dans_minutes(60))
    return True


MESSAGE_IA_EPUISEES = ("IA gratuites épuisées pour aujourd'hui (limites du jour atteintes) : création arrêtée, "
                       "elle repartira toute seule demain après 9 h 05, quand les IA auront de nouveau tout leur crédit")
MESSAGE_IA_SATUREES = ("IA gratuites saturées un moment (aucune limite du jour atteinte) : création arrêtée, "
                       "elle repartira toute seule dans 1 heure")


MESSAGE_IA_ARRET = ("IA gratuites épuisées ou saturées : création arrêtée trop de fois de suite, elle ne repart PLUS toute "
                    "seule (à relancer depuis le site, de préférence après 9 h 05)")


def reprises_ia(origine=None):
    """Combien de fois cette création est déjà repartie faute d'IA (« ia_epuisees 2 » → 2)."""
    m = re.search(r"ia_epuisees (\d+)", str(origine or os.environ.get("ORIGINE") or ""))
    return int(m.group(1)) if m else 0


def message_ia():
    # (22/12) « elle repartira toute seule dans 1 heure » était écrit même quand elle ne repartait plus (Rome empire, 21/12)
    if reprises_ia() >= REPRISES_IA_MAX:
        return MESSAGE_IA_ARRET
    return MESSAGE_IA_EPUISEES if ia.epuisees_pour_la_journee() else MESSAGE_IA_SATUREES


def credits_donnees(sb):
    """(12/12) Les sources ne sont plus ÉCRITES sur la vidéo (demande de l'auteur : vidéos « clean ») : les crédits exigés par
    les licences (Cliopatria CC BY, Natural Earth, Pleiades, portraits…) partent dans la description TikTok."""
    vus = []
    for s in (sb or {}).get("scenes") or []:
        for morceau in re.split(r"\s*·\s*", str(s.get("mention") or "")):
            m = morceau.strip()
            if m and (":" in m or "©" in m):
                if m not in vus and not m.lower().startswith(("reconstitution", "motion design", "plan simplifié", "positions")):
                    vus.append(m)
        for c in [s.get("credit"), (s.get("tableau") or {}).get("credit")] + list(s.get("credits") or []):   # (18/12) crédits des données de la carte (voies, campagnes…)
            if c and c not in vus:
                vus.append(c)
    if emojis_animes_dans(sb):                       # (18/12) emojis animés de Google : CC BY 4.0, crédit obligatoire
        vus.append(CREDIT_EMOJIS_ANIMES)
    return vus[:10]


CREDIT_EMOJIS_ANIMES = "Emojis animés : Noto Emoji Animation de Google (CC BY 4.0)"


def emojis_animes_dans(sb):
    """Vrai si le storyboard contient un emoji qui a son animation (robot/rendu/emoji_animes/index.json)."""
    if not sb or (sb or {}).get("emojis_animes") is False:
        return False
    try:
        with open(os.path.join(os.path.dirname(__file__), "rendu", "emoji_animes", "index.json"), encoding="utf-8") as fh:
            index = set(json.load(fh))
    except (OSError, ValueError):
        return False
    texte = json.dumps(sb, ensure_ascii=False)
    for m in re.finditer(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u23F0-\u23FA][\ufe0f\u200d\U0001F000-\U0001FAFF]*", texte):
        cp = "_".join(f"{ord(c):x}" for c in m.group(0))
        if cp in index or cp.replace("_fe0f", "") in index or cp + "_fe0f" in index:
            return True
    return False


def mode_rapide():
    """(13/12, l'auteur : « pourquoi est-ce si lent ? ») mode rapide, par défaut : 2 tours d'écriture au plus, et AUCUNE
    réparation automatique en boucle. (26/12) un défaut grave est réparé tout seul (2 tours au plus), puis la vidéo refaite UNE fois."""
    try:
        return bool(reglages()["video"].get("rapide", True))
    except Exception:
        return True


def noms_accentues(script, articles_=()):
    """(23/12, « Pompei » et « Pompéi » dans la même vidéo) un nom propre du TITRE d'un article français garde ses accents partout."""
    from .phonetique import plat
    noms = {"plinius": "Pline", "vesuvius": "Vésuve"}         # (24/12) noms latins ou anglais repris de la page anglaise
    for a in articles_ or []:
        if "(en)" in str(a.get("media") or ""):
            continue
        for w in re.findall(r"\b[A-ZÀ-Ý][a-zà-ÿ]{4,}\b", str(a.get("titre") or "")):
            if not w.isascii():
                noms[plat(w).lower()] = w
    motif = re.compile(r"\b(" + "|".join(map(re.escape, noms)) + r")\b", re.I)
    corrige = lambda t: motif.sub(lambda m: noms[m.group(0).lower()] if m.group(0)[0].isupper() and not m.group(0).isupper() else m.group(0), t)  # noqa: E731
    for d in [script] + list(script.get("phrases") or []):
        for champ in ("titre", "description", "question", "ecrit", "voix"):
            if isinstance(d.get(champ), str):
                d[champ] = corrige(d[champ])


def fautes_restantes(script, journal=print):
    """(25/12, Pompéi 4 : « 2 faute(s) signalée(s) » au dernier tour, jamais montrées à personne) ce que le dernier relecteur
    reproche encore à une phrase toujours dite va dans les avis de la vidéo (signalé, jamais bloquant)."""
    for f in script.get("_fautes") or []:
        k = next((j for j, p in enumerate(script.get("phrases") or []) if p.get("ecrit") == f.get("texte")), None)
        if k is not None:
            msg = f"écran {k + 1} : le relecteur doute encore ({f.get('type') or 'remarque'}) — {f.get('explication', '')}"
            script.setdefault("_avis_texte", []).append(msg)
            journal(f"  🔎 {msg}")


def retirer_les_fausses(script, articles_=(), journal=print):
    """(23/12, Pompéi : « un enfant chassé de sa propre tribu », et la colonie de 290 av. J.-C. contredite par les sources mais
    gardée) avant la voix : une phrase recopiée de la consigne ou contredite par ses sources est retirée, toujours par
    `protection` (une phrase avec une date ou un nom demande une 2e IA). La durée est complétée ensuite (porte 1)."""
    from . import protection, recit
    # (24/12, Pompéi 3) les faits que le dernier vérificateur dit faux ou inventés aussi (avant : signalés, puis oubliés)
    contredites = {f.get("texte"): f.get("explication", "") for f in script.get("_fautes") or [] if f.get("type") in ("faux", "invente", "absurde")}
    contredites.update({f.get("texte"): f.get("raison", "") for f in script.get("_preuves") or []})
    for i in range(len(script.get("phrases") or []) - 2, 0, -1):      # jamais l'accroche ni la question
        e = script["phrases"][i].get("ecrit")
        if "coup suivant" not in str(e) and recit.exemple_recopie(e, script.get("titre")):
            code, raison = "exemple_recopie", "phrase d'exemple de la consigne, étrangère au sujet"
        elif e in contredites:
            code, raison = "fait_contredit", contredites[e]
        else:
            continue
        if protection.retirer(script, i, code, raison, articles_, journal):
            journal(f"  ✂️ phrase retirée ({raison[:90]}) : « {e} »")


def relever_les_faits(sujet, articles_, format_, dossier, journal=print):
    """(26/12) Range dans le dossier la liste des faits prouvés (robot/faits.py). Aucune IA libre : la création attend et repart."""
    from . import faits
    if len(faits.de(dossier)) < faits.MINIMUM:
        dossier["faits"] = avec_ia(lambda: faits.preparer(sujet, articles_, format_, journal, dossier=dossier), journal)
    return dossier["faits"]


def prouver(script, articles_, journal=print):
    """(26/12, « pas d'abandon, seulement des problèmes contournés ») chaque phrase est confrontée aux sources ; une phrase non prouvée est
    réécrite d'après un fait prouvé, puis jugée de nouveau ; au dernier tour, le robot met lui-même la phrase du fait."""
    from . import faits, preuves
    preuves.verifier(script, articles_, journal)
    if not faits.garantir(script, articles_, journal):
        return
    preuves.verifier(script, articles_, journal)
    for i, raison in faits.suspectes(script).items():
        if not faits.remplacer(script, i, journal, raison):
            journal(f"  🧱 phrase {i + 1} encore douteuse, plus aucun fait libre : « {script['phrases'][i]['ecrit'][:80]} »")
        else:                                            # le fait posé tel quel est prouvé mot pour mot : plus rien à lui reprocher
            script["_preuves"] = [f for f in script.get("_preuves") or [] if f.get("phrase") != i]


def verrouiller_texte(script, articles_, format_, journal=print):
    """(20/12, porte 1) dernière étape du texte, sans IA : après elle, le texte est GELÉ (la réalisation des images part de
    lui ; plus aucune étape ne doit ajouter de phrase sans décaler le storyboard, `commun.inserer_phrase`).
    - l'histoire est remise dans l'ordre des années (Chute de Rome : 376 puis 284, une retouche venue APRÈS le tri) ;
    - la question est une phrase à elle, la dernière (Rome empire : la question n'était qu'une carte posée sur un fait) ;
    - la vidéo dure 61 s au moins à l'estimation : sinon des faits des sources sont ajoutés MAINTENANT (avant, ils étaient
      ajoutés après le dessin et décalaient toutes les images d'une phrase)."""
    from . import chronologie as CH, recit
    from .phonetique import avec_accents
    for champ in ("accroche", "titre"):                 # (20/12, Chute de Rome : « EFFONDREMENT D'UN EMPIRE GEANT »)
        if script.get(champ):
            script[champ] = avec_accents(script[champ])
    noms_accentues(script, articles_)
    if commun.question_a_la_fin(script):
        journal(f"  🔒 question finale ajoutée comme phrase à elle : « {script['question'][:60]} »")
    # (20/12, Yellowstone r3 : la règle « répétition » a retiré une redite APRÈS la voix → vidéo de 54 s) les redites sont
    # traitées ICI, avant la durée : la phrase redite est réécrite (ou retirée), puis la durée est complétée
    from . import faits, regles, style_recit, texte_niche
    if not simulation():
        style_recit.sans_redite(script, articles_, journal)
    for _ in range(3):
        reps = regles.repetitions(script["phrases"])
        if not reps or simulation():
            break
        i, j = reps[0]
        n0 = len(script["phrases"])
        try:
            regles.reparer(script, [dict(regle="repetition", ecran=i, avant=j, message=f"écran {i + 1} : redit l'écran {j + 1}")],
                           articles_, {}, journal)
        except ia.AucuneIA:
            break
        if len(script["phrases"]) == n0 and regles.repetitions(script["phrases"]) == reps:
            break                                        # redite gardée (phrase protégée) : on n'insiste pas
    planifie = bool((script.get("_dossier") or {}).get("plan"))
    if not simulation() and not planifie:                # (27/12) d'abord les étapes clés oubliées, à leur date
        faits.ajouter_les_etapes(script, controle.duree_estimee, DUREE_TEXTE_MIN + 8, journal)
    for essai_ in range(3):
        if controle.duree_estimee(script["phrases"]) >= DUREE_TEXTE_MIN or simulation() or planifie:
            break
        avant = len(script["phrases"])
        try:
            controle.controle_texte_ajout(script, (faits.pour_ajout(script) if essai_ < 2 else []) or articles_, journal, strict=essai_ < 2)
        except ia.AucuneIA:
            break
        except Exception as e:                           # réponse illisible : nouvel essai au tour suivant
            journal(f"  🔒 ajout de faits impossible ({str(e)[:80]})")
        journal(f"  🔒 texte trop court : {len(script['phrases']) - avant} phrase(s) de faits ajoutée(s) avant les images")
    if any(p.get("ajout") for p in script["phrases"]) and not simulation():
        prouver(script, articles_, journal)              # (24/12, Pompéi 3) une phrase ajoutée est vérifiée comme les autres
        retirer_les_fausses(script, articles_, journal)
        faits.sans_ajout_redit(script, controle.duree_estimee, DUREE_TEXTE_MIN, journal)
        for p in script["phrases"]:
            p["voix"] = p.get("voix") or controle.nombres.dire_les_nombres(p["ecrit"])
    if not simulation():                                 # (26/12) toujours trop court : des faits prouvés sont ajoutés sans IA
        faits.allonger(script, controle.duree_estimee, DUREE_TEXTE_MIN, journal)
    noms_accentues(script, articles_)                    # les phrases ajoutées aussi
    CH.ajouter_articles_oublies(script, journal)
    if script.get("chapitres"):                          # (27/12) « Petition » sous l'horloge
        script["chapitres"] = [avec_accents(c) for c in script["chapitres"]]
    if format_ == "histoire":
        faits.rattacher(script)
        prouves = {f["n"]: f.get("annee") for f in faits.de(script.get("_dossier"))}
        for p in script["phrases"][1:-1]:                # « Le 26 septembre » sans année : celle de son fait
            if p.get("ajout") and recit.annee_de(p) is None:
                p["annee"] = next((prouves[n] for n in faits.numeros(p) if prouves.get(n) is not None), None)
        CH.remettre_dans_l_ordre(script, journal)
    CH.alleger_reperes(script, articles_, journal)
    if planifie:
        from . import plan
        plan.retablir(script, journal)
    style_recit.alleger(script, journal)                 # « Alors… Alors… Sauf que… Sauf que… »
    commun.question_a_la_fin(script)
    for p in script["phrases"][:-1]:                     # (26/12, Magellan : deux phrases sans point) la toute dernière retouche
        if texte_niche.bien_bornee(p.get("ecrit")) != p.get("ecrit"):
            p["ecrit"] = texte_niche.bien_bornee(p["ecrit"])
            p.pop("voix", None)
    for p in script["phrases"]:
        p["voix"] = p.get("voix") or controle.nombres.dire_les_nombres(p["ecrit"])
    script["_texte_gele"] = True


DUREE_TEXTE_MIN = 60          # (20/12) estimation à 3,5 mots/s (±3 s mesuré) ; le montage allonge l'écran final de 3,5 s au plus


def texte_niche(script, sujet, articles_, format_, B, journal=print):
    """(12/12, « comme une discussion avec une grande IA ») texte des niches : vérifié, réécrit EN ENTIER par la grande IA
    qui l'a écrit, lu par un lecteur ; puis seulement des retouches sûres sans IA ; une faute qui reste = grave."""
    from . import chronologie as CH, coherence, liste_controle, recit, wikidata
    rapide = mode_rapide()
    # (27/12, Mongols : deux relectures ici, puis trois à la porte du texte ; toutes les IA vidées pour un seul sujet) un texte écrit
    # case par case d'après le plan est jugé et corrigé une seule fois, FINI, par `textes.juger`
    planifie = bool((script.get("_dossier") or {}).get("plan"))
    script = script if planifie else recit.ameliorer(script, sujet, articles_, format_, journal,
                             tours=recit.TOURS_RAPIDE if rapide else None, budget_s=recit.BUDGET_RAPIDE_S if rapide else None)
    if not simulation() and not planifie and not recit.complet(script):
        # (20/12, porte 1) jamais un récit que personne n'a lu ni corrigé : on attend une grande IA (15 min au plus), sinon la
        # création repart après la remise à zéro des IA (IAEpuisees → 9 h 05), au lieu d'un texte bancal fabriqué quand même
        journal("  🔒 récit pas encore vérifié, lu et corrigé par les grandes IA : nouvel essai")
        def encore():
            s = recit.ameliorer(script, sujet, articles_, format_, journal, tours=1, budget_s=recit.BUDGET_RAPIDE_S)
            if not recit.complet(s):
                raise ia.AucuneIA("aucune grande IA libre pour vérifier, lire et corriger le récit")
            return s
        try:
            script = avec_ia(encore, journal)
        except IAEpuisees as e:
            e.script = script                               # (22/12) la meilleure version, gardée en brouillon
            raise
    if not planifie:                                     # (« vers 1155 ou 1162 » devenait « 1162 ») les faits du plan sont déjà prouvés
        wikidata.corriger(script, journal)
    CH.retirer_meta(script, journal)
    CH.ajouter_article(script, journal)
    coherence.sans_markdown(script, journal)
    coherence.decouper(script, journal)
    from .histoire import annees_negatives_en_clair     # (16/12, Rome) « En -390 » → « En 390 av. J.-C. » (écran et voix)
    for p in script.get("phrases") or []:
        for k in ("ecrit", "voix"):
            if p.get(k):
                p[k] = annees_negatives_en_clair(p[k])
    if format_ == "histoire":
        CH.remettre_dans_l_ordre(script, journal)
    liste_controle.nettoyer(script, articles_, journal)
    from . import texte_niche                           # (17/12) tutoiement, attributions vagues, dates, description
    from . import style_recit                          # (26/12) mots simples, avant que les preuves relisent tout
    if not simulation():
        style_recit.simplifier(script, journal)
    texte_niche.nettoyer(script, journal)
    try:                                                # (19/12) chaque phrase confrontée au passage exact de ses sources
        # (27/12, Mongols 2) avec un plan, ces réparations abîmaient des phrases déjà conformes à leur fait (accroche remplacée,
        # phrase devenue « ... », « En 1205 » inventé) : la porte du texte confronte tout aux sources, une seule fois
        if not planifie:
            prouver(script, articles_, journal)
        retirer_les_fausses(script, articles_, journal)
    except Exception as e:
        journal(f"  (preuves impossibles : {str(e)[:80]})")
    n = langue.corriger(script, journal, articles_)
    if n:
        B.ajouter("texte", f"{n} faute(s) d'orthographe ou de grammaire corrigée(s)", corrige=True, solution="LanguageTool + IA")
    script["question"] = coherence.question_finale(script) if hasattr(coherence, "question_finale") else script.get("question")
    verrouiller_texte(script, articles_, format_, journal)
    try:                                                # (18/12, P9) fiche des faits rangée avec la vidéo
        from . import fiche as FI
        FI.ranger(script, articles_, journal)
    except Exception as e:
        journal(f"  (fiche des faits impossible : {str(e)[:80]})")
    for f in CH.problemes(script, articles_, format_):
        if f["grave"] and f["code"] not in CH.POUR_LA_REECRITURE:
            B.ouvrir("texte", f"phrase {f['phrase']} : {f['texte']}", f["phrase"], "grave")
        elif f["grave"]:                                # (16/12) trou majeur : signalé à l'auteur, jamais bloquant
            script.setdefault("_avis_texte", []).append(f"écran {f['phrase'] + 1} : {f['texte']}")
    fautes_restantes(script, journal)
    lec = (script.get("_recit") or {}).get("lecture") or {}
    if lec.get("note") is not None:
        B.ajouter("texte", f"lecteur ({lec.get('par')}) : {lec['note']}/10", corrige=lec["note"] >= recit.NOTE_MIN,
                  solution="texte entier réécrit par la grande IA" if len((script.get("_recit") or {}).get("tours") or []) > 1 else "")
    if controle.duree_estimee(script["phrases"]) < 58:
        B.ouvrir("texte", f"texte un peu court (environ {controle.duree_estimee(script['phrases']):.0f} s)", None, "grave")
    return script


def fabriquer(sujet, R, n=1, total=1, journal=print, format_="histoire", secours=False, etat=None, attendre=None):
    """Une vidéo complète, découpée en ÉTAPES qui se reprennent (demande de l'auteur du 24/11 : une étape qui plante recommence
    à cette étape, jamais toute la vidéo). Chaque étape réussie est gardée dans `etat` ; une étape qui plante est refaite seule
    (3 essais), et si elle échoue encore, creer rappelle fabriquer avec le même `etat` : on repart de cette étape. À l'intérieur
    d'une étape, ce qui est fait est gardé aussi (voix des phrases déjà dites, images déjà trouvées, écrans déjà montés).
    `secours` (dernière tentative) : voix Kokoro, pas de regard de l'IA sur les images."""
    E = etat if etat is not None else {}
    from . import niches as _niches                       # (12/12) chaque IA sait ce qu'est la vidéo (niche, pas actualité)
    ia.CONTEXTE = _niches.contexte(format_ or sujet.get("niche"))
    if "vid" not in E:
        vid = f"{maintenant():%Y%m%d-%H%M%S}" + (f"-{os.environ['MACHINE']}" if os.environ.get("MACHINE") else "")
        E.update(vid=vid, dossier=os.path.join(SORTIE, vid), t0=time.time(), B=controle.Bulletin(), faites=[])
        os.makedirs(E["dossier"], exist_ok=True)
        avancement.demarrer(vid, "video", sujet["titre"])
    else:
        journal(f"  ↪ reprise à l'étape « {next((x for x in ETAPES if x not in E['faites']), 'fin')} » (le reste est gardé)")
    vid, dossier, B = E["vid"], E["dossier"], E["B"]
    pre = f"Vidéo {n}/{total} — " if total > 1 else ""

    def etape(nom, pourcent, fonction):
        if nom in E["faites"]:
            avancement.etape_finie(nom, deja=True)            # faite avant (reprise) : elle ne compte pas dans le pourcentage
            return
        avancement.etape(pre + ETAPES[nom], pourcent, sujet["titre"] if nom == "articles" else "", nom=nom)
        for essai in range(3):
            try:
                t_etape = time.time()
                fonction()
                E.setdefault("durees", {})[nom] = round(time.time() - t_etape)   # durée de chaque étape (page Santé)
                E["faites"].append(nom)
                avancement.etape_finie(nom)
                return
            except Exception as e:
                traceback.print_exc()
                if essai == 2 or isinstance(e, IAEpuisees):     # IA épuisées : refaire l'étape ne servirait à rien
                    raise
                journal(f"  ⟳ étape « {ETAPES[nom]} » ratée ({str(e)[:120]}) : elle recommence (essai {essai + 2}/3)")
                time.sleep(15)

    # ---------- 1. articles (déjà lus par creer quand la richesse du sujet a été vérifiée)
    def articles():
        if E.get("articles") is not None:
            pass
        elif simulation():
            E["articles"] = []
        else:                                                 # les pages Wikipédia du sujet
            from . import niches
            E["articles"] = niches.articles(sujet, journal)
        journal(f"  {len(E['articles'])} source(s) : " + ", ".join(f"{a['media']} ({len(a.get('texte') or '')} car.)" for a in E["articles"]))
    etape("articles", 5, articles)

    # ---------- 2. texte (écriture, vérification des faits, contrôle 1/4)
    def ecriture():
        if simulation():
            E["script"] = script_simulation(sujet)
            return
        from . import brouillon, dossier as DS, textes          # (27/12) texte déjà prêt et noté dans la réserve : rien à écrire
        reserve = textes.pret(sujet, format_)
        if reserve:
            E["script"], E["dossier_sujet"], E["texte_pret"] = reserve["script"], reserve.get("dossier") or {}, True
            journal(f"  📚 texte de la réserve : {reserve['note']}/10 par {reserve['par']}")
            return
        ancien = brouillon.reprendre(sujet, format_, journal)   # (22/12) récit déjà écrit avant un arrêt faute d'IA : repris
        E["script"] = ancien["script"] if ancien else None
        E["dossier_sujet"] = (ancien or {}).get("dossier") or (textes.lire(sujet.get("id")) or {}).get("dossier") \
            or E.get("dossier_sujet") or DS.preparer(sujet, E["articles"], journal)
        if E["script"]:
            E["script"]["_dossier"] = E["dossier_sujet"]
        relever_les_faits(sujet, E["articles"], format_, E["dossier_sujet"], journal)      # (26/12) les faits prouvés D'ABORD
    etape("ecriture", 12, ecriture)

    def texte():
        if simulation() or E.get("texte_pret"):
            return
        from . import brouillon, textes
        try:                                                  # (27/12) la porte : pas de bon texte = aucune voix, aucune image
            E["script"], _, _ = textes.ecrire(sujet, E["articles"], format_, B, journal,
                                                 E.get("dossier_sujet") or (E["script"] or {}).get("_dossier"), E["script"])
        except textes.TexteRefuse as e:
            textes.ranger(sujet, format_, e.script, e.jugement, e.dossier, journal)
            depot.enregistrer(lambda: brouillon.oublier(sujet), "Brouillon refusé retiré")
            raise IAEpuisees(str(e)) from e
        except IAEpuisees as e:
            brouillon.garder(sujet, format_, getattr(e, "script", None), E.get("dossier_sujet"), journal)
            raise
    etape("texte", 22, texte)
    script = E["script"]
    for i in range(len(script["phrases"])):
        controle.uid(script, i)                               # numéro fixe de chaque phrase (noms des fichiers)
    monter = montage.monter_anime

    # ---------- 3. voix (contrôle 2/4) : seules les phrases pas encore dites
    def voix():
        if secours and not E.get("voix_kokoro"):              # mode secours : toute la voix en Kokoro (jamais deux voix mêlées)
            for p in script["phrases"]:
                p.pop("mots", None)
            E["voix_kokoro"] = True
        # (06/12) vidéo corrigée : la voix de l'ancienne version (phrases inchangées reprises telles quelles par la mémoire)
        E["nom_voix"] = "kokoro-ff_siwis" if E.get("voix_kokoro") else (E.get("voix_forcee") or R["video"]["voix"])
        E["vitesse"] = float(R["video"]["vitesse"])
        script["phrases"][0]["_premiere"] = True              # accroche : voix plus vivante (voix.emotion)
        a_dire = [p for p in script["phrases"] if not p.get("mots") or not os.path.exists(p.get("son", ""))]
        for p in a_dire:
            p["son"] = os.path.join(dossier, f"voix{p['uid']:03d}.wav")
        if simulation():
            for p in a_dire:
                p["duree"], p["mots"] = voix_simulation(p, p["son"])
        elif a_dire:
            script["voix_utilisee"] = V.preparer(a_dire, E["nom_voix"], E["vitesse"], journal,
                                                 suivi=lambda k, nb: avancement.progres_etape("voix", k / nb, f"phrase {k}/{nb}"),
                                                 memoire=os.path.join(dossier, "memoire_voix"))
        for i, p in enumerate(script["phrases"]):
            if p.get("_voix_defaut"):                         # repris par la boucle de la vidéo finie
                B.ouvrir("voix", p["_voix_defaut"], p["uid"])

    # ---------- 4. story-board (cartes de l'époque ou motion design), en même temps que la voix
    def realisation():                                    # nouveau style : l'IA réalisatrice choisit les scènes animées
        if not script.get("animation"):
            if simulation():
                from . import explication
                script["animation"] = explication.realiser(script, [], journal)
            elif format_ == "histoire":                       # l'Histoire en cartes : frontières de l'époque
                from . import histoire
                script["animation"] = histoire.realiser(script, E["articles"], journal, sujet)
            else:                                             # « Et si… ? » : motion design plein écran
                from . import explication
                script["animation"] = explication.realiser(script, E["articles"], journal)
        ph = script["phrases"]
        for i, p in enumerate(ph):                            # chaque phrase est « illustrée » par l'animation
            p["media"] = None if i == len(ph) - 1 else {"type": "anime", "id": f"anime{p['uid']}", "credit": ""}
            p["ecran"] = ""
        from . import niches
        script["etiquette"] = niches.ETIQUETTES[format_]      # « HISTOIRE », « ET SI… ? »
        script["valider_plans"] = int(R["video"].get("valider_plans", 0) or 0)       # story-board à valider par l'auteur
        script["sons_reconstitution"] = R["video"].get("sons_reconstitution", True)
        script["musique"] = R["video"].get("musique", True); script["bruitages"] = R["video"].get("bruitages", True)
        script["transitions"] = R["video"].get("transitions", False)
        noms = [a["media"] for a in E["articles"] if a.get("media") and len(a.get("texte") or "") >= 400]
        script["source_courte"] = ", ".join(list(dict.fromkeys(noms))[:2])
        journal("  scènes : " + " · ".join(f"{sc['type']} ({len(sc['phrases'])} ph.)" for sc in script["animation"]["scenes"]))

    # File d'attente APRÈS le texte (demande de l'auteur du 24/11) : articles et texte se préparent pendant l'attente, la partie
    # lourde (voix, images, montage) démarre dès que la place se libère.
    if attendre and not E.get("file_passee"):
        attendre()
        E["file_passee"] = True
    # voix (processeur) et story-board (IA) EN MÊME TEMPS
    erreurs = []

    def fil_images():
        try:
            etape("images", 52, realisation)
        except Exception as e:
            erreurs.append(e)
    fil = threading.Thread(target=fil_images, daemon=True)
    fil.start()
    try:
        etape("voix", 30, voix)
    finally:
        fil.join()
    if erreurs:
        raise erreurs[0]

    def etat_regles(video=None):
        tags = ecrire.hashtags(script, sujet, R)
        return regles.verifier(script, E["articles"], tags, E.get("duree"), script.get("description") or "", script.get("question"),
                               video=video)

    def reparer_regles(pbs):
        """Corrige les passages fautifs et redit les phrases changées ; renvoie (textes changés, images changées)."""
        textes, images_, _ = regles.reparer(script, pbs, E["articles"], R, journal, sujet)
        # (11/12) aussi toute phrase SANS voix : une phrase ajoutée par une règle (faits des articles à la place d'une
        # redite) ou des numéros décalés par une phrase retirée faisaient planter le montage (« KeyError 'duree' » :
        # Cannabis et MrBeast abandonnés les 09 et 10/12)
        textes = set(textes or []) | {i for i, q in enumerate(script["phrases"]) if not q.get("duree") or not q.get("mots")}
        textes = {i for i in textes if 0 <= i < len(script["phrases"])}
        if textes:                                       # voix refaite pour ces phrases SEULEMENT (mémoire des voix)
            a_dire = [script["phrases"][i] for i in sorted(textes)]
            for i in textes:                             # phrase nouvelle : son fichier son à elle
                script["phrases"][i].setdefault("son", os.path.join(dossier, f"voix_n{controle.uid(script, i):03d}.wav"))
            if simulation():
                for q in a_dire:
                    q["duree"], q["mots"] = voix_simulation(q, q["son"])
            else:
                V.preparer(a_dire, E.get("nom_voix", R["video"]["voix"]), E.get("vitesse", 0.8), journal,
                           memoire=os.path.join(dossier, "memoire_voix"))
        return textes, images_

    # ---------- 4 bis. (22/12, n° 10 : ~26 min de contrôle final) TOUT ce qui se vérifie sans la vidéo est vérifié et corrigé
    # AVANT le dessin (règles du texte, planches, frise, durée réelle des voix) : avant, chaque correction après coup
    # redessinait la vidéo (Mongols : 16 min de « règles », Rome empire : 1 h 45 de contrôle final et de règles)
    def avant_dessin():
        for tour in range(3):
            E["duree"] = monter(script, dossier, "", dessiner=False)
            pbs = etat_regles()
            if not pbs or tour == 2:
                break
            journal(f"  règles avant le dessin (tour {tour + 1}) : " + " ; ".join(x["message"] for x in pbs))
            if any(x["regle"] == "duree" for x in pbs) and not simulation():
                try:                                      # durée RÉELLE des voix : des faits des sources complètent maintenant
                    controle.controle_texte_ajout(script, E["articles"], journal)
                except Exception as e:
                    journal(f"  ajout de faits impossible ({str(e)[:80]})")
            reparer_regles(pbs)
        journal("  ✅ rien à corriger avant le dessin" if not pbs else
                "  reste avant le dessin : " + " ; ".join(x["message"] for x in pbs))
    etape("avant_dessin", 66, avant_dessin)

    # ---------- 5. montage (les écrans déjà fabriqués sont gardés)
    E["fichier"] = fichier = os.path.join(dossier, f"buzz-{vid}.mp4")
    def montage_():
        options = {}
        if not simulation():                              # images fixes contrôlées sur images fixes AVANT le rendu
            def avant_rendu(sb, debuts, tour):
                avancement.etape(pre + f"Contrôle des images avant le dessin (tour {tour + 1})")
                f = controle.regarder_3d_avant_rendu(script, sb, debuts, dossier, B, journal, sans_ia=secours)
                if not f:
                    return False
                journal(f"  images vues avant le dessin (tour {tour + 1}) : " + ", ".join(f"écran {i + 1} ({p})" for i, (p, _) in f.items()))
                return controle.corriger_anime(script, f, tour, journal) > 0
            options["avant_rendu"] = avant_rendu
        E["duree"] = monter(script, dossier, fichier, suivi=lambda k, nb: avancement.progres_etape("montage", k / nb, f"écran {k}/{nb}"),
                            **options)
    etape("montage", 68, montage_)

    # ---------- 6. contrôle 4/4 : la vidéo finie (boucle jusqu'à zéro problème ; le tour en cours est gardé)
    def controle_final():
        # 4 tours au plus (amélioration 13 du 25/11 : la vidéo CAN avait fait 12 tours, 56 min) ; à partir du 2e tour, l'IA
        # ne regarde de nouveau que les écrans REFAITS (les autres ont déjà été jugés bons)
        a_revoir = None
        for tour in range(E.get("tour_video", 0), 4):
            E["tour_video"] = tour
            if tour >= 2 and time.time() - E["t0"] > 70 * 60:  # limite de temps : la vidéo arrive sur le site, « à vérifier »
                journal(f"  contrôle de la vidéo finie arrêté après {tour} tours (plus de 70 min de fabrication) : "
                        "les problèmes restants sont signalés dans le bulletin")
                return
            avancement.etape(pre + f"Contrôle 4/4 : la vidéo finie (tour {tour + 1})")
            avancement.progres_etape("controle_final", tour / 4)
            fautifs = controle.controle_video(fichier, script, dossier, B, journal, leger=simulation(), sans_ia=secours,
                                              seulement=a_revoir)
            trouves_ici = {(("voix" if a == "voix" else "video"), (None if i is None else controle.uid(script, i)))
                           for i, (_, a) in fautifs.items()}
            for l in B.ouverts():                             # revérifié : passage réglé
                if l["niveau"] in ("video", "voix") and (l["niveau"], l["ecran"]) not in trouves_ici:
                    B.fermer(l["niveau"], l["ecran"])
            if not fautifs:
                return
            journal(f"  vidéo finie (tour {tour + 1}) : {len(fautifs)} passage(s) à corriger : "
                    + ", ".join(f"{'vidéo' if i is None else f'écran {i + 1}'} ({p})" for i, (p, _) in fautifs.items()))
            if any(a == "anime" for _, a in fautifs.values()):
                # (la vue avant le rendu a déjà essayé le plan large : on passe directement à l'étape suivante)
                corrige_3d = tour < 2 and controle.corriger_anime(script, fautifs, tour, journal)
                fautifs = {i: v for i, v in fautifs.items() if v[1] != "anime"}
                # (Gizeh r14 du 29/11 : la 3D n'avait rien à corriger → on s'arrêtait AVANT de refaire la phrase mal prononcée,
                # restée ouverte → « à vérifier ») : les autres problèmes (voix…) sont toujours corrigés
                if not corrige_3d and not fautifs:
                    return                                    # (rendu long : 2 corrections au plus, le reste au bulletin)
            if fautifs:
                controle.corriger_ecrans(script, fautifs, dossier, B, journal, E.get("nom_voix", R["video"]["voix"]),
                                         E.get("vitesse", 0.8), E["articles"])
            avant = {p.get("uid"): p.get("_sig") for p in script["phrases"]}
            E["duree"] = monter(script, dossier, fichier)
            a_revoir = {i for i, p in enumerate(script["phrases"]) if avant.get(p.get("uid")) != p.get("_sig")}
            journal(f"  {script.get('_ecrans_refaits', 0)} écran(s) refait(s), le reste de la vidéo est inchangé")
    etape("controle_final", 87, controle_final)

    # ---------- 6 ter. RÈGLES vérifiées sur la vidéo entière (demande de l'auteur du 25/11) : seuls les passages fautifs
    # sont corrigés (voix refaite pour les seules phrases changées, seuls les écrans changés remontés), puis TOUT est
    # revérifié pour qu'une correction ne casse rien ailleurs ; il reste une règle cassée = « à vérifier », jamais publiée
    def regles_():
        finie = None if simulation() else fichier
        pbs = etat_regles(finie)
        for tour in range(2):
            if not pbs:
                break
            journal(f"  règles (tour {tour + 1}) : " + " ; ".join(x["message"] for x in pbs))
            textes, images_ = reparer_regles(pbs)
            if textes or images_:
                E["duree"] = monter(script, dossier, fichier)
                journal(f"  {script.get('_ecrans_refaits', 0)} écran(s) refait(s) seulement")
            pbs = etat_regles(finie)
        # problème ouvert sur une phrase qui n'existe plus (retirée par une règle) : clos (vidéo CAN r14 du 25/11 : phrase
        # absurde retirée, mais son problème de voix restait ouvert et bloquait la vidéo)
        uids = {q.get("uid") for q in script["phrases"]}
        for l in B.lignes:
            if not l["corrige"] and l.get("ecran") is not None and l["ecran"] not in uids:
                l.update(corrige=True, solution="phrase retirée")
        # (séisme de LA du 30/11 : « texte un peu court (55 s) » restait ouvert et GRAVE alors que le contrôle final avait
        # ajouté 2 phrases de faits : vidéo de 67 s) : la durée RÉELLE de la vidéo finie tranche
        if float(E.get("duree") or 0) >= 61:
            for l in B.lignes:
                if not l["corrige"] and l["niveau"] == "texte" and re.search(r"\bcourt\b", l["probleme"]):
                    l.update(corrige=True, solution=f"vidéo finie de {float(E['duree']):.0f} s")
        fond = [x for x in pbs if regles.bloque(x)]       # (22/12, n° 9) seules les règles de FOND retiennent la vidéo
        E["regles"] = [x["message"] for x in fond]
        for x in fond:
            B.ouvrir("regles", x["message"], None if x.get("ecran") is None else controle.uid(script, x["ecran"]), "grave")["code"] = x["regle"]
        script["_avis"] = sorted(set(script.get("_avis") or []) | {x["message"] for x in pbs if not regles.bloque(x)})
        if not pbs:
            journal("  ✅ toutes les règles sont respectées")
    etape("regles", 94, regles_)

    # ---------- 6 quater. agent « rédacteur en chef » (27/11) : dernier regard sur la vidéo finie, défaut grave = à vérifier
    def chef():
        from . import equipe
        equipe.redacteur_en_chef(fichier, script, dossier, B, journal, articles=E.get("articles"))
    if not simulation() and not secours:
        etape("chef", 95, chef)

    # ---------- 6 quinquies. RÉPARATION de tout problème GRAVE (05/12, l'auteur : « ça aurait dû être réparé sans que je
    # vienne te le dire ! ») : phrase fautive réécrite d'après les articles ou retirée, image 3D corrigée, voix refaite, vidéo
    # remontée, puis TOUT est revérifié (règles, histoire, rédacteur en chef) ; 3 tours ; il en reste = vidéo refaite aussitôt
    def reparation_():
        from . import reparation
        # (26/12, l'auteur : « aucune intervention de ma part ») un défaut grave est réparé tout seul, même en mode rapide : seules
        # les phrases changées sont redessinées (2 tours au plus en mode rapide)
        for tour in range(reparation.TOURS_RAPIDE if mode_rapide() else reparation.TOURS):
            a_faire = reparation.a_reparer(script, B)
            if not a_faire:
                break
            journal(f"  🔧 réparation (tour {tour + 1}) : " + " ; ".join(f"{n} phrase {'?' if k is None else k + 1} : {r[:60]}"
                                                                        for n, k, r in a_faire))
            textes, scene, retiree = reparation.appliquer(script, a_faire, E["articles"], tour, journal)
            if not (textes or scene or retiree):
                journal("  🔧 aucune réparation sûre possible ce tour-ci")
                break
            if textes:
                a_dire = [script["phrases"][i] for i in sorted(textes)]
                if simulation():
                    for q in a_dire:
                        q["duree"], q["mots"] = voix_simulation(q, q["son"])
                else:
                    V.preparer(a_dire, E.get("nom_voix", R["video"]["voix"]), E.get("vitesse", 0.8), journal,
                               memoire=os.path.join(dossier, "memoire_voix"))
            E["duree"] = monter(script, dossier, fichier)
            reparation.fermer_pour_reverifier(B)
            regles_()
            if not simulation() and not secours:
                chef()
        reste = B.restants("grave")
        if reste:
            journal("  🔧 défaut grave toujours là après réparation : la vidéo sera refaite tout de suite — "
                    + " ; ".join(l["probleme"][:80] for l in reste))
        elif any(l.get("solution") == "réparé automatiquement" for l in B.lignes):
            journal("  ✅ tous les défauts graves ont été réparés automatiquement")
    etape("reparation", 96, reparation_)

    # ---------- 6 sexies. JAMAIS PIRE que la version d'avant (06/12, l'auteur : « pour une erreur corrigée, 3 erreurs
    # s'ajoutent ») : chaque défaut qui n'existait pas dans l'ancienne version et qui touche une phrase changée fait revenir
    # l'ancienne phrase ; s'il en reste, la nouvelle version n'est pas gardée (`refaire_video` garde l'ancienne)
    def comparaison():
        from . import defauts
        tags = ecrire.hashtags(script, sujet, R)
        for tour in range(2):
            neufs = defauts.nouveaux(E["defauts_avant"], script, E["articles"], tags, E.get("duree"))
            if not neufs:
                break
            journal("  ⚖️ défauts NOUVEAUX par rapport à l'ancienne version : " + " ; ".join(x["message"][:70] for x in neufs))
            remis = defauts.revenir(script, neufs, E["version_avant"], journal)
            if not remis:
                break
            a_dire = [script["phrases"][i] for i in sorted(remis)]
            if simulation():
                for q in a_dire:
                    q["duree"], q["mots"] = voix_simulation(q, q["son"])
            else:
                V.preparer(a_dire, E.get("nom_voix", R["video"]["voix"]), E.get("vitesse", 0.8), journal,
                           memoire=os.path.join(dossier, "memoire_voix"))
            E["duree"] = monter(script, dossier, fichier)
            regles_()
        neufs = defauts.nouveaux(E["defauts_avant"], script, E["articles"], tags, E.get("duree"))
        pire = [x["message"] for x in neufs]
        graves = B.resume()["graves_restants"]
        if graves > E.get("graves_avant", 0):
            pire.append(f"{graves} problème(s) grave(s) au lieu de {E.get('graves_avant', 0)}")
        # (12/12, recherche d'outils) aucun défaut nouveau : le juge regarde les DEUX vidéos (son compris), dans les deux
        # ordres ; il préfère l'ancienne les deux fois = la correction l'a rendue pire
        if not pire and E.get("video_avant_url") and not simulation() and os.path.exists(fichier):
            try:
                ancienne = os.path.join(dossier, "ancienne_version.mp4")
                req = urllib.request.Request(E["video_avant_url"], headers={"User-Agent": ROBOT_UA})
                with urllib.request.urlopen(req, timeout=300) as r, open(ancienne, "wb") as f:
                    f.write(r.read())
                from . import equipe
                if equipe.comparer_versions(ancienne, fichier, dossier, journal) == "ancienne":
                    pire.append("le juge préfère l'ancienne version dans les deux ordres de présentation")
            except Exception as e:
                journal(f"  ⚖️ comparaison des deux vidéos impossible ({str(e)[:100]})")
        E["pire"] = pire
        journal("  ⚖️ la nouvelle version est PIRE que l'ancienne (" + " ; ".join(pire[:4]) + ") : l'ancienne sera gardée"
                if pire else "  ⚖️ aucun défaut nouveau par rapport à l'ancienne version")
    if E.get("version_avant"):
        etape("comparaison", 96, comparaison)
    bulletin = B.resume()
    journal(f"  bulletin : note {bulletin['note']}/100, {bulletin['corriges']} correction(s), "
            f"{bulletin['restants']} problème(s) restant(s), {len(bulletin['sautes'])} contrôle(s) non fait(s)")

    # ---------- 7. rangement (Release GitHub = adresse publique pour Buffer)
    def rangement():
        os.makedirs(MINIATURES, exist_ok=True)
        # (05/12, choix n° 8) couverture DESSINÉE collée à la fin de la vidéo : TikTok la prend comme couverture
        png = None
        if not simulation() and R["video"].get("couverture_dessinee", True) and "_couverture_ms" not in E:
            from . import couverture
            ms, png = couverture.fabriquer(fichier, script, script.get("etiquette") or "HISTOIRE", dossier, journal)
            if ms:
                E["_couverture_ms"] = ms
                E["duree"] = couverture.duree(fichier)
            else:
                try:
                    couverture.alleger(fichier)           # (22/12) sans couverture collée : allégée quand même
                except Exception as e:
                    journal(f"  vidéo non allégée ({str(e)[:80]})")
        if png:
            from . import couverture
            couverture.miniature(png, os.path.join(MINIATURES, f"{vid}.jpg"))
        else:
            montage.miniature(fichier, os.path.join(MINIATURES, f"{vid}.jpg"))
        try:                                                  # tout le travail, pour pouvoir REFAIRE en corrigeant
            travail = [refaire.archiver(script, E["articles"], B.resume(), dossier, vid)]
        except Exception as e:
            journal(f"  travail non archivé ({str(e)[:80]}) : « refaire » repartira de zéro")
            travail = []
        E["url"] = depot.publier_release(f"v-{vid}", script["titre"], [fichier] + travail)
    etape("rangement", 95, rangement)

    mode = R["publication"]["mode"]
    # (18/12) « auto » coupé (essais, pause) = JAMAIS mis dans la file tout seul, même si le mode est « auto » : les vidéos
    # d'essai du studio documentaire étaient marquées « à publier » et seraient parties au créneau suivant
    if not R["publication"].get("auto", False):
        mode = "cocher"
    articles_ = E["articles"]
    if script.get("_storyboard"):
        STORYBOARDS[vid] = script["_storyboard"]
    return dict(id=vid, tag=f"v-{vid}", url=E["url"], titre=script["titre"], accroche=script.get("accroche", ""),
                sujet_id=sujet["id"], sujet=sujet["titre"],
                description=montage.affichable(script.get("description", "")), question=montage.affichable(script.get("question", "")),
                hashtags=ecrire.hashtags(script, sujet, R), duree=round(E["duree"], 1),
                sources=[dict(media=a["media"], titre=a["titre"], lien=a["lien"]) for a in articles_],
                verification=script.get("verification"), verifie=script.get("verifie", False),
                credits=credits_donnees(script.get("_storyboard")),
                style="anime", regles_non_respectees=E.get("regles", []),
                format=format_, voix=script.get("voix_utilisee", ""),
                humeur=script.get("humeur", ""), categorie=format_, texte=[p["ecrit"] for p in script["phrases"]],
                famille=script.get("famille", ""), facon=(script.get("_recit") or {}).get("facon"),
                essai=simulation(), cree_le=iso(), ia_quotas={k: dict(v) for k, v in ia.QUOTAS.items()}, fabrication_s=round(time.time() - E["t0"]), controles=bulletin,
                reprises=E.get("reprises", 0), couverture_ms=E.get("_couverture_ms") or 800,
                durees=E.get("durees", {}), refaite=E.get("refaite"), pire=E.get("pire") or [],
                avis=list(script.get("_avis") or [])[:20], **protection_resume(script),
                statut="a_verifier" if bulletin["graves_restants"] else
                       "a_publier" if (mode == "auto" and script.get("verifie")) else "nouvelle")


def protection_resume(script):
    """(15/12, A, B, H) Phrases gardées malgré un contrôle, et fausses alertes trouvées par la 2e preuve : dans la fiche."""
    from . import protection
    return protection.resume(script)


STORYBOARDS = {}                                       # id de vidéo → storyboard (aperçu en direct sur le site)


def ranger_apercu(v, file):
    """(28/11) Storyboard de la vidéo rangé dans docs/donnees/storyboards/<id>.json : le site le fait jouer dans le navigateur
    (« 👁️ Aperçu 3D »). Seuls ceux des vidéos encore dans la file sont gardés (le dépôt ne grossit pas sans fin)."""
    import json as _json
    dossier = os.path.join(os.path.dirname(MINIATURES), "donnees", "storyboards")
    sb = STORYBOARDS.get(v["id"])
    if sb:
        os.makedirs(dossier, exist_ok=True)
        with open(os.path.join(dossier, f"{v['id']}.json"), "w", encoding="utf-8") as f:
            _json.dump(sb, f, ensure_ascii=False, separators=(",", ":"))
        v["apercu"] = f"donnees/storyboards/{v['id']}.json"
    if os.path.isdir(dossier):
        gardes = {x["id"] for x in file.get("videos") or []}
        for nom in os.listdir(dossier):
            if nom.endswith(".json") and nom[:-5] not in gardes:
                os.remove(os.path.join(dossier, nom))


ETAPES = {"articles": "Lecture des sources", "ecriture": "Écriture du texte",
          "texte": "Contrôle 1/4 : vérification des faits et du texte", "voix": "Voix et calage des mots (contrôle 2/4)",
          "images": "Story-board : cartes et animations", "avant_dessin": "Contrôle 3/4 : vérification avant le dessin", "montage": "Dessin de la vidéo",
          "controle_final": "Contrôle 4/4 : la vidéo finie",
          "regles": "Contrôle : toutes les règles de la vidéo", "chef": "Contrôle : avis du rédacteur en chef (IA)",
          "reparation": "Réparation automatique des défauts graves",
          "comparaison": "Comparaison avec l'ancienne version",
          "rangement": "Rangement de la vidéo"}


def creer(nombre=1, sujet_id="", libre="", journal=print, format_="histoire", attendre=None):
    R = reglages()
    sujets = choisir_sujets(nombre, sujet_id, libre, journal, format_)
    if not sujets:
        noter("🎬 Aucun sujet à traiter (tout le catalogue est déjà en vidéo).", "erreur")
        return []
    faites, essais = [], 0
    for s in sujets:
        etat = {}
        if len(faites) >= nombre or essais >= nombre + 3:
            break
        journal(f"▶ Sujet : {s['titre']}")
        essais += 1
        v = None
        for tentative in range(4):                            # une vidéo commencée va au bout : reprise à l'étape ratée
            secours = tentative == 3
            try:
                v = fabriquer(s, R, len(faites) + 1, nombre, journal, format_, secours=secours, etat=etat, attendre=attendre)
                break
            except IAEpuisees as e:
                IA_EPUISEES.append(s.get("id"))
                from . import textes
                pourquoi = MESSAGE_TEXTE_REFUSE if isinstance(e.__cause__, textes.TexteRefuse) and reprises_ia() < REPRISES_IA_MAX else message_ia()
                avancement.finir(False, pourquoi)
                noter(f"⏸️ « {s['titre']} » : {pourquoi} ({str(e)[:100]})", "attention")
                return faites
            except Exception as e:
                traceback.print_exc()
                if tentative < 3:
                    etat["reprises"] = etat.get("reprises", 0) + 1
                    noter(f"🔁 « {s['titre']} » : étape ratée ({str(e)[:140]}) — reprise {tentative + 2}/4 à cette étape"
                          + (" en mode secours" if tentative == 2 else ""), "attention")
                    time.sleep(20)
        if v is None:
            avancement.finir(False, "Vidéo impossible après 4 tentatives")
            noter(f"❌ « {s['titre']} » : vidéo impossible après 4 tentatives", "erreur")
            remettre_apres_panne(s, format_, libre)
            continue

        vieux_tags = []

        def appliquer(v=v, s=s):
            file = lire("file.json") or {"videos": []}
            # (12/12, l'auteur : « les nouvelles vidéos doivent remplacer les anciennes, aucun doublon ») : une nouvelle vidéo
            # d'un sujet déjà sur le site remplace les anciennes versions non publiées (fichier vidéo et miniature compris)
            vieilles = versions_remplacees(file, v, None)
            file["videos"] = [x for x in file["videos"] if x not in vieilles]
            vieux_tags[:] = [x.get("tag") for x in vieilles if x.get("tag") and x.get("tag") != v.get("tag")]
            for x in vieilles:
                m = os.path.join(MINIATURES, f"{x['id']}.jpg")
                if os.path.exists(m) and x["id"] != v["id"]:
                    os.remove(m)
            if vieilles:
                noter(f"🧹 « {v['titre']} » remplace {len(vieilles)} ancienne(s) vidéo(s) du même sujet : "
                      + ", ".join(str(x.get("id")) for x in vieilles))
            file["videos"].insert(0, v)
            ranger_apercu(v, file)
            from . import brouillon, textes
            brouillon.oublier(s)
            textes.oublier(s)
            ecrire_donnees("file.json", file)
            noter(f"🎬 Nouvelle vidéo « {v['titre']} » ({v['duree']:.0f} s)"
                  + (" — à publier automatiquement" if v["statut"] == "a_publier" else " — à regarder puis cocher « À publier »"))
        depot.enregistrer(appliquer, f"Nouvelle vidéo : {v['titre']}")
        for tag in dict.fromkeys(vieux_tags):
            depot.supprimer_release(tag)
        avancement.finir(True, f"Vidéo prête : {v['titre']}")
        from . import reparation
        reparation.relancer(v, journal)                  # (05/12) défaut grave restant : refaite aussitôt, jamais laissée
        faites.append(v)
        if depot.en_ligne():                                  # sur GitHub : place libérée (la vidéo est dans la Release)
            shutil.rmtree(os.path.join(SORTIE, v["id"]), ignore_errors=True)
    return faites


def versions_remplacees(F, nv, vid):
    """Les versions qu'une vidéo refaite remplace : la vidéo refaite, toutes les autres versions du même sujet (même base
    d'identifiant, -r1, -r2…) et toute copie qui porte le même identifiant que la nouvelle (fabrication en double). Une
    version déjà PUBLIÉE sur TikTok est gardée (ses statistiques en dépendent), sauf si c'est elle qu'on refait."""
    import re
    base = re.sub(r"-r\d+$", "", nv["id"])
    sujet = nv.get("sujet_id")              # (12/12, l'auteur : « des doubles ») toute autre vidéo du MÊME sujet aussi
    return [x for x in F.get("videos") or [] if x is not nv
            and (re.sub(r"-r\d+$", "", str(x.get("id"))) == base or (sujet and x.get("sujet_id") == sujet))
            and (x.get("id") == vid or x.get("statut") != "publiee")]


GARDEE = "ancienne_gardee"     # refaire_video : correction refusée (version pire), l'ancienne vidéo est gardée — ce n'est pas une panne


def refaire_video(vid, etape="auto", remarque="", journal=print):
    """Refait la vidéo `vid` EN CORRIGEANT ce qui n'allait pas (robot/refaire.py) ; la nouvelle remplace l'ancienne."""
    import re
    R = reglages()
    file = lire("file.json") or {"videos": []}
    v = next((x for x in file["videos"] if x["id"] == vid), None)
    if not v:
        noter(f"🔁 Vidéo {vid} introuvable : rien à refaire.", "erreur")
        return GARDEE                                     # rien à refaire : relancer ne servirait à rien
    base = re.sub(r"-r\d+$", "", vid)
    n = 1 + max([int(m.group(1)) for x in file["videos"] for m in [re.match(re.escape(base) + r"-r(\d+)$", x["id"])] if m] or [0])
    v["_nouvel_id"] = f"{base}-r{n}"
    if v.get("format") not in NICHES:
        noter(f"🔁 « {v.get('titre')} » : vidéo de l'ancien thème, elle ne peut plus être refaite.", "erreur")
        return GARDEE
    from . import niches
    titre = v.get("sujet") or v["titre"]
    sujet = niches.trouver(v["format"], v.get("sujet_id")) or dict(niches.du_texte(v["format"], titre), id=v.get("sujet_id") or base)
    dossier = os.path.join(SORTIE, v["_nouvel_id"])
    avancement.demarrer(v["_nouvel_id"], "video", f"On refait : {v['titre']}")
    try:
        # (20/12, Rome empire : AucuneIA pendant la réécriture du texte = tâche plantée « en échec », jamais remise en file)
        etat, etape = avec_ia(lambda: refaire.preparer(v, sujet, etape, remarque, dossier, depot.depot(), R, journal), journal)
    except IAEpuisees:
        avancement.finir(False, message_ia())
        noter(f"⏸️ Refaire « {v['titre']} » : {message_ia()} (l'ancienne vidéo est gardée)", "attention")
        remettre_apres_remise({}, [], refaire=v["id"], etape=etape, remarque=remarque)
        return GARDEE
    except urllib.error.HTTPError as e:                       # vidéo de l'ancien code : pas d'archive de travail
        if e.code != 404:
            raise
        journal("  pas d'archive de travail (vidéo faite avant le 24/11 au soir) : le sujet est refait en entier")
        etat, etape = {}, "tout"
    nv = None
    for tentative in range(4):                                # comme une création : reprise à l'étape ratée
        try:
            nv = fabriquer(sujet, R, 1, 1, journal, v["format"], secours=tentative == 3, etat=etat)
            break
        except IAEpuisees:
            avancement.finir(False, message_ia())
            noter(f"⏸️ Refaire « {v['titre']} » : {message_ia()} (l'ancienne vidéo est gardée)", "attention")
            remettre_apres_remise({}, [], refaire=v["id"], etape=etape, remarque=remarque)
            return GARDEE
        except Exception as e:
            traceback.print_exc()
            if tentative < 3:
                noter(f"🔁 Refaire « {v['titre']} » : étape ratée ({str(e)[:120]}) — reprise {tentative + 2}/4", "attention")
                time.sleep(20)
    if nv is None:
        avancement.finir(False, "Vidéo non refaite après 4 tentatives")
        noter(f"❌ « {v['titre']} » n'a pas pu être refaite (l'ancienne est gardée).", "erreur")
        return None
    nv["refaite_de"] = vid
    if nv.get("pire"):                                        # (06/12) C : jamais une version pire que l'ancienne
        depot.supprimer_release(nv.get("tag"))
        noter(f"⚖️ « {v['titre']} » : la correction donnait une vidéo PIRE ({' ; '.join(nv['pire'][:3])}) — "
              "l'ancienne version est gardée telle quelle.", "attention")
        avancement.finir(True, "Correction refusée : l'ancienne version est gardée")
        return GARDEE

    a_supprimer = []

    def appliquer():
        # (05/12, l'auteur : « tous les doublons doivent être supprimés à chaque fois qu'une vidéo est recréée pour remplacer
        # l'ancienne version ») : la nouvelle version remplace TOUTES les versions du même sujet (-r1, -r2… et une 2e copie
        # du même numéro faite par une fabrication en double), avec leur fichier vidéo et leur miniature
        F = lire("file.json") or {"videos": []}
        vieilles = versions_remplacees(F, nv, vid)
        k = next((i for i, x in enumerate(F["videos"]) if x in vieilles), 0)
        F["videos"] = [x for x in F["videos"] if x not in vieilles]
        F["videos"].insert(min(k, len(F["videos"])), nv)
        ranger_apercu(nv, F)
        from . import brouillon
        brouillon.oublier(sujet)
        ecrire_donnees("file.json", F)
        a_supprimer[:] = [x.get("tag") for x in vieilles if x.get("tag") and x.get("tag") != nv.get("tag")]
        for x in vieilles:
            vieille = os.path.join(MINIATURES, f"{x['id']}.jpg")
            if os.path.exists(vieille) and x["id"] != nv["id"]:
                os.remove(vieille)
        noter(f"🔁 « {nv['titre']} » refaite ({etape}) : note {nv['controles']['note']}/100"
              + (f", corrige : « {remarque[:160]} »" if remarque else "") + " — l'ancienne version est remplacée"
              + (f" ({len(vieilles) - 1} doublon(s) supprimé(s))" if len(vieilles) > 1 else ""))
    depot.enregistrer(appliquer, f"Vidéo refaite : {nv['titre']}")
    for tag in dict.fromkeys(a_supprimer + [v.get("tag")]):
        if tag and tag != nv.get("tag"):
            depot.supprimer_release(tag)
    avancement.finir(True, f"Vidéo refaite : {nv['titre']}")
    from . import reparation
    reparation.relancer(nv, journal)                     # (05/12) défaut grave restant : une nouvelle version, tout de suite
    return nv


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--nombre", type=int, default=1)
    a.add_argument("--sujet", default="")
    a.add_argument("--libre", default="")
    a.add_argument("--format", default="histoire", choices=NICHES)
    a.add_argument("--auto", action="store_true", help="création automatique : seulement si activée dans les réglages")
    a.add_argument("--plan", action="store_true", help="répartir une série entre plusieurs machines (sortie GitHub « plan »)")
    a.add_argument("--paralleles", type=int, default=0)
    a.add_argument("--refaire", default="", help="identifiant de la vidéo à refaire en corrigeant")
    a.add_argument("--etape", default="auto", help="auto, texte, voix, images ou tout")
    a.add_argument("--remarque", default="", help="ce qui ne va pas (écrit par l'auteur)")
    a.add_argument("--origine", default="")
    o = a.parse_args()
    if o.plan and depot.en_ligne() and not simulation():
        # VÉRIFICATION DES CRÉDITS DES IA AVANT DE CRÉER (demande de l'auteur du 25/11) : pas assez d'IA gratuites
        # disponibles = la création est mise en attente (la garde la lancera d'elle-même), aucune machine ne démarre
        from . import credits
        n = 1 if o.refaire else max(1, min(10, o.nombre))
        moi = int(os.environ.get("GITHUB_RUN_ID") or 0)
        # (19/12) seulement les tâches lancées AVANT celle-ci (3 demandes ensemble se bloquaient l'une l'autre)
        en_cours = credits.en_fabrication(avant=moi) if moi else max(0, credits.en_fabrication() - 1)
        ok, resume, detail = credits.verifier(n, en_cours)
        libres = credits.places(en_cours) if ok else 0
        if libres < n:                                         # ce qui ne peut pas partir attend (une vidéo à la fois)
            demande = {k: v for k, v in dict(sujet=o.sujet, libre=o.libre, format=o.format, refaire=o.refaire,
                                             etape=o.etape, remarque=o.remarque, origine=o.origine or "attente").items() if v}
            for _ in range(n - libres):
                credits.mettre_en_attente(dict(demande, nombre="1"), resume.lstrip("⏸️ "), detail)
            if not libres:
                if os.environ.get("GITHUB_OUTPUT"):
                    with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                        f.write("plan=[]\nparalleles=1\n")
                return
            o.nombre = libres
    if o.refaire and o.plan:
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write('plan=[{"k": 1, "sujets": ""}]\nparalleles=1\n')
        return
    if o.refaire:
        r = refaire_video(o.refaire, o.etape, o.remarque)
        # (11/12) « correction refusée, l'ancienne version est gardée » est un résultat NORMAL : la tâche finit en succès.
        # Avant, elle finissait en échec : la garde croyait la machine de GitHub « arrêtée en route » et relançait 2 fois
        # la même correction (1 h 30 chacune, même résultat), puis écrivait « arrêtée 3 fois » dans le journal.
        if r is None:                                       # vraie panne : 4 tentatives ratées
            raise SystemExit(1)
        return
    if o.plan:
        import json
        n_par = max(1, min(5, o.paralleles or int(reglages()["creation"].get("paralleles", 5))))
        plan = planifier(max(1, min(10, o.nombre)), o.format, o.sujet, o.libre, n_par)
        print(f"Plan : {len(plan)} vidéo(s), {n_par} machine(s) en même temps : {plan}")
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                # toutes les machines démarrent (articles et texte préparés pendant l'attente) ; la file commune limite
                # la partie lourde à `n_par` vidéos en même temps
                f.write(f"plan={json.dumps(plan)}\nparalleles={min(10, max(n_par, len(plan)))}\n")
        return
    if o.auto and not reglages()["creation"].get("auto"):
        print("Création automatique coupée dans les réglages : rien à faire.")
        return
    limite = max(1, min(5, int(reglages()["creation"].get("paralleles", 5))))
    attendre = None if simulation() else (lambda: avancement.attendre_son_tour(limite))   # file commune, après le texte
    faites = creer(max(1, min(10, o.nombre)), o.sujet, o.libre, format_=o.format, attendre=attendre)
    if IA_EPUISEES:
        remettre_apres_remise(dict(format=o.format, libre=o.libre, origine=o.origine), IA_EPUISEES)
    if not faites and not IA_EPUISEES:                      # (14/12) IA épuisées = arrêt voulu, pas une panne à relancer
        raise SystemExit(1)


if __name__ == "__main__":
    main()
