"""Contrôle qualité : bulletin de chaque vidéo, vidéo finie (format, durée, voix réécoutée, planches regardées par l'IA),
ajout de faits à un texte trop court, contrôle avant publication. Les règles sont dans regles.py.

Un problème GRAVE non corrigé (ou un contrôle qui n'a pas pu se faire) = statut « a_verifier » : jamais publiée
automatiquement. Un problème « moyen » (à écouter, à regarder) baisse la note mais ne bloque pas.
"""
import json
import os
import re
import subprocess
import urllib.request

from . import commun, ia, nombres
from . import voix as V

class Bulletin:
    """Problèmes trouvés. Un problème reste OUVERT jusqu'à ce que la revérification du passage le trouve réglé ;
    la vidéo n'est gardée qu'avec zéro problème ouvert (consigne de l'auteur du 24/11)."""
    def __init__(self):
        self.lignes = []; self.sautes = []

    def ouvrir(self, niveau, probleme, ecran=None, gravite="moyen"):
        for l in self.lignes:                         # même passage, même niveau : on compte un essai de plus
            if not l["corrige"] and l["niveau"] == niveau and l["ecran"] == ecran:
                l.update(probleme=str(probleme)[:200], essais=l.get("essais", 1) + 1)
                return l
        l = dict(niveau=niveau, ecran=ecran, gravite=gravite, probleme=str(probleme)[:200], corrige=False, essais=1)
        self.lignes.append(l)
        return l

    def fermer(self, niveau, ecran, solution=""):
        for l in self.lignes:
            if not l["corrige"] and l["niveau"] == niveau and l["ecran"] == ecran:
                l.update(corrige=True, solution=solution or l.get("solution", ""))

    def ajouter(self, niveau, probleme, ecran=None, gravite="moyen", corrige=False, solution=""):
        """Problème trouvé et (si corrige) déjà réglé sur place."""
        self.lignes.append(dict(niveau=niveau, ecran=ecran, gravite=gravite, probleme=str(probleme)[:200], corrige=corrige,
                                essais=1, solution=solution))

    def ouverts(self, niveau=None):
        return [l for l in self.lignes if not l["corrige"] and (niveau is None or l["niveau"] == niveau)]

    def saute(self, controle):
        if controle not in self.sautes:
            self.sautes.append(controle)

    def restants(self, gravite=None):
        return [l for l in self.ouverts() if gravite is None or l["gravite"] == gravite]

    def note(self):
        """100 = aucun problème restant et tous les contrôles faits. (Nvidia du 05/12 : une phrase hors sujet laissée par le
        rédacteur en chef donnait encore 75/100) : un défaut GRAVE restant = 49 au plus, la vidéo est clairement à refaire."""
        n = max(0, 100 - sum(25 if l["gravite"] == "grave" else 10 for l in self.ouverts()) - 10 * len(self.sautes))
        return min(n, 49) if any(l["gravite"] == "grave" for l in self.ouverts()) else n

    def resume(self):
        return dict(note=self.note(), lignes=self.lignes, sautes=self.sautes,
                    corriges=sum(1 for l in self.lignes if l["corrige"]), restants=len(self.ouverts()),
                    graves_restants=len(self.restants("grave")) + len(self.sautes))


# ------------------------------------------------------------------ 1. texte
CONSIGNE_REECRIRE = """Tu corriges certaines phrases d'un texte de vidéo TikTok (chaîne « Buzz et insolite »). On te donne le
texte complet numéroté, les articles, et pour chaque phrase à corriger le problème. Réécris SEULEMENT ces phrases,
avec des faits présents dans les articles. Pour chacune : "voix" (nombres en lettres), "ecrit" (nombres en chiffres),
"ecran" (chiffre fort ou nom, 3 mots max, ou ""), "image" (2 à 4 mots anglais concrets et filmables), "entite" (la vraie
personne / le lieu / l'objet dont parle la phrase, comme le titre de son article Wikipédia, ou "").
Si on te demande d'AJOUTER des phrases, donne-les dans "ajouts" (même format + "apres": numéro de la phrase après laquelle
elle se place, À SA PLACE DANS L'ORDRE DU RÉCIT : un fait du début de l'événement ne va jamais à la fin), sans jamais
redire un fait déjà raconté.
Réponds uniquement en JSON : {"phrases": {"numéro": {...}}, "ajouts": [{...}]}"""


def _mots(t):
    return len(re.findall(r"\w+", t))


def _dit(p):
    """(19/12) Texte DIT d'une phrase ; une phrase ajoutée par la réécriture du récit n'a pas encore sa version « voix »
    (KeyError 'voix' : Yellowstone refaite 2 fois pour rien le 19/12) : le texte écrit sert alors d'estimation."""
    # (26/12, « Et si la Terre arrêtait de tourner ? » : 103 s) la voix lit toujours le texte ÉCRIT (voix.preparer) : c'est lui que
    # l'on compte. Le champ « voix » de l'IA, parfois raccourci, faisait croire à un texte trop court → 5 phrases ajoutées pour rien
    if p.get("_voix_ia_gardee") and p.get("voix"):
        return p["voix"]
    return p.get("ecrit") or p.get("voix") or p.get("texte") or ""


DUREE_ASSEZ = 64          # secondes estimées : au-delà, on n'ajoute plus de phrases
DUREE_TEXTE_MAX = 75      # au-delà, la grande IA doit raccourcir (chronologie, « texte_long »)


def duree_estimee(phrases, mots_par_seconde=3.5):      # mesuré sur la vidéo GTA VI du 24/11 (voix Chatterbox)
    return sum(_mots(_dit(p)) for p in phrases) / mots_par_seconde + 0.18 * len(phrases) + 1.6


def couper_en_deux(phrase):
    """Coupe une phrase trop longue à la virgule SÛRE la plus proche du milieu : deux phrases. (05/12, vidéo Nvidia : coupes
    dans une citation, avant « qui avait répondu… », au milieu de « commission des Affaires étrangères ») : jamais dans une
    citation ni avant un relatif ; aucune coupe sûre = la phrase reste entière (une seule phrase dans la liste)."""
    from .coherence import coupe_sure
    def coupe(m):
        virgules = [k + 1 for k, x in enumerate(m[:-1]) if x.endswith(",") and coupe_sure(m, k + 1)]
        if not virgules:
            return None
        k = min(virgules, key=lambda k: abs(k - len(m) / 2))
        return " ".join(m[:k]).rstrip(",") + ".", " ".join(m[k:])
    e = coupe(phrase["ecrit"].split())
    if not e:
        return [phrase]
    e1, e2 = e
    e2 = e2[:1].upper() + e2[1:]
    if phrase.get("voix") in (None, "", phrase.get("ecrit")):
        v1, v2 = e1, e2
    else:
        v = coupe(phrase["voix"].split())
        v1, v2 = (v[0], v[1][:1].upper() + v[1][1:]) if v else (e1, e2)
    return [dict(phrase, voix=v1, ecrit=e1), dict(phrase, voix=v2, ecrit=e2, ecran="")]


def uid(script, i):
    """Numéro fixe d'une phrase (il ne change pas quand une phrase est ajoutée ou retirée) : sert au suivi des problèmes."""
    p = script["phrases"][i]
    if "uid" not in p:
        p["uid"] = max([q.get("uid", -1) for q in script["phrases"]] + [len(script["phrases"]) - 1]) + 1
    return p["uid"]


def _probe(fichier):
    d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                                            "-of", "json", fichier]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    return float(d["format"]["duration"]), v.get("width"), v.get("height"), any(s["codec_type"] == "audio" for s in d["streams"])


def sous_titres_ecoutes(fichier, phrases, debuts):
    """Écrans où la vidéo finie, réécoutée par Whisper, ne dit pas la phrase prévue (moins de 60 % des mots)."""
    entendus = V.mots_entendus(fichier, " ".join(str(p.get("ecrit") or "") for p in phrases))
    out = {}
    for i, p in enumerate(phrases):
        a, b = debuts[i] - 0.2, debuts[i] + p["duree"] + 0.3
        mots = [m for m in entendus if a <= (m[1] + m[2]) / 2 <= b]
        r = V.compris(p, mots)
        if r < 0.6:
            out[i] = r
    return out


def controle_video(fichier, script, dossier, B, journal=print, leger=False, sans_ia=False, seulement=None):
    """Niveau 4. Renvoie {n° d'écran (ou None = toute la vidéo): (problème, action)} ;
    action = "image", "titre", "voix", "allonger" (trop court) ou "refaire" (format, son)."""
    from . import montage
    ph = script["phrases"]; debuts, total = montage.debuts_et_total(ph)
    fautifs = {}
    duree, w, h, son = _probe(fichier)
    if (w, h) != (1080, 1920) or not son:
        fautifs[None] = (f"format {w}×{h}" + ("" if son else ", pas de son"), "refaire")
    if duree < 61 and not leger and not script.get("_allonger_impossible"):     # (l'essai sans réseau est court)
        # TikTok ne paie que les vidéos de PLUS d'1 minute : 61 s au moins, avec une marge (texte visé : 62 s)
        fautifs[None] = (f"vidéo de {duree:.0f} s : pas plus d'1 minute (pas payée par TikTok)", "allonger")
    if leger:                                             # essai sans réseau : contrôles techniques seulement
        return fautifs
    try:
        for i in sous_titres_ecoutes(fichier, ph, debuts):
            # la phrase seule (sans musique) est bien comprise : c'est Whisper que la musique gêne, pas la voix
            seule = V.compris(ph[i])
            if seule < V.SEUIL_COMPRIS:
                B.ouvrir("voix", f"voix à écouter : phrase comprise à {seule:.0%}", uid(script, i), "moyen")
    except Exception as e:
        B.saute(f"réécoute des sous-titres ({str(e)[:60]})")
    # cartes de l'Histoire : frontières tirées des données, rien à juger ; planches déjà regardées avant le dessin : pas deux fois
    if not est_motion(script) or script.get("_3d_regarde"):
        return fautifs
    lots = []
    for i in range(len(ph)):
        if i in fautifs or (seulement is not None and i not in seulement):
            continue                                       # (tours suivants) seuls les écrans refaits sont regardés de nouveau
        img = os.path.join(dossier, f"final{i:02d}.jpg")
        t = debuts[i] + max(0.5, float(ph[i]["duree"]) - 0.35)     # à la FIN de la phrase, animations terminées
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", fichier, "-frames:v", "1", "-vf", "scale=540:-2",
                        "-q:v", "4", img], check=False)
        if os.path.exists(img) and os.path.getsize(img) > 0:
            lots.append((i, img))
    return _regarder_anime(lots, script, fautifs, B, journal, sans_ia)


CONSIGNE_MOTION = """Tu contrôles une vidéo TikTok en MOTION DESIGN (planches animées : silhouette dessinée d'une
personne avec son nom, bulle de citation, chiffres, puce, flèche entre deux pays, horloge, liste). Ce n'est PAS une scène 3D :
le fond animé, les silhouettes simples et les grands textes sont VOULUS. Pour chaque image on te donne la phrase dite. Signale
seulement les VRAIS défauts visibles :
- "texte" : un texte coupé, qui déborde de l'écran, qui en chevauche un autre ou illisible ;
- "incoherent" : la planche contredit la phrase (autre personne, autre chiffre, autre pays) ;
- "vide" : l'image ne montre presque rien.
L'image est prise à la FIN de la phrase : un chiffre peut être écrit sans unité ni phrase autour, c'est voulu ; un chiffre
DIFFÉRENT de celui de la phrase est un défaut.
Réponds uniquement en JSON : {"images": [{"n": 1, "defaut": "aucun" | "texte" | "incoherent" | "vide", "explication": "…"}]}"""


def est_motion(script):
    """Vidéo en motion design plein écran (06/12, Nvidia r6 : jugée avec la consigne de la 3D → « 11 passages à corriger »)."""
    return (script.get("animation") or {}).get("style") == "explication"


def _regarder_anime(lots, script, fautifs, B, journal, sans_ia):
    """Regard de l'IA sur la vidéo 3D finie (avant : aucun, les défauts n'étaient vus que par l'auteur). Un plan fautif est
    rendu au robot (`principal` : plan large au 1er tour, action retirée au 2e)."""
    lots = [(n, c) for n, c in lots if n is None or n < len(script["phrases"]) - 1]   # (r13) jamais l'écran de la question
    if sans_ia or not lots:
        if sans_ia:
            B.saute("regard de l'IA sur la reconstitution 3D (mode secours)")
        return fautifs
    ph = script["phrases"]
    for essai in range(3):
        try:
            for k in range(0, len(lots), 5):
                paquet = lots[k:k + 5]
                d, _ = ia.regarder_json(CONSIGNE_MOTION, "\n".join(f"Image {j + 1} = phrase « {ph[n]['ecrit']} »" for j, (n, _) in enumerate(paquet)),
                                        [c for _, c in paquet], journal=journal)
                for r in d.get("images") or []:
                    try:
                        n = paquet[int(r.get("n")) - 1][0]
                    except (TypeError, ValueError, IndexError):
                        continue
                    if str(r.get("defaut") or "aucun").lower() not in ("aucun", "none", "ok", ""):
                        fautifs[n] = (f"motion design : {r.get('defaut')} — {str(r.get('explication') or '')[:120]}", "anime")
            return fautifs
        except ia.AucuneIA as e:
            if essai == 2:
                B.saute(f"regard de l'IA sur la reconstitution 3D (IA indisponible : {str(e)[:120]})")
            else:
                import time; time.sleep(60 * (essai + 1))
    return fautifs


def regarder_3d_avant_rendu(script, sb, debuts, dossier, B, journal=print, sans_ia=False):
    """(28/11) Une image fixe par phrase filmée en 3D, dessinée en quelques secondes, regardée par l'IA AVANT le rendu
    complet. Renvoie les plans fautifs (même forme que controle_video)."""
    from . import realisateur
    if sans_ia or not est_motion(script):
        return {}
    ph = script["phrases"]
    temps, numeros = [], []
    for i, p in enumerate(ph[:-1]):                        # l'image de la FIN de la phrase (animations terminées)
        temps.append(debuts[i] + max(0.5, float(p.get("duree") or 2) - 0.35)); numeros.append(i)
    if not temps:
        return {}
    try:
        fichiers = realisateur.apercus(sb, temps, os.path.join(dossier, "apercus"), journal)
    except Exception as e:
        B.saute(f"images fixes de la 3D ({str(e)[:80]})")
        return {}
    lots = [(i, f) for i, f in zip(numeros, fichiers) if os.path.exists(f) and os.path.getsize(f) > 0 and i < len(ph) - 1]
    return {i: v for i, v in _regarder_anime(lots, script, {}, B, journal, False).items() if v[1] == "anime"}


def corriger_anime(script, fautifs, tour, journal=print):
    """Motion design : la planche de chaque phrase signalée est refaite. Renvoie le nombre de planches changées."""
    ks = sorted(i for i, (_, a) in fautifs.items() if a == "anime" and i is not None)
    if not ks or not est_motion(script):
        return 0
    from . import explication
    explication.refaire_planches(script, ks, journal)
    return len(ks)


def phrase_absurde(t):
    """Phrase qui n'en est pas une : moins de 3 vrais mots, ou surtout des chiffres (« 18 7 18 », vidéo CAN r13 du 25/11)."""
    mots = re.findall(r"[A-Za-zÀ-ÿ]{2,}", t or "")
    chiffres = re.findall(r"\d+", t or "")
    return len(mots) < 3 or len(chiffres) > len(mots)


def simplification_valable(avant, apres, articles=()):
    """Une phrase simplifiée par l'IA doit rester une vraie phrase et parler de la même chose : au moins 1 mot sur 3 de
    l'ancienne phrase (sans les petits mots), AUCUN nombre ni nom propre nouveau, pas plus longue de moitié, et ses mots
    importants doivent se retrouver dans l'ancienne phrase ou dans les articles.
    (Vidéo Nvidia du 05/12 : la « phrase » à simplifier était « 2025. », sans aucun mot ; tout était alors accepté, et une
    petite IA a répondu par 3 phrases sur une éclipse solaire. Une phrase sans mot n'est jamais simplifiée.)"""
    if not apres.strip() or phrase_absurde(apres):
        return False
    a = {m.lower() for m in re.findall(r"[A-Za-zÀ-ÿ]{4,}", avant)}
    b = {m.lower() for m in re.findall(r"[A-Za-zÀ-ÿ]{4,}", apres)}
    if not a or len(a & b) < max(1, len(a) // 3):
        return False
    if len(apres.split()) > max(8, 1.5 * len(avant.split())) or len(re.findall(r"[.!?](?:\s|$)", apres.strip())) > 1:
        return False
    if set(re.findall(r"\d+", apres)) - set(re.findall(r"\d+", avant)):
        return False
    noms = lambda t: {m for m in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-ZÀ-Ý][a-zà-ÿ]{2,}", t.strip())}
    if noms(apres) - noms(avant) - {m.capitalize() for m in a}:
        return False
    corpus = " ".join(str(x.get("texte") or x.get("resume") or "") + " " + str(x.get("titre") or "") for x in articles or []).lower()
    if corpus:
        nouveaux = [m for m in b - a if len(m) >= 6]
        if nouveaux and sum(m in corpus for m in nouveaux) < len(nouveaux) / 2:
            return False
    return True


CONSIGNE_SIMPLIFIER = """Réécris cette phrase d'une vidéo TikTok avec des mots plus simples et plus courts, faciles à prononcer
pour une voix de synthèse (pas de sigle, pas de nom étranger difficile si on peut l'éviter), en gardant exactement le même fait.
Réponds uniquement en JSON : {"voix": "nombres en lettres", "ecrit": "nombres en chiffres"}"""


def corriger_ecrans(script, fautifs, dossier, B, journal=print, nom_voix="", vitesse=0.8, articles=()):
    """Défauts de la vidéo ENTIÈRE vus après le dessin : trop courte (faits des sources ajoutés, avec leur voix) ou mauvais
    format (redessinée). Les voix ont déjà eu leurs prises avant le dessin."""
    ph = script["phrases"]
    if None not in fautifs:
        return
    probleme, action = fautifs[None]
    l = B.ouvrir("video", probleme, None, "grave")
    if action != "allonger":
        script.pop("_sig_anime", None)
        l["solution"] = "vidéo redessinée"
        return
    if l["essais"] > 3:                                     # jamais d'abandon : la vidéo reste marquée « à vérifier »
        script["_allonger_impossible"] = True
        return
    avant = len(ph)
    try:
        controle_texte_ajout(script, articles, journal)
    except ia.AucuneIA:
        return
    neuves = [p for p in ph if "duree" not in p]
    for p in neuves:
        p["son"] = os.path.join(dossier, f"voix_ajout{uid(script, ph.index(p)):02d}.wav")
    if neuves:
        V.preparer(neuves, nom_voix, vitesse, journal, memoire=os.path.join(dossier, "memoire_voix"))
    l["solution"] = f"{len(ph) - avant} phrase(s) de faits ajoutée(s)"


def porte_le_recit(script, ecrit):
    """(15/12, vidéo de Rome : « En 31 av. J.-C., Octave écrase Marc Antoine à Actium » et « En 27 av. J.-C., Octave devient
    Auguste » retirées pour une voix imparfaite → « Le nouveau maître instaure le principat » sans dire qui) : dans les
    niches, une phrase qui porte une date ou un nom propre fait avancer le récit : jamais retirée pour la voix."""
    t = str(ecrit or "")
    return bool(re.search(r"\d", t) or re.search(r"(?<=\s)[A-ZÉÈÀÂÔÎ][a-zéèêëàâîïôöûüç'-]{2,}", t))


def _duree_sans(ph, i):
    """Durée de la vidéo sans la phrase i : durées RÉELLES des voix quand elles existent (r15 : l'estimation à 3,5 mots/s
    disait moins de 62 s pour une vidéo de 71 s → la phrase n'était jamais retirée), sinon l'estimation."""
    reste = ph[:i] + ph[i + 1:]
    if all(q.get("duree") for q in reste):
        return sum(float(q["duree"]) + float(q.get("_pause") or 0.18) for q in reste) + 1.0
    return duree_estimee(reste)


def place_ajout(a, ph):
    """(29/11, r13 : « 40 ambulances ont été dépêchées » ajouté APRÈS la réouverture de la route et l'enquête) : une phrase
    ajoutée va à sa place dans l'ordre du récit (« apres » donné par l'IA), jamais avant l'accroche ni après la question."""
    try:
        k = int(a.get("apres")) + 1
    except (TypeError, ValueError):
        return len(ph) - 1
    return max(1, min(len(ph) - 1, k))


def hors_du_scenario(phrase):
    """(26/12, Lune : « La gravité à la surface de la Lune est de 1,62 m/s² » au milieu de sa disparition) dans un « Et si… ? », une
    phrase ajoutée raconte une CONSÉQUENCE : au conditionnel, ou « sans… »."""
    from .chronologie import au_conditionnel, mots
    return not (any(au_conditionnel(m) for m in mots(phrase)) or re.search(r"\b(?:sans|si|serait|aurait|seraient|auraient)\b", str(phrase), re.I))


def controle_texte_ajout(script, articles, journal=print, strict=True):
    """Ajoute 2 à 4 phrases de faits (pour une vidéo trop courte), sans toucher aux autres."""
    ph = script["phrases"]
    texte = "TEXTE :\n" + "\n".join(f"{k}. {p['ecrit']}" for k, p in enumerate(ph))
    texte += "\n\nÀ CORRIGER :\n- AJOUTER 2 à 4 phrases de faits : la vidéo fait moins d'1 minute"
    et_si = script.get("format") == "et_si"
    if et_si:
        texte += (f"\n- SUJET : {script.get('titre')}. Chaque phrase ajoutée raconte une CONSÉQUENCE de ce scénario, au conditionnel, à sa place dans "
                  "l'ordre du temps ; jamais une fiche technique (masse, gravité, distance d'aujourd'hui)")
    from .ecrire import _articles_texte                # (15/12, F) chaque section des pages a sa place
    texte += "\n\nARTICLES :\n" + _articles_texte(articles, 12000)
    d, _ = ia.demander_json(CONSIGNE_REECRIRE, texte, temperature=0.5, journal=journal, grand=True)
    ajouts = d.get("ajouts") or []
    if not ajouts:
        journal(f"  ajout de faits : réponse sans « ajouts » (clés : {', '.join(list(d)[:6]) or 'aucune'})")
    if isinstance(ajouts, dict):
        ajouts = list(ajouts.values())
    for a in ajouts:
        if duree_estimee(ph) >= DUREE_ASSEZ:               # (26/12, Terre) assez long : le reste n'est pas ajouté
            break
        if isinstance(a, str):
            a = dict(ecrit=a)
        if isinstance(a, dict) and not str(a.get("voix") or "").strip():
            a["voix"] = str(a.get("ecrit") or a.get("texte") or "")   # (20/12, Yellowstone : ajouts sans « voix » = 0 ajouté)
        if et_si and strict and isinstance(a, dict) and hors_du_scenario(a.get("ecrit") or a.get("voix")):
            journal(f"  ajout écarté (hors du scénario) : « {str(a.get('ecrit') or a.get('voix'))[:90]} »")
            continue
        if isinstance(a, dict) and str(a.get("voix") or "").strip() and not phrase_absurde(str(a.get("ecrit") or a["voix"])) \
                and len(re.findall(r"[A-Za-zÀ-ÿ]{2,}", str(a.get("ecrit") or a["voix"]))) >= 5:
            commun.inserer_phrase(script, place_ajout(a, ph), dict(voix=nombres.dire_les_nombres(str(a["voix"])), ecrit=nombres.en_chiffres(str(a.get("ecrit") or a["voix"])),
                                               ecran=str(a.get("ecran") or "")[:24], image=str(a.get("image") or script.get("theme_image", "")),
                                               entite=str(a.get("entite") or "")[:80], ajout=True))


# ------------------------------------------------------------------ 5. avant publication
class Refusee(Exception):
    """Le contrôle avant publication a trouvé un problème : la vidéo n'est pas envoyée."""


def verifier_et_envoyer(v, R, forcer=False):
    """Contrôle avant publication, puis envoi par Buffer. Lève Refusee si un problème bloque."""
    from . import publier
    description_secours(v)
    pb = avant_publication(v, R, forcer)
    if pb:
        raise Refusee("contrôle avant publication : " + " ; ".join(pb))
    return publier.envoyer(v, R)


def description_secours(v):
    """Description vide (vidéo de l'arche du 25/11) : écrite à partir du titre et de la question, au lieu de bloquer."""
    if not str(v.get("description") or "").strip():
        q = str(v.get("question") or "").strip()
        v["description"] = (f"{v.get('titre', '').strip()} 👀" + (f"\n{q}" if q else "")).strip()
    return v["description"]


def lien_en_ligne(url):
    """La vidéo se télécharge-t-elle ? (début du fichier seulement : GitHub répond 401 à une demande HEAD, 25/11)"""
    req = urllib.request.Request(url, headers={"User-Agent": "buzz-insolite-robot/1.0", "Range": "bytes=0-1023"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status < 400 and bool(r.read(1024))


def regles_encore(v):
    """Une règle notée à la fabrication est relue avec le code d'aujourd'hui : un faux blocage corrigé depuis (« vous » dans une
    citation, « Et si… ? » compté comme 2e question, durée) ne retient plus la vidéo."""
    from .regles import VOUVOIEMENT
    from .coherence import questions_ok
    texte = v.get("texte") or []
    out = []
    for m in v.get("regles_non_respectees") or []:
        m = str(m)
        e = re.match(r"écran (\d+) : « vous » au lieu de « tu »", m)
        if e and 0 < int(e.group(1)) <= len(texte) and not VOUVOIEMENT.search(texte[int(e.group(1)) - 1]):
            continue
        if texte and re.search(r"questions? dans la vidéo|une seule question, à la fin", m) and questions_ok(texte):
            continue
        if re.match(r"vidéo de \d+ s : il faut PLUS", m) and (v.get("duree") or 0) >= 61:
            continue
        out.append(m)
    return out


# « Publier quand même » : ce qui ne touche ni aux faits ni aux personnes ne retient plus une publication décidée par l'auteur
PRESENTATION = re.compile(r"il faut PLUS d'1 minute|questions? dans la vidéo|une seule question, à la fin|image figée|deux planches identiques"
                          r"|hashtag|rien de ce qui est dit n'est montré|jamais affiché|texte technique ou coupé|caractère|mot coupé|accroche|répète")


def avant_publication(v, R, forcer=False):
    """Liste des problèmes qui empêchent la publication (vide = on peut publier)."""
    pb = []
    if v.get("essai"):
        pb.append("vidéo d'essai")
    if (v.get("controles") or {}).get("graves_restants") and not forcer:
        pb.append("défaut grave non corrigé (voir le bulletin)")
    restantes = regles_encore(v)
    if restantes != (v.get("regles_non_respectees") or []):
        v["regles_non_respectees"] = restantes          # règle relue avec le code d'aujourd'hui : faux blocage levé
    bloquantes = [m for m in restantes if not (forcer and PRESENTATION.search(str(m)))]
    if bloquantes:                                        # règles de la vidéo (robot/regles.py) : jamais publiée sans elles
        pb.append("règle(s) non respectée(s) : " + " ; ".join(bloquantes)[:200])
    if (v.get("duree") or 0) < (20 if forcer else 58):     # « quand même » : TikTok accepte une vidéo de moins d'1 minute
        pb.append(f"vidéo trop courte ({v.get('duree', 0):.0f} s)")
    if not str(v.get("description") or "").strip():
        pb.append("description vide")
    tags = v.get("hashtags") or []
    if not 3 <= len(tags) <= 10:
        pb.append(f"{len(tags)} hashtag(s) (il en faut 3 à 10)")
    if not str(v.get("url", "")).startswith("https://"):
        pb.append("vidéo sans adresse publique")
    else:
        try:
            if not lien_en_ligne(v["url"]):
                pb.append("vidéo introuvable en ligne")
        except Exception as e:
            pb.append(f"vidéo injoignable ({str(e)[:60]})")
    if not str((R.get("publication") or {}).get("compte") or "").strip():
        pb.append("compte TikTok de Buffer non choisi (Réglages)")
    return pb
