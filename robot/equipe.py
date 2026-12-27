"""Les contrôles faits par une IA, chacun par une IA DIFFÉRENTE de celle qui a fait le travail quand c'est possible :
- le RÉDACTEUR EN CHEF (`redacteur_en_chef`) regarde la vidéo finie (son compris, sinon des images fixes) et signale un défaut grave ;
- `comparer_versions` : vidéo corrigée contre ancienne, dans les deux ordres ; - `juge_fiable` : vidéo piège de l'essai de la nuit.
Un défaut grave = « à vérifier » (jamais publiée seule) ; une IA indisponible n'arrête jamais la fabrication (« sauté »).
"""
import os
import re
import subprocess

from . import ia

# (06/12) règles de déontologie (BBC, Ofcom, Charte de Munich, Charte de Paris sur l'IA)
from .listes_de_reference import texte_deontologie as _texte_deontologie  # noqa: E402

CONSIGNE_CHEF = """Tu es rédacteur en chef d'une chaîne TikTok (histoire en cartes, « Et si… ? »). Voici le texte dit dans une vidéo et 6 images prises
dans l'ordre. Dis s'il y a un défaut GRAVE qui empêche de publier : fait faux ou absurde dans le texte, image vide / noire / cassée,
objet qui flotte en l'air, image qui contredit clairement le texte, texte illisible ou qui cache tout, contenu choquant (corps,
sang). Une maquette 3D simple et colorée est NORMALE. Le nom de la chaîne et son logo en haut ne sont jamais un défaut.
Pour chaque défaut, donne le NUMÉRO de la phrase concernée (les phrases sont numérotées ; null si aucune) et sa nature :
"texte" (ce qui est DIT est faux, hors sujet, absurde) ou "image" (ce qu'on VOIT est faux) : le robot le répare tout seul.
Une vidéo peut être en MOTION DESIGN (planches dessinées : silhouette, puce, flèche, chiffres) au lieu de 3D : c'est NORMAL.
Chaque image est prise pendant une phrase (indiquée) : juge-la avec CETTE phrase seulement.
Ne juge JAMAIS un fait faux d'après tes seules connaissances (elles peuvent être anciennes) : un fait est faux seulement s'il
contredit un autre passage du texte ou s'il est absurde.
Réponds uniquement en JSON :
{"verdict": "publiable" | "a_revoir", "defauts": [{"gravite": "grave" | "mineur", "phrase": 3, "nature": "texte" | "image",
"explication": "..."}]}"""
# (12/12, 1re vidéo des Mongols : « 1236 » à l'écran pendant que la voix disait 1271, laissé « mineur ») cartes d'histoire
CONSIGNE_CHEF += """
VIDÉO D'HISTOIRE EN CARTES : l'ANNÉE affichée en gros doit être celle dont parle la phrase (sinon défaut GRAVE « image ») ;
un territoire écrit en ANGLAIS (« MONGOL EMPIRE ») = défaut GRAVE « image » ; les années racontées doivent avancer dans l'ordre
(une phrase qui revient en arrière sans le dire = GRAVE « texte ») ; une phrase qui parle de ses sources (« Wikipédia
rappelle ») = GRAVE « texte ». Des frontières approximatives sont NORMALES."""
CONSIGNE_CHEF += """
Le « TUNNEL DU TEMPS » (rayons violets, grande année au centre) fait défiler les années de 2026 jusqu'au début du récit : une année
quelconque y est NORMALE, ce n'est jamais un défaut."""
# (06/12) règles de déontologie : un manquement net (détail inventé, vie privée, image prise pour une vraie) = défaut « texte »
CONSIGNE_CHEF += "\n" + _texte_deontologie()

# (12/12, recherche d'outils) le rédacteur en chef REGARDE la vidéo finie avec son SON (Gemini) au lieu de 6 images fixes ;
# il répond d'abord à une GRILLE de questions oui / non (les juges IA sont plus fiables critère par critère qu'avec une note)
GRILLE = (("accroche", "Les 3 premières secondes donnent-elles envie de rester (image qui bouge, promesse forte) ?"),
          ("voix_image", "Ce qu'on voit correspond-il à ce que dit la voix au même moment ?"),
          ("lisible", "Tous les textes à l'écran sont-ils lisibles, sans se chevaucher ni sortir de l'écran ?"),
          ("vivant", "Quelque chose bouge-t-il ou change-t-il au moins toutes les 4 secondes ?"),
          ("voix_claire", "La voix est-elle claire, sans mot mal prononcé ni coupure ?"),
          ("son", "La musique reste-t-elle sous la voix sans la couvrir ?"),
          ("fin", "La fin pose-t-elle bien la question au spectateur ?"))
CONSIGNE_CHEF_VIDEO = CONSIGNE_CHEF.replace("6 images prises\ndans l'ordre", "la VIDÉO FINIE avec son son").replace(
    "Chaque image est prise pendant une phrase (indiquée) : juge-la avec CETTE phrase seulement.",
    "Le moment où chaque phrase est dite est indiqué (MM:SS) : juge ce qu'on voit à ce moment-là avec CETTE phrase.") + """
Réponds aussi à la GRILLE : pour chaque question, "oui" ou "non" ; un "non" s'accompagne d'un défaut (mineur, ou grave s'il
empêche de comprendre la vidéo) avec le numéro de la phrase. Ajoute la clé "grille": {"accroche": "oui", ...}.
GRILLE :
""" + "\n".join(f"- {c} : {q}" for c, q in GRILLE)


# (18/12, P10 du prompt de ChatGPT) questions en plus selon la niche : la qualité ne se juge pas pareil pour une carte
# d'histoire et pour un « Et si… ? »
GRILLE_NICHES = {
    "histoire": (("annee_visible", "L'année de ce que dit la voix est-elle visible et juste à chaque moment ?"),
                 ("carte_lisible", "Comprend-on sur la carte OÙ se passe chaque étape (territoire, ville, flèche) ?"),
                 ("plans_varies", "Les mouvements de caméra et les entrées des cartes changent-ils d'un plan à l'autre ?"),
                 ("oeuvre_datee", "Un tableau ancien, s'il y en a un, est-il présenté comme une vision d'artiste datée ?")),
    "et_si": (("prudent", "Chaque conséquence est-elle présentée comme possible (pas comme une certitude) ?"),
              ("explique", "Chaque animation aide-t-elle à comprendre le mécanisme dont parle la voix ?")),
}


def consigne_video(format_=None):
    """Consigne du juge de la vidéo finie, avec la grille de la niche."""
    extra = GRILLE_NICHES.get(format_ or "")
    return CONSIGNE_CHEF_VIDEO + ("\n" + "\n".join(f"- {c} : {q}" for c, q in extra) if extra else "")


def juge_ecarte():
    """Le dernier essai de la nuit a montré que le juge des vidéos laisse passer la vidéo piège."""
    try:
        from .commun import lire
        return ((lire("sante.json") or {}).get("essai_nuit") or {}).get("juge_video_fiable") is False
    except Exception:
        return False


def _mmss(t):
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


def regarder_video_finie(fichier, script, dossier, texte, debuts, exclure=(), debut=None, fin=None, journal=print):
    """La vidéo finie, allégée, regardée par Gemini (son compris). Renvoie (d, qui) ou lève ia.AucuneIA."""
    if "gemini" in exclure:
        raise ia.AucuneIA("Gemini écarté")
    leger = ia.video_legere(fichier, os.path.join(dossier, "chef_leger.mp4"))
    if not leger:
        raise ia.AucuneIA("copie allégée impossible")
    quand = "\n".join(f"phrase {i} : à {_mmss(a)}" for i, a in enumerate(debuts))
    d, qui = ia.regarder_video(consigne_video(script.get("format")), "TEXTE DIT :\n" + texte + "\n\nMOMENTS :\n" + quand, leger,
                               journal=journal, debut=debut, fin=fin)
    d.setdefault("defauts", [])
    return d, qui


CONSIGNE_CONFIRMER = """Un relecteur dit qu'une phrase d'une vidéo a un défaut GRAVE. Vérifie avec les extraits
d'articles. Si les articles disent la même chose que la phrase (même fonction, même date, même chiffre), le relecteur SE TROMPE :
ses connaissances peuvent être anciennes, les articles (encyclopédie) sont la vérité. Le défaut est réel seulement si les articles
contredisent la phrase, si la phrase est absurde, hors sujet, ou si elle contredit une autre phrase de la vidéo.
Réponds uniquement en JSON : {"reel": true|false, "pourquoi": "..."}"""

ORDINAUX = {"premi": 1, "deuxi": 2, "second": 2, "troisi": 3, "quatri": 4, "cinqui": 5, "sixi": 6}


def _image_citee(explication):
    """« La cinquième image… », « image 5 », « 5e image » → 5 (ou None)."""
    t = str(explication or "").lower()
    m = re.search(r"image\s*(?:n°\s*)?(\d)\b|(\d)(?:e|ème|eme)\s+image", t)
    if m:
        return int(m.group(1) or m.group(2))
    return next((n for o, n in ORDINAUX.items() if re.search(o + r"[a-zè]*\s+image", t)), None)


def confirmer(script, d, articles, journal=print):
    """(Nvidia r4 du 05/12) Un défaut grave de TEXTE n'est gardé que si une grande IA le confirme avec les articles.
    Renvoie True (réel), False (le relecteur se trompe) ou None (personne pour trancher)."""
    from . import regles
    k = d.get("phrase")
    k = int(k) if str(k).isdigit() else k
    if not isinstance(k, int) or not 0 <= k < len(script["phrases"]) or not articles:
        return None
    p = script["phrases"][k]["ecrit"]
    texte = ("TEXTE DE LA VIDÉO :\n" + "\n".join(f"{i}. {q['ecrit']}" for i, q in enumerate(script["phrases"])) +
             f"\n\nPHRASE JUGÉE (n° {k}) : {p}\nDÉFAUT ANNONCÉ : {d.get('explication')}\n\n"
             f"ARTICLES : {regles._contexte(articles, p + ' ' + str(script.get('titre') or ''), 3500)}")
    try:
        r, qui = ia.demander_json(CONSIGNE_CONFIRMER, texte, temperature=0.0, max_tokens=500, journal=lambda *a: None, grand=True)
    except Exception:
        return None
    reel = r.get("reel")
    journal(f"  🧑‍💼 défaut de la phrase {k + 1} {'confirmé' if reel else 'NON confirmé'} par {qui} : {str(r.get('pourquoi'))[:120]}")
    return bool(reel) if isinstance(reel, bool) else None


def tunnel(script):
    """(début, fin) du tunnel du temps dans la vidéo, ou None."""
    s = next((s for s in (script.get("_storyboard") or {}).get("scenes") or [] if s.get("style") == "temps"), None)
    return (float(s["debut"]), float(s["fin"]), int(s.get("arrivee") or 0)) if s else None


def annee_du_tunnel(script, defaut, debuts):
    """(27/12, Magellan : « l'année affichée est 1594 » → une heure de fabrication refaite pour rien) le défaut ne parle que d'une année que
    le tunnel fait défiler, pendant la phrase où il passe : ce n'est pas un défaut."""
    tn = tunnel(script)
    k, dit = defaut.get("phrase"), str(defaut.get("explication") or "")
    if not tn or defaut.get("nature") == "texte" or not re.search(r"ann[ée]e", dit, re.I):
        return False
    pendant = max([i for i, a in enumerate(debuts) if a <= tn[0]] or [0])
    textes = " ".join(str(p.get("ecrit")) for p in script["phrases"])
    affichees = [int(a) for a in re.findall(r"\b\d{3,4}\b", dit) if a not in textes]
    return bool(affichees) and all(tn[2] <= a <= 2026 for a in affichees[:1]) and (not isinstance(k, int) or abs(k - pendant) <= 1)


def redacteur_en_chef(fichier, script, dossier, B, journal=print, articles=None):
    """Agent 7 : dernier avis sur la vidéo finie. Défaut grave = problème grave au bulletin (« à vérifier »)."""
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", fichier],
                           capture_output=True, text=True)
        duree = float(r.stdout.strip() or 0)
    except Exception:
        duree = 0
    if duree <= 0:
        return None
    from .montage import debuts_et_total
    try:
        debuts, _ = debuts_et_total(script["phrases"])
    except Exception:
        debuts = []
    images, pendant = [], []                               # pendant[j] = n° de la phrase dite sur l'image j
    for k in range(6):
        t = duree * (k + 0.5) / 6
        tn = tunnel(script)
        if tn and tn[0] <= t < tn[1] + 0.3:                # jamais une image prise dans le tunnel du temps : juste après
            t = min(duree - 0.1, tn[1] + 0.5)
        img = os.path.join(dossier, f"chef{k}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", fichier, "-frames:v", "1",
                        "-vf", "scale=480:-2", "-q:v", "5", img], check=False)
        if os.path.exists(img) and os.path.getsize(img) > 0:
            images.append(img)
            pendant.append(max([i for i, a in enumerate(debuts) if a <= t] or [None]) if debuts else None)
    texte = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(script["phrases"]))   # numérotées : le défaut est réparé

    def demander(lot, debut, exclure=()):
        quand = "\n".join(f"image {debut + j + 1} : pendant la phrase {pendant[debut + j]}" for j in range(len(lot))
                          if pendant[debut + j] is not None)
        return ia.regarder_json(CONSIGNE_CHEF, "TEXTE DIT :\n" + texte + "\n\nIMAGES :\n" + quand, lot,
                                journal=lambda *a: None, exclure=exclure, grand=True)

    def regarder(exclure=()):
        try:                                               # d'abord : la vidéo entière avec son son (Gemini)
            if juge_ecarte():
                raise ia.AucuneIA("le juge a laissé passer la vidéo piège de la nuit")
            d, qui = regarder_video_finie(fichier, script, dossier, texte, debuts, exclure, journal=journal)
            non = [c for c, v in (d.get("grille") or {}).items() if str(v).lower().startswith("non")]
            journal(f"  🎬 vidéo regardée par {qui} (son compris)" + (f" — grille : non à {', '.join(non)}" if non else ""))
            return d, qui
        except Exception as e:
            journal(f"  🎬 vidéo entière non regardée ({str(e)[:100]}) : images fixes")
        d, qui = demander(images[:5], 0, exclure)
        d.setdefault("defauts", [])
        for x in d["defauts"]:
            if isinstance(x, dict):
                x["_image"] = _image_citee(x.get("explication"))
        if len(images) > 5:
            d2, _ = demander(images[5:], 5, exclure)
            for x in d2.get("defauts") or []:
                if isinstance(x, dict):
                    n = _image_citee(x.get("explication"))
                    x["_image"] = n + 5 if n else None
                    d["defauts"].append(x)
            if d2.get("verdict") == "a_revoir":
                d["verdict"] = "a_revoir"
        return d, qui
    try:
        d, qui = regarder()
    except Exception as e:
        B.saute(f"avis du rédacteur en chef (IA indisponible : {str(e)[:80]})")
        return None
    for x in d.get("defauts") or []:                       # « la cinquième image » : sa phrase est retrouvée
        if isinstance(x, dict) and not isinstance(x.get("phrase"), int) and x.get("_image") and x["_image"] <= len(pendant):
            x["phrase"] = pendant[x["_image"] - 1]
    for x in d.get("defauts") or []:
        if isinstance(x, dict) and x.get("gravite") == "grave" and annee_du_tunnel(script, x, debuts):
            journal(f"  🧑‍💼 fausse alerte (année du tunnel du temps) : {str(x.get('explication'))[:100]}")
            x["gravite"] = "mineur"
    graves = [x for x in d.get("defauts") or [] if isinstance(x, dict) and x.get("gravite") == "grave"]
    # (Nvidia r4 du 05/12) un défaut GRAVE n'est accepté que d'un GRAND modèle : un petit modèle qui en trouve un est
    # contredit par un 2e regard (autre fournisseur, grands modèles d'abord) ; sans 2e regard, ses défauts restent mineurs
    if graves and ia.petit_modele(qui):
        try:
            d2, qui2 = regarder(exclure=(qui.split(":")[0],))
        except Exception:
            d2, qui2 = None, ""
        if d2 is not None and not ia.petit_modele(qui2):
            journal(f"  🧑‍💼 2e avis demandé à {qui2} ({qui} est un petit modèle)")
            for x in d2.get("defauts") or []:
                if isinstance(x, dict) and not isinstance(x.get("phrase"), int) and x.get("_image") and x["_image"] <= len(pendant):
                    x["phrase"] = pendant[x["_image"] - 1]
            for x in d.get("defauts") or []:
                if isinstance(x, dict):
                    x["gravite"] = "mineur"
            d = dict(d2, defauts=(d.get("defauts") or []) + (d2.get("defauts") or []))
            qui = qui2
        else:
            journal(f"  🧑‍💼 défauts graves de {qui} (petit modèle) non confirmés par un grand modèle : gardés comme mineurs")
            for x in graves:
                x["gravite"] = "mineur"
        graves = [x for x in d.get("defauts") or [] if isinstance(x, dict) and x.get("gravite") == "grave"]
    # un défaut de TEXTE est vérifié avec les articles par une grande IA (le rédacteur ne juge jamais un fait d'après sa mémoire)
    for x in graves:
        if x.get("nature") != "image" and confirmer(script, x, articles, journal) is False:
            x["gravite"] = "mineur"
    graves = [x for x in graves if x.get("gravite") == "grave"]
    for x in d.get("defauts") or []:
        if isinstance(x, dict):
            journal(f"  🧑‍💼 rédacteur en chef ({qui}) : {x.get('gravite')} — {str(x.get('explication'))[:140]}")
    if graves and d.get("verdict") == "a_revoir":
        l = B.ouvrir("video", "Rédacteur en chef : " + " ; ".join(str(x.get("explication"))[:100] for x in graves), "redacteur_en_chef", "grave")
        l["details"] = [dict(phrase=x.get("phrase"), nature=x.get("nature"), explication=str(x.get("explication"))[:200]) for x in graves]
    else:
        B.fermer("video", "redacteur_en_chef")
    return d


# ------------------------------------------------------------------ juge A / B (12/12, recherche d'outils)
# Un juge IA préfère souvent la vidéo montrée EN PREMIER (biais de position, publié pour les juges « LLM-as-a-judge ») :
# l'ancienne et la nouvelle version sont comparées deux fois, A puis B, puis B puis A ; le verdict ne compte que s'il est
# le MÊME dans les deux ordres. « ancienne » deux fois = la correction a rendu la vidéo pire.
CONSIGNE_AB = """Tu compares deux versions d'une même vidéo TikTok (même sujet) : VIDÉO A et VIDÉO B, avec leur son.
Laquelle un spectateur regarderait-il le plus longtemps, sans défaut gênant (texte illisible, image vide ou figée, voix
ratée, image qui ne colle pas à ce qui est dit, ennui) ? Si elles se valent, réponds "egal".
Réponds uniquement en JSON : {"meilleure": "A" | "B" | "egal", "raison": "..."}"""


def comparer_versions(ancienne, nouvelle, dossier, journal=print):
    """Renvoie "ancienne", "nouvelle", "egal" ou None (juge indisponible ou qui se contredit)."""
    a = ia.video_legere(ancienne, os.path.join(dossier, "ab_ancienne.mp4"), hauteur=240)
    b = ia.video_legere(nouvelle, os.path.join(dossier, "ab_nouvelle.mp4"), hauteur=240)
    if not a or not b:
        return None
    votes = []
    for ordre in ((a, "ancienne"), (b, "nouvelle")), ((b, "nouvelle"), (a, "ancienne")):
        try:
            d, qui = ia.regarder_video(CONSIGNE_AB, "Compare la VIDÉO A et la VIDÉO B.", [ordre[0][0], ordre[1][0]],
                                       journal=journal)
        except Exception as e:
            journal(f"  ⚖️ juge A/B indisponible ({str(e)[:80]})")
            return None
        m = str(d.get("meilleure") or "").strip().upper()[:1]
        votes.append("egal" if m not in ("A", "B") else ordre[0][1] if m == "A" else ordre[1][1])
        journal(f"  ⚖️ juge A/B ({qui}), {ordre[0][1]} montrée d'abord : {votes[-1]} — {str(d.get('raison'))[:100]}")
    return votes[0] if votes[0] == votes[1] else None


# ------------------------------------------------------------------ vidéo PIÈGE (12/12, recherche d'outils)
# Pour savoir si on peut se fier au juge qui regarde les vidéos, l'essai de la nuit lui montre une vidéo ABÎMÉE EXPRÈS
# (4 s d'écran noir et muet, puis deux textes l'un sur l'autre) : un bon juge doit la refuser. Sinon, le lendemain, le
# rédacteur en chef revient aux images fixes (`sante.json` → essai_nuit.juge_video_fiable).
PIEGE_PHRASES = ["Le Rhône traverse Lyon avant de rejoindre la mer.", "Il se jette dans la Méditerranée en Camargue.",
                 "Et toi, connais-tu ce fleuve ?"]


def video_piege(dossier):
    from .commun import POLICES
    police = os.path.join(POLICES, "Poppins-Bold.ttf")
    f = os.path.join(dossier, "piege.mp4")
    dt = (f"drawtext=fontfile={police}:text='LE RHONE':fontsize=90:fontcolor=white:x=(w-tw)/2:y=500,"
          f"drawtext=fontfile={police}:text='LA CAMARGUE':fontsize=90:fontcolor=yellow:x=(w-tw)/2+20:y=520:enable='gte(t,8)',"
          f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,4,8)'")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=540x960:rate=24:duration=12",
                    "-f", "lavfi", "-i", "sine=frequency=330:duration=12", "-vf", dt,
                    "-af", "volume='if(between(t,4,8),0,0.3)':eval=frame", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "30", "-c:a", "aac", "-shortest", f], check=True, timeout=120)
    return f


def juge_fiable(dossier, journal=print):
    """True si le juge refuse la vidéo piège, False s'il la laisse passer, None s'il est indisponible."""
    f = video_piege(dossier)
    texte = "TEXTE DIT :\n" + "\n".join(f"{i}. {p}" for i, p in enumerate(PIEGE_PHRASES))
    texte += "\n\nMOMENTS :\nphrase 0 : à 00:00\nphrase 1 : à 00:04\nphrase 2 : à 00:08"
    try:
        d, qui = ia.regarder_video(CONSIGNE_CHEF_VIDEO, texte, f, journal=journal)
    except Exception as e:
        journal(f"  🪤 juge indisponible ({str(e)[:80]})")
        return None
    non = [c for c, v in (d.get("grille") or {}).items() if str(v).lower().startswith("non")]
    vu = d.get("verdict") == "a_revoir" or bool({"vivant", "lisible", "voix_image", "voix_claire"} & set(non))
    journal(f"  🪤 vidéo piège ({qui}) : " + ("défaut vu" if vu else "défaut NON vu — juge pas fiable"))
    return vu
