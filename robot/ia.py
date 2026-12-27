"""IA gratuites (mêmes clés que jt-auto) : Mistral, Groq, Gemini, puis OpenRouter (modèles « :free »).

Chaque fournisseur a un quota gratuit : quand l'un refuse (quota, panne, modèle retiré), on passe au modèle suivant, puis au
fournisseur suivant. `demander_json(consigne, texte)` renvoie toujours un objet JSON (lu même s'il est entouré de texte).
"""
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request

from .commun import ROBOT_UA

FOURNISSEURS = {
    "mistral": dict(cle="MISTRAL_API_KEY", url="https://api.mistral.ai/v1/chat/completions",
                    modeles=("mistral-small-latest", "mistral-medium-latest", "ministral-14b-2512", "ministral-8b-latest",
                             "open-mistral-nemo")),
    "groq": dict(cle="GROQ_API_KEY", url="https://api.groq.com/openai/v1/chat/completions",
                 # (18/12, recherche) Llama 3.x / 4, Kimi K2 et Qwen3-32B RETIRÉS par Groq (mars à septembre 2026)
                 modeles=("openai/gpt-oss-120b", "qwen/qwen3.8-27b", "minimaxai/minimax-m2.7", "openai/gpt-oss-20b")),
    "gemini": dict(cle="GEMINI_API_KEY", url="https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                   # (18/12, recherche) 2.5 Pro / 2.5 Flash dépréciés ; modèles gratuits de fin 2026 d'abord, alias « latest » en tête
                   modeles=("gemini-flash-latest", "gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.6-flash",
                            "gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemma-4-31b-it", "gemini-2.5-flash")),
    # IA de secours (demande de l'auteur du 26/11) : gratuites, sans carte bancaire, usage commercial non interdit.
    # GitHub Models : le jeton de la tâche GitHub suffit (permission « models: read »), AUCUNE clé à créer.
    "github": dict(cle="GITHUB_MODELS_TOKEN", url="https://models.github.ai/inference/chat/completions",
                   modeles=("openai/gpt-4.1-mini", "openai/gpt-4o-mini", "meta/llama-3.3-70b-instruct", "openai/gpt-4.1-nano")),
    # Les 3 suivantes servent dès que l'auteur ajoute leur clé gratuite dans les secrets GitHub (sinon ignorées)
    "cerebras": dict(cle="CEREBRAS_API_KEY", url="https://api.cerebras.ai/v1/chat/completions",
                     modeles=("gpt-oss-120b", "qwen-3.8-27b", "qwen-3-235b-a22b-instruct-2507")),
    "cloudflare": dict(cle="CLOUDFLARE_API_TOKEN", besoin="CLOUDFLARE_ACCOUNT_ID",
                       url="https://api.cloudflare.com/client/v4/accounts/{CLOUDFLARE_ACCOUNT_ID}/ai/v1/chat/completions",
                       modeles=("@cf/openai/gpt-oss-120b", "@cf/qwen/qwen3.8-27b", "@cf/google/gemma-4-26b-a4b-it",
                                "@cf/meta/llama-3.3-70b-instruct-fp8-fast", "@cf/mistralai/mistral-small-3.1-24b-instruct")),
    "zai": dict(cle="ZAI_API_KEY", url="https://api.z.ai/api/paas/v4/chat/completions", modeles=("glm-4.7-flash", "glm-4.5-flash", "glm-4.6v-flash")),
    "openrouter": dict(cle="OPENROUTER_API_KEY", url="https://openrouter.ai/api/v1/chat/completions", modeles=()),
    # (18/12, demande de l'auteur) OVHcloud AI Endpoints (entreprise française, données « ni stockées ni partagées ») :
    # appelé SANS CLÉ, c'est gratuit (2 demandes par minute et par modèle, par adresse de machine). AVEC une clé, chaque mot
    # est FACTURÉ au projet Public Cloud (prix lus dans sa liste de modèles) : le robot n'envoie donc JAMAIS de clé à OVH.
    # Petit secours seulement : il ne compte pas pour « au moins 2 IA » ni pour « IA épuisées » (`secours_seulement`).
    # (26/12) OVH refuse maintenant, sans clé, plus de 1 000 signes en tout, consigne comprise (« Prompt too long, max size
    # allowed for unauthenticated users is 1000 characters ») : il ne reçoit que les demandes très courtes (`max_signes`).
    "ovh": dict(cle=None, sans_cle=True, secours_seulement=True, max_signes=950,
                url="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",
                modeles=("gpt-oss-120b", "Qwen3.5-397B-A17B", "DeepSeek-V4.1-Flash-1017", "Qwen3.8-27B",
                         "Meta-Llama-3_3-70B-Instruct", "Mistral-Small-3.2-24B-Instruct-2506", "gemma-4-26b-a4b")),
    # (18/12, demande de l'auteur) SambaNova Cloud : gratuit tant qu'AUCUNE carte n'est liée au compte (sinon offre payante) ;
    # gpt-oss-120b et gemma-4-31B-it, 20 demandes par JOUR et par modèle : petit secours pour vérifier, jamais pour écrire seul.
    "sambanova": dict(cle="SAMBANOVA_API_KEY", secours_seulement=True, url="https://api.sambanova.ai/v1/chat/completions",
                      modeles=("gpt-oss-120b", "gemma-4-31B-it")),
}
# (12/12) GitHub Models a FERMÉ le 30/07/2026 : retiré des listes (sa fiche reste, jamais appelée)
# (18/12, recherche) Mistral n'a PLUS d'offre gratuite d'API (compte gratuit = 402 « You need a subscription ») : passé en
# DERNIER (un seul appel perdu par passage, puis mis de côté) ; il revient tout seul si l'auteur prend un jour un plan
ORDRE = ("groq", "gemini", "openrouter", "zai", "cloudflare", "cerebras", "sambanova", "ovh", "mistral")
VISION_ORDRE = ("gemini", "groq", "openrouter", "zai", "cloudflare", "ovh", "mistral")   # IA qui voient les images
UTILISES = {}                          # fournisseur → nombre d'appels réussis (affiché dans le journal)
_SAUTES = set()                        # fournisseurs à quota épuisé pendant ce passage du robot
_MORTS = set()                         # (fournisseur, modèle) retirés par le fournisseur : plus jamais essayés pendant ce passage
RETIRE = ("does not exist", "no longer available", "not found", "decommissioned", "deprecated", "is not supported")


def limite_minute(bas):
    """(29/11, r12 : Gemini et Groq mis de côté pour TOUTE la fabrication à cause d'une limite À LA MINUTE — Groq écrit
    « billing » dans son message de limite par minute, Gemini « quota » — alors l'extraction des faits, le scénario 3D, le
    réalisateur critique et le contrôle de la 3D sont partis en secours) : une limite par minute est passagère, jamais du jour."""
    if any(m in bas for m in ("per day", "per-day", "perday", "(rpd)", "(tpd)", "requests per day", "tokens per day")):
        return False
    if any(m in bas for m in ("per minute", "perminute", "per-minute", "(rpm)", "(tpm)", "tokens per minute", "requests per minute")):
        return True
    m = re.search(r"(?:retry|try again) in (\d+(?:\.\d+)?)\s*(ms|s)\b", bas)
    return bool(m) and (float(m.group(1)) / (1000 if m.group(2) == "ms" else 1)) < 180


def attente_conseillee(bas, entetes=None):
    """(21/12, Rome empire arrêtée 4 fois ce matin) secondes d'attente que le fournisseur DEMANDE (« Please try again in
    47.3s », en-tête Retry-After) ; None s'il ne dit rien. Groq (8 000 jetons par minute, une réécriture en demande ~7 900)
    demandait 40 à 50 s, le robot ne patientait que 10 puis 20 s et abandonnait."""
    try:
        ra = (entetes or {}).get("retry-after") or (entetes or {}).get("Retry-After")
        if ra and float(ra) > 0:
            return float(ra)
    except (TypeError, ValueError):
        pass
    m = re.search(r"(?:retry|try again) in (?:(\d+)m)?(\d+(?:\.\d+)?)\s*(ms|s)\b", bas or "")
    if not m:
        return None
    v = float(m.group(2)) / (1000 if m.group(3) == "ms" else 1)
    return v + 60 * int(m.group(1) or 0)


RAISONS = {}                           # (20/12) fournisseur ou « fournisseur:modèle » → pourquoi il est mis de côté


def etat():
    """(20/12) Pourquoi aucun modèle n'a été essayé : fournisseurs et modèles mis de côté, avec la raison (pour le journal)."""
    def r(cle, n):                       # (20/12) les erreurs de Gemini sont sur plusieurs lignes : le journal était coupé
        return re.sub(r"[\s{}\[\]\"]+", " ", RAISONS.get(cle, "?")).strip()[:n]
    out = [f"{f} mis de côté ({r(f, 70)})" for f in sorted(_SAUTES)]
    out += [f"{f}:{m} écarté ({r(f + ':' + m, 50)})" for f, m in sorted(_MORTS)]
    return " ; ".join(out)[:900] or "aucun fournisseur ni modèle mis de côté"


def _court(texte, n):
    """(21/12) message d'erreur sur UNE ligne, sans accolades ni guillemets : le journal coupait les refus de Groq et Gemini
    avant le mot qui dit si la limite est à la minute (TPM) ou au jour (TPD)."""
    return re.sub(r"[\s{}\[\]\"]+", " ", str(texte)).strip()[:n]


def _trop_long(code, bas):
    """(20/12, Rome empire arrêtée 4 fois) le refus « requête trop longue » de Groq (413) finit par « Upgrade to Dev Tier…
    /settings/billing » : ce n'est PAS un abonnement manquant, juste une demande trop grosse pour la minute."""
    return code == 413 or "too large" in bas or "reduce your message" in bas


def _mort(fourn, modele, code, corps):
    bas0 = corps.lower()
    if code in (401, 402, 403) or code == 429 or (code in (400, 404) and any(m in bas0 for m in RETIRE)):
        RAISONS[fourn if code in (401, 402, 403) else f"{fourn}:{modele}"] = f"{code} {corps[:160]}"
    if _trop_long(code, bas0):
        return
    if "failed_generation" in bas0:                      # (27/12) la réponse RATÉE du modèle est citée dans l'erreur : ses mots (« not available »…)
        return                                           # ne disent rien du modèle lui-même, qui était écarté pour tout le passage
    if code in (400, 404) and any(m in corps.lower() for m in RETIRE):
        _MORTS.add((fourn, modele))
    bas = corps.lower()
    # fournisseur entier hors service pour ce passage (25/11 : Mistral « You need a subscription » 402 à CHAQUE appel,
    # 111 essais perdus par vidéo ; OpenRouter « free-models-per-day » : plus rien jusqu'au lendemain) : plus essayé
    par_jour = "per-day" in bas or "per day" in bas or "perday" in bas or "(rpd)" in bas or "(tpd)" in bas
    if code == 429 and fourn in ("gemini", "groq") and ("quota" in bas or "billing" in bas) and not limite_minute(bas):
        par_jour = True        # Gemini, quota épuisé : « check your plan and billing details » (429), PAR MODÈLE, pas un abonnement
    if code in (401, 402, 403) or (code != 429 and ("billing" in bas or "subscription" in bas)):
        RAISONS[fourn] = f"{code} {corps[:160]}"
        _SAUTES.add(fourn)
    if par_jour:
        JOUR_VU.add(fourn)
    if code in (401, 402, 403) or (code != 429 and ("billing" in bas or "subscription" in bas)):
        pass
    elif par_jour:
        # Gemini et Groq comptent la limite du jour PAR MODÈLE (25/11 au soir : Gemini entier mis de côté alors que ses
        # autres modèles restaient libres) : seul ce modèle est écarté ; OpenRouter : limite commune à tous ses modèles
        if fourn in ("gemini", "groq", "github", "cerebras", "sambanova"):     # limite du jour comptée PAR MODÈLE
            _MORTS.add((fourn, modele))
        else:
            RAISONS[fourn] = f"{code} {corps[:160]}"
            _SAUTES.add(fourn)


# (16/12, Rome) fournisseurs vraiment bloqués par leur limite DU JOUR pendant ce passage (sinon : simple saturation passagère)
JOUR_VU = set()


def epuisees_pour_la_journee():
    """Vrai si TOUTES les IA qui ont une clé sont bloquées par leur limite du jour (ou hors service) ; faux si l'une d'elles
    n'était que saturée un moment (limite à la minute, 503 « forte demande », réponse illisible)."""
    libres = [f for f in ORDRE if a_cle(f) and f not in _SAUTES and f not in JOUR_VU and not secours_seulement(f)]
    return not libres


class AucuneIA(Exception):
    pass


def simulation():
    """(20/12, Rome empire arrêtée 5 fois « faute d'IA ») creer.yml pose SIMULATION=0 sur les machines GitHub : « "0" » est un
    texte non vide, lu comme VRAI → OVH (gratuit) n'était JAMAIS appelé et la liste officielle des modèles jamais lue. Seul
    SIMULATION=1 est une simulation (comme `commun.simulation`)."""
    return os.environ.get("SIMULATION", "0") == "1"


def a_cle(f):
    """Vrai si le fournisseur peut être appelé (clé présente). OVH, sans clé : seulement sur les machines GitHub (ou OVH_IA=1),
    jamais pendant les tests ni l'essai SIMULATION ; OVH_IA=0 le coupe."""
    F = FOURNISSEURS[f]
    if F.get("sans_cle"):
        reglage = os.environ.get(f"{f.upper()}_IA", "")
        return reglage != "0" and not simulation() and (reglage == "1" or bool(os.environ.get("GITHUB_ACTIONS")))
    return bool(os.environ.get(F["cle"])) and (not F.get("besoin") or bool(os.environ.get(F["besoin"])))


def secours_seulement(f):
    """Petit secours (OVH sans clé : 2 demandes par minute ; SambaNova : 20 par jour) : jamais compté comme une vraie IA
    disponible, et jamais essayé par la vérification des crédits (elle passe toutes les 15 min : SambaNova serait vidé)."""
    return bool(FOURNISSEURS[f].get("secours_seulement"))


def entetes(fourn):
    """En-têtes d'un appel : la clé du fournisseur, JAMAIS de clé pour un fournisseur appelé sans clé (OVH : facturé avec)."""
    F = FOURNISSEURS[fourn]
    h = {"Content-Type": "application/json", "User-Agent": ROBOT_UA, "X-Title": "buzz-insolite-robot"}
    if not F.get("sans_cle"):
        h["Authorization"] = f"Bearer {os.environ[F['cle']]}"
    return h


def signes(messages):
    """Nombre de signes d'une demande : consigne + texte (les images ne comptent pas)."""
    total = 0
    for m in messages:
        c = m.get("content") or ""
        total += len(c) if isinstance(c, str) else sum(len(x.get("text") or "") for x in c)
    return total


def assez_court(essais, messages):
    """(26/12) Les essais (fournisseur, modèle) sans les fournisseurs qui refusent une demande aussi longue (`max_signes`)."""
    n = signes(messages)
    return [(f, m) for f, m in essais if n <= FOURNISSEURS.get(f, {}).get("max_signes", n)]


def disponibles():
    return [f for f in ORDRE if a_cle(f) and f not in _SAUTES]


# Aiguilleurs d'OpenRouter : des noms qui renvoient la demande vers d'autres modèles (« ~… », « recursive/flint… »,
# « openrouter/auto ») ; très lents et sans JSON (21/12, Rome empire arrêtée 2 fois) → jamais pris
AIGUILLEURS = ("~", "recursive/", "openrouter/")
# (22/12, Pompéi) « scaledown/toolcall:free » ne sait QUE choisir un outil (erreur 400 à chaque question) : 6 essais perdus
SANS_TEXTE = ("toolcall",)


def aiguilleur(nom):
    """Vrai pour un modèle à ne jamais prendre : aiguilleur, ou modèle qui ne sait pas écrire de texte."""
    bas = str(nom).lower()
    return bas.startswith(AIGUILLEURS) or "flint" in bas or any(m in bas for m in SANS_TEXTE)


def _modeles_openrouter(vision=False):
    """Modèles gratuits du moment (ils changent souvent) : les plus grands d'abord. vision=True : seulement ceux qui voient
    les images (4e fournisseur pour le contrôle des images, 25/11)."""
    try:
        req = urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"User-Agent": ROBOT_UA})
        d = json.loads(urllib.request.urlopen(req, timeout=20).read())
        # (21/12, Rome empire) « ~recursive/flint-latest:free » = un AIGUILLEUR (alias « ~… »), pas un modèle : très lent et
        # sans JSON, il mangeait tout le temps de la réécriture → jamais pris
        libres = [m for m in d.get("data", []) if str(m.get("id", "")).endswith(":free")
                  and not aiguilleur(str(m.get("id", "")))
                  and (not vision or "image" in ((m.get("architecture") or {}).get("input_modalities") or []))]
        libres.sort(key=lambda m: -(m.get("context_length") or 0))
        return tuple(m["id"] for m in libres[:8])
    except Exception:
        return ()


# ------------------------------------------------------------------ modèles de secours trouvés en ligne (25/11)
# Les fournisseurs retirent des modèles sans prévenir (Groq : llama-4-maverick, 25/11 → plus aucune IA qui voit). On lit
# donc la liste OFFICIELLE des modèles de chaque fournisseur (avec la clé) : les modèles préférés qui n'existent plus sont
# sautés, et d'autres modèles gratuits du même fournisseur sont ajoutés derrière, en secours.
_EN_LIGNE = {}
LISTES = {"mistral": "https://api.mistral.ai/v1/models", "groq": "https://api.groq.com/openai/v1/models",
          "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/models",
          "github": "https://models.github.ai/catalog/models", "cerebras": "https://api.cerebras.ai/v1/models",
          "ovh": "https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/models", "sambanova": "https://api.sambanova.ai/v1/models"}
EXCLUS = ("embed", "tts", "whisper", "audio", "guard", "moderation", "ocr", "image-generation", "live", "native",
          "transcri", "realtime", "-image", "image-preview", "codestral", "devstral", "compound", "prompt-guard", "safeguard", "orpheus", "veo",
          "imagen", "learnlm", "gemma-3n", "robotics", "computer-use", "nano")
SECOURS_MAX = 4


def _liste_en_ligne(fourn):
    """{modèle: infos} publiés par le fournisseur, ou None (inconnu : alors on essaie la liste préférée telle quelle)."""
    if fourn not in _EN_LIGNE:
        _EN_LIGNE[fourn] = None
        F = FOURNISSEURS[fourn]
        cle = "" if F.get("sans_cle") else os.environ.get(F["cle"], "")
        if fourn in LISTES and (len(cle) >= 16 or F.get("sans_cle")) and not simulation():
            try:
                h = {"User-Agent": ROBOT_UA} | ({"Authorization": f"Bearer {cle}"} if cle else {})
                req = urllib.request.Request(LISTES[fourn], headers=h)
                d = json.loads(urllib.request.urlopen(req, timeout=20).read())
                out = {}
                for m in (d if isinstance(d, list) else d.get("data") or []):   # GitHub : une simple liste
                    if m.get("active") is False or m.get("deprecation"):
                        continue
                    out[str(m.get("id", "")).removeprefix("models/")] = m
                _EN_LIGNE[fourn] = out or None
            except Exception:
                pass
    return _EN_LIGNE[fourn]


def _secours_ok(fourn, mid, info, vision):
    bas = mid.lower()
    if any(x in bas for x in EXCLUS):
        return False
    if fourn == "gemini":
        return "gemini" in bas and "flash" in bas and "preview" not in bas and "exp" not in bas
    if fourn == "mistral":
        cap = info.get("capabilities") or {}
        return bool(cap.get("completion_chat", True)) and (not vision or bool(cap.get("vision")))
    if fourn == "github":                    # catalogue GitHub : ce que le modèle sait lire est indiqué
        entrees = [str(x).lower() for x in info.get("supported_input_modalities") or ["text"]]
        return "text" in entrees and (not vision or "image" in entrees) and "embedding" not in str(info.get("rate_limit_tier", ""))
    if fourn == "cerebras":
        return not vision
    if fourn == "groq":
        if vision:
            return "llama-4" in bas or "vision" in bas or "-vl" in bas or "qwen3.8" in bas
        return (info.get("context_window") or 0) >= 8000
    return False


def modeles(fourn, vision=False):
    """Modèles à essayer, dans l'ordre : les préférés encore publiés, puis des modèles de secours du même fournisseur."""
    if fourn == "openrouter":
        return _modeles_openrouter(vision=vision)
    prefs = tuple(VISION.get(fourn, ())) if vision else tuple(FOURNISSEURS[fourn]["modeles"])
    en_ligne = _liste_en_ligne(fourn)
    if not en_ligne:
        return prefs
    garde = [m for m in prefs if m in en_ligne]
    secours = sorted((m for m, i in en_ligne.items() if m not in garde and _secours_ok(fourn, m, i, vision)),
                     key=lambda m: (-(en_ligne[m].get("context_window") or en_ligne[m].get("max_context_length") or 0), m))
    return tuple(garde + secours[:SECOURS_MAX])


def _objet(x):
    """Une IA répond parfois par une LISTE au lieu de l'objet demandé ({"images": [...]}) : le robot plantait
    (« 'list' object has no attribute 'get' », 25/11). La liste est rangée sous toutes les clés habituelles."""
    if isinstance(x, list):
        return {k: x for k in ("images", "problemes", "sujets", "garder", "phrases", "liste")}
    return x if isinstance(x, dict) else {}


def lire_json(texte):
    """Objet JSON trouvé dans une réponse (même entourée de ```json … ``` ou de phrases)."""
    t = re.sub(r"^```(?:json)?|```$", "", str(texte).strip(), flags=re.M).strip()
    try:
        return json.loads(t)
    except ValueError:
        pass
    debut = t.find("{")
    while debut >= 0:
        niveau = 0
        for i in range(debut, len(t)):
            niveau += {"{": 1, "}": -1}.get(t[i], 0)
            if niveau == 0:
                try:
                    return json.loads(t[debut:i + 1])
                except ValueError:
                    break
        debut = t.find("{", debut + 1)
    raise ValueError("pas de JSON dans la réponse")


PLACE_COMPTEE = 4500        # réponse courte permise : la réflexion doit laisser la place au texte


def _appel(fourn, modele, messages, temperature, max_tokens, timeout=180, json_libre=False):
    F = FOURNISSEURS[fourn]
    corps = {"model": modele, "messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    # (20/12) json_libre : sans le « mode JSON » du fournisseur (Groq refusait SA PROPRE réponse, « Failed to validate JSON »,
    # à chaque essai) ; le JSON est alors retrouvé dans le texte par `lire_json`
    if fourn in ("mistral", "groq", "gemini") and not json_libre:
        corps["response_format"] = {"type": "json_object"}
    # (23/12, Pompéi arrêtée 2 fois) gpt-oss RÉFLÉCHIT avant d'écrire, dans la même place que la réponse : plafonné à 3 600
    # mots-machine par la limite de Groq, il rendait une réponse VIDE (« failed_generation : » sans rien) et vidait la minute
    if fourn == "groq" and "gpt-oss" in modele and max_tokens <= PLACE_COMPTEE:
        corps["reasoning_effort"] = "low"
    req = urllib.request.Request(F["url"].format(**os.environ), data=json.dumps(corps).encode(), method="POST",
                                 headers=entetes(fourn))
    st = QUOTAS.setdefault(fourn, {"appels": 0, "refus": 0, "erreurs": 0})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            _noter_restant(st, r.headers)
            d = json.loads(r.read())
        st["appels"] += 1
    except urllib.error.HTTPError as e:
        _noter_restant(st, e.headers or {})
        st["refus" if e.code == 429 else "erreurs"] += 1
        raise
    return ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""


# Quotas des IA gratuites pendant ce passage du robot (amélioration 18 du 25/11) : appels réussis, refus « trop de
# demandes » (429), autres erreurs, et ce qu'il reste quand le fournisseur le dit (en-têtes x-ratelimit-…). Rangé dans la
# fiche de chaque vidéo (« ia_quotas ») et résumé dans l'onglet Santé.
QUOTAS = {}


def _noter_restant(st, entetes):
    try:
        for cle, nom in (("x-ratelimit-remaining-requests", "restant_demandes"), ("x-ratelimit-limit-requests", "limite_demandes"),
                         ("x-ratelimit-remaining-tokens", "restant_mots"), ("x-ratelimit-remaining-requests-day", "restant_jour"),
                         ("x-ratelimit-remaining-req-minute", "restant_minute")):
            val = entetes.get(cle)
            if val not in (None, ""):
                st[nom] = val
    except Exception:
        pass


# (12/12, niches « l'Histoire en cartes » et « Et si… ? ») : ce que la vidéo EST (pas une actualité, sources = encyclopédie,
# ce qui est normal pour ce format) ; posé par principal.fabriquer et ajouté à la consigne de CHAQUE IA, comme la date du jour
CONTEXTE = ""


def date_du_jour():
    """(Gizeh r15 du 29/11 : le rédacteur en chef a bloqué la vidéo car « 25 novembre 2026 est dans le futur » : les IA
    croient vivre à la date de leurs connaissances) : la VRAIE date est donnée à chaque IA."""
    import datetime
    mois = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
    j = datetime.date.today()
    return (f"\n\nDATE DU JOUR : {j.day} {mois[j.month - 1]} {j.year}. Tes connaissances peuvent être plus anciennes : "
            "une date récente ou de cette année n'est PAS une erreur ni une date « dans le futur ».")


# (04/12, vidéo Nvidia jugée « nulle » par l'auteur : texte écrit par un PETIT modèle, ministral-14b, parce que Mistral passe
# en premier) : pour les tâches qui font la QUALITÉ de la vidéo (dossier du sujet, écriture, extraction des faits, scénario),
# les grands modèles gratuits passent d'abord, quel que soit le fournisseur ; les autres restent en secours.
# (18/12, recherche sur les IA gratuites) Gemini 2.5 Pro n'est plus gratuit, Kimi K2 et Llama 3.3 retirés de Groq,
# Mistral sans offre gratuite : grands modèles GRATUITS de fin 2026 (vérifiés par la liste officielle de chaque fournisseur)
GRANDS = (("gemini", "gemini-3.8-flash"), ("groq", "openai/gpt-oss-120b"), ("gemini", "gemini-4-hydrogen"),
          ("gemini", "gemini-flash-latest"), ("openrouter", "z-ai/glm-5.3:free"),
          ("openrouter", "nvidia/nemotron-3-ultra-550b-a55b:free"), ("gemini", "gemini-3.6-flash"),
          ("cerebras", "gpt-oss-120b"), ("cloudflare", "@cf/openai/gpt-oss-120b"), ("openrouter", "openai/gpt-oss-120b:free"),
          ("sambanova", "gpt-oss-120b"), ("ovh", "Qwen3.5-397B-A17B"), ("ovh", "gpt-oss-120b"),
          ("mistral", "mistral-medium-latest"))


# (12/12, vidéo des Mongols : 21 phrases « corrigées » par ministral-14b, le récit cassé) écrire, vérifier et relire une
# vidéo des niches = GRANDS modèles SEULEMENT (`seulement_grands`) : jamais un petit modèle en secours
# (18/12) « Qwen3.5-397B-A17B » = 397 milliards de paramètres (17 actifs) : un GRAND modèle, « -a17b » n'est pas sa taille
PETIT_TEXTE = re.compile(r"(?<![\d.])(?<!-a)(1|2|3|4|7|8|9|12|14|17|20|24|27)b\b|-a3b\b|lite|[-_/]mini|small|instant|nemo|gemma|tiny|nano|-flash-8b|(?<![\d.])\d\.\d+b\b", re.I)


def ordre_des_essais(exclure=(), grand=False, seulement_grands=False):
    """(fournisseur, modèle) à essayer, dans l'ordre. grand=True : les grands modèles d'abord (GRANDS).
    seulement_grands=True : aucun petit modèle (`PETIT_TEXTE`)."""
    # (20/12, Rome empire) « exclure » accepte un fournisseur entier (« ovh ») ou un SEUL modèle (« ovh:Meta-Llama-3_3-70B ») :
    # la réécriture écartait tout OVH après UN modèle raté, et au 3e essai il ne restait plus aucune IA
    tous = [(f, m) for f in disponibles() if f not in exclure for m in modeles(f) if f"{f}:{m}" not in exclure]
    if seulement_grands:
        tous = [(f, m) for f, m in tous if not PETIT_TEXTE.search(m)]
    if not grand and not seulement_grands:
        # (22/12, n° 8 : Groq = 100 demandes par JOUR pour gpt-oss-120b) les petites questions (prononciation, traduction,
        # orthographe) prennent d'abord les autres modèles : les grands sont gardés pour écrire et vérifier le récit
        gardes = set(GRANDS)
        return [x for x in tous if x not in gardes] + [x for x in tous if x in gardes]
    dispo = set(disponibles()) - set(exclure)
    avant = [(f, m) for f, m in GRANDS if f in dispo and f"{f}:{m}" not in exclure
             and not (seulement_grands and PETIT_TEXTE.search(m))]
    return avant + [x for x in tous if x not in avant]


def demander_json(consigne, texte, temperature=0.7, max_tokens=4000, exclure=(), journal=print, grand=False,
                  seulement_grands=False, delai=None):
    """Pose la question à la première IA gratuite qui répond. Renvoie (objet JSON, « fournisseur:modèle »).
    grand=True : les grands modèles d'abord (texte, dossier, scénario : ce qui fait la qualité de la vidéo)."""
    messages = [{"role": "system", "content": consigne + date_du_jour() + CONTEXTE}, {"role": "user", "content": texte}]
    derniere = ("aucun modèle libre en ce moment (limites atteintes, modèles écartés pour ce passage, ou clés absentes : "
                "MISTRAL_API_KEY, GROQ_API_KEY, GEMINI_API_KEY, OPENROUTER_API_KEY)")
    essais = assez_court(ordre_des_essais(exclure, grand, seulement_grands), messages)
    # (16/12, vidéo de Rome : 1 h 41 dans l'étape « texte », chaque appel raté essayant tous les modèles, 180 s chacun) :
    # une question n'a droit qu'à DELAI_QUESTION secondes en tout, et jamais au-delà de l'échéance posée par l'appelant
    fin = time.time() + (delai if delai else DELAI_QUESTION)
    if ECHEANCE:
        fin = min(fin, ECHEANCE)
    # (20/12, Rome empire arrêtée 3 fois « faute d'IA » : chaque refus « trop de demandes à la minute » faisait attendre puis
    # réessayer LE MÊME modèle, modèle après modèle, jusqu'à la fin du temps permis ; OVH, libre, n'a jamais été appelé (0 appel)) :
    # 1er tour = un fournisseur saturé à la minute (429 passager, 503) est laissé pour la fin et on passe AUSSITÔT au suivant ;
    # 2e tour = seulement les fournisseurs saturés, après une courte pause, avec les attentes habituelles
    satures = []
    conseil = 0                # plus longue attente demandée par un fournisseur saturé (1er tour)
    for tour in range(2):
        if tour == 1:
            if not satures:
                break
            pause = min(max(20, min(conseil, 75)), fin - time.time() - 30)
            if pause < 1:
                break
            time.sleep(pause)
        ordre = list(dict.fromkeys(f for f, _ in essais)) if tour == 0 else satures
        for fourn in ordre:
            if fourn in _SAUTES:
                continue
            restants = [m for f, m in essais if f == fourn and (f, m) not in _MORTS]
            if not restants:
                continue
            sature = False
            for modele in restants:
                msgs = messages
                json_libre = False
                for essai in range(3):
                    reste = fin - time.time()
                    if reste < 15:
                        raise AucuneIA(f"temps écoulé ({derniere[:120]})")
                    try:
                        rep = _appel(fourn, modele, msgs, temperature, max_tokens, timeout=min(180, max(15, reste)),
                                     json_libre=json_libre)
                        UTILISES[fourn] = UTILISES.get(fourn, 0) + 1
                        return _objet(lire_json(rep)), f"{fourn}:{modele}"
                    except urllib.error.HTTPError as e:
                        corps = e.read()[:2500].decode("utf-8", "ignore"); bas = corps.lower()
                        derniere = f"{fourn} {modele} {e.code} : {_court(corps, 400)}"
                        _mort(fourn, modele, e.code, corps)
                        lim = re.search(r"limit\D{0,12}(\d{3,7})\D{1,20}requested", bas)
                        if _trop_long(e.code, bas) and lim and max_tokens > int(lim.group(1)) * 0.5 and essai < 2:
                            max_tokens = max(1500, int(int(lim.group(1)) * 0.45))   # (20/12) réponse plafonnée à la limite
                        if e.code == 400 and ("failed to validate json" in bas or "failed_generation" in bas) and essai < 2:
                            json_libre = True            # (20/12) Groq refuse sa propre réponse : 2e essai SANS le mode JSON
                            continue
                        court = texte_trop_long(e.code, bas, msgs)
                        if court is not None and essai < 2:          # (16/12) Groq : « Request too large… Limit 8000, Requested 11234 »
                            msgs = court; continue
                        passager = (e.code == 429 and (limite_minute(bas) or not any(
                            m in bas for m in ("quota", "per day", "exhausted", "(tpd)", "(rpd)")))) or e.code in (500, 502, 503, 504)
                        demande = attente_conseillee(bas, e.headers) if e.code == 429 else None
                        if passager and tour == 0:
                            conseil = max(conseil, demande or 0)
                            sature = True; break                         # saturé un moment : les autres fournisseurs d'abord
                        if e.code == 429 and passager and essai < 2:
                            # (21/12) l'attente DEMANDÉE par le fournisseur (Groq : 40-50 s), 75 s au plus, dans le temps permis
                            pause = min(max(10 * (essai + 1), (demande or 0) + 2), 75, fin - time.time() - 20)
                            if pause < 1:
                                break
                            time.sleep(pause); continue                  # trop de demandes à la minute : on patiente
                        if e.code in (500, 502, 503, 504) and essai < 2:
                            time.sleep(5 * (essai + 1)); continue                # serveur saturé un instant
                        break                                                    # quota du jour, modèle retiré… : modèle suivant
                    except ValueError as e:                                      # réponse sans JSON : un 2e essai, puis modèle suivant
                        derniere = f"{fourn} {modele} : {e}"
                        if essai < 1: continue
                        break
                    except http.client.HTTPException as e:             # (16/12) réponse coupée en route (IncompleteRead)
                        derniere = f"{fourn} {modele} : réponse coupée ({type(e).__name__})"
                        if essai < 2:
                            time.sleep(3); continue
                        break
                    except (urllib.error.URLError, TimeoutError, OSError) as e:
                        derniere = f"{fourn} {modele} injoignable : {e}"
                        break
                if sature:
                    break
            if sature:
                if fourn not in satures:
                    satures.append(fourn)
                journal(f"  IA {fourn} saturée un moment ({_court(derniere, 300)}) : les autres d'abord")
            else:
                journal(f"  IA {fourn} indisponible ({_court(derniere, 300)}) : IA suivante")
    if derniere.startswith("aucun modèle libre"):
        derniere = f"aucun modèle libre en ce moment (limites atteintes ou modèles écartés pour ce passage : {etat()})"
    raise AucuneIA(derniere)


DELAI_QUESTION = 600        # (16/12) une question à une IA : 10 min au plus, tous modèles confondus
ECHEANCE = None             # heure limite (time.time()) posée par une étape qui a un budget (récit en mode rapide)


def texte_trop_long(code, bas, messages):
    """(16/12, vidéo de Rome : Groq refusait le récit, 30 000 signes de sources > 8 000 jetons/min de son offre gratuite,
    et passait pour « indisponible ») : un refus « trop long » (413, ou 429 qui donne la limite et la demande) renvoie les
    mêmes messages avec le texte de l'utilisateur raccourci à la taille permise ; None si ce n'est pas ce refus."""
    if not (code == 413 or "too large" in bas or "reduce your message" in bas or "context length" in bas or
            "maximum context" in bas or ("requested" in bas and "limit" in bas and ("tokens" in bas or "tpm" in bas))):
        return None
    m = re.search(r"limit\D{0,12}(\d{3,7})\D{1,20}requested\D{0,12}(\d{3,7})", bas)
    part = (int(m.group(1)) / int(m.group(2))) * 0.8 if m and int(m.group(2)) else 0.55
    part = max(0.2, min(0.85, part))
    sys_, user = messages[0], messages[-1]
    contenu = str(user.get("content") or "")
    # la consigne système compte aussi : seul le texte de l'utilisateur est réduit (le début, où sont le sujet et le plan)
    garde = int(len(contenu) * part) - int(len(str(sys_.get("content") or "")) * (1 - part))
    if garde < 1500:
        return None
    # (22/12, Rome empire notée 0/10 : « le texte de la vidéo n'a pas été fourni ») les sources sont AVANT le texte à juger : en
    # coupant la fin, c'est le TEXTE qui disparaissait. Ce qui suit les sources est gardé entier, seules les sources rétrécissent
    m = SUITE_DES_SOURCES.search(contenu)
    if m:
        tete, suite = contenu[:m.start()], contenu[m.start():]
        place = garde - len(suite)
        if place < 1200:
            return None                                # même sans sources, ce modèle est trop petit : un autre
        return [sys_, {"role": "user", "content": sources_utiles(tete, suite, place) + suite}]
    return [sys_] + [{"role": "user", "content": contenu[:garde] + "\n[… sources raccourcies pour tenir dans la limite]"}]


SUITE_DES_SOURCES = re.compile(r"\n\n(?:TEXTE|TA VERSION PRÉCÉDENTE) :\n")
NOTE_EXTRAITS = ("\n[… extraits des sources seulement : un fait absent de ces extraits n'est pas une faute, signale ce qui les "
                 "CONTREDIT]")


def sources_utiles(tete, suite, place):
    """Les passages des sources qui parlent de ce que dit le texte (mêmes nombres, mêmes mots), dans leur ordre d'origine."""
    k = re.search(r"(?:SOURCES|ARTICLES) :\n", tete)
    debut, corps = (tete[:k.end()], tete[k.end():]) if k else ("", tete)
    if len(debut) > place * 0.6:
        debut = debut[:int(place * 0.6)] + "\n[…]\n\nSOURCES :\n"
    place -= len(debut) + len(NOTE_EXTRAITS)

    def mots(t):
        return set(re.findall(r"\d{2,}|[^\W\d_]{5,}", t.lower()))
    cherches = mots(suite)
    morceaux = []
    for ligne in corps.split("\n"):
        while len(ligne) > 500:
            c = ligne.rfind(". ", 200, 500) + 1 or 500
            morceaux.append(ligne[:c]); ligne = ligne[c:].lstrip()
        if ligne.strip():
            morceaux.append(ligne)
    notes = []
    for i, t in enumerate(morceaux):
        communs = mots(t) & cherches
        notes.append((-sum(3 if x[0].isdigit() else 1 for x in communs), i))
    pris = []
    for _, i in sorted(notes):
        if len(morceaux[i]) + 1 <= place:
            pris.append(i); place -= len(morceaux[i]) + 1
    return debut + "\n".join(morceaux[i] for i in sorted(pris)) + NOTE_EXTRAITS


# ------------------------------------------------------------------ IA qui voit les images (contrôle qualité)
VISION = {"gemini": ("gemini-flash-latest", "gemini-3.8-flash", "gemini-4-hydrogen", "gemini-3.6-flash",
                     "gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemma-4-31b-it"),
          "mistral": ("mistral-small-latest", "mistral-medium-latest", "ministral-14b-2512"),   # Pixtral retiré (2025-2026)
          "groq": ("qwen/qwen3.8-27b",),     # (18/12) Groq voit de nouveau les images (3 par demande au plus)
          "github": ("openai/gpt-4.1-mini", "openai/gpt-4o-mini", "openai/gpt-4.1"),
          "cloudflare": ("@cf/meta/llama-4-scout-17b-16e-instruct", "@cf/mistralai/mistral-small-3.1-24b-instruct",
                         "@cf/google/gemma-4-26b-a4b-it"),
          "zai": ("glm-4.6v-flash",),      # maverick retiré par Groq le 25/11
          "ovh": ("Qwen2.5-VL-72B-Instruct", "qwen3-vl-30b-a3b")}   # (18/12) OVH sans clé : images de 10 Mo au plus


def _image_b64(chemin):
    import base64
    with open(chemin, "rb") as f:
        return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()


# (Nvidia r4 du 05/12 : pixtral-12b, rédacteur en chef, affirmait « Trump n'est plus président en décembre 2026 » et bloquait
# la vidéo) : les PETITS modèles qui voient se trompent souvent sur les faits ; grand=True les fait passer en dernier
PETITS_VISION = re.compile(r"pixtral-12b|ministral|flash-lite|scout|4o-mini|glm-[\w.]*flash|gemma|llama-3\.2|\b\d{1,2}b\b|-\d{1,2}b-", re.I)


def petit_modele(qui):
    """Vrai si « fournisseur:modèle » est un petit modèle (moins fiable pour juger un fait)."""
    return bool(PETITS_VISION.search(str(qui or "").split(":", 1)[-1]))


def regarder_json(consigne, texte, images, journal=print, exclure=(), delai=None, grand=False):
    """Montre des images (5 au plus, fichiers .jpg) à une IA gratuite qui voit, et renvoie (objet JSON, « fournisseur:modèle »).
    `delai` (secondes) : au-delà, on n'essaie plus d'autre modèle (29/11, r12 : un regard qui échoue essayait TOUS les modèles
    de tous les fournisseurs avec des pauses de 15 s → la vidéo est restée bloquée plus d'une heure)."""
    fin = time.time() + delai if delai else None
    contenu = [{"type": "text", "text": texte}] + [{"type": "image_url", "image_url": {"url": _image_b64(c)}} for c in images[:5]]
    messages = [{"role": "system", "content": consigne + date_du_jour() + CONTEXTE}, {"role": "user", "content": contenu}]
    derniere = "aucune IA qui voit les images (GEMINI_API_KEY, MISTRAL_API_KEY, GROQ_API_KEY)"
    essais = [(f, m) for f in VISION_ORDRE if a_cle(f) and f not in exclure and f not in _SAUTES
              for m in modeles(f, vision=True)]
    essais = assez_court(essais, messages)
    if grand:                                              # grands modèles d'abord, quel que soit le fournisseur
        essais.sort(key=lambda x: petit_modele(x[1]))
    for fourn, modele in essais:
        if fourn in _SAUTES or (fourn, modele) in _MORTS:
            continue
        if True:
            for essai in range(2):
                reste = (fin - time.time()) if fin else 180
                if reste <= 3:
                    journal(f"    ⚠️ IA qui voit : délai de {delai:.0f} s dépassé ({derniere[:120]})")
                    raise AucuneIA(f"délai dépassé : {derniere}")
                try:
                    rep = _appel(fourn, modele, messages, 0.1, 2500, timeout=min(180, max(10, reste)))
                    UTILISES[fourn] = UTILISES.get(fourn, 0) + 1
                    return _objet(lire_json(rep)), f"{fourn}:{modele}"
                except urllib.error.HTTPError as e:
                    corps = e.read()[:2500].decode("utf-8", "ignore"); derniere = f"{fourn} {modele} {e.code} : {corps[:160]}"
                    _mort(fourn, modele, e.code, corps)
                    if e.code in (429, 500, 502, 503, 504) and essai == 0 and "per day" not in corps.lower() \
                            and (not fin or fin - time.time() > 30):
                        time.sleep(15); continue
                    break
                except (ValueError, urllib.error.URLError, TimeoutError, OSError) as e:
                    derniere = f"{fourn} {modele} : {str(e)[:120]}"
                    break
    journal(f"    ⚠️ aucune IA qui voit n'a répondu (dernière erreur : {derniere[:200]})")
    raise AucuneIA(derniere)


# ------------------------------------------------------------------ IA qui REGARDE une vidéo entière (12/12, recherche d'outils)
# Gemini (gratuit, modèles « Flash ») comprend une vidéo avec son SON : ~100 jetons par seconde en basse résolution. On lui
# envoie une copie allégée de la vidéo finie (360 px, 1 image/s comptée par Gemini) ; `debut` / `fin` (secondes) = ne juger
# qu'un passage (après une correction : seul le morceau refait est revu). Seul Gemini le sait faire gratuitement.
# (18/12, recherche) vidéo confirmée officiellement pour les Gemini 4 (gemini-4-hydrogen, gratuit) ; 2.5 déprécié
VIDEO_MODELES = ("gemini-4-hydrogen", "gemini-flash-latest", "gemini-3.8-flash", "gemini-3.6-flash", "gemini-flash-lite-latest",
                 "gemini-2.5-flash")
VIDEO_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent"
VIDEO_MAX_OCTETS = 18_000_000          # envoi direct (« inline ») : la requête entière doit rester sous 20 Mo


def video_legere(fichier, sortie, hauteur=360):
    """Copie allégée de la vidéo pour l'IA (image réduite, son mono 32 kb/s) ; renvoie le chemin ou None."""
    import subprocess
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", fichier, "-vf", f"scale=-2:{hauteur},fps=6", "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "32", "-c:a", "aac", "-ac", "1", "-b:a", "32k", sortie],
                       check=True, timeout=300)
        return sortie if os.path.getsize(sortie) <= VIDEO_MAX_OCTETS else None
    except Exception:
        return None


def _secondes(s):
    return f"{max(0.0, float(s)):.1f}s"


def regarder_video(consigne, texte, fichier, journal=print, debut=None, fin=None, fps=1, delai=240):
    """Montre une VIDÉO (son compris) à Gemini et renvoie (objet JSON, « gemini:modèle »). Fichier déjà allégé de préférence.
    Lève AucuneIA si Gemini n'a pas de clé, est saturé, ou si la vidéo est trop lourde."""
    import base64
    if not a_cle("gemini") or "gemini" in _SAUTES:
        raise AucuneIA("pas de Gemini pour regarder la vidéo")
    fichiers = list(fichier) if isinstance(fichier, (list, tuple)) else [fichier]   # plusieurs vidéos : comparaison A / B
    taille = sum(os.path.getsize(f) for f in fichiers)
    if taille > VIDEO_MAX_OCTETS:
        raise AucuneIA(f"vidéo trop lourde pour un envoi direct ({taille // 1_000_000} Mo)")
    parties = []
    for k, chemin in enumerate(fichiers):
        with open(chemin, "rb") as f:
            donnees = base64.b64encode(f.read()).decode()
        partie = {"inline_data": {"mime_type": "video/mp4", "data": donnees}}
        meta = {"fps": fps}
        if debut is not None:
            meta["start_offset"] = _secondes(debut)
        if fin is not None:
            meta["end_offset"] = _secondes(fin)
        partie["video_metadata"] = meta
        if len(fichiers) > 1:
            parties.append({"text": f"VIDÉO {'AB'[k] if k < 2 else k + 1} :"})
        parties.append(partie)
    corps = {"system_instruction": {"parts": [{"text": consigne + date_du_jour() + CONTEXTE}]},
             "contents": [{"role": "user", "parts": parties + [{"text": texte}]}],
             "generationConfig": {"temperature": 0.1, "maxOutputTokens": 4000, "responseMimeType": "application/json",
                                  "mediaResolution": "MEDIA_RESOLUTION_LOW"}}
    limite = time.time() + delai
    derniere = "Gemini muet"
    for modele in VIDEO_MODELES:
        if ("gemini", modele) in _MORTS:
            continue
        reste = limite - time.time()
        if reste < 10:
            break
        req = urllib.request.Request(VIDEO_URL.format(modele=modele), data=json.dumps(corps).encode(), method="POST",
                                     headers={"x-goog-api-key": os.environ[FOURNISSEURS["gemini"]["cle"]],
                                              "Content-Type": "application/json", "User-Agent": ROBOT_UA})
        st = QUOTAS.setdefault("gemini", {"appels": 0, "refus": 0, "erreurs": 0})
        try:
            with urllib.request.urlopen(req, timeout=min(240, reste)) as r:
                d = json.loads(r.read())
            st["appels"] += 1
            parts = ((d.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            rep = "".join(p.get("text", "") for p in parts)
            UTILISES["gemini"] = UTILISES.get("gemini", 0) + 1
            return _objet(lire_json(rep)), f"gemini:{modele}"
        except urllib.error.HTTPError as e:
            st["refus" if e.code == 429 else "erreurs"] += 1
            c = e.read()[:2500].decode("utf-8", "ignore"); derniere = f"gemini {modele} {e.code} : {c[:160]}"
            _mort("gemini", modele, e.code, c)
        except (ValueError, urllib.error.URLError, TimeoutError, OSError) as e:
            derniere = f"gemini {modele} : {str(e)[:120]}"
    journal(f"    ⚠️ Gemini n'a pas pu regarder la vidéo ({derniere[:200]})")
    raise AucuneIA(derniere)
