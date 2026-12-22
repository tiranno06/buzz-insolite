"""Articles de presse sur un sujet : c'est de là que viennent les faits de la vidéo (jamais de la vidéo TikTok d'un autre).

Flux RSS publics de médias français et européens + Bing Actualités (français, et anglais pour l'actu du monde) + Google Actualités (titres et résumés). Les sites qui refusent les
robots (erreur 401/403) sont simplement laissés de côté : on ne contourne jamais un refus.
"""
import re
import urllib.error
import urllib.parse
import urllib.request

from .commun import ROBOT_UA

REFUS = set()                              # sites qui ont refusé pendant ce passage


def _ouvrir(url, timeout=25):
    hote = urllib.parse.urlparse(url).netloc
    if hote in REFUS:
        raise PermissionError(hote)
    req = urllib.request.Request(url, headers={"User-Agent": ROBOT_UA, "Accept-Language": "fr-FR,fr;q=0.9"})
    try:
        return urllib.request.urlopen(req, timeout=timeout).read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 451):
            REFUS.add(hote)
        raise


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

