"""Équipe de contrôle par plusieurs IA (demande de l'auteur du 27/11 : « plusieurs contrôles et garde-fous, un quadruple
contrôle, toute une équipe d'agents IA »). Chaque agent est une IA DIFFÉRENTE de celle qui a fait le travail qu'il juge
(quand plusieurs fournisseurs gratuits répondent), comme dans une rédaction où l'on ne relit jamais son propre texte.

L'équipe complète d'une vidéo :
  1. le rédacteur (ecrire.ecrire) écrit ;
  2. le vérificateur des faits (ecrire.verifier, autre fournisseur) corrige ce qui n'est pas dans les articles ;
  3. le RÉALISATEUR CRITIQUE (ici, `critique_storyboard`) relit la reconstitution 3D AVANT le rendu : chronologie, physique
     (un camion ne vole pas), objets absents, personnes qui n'étaient pas sur place, étapes oubliées ;
  4. le contrôle de la voix (voix.preparer : Whisper réécoute chaque phrase) ;
  5. le regard sur la 3D rendue (controle._regarder_anime : objet qui flotte, caméra dans un mur…) ;
  6. les règles (regles.py) ;
  7. le RÉDACTEUR EN CHEF (ici, `redacteur_en_chef`) : dernier avis sur la vidéo finie (texte + 6 images), comme un humain qui
     la regarde avant publication ; un défaut grave = « à vérifier » (jamais publiée seule).
Toutes les corrections d'un agent sont des RETRAITS ou des DÉPLACEMENTS sûrs (jamais d'invention) ; un agent indisponible
n'arrête jamais la fabrication (il est noté « sauté » dans le bulletin).
"""
import os
import re
import subprocess

from . import ia

CONSIGNE_REALISATEUR = """Tu es réalisateur de reconstitutions 3D d'actualité. On te donne le texte de la vidéo (phrases numérotées)
et le plan de la reconstitution : objets (type, place) et actions (phrase, objet, action, cible). Trouve UNIQUEMENT les vraies
erreurs :
- physique : un véhicule, un bâtiment ou une personne qui vole, monte en l'air ou tombe du ciel (seuls avion et hélico volent) ;
- chronologie : une conséquence montrée AVANT sa cause (feu avant le choc qui l'a provoqué), un choc sur une cible déjà détruite ;
- présence : une personne qui n'était PAS sur place (président, ministre, porte-parole qui réagit de loin) ;
- contresens : une action qui contredit la phrase qu'elle illustre.
Pour chaque erreur, propose UNE correction parmi : {"retirer": n° de l'action}, {"deplacer": n° de l'action, "phrase": nouvelle
phrase}, {"retirer_objet": "id"}. Réponds uniquement en JSON : {"erreurs": [{"explication": "...", "correction": {...}}]}
Liste vide s'il n'y a rien à corriger."""
# (06/12) erreurs physiques des bancs d'essai publics et règles de déontologie des reconstitutions
from .listes_de_reference import texte_deontologie as _texte_deontologie, texte_lois as _texte_lois  # noqa: E402
CONSIGNE_REALISATEUR += "\n" + _texte_lois() + "\n" + _texte_deontologie()

CONSIGNE_CHEF = """Tu es rédacteur en chef d'une chaîne TikTok (actualité, histoire, « Et si… ? »). Voici le texte dit dans une vidéo et 6 images prises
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
ses connaissances peuvent être anciennes, les articles (presse du jour, ou encyclopédie pour l'histoire) sont la vérité. Le défaut est réel seulement si les articles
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


def _resume_storyboard(anim):
    lignes, n = [], 0
    for sc in anim.get("scenes") or []:
        if sc.get("type") != "3d" or sc.get("accroche"):
            continue
        for o in sc.get("objets") or []:
            lignes.append(f"objet {o['id']} : {o['type']} (position {o.get('position', o.get('x', 0))}, altitude {o.get('altitude', 0)})")
        for a in sc.get("actions") or []:
            lignes.append(f"action {n} : phrase {a.get('phrase')} · {a['objet']} {a['faire']}" + (f" → {a['cible']}" if a.get("cible") else ""))
            a["_n"] = n; n += 1
    return "\n".join(lignes)


def critique_storyboard(script, anim, journal=print, exclure=(), remarque=""):
    """Agent 3 : relit la reconstitution AVANT le rendu et applique les corrections sûres. Renvoie le nombre de corrections."""
    plan = _resume_storyboard(anim)
    if not plan:
        return 0
    phrases = "\n".join(f"{i}. {p['ecrit']}" for i, p in enumerate(script["phrases"]))
    try:
        auteur = (f"\n\nREMARQUE DE L'AUTEUR (prioritaire, à appliquer si elle reste fidèle au texte) :\n{remarque}" if remarque else "")
        d, qui = ia.demander_json(CONSIGNE_REALISATEUR, f"TEXTE :\n{phrases}\n\nPLAN :\n{plan}{auteur}", temperature=0.1, max_tokens=1500,
                                  exclure=exclure, journal=lambda *a: None)
    except Exception as e:
        journal(f"  🎬 réalisateur critique indisponible ({str(e)[:60]}) : reconstitution non relue")
        return 0
    n_phrases, faites = len(script["phrases"]), 0
    for err in d.get("erreurs") or []:
        c = (err or {}).get("correction") or {}
        for sc in anim.get("scenes") or []:
            if sc.get("type") != "3d" or sc.get("accroche"):
                continue
            acts = sc.get("actions") or []
            if "retirer" in c:                          # jamais le cœur du récit (choc, feu, explosion, renversement, fuite) :
                avant = len(acts)                         # le critique avait retiré la collision (Gizeh r3, 28/11)
                sc["actions"] = [a for a in acts if a.get("_n") != c.get("retirer")
                                 or a.get("faire") in ("heurter", "bruler", "exploser", "se_coucher", "deverser", "effondrer", "couler")]
                faites += avant != len(sc["actions"])
            elif "deplacer" in c and str(c.get("phrase", "")).isdigit() and 0 < int(c["phrase"]) < n_phrases - 1:
                for a in acts:
                    if a.get("_n") == c.get("deplacer") and int(c["phrase"]) in sc.get("phrases", []) + [a.get("phrase")]:
                        a["phrase"] = int(c["phrase"]); faites += 1
            elif "retirer_objet" in c:
                ob = c.get("retirer_objet")
                if any(o["id"] == ob for o in sc.get("objets") or []) and not any(a.get("objet") == ob and a.get("faire") in ("bruler", "exploser", "heurter") for a in acts):
                    sc["objets"] = [o for o in sc["objets"] if o["id"] != ob]
                    sc["actions"] = [a for a in acts if a.get("objet") != ob and a.get("cible") != ob]
                    faites += 1
        if faites:
            journal(f"  🎬 réalisateur critique ({qui}) : {err.get('explication', '')[:120]}")
    for sc in anim.get("scenes") or []:
        for a in sc.get("actions") or []:
            a.pop("_n", None)
    return faites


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
