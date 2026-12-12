"""Repérage des actualités du MONDE ENTIER qui buzzent sur TikTok (comptes d'actualité français et internationaux).

Le robot lit les dernières vidéos des comptes d'actualité suivis (Réglages → Buzz) et ne garde que celles qui dépassent les
seuils (par défaut 500 000 vues, 10 000 j'aime, 1 000 commentaires, publiées ces 72 dernières heures). Une IA gratuite les
regroupe par SUJET (plusieurs comptes parlent souvent de la même actu). Résultat : docs/donnees/buzz.json, affiché dans
l'onglet « 🔥 Buzz » du site.

Important : on ne garde que le SUJET et les chiffres. La vidéo d'un autre compte n'est jamais téléchargée ni reprise.

    python -m robot.buzz            (workflow buzz.yml, toutes les 2 heures)
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata

from . import ecrire as redaction, sources, ia
from .commun import ecrire, iso, lire, maintenant, noter, reglages

VARIANTES = (["--impersonate", "chrome"], ["--extractor-args", "tiktok:api_hostname=api16-normal-c-useast1a.tiktokv.com"], [])  # gitleaks:allow (adresse de serveur, pas une clé)


def videos_du_compte(pseudo, n=30):
    """Dernières vidéos d'un compte TikTok avec leurs chiffres (liste vide si le compte ne répond pas)."""
    url = f"https://www.tiktok.com/@{pseudo}"
    for v in VARIANTES:
        try:
            r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--no-warnings", "--socket-timeout", "30", *v,
                                "--playlist-end", str(n), "-J", url], capture_output=True, text=True, timeout=180)
        except Exception:
            continue
        if r.returncode != 0 or not r.stdout.strip():
            continue
        try:
            d = json.loads(r.stdout)
        except ValueError:
            continue
        out = []
        for e in d.get("entries") or []:
            vid = str(e.get("id") or "")
            if not vid:
                continue
            out.append(dict(id=vid, compte=pseudo, url=f"https://www.tiktok.com/@{pseudo}/video/{vid}",
                            vues=e.get("view_count") or 0, jaime=e.get("like_count") or 0,
                            commentaires=e.get("comment_count") or 0, partages=e.get("repost_count") or 0,
                            date=e.get("timestamp") or e.get("release_timestamp") or 0,
                            texte=str(e.get("description") or e.get("title") or "")[:400]))
        if out:
            return out
    return []


# (29/11, l'auteur) comptes qui publient des RECONSTITUTIONS 3D d'événements réels : leurs vidéos ne deviennent jamais des
# sujets, elles sont seulement gardées dans videos_lues.json pour que le robot les ANALYSE comme inspiration (temoins.py)
COMPTES_RECONSTITUTION = ["curioverse.actu", "bonnequestion.tv", "vudenhaut.fr"]


def garder_videos_lues(toutes, jours=7):
    """Toutes les vidéos lues sur TOUS les comptes suivis (pas seulement celles au-dessus des seuils), gardées 7 jours :
    les courtes citations y cherchent d'autres vidéos du MÊME événement (demande de l'auteur du 25/11)."""
    limite = time.time() - jours * 86400
    stock = {v["id"]: v for v in (lire("videos_lues.json") or {}).get("videos") or [] if (v.get("date") or time.time()) >= limite}
    for v in toutes:
        if (v.get("date") or time.time()) >= limite:
            stock[v["id"]] = {k: v.get(k) for k in ("id", "compte", "url", "vues", "date", "reconstitution")} | {"texte": (v.get("texte") or "")[:300]}
    return sorted(stock.values(), key=lambda v: -(v.get("date") or 0))


def virales(videos, B, now=None):
    """Vidéos au-dessus des seuils, assez récentes."""
    now = now or time.time()
    age_max = float(B.get("heures", 72)) * 3600
    return [v for v in videos
            if v["vues"] >= B["vues_min"] and v["jaime"] >= B["jaime_min"] and v["commentaires"] >= B["commentaires_min"]
            and (not v["date"] or now - v["date"] <= age_max)]


def hashtags_de(texte):
    return [h.lower() for h in re.findall(r"#([\wÀ-ÿ]{2,40})", texte or "")]


def _sans_accents(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def identifiant(titre):
    mots = sorted(set(m for m in re.findall(r"[a-z0-9]{4,}", _sans_accents(titre))))[:8]
    return hashlib.sha1(" ".join(mots).encode()).hexdigest()[:10]


CONSIGNE = """Tu es rédacteur en chef d'une chaîne TikTok française « Buzz et insolite ».
On te donne des vidéos TikTok d'actualité du MONDE ENTIER (en français, en anglais ou autre) qui font énormément de vues.
Regroupe-les par SUJET d'actualité (plusieurs vidéos, même dans des langues différentes, peuvent parler du même événement).
Pour chaque sujet, donne (toujours EN FRANÇAIS, sauf "mots_cles_en") :
- "titre" : le sujet en 8 mots maximum, factuel (ex. « Tempête Ciarán : rafales record en Bretagne », « Tokyo : un robot
  serveur fait le tour du web ») ;
- "resume" : 2 phrases neutres sur ce qu'on sait ;
- "mots_cles" : 3 à 6 mots-clés en français pour chercher des articles de presse sur ce sujet ;
- "mots_cles_en" : les mêmes 3 à 6 mots-clés en anglais (presse et vidéos internationales) ;
- "hashtags" : 3 à 5 hashtags sans espace, en minuscules, qui décrivent ce sujet ;
- "categorie" : UN mot parmi faits_divers, animaux, insolite, sport, people, science, nature, societe, politique, tech,
  sante, economie, culture ;
- "ville_france" : la ville ou la région de France où ça se passe, sinon "" ;
- "insolite" : note de 0 à 10 (10 = très surprenant / étonnant, 0 = actualité ordinaire) ;
- "videos" : la liste des numéros des vidéos qui parlent de ce sujet ;
- "deja" : si on te donne une liste « SUJETS DÉJÀ CONNUS » et que ce sujet parle du MÊME événement que l'un d'eux (même s'il
  est formulé autrement ou dans une autre langue), son identifiant entre crochets ; sinon "".
Ignore les vidéos qui ne sont pas de l'actualité (publicité, jeu, humeur).
Réponds uniquement en JSON : {"sujets": [ ... ]}"""


def grouper(liste, journal=print, connus=()):
    """Sujets d'actualité formés par l'IA ; sans IA : une vidéo = un sujet. `connus` : sujets déjà sur le site, que l'IA
    reconnaît (« deja ») au lieu d'en refaire un sous un autre titre (04/12)."""
    ids_connus = {s["id"] for s in connus}
    texte = "\n".join(f"{i}. @{v['compte']} — {v['vues']:,} vues, {v['jaime']:,} j'aime, {v['commentaires']:,} commentaires — "
                      f"{v['texte'][:300]}" for i, v in enumerate(liste))
    if connus:
        texte += "\n\nSUJETS DÉJÀ CONNUS (ne pas les refaire sous un autre titre) :\n" + "\n".join(
            f"[{s['id']}] {s['titre']} — {str(s.get('resume') or '')[:160]}" for s in connus)
    try:
        d, qui = ia.demander_json(CONSIGNE, texte, temperature=0.2, journal=journal)
        sujets = []
        for s in d.get("sujets") or []:
            nums = [int(n) for n in s.get("videos") or [] if str(n).isdigit() and int(n) < len(liste)]
            if nums and str(s.get("titre") or "").strip():
                sujets.append(dict(titre=str(s["titre"]).strip()[:90], resume=str(s.get("resume") or "")[:400],
                                   mots_cles=[str(m) for m in s.get("mots_cles") or []][:6],
                                   mots_cles_en=[str(m) for m in s.get("mots_cles_en") or []][:6],
                                   hashtags=redaction.liste_hashtags(s.get("hashtags"))[:5],
                                   insolite=max(0, min(10, int(s.get("insolite") or 0))),
                                   categorie=str(s.get("categorie") or "").strip().lower()[:20],
                                   ville_france=str(s.get("ville_france") or "").strip()[:60],
                                   videos=[liste[n] for n in dict.fromkeys(nums)],
                                   deja=str(s.get("deja") or "").strip("[] ") if str(s.get("deja") or "").strip("[] ") in ids_connus else ""))
        if sujets:
            journal(f"  sujets formés par {qui}")
            return sujets
    except Exception as e:
        journal(f"  regroupement par l'IA impossible ({str(e)[:120]}) : une vidéo = un sujet")
    return [dict(titre=v["texte"][:90] or f"Vidéo de @{v['compte']}", resume=v["texte"][:400], mots_cles=[],
                 hashtags=hashtags_de(v["texte"])[:5], insolite=5, videos=[v], titre_brut=True) for v in liste]


# ------------------------------------------------------------------ (06/12) titres TOUJOURS en français
# L'auteur : « dans les sujets à traiter sur le site, les titres sont en anglais ». Cause : le 06/12 au matin, l'IA du
# regroupement n'a pas répondu → « une vidéo = un sujet » avec la DESCRIPTION TikTok brute comme titre (« JUST IN: The U.S.
# Supreme Court… », « Her reaction is everything 😭… ») ; et un titre déjà affiché ne changeait plus jamais (`fusionner`).
# Maintenant : tout titre brut ou étranger est retitré en français par l'IA, à chaque relevé (anciens sujets compris) ; sans
# IA, un titre nettoyé (sans « JUST IN », émojis, hashtags) marqué `titre_brut`, retenté au relevé suivant.
MOTS_EN = set("""the a an and of to in on is are was were be been just her his their its with for after from this that these
those it he she they we you who what when how why will would has have had not no new our your by at as about into over
than more most can could should after before during while out up down off finally reaction everything video watch""".split())
MOTS_FR = set("""le la les un une des du de et à au aux en est sont été pour par sur dans avec après avant qui que quoi
son sa ses leur leurs ce cette ces il elle ils elles nous vous on pas plus mort morte morts""".split())


def etranger(titre):
    """Vrai si le titre a l'air d'être en anglais (ou une description brute) plutôt qu'en français."""
    mots = re.findall(r"[a-zà-ÿ']+", (titre or "").lower())
    if not mots:
        return False
    en = sum(m in MOTS_EN for m in mots)
    fr = sum(m in MOTS_FR for m in mots) + 2 * len(re.findall(r"[éèêàùçôîû]", (titre or "").lower()))
    return en >= 2 and en > fr


def nettoyer_titre(t):
    """Titre de secours : sans « JUST IN / BREAKING », émojis, hashtags ni @, coupé au mot entier (70 signes)."""
    t = re.sub(r"^\s*(?:JUST IN|BREAKING(?: NEWS)?|UPDATE|NEW|WATCH|LIVE)\s*[:!\-–]\s*", "", t or "", flags=re.I)
    t = re.sub(r"[#@]\w+", "", t)
    t = "".join(c for c in t if unicodedata.category(c)[0] in "LNPZ" or c in " '’-:,")
    t = re.sub(r"\s+", " ", t).strip(" -–:,")
    if len(t) > 70:
        t = t[:70].rsplit(" ", 1)[0].rstrip(" ,;:-–")
    return t


CONSIGNE_TITRES = """Pour chaque sujet d'actualité ci-dessous (souvent une description TikTok en anglais), écris EN FRANÇAIS :
- "titre" : 8 mots maximum, factuel, sans émoji ni hashtag (ex. « Fort Hood : la Cour suprême rejette le dernier recours ») ;
- "resume" : 2 phrases neutres sur ce qu'on sait ;
- "mots_cles" : 3 à 6 mots-clés en français ; "mots_cles_en" : les mêmes en anglais.
Ne change rien aux faits. Réponds uniquement en JSON : {"sujets": [{"n": numéro, "titre": "...", "resume": "...",
"mots_cles": [...], "mots_cles_en": [...]}]}"""


def titres_en_francais(sujets, journal=print):
    """Retitre en français les sujets au titre brut ou étranger. Renvoie le nombre de titres corrigés."""
    a_faire = [s for s in sujets if s.get("titre_brut") or etranger(s.get("titre"))]
    if not a_faire:
        return 0
    texte = "\n".join(f"{i}. {s.get('titre')} — {str(s.get('resume') or '')[:400]}" for i, s in enumerate(a_faire))
    faits = 0
    try:
        d, qui = ia.demander_json(CONSIGNE_TITRES, texte, temperature=0.2, journal=journal)
        for x in d.get("sujets") or []:
            n = int(x.get("n", -1)) if str(x.get("n", "")).lstrip("-").isdigit() else -1
            titre = nettoyer_titre(str(x.get("titre") or ""))
            if 0 <= n < len(a_faire) and titre and not etranger(titre):
                s = a_faire[n]
                journal(f"  🇫🇷 titre en français : « {str(s.get('titre'))[:60]} » → « {titre} »")
                s["titre"] = titre
                if str(x.get("resume") or "").strip():
                    s["resume"] = str(x["resume"]).strip()[:400]
                for k in ("mots_cles", "mots_cles_en"):
                    if x.get(k) and not s.get(k):
                        s[k] = [str(m) for m in x[k]][:6]
                s.pop("titre_brut", None)
                faits += 1
    except Exception as e:
        journal(f"  titres en français : IA indisponible ({str(e)[:100]}), titre nettoyé en attendant")
    for s in a_faire:
        if s.get("titre_brut") or etranger(s.get("titre")):
            s["titre"] = nettoyer_titre(s.get("titre")) or s.get("titre")
            s["titre_brut"] = True                          # retenté au prochain relevé
    return faits


def score(s, now=None):
    """Plus c'est vu, récent, commenté et repris par plusieurs comptes, plus le score est haut."""
    now = now or time.time()
    total = 0.0
    for v in s["videos"]:
        heures = max(1.0, (now - v["date"]) / 3600) if v["date"] else 24.0
        total += (v["vues"] + 20 * v["commentaires"] + 5 * v["jaime"]) / heures ** 0.7
    comptes = len({v["compte"] for v in s["videos"]})
    return round(total / 1000 * (1 + 0.3 * (comptes - 1)) * (1 + 0.04 * s.get("insolite", 5)))


def mots_cles(titre):
    vides = {"avec", "pour", "dans", "apres", "après", "devant", "sans", "sous", "contre", "entre", "chez", "plus", "video", "vidéo"}
    return {m for m in re.findall(r"[a-z0-9]{4,}", _sans_accents(titre)) if m not in vides}


def meme_sujet(a, b):
    """Deux titres qui parlent du même sujet (« Policier vole vélo à cycliste à Toulouse » / « … vidéo choque »)."""
    A, B = mots_cles(a), mots_cles(b)
    return bool(A and B) and len(A & B) / min(len(A), len(B)) >= 0.6


def _videos_de(s):
    return {v.get("id") for v in s.get("videos") or [] if v.get("id")}


def meme_evenement(a, b):
    """Même sujet : même identifiant (ou ancien identifiant), titres proches, ou une MÊME vidéo TikTok dans les deux (04/12)."""
    ids_a = {a["id"], *(a.get("alias") or [])}
    return (b["id"] in ids_a or bool(ids_a & set(b.get("alias") or [])) or meme_sujet(a["titre"], b["titre"])
            or bool(_videos_de(a) & _videos_de(b)))


def absorber(double, s):
    """`double` (gardé) reçoit les vidéos, l'identifiant et l'état de `s` (en double)."""
    if s["id"] != double["id"]:                            # (04/12) l'ancien identifiant reste reconnu : une création
        alias = double.setdefault("alias", [])            # demandée (ou reprise) avec lui retrouve le sujet
        alias.extend(x for x in [s["id"], *(s.get("alias") or [])] if x not in alias and x != double["id"])
    connues = _videos_de(double)
    double.setdefault("videos", []).extend(v for v in s.get("videos") or [] if v.get("id") not in connues)
    for k in ("vues", "jaime", "commentaires"):
        double[k] = sum(v.get(k, 0) for v in double["videos"])
    double["score"] = max(double.get("score", 0), s.get("score", 0))
    double["derniere_vue"] = max(double.get("derniere_vue", 0), s.get("derniere_vue", 0))
    if s.get("statut") not in (None, "nouveau") and double.get("statut") in (None, "nouveau"):
        double["statut"] = s["statut"]                     # déjà traité sous l'autre titre : on ne le refait pas
        if "video_id" in s:
            double.setdefault("video_id", s["video_id"])


def _anciennete(s):
    return (s.get("statut") in (None, "nouveau"), s.get("vu_le") or "9999", -s.get("score", 0))


def sans_doublons(sujets):
    """Fusionne les sujets en double : le sujet DÉJÀ CONNU (le plus ancien, ou déjà traité) garde son titre et son
    identifiant et reçoit les vidéos de l'autre ; liste rendue par score."""
    out = []
    for s in sorted(sujets, key=_anciennete):
        double = next((o for o in out if meme_evenement(o, s)), None)
        if not double:
            out.append(s)
        else:
            absorber(double, s)
    return sorted(out, key=lambda s: -s.get("score", 0))


CONSIGNE_DOUBLONS = """Voici les sujets d'actualité d'une liste. Plusieurs peuvent parler du MÊME événement sous des titres
différents (autres mots, autre langue, autre angle du même fait : « Nvidia : record en Bourse » et « Le géant des puces
dépasse 5 000 milliards » = même événement). Regroupe les identifiants des sujets qui parlent du même événement précis.
Deux événements différents du même thème (deux accidents différents, deux matchs différents) ne sont PAS le même.
Réponds uniquement en JSON : {"groupes": [["id1", "id2"], ...]} (seulement les groupes de 2 sujets ou plus)."""


def doublons_par_ia(sujets, journal=print):
    """(04/12, l'auteur : « les mêmes sujets en double, triple, quadruple ») : une IA relit toute la liste et regroupe les
    sujets du même événement que les mots seuls ne reconnaissent pas. Sans IA : la liste reste telle quelle."""
    if len(sujets) < 2:
        return sujets
    texte = "\n".join(f"[{s['id']}] {s['titre']} — {str(s.get('resume') or '')[:200]}" for s in sujets)
    try:
        d, qui = ia.demander_json(CONSIGNE_DOUBLONS, texte, temperature=0.1, journal=journal)
    except Exception as e:
        journal(f"  relecture des doublons impossible ({str(e)[:120]})")
        return sujets
    par_id = {s["id"]: s for s in sujets}
    retires = set()
    for g in d.get("groupes") or []:
        membres = [par_id[i] for i in dict.fromkeys(str(x).strip("[] ") for x in g or []) if i in par_id and i not in retires]
        if len(membres) < 2:
            continue
        membres.sort(key=_anciennete)
        for s in membres[1:]:
            absorber(membres[0], s)
            retires.add(s["id"])
        journal(f"  🔗 même événement : « {membres[0]['titre']} » ← " + ", ".join(f"« {s['titre']} »" for s in membres[1:]))
    if retires:
        journal(f"  {len(retires)} sujet(s) en double fusionné(s) (relu par {qui})")
    return sorted((s for s in sujets if s["id"] not in retires), key=lambda s: -s.get("score", 0))


def fusionner(anciens, nouveaux):
    """Garde l'état (déjà utilisé, ignoré) des sujets déjà connus ; les sujets de plus de 4 jours partent."""
    connus = {s["id"]: s for s in anciens}
    limite = time.time() - 4 * 86400
    out = {}
    alias = {a: s["id"] for s in anciens for a in s.get("alias") or []}
    for s in nouveaux:
        s["id"] = s["id"] if s["id"] in connus else alias.get(s["id"], s["id"])    # ancien identifiant d'un sujet fusionné
        vieux = connus.get(s["id"], {})
        s["statut"] = vieux.get("statut", "nouveau")
        s["vu_le"] = vieux.get("vu_le", iso())
        if vieux:
            if not (vieux.get("titre_brut") or etranger(vieux.get("titre"))):
                s["titre"] = vieux.get("titre", s["titre"])    # le titre déjà affiché ne change pas (sauf s'il était brut)
            s["alias"] = list(dict.fromkeys([*(vieux.get("alias") or []), *(s.get("alias") or [])]))
        for k in ("video_id",):
            if k in vieux:
                s[k] = vieux[k]
        if s["id"] in out:                                 # deux groupes de l'IA pour le même sujet : réunis
            absorber(out[s["id"]], s)
        else:
            out[s["id"]] = s
    for sid, s in connus.items():
        if sid not in out and s.get("derniere_vue", 0) >= limite:
            out[sid] = s                                  # sujet encore récent mais sorti des listes : gardé quelques jours
    return sans_doublons(sorted(out.values(), key=lambda s: -s["score"]))


def verifier_liens(sujets, journal=print):
    """Chaque lien de vidéo TikTok est vérifié auprès du service officiel de TikTok (oEmbed) : une vidéo supprimée, privée ou
    réservée est marquée « indisponible » (le site ne la propose plus) ; le pseudo de l'auteur est corrigé s'il a changé ; le
    lecteur officiel (`lecteur`) permet de la voir sur le site sans l'appli ni compte TikTok."""
    import urllib.error
    import urllib.parse
    import urllib.request
    from concurrent.futures import ThreadPoolExecutor

    def un(v):
        if not v.get("id") or not str(v.get("url", "")).startswith("https://www.tiktok.com/"):
            return
        try:
            r = urllib.request.urlopen(urllib.request.Request(
                "https://www.tiktok.com/oembed?url=" + urllib.parse.quote(v["url"], safe=""), headers={"User-Agent": "Mozilla/5.0"}),
                timeout=20)
            d = json.loads(r.read())
            v["indisponible"] = False
            auteur = str(d.get("author_unique_id") or "").strip()
            if auteur and auteur != v.get("compte"):
                v["url"] = f"https://www.tiktok.com/@{auteur}/video/{v['id']}"
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404):
                v["indisponible"] = True                          # supprimée, privée ou réservée
        except Exception:
            pass                                                  # TikTok injoignable : on ne conclut rien
        v["lecteur"] = f"https://www.tiktok.com/player/v1/{v['id']}?description=1&music_info=1"
    toutes = [v for s in sujets for v in s.get("videos") or []]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(un, toutes))
    morts = sum(1 for v in toutes if v.get("indisponible"))
    if morts:
        journal(f"  {morts} vidéo(s) TikTok devenue(s) indisponible(s) : retirée(s) des liens du site")


def facteur_categorie(categorie):
    """Les thèmes qui font le plus de vues sur notre chaîne passent devant (stats.json, 2 vidéos au moins par thème) :
    vues médianes du thème ÷ vues médianes de la chaîne, entre ×0,6 et ×1,8."""
    S = lire("stats.json") or {}
    med = S.get("vues_mediane") or 0
    for c in S.get("categories") or []:
        if c.get("nom") == categorie and med:
            return max(0.6, min(1.8, c["vues_mediane"] / med))
    return 1.0


def facteur_famille(sujet):
    """(28/11) Même règle par FAMILLE de sujet (familles.py : animal, procès, record…), d'après les vues de nos vidéos."""
    from .familles import famille_du_texte
    S = lire("stats.json") or {}
    med, fam = S.get("vues_mediane") or 0, famille_du_texte(f"{sujet.get('titre', '')} {sujet.get('resume', '')}")
    for c in S.get("familles") or []:
        if c.get("nom") == fam and med:
            return max(0.6, min(1.8, c["vues_mediane"] / med))
    return 1.0


def relever(journal=print):
    R = reglages(); B = R["buzz"]
    toutes, etat = [], {}
    pauses = B.get("en_pause") or {}                        # comptes muets mis en pause par la santé du robot
    for pseudo in B["comptes"]:
        p = str(pseudo).strip().lstrip("@")
        if not p or p in pauses:
            continue
        vids = videos_du_compte(p)
        etat[p] = {"ok": bool(vids), "videos": len(vids), "le": iso()}
        journal(f"  @{p} : {len(vids)} vidéos lues" if vids else f"  @{p} : rien lu (compte introuvable ou TikTok refuse)")
        toutes += vids
        time.sleep(1.5)
    reference = []                                          # reconstitutions 3D d'autres comptes : référence seulement
    for p in B.get("comptes_reconstitution", COMPTES_RECONSTITUTION):
        p = str(p).strip().lstrip("@")
        if p and p not in pauses and p not in [str(c).strip().lstrip("@") for c in B["comptes"]]:
            vids = videos_du_compte(p)
            for v in vids:
                v["reconstitution"] = True
            journal(f"  @{p} (reconstitutions 3D, référence) : {len(vids)} vidéos lues")
            reference += vids
            time.sleep(1.5)
    lues = garder_videos_lues(toutes + reference)           # TOUTES les vidéos lues, pour les extraits (25/11)
    retenues = virales(toutes, B)
    journal(f"{len(toutes)} vidéos lues, {len(retenues)} au-dessus des seuils "
            f"({B['vues_min']:,} vues, {B['jaime_min']:,} j'aime, {B['commentaires_min']:,} commentaires)")
    # Toujours au moins 5 sujets (demande de l'auteur du 24/11) : si les seuils en donnent trop peu, les vidéos récentes les
    # plus vues juste en dessous complètent la liste (marquées « sous les seuils »).
    ids = {v["id"] for v in retenues}
    recentes = [v for v in toutes if v["id"] not in ids and (not v["date"] or time.time() - v["date"] <= float(B.get("heures", 72)) * 3600)]
    complement = sorted(recentes, key=lambda v: -(v["vues"] + 20 * v["commentaires"]))[:max(0, 15 - len(retenues))]
    for v in complement:
        v["sous_seuils"] = True
    ancien = lire("buzz.json") or {}
    connus = [s for s in ancien.get("sujets") or [] if s.get("derniere_vue", 0) >= time.time() - 4 * 86400][:60]
    sujets = grouper(retenues + complement, journal, connus) if retenues or complement else []
    titres_en_francais(sujets, journal)                     # (06/12) jamais un titre en anglais sur le site
    par_id = {s["id"]: s for s in connus}
    for s in sujets:
        s["sous_seuils"] = all(v.get("sous_seuils") for v in s["videos"])
    now = time.time()
    tendances = sources.tendances_google()                  # ce qui monte AUSSI sur Google (amélioration 21 du 25/11)
    for s in sujets:
        vieux = par_id.get(s.pop("deja", "") or "")
        if vieux:                                           # sujet déjà sur le site : même identifiant, même titre (04/12)
            s["id"], s["titre"], s["resume"] = vieux["id"], vieux["titre"], vieux.get("resume") or s.get("resume", "")
            journal(f"  déjà connu : « {vieux['titre']} »")
        else:
            s["id"] = identifiant(s["titre"])
        s["score"] = score(s, now) // (2 if s.get("sous_seuils") else 1)     # les vrais gros buzz d'abord
        s["derniere_vue"] = now
        s["vues"] = sum(v["vues"] for v in s["videos"])
        s["jaime"] = sum(v["jaime"] for v in s["videos"])
        s["commentaires"] = sum(v["commentaires"] for v in s["videos"])
        tags = [h for v in s["videos"] for h in hashtags_de(v["texte"])]
        s["hashtags_viraux"] = [h for h, _ in sorted({h: tags.count(h) for h in tags}.items(), key=lambda x: -x[1])][:8]
        # Combien de médias différents en parlent (Bing Actualités) : un sujet repris par 3 médias ou plus donne une vidéo
        # sans problème ; les autres passent après (demande de l'auteur du 24/11).
        s["medias"] = sources.nombre_de_medias(s["titre"], s.get("mots_cles") or [], s.get("mots_cles_en") or [])
        if s["medias"] is not None and s["medias"] < 3:
            s["score"] //= 4
        s["score"] = round(s["score"] * facteur_categorie(s.get("categorie")) * facteur_famille(s))   # ce qui marche sur NOTRE chaîne
        s["tendance"] = sources.en_tendance(s, tendances)
        if s["tendance"]:                                     # le sujet monte aussi sur Google : vrai buzz, plus sûr
            s["score"] = round(s["score"] * 1.5)
        time.sleep(0.5)
    tous = doublons_par_ia(fusionner(ancien.get("sujets") or [], sujets), journal)
    titres_en_francais([x for x in tous if x.get("statut", "nouveau") == "nouveau"], journal)   # anciens titres restés bruts
    if B.get("alertes", True):                              # alertes officielles USGS / GDACS (05/12, choix n° 1)
        from . import alertes
        alertes.ajouter(tous, alertes.relever(journal), journal)
        tous.sort(key=lambda s: -(s.get("score") or 0))
    tous = garder_top(tous, int(B.get("sujets_max", 5)))
    d = {"maj": iso(), "alertes_maj": time.time(), "comptes": etat, "lues": len(toutes), "retenues": len(retenues),
         "sujets": tous, "_lues": lues}
    verifier_liens(d["sujets"], journal)                    # anciens sujets compris (vidéos supprimées depuis)
    return d, (len(toutes) == 0 and len(etat) >= 3)


def garder_top(sujets, n=5):
    """(05/12, l'auteur : « laisse-moi juste un top 5 ») : seuls les n sujets NOUVEAUX qui buzzent le plus restent dans la
    liste ; ceux déjà utilisés, en cours, ignorés ou sans source sont gardés (ils servent à ne pas refaire un sujet)."""
    nouveaux = sorted([s for s in sujets if s.get("statut", "nouveau") == "nouveau"], key=lambda s: -(s.get("score") or 0))
    gardes = {id(s) for s in nouveaux[:max(1, n)]}
    return [s for s in sujets if s.get("statut", "nouveau") != "nouveau" or id(s) in gardes]


def releve_du_jour_a_faire(maj, now=None):
    """Réveil de secours de GitHub (cron) : un relevé seulement après 6 h (Paris) et s'il n'est pas déjà fait depuis 6 h."""
    import datetime
    now = now or maintenant()
    six = now.replace(hour=6, minute=0, second=0, microsecond=0)
    if now < six:
        return False
    try:
        d = datetime.datetime.fromisoformat(maj)
        return (d.replace(tzinfo=now.tzinfo) if d.tzinfo is None else d) < six
    except (TypeError, ValueError):
        return True


def actif():
    """(12/12) La chaîne est passée à ses niches (« L'Histoire en cartes », « Et si… ? ») : réglage `buzz.actif` faux =
    plus aucun relevé de l'actualité (ni comptes TikTok, ni alertes officielles)."""
    return (reglages().get("buzz") or {}).get("actif", True) is not False


def main():
    from . import depot
    if not actif():
        print("Relevé de l'actualité coupé (réglage buzz.actif : la chaîne fait ses niches) : rien à faire.")
        return
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule" and not releve_du_jour_a_faire((lire("buzz.json") or {}).get("maj")):
        print("Relevé du jour déjà fait (un relevé par jour, à 6 h) : rien à faire.")
        return
    resultat = {}

    def appliquer():
        d, panne = resultat.get("d") or relever_et_garder()
        lues = d.pop("_lues", None)
        if lues is not None:
            ecrire("videos_lues.json", {"maj": iso(), "videos": lues})
        ecrire("buzz.json", d)
        nouveaux = [s for s in d["sujets"] if s["statut"] == "nouveau"]
        if panne:
            noter("🔥 Buzz : aucun compte TikTok n'a répondu (lecture en panne ou TikTok refuse les robots).", "erreur")
        else:
            noter(f"🔥 Buzz : {len(nouveaux)} sujet(s) au-dessus des seuils" +
                  (f" — en tête : « {nouveaux[0]['titre']} »" if nouveaux else "."))

    def relever_et_garder():
        resultat["d"] = relever()
        return resultat["d"]
    depot.enregistrer(appliquer, f"Buzz du {maintenant():%d/%m %Hh%M}")


if __name__ == "__main__":
    main()
