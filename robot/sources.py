"""Articles de presse sur un sujet : c'est de là que viennent les faits de la vidéo (jamais de la vidéo TikTok d'un autre).

Flux RSS publics de médias français et européens + Bing Actualités (français, et anglais pour l'actu du monde) + Google Actualités (titres et résumés). Les sites qui refusent les
robots (erreur 401/403) sont simplement laissés de côté : on ne contourne jamais un refus.
"""
import html
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

from .commun import NAVIGATEUR

FLUX = {
    "franceinfo": "https://www.francetvinfo.fr/titres.rss",
    "20 Minutes": "https://www.20minutes.fr/feeds/rss-une.xml",
    "Le Monde": "https://www.lemonde.fr/rss/une.xml",
    "Euronews": "https://fr.euronews.com/rss",
    "Le Figaro": "https://www.lefigaro.fr/rss/figaro_actualites.xml",
    "BFMTV": "https://www.bfmtv.com/rss/news-24-7/",
    "Le Parisien": "https://feeds.leparisien.fr/leparisien/rss",
    "Libération": "https://www.liberation.fr/arc/outboundfeeds/rss-all/?outputType=xml",
    "RTBF": "https://rss.rtbf.be/article/rss/highlight_rtbf_info.xml",
    "RTS": "https://www.rts.ch/info/?format=rss/news",
}
REFUS = set()                              # sites qui ont refusé pendant ce passage


def _ouvrir(url, timeout=25):
    hote = urllib.parse.urlparse(url).netloc
    if hote in REFUS:
        raise PermissionError(hote)
    req = urllib.request.Request(url, headers={"User-Agent": NAVIGATEUR, "Accept-Language": "fr-FR,fr;q=0.9"})
    try:
        return urllib.request.urlopen(req, timeout=timeout).read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 451):
            REFUS.add(hote)
        raise


def _propre(t):
    t = html.unescape(re.sub(r"<[^>]+>", " ", t or ""))
    return re.sub(r"\s+", " ", t).strip()


def lire_flux(url):
    """[(titre, lien, résumé)] d'un flux RSS."""
    racine = ET.fromstring(_ouvrir(url))
    out = []
    for it in racine.iter("item"):
        out.append((_propre(it.findtext("title")), (it.findtext("link") or "").strip(), _propre(it.findtext("description"))[:500]))
    return out


def _mots(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return {m for m in re.findall(r"[a-z0-9]{4,}", t)} - {"cette", "dans", "pour", "avec", "plus", "sont", "apres", "avant",
                                                       "leur", "elle", "nous", "vous", "mais", "tout", "comme"}


class _Paragraphes(HTMLParser):
    def __init__(self):
        super().__init__(); self.dans = 0; self.morceaux = []; self.courant = []

    def handle_starttag(self, tag, attrs):
        if tag == "p": self.dans += 1; self.courant = []

    def handle_endtag(self, tag):
        if tag == "p" and self.dans:
            self.dans -= 1
            t = re.sub(r"\s+", " ", "".join(self.courant)).strip()
            if len(t) > 60: self.morceaux.append(t)

    def handle_data(self, data):
        if self.dans: self.courant.append(data)


# (06/12, Fort Hood : la page de military.com finissait par les COMMENTAIRES des lecteurs, « No sympathy for the Devil.
# Rigo 😣 », lus comme l'article) : l'article s'arrête aux commentaires ; abonnements, quiz et publicités sont retirés
DEBUT_COMMENTAIRES = re.compile(
    r"share your thoughts|commenting policy|leave a (?:comment|reply)|join the (?:conversation|discussion)|\bcomments?\s*\(\d|"
    r"^\s*\d+\s+comments?\b|reader comments|what do you think\?|laisser un commentaire|r[ée]agir [àa] cet article|"
    r"\bcommentaires?\s*\(\d|^\s*\d+\s+commentaires?\b|vos r[ée]actions|charte de mod[ée]ration|signaler un abus", re.I)
BRUIT = re.compile(r"by signing up|sign up for|subscribe (?:to|now)|newsletter|get the latest .{0,100}(?:delivered|in your inbox)|"
                   r"terms of use|privacy policy|unsubscribe|abonnez-vous|inscrivez-vous|recevez (?:nos|notre)|"
                   r"publicit[ée]|advertisement|cookies?\b|tous droits r[ée]serv|all rights reserved|"
                   r"^(?:in|dans) (?:the|le|la) .{0,160}\?$", re.I)


def sans_commentaires(morceaux):
    """Les paragraphes de l'article seul : on s'arrête aux commentaires des lecteurs, sans abonnements ni quiz."""
    out = []
    for m in morceaux:
        if DEBUT_COMMENTAIRES.search(m):
            break
        if not BRUIT.search(m):
            out.append(m)
    return out


def texte_article(url, maxi=6000, avec_images=False):
    page = _ouvrir(url).decode("utf-8", "ignore")
    p = _Paragraphes()
    p.feed(page)
    texte = "\n".join(sans_commentaires(p.morceaux))[:maxi]
    return (texte, images_de_page(page, url)) if avec_images else texte


def images_de_page(page, url, maxi=6):
    """Photos d'un article (demande de l'auteur du 25/11) : la photo principale (og:image, twitter:image) puis les grandes
    photos du corps de l'article ; icônes, logos et pixels de suivi écartés."""
    out = []
    for motif in (r'<meta[^>]+(?:property|name)=["\'](?:og:image(?::url)?|twitter:image(?::src)?)["\'][^>]+content=["\']([^"\']+)',
                  r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)'):
        out += re.findall(motif, page, re.I)
    corps = re.search(r"<article.*?</article>", page, re.I | re.S)
    for balise in re.findall(r"<img[^>]+>", corps.group(0) if corps else "", re.I):
        src = re.search(r'(?:data-src|src)=["\']([^"\']+)', balise)
        larg = re.search(r'width=["\']?(\d+)', balise)
        if src and (not larg or int(larg.group(1)) >= 400):
            out.append(src.group(1))
    propres = []
    for u in out:
        u = urllib.parse.urljoin(url, u.replace("&amp;", "&"))
        bas = u.lower()
        if u.startswith("http") and u not in propres and not any(x in bas for x in ("logo", "icon", "avatar", "pixel", "sprite",
                                                                                    "placeholder", "default", ".svg", ".gif")):
            propres.append(u)
    return propres[:maxi]


def bing(requete, n=12, langue="fr"):
    """[(titre, adresse réelle de l'article, résumé)] de Bing Actualités (le lien du flux contient l'adresse de l'article).
    langue "en" : presse internationale en anglais (actus du monde entier)."""
    q = urllib.parse.quote(requete)
    pays = "setlang=en&cc=US" if langue == "en" else "setlang=fr&cc=FR"
    out = []
    for titre, lien, resume in lire_flux(f"https://www.bing.com/news/search?q={q}&format=rss&{pays}")[:n]:
        reel = urllib.parse.parse_qs(urllib.parse.urlparse(lien).query).get("url", [lien])[0]
        out.append((titre, reel, resume))
    return out


_GDELT = {"dernier": 0.0, "appels": 0}


def gdelt(requete, n=15, journal=print):
    """(28/11, choix de l'auteur dans la recherche d'outils) GDELT : la presse du MONDE ENTIER (65 langues), gratuit, sans clé.
    Leur règle : une demande toutes les 5 s au plus → 6 s d'écart, 2 demandes par passage ; refus (429) ou panne = ignoré."""
    import time
    if _GDELT["appels"] >= 2 or not requete.strip():
        return []
    attente = 6.0 - (time.time() - _GDELT["dernier"])
    if attente > 0:
        time.sleep(attente)
    _GDELT["dernier"], _GDELT["appels"] = time.time(), _GDELT["appels"] + 1
    url = "https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(
        {"query": requete, "mode": "ArtList", "format": "json", "maxrecords": str(n), "timespan": "7d", "sort": "HybridRel"})
    try:
        import json as _json
        d = _json.loads(_ouvrir(url, timeout=25))
    except Exception as e:
        journal(f"  GDELT indisponible ({str(e)[:60]})")
        return []
    return [(a.get("title") or "", a.get("url") or "", "") for a in d.get("articles") or [] if a.get("url")]


def chercher(sujet, mots_cles=(), maxi=8, journal=print, mots_en=()):
    """Articles qui parlent du sujet : [{media, titre, lien, resume, texte}] (les plus proches d'abord)."""
    voulus = _mots(sujet + " " + " ".join(mots_cles))
    candidats = []
    for media, url in FLUX.items():
        try:
            for titre, lien, resume in lire_flux(url):
                commun = len(voulus & _mots(titre + " " + resume))
                if commun >= 2:
                    candidats.append((commun, media, titre, lien, resume))
        except Exception as e:
            journal(f"  flux {media} illisible ({str(e)[:80]})")
    # Google Actualités : titres et résumés de toute la presse (le lien ne mène pas toujours à l'article)
    try:
        q = urllib.parse.quote(" ".join(list(mots_cles)[:4]) or sujet)
        for titre, lien, resume in lire_flux(f"https://news.google.com/rss/search?q={q}&hl=fr&gl=FR&ceid=FR:fr")[:15]:
            commun = len(voulus & _mots(titre))
            if commun >= 2:
                candidats.append((commun - 0.5, "Google Actualités", titre, lien, resume))
    except Exception as e:
        journal(f"  Google Actualités illisible ({str(e)[:80]})")
    # Bing Actualités : toute la presse, avec l'adresse réelle de chaque article (donc son texte complet)
    try:
        for titre, lien, resume in bing(" ".join(list(mots_cles)[:4]) or sujet):
            commun = len(voulus & _mots(titre + " " + resume))
            if commun >= 1:
                candidats.append((commun + 0.5, urllib.parse.urlparse(lien).netloc.replace("www.", ""), titre, lien, resume))
    except Exception as e:
        journal(f"  Bing Actualités illisible ({str(e)[:80]})")
    if mots_en:                                           # actu du monde : la presse internationale en anglais aussi
        voulus_en = _mots(" ".join(mots_en))
        try:
            for titre, lien, resume in bing(" ".join(list(mots_en)[:4]), langue="en"):
                commun = len(voulus_en & _mots(titre + " " + resume))
                if commun >= 2:
                    candidats.append((commun, urllib.parse.urlparse(lien).netloc.replace("www.", ""), titre, lien, resume))
        except Exception as e:
            journal(f"  Bing (anglais) illisible ({str(e)[:80]})")
    # GDELT : la presse du monde entier, d'autres médias que Bing (28/11)
    voulus_tous = voulus | _mots(" ".join(mots_en or ()))
    for titre, lien, resume in gdelt(" ".join(list(mots_en or mots_cles)[:4]) or sujet, journal=journal):
        commun = len(voulus_tous & _mots(titre))
        if commun >= 2:
            candidats.append((commun, urllib.parse.urlparse(lien).netloc.replace("www.", ""), titre, lien, resume))
    candidats.sort(key=lambda c: (c[1] == "Google Actualités", -c[0]))   # vrais articles d'abord, Google (titres seuls) en dernier
    out, vus = [], set()
    for _, media, titre, lien, resume in candidats:
        if titre in vus:
            continue
        vus.add(titre)
        texte, photos = "", []
        if "news.google.com" not in lien:
            try:
                texte, photos = texte_article(lien, avec_images=True)
            except Exception as e:
                journal(f"  article de {media} illisible ({str(e)[:60]}) : son résumé seulement")
        out.append(dict(media=media, titre=titre, lien=lien, resume=resume, texte=texte, photos=photos))
        if sum(1 for a in out if len(a["texte"]) > 400) >= maxi or len(out) >= maxi + 8:
            break
    out.sort(key=lambda a: -len(a["texte"]))                 # articles complets d'abord
    return out[:maxi + 2]


def a_la_une(n=12, journal=print):
    """Sujets de secours quand TikTok ne répond pas : titres à la une des médias (sans chiffres TikTok)."""
    out = []
    for media, url in list(FLUX.items())[:6]:
        try:
            out += [dict(media=media, titre=t, lien=l, resume=r) for t, l, r in lire_flux(url)[:4]]
        except Exception as e:
            journal(f"  flux {media} illisible ({str(e)[:80]})")
    return out[:n]


def contexte_wikipedia(requete, n=2, journal=print):
    """Résumés Wikipédia (en français) des pages qui correspondent au sujet : contexte vérifiable quand la presse ne suffit pas."""
    import json, time
    out = []
    try:
        q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": requete, "srlimit": n, "format": "json"})
        for k in range(3):
            try:
                pages = json.loads(_ouvrir(f"https://fr.wikipedia.org/w/api.php?{q}"))["query"]["search"]; break
            except urllib.error.HTTPError as e:
                if e.code != 429 or k == 2: raise
                time.sleep(3 * (k + 1))
        for p in pages:
            q2 = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1, "exintro": 1,
                                         "titles": p["title"], "format": "json"})
            ext = next(iter(json.loads(_ouvrir(f"https://fr.wikipedia.org/w/api.php?{q2}"))["query"]["pages"].values())).get("extract", "")
            if len(ext) > 200:
                out.append(dict(media="Wikipédia (contexte)", titre=p["title"], lien=f"https://fr.wikipedia.org/wiki/{urllib.parse.quote(p['title'])}",
                                resume=ext[:300], texte=ext[:4000]))
    except Exception as e:
        journal(f"  contexte Wikipédia illisible ({str(e)[:80]})")
    return out


# Wikimedia demande un nom de robot clair (jamais un faux navigateur)
UA_WIKI = "BuzzInsoliteRobot/1.0 (robot de videos educatives ; depot GitHub buzz-insolite)"


def article_wikipedia(titre, langue="fr", maxi=150000, journal=print):
    """(12/12, niches « Histoire en cartes » et « Et si… ? ») Le texte d'UNE page Wikipédia précise (pas une recherche) :
    c'est la source vérifiable de ces vidéos. Renvoie un article {media, titre, lien, resume, texte} ou None."""
    import json, time
    try:
        q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1,
                                    "titles": titre, "format": "json"})
        # (16/12, vidéo de Rome du 15/12 : les deux pages françaises refusées « 429 Too Many Requests » après 3 essais en 9 s,
        # vidéo partie avec la seule page anglaise) : 5 essais, l'attente demandée par Wikipédia (Retry-After) respectée
        for k in range(5):
            try:
                req = urllib.request.Request(f"https://{langue}.wikipedia.org/w/api.php?{q}", headers={"User-Agent": UA_WIKI})
                d = json.loads(urllib.request.urlopen(req, timeout=30).read())
                break
            except urllib.error.HTTPError as e:
                if e.code not in (429, 503) or k == 4:
                    raise
                try:
                    attente = int((e.headers or {}).get("Retry-After") or 0)
                except (TypeError, ValueError):
                    attente = 0
                time.sleep(min(90, max(attente, (10, 20, 40, 60)[k])))
        page = next(iter(d["query"]["pages"].values()))
        ext = page.get("extract") or ""
        # les listes de fin (références, liens, bibliographie) n'apportent rien
        ext = re.split(r"\n==+ ?(Notes et références|Références|Voir aussi|Bibliographie|Liens externes|"
                       r"References|See also|Further reading|External links|Notes) ?==+", ext)[0]
        if len(ext) < 300:
            return None
        vrai = page.get("title") or titre
        return dict(media="Wikipédia" if langue == "fr" else f"Wikipedia ({langue})", titre=vrai,
                    lien=f"https://{langue}.wikipedia.org/wiki/{urllib.parse.quote(vrai.replace(' ', '_'))}",
                    resume=ext[:300], texte=ext[:maxi])
    except Exception as e:
        journal(f"  page Wikipédia « {titre} » ({langue}) illisible ({str(e)[:80]})")
        return None


def chercher_large(sujet, mots_cles=(), videos=(), journal=print, minimum=2500, mots_en=()):
    """Comme `chercher`, mais n'abandonne jamais (demande de l'auteur du 24/11 : une vidéo commencée va jusqu'au bout) :
    si les articles sont trop maigres, autres recherches (titre seul, mots-clés deux par deux), puis contexte Wikipédia, puis
    descriptions des vidéos TikTok virales du sujet (présentées comme telles)."""
    total = lambda L: sum(len(a.get("texte") or a.get("resume") or "") for a in L)
    articles = chercher(sujet, mots_cles, journal=journal, mots_en=mots_en)
    essais = [[]] + [list(mots_cles)[k:k + 2] for k in range(0, len(mots_cles), 2)]
    for mots in essais:
        if total(articles) >= minimum:
            break
        vus = {a["titre"] for a in articles}
        articles += [a for a in chercher(sujet, mots, maxi=3, journal=journal) if a["titre"] not in vus]
    if total(articles) < minimum:
        articles += contexte_wikipedia(" ".join(list(mots_cles)[:3]) or sujet, journal=journal)
    descriptions = [f"@{v.get('compte', '')} : {v.get('texte', '')}" for v in videos if v.get("texte")]
    if total(articles) < minimum and descriptions:
        articles.append(dict(media="Descriptions des vidéos TikTok virales", titre=sujet, lien="", resume=descriptions[0][:300],
                             texte="\n".join(descriptions)[:3000]))
    if not articles:
        articles.append(dict(media="Sujet du buzz", titre=sujet, lien="", resume=sujet, texte=sujet))
    return sans_doublons(articles, journal)


def sans_doublons(articles, journal=print):
    """Toutes les sources, mais JAMAIS deux fois la même information (demande de l'auteur du 24/11) : même adresse, même
    titre, ou texte copié d'une agence (60 % des mots identiques) → on garde l'article le plus complet."""
    def mots(a):
        return set(_mots((a.get("texte") or a.get("resume") or "")[:1500]))
    garde = []
    for a in sorted(articles, key=lambda a: -len(a.get("texte") or "")):
        ma = mots(a)
        double = next((g for g in garde if (a.get("lien") and a.get("lien") == g.get("lien")) or
                       a.get("titre", "").strip().lower() == g.get("titre", "").strip().lower() or
                       (ma and len(ma & mots(g)) / max(1, min(len(ma), len(mots(g)))) >= 0.6)), None)
        if not double:
            garde.append(a)
    if len(garde) < len(articles):
        journal(f"  {len(articles) - len(garde)} article(s) en double écarté(s) : {len(garde)} source(s) différente(s) réunies")
    return garde


def richesse(articles):
    """(nombre de médias différents avec un vrai texte, nombre total de caractères) : un sujet trop maigre donne une vidéo
    courte ou bancale (demande de l'auteur du 24/11 : seulement des sujets sans problème, plusieurs sources réunies)."""
    vrais = [a for a in articles if len(a.get("texte") or "") >= 600 and a.get("media") not in
             ("Google Actualités", "Wikipédia (contexte)", "Descriptions des vidéos TikTok virales", "Sujet du buzz")
             and not str(a.get("media") or "").startswith("Alerte officielle")]
    return len({a["media"] for a in vrais}), sum(len(a["texte"]) for a in vrais)


def assez_riche(articles, medias=3, caracteres=5000):
    m, c = richesse(articles)
    return m >= medias and c >= caracteres


def nombre_de_medias(sujet, mots_cles=(), mots_en=()):
    """Nombre de médias différents qui en parlent (Bing Actualités en français, et en anglais pour l'actu du monde)."""
    vus, lu = set(), False
    for mots, langue in ((list(mots_cles) or [sujet], "fr"), (list(mots_en), "en")):
        if not mots:
            continue
        voulus = _mots(" ".join(mots) + (" " + sujet if langue == "fr" else ""))
        try:
            L = bing(" ".join(mots[:4]), n=20, langue=langue); lu = True
        except Exception:
            continue
        vus |= {urllib.parse.urlparse(l).netloc.replace("www.", "") for t, l, r in L if len(voulus & _mots(t + " " + r)) >= 2}
    return len(vus) if lu else None




def tendances_google(pays=("FR", "US", "GB")):
    """Recherches qui montent sur Google en ce moment (flux officiel « Daily Search Trends », sans clé ; amélioration 21 du
    25/11) : [(recherche, pays, trafic, [titres d'articles liés])]. pytrends n'est pas utilisé : il est souvent refusé."""
    out = []
    for p in pays:
        try:
            racine = ET.fromstring(_ouvrir(f"https://trends.google.com/trending/rss?geo={p}", timeout=20))
        except Exception:
            continue
        ns = {"ht": "https://trends.google.com/trending/rss"}
        for item in racine.iter("item"):
            titre = (item.findtext("title") or "").strip()
            trafic = (item.findtext("ht:approx_traffic", namespaces=ns) or "").strip()
            articles = [(n.findtext("ht:news_item_title", namespaces=ns) or "") for n in item.findall("ht:news_item", ns)]
            if titre:
                out.append((titre, p, trafic, [html.unescape(a) for a in articles if a]))
    return out


def en_tendance(sujet, tendances):
    """La recherche Google qui correspond au sujet (2 mots en commun avec la recherche et ses articles), sinon None."""
    voulus = _mots(" ".join([sujet.get("titre", "")] + list(sujet.get("mots_cles") or []) + list(sujet.get("mots_cles_en") or [])))
    meilleur = None
    for titre, pays, trafic, articles in tendances:
        commun = len(voulus & _mots(titre + " " + " ".join(articles)))
        if commun >= 2 and (not meilleur or commun > meilleur[0]):
            meilleur = (commun, {"recherche": titre, "pays": pays, "trafic": trafic})
    return meilleur[1] if meilleur else None
